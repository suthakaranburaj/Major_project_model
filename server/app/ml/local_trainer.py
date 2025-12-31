import tensorflow as tf
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
import os
import cv2
from PIL import Image
from app.ml.model_builder import ECGFederatedModel
import logging
from app.db.mongodb import mongodb

logger = logging.getLogger(__name__)

class LocalTrainer:
    """Handles local model training on user's data"""
    
    def __init__(self):
        self.model_builder = ECGFederatedModel()
    
    async def train_local_model(self, 
                              user_id: str,
                              data_ids: List[str],
                              epochs: int = 5,
                              batch_size: int = 32,
                              use_pretrained: bool = True) -> Dict[str, Any]:
        """Train local model on user's data"""
        
        # Get user's data
        data_docs = []
        for data_id in data_ids:
            doc = await mongodb.get_collection("ecg_data").find_one(
                {"_id": data_id, "user_id": user_id}
            )
            if doc:
                data_docs.append(doc)
        
        if not data_docs:
            raise ValueError("No data found for training")
        
        # Load and preprocess data
        X_train, y_train = [], []
        class_names = self.model_builder.get_class_names()
        
        for doc in data_docs:
            try:
                # Load image
                img = self.model_builder.preprocess_image(doc['file_path'])
                X_train.append(img[0])  # Remove batch dimension
                
                # Convert label to one-hot
                label_idx = list(class_names.keys())[list(class_names.values()).index(doc['label'])]
                y_one_hot = tf.keras.utils.to_categorical(label_idx, len(class_names))
                y_train.append(y_one_hot)
                
            except Exception as e:
                logger.warning(f"Error loading data {doc['_id']}: {e}")
                continue
        
        if len(X_train) == 0:
            raise ValueError("No valid data for training")
        
        X_train = np.array(X_train)
        y_train = np.array(y_train)
        
        # Create or load model
        if use_pretrained:
            # Get latest global model
            global_model = await mongodb.get_collection("federated_models").find_one(
                {"model_type": "global", "is_active": True},
                sort=[("model_version", -1)]
            )
            
            if global_model:
                # Build model with global weights
                model = self.model_builder.build_base_model()
                global_weights = self.model_builder.dict_to_weights(global_model['model_weights'])
                model.set_weights(global_weights)
            else:
                # Build fresh model
                model = self.model_builder.build_base_model()
        else:
            # Build fresh model
            model = self.model_builder.build_base_model()
        
        # Train model
        history = model.fit(
            X_train, y_train,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=0.2,
            verbose=0
        )
        
        # Get final metrics
        final_accuracy = history.history['accuracy'][-1]
        final_loss = history.history['loss'][-1]
        
        # Get model weights
        model_weights = model.get_weights()
        
        # Calculate weights delta (difference from initial)
        if use_pretrained and global_model:
            initial_weights = self.model_builder.dict_to_weights(global_model['model_weights'])
            weights_delta = [new - old for new, old in zip(model_weights, initial_weights)]
        else:
            weights_delta = model_weights
        
        # Create local model document
        local_model_doc = {
            "user_id": user_id,
            "model_type": "local",
            "model_name": f"ecg_local_user_{user_id}",
            "model_version": 1,
            "model_weights": self.model_builder.weights_to_dict(model_weights),
            "accuracy": float(final_accuracy),
            "loss": float(final_loss),
            "epochs_trained": epochs,
            "data_samples": len(X_train),
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "is_active": True,
            "metadata": {
                "training_data": data_ids,
                "batch_size": batch_size,
                "validation_accuracy": float(history.history.get('val_accuracy', [0])[-1]),
                "data_quality": self._calculate_data_quality(X_train)
            }
        }
        
        # Save to database
        result = await mongodb.get_collection("federated_models").insert_one(local_model_doc)
        
        # Prepare update for federated learning
        update_data = {
            "user_id": user_id,
            "model_name": local_model_doc["model_name"],
            "model_version": local_model_doc["model_version"],
            "weights_delta": self.model_builder.weights_to_dict(weights_delta),
            "data_samples": len(X_train),
            "metrics": {
                "accuracy": float(final_accuracy),
                "loss": float(final_loss),
                "data_quality": local_model_doc["metadata"]["data_quality"]
            },
            "timestamp": datetime.now()
        }
        
        return {
            "model_id": str(result.inserted_id),
            "accuracy": final_accuracy,
            "loss": final_loss,
            "data_samples": len(X_train),
            "update_data": update_data
        }
    
    def _calculate_data_quality(self, data: np.ndarray) -> float:
        """Calculate quality score for training data"""
        if len(data) == 0:
            return 0.0
        
        # Calculate basic statistics
        mean_val = np.mean(data)
        std_val = np.std(data)
        
        # Simple quality heuristic
        if std_val < 0.01:  # Too little variation
            quality = 0.3
        elif std_val > 0.5:  # Too much variation
            quality = 0.5
        else:
            quality = 0.8
        
        # Adjust for data size
        size_factor = min(len(data) / 100, 1.0)  # Normalize to 100 samples
        quality *= size_factor
        
        return float(quality)
    
    async def predict(self, 
                     model_type: str,
                     model_id: Optional[str] = None,
                     user_id: Optional[str] = None,
                     input_data: np.ndarray = None) -> Dict[str, Any]:
        """Make prediction using specified model"""
        
        # Get model
        if model_type == "global":
            model_doc = await mongodb.get_collection("federated_models").find_one(
                {"model_type": "global", "is_active": True},
                sort=[("model_version", -1)]
            )
        elif model_type == "local" and user_id:
            model_doc = await mongodb.get_collection("federated_models").find_one(
                {"user_id": user_id, "model_type": "local", "is_active": True},
                sort=[("model_version", -1)]
            )
        elif model_id:
            model_doc = await mongodb.get_collection("federated_models").find_one(
                {"_id": model_id}
            )
        else:
            raise ValueError("Invalid model specification")
        
        if not model_doc:
            raise ValueError("Model not found")
        
        # Build model and load weights
        model = self.model_builder.build_base_model()
        weights = self.model_builder.dict_to_weights(model_doc['model_weights'])
        model.set_weights(weights)
        
        # Make prediction
        predictions = model.predict(input_data, verbose=0)
        
        # Get class probabilities
        class_names = self.model_builder.get_class_names()
        probabilities = {}
        for i, prob in enumerate(predictions[0]):
            probabilities[class_names[i]] = float(prob)
        
        # Get top prediction
        pred_idx = np.argmax(predictions[0])
        confidence = float(predictions[0][pred_idx])
        
        return {
            "prediction": class_names[pred_idx],
            "confidence": confidence,
            "probabilities": probabilities,
            "model_used": model_doc['model_name'],
            "model_version": model_doc['model_version']
        }

# Global instance
local_trainer = LocalTrainer()