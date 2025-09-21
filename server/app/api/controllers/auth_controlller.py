from bcrypt import hashpw, gensalt, checkpw
from datetime import datetime
from app.database import users_collection
from app.models.user import UserCreate, User, Token
from app.utils.auth_utils import create_access_token, create_refresh_token, verify_token
from fastapi import HTTPException, status

async def create_user(user: UserCreate):
    # Check if user already exists
    existing_user = await users_collection.find_one({"email": user.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists"
        )
    
    # Hash password
    hashed_password = hashpw(user.password.encode('utf-8'), gensalt())
    
    # Create user document
    user_dict = user.dict()
    user_dict["password"] = hashed_password.decode('utf-8')
    user_dict["created_at"] = user_dict["updated_at"] = datetime.utcnow()
    user_dict["refresh_token"] = None
    
    result = await users_collection.insert_one(user_dict)
    new_user = await users_collection.find_one({"_id": result.inserted_id})
    return User(**new_user)

async def authenticate_user(email: str, password: str):
    user = await users_collection.find_one({"email": email})
    if not user or not checkpw(password.encode('utf-8'), user["password"].encode('utf-8')):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Create tokens
    access_token = create_access_token({"sub": email})
    refresh_token = create_refresh_token({"sub": email})
    
    # Update refresh token in database
    await users_collection.update_one(
        {"email": email},
        {"$set": {"refresh_token": refresh_token, "updated_at": datetime.utcnow()}}
    )
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer"
    )

async def refresh_tokens(refresh_token: str):
    token_data = verify_token(refresh_token)
    if not token_data or not token_data.email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    user = await users_collection.find_one({"email": token_data.email})
    if not user or user.get("refresh_token") != refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    # Create new tokens
    new_access_token = create_access_token({"sub": token_data.email})
    new_refresh_token = create_refresh_token({"sub": token_data.email})
    
    # Update refresh token in database
    await users_collection.update_one(
        {"email": token_data.email},
        {"$set": {"refresh_token": new_refresh_token, "updated_at": datetime.utcnow()}}
    )
    
    return Token(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        token_type="bearer"
    )