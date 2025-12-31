from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Request
from fastapi.responses import JSONResponse
from typing import List, Optional
import os
import uuid
from datetime import datetime

from app.api.controllers.federated_controller import federated_controller
from app.api.controllers.auth_controlller import auth_controller
from app.models.federated import (
    TrainingRequest, PredictionRequest, DataUploadRequest,
    FederatedConsent
)
from app.core.config import settings
from app.api.routes.users import get_current_user

router = APIRouter(prefix="/api/v1/federated", tags=["Federated Learning"])

# Ensure upload directory exists
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/consent")
async def update_federated_consent(
    consent_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Update user's federated learning consent preferences"""
    return await federated_controller.update_user_consent(
        str(current_user["_id"]), consent_data
    )

@router.get("/consent")
async def get_federated_consent(
    current_user: dict = Depends(get_current_user)
):
    """Get user's federated learning consent status"""
    return await federated_controller.get_user_consent(str(current_user["_id"]))

@router.post("/upload")
async def upload_ecg_data(
    request: Request,
    file: UploadFile = File(...),
    data_type: str = Form(...),
    data_label: str = Form(...),
    is_public: bool = Form(False),
    description: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    """Upload ECG data for training"""
    
    # Validate file
    if not file.content_type.startswith('image/'):
        raise HTTPException(
            status_code=400,
            detail="Only image files are supported"
        )
    
    # Generate unique filename
    file_ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    # Save file
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)
    
    # Create upload request
    upload_request = DataUploadRequest(
        data_type=data_type,
        data_label=data_label,
        is_public=is_public,
        description=description
    )
    
    # Process upload
    return await federated_controller.upload_ecg_data(
        user_id=str(current_user["_id"]),
        upload_request=upload_request,
        file_path=file_path,
        filename=file.filename,
        file_size=len(content)
    )

@router.post("/train")
async def train_local_model(
    training_request: TrainingRequest,
    current_user: dict = Depends(get_current_user)
):
    """Train local model on user's data"""
    return await federated_controller.train_local_model(
        user_id=str(current_user["_id"]),
        training_request=training_request
    )

@router.post("/predict")
async def predict_ecg(
    prediction_request: PredictionRequest,
    current_user: dict = Depends(get_current_user)
):
    """Make ECG prediction using specified model"""
    return await federated_controller.predict_ecg(
        user_id=str(current_user["_id"]),
        prediction_request=prediction_request
    )

@router.get("/global-model")
async def get_global_model_info():
    """Get information about global federated model"""
    return await federated_controller.get_global_model_info()

@router.get("/my-models")
async def get_my_models(
    current_user: dict = Depends(get_current_user)
):
    """Get user's local models and data"""
    return await federated_controller.get_user_models(str(current_user["_id"]))

@router.post("/consent/withdraw/{consent_type}")
async def withdraw_consent(
    consent_type: str,
    current_user: dict = Depends(get_current_user)
):
    """Withdraw specific consent (share or receive)"""
    return await federated_controller.withdraw_consent(
        user_id=str(current_user["_id"]),
        consent_type=consent_type
    )

@router.get("/contributions")
async def get_contributions(
    current_user: dict = Depends(get_current_user)
):
    """Get user's contribution statistics"""
    # Count user's public data
    public_data_count = await mongodb.get_collection("ecg_data").count_documents({
        "user_id": ObjectId(current_user["_id"]),
        "is_public": True
    })
    
    # Count user's updates
    updates_count = await mongodb.get_collection("federated_updates").count_documents({
        "user_id": str(current_user["_id"]),
        "status": "processed"
    })
    
    # Get user consent
    user = await mongodb.find_user_by_id(str(current_user["_id"]))
    consent = user.get("federated_consent", {})
    
    return {
        "public_data_count": public_data_count,
        "updates_contributed": updates_count,
        "consent_status": {
            "share_updates": consent.get("share_updates", False),
            "receive_updates": consent.get("receive_updates", False)
        },
        "contribution_score": public_data_count * 10 + updates_count * 50
    }

@router.get("/health")
async def federated_health():
    """Check federated learning service health"""
    return {
        "status": "healthy",
        "service": "federated_learning",
        "timestamp": datetime.now().isoformat()
    }