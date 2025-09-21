# main.py
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from predict import load_model, predict_ecg
import tempfile
import os
from contextlib import asynccontextmanager

# Use lifespan events instead of on_event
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

# ✅ Enable CORS
origins = [
    "http://localhost:3000",  # frontend
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,        # only allow frontend
    allow_credentials=True,
    allow_methods=["*"],          # allow all HTTP methods
    allow_headers=["*"],          # allow all headers
)

@app.get("/")
async def root():
    return {"message": "ECG Classification API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    global model
    if model is None:
        raise HTTPException(status_code=500, detail="Model not loaded")
    
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an image.")
    
    with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_path = tmp_file.name
    
    try:
        condition, confidence = predict_ecg(tmp_path, model)
        
        return JSONResponse(content={
            "condition": condition,
            "confidence": confidence,
            "message": "Prediction successful"
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")
    finally:
        os.unlink(tmp_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
