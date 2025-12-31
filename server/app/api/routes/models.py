
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from typing import List, Optional
import os
import uuid
import json
from datetime import datetime

from app.api.controllers.federated_controller import federated_controller
from app.api.controllers.auth_controlller import auth_controller
from app.models.federated import (
    TrainingRequest, PredictionRequest, DataUploadRequest,
    FederatedConsent, ModelUpdate
)
from app.core.config import settings
from app.api.routes.users import get_current_user
from app.db.mongodb import mongodb
from app.ml.model_builder import ECGFederatedModel
import numpy as np
from bson import ObjectId

router = APIRouter(prefix="/api/v1/models", tags=["Models"])

# Ensure upload directory exists
UPLOAD_DIR = settings.UPLOAD_DIR
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload")
async def upload_ecg_data(
    file: UploadFile = File(...),
    data_type: str = Form("ecg_image"),
    data_label: str = Form("Normal"),
    is_public: bool = Form(False),
    description: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user)
):
    """Upload ECG data for training"""
    
    # Validate file
    if not file.content_type.startswith('image/'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only image files are supported"
        )
    
    # Check file size
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to beginning
    
    if file_size > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds maximum limit of {settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB"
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
        file_size=file_size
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

@router.get("/global")
async def get_global_model_info():
    """Get information about global federated model"""
    return await federated_controller.get_global_model_info()

@router.get("/my-models")
async def get_my_models(
    current_user: dict = Depends(get_current_user)
):
    """Get user's local models and data"""
    return await federated_controller.get_user_models(str(current_user["_id"]))

@router.get("/{model_id}")
async def get_model_details(
    model_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get detailed information about a specific model"""
    try:
        model = await mongodb.get_collection("federated_models").find_one({
            "_id": ObjectId(model_id)
        })
        
        if not model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Model not found"
            )
        
        # Check if user has access to this model
        if model.get("user_id") and str(model["user_id"]) != str(current_user["_id"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to access this model"
            )
        
        # Remove weights from response to reduce payload
        response = {
            "id": str(model["_id"]),
            "model_type": model.get("model_type"),
            "model_name": model.get("model_name"),
            "model_version": model.get("model_version"),
            "accuracy": model.get("accuracy"),
            "loss": model.get("loss"),
            "epochs_trained": model.get("epochs_trained", 0),
            "data_samples": model.get("data_samples", 0),
            "created_at": model.get("created_at"),
            "updated_at": model.get("updated_at"),
            "metadata": model.get("metadata", {})
        }
        
        return response
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving model: {str(e)}"
        )

@router.delete("/{model_id}")
async def delete_model(
    model_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a user's local model"""
    try:
        # Find the model
        model = await mongodb.get_collection("federated_models").find_one({
            "_id": ObjectId(model_id)
        })
        
        if not model:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Model not found"
            )
        
        # Check if user owns this model
        if str(model.get("user_id")) != str(current_user["_id"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only delete your own models"
            )
        
        # Soft delete (set is_active to False)
        result = await mongodb.get_collection("federated_models").update_one(
            {"_id": ObjectId(model_id)},
            {"$set": {"is_active": False}}
        )
        
        if result.modified_count > 0:
            return {
                "message": "Model deleted successfully",
                "model_id": model_id
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete model"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting model: {str(e)}"
        )

@router.get("/data/my-data")
async def get_my_data(
    current_user: dict = Depends(get_current_user),
    limit: int = 50,
    skip: int = 0
):
    """Get user's uploaded ECG data"""
    try:
        user_id = ObjectId(current_user["_id"])
        
        # Get total count
        total_count = await mongodb.get_collection("ecg_data").count_documents({
            "user_id": user_id
        })
        
        # Get data with pagination
        cursor = mongodb.get_collection("ecg_data").find({
            "user_id": user_id
        }).sort("created_at", -1).skip(skip).limit(limit)
        
        data_list = await cursor.to_list(length=limit)
        
        # Format response
        formatted_data = []
        for data in data_list:
            formatted_data.append({
                "id": str(data["_id"]),
                "filename": data.get("filename"),
                "file_type": data.get("file_type"),
                "data_type": data.get("data_type"),
                "label": data.get("label"),
                "is_public": data.get("is_public", False),
                "is_verified": data.get("is_verified", False),
                "file_size": data.get("file_size"),
                "created_at": data.get("created_at"),
                "metadata": data.get("metadata", {})
            })
        
        return {
            "data": formatted_data,
            "total": total_count,
            "limit": limit,
            "skip": skip,
            "has_more": (skip + limit) < total_count
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving data: {str(e)}"
        )

@router.delete("/data/{data_id}")
async def delete_data(
    data_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete user's ECG data"""
    try:
        user_id = ObjectId(current_user["_id"])
        
        # Find the data
        data = await mongodb.get_collection("ecg_data").find_one({
            "_id": ObjectId(data_id),
            "user_id": user_id
        })
        
        if not data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Data not found or you don't have permission to delete it"
            )
        
        # Delete file from filesystem if exists
        file_path = data.get("file_path")
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as e:
                print(f"Warning: Could not delete file {file_path}: {e}")
        
        # Delete from database
        result = await mongodb.get_collection("ecg_data").delete_one({
            "_id": ObjectId(data_id),
            "user_id": user_id
        })
        
        if result.deleted_count > 0:
            return {
                "message": "Data deleted successfully",
                "data_id": data_id
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete data"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting data: {str(e)}"
        )

@router.post("/data/{data_id}/toggle-public")
async def toggle_data_public(
    data_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Toggle whether data is public for federated learning"""
    try:
        user_id = ObjectId(current_user["_id"])
        
        # Find the data
        data = await mongodb.get_collection("ecg_data").find_one({
            "_id": ObjectId(data_id),
            "user_id": user_id
        })
        
        if not data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Data not found"
            )
        
        # Toggle is_public
        new_public_status = not data.get("is_public", False)
        
        result = await mongodb.get_collection("ecg_data").update_one(
            {
                "_id": ObjectId(data_id),
                "user_id": user_id
            },
            {
                "$set": {
                    "is_public": new_public_status,
                    "updated_at": datetime.now()
                }
            }
        )
        
        if result.modified_count > 0:
            return {
                "message": f"Data marked as {'public' if new_public_status else 'private'}",
                "data_id": data_id,
                "is_public": new_public_status
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update data"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating data: {str(e)}"
        )

@router.get("/classes")
async def get_available_classes():
    """Get available ECG arrhythmia classes"""
    model_builder = ECGFederatedModel()
    class_names = model_builder.get_class_names()
    
    return {
        "classes": [
            {"id": class_id, "name": class_name}
            for class_id, class_name in class_names.items()
        ],
        "total_classes": len(class_names)
    }

@router.get("/statistics/contributions")
async def get_contribution_statistics(
    current_user: dict = Depends(get_current_user)
):
    """Get user's contribution statistics to federated learning"""
    try:
        user_id = str(current_user["_id"])
        
        # Count public data
        public_data_count = await mongodb.get_collection("ecg_data").count_documents({
            "user_id": ObjectId(user_id),
            "is_public": True
        })
        
        # Count total data
        total_data_count = await mongodb.get_collection("ecg_data").count_documents({
            "user_id": ObjectId(user_id)
        })
        
        # Count model updates contributed
        updates_count = await mongodb.get_collection("federated_updates").count_documents({
            "user_id": user_id,
            "status": "processed"
        })
        
        # Get user's active local models
        local_models = await mongodb.get_collection("federated_models").find({
            "user_id": user_id,
            "model_type": "local",
            "is_active": True
        }).to_list(length=None)
        
        total_samples_trained = sum(model.get("data_samples", 0) for model in local_models)
        
        # Calculate contribution score
        contribution_score = (
            public_data_count * 10 +
            updates_count * 50 +
            total_samples_trained * 0.1
        )
        
        return {
            "public_data_count": public_data_count,
            "total_data_count": total_data_count,
            "updates_contributed": updates_count,
            "local_models_count": len(local_models),
            "total_samples_trained": total_samples_trained,
            "contribution_score": contribution_score,
            "contribution_level": _get_contribution_level(contribution_score)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving statistics: {str(e)}"
        )

def _get_contribution_level(score: float) -> str:
    """Determine contribution level based on score"""
    if score >= 1000:
        return "Expert Contributor"
    elif score >= 500:
        return "Advanced Contributor"
    elif score >= 200:
        return "Active Contributor"
    elif score >= 50:
        return "Contributor"
    else:
        return "New Contributor"

@router.get("/health")
async def models_health():
    """Check models service health"""
    return {
        "status": "healthy",
        "service": "models",
        "upload_dir_exists": os.path.exists(UPLOAD_DIR),
        "max_upload_size": f"{settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB",
        "timestamp": datetime.now().isoformat()
    }