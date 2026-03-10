from fastapi import APIRouter, File, UploadFile, Form
from app.api.controllers import predict_controller

router = APIRouter()

@router.post("/predict")
async def predict(file: UploadFile = File(...)):  # Remove request parameter
    return await predict_controller.predict(file)  # Only pass file

@router.post("/predict/explain")
async def predict_explain(
    file: UploadFile = File(...),
    confidence_threshold: float = Form(0.7),
    lang: str = Form("en"),
):
    return await predict_controller.predict_with_explain(
        file, confidence_threshold=confidence_threshold, lang=lang
    )
