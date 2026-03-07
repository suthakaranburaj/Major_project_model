from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from bson import ObjectId
import pytz

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

class FederatedConsent(BaseModel):
    """User consent preferences for federated learning"""
    share_updates: bool = Field(default=False)
    receive_updates: bool = Field(default=False)
    last_updated: datetime = Field(default_factory=lambda: datetime.now(pytz.UTC))

class FederatedModel(BaseModel):
    """Base federated model"""
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    model_type: str  # 'global', 'local', 'aggregated'
    model_name: str
    model_version: int = 1
    model_weights: Dict[str, Any]
    accuracy: Optional[float] = None
    loss: Optional[float] = None
    epochs_trained: int = 0
    data_samples: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(pytz.UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(pytz.UTC))
    is_active: bool = True
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str}
    )

class ModelUpdate(BaseModel):
    """Local model update for federated learning"""
    user_id: str
    model_name: str
    model_version: int
    weights_delta: Dict[str, Any]
    data_samples: int
    metrics: Dict[str, float]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(pytz.UTC))

class FederatedRound(BaseModel):
    """Federated learning round"""
    round_number: int
    participants: List[str]  # user_ids
    avg_accuracy: float
    avg_loss: float
    total_samples: int
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str = "pending"  # pending, in_progress, completed, failed

class TrainingRequest(BaseModel):
    """Request to train local model"""
    data_ids: List[str]
    epochs: int = Field(default=5, ge=1, le=50)
    batch_size: int = Field(default=32, ge=8, le=256)
    use_pretrained: bool = True

class PredictionRequest(BaseModel):
    """Request for ECG prediction"""
    ecg_data: Union[List[List[float]], str]  # raw data or image path
    model_type: str = "global"  # 'global', 'local', or 'personalized'
    confidence_threshold: float = 0.7

class PredictionResult(BaseModel):
    """Prediction result"""
    prediction: str
    confidence: float
    probabilities: Dict[str, float]
    model_used: str
    model_version: int
    processing_time: float
    recommendations: Optional[List[str]] = None

class DataUploadRequest(BaseModel):
    """ECG data upload request"""
    data_type: str  # 'image', 'signal', 'tabular'
    data_label: str  # arrhythmia class
    data_source: Optional[str] = None
    is_public: bool = False  # Share for federated learning
    description: Optional[str] = None