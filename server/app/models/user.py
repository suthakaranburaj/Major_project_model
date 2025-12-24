#app/models/user.py
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from bson import ObjectId
from app.db.mongodb import mongodb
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

    @classmethod
    def __get_pydantic_json_schema__(cls, field_schema):
        # Correct method for Pydantic v2
        field_schema.update(type="string")

# MongoDB User Document
class UserDocument(BaseModel):
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    email: EmailStr
    password_hash: Optional[str] = None  # Null for Google OAuth users
    name: Optional[str] = None
    avatar: Optional[str] = None
    google_id: Optional[str] = None
    is_active: bool = True
    is_verified: bool = False
    email_verified: bool = False
    two_factor_enabled: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(pytz.UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(pytz.UTC))
    last_login: Optional[datetime] = None
    refresh_tokens: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str},
        populate_by_name=True
    )

# Token models
class TokenData(BaseModel):
    user_id: str
    email: Optional[str] = None

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

# User schemas for API
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: EmailStr
    name: Optional[str] = None
    avatar: Optional[str] = None
    is_active: bool
    is_verified: bool
    email_verified: bool
    two_factor_enabled: bool
    created_at: datetime

    model_config = ConfigDict(
        json_encoders={ObjectId: str}
    )

class GoogleLogin(BaseModel):
    token: str

class RefreshTokenRequest(BaseModel):
    refresh_token: str