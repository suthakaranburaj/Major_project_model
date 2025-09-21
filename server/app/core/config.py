from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    CORS_ORIGINS: list = Field(default=["http://localhost:3000"])
    MODEL_PATH: str = Field(default="app/ml/ecg_model.keras")
    IMG_SIZE: tuple = Field(default=(128, 128))
    
    # class Config:
    #     env_file = ".env"

settings = Settings()