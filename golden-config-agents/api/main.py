"""
FastAPI Application
Main API server for Golden Config validation system.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config.settings import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(levelname)s | %(name)s | %(message)s'
)

logger = logging.getLogger(__name__)


# ============================================================================
# LIFESPAN MANAGEMENT
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown.
    
    Args:
        app: FastAPI application instance
    """
    # Startup
    logger.info("🚀 Starting Golden Config Multi-Agent System")
    logger.info(f"   GitLab: {settings.gitlab_url}")
    logger.info(f"   Bedrock Region: {settings.bedrock_region}")
    logger.info(f"   Supervisor Model: {settings.supervisor_model_id}")
    logger.info(f"   Worker Model: {settings.worker_model_id}")
    
    yield
    
    # Shutdown
    logger.info("👋 Shutting down Golden Config Multi-Agent System")


# ============================================================================
# APP INITIALIZATION
# ============================================================================

app = FastAPI(
    title="Golden Config Multi-Agent Validation",
    description="AI-powered configuration validation using Strands multi-agent system",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# HEALTH CHECK ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Golden Config Multi-Agent Validation",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": logging.Formatter().formatTime(logging.LogRecord(
            name="", level=0, pathname="", lineno=0,
            msg="", args=(), exc_info=None
        ))
    }


@app.get("/health/ready")
async def readiness_check():
    """Readiness check endpoint."""
    # Check if critical components are available
    try:
        from shared.gitlab_client import GitLabClient
        from shared.output_manager import OutputManager
        from agents.workers.config_collector import create_config_collector_agent
        
        # Basic checks
        _ = OutputManager()
        _ = GitLabClient()
        
        return {
            "status": "ready",
            "components": {
                "output_manager": "ok",
                "gitlab_client": "ok",
                "agents": "ok"
            }
        }
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "error": str(e)
            }
        )


# ============================================================================
# ROUTES
# ============================================================================

# Import webhook routes
from api import webhooks

# Include webhook router
app.include_router(
    webhooks.router,
    prefix="/webhooks",
    tags=["webhooks"]
)


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.exception(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc)
        }
    )


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
        log_level=settings.log_level.lower()
    )

