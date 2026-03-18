"""
Tests for the FastAPI endpoints.
"""

import pytest
import httpx
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from api.main import app
from api.db import AsyncSessionLocal
from pipeline.models import WeatherRecord, PipelineRun


@pytest.fixture
async def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
async def mock_db_session():
    """Create a mock database session."""
    session = AsyncMock()
    return session


class TestHealthEndpoint:
    """Test cases for the health endpoint."""

    @pytest.mark.asyncio
    async def test_health_returns_200(self, client):
        """Test that health endpoint returns 200 status."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}


class TestStatsEndpoint:
    """Test cases for the stats endpoint."""

    @pytest.mark.asyncio
    async def test_stats_has_expected_keys(self):
        """Test that stats endpoint returns expected response structure."""
        # Mock the database session and dependencies
        mock_latest_weather = [
            {
                "city": "Mumbai",
                "temperature": 25.0,
                "humidity": 60,
                "wind_speed": 10.0,
                "recorded_at": "2024-01-01T00:00:00+00:00"
            }
        ]
        mock_last_run = {
            "id": 1,
            "status": "completed",
            "started_at": "2024-01-01T00:00:00+00:00",
            "duration_seconds": 30.0,
            "rows_extracted": 100,
            "rows_loaded": 95,
            "rows_failed": 5,
            "error_message": None
        }
        mock_quality_summary = {"ok": 90, "outlier": 5, "missing": 5}

        with patch('api.routes.stats.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            # Mock the helper functions
            with patch('api.routes.stats.get_latest_weather_per_city', 
                      return_value=mock_latest_weather), \
                 patch('api.routes.stats.get_total_records', 
                      return_value=100), \
                 patch('api.routes.stats.get_last_pipeline_run', 
                      return_value=mock_last_run), \
                 patch('api.routes.stats.get_data_quality_summary', 
                      return_value=mock_quality_summary):
                
                async with httpx.AsyncClient(app=app, base_url="http://test") as client:
                    response = await client.get("/stats")
                    
                    assert response.status_code == 200
                    data = response.json()
                    
                    # Assert expected keys are present
                    assert "latest_weather" in data
                    assert "total_records" in data
                    assert "last_pipeline_run" in data
                    assert "data_quality_summary" in data
                    
                    # Assert data structure
                    assert isinstance(data["latest_weather"], list)
                    assert isinstance(data["total_records"], int)
                    assert isinstance(data["last_pipeline_run"], dict)
                    assert isinstance(data["data_quality_summary"], dict)
                    
                    # Assert cities are present in latest_weather
                    cities = [item["city"] for item in data["latest_weather"]]
                    assert "Mumbai" in cities
                    
                    # Assert last_run has expected structure
                    assert "id" in data["last_pipeline_run"]
                    assert "status" in data["last_pipeline_run"]
                    assert "started_at" in data["last_pipeline_run"]
                    
                    # Assert quality_summary has expected keys
                    assert "ok" in data["data_quality_summary"]
                    assert "outlier" in data["data_quality_summary"]
                    assert "missing" in data["data_quality_summary"]


class TestDataEndpoint:
    """Test cases for the data endpoint."""

    @pytest.mark.asyncio
    async def test_data_endpoint_city_filter(self):
        """Test that data endpoint filters by city correctly."""
        mock_time_series_data = [
            {
                "recorded_at": "2024-01-01T00:00:00+00:00",
                "temperature": 25.0,
                "humidity": 60,
                "wind_speed": 10.0
            },
            {
                "recorded_at": "2024-01-01T01:00:00+00:00",
                "temperature": 26.0,
                "humidity": 62,
                "wind_speed": 11.0
            }
        ]

        with patch('api.routes.stats.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            # Mock database query result
            mock_result = AsyncMock()
            mock_result.__aiter__.return_value = [
                AsyncMock(
                    recorded_at=datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc),
                    temperature=25.0,
                    humidity=60,
                    wind_speed=10.0
                ),
                AsyncMock(
                    recorded_at=datetime(2024, 1, 1, 1, 0, tzinfo=timezone.utc),
                    temperature=26.0,
                    humidity=62,
                    wind_speed=11.0
                )
            ]
            
            mock_session.execute.return_value = mock_result
            
            async with httpx.AsyncClient(app=app, base_url="http://test") as client:
                response = await client.get("/data?city=mumbai")
                
                assert response.status_code == 200
                data = response.json()
                
                # Assert response structure
                assert "city" in data
                assert "hours" in data
                assert "data" in data
                
                # Assert city filter worked
                assert data["city"] == "mumbai"
                
                # Assert data is returned
                assert len(data["data"]) == 2
                assert data["data"][0]["temperature"] == 25.0
                assert data["data"][1]["temperature"] == 26.0

    @pytest.mark.asyncio
    async def test_data_endpoint_hours_parameter(self):
        """Test that data endpoint respects hours parameter."""
        with patch('api.routes.stats.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            # Mock empty database result
            mock_result = AsyncMock()
            mock_result.__aiter__.return_value = []
            mock_session.execute.return_value = mock_result
            
            async with httpx.AsyncClient(app=app, base_url="http://test") as client:
                response = await client.get("/data?city=mumbai&hours=48")
                
                assert response.status_code == 200
                data = response.json()
                
                # Assert hours parameter is reflected in response
                assert data["hours"] == 48


class TestRunsEndpoint:
    """Test cases for the runs endpoint."""

    @pytest.mark.asyncio
    async def test_runs_limit_param(self):
        """Test that runs endpoint respects limit parameter."""
        mock_runs = [
            {
                "id": 1,
                "status": "completed",
                "started_at": "2024-01-01T00:00:00+00:00",
                "duration_seconds": 30.0,
                "rows_extracted": 100,
                "rows_loaded": 95,
                "rows_failed": 5,
                "error_message": None
            },
            {
                "id": 2,
                "status": "running",
                "started_at": "2024-01-01T01:00:00+00:00",
                "duration_seconds": None,
                "rows_extracted": 50,
                "rows_loaded": 0,
                "rows_failed": 0,
                "error_message": None
            }
        ]

        with patch('api.routes.stats.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            # Mock database query result
            mock_result = AsyncMock()
            mock_rows = [
                AsyncMock(
                    id=1,
                    status="completed",
                    started_at=datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc),
                    finished_at=datetime(2024, 1, 1, 0, 30, tzinfo=timezone.utc),
                    rows_extracted=100,
                    rows_loaded=95,
                    rows_failed=5,
                    error_message=None
                ),
                AsyncMock(
                    id=2,
                    status="running",
                    started_at=datetime(2024, 1, 1, 1, 0, tzinfo=timezone.utc),
                    finished_at=None,
                    rows_extracted=50,
                    rows_loaded=0,
                    rows_failed=0,
                    error_message=None
                )
            ]
            mock_result.__aiter__.return_value = mock_rows
            mock_session.execute.return_value = mock_result
            
            async with httpx.AsyncClient(app=app, base_url="http://test") as client:
                response = await client.get("/runs?limit=5")
                
                assert response.status_code == 200
                data = response.json()
                
                # Assert response structure
                assert "runs" in data
                assert "count" in data
                
                # Assert limit is respected (max 5 rows returned)
                assert len(data["runs"]) <= 5
                assert data["count"] == len(data["runs"])
                
                # Assert run data structure
                if data["runs"]:
                    run = data["runs"][0]
                    assert "id" in run
                    assert "status" in run
                    assert "started_at" in run
                    assert "duration_seconds" in run
                    assert "rows_extracted" in run
                    assert "rows_loaded" in run
                    assert "rows_failed" in run
                    assert "error_message" in run

    @pytest.mark.asyncio
    async def test_runs_default_limit(self):
        """Test that runs endpoint uses default limit when none provided."""
        with patch('api.routes.stats.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            # Mock empty database result
            mock_result = AsyncMock()
            mock_result.__aiter__.return_value = []
            mock_session.execute.return_value = mock_result
            
            async with httpx.AsyncClient(app=app, base_url="http://test") as client:
                response = await client.get("/runs")
                
                assert response.status_code == 200
                data = response.json()
                
                # Assert default response structure
                assert "runs" in data
                assert "count" in data
                assert isinstance(data["runs"], list)
                assert isinstance(data["count"], int)


class TestTriggerEndpoint:
    """Test cases for the trigger endpoint."""

    @pytest.mark.asyncio
    async def test_trigger_pipeline_run(self):
        """Test that trigger endpoint starts a pipeline run."""
        with patch('api.routes.stats.AsyncSessionLocal') as mock_session_local:
            mock_session = AsyncMock()
            mock_session_local.return_value.__aenter__.return_value = mock_session
            
            # Mock pipeline run creation
            mock_run = AsyncMock()
            mock_run.id = 123
            mock_session.add.return_value = None
            mock_session.commit.return_value = None
            mock_session.get.return_value = mock_run
            
            async with httpx.AsyncClient(app=app, base_url="http://test") as client:
                response = await client.post("/runs/trigger")
                
                assert response.status_code == 200
                data = response.json()
                
                # Assert response structure
                assert "message" in data
                assert "run_id" in data
                assert "status" in data
                
                assert data["message"] == "Pipeline run triggered"
                assert data["status"] == "started"
                assert isinstance(data["run_id"], int)
