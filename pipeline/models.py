"""
Database models for the AI data pipeline.
"""

from sqlalchemy import (
    Column, Integer, Text, Float, DateTime,
    UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.sql import func


class Base(AsyncAttrs, DeclarativeBase):
    """Base class for all models."""


class RawIngestion(Base):
    """Stores raw data ingested from external sources."""

    __tablename__ = "raw_ingestions"

    id = Column(Integer, primary_key=True, index=True)
    city = Column(Text, nullable=False, index=True)
    fetched_at = Column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )
    payload = Column(JSONB, nullable=False)

    # Indexes for performance
    __table_args__ = (
        Index('idx_raw_ingestions_city_fetched', 'city', 'fetched_at'),
    )


class WeatherRecord(Base):
    """Stores processed weather data."""

    __tablename__ = "weather_records"

    id = Column(Integer, primary_key=True, index=True)
    city = Column(Text, nullable=False, index=True)
    recorded_at = Column(DateTime(timezone=True), nullable=False, index=True)
    temperature = Column(Float, nullable=True)
    humidity = Column(Integer, nullable=True)
    wind_speed = Column(Float, nullable=True)
    quality_flag = Column(Text, nullable=False, default='ok', index=True)

    # Unique constraint on city and recorded_at
    __table_args__ = (
        UniqueConstraint('city', 'recorded_at', name='uq_city_recorded_at'),
        Index('idx_weather_records_city_recorded', 'city', 'recorded_at'),
        Index('idx_weather_records_quality', 'quality_flag'),
    )


class PipelineRun(Base):
    """Stores metadata about pipeline execution runs."""

    __tablename__ = "pipeline_runs"

    id = Column(Integer, primary_key=True, index=True)
    started_at = Column(
        DateTime(timezone=True), nullable=False, default=func.now(), index=True
    )
    finished_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(Text, nullable=False, default='running', index=True)
    rows_extracted = Column(Integer, nullable=False, default=0)
    rows_loaded = Column(Integer, nullable=False, default=0)
    rows_failed = Column(Integer, nullable=False, default=0)
    error_message = Column(Text, nullable=True)

    # Indexes for performance
    __table_args__ = (
        Index('idx_pipeline_runs_started', 'started_at'),
        Index('idx_pipeline_runs_status', 'status'),
    )
