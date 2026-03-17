from fastapi import HTTPException, UploadFile
from fastapi.responses import JSONResponse
import tempfile
import os
import logging
import time
from datetime import datetime
import uuid
import cv2
from app.ml.predict import load_model, predict_ecg, predict_ecg_with_probs, preprocess_image, CLASS_NAMES, is_probably_ecg_image
from app.ml.explainability import (
    generate_gradcam_heatmap,
    overlay_heatmap_on_image,
    save_heatmap_image,
    calculate_uncertainty,
    triage_decision,
    build_summaries,
)
from app.db.mongodb import mongodb
from app.core.config import settings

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

        is_ecg, _ = is_probably_ecg_image(tmp_path)
        if not is_ecg:
            raise HTTPException(status_code=400, detail="Image does not appear to be a valid ECG. Please upload a clear ECG image.")
        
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
        except Exception:
            pass


async def predict_with_explain(
    file: UploadFile,
    confidence_threshold: float = 0.7,
    lang: str = "en",
):
    """Endpoint for image prediction with explainability report."""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload an image.")

    start_time = time.time()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp_file:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Empty file provided")
        tmp_file.write(content)
        tmp_path = tmp_file.name

    try:
        if PREDICTION_MODEL is None:
            from app.ml.predict import load_model
            model = load_model()
        else:
            model = PREDICTION_MODEL

        is_ecg, _ = is_probably_ecg_image(tmp_path)
        if not is_ecg:
            raise HTTPException(status_code=400, detail="Image does not appear to be a valid ECG. Please upload a clear ECG image.")

        prediction, confidence, probs = predict_ecg_with_probs(tmp_path, model)
        probabilities = {
            CLASS_NAMES[i]: float(probs[i]) for i in range(len(CLASS_NAMES))
        }

        uncertainty = calculate_uncertainty(probs)
        triage = triage_decision(prediction, confidence, confidence_threshold)
        summaries = build_summaries(prediction, confidence, triage, lang=lang)

        # Explainability: Grad-CAM heatmap
        img_array = preprocess_image(tmp_path)
        heatmap = generate_gradcam_heatmap(model, img_array)
        image_bgr = cv2.imread(tmp_path)
        if image_bgr is None:
            raise HTTPException(status_code=500, detail="Failed to read image for heatmap.")
        image_bgr = cv2.resize(image_bgr, settings.IMG_SIZE)
        overlay = overlay_heatmap_on_image(heatmap, image_bgr)

        server_root = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")
        )
        report_dir = os.path.join(server_root, "public", "reports")
        heatmap_path = save_heatmap_image(overlay, report_dir, prefix="ecg_xai")
        heatmap_url = f"/static/reports/{os.path.basename(heatmap_path)}"

        processing_time = float(time.time() - start_time)

        recommendations = []
        if confidence < confidence_threshold:
            recommendations.append("Low confidence - consider re-capturing the ECG or expert review.")
        if prediction.lower() != "normal":
            recommendations.append("Consult a cardiologist for clinical confirmation.")
        recommendations.append("Explainability report generated for transparency.")

        report_id = uuid.uuid4().hex

        # Store report in DB (best-effort)
        try:
            await mongodb.get_collection(settings.MONGODB_PREDICTIONS_COLLECTION).insert_one(
                {
                    "report_id": report_id,
                    "prediction": prediction,
                    "confidence": confidence,
                    "probabilities": probabilities,
                    "uncertainty": uncertainty,
                    "triage": triage,
                    "summaries": summaries,
                    "heatmap_url": heatmap_url,
                    "created_at": datetime.utcnow(),
                }
            )
        except Exception as db_err:
            logger.warning(f"Failed to store report: {db_err}")

        return JSONResponse(
            content={
                "report_id": report_id,
                "prediction": prediction,
                "confidence": confidence,
                "probabilities": probabilities,
                "model_used": "ECG-CNN",
                "model_version": 1,
                "processing_time": processing_time,
                "recommendations": recommendations,
                "uncertainty": uncertainty,
                "triage": triage,
                "heatmap_url": heatmap_url,
                "clinician_summary": summaries["clinician_summary"],
                "patient_summary": summaries["patient_summary"],
                "language": summaries["lang"],
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing explainability: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing explainability: {str(e)}")
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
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
