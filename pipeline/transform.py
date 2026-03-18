"""
Data transformation module for processing weather data.
"""

from datetime import datetime, timezone
from typing import Dict, Any

import pandas as pd
import numpy as np

from .extract import ExtractResult


class WeatherTransformer:
    """Transforms raw weather data into clean DataFrame."""

    def __init__(self):
        """Initialize the transformer."""
        pass

    def _detect_outliers_iqr(self, series: pd.Series) -> pd.Series:
        """
        Detect outliers using IQR method.
        
        Args:
            series: Pandas Series to check for outliers
            
        Returns:
            Boolean Series where True indicates outlier
        """
        if series.empty or series.isna().all():
            return pd.Series([False] * len(series), index=series.index)
            
        Q1 = series.quantile(0.25)
        Q3 = series.quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        return (series < lower_bound) | (series > upper_bound)

    def _parse_hourly_data(self, raw_payload: Dict[str, Any]) -> pd.DataFrame:
        """
        Parse hourly data from Open-Meteo API response.
        
        Args:
            raw_payload: Raw API response
            
        Returns:
            DataFrame with time-series weather data
        """
        try:
            hourly_data = raw_payload.get("hourly", {})
            times = hourly_data.get("time", [])
            temperatures = hourly_data.get("temperature_2m", [])
            humidities = hourly_data.get("relative_humidity_2m", [])
            wind_speeds = hourly_data.get("wind_speed_10m", [])
            
            if not times:
                return pd.DataFrame()
            
            df = pd.DataFrame({
                "recorded_at": pd.to_datetime(times, utc=True),
                "temperature": temperatures,
                "humidity": humidities,
                "wind_speed": wind_speeds
            })
            
            return df
            
        except Exception as e:
            raise ValueError(f"Error parsing hourly data: {e}")

    def transform_single_city(self, extract_result: ExtractResult) -> pd.DataFrame:
        """
        Transform weather data for a single city.
        
        Args:
            extract_result: ExtractResult with raw weather data
            
        Returns:
            Clean DataFrame with columns: city, recorded_at, temperature,
            humidity, wind_speed, quality_flag
        """
        try:
            # Parse hourly data
            df = self._parse_hourly_data(extract_result.raw_payload)
            
            if df.empty:
                return pd.DataFrame(columns=[
                    "city", "recorded_at", "temperature", 
                    "humidity", "wind_speed", "quality_flag"
                ])
            
            # Add city column
            df["city"] = extract_result.city
            
            # Filter out future timestamps (keep only recorded_at <= utcnow)
            now_utc = datetime.now(timezone.utc)
            df = df[df["recorded_at"] <= now_utc].copy()
            
            # Initialize quality_flag
            df["quality_flag"] = "ok"
            
            # Detect outliers in temperature and wind_speed
            temp_outliers = self._detect_outliers_iqr(df["temperature"])
            wind_outliers = self._detect_outliers_iqr(df["wind_speed"])
            
            # Flag outliers
            df.loc[temp_outliers | wind_outliers, "quality_flag"] = "outlier"
            
            # Forward-fill null values
            numeric_columns = ["temperature", "humidity", "wind_speed"]
            df[numeric_columns] = df[numeric_columns].ffill()
            
            # Flag remaining nulls as missing
            for col in numeric_columns:
                null_mask = df[col].isna()
                df.loc[null_mask, "quality_flag"] = "missing"
            
            # Ensure proper data types
            df["temperature"] = pd.to_numeric(df["temperature"], errors="coerce")
            df["humidity"] = pd.to_numeric(df["humidity"], errors="coerce").astype("Int64")
            df["wind_speed"] = pd.to_numeric(df["wind_speed"], errors="coerce")
            
            # Reorder columns
            df = df[[
                "city", "recorded_at", "temperature", 
                "humidity", "wind_speed", "quality_flag"
            ]].reset_index(drop=True)
            
            return df
            
        except Exception as e:
            raise ValueError(f"Error transforming data for {extract_result.city}: {e}")

    def transform(self, extract_results: list[ExtractResult]) -> pd.DataFrame:
        """
        Transform weather data for all cities.
        
        Args:
            extract_results: List of ExtractResult objects
            
        Returns:
            Combined clean DataFrame with weather data from all cities
        """
        if not extract_results:
            return pd.DataFrame(columns=[
                "city", "recorded_at", "temperature", 
                "humidity", "wind_speed", "quality_flag"
            ])
        
        transformed_dfs = []
        
        for result in extract_results:
            try:
                city_df = self.transform_single_city(result)
                if not city_df.empty:
                    transformed_dfs.append(city_df)
            except Exception as e:
                print(f"Warning: Failed to transform {result.city}: {e}")
                continue
        
        if not transformed_dfs:
            return pd.DataFrame(columns=[
                "city", "recorded_at", "temperature", 
                "humidity", "wind_speed", "quality_flag"
            ])
        
        # Combine all city data
        combined_df = pd.concat(transformed_dfs, ignore_index=True)
        
        # Sort by city and recorded_at
        combined_df = combined_df.sort_values(
            ["city", "recorded_at"]
        ).reset_index(drop=True)
        
        return combined_df
