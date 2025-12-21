from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.predict import router as predict_router
from app.api.routes.auth import router as auth_router
# from app.api.routes.users import router as users_router
from app.core.config import settings
from contextlib import asynccontextmanager
from app.ml.predict import load_model

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load model on startup
    global model
    try:
        model = load_model()
        print("Model loaded successfully")
    except Exception as e:
        print(f"Error loading model: {e}")
        raise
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
app.include_router(auth_router, prefix="/api/v1")
# app.include_router(users_router)

@app.get("/")
async def root():
    return {"message": "ECG Classification API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)