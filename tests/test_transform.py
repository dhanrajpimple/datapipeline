"""
Tests for the data transformation module.
"""

import pytest
import pandas as pd
from datetime import datetime, timezone, timedelta
from unittest.mock import Mock

from pipeline.transform import WeatherTransformer
from pipeline.extract import ExtractResult


class TestWeatherTransformer:
    """Test cases for WeatherTransformer class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.transformer = WeatherTransformer()

    def test_outlier_detection(self):
        """Test that extreme values are flagged as outliers."""
        # Create test data with an extreme temperature value
        extract_result = ExtractResult(
            city="TestCity",
            raw_payload={
                "hourly": {
                    "time": ["2024-01-01T00:00", "2024-01-01T01:00", "2024-01-01T02:00"],
                    "temperature_2m": [20.0, 25.0, 1000.0],  # 1000.0 is an extreme outlier
                    "relative_humidity_2m": [50, 55, 60],
                    "wind_speed_10m": [10.0, 12.0, 15.0]
                }
            },
            fetched_at=datetime.now(timezone.utc)
        )

        result_df = self.transformer.transform_single_city(extract_result)

        # Assert that the extreme value is flagged as outlier
        assert len(result_df) == 3
        assert result_df.iloc[0]["quality_flag"] == "ok"  # Normal temperature
        assert result_df.iloc[1]["quality_flag"] == "ok"  # Normal temperature  
        assert result_df.iloc[2]["quality_flag"] == "outlier"  # Extreme temperature

    def test_future_rows_filtered(self):
        """Test that future timestamps are filtered out."""
        future_time = datetime.now(timezone.utc) + timedelta(hours=2)
        past_time = datetime.now(timezone.utc) - timedelta(hours=1)
        
        extract_result = ExtractResult(
            city="TestCity",
            raw_payload={
                "hourly": {
                    "time": [
                        past_time.strftime("%Y-%m-%dT%H:%M"),
                        future_time.strftime("%Y-%m-%dT%H:%M")
                    ],
                    "temperature_2m": [20.0, 25.0],
                    "relative_humidity_2m": [50, 55],
                    "wind_speed_10m": [10.0, 12.0]
                }
            },
            fetched_at=datetime.now(timezone.utc)
        )

        result_df = self.transformer.transform_single_city(extract_result)

        # Assert that only the past timestamp is kept
        assert len(result_df) == 1
        assert result_df.iloc[0]["temperature"] == 20.0

    def test_null_forward_filled(self):
        """Test that null values are forward-filled and flagged correctly."""
        extract_result = ExtractResult(
            city="TestCity",
            raw_payload={
                "hourly": {
                    "time": ["2024-01-01T00:00", "2024-01-01T01:00", "2024-01-01T02:00"],
                    "temperature_2m": [20.0, None, 22.0],  # Middle value is null
                    "relative_humidity_2m": [50, None, None],  # Last two values are null
                    "wind_speed_10m": [10.0, 12.0, 14.0]
                }
            },
            fetched_at=datetime.now(timezone.utc)
        )

        result_df = self.transformer.transform_single_city(extract_result)

        # Assert forward filling
        assert result_df.iloc[0]["temperature"] == 20.0
        assert result_df.iloc[1]["temperature"] == 20.0  # Forward-filled
        assert result_df.iloc[2]["temperature"] == 22.0
        
        # Assert humidity forward filling
        assert result_df.iloc[0]["humidity"] == 50
        assert result_df.iloc[1]["humidity"] == 50  # Forward-filled
        assert result_df.iloc[2]["humidity"] == 50  # Forward-filled
        
        # Assert quality flags
        assert result_df.iloc[0]["quality_flag"] == "ok"
        assert result_df.iloc[1]["quality_flag"] == "ok"  # Forward-filled, not flagged as missing
        assert result_df.iloc[2]["quality_flag"] == "ok"

    def test_null_forward_filled_with_missing_flag(self):
        """Test that remaining nulls are flagged as missing."""
        extract_result = ExtractResult(
            city="TestCity",
            raw_payload={
                "hourly": {
                    "time": ["2024-01-01T00:00", "2024-01-01T01:00"],
                    "temperature_2m": [None, None],  # All nulls, can't forward-fill
                    "relative_humidity_2m": [50, 55],
                    "wind_speed_10m": [10.0, 12.0]
                }
            },
            fetched_at=datetime.now(timezone.utc)
        )

        result_df = self.transformer.transform_single_city(extract_result)

        # Assert that nulls are flagged as missing
        assert result_df.iloc[0]["quality_flag"] == "missing"
        assert result_df.iloc[1]["quality_flag"] == "missing"

    def test_empty_response(self):
        """Test that empty API response returns empty DataFrame gracefully."""
        extract_result = ExtractResult(
            city="TestCity",
            raw_payload={},
            fetched_at=datetime.now(timezone.utc)
        )

        result_df = self.transformer.transform_single_city(extract_result)

        # Assert empty DataFrame with correct columns
        assert len(result_df) == 0
        expected_columns = ["city", "recorded_at", "temperature", "humidity", "wind_speed", "quality_flag"]
        assert list(result_df.columns) == expected_columns

    def test_empty_hourly_data(self):
        """Test that empty hourly data returns empty DataFrame gracefully."""
        extract_result = ExtractResult(
            city="TestCity",
            raw_payload={"hourly": {}},
            fetched_at=datetime.now(timezone.utc)
        )

        result_df = self.transformer.transform_single_city(extract_result)

        # Assert empty DataFrame with correct columns
        assert len(result_df) == 0
        expected_columns = ["city", "recorded_at", "temperature", "humidity", "wind_speed", "quality_flag"]
        assert list(result_df.columns) == expected_columns

    def test_empty_time_array(self):
        """Test that empty time array returns empty DataFrame gracefully."""
        extract_result = ExtractResult(
            city="TestCity",
            raw_payload={
                "hourly": {
                    "time": [],
                    "temperature_2m": [],
                    "relative_humidity_2m": [],
                    "wind_speed_10m": []
                }
            },
            fetched_at=datetime.now(timezone.utc)
        )

        result_df = self.transformer.transform_single_city(extract_result)

        # Assert empty DataFrame with correct columns
        assert len(result_df) == 0
        expected_columns = ["city", "recorded_at", "temperature", "humidity", "wind_speed", "quality_flag"]
        assert list(result_df.columns) == expected_columns

    def test_transform_empty_list(self):
        """Test transform method with empty list of ExtractResults."""
        result_df = self.transformer.transform([])

        # Assert empty DataFrame with correct columns
        assert len(result_df) == 0
        expected_columns = ["city", "recorded_at", "temperature", "humidity", "wind_speed", "quality_flag"]
        assert list(result_df.columns) == expected_columns

    def test_wind_outlier_detection(self):
        """Test that extreme wind speed values are flagged as outliers."""
        extract_result = ExtractResult(
            city="TestCity",
            raw_payload={
                "hourly": {
                    "time": ["2024-01-01T00:00", "2024-01-01T01:00", "2024-01-01T02:00"],
                    "temperature_2m": [20.0, 21.0, 22.0],
                    "relative_humidity_2m": [50, 55, 60],
                    "wind_speed_10m": [10.0, 12.0, 500.0]  # 500.0 is an extreme outlier
                }
            },
            fetched_at=datetime.now(timezone.utc)
        )

        result_df = self.transformer.transform_single_city(extract_result)

        # Assert that the extreme wind speed is flagged as outlier
        assert len(result_df) == 3
        assert result_df.iloc[0]["quality_flag"] == "ok"  # Normal wind speed
        assert result_df.iloc[1]["quality_flag"] == "ok"  # Normal wind speed  
        assert result_df.iloc[2]["quality_flag"] == "outlier"  # Extreme wind speed

    def test_multiple_cities_transform(self):
        """Test transform method with multiple cities."""
        extract_results = [
            ExtractResult(
                city="City1",
                raw_payload={
                    "hourly": {
                        "time": ["2024-01-01T00:00"],
                        "temperature_2m": [20.0],
                        "relative_humidity_2m": [50],
                        "wind_speed_10m": [10.0]
                    }
                },
                fetched_at=datetime.now(timezone.utc)
            ),
            ExtractResult(
                city="City2",
                raw_payload={
                    "hourly": {
                        "time": ["2024-01-01T00:00"],
                        "temperature_2m": [25.0],
                        "relative_humidity_2m": [55],
                        "wind_speed_10m": [12.0]
                    }
                },
                fetched_at=datetime.now(timezone.utc)
            )
        ]

        result_df = self.transformer.transform(extract_results)

        # Assert both cities are included and sorted
        assert len(result_df) == 2
        assert result_df.iloc[0]["city"] == "City1"
        assert result_df.iloc[1]["city"] == "City2"
        assert result_df.iloc[0]["temperature"] == 20.0
        assert result_df.iloc[1]["temperature"] == 25.0
