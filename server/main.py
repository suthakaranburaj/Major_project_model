import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.predict import router as predict_router
from app.api.routes.users import router as users_router
from app.api.routes.ollama_routes import router as ollama_router
from app.api.routes.sessions import router as sessions_router
from app.api.routes.sections_routes import router as sections_router
# from app.api.middleware.auth_middleware import auth_middleware
from app.middleware.auth_middleware import auth_middleware
from app.core.config import settings
from app.db.mongodb import mongodb
from contextlib import asynccontextmanager
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up...")
    
    # Connect to MongoDB
    try:
        await mongodb.connect_to_mongo()
        logger.info("MongoDB connected successfully")
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        # Don't raise - allow server to start for health checks
    
    # Load ML model if available
    global model
    try:
        # Lazy import to avoid TensorFlow dependency if not installed
        from app.ml.predict import load_model
        model = load_model()
        logger.info("ML model loaded successfully")
    except ImportError:
        model = None
        logger.warning("ML model not available - TensorFlow may not be installed")
    except Exception as e:
        model = None
        logger.error(f"Error loading ML model: {e}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    await mongodb.close_mongo_connection()
    model = None
    logger.info("Cleanup completed")

app = FastAPI(
    title="ECG Classification API",
    version="1.0",
    description="ECG classification API with authentication and Google OAuth",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-CSRF-Token"]
)

# Add auth middleware
app.middleware("http")(auth_middleware)

# Include routers
app.include_router(users_router)
app.include_router(predict_router, prefix="/api/v1")
app.include_router(ollama_router)
app.include_router(sessions_router)
app.include_router(sections_router)

@app.get("/")
async def root():
    return {
        "message": "ECG Classification API",
        "version": "1.0",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health")
async def health_check():
    # Check MongoDB connection
    mongo_status = "healthy"
    try:
        await mongodb.client.admin.command('ping')
    except Exception:
        mongo_status = "unhealthy"
    
    # Check ML model status
    model_status = "loaded" if model else "not_loaded"
    
    return {
        "status": "healthy",
        "mongodb": mongo_status,
        "model": model_status,
        "timestamp": datetime.now().isoformat()
    }
    

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST if hasattr(settings, 'HOST') else "0.0.0.0",
        port=settings.PORT if hasattr(settings, 'PORT') else 8000,
        reload=True if hasattr(settings, 'DEBUG') and settings.DEBUG else False
    )