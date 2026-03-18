# AI Weather Pipeline Dashboard

A real-time weather data pipeline with ETL processing, FastAPI backend, and React dashboard.

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Open-Meteo    │    │                 │    │                 │
│     API         │───▶│  ETL Pipeline   │───▶│  PostgreSQL     │
│  (Weather Data) │    │  (Extract,      │    │   Database      │
└─────────────────┘    │   Transform,    │    │                 │
                       │   Load)         │    └─────────────────┘
                       └─────────────────┘             │
                                │                      │
                                ▼                      ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │                 │    │                 │
                       │   FastAPI       │◀───│   Alembic       │
                       │   Backend       │    │   Migrations    │
                       │   (REST API)    │    │                 │
                       └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │                 │
                       │   React         │
                       │   Dashboard     │
                       │   (Frontend)    │
                       │                 │
                       └─────────────────┘
```

## Quick Start

Get from zero to running in 5 commands:

```bash
# 1. Clone and navigate to project
git clone <repository-url>
cd ai-pipeline-dashboard

# 2. Start all services
make up

# 3. Run database migrations
make migrate

# 4. Execute pipeline once to populate data
make run-once

# 5. Access the dashboard
# Frontend: http://localhost:3000
# API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

## Tech Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Data Source** | Open-Meteo API | Weather data provider |
| **Pipeline** | Python, Pandas, AsyncIO | ETL processing |
| **Database** | PostgreSQL | Data storage |
| **API** | FastAPI, SQLAlchemy | REST backend |
| **Frontend** | React, TypeScript | User dashboard |
| **Containerization** | Docker, Docker Compose | Service orchestration |
| **Migrations** | Alembic | Database schema management |
| **Testing** | Pytest, httpx | Unit and integration tests |

## Features

- **Real-time Weather Data**: Fetches hourly weather data for multiple cities
- **Data Quality Control**: Automatic outlier detection and data validation
- **RESTful API**: Complete CRUD operations for weather data
- **Interactive Dashboard**: Real-time visualization with filtering
- **Pipeline Monitoring**: Track ETL runs, success rates, and errors
- **Scalable Architecture**: Async processing and connection pooling

## Project Structure

```
ai-pipeline-dashboard/
├── api/                    # FastAPI backend
│   ├── routes/            # API endpoints
│   ├── db.py             # Database configuration
│   └── main.py           # FastAPI application
├── pipeline/              # ETL pipeline
│   ├── extract.py        # Data extraction
│   ├── transform.py      # Data transformation
│   ├── load.py          # Data loading
│   └── models.py        # Database models
├── frontend/             # React dashboard
│   ├── src/            # React components
│   └── package.json    # Frontend dependencies
├── tests/               # Test suite
│   ├── test_transform.py
│   └── test_api.py
├── alembic/             # Database migrations
├── docker-compose.yml   # Service orchestration
├── Makefile            # Convenience commands
└── README.md           # This file
```

## Running Tests

Execute the test suite with:

```bash
# Run tests inside Docker container
make test

# Or run locally (if dependencies are installed)
pytest tests/ -v
```

### Test Coverage

- **`test_transform.py`**: Tests data transformation logic
  - Outlier detection
  - Future timestamp filtering
  - Null value handling
  - Empty response handling

- **`test_api.py`**: Tests API endpoints
  - Health checks
  - Stats endpoint validation
  - Data filtering
  - Pipeline run management

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/stats` | GET | System statistics |
| `/data` | GET | Time series data |
| `/runs` | GET | Pipeline run history |
| `/runs/trigger` | POST | Manual pipeline trigger |

## Configuration

Environment variables (see `.env.example`):

```bash
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/weatherdb
OPEN_METEO_BASE_URL=https://api.open-meteo.com/v1/forecast
```

## Development

### Local Development

```bash
# Start services
make up

# Run migrations
make migrate

# Run pipeline
make run-once

# View logs
make logs

# Run tests
make test

# Stop services
make down
```

### Adding New Cities

Edit `pipeline/extract.py`:

```python
CITIES = {
    "Mumbai": {"lat": 19.08, "lon": 72.88},
    "Delhi": {"lat": 28.67, "lon": 77.22},
    "London": {"lat": 51.51, "lon": -0.13},
    "YourCity": {"lat": XX.XX, "lon": YY.YY},  # Add your city
}
```

### Database Migrations

```bash
# Create new migration
make db-revision MSG="Add new feature"

# Apply migrations
make migrate

# Rollback one migration
make db-downgrade
```

## Monitoring

- **Pipeline Logs**: `make logs`
- **API Health**: `GET /health`
- **System Stats**: `GET /stats`
- **Run History**: `GET /runs`

## Screenshots

### Dashboard View
*[Screenshot of the main dashboard showing weather data visualizations]*

### API Documentation
*[Screenshot of Swagger/OpenAPI documentation]*

### Pipeline Monitoring
*[Screenshot of pipeline run status and metrics]*

## Deployment

### Production Deployment

```bash
# Build and deploy
docker compose -f docker-compose.prod.yml up -d

# Run migrations
docker compose exec api alembic upgrade head

# Verify health
curl http://localhost:8000/health
```

### Environment Setup

1. Copy `.env.example` to `.env`
2. Configure database URL
3. Set appropriate API keys if needed
4. Run `make init` for first-time setup

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Check DATABASE_URL in `.env`
   - Ensure PostgreSQL is running: `make up`

2. **Pipeline Fails**
   - Check logs: `make logs`
   - Verify API connectivity
   - Check for rate limiting

3. **Frontend Not Loading**
   - Ensure API is running: `curl http://localhost:8000/health`
   - Check frontend build: `docker compose logs frontend`

## Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new functionality
4. Run test suite: `make test`
5. Submit pull request

## License

MIT License - see LICENSE file for details.

## Support

For issues and questions:
- Check troubleshooting section
- Review logs with `make logs`
- Open an issue on GitHub
