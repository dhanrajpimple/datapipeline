"""
Manual test script for running the ETL pipeline once.
"""

import asyncio
import os
import sys
from datetime import datetime, timezone
from dotenv import load_dotenv

from .extract import WeatherExtractor, PipelineExtractError
from .transform import WeatherTransformer
from .load import WeatherLoader


async def main():
    """Run the complete ETL pipeline once."""
    
    # Load environment variables
    load_dotenv()
    
    # Get database URL
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("Error: DATABASE_URL environment variable not set")
        sys.exit(1)
    
    print("Starting ETL pipeline run...")
    start_time = datetime.now(timezone.utc)
    
    # Initialize components
    extractor = WeatherExtractor()
    transformer = WeatherTransformer()
    loader = WeatherLoader(database_url)
    
    try:
        # Step 1: Extract
        print("\n=== EXTRACT ===")
        print("Fetching weather data from Open-Meteo API...")
        
        extract_results = await extractor.extract()
        print(f"Successfully extracted data for {len(extract_results)} cities:")
        
        for result in extract_results:
            hourly_count = len(result.raw_payload.get("hourly", {}).get("time", []))
            print(f"  - {result.city}: {hourly_count} hourly records")
        
        # Step 2: Transform
        print("\n=== TRANSFORM ===")
        print("Transforming raw data...")
        
        transformed_df = transformer.transform(extract_results)
        
        if transformed_df.empty:
            print("Warning: No transformed data to load")
        else:
            print(f"Transformed {len(transformed_df)} records")
            print("\nSample transformed data:")
            print(transformed_df.head())
            
            # Show quality flag distribution
            quality_counts = transformed_df["quality_flag"].value_counts()
            print(f"\nQuality flag distribution:")
            for flag, count in quality_counts.items():
                print(f"  - {flag}: {count}")
        
        # Step 3: Load
        print("\n=== LOAD ===")
        print("Loading data into database...")
        
        load_result = await loader.load(extract_results, transformed_df)
        
        print(f"Load completed:")
        print(f"  - Rows extracted: {load_result.rows_extracted}")
        print(f"  - Rows loaded: {load_result.rows_loaded}")
        print(f"  - Rows failed: {load_result.rows_failed}")
        
        if load_result.errors:
            print(f"\nErrors encountered:")
            for error in load_result.errors:
                print(f"  - {error}")
        
        # Summary
        end_time = datetime.now(timezone.utc)
        duration = end_time - start_time
        
        print(f"\n=== SUMMARY ===")
        print(f"Pipeline completed in {duration.total_seconds():.2f} seconds")
        print(f"Status: {'SUCCESS' if load_result.rows_failed == 0 else 'PARTIAL SUCCESS'}")
        
        if not transformed_df.empty:
            print(f"Data summary:")
            city_counts = transformed_df["city"].value_counts()
            for city, count in city_counts.items():
                print(f"  - {city}: {count} records")
    
    except PipelineExtractError as e:
        print(f"Extraction failed: {e}")
        sys.exit(1)
    
    except Exception as e:
        print(f"Pipeline failed with unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    finally:
        # Clean up
        await loader.close()
        print("\nPipeline run completed.")


if __name__ == "__main__":
    # Run the pipeline
    asyncio.run(main())
