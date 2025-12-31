from fastapi import HTTPException, UploadFile
from fastapi.responses import JSONResponse
import tempfile
import os
import logging
from app.ml.predict import load_model, predict_ecg

logger = logging.getLogger(__name__)

# Load model once
try:
    PREDICTION_MODEL = load_model()
    logger.info("Prediction model loaded successfully in predict_controller")
except Exception as e:
    logger.error(f"Failed to load prediction model: {e}")
    PREDICTION_MODEL = None


async def predict(file: UploadFile):
    """Endpoint for direct image prediction"""
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an image.")
    
    # Create temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_file:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Empty file provided")
        tmp_file.write(content)
        tmp_path = tmp_file.name
    
    try:
        # Use the loaded model
        if PREDICTION_MODEL is None:
            # Try to load model if not loaded
            from app.ml.predict import load_model
            model = load_model()
        else:
            model = PREDICTION_MODEL
        
        condition, confidence = predict_ecg(tmp_path, model)
        
        return JSONResponse(content={
            "condition": condition,
            "confidence": float(confidence),
            "message": "Prediction successful"
        })
    except Exception as e:
        logger.error(f"Error processing image: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")
    finally:
        # Clean up temp file
        try:
            os.unlink(tmp_path)
        except:
            pass


def predict_image(file_path: str, model=None):
    """Helper function for predicting from file path"""
    try:
        if model is None:
            if PREDICTION_MODEL is None:
                from app.ml.predict import load_model
                model = load_model()
            else:
                model = PREDICTION_MODEL
        
        condition, confidence = predict_ecg(file_path, model)
        return condition, confidence
    except Exception as e:
        logger.error(f"Error in predict_image: {e}")
        raise