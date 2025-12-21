from fastapi import HTTPException, UploadFile
from fastapi.responses import JSONResponse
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
        # Import ML helper lazily so server can start without ML deps
        from app.ml.predict import load_model, predict_ecg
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