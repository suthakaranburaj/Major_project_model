from fastapi import APIRouter, File, UploadFile  # Remove Request import
from app.api.controllers import predict_controller

router = APIRouter()

@router.post("/predict")
async def predict(file: UploadFile = File(...)):  # Remove request parameter
    return await predict_controller.predict(file)  # Only pass file