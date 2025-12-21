# app.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.predict import router as predict_router
from app.api.routes.auth import router as auth_router
from app.core.config import settings
from contextlib import asynccontextmanager
from app.ml.predict import load_model
from app.db.mongodb import mongodb  # Import MongoDB
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load ML model on startup
    global model
    try:
        model = load_model()
        logger.info("ML Model loaded successfully")
    except Exception as e:
        logger.error(f"Error loading ML model: {e}")
        raise
    
    # Connect to MongoDB on startup
    try:
        await mongodb.connect_to_mongo()
        logger.info("MongoDB connected successfully")
    except Exception as e:
        logger.error(f"Error connecting to MongoDB: {e}")
        raise
    
    yield
    
    # Clean up on shutdown
    model = None
    await mongodb.close_mongo_connection()
    logger.info("MongoDB connection closed")

app = FastAPI(
    title="ECG Classification API", 
    version="1.0",
    lifespan=lifespan
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(predict_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")

@app.get("/")
async def root():
    return {"message": "ECG Classification API", "status": "running"}

@app.get("/health")
async def health_check():
    # Check both ML model and MongoDB
    try:
        # Check MongoDB
        db = mongodb.get_database()
        await db.command("ping")
        mongo_status = "connected"
    except Exception as e:
        mongo_status = f"disconnected: {str(e)}"
    
    return {
        "status": "healthy",
        "ml_model": "loaded" if model else "not loaded",
        "mongodb": mongo_status
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)