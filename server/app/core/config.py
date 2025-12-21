# app/core/config.py
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from typing import List, Tuple, Optional
import json

class Settings(BaseSettings):
    # FastAPI settings
    SECRET_KEY: str = Field(default="")
    CLIENT_PORT: str = Field(default="3000")
    SERVER_PORT: str = Field(default="8000")
    
    # CORS settings
    CORS_ORIGINS: List[str] = Field(default=["http://localhost:3000"])
    
    # ML Model settings
    MODEL_PATH: str = Field(default="app/ml/ecg_model.keras")
    IMG_SIZE: Tuple[int, int] = Field(default=(128, 128))
    
    # MongoDB settings
    MONGODB_URL: str = Field(default="mongodb://localhost:27017")
    MONGODB_DATABASE: str = Field(default="Major_Project")
    MONGODB_USERS_COLLECTION: str = Field(default="users")
    MONGODB_PREDICTIONS_COLLECTION: str = Field(default="predictions")
    MONGODB_MODELS_COLLECTION: str = Field(default="models")
    
    # Cloudinary settings
    CLOUDINARY_CLOUD_NAME: str = Field(default="")
    CLOUDINARY_API_KEY: str = Field(default="")
    CLOUDINARY_API_SECRET: str = Field(default="")
    
    # Razorpay settings
    RAZORPAY_KEY_ID: str = Field(default="")
    RAZORPAY_KEY_SECRET: str = Field(default="")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # Ignore any extra fields in .env
    
    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS_ORIGINS from string to list"""
        if isinstance(v, str):
            try:
                # Try to parse as JSON array
                return json.loads(v)
            except json.JSONDecodeError:
                # Parse as comma-separated string
                if v:
                    return [origin.strip() for origin in v.split(",")]
                return []
        return v
    
    @field_validator("IMG_SIZE", mode="before")
    @classmethod
    def parse_img_size(cls, v):
        """Parse IMG_SIZE from string to tuple"""
        if isinstance(v, str):
            try:
                # Remove parentheses and split
                v = v.strip("()")
                return tuple(map(int, v.split(",")))
            except (ValueError, AttributeError):
                return (128, 128)
        return v

# Create settings instance
settings = Settings()