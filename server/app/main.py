from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.predict import router as predict_router
from app.core.config import settings
from app.api.routes.users import router as users_router
from contextlib import asynccontextmanager
try:
    # import lazily since TensorFlow may not be installed in dev environments
    load_model = None
    def _import_model():
        from app.ml.predict import load_model as _lm
        return _lm
except Exception:
    load_model = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load model on startup if available
    global model
    try:
        if load_model is None:
            try:
                loader = _import_model()
                model = loader()
                print("Model loaded successfully (lazy import)")
            except Exception as e:
                model = None
                print(f"Model import skipped or failed: {e}")
        else:
            model = load_model()
            print("Model loaded successfully")
    except Exception as e:
        print(f"Error loading model: {e}")
        # don't raise — allow server to start for auth/db work
        model = None
    yield
    # Clean up on shutdown
    model = None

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
app.include_router(users_router)

@app.get("/")
async def root():
    return {"message": "ECG Classification API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}