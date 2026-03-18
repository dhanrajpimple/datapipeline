# Database Setup Commands

## 1. Start PostgreSQL only
```powershell
docker compose up postgres -d
```

## 2. Wait for PostgreSQL to be ready
```powershell
docker compose logs postgres -f
```
Wait until you see: "database system is ready to accept connections"

## 3. Run migrations
```powershell
# Activate virtual environment first
venv\Scripts\activate

# Run the migration
alembic upgrade head
```

## 4. Verify tables exist with psql
```powershell
# Connect to the database
docker compose exec postgres psql -U pipeline -d pipeline_db

# List tables
\dt

# Describe each table
\d raw_ingestions
\d weather_records
\d pipeline_runs

# Exit psql
\q
```

## 5. Stop PostgreSQL (when done)
```powershell
docker compose down postgres
```

## Alternative: Start all services
```powershell
docker compose up -d
```

## Check service status
```powershell
docker compose ps
```
