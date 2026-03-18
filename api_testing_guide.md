# FastAPI Backend Testing Guide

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

3. **Set Environment Variables:**
   ```powershell
   $env:DATABASE_URL = "postgresql+asyncpg://pipeline:secret@localhost:5432/pipeline_db"
   ```

## Starting the API

### Method 1: Development Mode
```powershell
# Activate virtual environment
venv\Scripts\activate

# Start API with auto-reload
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

### Method 2: Production Mode
```powershell
# Start API without reload
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

### Base URL
```
http://localhost:8000
```

### 1. Health Check
```bash
curl -X GET http://localhost:8000/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "database": "connected",
  "last_pipeline_run": {
    "id": 1,
    "status": "completed",
    "started_at": "2026-03-18T13:45:00Z",
    "duration_seconds": 45.2,
    "rows_loaded": 72,
    "rows_failed": 0
  }
}
```

### 2. Get Statistics
```bash
curl -X GET http://localhost:8000/api/v1/stats
```

**Expected Response:**
```json
{
  "latest_weather": [
    {
      "city": "Mumbai",
      "temperature": 25.2,
      "humidity": 65,
      "wind_speed": 5.1,
      "recorded_at": "2026-03-18T13:00:00Z"
    },
    {
      "city": "Delhi",
      "temperature": 28.5,
      "humidity": 45,
      "wind_speed": 8.2,
      "recorded_at": "2026-03-18T13:00:00Z"
    },
    {
      "city": "London",
      "temperature": 12.8,
      "humidity": 78,
      "wind_speed": 15.3,
      "recorded_at": "2026-03-18T13:00:00Z"
    }
  ],
  "total_records": 216,
  "last_pipeline_run": {
    "id": 1,
    "status": "completed",
    "started_at": "2026-03-18T13:45:00Z",
    "duration_seconds": 45.2
  },
  "data_quality_summary": {
    "ok": 68,
    "outlier": 2,
    "missing": 2
  }
}
```

### 3. Get Time Series Data
```bash
curl -X GET "http://localhost:8000/api/v1/data?city=Mumbai&hours=24"
```

**Expected Response:**
```json
{
  "city": "Mumbai",
  "hours": 24,
  "data": [
    {
      "recorded_at": "2026-03-17T14:00:00Z",
      "temperature": 24.5,
      "humidity": 68,
      "wind_speed": 4.8
    },
    {
      "recorded_at": "2026-03-17T15:00:00Z",
      "temperature": 25.1,
      "humidity": 66,
      "wind_speed": 5.2
    }
  ]
}
```

### 4. Get Pipeline Runs
```bash
curl -X GET "http://localhost:8000/api/v1/runs?limit=5"
```

**Expected Response:**
```json
{
  "runs": [
    {
      "id": 3,
      "status": "completed",
      "started_at": "2026-03-18T14:30:00Z",
      "duration_seconds": 42.1,
      "rows_extracted": 3,
      "rows_loaded": 72,
      "rows_failed": 0
    },
    {
      "id": 2,
      "status": "completed",
      "started_at": "2026-03-18T13:45:00Z",
      "duration_seconds": 45.2,
      "rows_extracted": 3,
      "rows_loaded": 72,
      "rows_failed": 0
    }
  ],
  "count": 2
}
```

### 5. Trigger Pipeline Run
```bash
curl -X POST http://localhost:8000/api/v1/runs/trigger
```

**Expected Response:**
```json
{
  "message": "Pipeline run triggered",
  "run_id": 4,
  "status": "started"
}
```

### 6. WebSocket Connection
Visit the test page:
```
http://localhost:8000/api/v1/ws/test
```

Or connect programmatically:
```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/ws/live');

ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    console.log('Received:', data);
    
    if (data.type === 'stats_update') {
        // Handle real-time stats updates
        updateDashboard(data.latest_weather);
    } else if (data.type === 'pipeline_completed') {
        // Handle pipeline completion notifications
        showNotification('Pipeline completed!');
    }
};
```

## API Documentation

### Interactive Docs
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

### Available Endpoints

| Method | Endpoint | Description |
|---------|----------|-------------|
| GET | `/health` | Health check and DB status |
| GET | `/api/v1/stats` | Comprehensive statistics |
| GET | `/api/v1/data` | Time series data by city |
| GET | `/api/v1/runs` | Pipeline run history |
| POST | `/api/v1/runs/trigger` | Trigger pipeline run |
| WebSocket | `/api/v1/ws/live` | Real-time updates |
| GET | `/api/v1/ws/test` | WebSocket test page |

## Testing with Postman

1. **Import Collection:**
   ```json
   {
     "info": {
       "name": "Weather Pipeline API",
       "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
     }
   }
   ```

2. **Environment Variables:**
   ```
   DATABASE_URL = postgresql+asyncpg://pipeline:secret@localhost:5432/pipeline_db
   ```

3. **Test Scenarios:**
   - Health check after DB restart
   - Stats endpoint with no data
   - Time series with invalid city
   - Pipeline trigger during active run
   - WebSocket connection and disconnection

## Monitoring

### Logs
```bash
# API logs
tail -f logs/api.log

# Pipeline logs
tail -f logs/pipeline.log
```

### Performance Testing
```bash
# Install Apache Bench
pip install apache-bench

# Load test
ab -n 1000 -c 10 http://localhost:8000/api/v1/stats
```

## Troubleshooting

### Common Issues

1. **CORS Errors:**
   - Ensure frontend runs on allowed origin (localhost:5173)
   - Check CORS middleware configuration

2. **Database Connection:**
   - Verify PostgreSQL is running
   - Check DATABASE_URL environment variable
   - Test with `docker compose exec postgres psql`

3. **WebSocket Connection:**
   - Check firewall settings
   - Verify WebSocket endpoint is accessible
   - Use browser dev tools to debug connection

4. **Pipeline Trigger Fails:**
   - Check pipeline logs
   - Verify database connectivity
   - Ensure Open-Meteo API is accessible

### Debug Mode

Enable detailed logging:
```powershell
$env:LOG_LEVEL = "debug"
uvicorn api.main:app --reload --log-level debug
```
