# How to Test the ETL Pipeline

## Prerequisites

1. **Start PostgreSQL:**
   ```powershell
   docker compose up postgres -d
   ```

2. **Run Database Migrations:**
   ```powershell
   venv\Scripts\activate
   alembic upgrade head
   ```

3. **Verify Tables Exist:**
   ```powershell
   docker compose exec postgres psql -U pipeline -d pipeline_db -c "\dt"
   ```

## Running the ETL Pipeline

### Method 1: Direct Python Execution

```powershell
# Activate virtual environment
venv\Scripts\activate

# Set environment variables (if not already set)
$env:DATABASE_URL = "postgresql+asyncpg://pipeline:secret@localhost:5432/pipeline_db"

# Run the pipeline
python -m pipeline.run_once
```

### Method 2: Using Python Script

```powershell
# Activate virtual environment
venv\Scripts\activate

# Run the script
python pipeline\run_once.py
```

## What the Pipeline Does

1. **Extract:** Fetches hourly weather data from Open-Meteo API for:
   - Mumbai (19.08, 72.88)
   - Delhi (28.67, 77.22)
   - London (51.51, -0.13)

2. **Transform:** Processes the data by:
   - Parsing hourly time series data
   - Filtering out future timestamps
   - Detecting outliers using IQR method
   - Forward-filling null values
   - Flagging data quality issues

3. **Load:** Stores data in database:
   - Raw payloads in `raw_ingestions` table
   - Clean data in `weather_records` table (with upsert)
   - Pipeline metadata in `pipeline_runs` table

## Expected Output

```
Starting ETL pipeline run...

=== EXTRACT ===
Fetching weather data from Open-Meteo API...
Successfully extracted data for 3 cities:
  - Mumbai: 24 hourly records
  - Delhi: 24 hourly records
  - London: 24 hourly records

=== TRANSFORM ===
Transforming raw data...
Transformed 72 records

Sample transformed data:
     city          recorded_at  temperature  humidity  wind_speed quality_flag
0  Mumbai 2026-03-18 00:00:00+00:00        25.2        65        5.1           ok
1  Mumbai 2026-03-18 01:00:00+00:00        24.8        68        4.8           ok
...

Quality flag distribution:
  - ok: 68
  - outlier: 2
  - missing: 2

=== LOAD ===
Loading data into database...
Load completed:
  - Rows extracted: 3
  - Rows loaded: 72
  - Rows failed: 0

=== SUMMARY ===
Pipeline completed in 2.45 seconds
Status: SUCCESS
Data summary:
  - Mumbai: 24 records
  - Delhi: 24 records
  - London: 24 records

Pipeline run completed.
```

## Verifying Results

Check the database to verify data was loaded:

```powershell
# Connect to database
docker compose exec postgres psql -U pipeline -d pipeline_db

# Check weather records
SELECT city, COUNT(*) as record_count, 
       COUNT(CASE WHEN quality_flag = 'ok' THEN 1 END) as ok_count,
       COUNT(CASE WHEN quality_flag = 'outlier' THEN 1 END) as outlier_count
FROM weather_records 
GROUP BY city;

# Check pipeline runs
SELECT started_at, finished_at, status, rows_extracted, rows_loaded, rows_failed
FROM pipeline_runs 
ORDER BY started_at DESC 
LIMIT 5;

# Check raw ingestions
SELECT city, fetched_at, jsonb_array_length(payload->'hourly'->'time') as hourly_count
FROM raw_ingestions 
ORDER BY fetched_at DESC 
LIMIT 5;

# Exit
\q
```

## Troubleshooting

### Common Issues:

1. **Connection Error:** Make sure PostgreSQL is running
2. **Migration Error:** Run `alembic upgrade head` first
3. **API Error:** Check internet connection and Open-Meteo API status
4. **Import Error:** Ensure all dependencies are installed with `pip install -e .`

### Debug Mode:

Add more detailed logging by modifying the pipeline modules or using Python's logging module.
