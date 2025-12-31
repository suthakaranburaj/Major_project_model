from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from fastapi import HTTPException, status
from app.db.mongodb import mongodb
from app.models.federated import (
    FederatedConsent, TrainingRequest, PredictionRequest,
    ModelUpdate, FederatedRound, DataUploadRequest
)
from app.ml.federated_trainer import federated_trainer
from app.ml.local_trainer import local_trainer
from app.ml.model_builder import ECGFederatedModel
import numpy as np
import uuid
import json
from bson import ObjectId

class FederatedController:
    
    @staticmethod
    async def update_user_consent(user_id: str, consent_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update user's federated learning consent"""
        
        # Get user document
        user = await mongodb.find_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Update consent
        update_data = {
            "federated_consent": {
                "share_updates": consent_data.get("share_updates", False),
                "receive_updates": consent_data.get("receive_updates", False),
                "last_updated": datetime.now()
            }
        }
        
        await mongodb.update_user(user_id, update_data)
        
        # If user now consents to receive updates, distribute latest global model
        if consent_data.get("receive_updates", False):
            await federated_trainer.distribute_global_model([user_id])
        
        return {
            "message": "Consent updated successfully",
            "consent": update_data["federated_consent"]
        }
    
    @staticmethod
    async def get_user_consent(user_id: str) -> Dict[str, Any]:
        """Get user's federated learning consent"""
        user = await mongodb.find_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        consent = user.get("federated_consent", {})
        return {
            "share_updates": consent.get("share_updates", False),
            "receive_updates": consent.get("receive_updates", False),
            "last_updated": consent.get("last_updated")
        }
    
    @staticmethod
    async def upload_ecg_data(user_id: str, 
                            upload_request: DataUploadRequest,
                            file_path: str,
                            filename: str,
                            file_size: int) -> Dict[str, Any]:
        """Upload ECG data for training"""
        
        # Create data document
        data_doc = {
            "user_id": ObjectId(user_id),
            "filename": filename,
            "file_path": file_path,
            "file_size": file_size,
            "file_type": "image",
            "data_type": upload_request.data_type,
            "label": upload_request.data_label,
            "source": upload_request.data_source,
            "is_public": upload_request.is_public,
            "is_verified": False,
            "metadata": {
                "description": upload_request.description,
                "upload_timestamp": datetime.now()
            },
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        
        # Save to database
        result = await mongodb.get_collection("ecg_data").insert_one(data_doc)
        
        return {
            "data_id": str(result.inserted_id),
            "filename": filename,
            "is_public": upload_request.is_public,
            "message": "Data uploaded successfully"
        }
    
    @staticmethod
    async def train_local_model(user_id: str, 
                               training_request: TrainingRequest) -> Dict[str, Any]:
        """Train local model on user's data"""
        
        # Check if user has consent to share updates
        user = await mongodb.find_user_by_id(user_id)
        consent = user.get("federated_consent", {})
        
        # Train local model
        training_result = await local_trainer.train_local_model(
            user_id=user_id,
            data_ids=training_request.data_ids,
            epochs=training_request.epochs,
            batch_size=training_request.batch_size,
            use_pretrained=training_request.use_pretrained
        )
        
        # If user consents to share, prepare update for federated learning
        if consent.get("share_updates", False):
            update_data = training_result["update_data"]
            
            # Store update for aggregation
            update_doc = {
                "user_id": user_id,
                "update_data": update_data,
                "status": "pending",
                "created_at": datetime.now()
            }
            
            await mongodb.get_collection("federated_updates").insert_one(update_doc)
            
            # Check if we have enough updates for aggregation
            pending_updates = await mongodb.get_collection("federated_updates").count_documents(
                {"status": "pending"}
            )
            
            if pending_updates >= 3:  # Minimum 3 users for federated round
                await FederatedController._run_federated_round()
        
        return {
            "model_id": training_result["model_id"],
            "accuracy": training_result["accuracy"],
            "loss": training_result["loss"],
            "data_samples": training_result["data_samples"],
            "will_share_update": consent.get("share_updates", False),
            "message": "Local training completed"
        }
    
    @staticmethod
    async def _run_federated_round():
        """Run federated learning aggregation round"""
        try:
            # Get all pending updates
            pending_updates = await mongodb.get_collection("federated_updates").find(
                {"status": "pending"}
            ).to_list(length=None)
            
            if len(pending_updates) < 3:
                return
            
            # Extract update data
            updates_data = [update["update_data"] for update in pending_updates]
            
            # Aggregate updates
            aggregated = await federated_trainer.aggregate_updates(updates_data)
            aggregated["source_updates"] = updates_data
            
            # Update global model
            success = await federated_trainer.update_global_model(aggregated)
            
            if success:
                # Mark updates as processed
                update_ids = [update["_id"] for update in pending_updates]
                await mongodb.get_collection("federated_updates").update_many(
                    {"_id": {"$in": update_ids}},
                    {"$set": {"status": "processed", "processed_at": datetime.now()}}
                )
                
                # Distribute updated global model to users who consent to receive
                users_with_consent = await mongodb.get_collection("users").find(
                    {"federated_consent.receive_updates": True}
                ).to_list(length=None)
                
                if users_with_consent:
                    user_ids = [str(user["_id"]) for user in users_with_consent]
                    await federated_trainer.distribute_global_model(user_ids)
            
        except Exception as e:
            print(f"Error in federated round: {e}")
    
    @staticmethod
    async def predict_ecg(user_id: str, 
                         prediction_request: PredictionRequest) -> Dict[str, Any]:
        """Make ECG prediction using specified model"""
        
        model_builder = ECGFederatedModel()
        
        # Preprocess input data
        if isinstance(prediction_request.ecg_data, str):
            # File path
            input_data = model_builder.preprocess_image(prediction_request.ecg_data)
        else:
            # Raw data array
            input_data = np.array(prediction_request.ecg_data)
            if len(input_data.shape) == 2:
                input_data = np.expand_dims(input_data, axis=0)
            if len(input_data.shape) == 3:
                input_data = np.expand_dims(input_data, axis=-1)
                input_data = np.repeat(input_data, 3, axis=-1)
        
        # Choose model type
        if prediction_request.model_type == "global":
            result = await local_trainer.predict(
                model_type="global",
                input_data=input_data
            )
        elif prediction_request.model_type == "local":
            result = await local_trainer.predict(
                model_type="local",
                user_id=user_id,
                input_data=input_data
            )
        else:
            raise HTTPException(
                status_code=400,
                detail="Invalid model type. Use 'global' or 'local'"
            )
        
        # Add recommendations based on confidence
        recommendations = []
        if result["confidence"] < prediction_request.confidence_threshold:
            recommendations.append("Low confidence. Consider expert review.")
        
        if result["prediction"] != "Normal":
            recommendations.append(f"Detected {result['prediction']}. Consult cardiologist.")
        
        result["recommendations"] = recommendations
        
        return result
    
    @staticmethod
    async def get_global_model_info() -> Dict[str, Any]:
        """Get information about global model"""
        global_model = await mongodb.get_collection("federated_models").find_one(
            {"model_type": "global", "is_active": True},
            sort=[("model_version", -1)]
        )
        
        if not global_model:
            return {"message": "No global model available"}
        
        # Get federated rounds
        rounds = await mongodb.get_collection("federated_rounds").find().sort(
            "round_number", -1
        ).limit(10).to_list(length=None)
        
        # Get participants count
        users_with_consent = await mongodb.get_collection("users").count_documents(
            {"federated_consent.share_updates": True}
        )
        
        return {
            "model_name": global_model["model_name"],
            "model_version": global_model["model_version"],
            "accuracy": global_model["accuracy"],
            "loss": global_model["loss"],
            "data_samples": global_model["data_samples"],
            "participants": users_with_consent,
            "last_updated": global_model["updated_at"],
            "recent_rounds": [
                {
                    "round": r["round_number"],
                    "participants": len(r["participants"]),
                    "accuracy": r["avg_accuracy"]
                } for r in rounds
            ]
        }
    
    @staticmethod
    async def get_user_models(user_id: str) -> Dict[str, Any]:
        """Get all models for a user"""
        local_models = await mongodb.get_collection("federated_models").find(
            {"user_id": user_id, "model_type": "local", "is_active": True}
        ).sort("updated_at", -1).to_list(length=None)
        
        user_data = await mongodb.get_collection("ecg_data").find(
            {"user_id": ObjectId(user_id)}
        ).to_list(length=None)
        
        # Get user consent
        user = await mongodb.find_user_by_id(user_id)
        consent = user.get("federated_consent", {})
        
        return {
            "local_models": [
                {
                    "model_id": str(model["_id"]),
                    "model_name": model["model_name"],
                    "accuracy": model["accuracy"],
                    "data_samples": model["data_samples"],
                    "updated_at": model["updated_at"]
                } for model in local_models
            ],
            "data_count": len(user_data),
            "public_data": sum(1 for d in user_data if d.get("is_public", False)),
            "consent": {
                "share_updates": consent.get("share_updates", False),
                "receive_updates": consent.get("receive_updates", False)
            }
        }
    
    @staticmethod
    async def withdraw_consent(user_id: str, consent_type: str) -> Dict[str, Any]:
        """Withdraw specific consent"""
        user = await mongodb.find_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        update_data = {}
        if consent_type == "share":
            update_data["federated_consent.share_updates"] = False
        elif consent_type == "receive":
            update_data["federated_consent.receive_updates"] = False
        else:
            raise HTTPException(status_code=400, detail="Invalid consent type")
        
        update_data["federated_consent.last_updated"] = datetime.now()
        
        await mongodb.update_user(user_id, update_data)
        
        return {
            "message": f"{consent_type} consent withdrawn successfully",
            "consent_updated": datetime.now()
        }

# Create controller instance
federated_controller = FederatedController()