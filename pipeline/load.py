"""
Data loading module for storing weather data in the database.
"""

from datetime import datetime, timezone
from typing import List, Dict, Any
from dataclasses import dataclass

import pandas as pd
from sqlalchemy import text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from .models import Base, RawIngestion, WeatherRecord, PipelineRun
from .extract import ExtractResult


@dataclass
class LoadResult:
    """Result of data loading operation."""
    rows_extracted: int
    rows_loaded: int
    rows_failed: int
    errors: List[str]


class WeatherLoader:
    """Loads weather data into the database."""

    def __init__(self, database_url: str):
        """
        Initialize the loader with database URL.
        
        Args:
            database_url: PostgreSQL async connection URL
        """
        self.database_url = database_url
        self.engine = create_async_engine(database_url)
        self.async_session = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

    async def _save_raw_ingestion(
        self, 
        session: AsyncSession, 
        extract_result: ExtractResult
    ) -> int:
        """
        Save raw payload to raw_ingestions table.
        
        Args:
            session: Async database session
            extract_result: ExtractResult with raw data
            
        Returns:
            ID of the inserted raw ingestion record
        """
        try:
            raw_ingestion = RawIngestion(
                city=extract_result.city,
                fetched_at=extract_result.fetched_at,
                payload=extract_result.raw_payload
            )
            
            session.add(raw_ingestion)
            await session.flush()
            
            return raw_ingestion.id
            
        except Exception as e:
            raise Exception(f"Failed to save raw ingestion: {e}")

    async def _bulk_upsert_weather_records(
        self, 
        session: AsyncSession, 
        df: pd.DataFrame
    ) -> int:
        """
        Bulk upsert weather records using ON CONFLICT.
        
        Args:
            session: Async database session
            df: DataFrame with weather data
            
        Returns:
            Number of rows processed
        """
        if df.empty:
            return 0
        
        try:
            # Convert DataFrame to list of dictionaries
            records = df.to_dict('records')
            
            # Build upsert statement
            stmt = insert(WeatherRecord).values(records)
            
            # Define update statement for conflicts
            update_stmt = stmt.on_conflict_do_update(
                index_elements=['city', 'recorded_at'],
                set_=dict(
                    temperature=stmt.excluded.temperature,
                    humidity=stmt.excluded.humidity,
                    wind_speed=stmt.excluded.wind_speed,
                    quality_flag=stmt.excluded.quality_flag
                )
            )
            
            result = await session.execute(update_stmt)
            await session.flush()
            
            return result.rowcount
            
        except Exception as e:
            raise Exception(f"Failed to bulk upsert weather records: {e}")

    async def _update_pipeline_run(
        self, 
        session: AsyncSession, 
        run_id: int,
        rows_extracted: int,
        rows_loaded: int,
        rows_failed: int,
        error_message: str = None
    ) -> None:
        """
        Update pipeline run with execution statistics.
        
        Args:
            session: Async database session
            run_id: Pipeline run ID
            rows_extracted: Number of rows extracted
            rows_loaded: Number of rows loaded
            rows_failed: Number of rows failed
            error_message: Error message if any
        """
        try:
            # Get the pipeline run
            pipeline_run = await session.get(PipelineRun, run_id)
            if not pipeline_run:
                raise Exception(f"Pipeline run {run_id} not found")
            
            # Update fields
            pipeline_run.finished_at = datetime.now(timezone.utc)
            pipeline_run.rows_extracted = rows_extracted
            pipeline_run.rows_loaded = rows_loaded
            pipeline_run.rows_failed = rows_failed
            pipeline_run.status = "completed" if rows_failed == 0 else "failed"
            
            if error_message:
                pipeline_run.error_message = error_message
            
            await session.flush()
            
        except Exception as e:
            raise Exception(f"Failed to update pipeline run: {e}")

    async def create_pipeline_run(self, session: AsyncSession) -> int:
        """
        Create a new pipeline run record.
        
        Args:
            session: Async database session
            
        Returns:
            ID of the created pipeline run
        """
        try:
            pipeline_run = PipelineRun(
                started_at=datetime.now(timezone.utc),
                status="running"
            )
            
            session.add(pipeline_run)
            await session.flush()
            
            return pipeline_run.id
            
        except Exception as e:
            raise Exception(f"Failed to create pipeline run: {e}")

    async def load(
        self, 
        extract_results: List[ExtractResult], 
        transformed_df: pd.DataFrame,
        run_id: int = None
    ) -> LoadResult:
        """
        Main loading method.
        
        Args:
            extract_results: List of ExtractResult objects
            transformed_df: Transformed DataFrame with clean data
            run_id: Optional existing pipeline run ID
            
        Returns:
            LoadResult with loading statistics
        """
        errors = []
        rows_extracted = 0
        rows_loaded = 0
        rows_failed = 0
        
        async with self.async_session() as session:
            try:
                # Create pipeline run if not provided
                if run_id is None:
                    run_id = await self.create_pipeline_run(session)
                
                # Save raw ingestions
                for extract_result in extract_results:
                    try:
                        await self._save_raw_ingestion(session, extract_result)
                        rows_extracted += 1
                    except Exception as e:
                        error_msg = f"Failed to save raw ingestion for {extract_result.city}: {e}"
                        errors.append(error_msg)
                        rows_failed += 1
                
                # Bulk upsert weather records
                try:
                    loaded_count = await self._bulk_upsert_weather_records(
                        session, transformed_df
                    )
                    rows_loaded = loaded_count
                except Exception as e:
                    error_msg = f"Failed to bulk upsert weather records: {e}"
                    errors.append(error_msg)
                    rows_failed += len(transformed_df) if not transformed_df.empty else 0
                
                # Update pipeline run
                await self._update_pipeline_run(
                    session, run_id, rows_extracted, rows_loaded, rows_failed,
                    "; ".join(errors) if errors else None
                )
                
                # Commit transaction
                await session.commit()
                
            except Exception as e:
                await session.rollback()
                error_msg = f"Transaction failed: {e}"
                errors.append(error_msg)
                rows_failed = rows_extracted + len(transformed_df) if not transformed_df.empty else 0
                
                # Try to update pipeline run with error
                try:
                    if run_id:
                        await self._update_pipeline_run(
                            session, run_id, rows_extracted, rows_loaded, rows_failed,
                            error_msg
                        )
                        await session.commit()
                except:
                    pass
        
        return LoadResult(
            rows_extracted=rows_extracted,
            rows_loaded=rows_loaded,
            rows_failed=rows_failed,
            errors=errors
        )

    async def close(self):
        """Close the database engine."""
        await self.engine.dispose()
