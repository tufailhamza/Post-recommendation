from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.config import settings
from app.routers import (
    clinician_router,
    post_router,
    auth_router,
    analytics_router,
    admin_router,
    websocket_router,
    feedback_router
)
from app.middleware import setup_cors, LoggingMiddleware, rate_limit_middleware
from app.database.base import init_db
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Ariadne Recommendation Service with OpenAI Embeddings - Enterprise Edition",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Middleware
setup_cors(app)
app.add_middleware(LoggingMiddleware)
rate_limit_middleware(app, calls=100, period=60)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database and services on startup"""
    try:
        init_db()
        logging.info("Database initialized")
    except Exception as e:
        logging.error(f"Database initialization error: {e}")

# Include routers
app.include_router(auth_router.router)
app.include_router(clinician_router.router)
app.include_router(post_router.router)
app.include_router(analytics_router.router)
app.include_router(admin_router.router)
app.include_router(websocket_router.router)

# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    logging.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Ariadne Recommendation Service",
        "version": settings.app_version,
        "docs": "/docs",
        "endpoints": {
            "clinician_recommendations": "/api/v1/clinicians/recommendations",
            "post_recommendations": "/api/v1/posts/recommendations"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": settings.app_name}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )

