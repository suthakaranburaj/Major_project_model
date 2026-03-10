import datetime
import os                     # <-- NEW
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import os
from fastapi.staticfiles import StaticFiles

from app.api.routes.predict import router as predict_router
from app.api.routes.users import router as users_router
from app.api.routes.ollama_routes import router as ollama_router
from app.api.routes.sessions import router as sessions_router
from app.api.routes.sections_routes import router as sections_router
from app.api.routes.federated import router as federated_router
from app.middleware.auth_middleware import auth_middleware
from app.core.config import settings
from app.db.mongodb import mongodb
from app.ml.federated_trainer import federated_trainer
from app.core import globals    # <-- NEW: global holder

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
        await create_federated_collections()
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")

    # Initialize global federated model
    try:
        global_model = await mongodb.get_collection("federated_models").find_one(
            {"model_type": "global", "is_active": True}
        )
        if not global_model:
            logger.info("Initializing global federated model...")
            model_id = await federated_trainer.initialize_global_model()
            logger.info(f"Global model initialized with ID: {model_id}")
        else:
            logger.info(f"Global model already exists: {global_model['model_name']}")
    except Exception as e:
        logger.warning(f"Could not initialize global model: {e}")

    # Load TensorFlow ECG model (existing)
    global model
    try:
        from app.ml.predict import load_model
        model = load_model()
        logger.info("ML model loaded successfully")
    except ImportError:
        model = None
        logger.warning("ML model not available - TensorFlow may not be installed")
    except Exception as e:
        model = None
        logger.error(f"Error loading ML model: {e}")

    # <-- NEW: Load the medical LLM (Mistral-7B-Instruct GGUF)
    try:
        from llama_cpp import Llama
        model_path = r"C:\Users\SUTHAKAR\OneDrive\Desktop\Models\mistral-7b-instruct-v0.2.Q4_K_M.gguf"
        if not os.path.exists(model_path):
            logger.error(f"Model file not found at {model_path}")
            globals.llm_model = None
        else:
            globals.llm_model = Llama(
                model_path=model_path,
                n_ctx=2048,          # Context window
                n_threads=8,          # Adjust to your CPU cores
                n_gpu_layers=-1,      # Use GPU if available (-1 = all layers)
                verbose=False,
            )
            logger.info("LLM (Mistral-7B) loaded successfully")
    except ImportError:
        globals.llm_model = None
        logger.warning("llama-cpp-python not installed – LLM unavailable")
    except Exception as e:
        globals.llm_model = None
        logger.error(f"Error loading LLM: {e}")

    yield

    # Shutdown
    logger.info("Shutting down...")
    await mongodb.close_mongo_connection()
    model = None
    globals.llm_model = None   # <-- NEW: clear LLM
    logger.info("Cleanup completed")

async def create_federated_collections():
    """Create federated learning collections if they don't exist"""
    collections = [
        "federated_models",
        "federated_updates",
        "federated_rounds",
        "ecg_data"
    ]
    
    existing_collections = await mongodb.db.list_collection_names()
    
    for collection in collections:
        if collection not in existing_collections:
            # Create collection
            await mongodb.db.create_collection(collection)
            logger.info(f"Created collection: {collection}")
            
            # Create indexes
            if collection == "federated_models":
                await mongodb.db[collection].create_index("model_type")
                await mongodb.db[collection].create_index("user_id")
                await mongodb.db[collection].create_index([("model_type", 1), ("is_active", 1)])
                await mongodb.db[collection].create_index([("model_type", 1), ("model_version", -1)])
            
            elif collection == "federated_updates":
                await mongodb.db[collection].create_index("user_id")
                await mongodb.db[collection].create_index("status")
                await mongodb.db[collection].create_index("created_at")
            
            elif collection == "federated_rounds":
                await mongodb.db[collection].create_index("round_number")
                await mongodb.db[collection].create_index("status")
            
            elif collection == "ecg_data":
                await mongodb.db[collection].create_index("user_id")
                await mongodb.db[collection].create_index("is_public")
                await mongodb.db[collection].create_index("label")
                await mongodb.db[collection].create_index("created_at")

app = FastAPI(
    title="ECG Federated Learning API",
    version="2.0",
    description="ECG classification API with Federated Learning, authentication and Google OAuth",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Serve static assets (explainability reports)
public_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "public"))
reports_dir = os.path.join(public_dir, "reports")
os.makedirs(reports_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=public_dir), name="static")
app.mount("/reports", StaticFiles(directory=reports_dir), name="reports")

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
app.include_router(federated_router)  # NEW

@app.get("/")
async def root():
    return {
        "message": "ECG Federated Learning API",
        "version": "2.0",
        "features": {
            "authentication": "/api/v1/auth",
            "federated_learning": "/api/v1/federated",
            "ecg_prediction": "/api/v1/predict",
            "sessions": "/api/v1/sessions",
            "ollama": "/api/v1/ollama",
            "sections": "/api/v1/sections"
        },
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
    
    # Check federated learning status
    federated_status = "healthy"
    try:
        global_model = await mongodb.get_collection("federated_models").find_one(
            {"model_type": "global", "is_active": True}
        )
        federated_status = "available" if global_model else "not_initialized"
    except Exception:
        federated_status = "unavailable"
    
    return {
        "status": "healthy",
        "mongodb": mongo_status,
        "model": model_status,
        "federated_learning": federated_status,
        "timestamp": datetime.datetime.now().isoformat()
    }

# Add this for backward compatibility with old endpoints
@app.get("/api/health")
async def api_health():
    return await health_check()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST if hasattr(settings, 'HOST') else "0.0.0.0",
        port=settings.PORT if hasattr(settings, 'PORT') else 8000,
        reload=True if hasattr(settings, 'DEBUG') and settings.DEBUG else False
    )
