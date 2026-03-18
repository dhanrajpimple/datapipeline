"""
Stats and data endpoints for the weather pipeline API.
"""

import logging
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional

from fastapi import APIRouter, HTTPException, Query, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..db import get_db, AsyncSessionLocal
from pipeline.models import WeatherRecord, PipelineRun
from pipeline.extract import WeatherExtractor
from pipeline.transform import WeatherTransformer
from pipeline.load import WeatherLoader


logger = logging.getLogger(__name__)
router = APIRouter()


# Pydantic models for responses
class LatestWeatherData(BaseModel):
    city: str
    temperature: Optional[float]
    humidity: Optional[int]
    wind_speed: Optional[float]
    recorded_at: Optional[str]


class TimeSeriesData(BaseModel):
    recorded_at: str
    temperature: Optional[float]
    humidity: Optional[int]
    wind_speed: Optional[float]


class PipelineRunInfo(BaseModel):
    id: int
    status: str
    started_at: str
    duration_seconds: Optional[float]
    rows_extracted: int
    rows_loaded: int
    rows_failed: int
    error_message: Optional[str]


class StatsResponse(BaseModel):
    latest_weather: List[LatestWeatherData]
    total_records: int
    last_pipeline_run: Optional[PipelineRunInfo]
    data_quality_summary: Dict[str, int]


async def get_latest_weather_per_city(db_session) -> List[LatestWeatherData]:
    """Get latest weather data for each city."""
    from sqlalchemy import select, desc, func
    
    # Get latest record per city using window function
    latest_records = await db_session.execute(
        select(
            WeatherRecord.city,
            WeatherRecord.temperature,
            WeatherRecord.humidity,
            WeatherRecord.wind_speed,
            WeatherRecord.recorded_at
        )
        .distinct(WeatherRecord.city)
        .order_by(WeatherRecord.city, desc(WeatherRecord.recorded_at))
    )
    
    result = []
    for row in latest_records:
        result.append(LatestWeatherData(
            city=row.city,
            temperature=row.temperature,
            humidity=row.humidity,
            wind_speed=row.wind_speed,
            recorded_at=row.recorded_at.isoformat() if row.recorded_at else None,
        ))
    
    return result


async def get_total_records(db_session) -> int:
    """Get total number of weather records."""
    from sqlalchemy import select, func
    
    result = await db_session.execute(
        select(func.count(WeatherRecord.id))
    )
    return result.scalar() or 0


async def get_last_pipeline_run(db_session) -> Optional[PipelineRunInfo]:
    """Get information about the last pipeline run."""
    from sqlalchemy import select, desc
    
    result = await db_session.execute(
        select(PipelineRun)
        .order_by(desc(PipelineRun.started_at))
        .limit(1)
    )
    run = result.scalar_one_or_none()
    
    if not run:
        return None
    
    duration = None
    if run.finished_at:
        duration = (run.finished_at - run.started_at).total_seconds()
    
    return PipelineRunInfo(
        id=run.id,
        status=run.status,
        started_at=run.started_at.isoformat(),
        duration_seconds=duration,
        rows_extracted=run.rows_extracted,
        rows_loaded=run.rows_loaded,
        rows_failed=run.rows_failed,
        error_message=run.error_message,
    )


async def get_data_quality_summary(db_session) -> Dict[str, int]:
    """Get data quality summary for last 24 hours."""
    from sqlalchemy import select, func
    
    # Get records from last 24 hours
    cutoff_time = datetime.now(timezone.utc) - timedelta(hours=24)
    
    result = await db_session.execute(
        select(
            WeatherRecord.quality_flag,
            func.count(WeatherRecord.id).label('count')
        )
        .where(WeatherRecord.recorded_at >= cutoff_time)
        .group_by(WeatherRecord.quality_flag)
    )
    
    summary = {"ok": 0, "outlier": 0, "missing": 0}
    for row in result:
        summary[row.quality_flag] = row.count
    
    return summary


@router.get("/stats", response_model=StatsResponse)
async def get_stats():
    """
    Get comprehensive statistics about weather data and pipeline runs.
    """
    async with AsyncSessionLocal() as session:
        try:
            latest_weather = await get_latest_weather_per_city(session)
            total_records = await get_total_records(session)
            last_pipeline_run = await get_last_pipeline_run(session)
            data_quality_summary = await get_data_quality_summary(session)
            
            return StatsResponse(
                latest_weather=latest_weather,
                total_records=total_records,
                last_pipeline_run=last_pipeline_run,
                data_quality_summary=data_quality_summary,
            )
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            raise HTTPException(status_code=500, detail=str(e))


