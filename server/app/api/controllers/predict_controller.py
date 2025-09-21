from fastapi import HTTPException, UploadFile
from fastapi.responses import JSONResponse
from app.ml.predict import predict_ecg
import tempfile
import os

async def predict(file: UploadFile):
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an image.")
    
    with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_file:
        content = await file.read()
        tmp_file.write(content)
        tmp_path = tmp_file.name
    
    try:
        # Import the model from the correct location
        from app.ml.predict import load_model
        model = load_model()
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