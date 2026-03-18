"""
Main FastAPI application for the weather pipeline dashboard.
"""

import logging
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .db import init_db, test_db_connection, close_db
from .routes import stats, ws


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Weather Pipeline API",
    description="API for weather data pipeline dashboard",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # Vite dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle."""
    # Startup
    logger.info("Starting FastAPI application...")
    
    # Test database connection
    if await test_db_connection():
        logger.info("Database connection successful")
    else:
        logger.error("Database connection failed!")
        raise RuntimeError("Failed to connect to database")
    
    # Initialize database tables
    try:
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise RuntimeError(f"Database initialization failed: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down FastAPI application...")
    await close_db()


app.router.lifespan_context = lifespan


@app.get("/health")
async def health_check() -> JSONResponse:
    """
    Health check endpoint.
    
    Returns:
        JSONResponse with database status and last pipeline run info
    """
    try:
        db_status = "connected" if await test_db_connection() else "disconnected"
        
        # Get last pipeline run info
        from .db import AsyncSessionLocal
        from pipeline.models import PipelineRun
        from sqlalchemy import select, desc, func
        
        last_run_info = None
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(PipelineRun)
                .order_by(desc(PipelineRun.started_at))
                .limit(1)
            )
            run = result.scalar_one_or_none()
            
            if run:
                last_run_info = {
                    "status": run.status,
                    "started_at": run.started_at.isoformat(),
                    "duration_seconds": (
                        (run.finished_at - run.started_at).total_seconds()
                        if run.finished_at else None
                    ),
                    "rows_loaded": run.rows_loaded,
                    "rows_failed": run.rows_failed,
                }
            else:
                last_run_info = None
        
        return JSONResponse({
            "status": "healthy",
            "database": db_status,
            "last_pipeline_run": last_run_info,
        })
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            {
                "status": "unhealthy",
                "error": str(e),
            },
            status_code=503,
        )


# Include routers
app.include_router(stats.router, prefix="/api/v1", tags=["Stats"])
app.include_router(ws.router, prefix="/api/v1", tags=["WebSocket"])


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        {
            "error": "Internal server error",
            "message": str(exc),
        },
        status_code=500,
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
