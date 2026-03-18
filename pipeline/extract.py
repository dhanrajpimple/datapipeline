"""
Data extraction module for fetching weather data from Open-Meteo API.
"""

import asyncio
from datetime import datetime, timezone
from typing import Dict, Any, List
from dataclasses import dataclass

import httpx


class PipelineExtractError(Exception):
    """Custom exception for pipeline extraction errors."""
    pass


@dataclass
class ExtractResult:
    """Result of data extraction."""
    city: str
    raw_payload: Dict[str, Any]
    fetched_at: datetime


class WeatherExtractor:
    """Extracts weather data from Open-Meteo API."""

    BASE_URL = "https://api.open-meteo.com/v1/forecast"
    
    # City configurations
    CITIES = {
        "Mumbai": {"lat": 19.08, "lon": 72.88},
        "Delhi": {"lat": 28.67, "lon": 77.22},
        "London": {"lat": 51.51, "lon": -0.13},
    }

    # Request parameters
    REQUEST_FIELDS = [
        "temperature_2m",
        "relative_humidity_2m", 
        "wind_speed_10m"
    ]
    
    def __init__(self, timeout: float = 30.0):
        """Initialize the extractor with timeout."""
        self.timeout = timeout

    async def fetch_city_weather(
        self, 
        client: httpx.AsyncClient, 
        city: str, 
        lat: float, 
        lon: float
    ) -> ExtractResult:
        """
        Fetch weather data for a single city.
        
        Args:
            client: httpx AsyncClient instance
            city: City name
            lat: Latitude
            lon: Longitude
            
        Returns:
            ExtractResult with city, raw payload, and timestamp
            
        Raises:
            PipelineExtractError: If API request fails
        """
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": ",".join(self.REQUEST_FIELDS),
            "forecast_days": 1,
            "timezone": "UTC"
        }

        try:
            response = await client.get(
                self.BASE_URL,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            raw_data = response.json()
            fetched_at = datetime.now(timezone.utc)
            
            return ExtractResult(
                city=city,
                raw_payload=raw_data,
                fetched_at=fetched_at
            )
            
        except httpx.TimeoutException as e:
            raise PipelineExtractError(
                f"Timeout fetching weather for {city}: {e}"
            ) from e
            
        except httpx.HTTPStatusError as e:
            raise PipelineExtractError(
                f"HTTP error fetching weather for {city}: {e.response.status_code} - {e.response.text}"
            ) from e
            
        except httpx.RequestError as e:
            raise PipelineExtractError(
                f"Request error fetching weather for {city}: {e}"
            ) from e
            
        except Exception as e:
            raise PipelineExtractError(
                f"Unexpected error fetching weather for {city}: {e}"
            ) from e

    async def fetch_all_cities(self) -> List[ExtractResult]:
        """
        Fetch weather data for all configured cities.
        
        Returns:
            List of ExtractResult objects
            
        Raises:
            PipelineExtractError: If any city fetch fails
        """
        results = []
        
        async with httpx.AsyncClient() as client:
            tasks = []
            for city, coords in self.CITIES.items():
                task = self.fetch_city_weather(
                    client, city, coords["lat"], coords["lon"]
                )
                tasks.append(task)
            
            try:
                results = await asyncio.gather(*tasks, return_exceptions=False)
            except Exception as e:
                raise PipelineExtractError(
                    f"Error fetching weather data: {e}"
                ) from e
        
        return results

    async def extract(self) -> List[ExtractResult]:
        """
        Main extraction method.
        
        Returns:
            List of ExtractResult objects with weather data for all cities
            
        Raises:
            PipelineExtractError: If extraction fails
        """
        try:
            return await self.fetch_all_cities()
        except Exception as e:
            if isinstance(e, PipelineExtractError):
                raise
            raise PipelineExtractError(f"Extraction failed: {e}") from e
