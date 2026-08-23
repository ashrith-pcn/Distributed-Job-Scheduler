import logging
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.core.rate_limiter import RateLimiterMiddleware
from app.db.database import init_db
from app.api.v1.router import api_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s")
logger = logging.getLogger("scheduler.main")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Production-inspired Distributed Job Scheduler with atomic claiming (FOR UPDATE SKIP LOCKED), multi-instance workers, cron scheduling, retry policies, DLQ, RBAC, Rate Limiting, and AI failure summaries.",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Enable API Rate Limiting Middleware (Bonus Feature #2)
app.add_middleware(RateLimiterMiddleware)

@app.on_event("startup")
def startup_event():
    logger.info("Initializing database tables...")
    init_db()
    logger.info("Application startup completed.")

@app.get("/api/v1/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": "1.0.0"
    }

# Include API v1 router
app.include_router(api_router)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global unhandled exception on {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred.", "error": str(exc)}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