@router.get("/data")
async def get_time_series_data(
    city: str = Query(..., description="City name"),
    hours: int = Query(24, description="Number of hours of data to return")
):
    """
    Get time series data for a specific city.
    """
    async with AsyncSessionLocal() as session:
        try:
            from sqlalchemy import select, desc
            
            cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
            
            result = await session.execute(
                select(
                    WeatherRecord.recorded_at,
                    WeatherRecord.temperature,
                    WeatherRecord.humidity,
                    WeatherRecord.wind_speed
                )
                .where(WeatherRecord.city == city)
                .where(WeatherRecord.recorded_at >= cutoff_time)
                .order_by(WeatherRecord.recorded_at)
            )
            
            data = []
            for row in result:
                data.append(TimeSeriesData(
                    recorded_at=row.recorded_at.isoformat(),
                    temperature=row.temperature,
                    humidity=row.humidity,
                    wind_speed=row.wind_speed,
                ))
            
            return {
                "city": city,
                "hours": hours,
                "data": data,
            }
            
        except Exception as e:
            logger.error(f"Error getting time series data: {e}")
            raise HTTPException(status_code=500, detail=str(e))


@router.get("/runs")
async def get_pipeline_runs(
    limit: int = Query(20, description="Number of recent runs to return")
):
    """
    Get recent pipeline runs.
    """
    async with AsyncSessionLocal() as session:
        try:
            from sqlalchemy import select, desc
            
            result = await session.execute(
                select(PipelineRun)
                .order_by(desc(PipelineRun.started_at))
                .limit(limit)
            )
            
            runs = []
            for run in result.scalars():
                duration = None
                if run.finished_at:
                    duration = (run.finished_at - run.started_at).total_seconds()
                
                runs.append(PipelineRunInfo(
                    id=run.id,
                    status=run.status,
                    started_at=run.started_at.isoformat(),
                    duration_seconds=duration,
                    rows_extracted=run.rows_extracted,
                    rows_loaded=run.rows_loaded,
                    rows_failed=run.rows_failed,
                    error_message=run.error_message,
                ))
            
            return {
                "runs": runs,
                "count": len(runs),
            }
            
        except Exception as e:
            logger.error(f"Error getting pipeline runs: {e}")
            raise HTTPException(status_code=500, detail=str(e))


@router.post("/runs/trigger")
async def trigger_pipeline_run(background_tasks: BackgroundTasks):
    """
    Manually trigger a pipeline run.
    """
    try:
        # Import here to avoid circular imports
        from pipeline.extract import WeatherExtractor
        from pipeline.transform import WeatherTransformer
        from pipeline.load import WeatherLoader
        from ..db import DATABASE_URL
        
        # Create pipeline run record
        async with AsyncSessionLocal() as session:
            from pipeline.models import PipelineRun
            pipeline_run = PipelineRun(
                status="running",
                rows_extracted=0,
                rows_loaded=0,
                rows_failed=0,
            )
            session.add(pipeline_run)
            await session.commit()
            run_id = pipeline_run.id
        
        # Run pipeline in background
        async def run_pipeline():
            try:
                extractor = WeatherExtractor()
                transformer = WeatherTransformer()
                loader = WeatherLoader(DATABASE_URL)
                
                # Extract
                extract_results = await extractor.extract()
                
                # Transform
                transformed_df = transformer.transform(extract_results)
                
                # Load
                load_result = await loader.load(
                    extract_results, transformed_df, run_id
                )
                
                # Update pipeline run status
                async with AsyncSessionLocal() as session:
                    run = await session.get(PipelineRun, run_id)
                    if run:
                        run.status = "completed" if load_result.rows_failed == 0 else "failed"
                        run.finished_at = datetime.now(timezone.utc)
                        run.rows_extracted = load_result.rows_extracted
                        run.rows_loaded = load_result.rows_loaded
                        run.rows_failed = load_result.rows_failed
                        if load_result.errors:
                            run.error_message = "; ".join(load_result.errors)
                        await session.commit()
                
                await loader.close()
                
            except Exception as e:
                logger.error(f"Background pipeline run failed: {e}")
                # Update pipeline run with error
                async with AsyncSessionLocal() as session:
                    run = await session.get(PipelineRun, run_id)
                    if run:
                        run.status = "failed"
                        run.finished_at = datetime.now(timezone.utc)
                        run.error_message = str(e)
                        await session.commit()
        
        # Add background task
        background_tasks.add_task(run_pipeline)
        
        return JSONResponse({
            "message": "Pipeline run triggered",
            "run_id": run_id,
            "status": "started",
        })
        
    except Exception as e:
        logger.error(f"Error triggering pipeline run: {e}")
        raise HTTPException(status_code=500, detail=str(e))
