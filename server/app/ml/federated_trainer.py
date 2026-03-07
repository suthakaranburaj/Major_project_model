import tensorflow as tf
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
import copy
import json
from datetime import datetime
import asyncio
from app.db.mongodb import mongodb
from app.ml.model_builder import ECGFederatedModel
import logging

logger = logging.getLogger(__name__)

class FederatedTrainer:
    """Handles federated learning training and aggregation"""
    
    def __init__(self):
        self.model_builder = ECGFederatedModel()
        self.base_model = None
        
    async def initialize_global_model(self) -> Dict[str, Any]:
        """Initialize global model"""
        self.base_model = self.model_builder.build_base_model()
        initial_weights = self.base_model.get_weights()
        
        # Save to database
        model_doc = {
            "model_type": "global",
            "model_name": "ecg_global_v1",
            "model_version": 1,
            "model_weights": self.model_builder.weights_to_dict(initial_weights),
            "accuracy": 0.0,
            "loss": 0.0,
            "epochs_trained": 0,
            "data_samples": 0,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "is_active": True,
            "metadata": {
                "input_shape": [128, 128, 3],
                "num_classes": 5,
                "architecture": "CNN"
            }
        }
        
        # Save to database
        result = await mongodb.get_collection("federated_models").insert_one(model_doc)
        return str(result.inserted_id)
    
    async def aggregate_updates(self, updates: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Federated Averaging (FedAvg) algorithm"""
        if not updates:
            raise ValueError("No updates to aggregate")
        
        # Calculate total samples
        total_samples = sum(update['data_samples'] for update in updates)
        
        # Initialize weighted average
        weighted_sum = None
        first_update = updates[0]
        
        for update in updates:
            weights_delta = self.model_builder.dict_to_weights(update['weights_delta'])
            
            # Scale by number of samples
            scale_factor = update['data_samples'] / total_samples
            
            if weighted_sum is None:
                weighted_sum = [w * scale_factor for w in weights_delta]
            else:
                for i in range(len(weighted_sum)):
                    weighted_sum[i] += weights_delta[i] * scale_factor
        
        return {
            "aggregated_weights": self.model_builder.weights_to_dict(weighted_sum),
            "total_samples": total_samples,
            "participants": len(updates),
            "avg_accuracy": np.mean([u['metrics'].get('accuracy', 0) for u in updates]),
            "avg_loss": np.mean([u['metrics'].get('loss', 0) for u in updates])
        }
    
    async def update_global_model(self, aggregated_update: Dict[str, Any]) -> bool:
        """Update global model with aggregated weights"""
        try:
            # Get current global model
            global_model = await mongodb.get_collection("federated_models").find_one(
                {"model_type": "global", "is_active": True},
                sort=[("model_version", -1)]
            )
            
            if not global_model:
                # Initialize if doesn't exist
                await self.initialize_global_model()
                global_model = await mongodb.get_collection("federated_models").find_one(
                    {"model_type": "global", "is_active": True}
                )
            
            # Update model weights
            current_weights = self.model_builder.dict_to_weights(global_model['model_weights'])
            aggregated_weights = self.model_builder.dict_to_weights(
                aggregated_update['aggregated_weights']
            )
            
            # Apply update (weighted average with current global model)
            alpha = 0.7  # Weight for new update
            new_weights = []
            for w_global, w_new in zip(current_weights, aggregated_weights):
                new_w = w_global * (1 - alpha) + w_new * alpha
                new_weights.append(new_w)
            
            # Create new version
            new_version = global_model['model_version'] + 1
            
            new_model_doc = {
                "model_type": "global",
                "model_name": f"ecg_global_v{new_version}",
                "model_version": new_version,
                "model_weights": self.model_builder.weights_to_dict(new_weights),
                "accuracy": aggregated_update['avg_accuracy'],
                "loss": aggregated_update['avg_loss'],
                "epochs_trained": global_model['epochs_trained'] + 1,
                "data_samples": global_model['data_samples'] + aggregated_update['total_samples'],
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "is_active": True,
                "metadata": {
                    **global_model.get('metadata', {}),
                    "participants": aggregated_update['participants'],
                    "round_samples": aggregated_update['total_samples']
                }
            }
            
            # Deactivate old global model
            await mongodb.get_collection("federated_models").update_one(
                {"_id": global_model['_id']},
                {"$set": {"is_active": False}}
            )
            
            # Save new global model
            await mongodb.get_collection("federated_models").insert_one(new_model_doc)
            
            # Record federated round
            round_doc = {
                "round_number": new_version - 1,  # 0-indexed
                "participants": [update['user_id'] for update in aggregated_update.get('source_updates', [])],
                "avg_accuracy": aggregated_update['avg_accuracy'],
                "avg_loss": aggregated_update['avg_loss'],
                "total_samples": aggregated_update['total_samples'],
                "start_time": datetime.now(),
                "end_time": datetime.now(),
                "status": "completed"
            }
            
            await mongodb.get_collection("federated_rounds").insert_one(round_doc)
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating global model: {e}")
            return False
    
    async def distribute_global_model(self, user_ids: List[str]) -> bool:
        """Distribute updated global model to users who consent to receive"""
        try:
            # Get latest global model
            global_model = await mongodb.get_collection("federated_models").find_one(
                {"model_type": "global", "is_active": True},
                sort=[("model_version", -1)]
            )
            
            if not global_model:
                return False
            
            # Create local model copies for each user
            for user_id in user_ids:
                local_model_doc = {
                    "user_id": user_id,
                    "model_type": "local",
                    "model_name": f"ecg_local_global_v{global_model['model_version']}",
                    "model_version": 1,
                    "model_weights": global_model['model_weights'],
                    "accuracy": global_model['accuracy'],
                    "loss": global_model['loss'],
                    "epochs_trained": 0,
                    "data_samples": 0,
                    "created_at": datetime.now(),
                    "updated_at": datetime.now(),
                    "is_active": True,
                    "metadata": {
                        "source": "global_distribution",
                        "global_version": global_model['model_version']
                    }
                }
                
                # Deactivate user's old local models
                await mongodb.get_collection("federated_models").update_many(
                    {"user_id": user_id, "model_type": "local", "is_active": True},
                    {"$set": {"is_active": False}}
                )
                
                # Save new local model
                await mongodb.get_collection("federated_models").insert_one(local_model_doc)
            
            return True
            
        except Exception as e:
            logger.error(f"Error distributing global model: {e}")
            return False
    
    async def calculate_update_contribution(self, 
                                          user_id: str, 
                                          local_update: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate contribution metrics for a user's update"""
        # Get user's data statistics
        user_data = await mongodb.get_collection("ecg_data").count_documents(
            {"user_id": user_id, "is_public": True}
        )
        
        # Calculate contribution score
        contribution_score = (
            local_update['data_samples'] * 0.4 +
            local_update['metrics'].get('accuracy', 0) * 0.3 +
            local_update['metrics'].get('data_quality', 0.5) * 0.3
        )
        
        return {
            "user_id": user_id,
            "contribution_score": contribution_score,
            "data_samples": local_update['data_samples'],
            "update_quality": local_update['metrics'].get('accuracy', 0),
            "timestamp": datetime.now()
        }

# Global instance
federated_trainer = FederatedTrainer()