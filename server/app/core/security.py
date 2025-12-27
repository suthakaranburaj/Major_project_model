#app/core/security.py
import httpx
import asyncio
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.core.config import settings
import secrets
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from google.auth.exceptions import GoogleAuthError

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT token utilities
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def create_refresh_token(data: dict) -> str:
    """
    Create a JWT refresh token
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify and decode a JWT token
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None

def get_password_hash(password: str) -> str:
    """
    Hash a password
    """
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash
    """
    return pwd_context.verify(plain_password, hashed_password)

async def verify_google_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify Google OAuth token and return user info
    """
    if not token:
        return None
    
    # Try to verify as ID token first (JWT with 3 segments)
    if token.count('.') == 2:
        try:
            # Run synchronous Google auth in thread pool
            loop = asyncio.get_event_loop()
            idinfo = await loop.run_in_executor(
                None,
                lambda: id_token.verify_oauth2_token(
                    token, 
                    google_requests.Request(), 
                    settings.GOOGLE_CLIENT_ID
                )
            )
            
            if idinfo['iss'] not in ['accounts.google.com', 'https://accounts.google.com']:
                return None
            
            return {
                "email": idinfo.get("email"),
                "name": idinfo.get("name"),
                "picture": idinfo.get("picture"),
                "google_id": idinfo.get("sub"),
                "email_verified": idinfo.get("email_verified", False)
            }
        except Exception as e:
            print(f"Google ID token verification failed: {e}")
            # Fall through to access token verification
    
    # If not an ID token or verification failed, try as access token
    try:
        return await verify_google_access_token(token)
    except Exception as e:
        print(f"Google access token verification error: {e}")
        return None

async def verify_google_access_token(access_token: str) -> Optional[Dict[str, Any]]:
    """
    Verify Google OAuth access token by calling Google's userinfo endpoint
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Get user info using access token
            response = await client.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                headers={"Authorization": f"Bearer {access_token}"}
            )
            
            if response.status_code == 200:
                userinfo = response.json()
                return {
                    "email": userinfo.get('email'),
                    "name": userinfo.get('name', ''),
                    "picture": userinfo.get('picture', ''),
                    "google_id": userinfo.get('sub'),
                    "email_verified": userinfo.get('email_verified', False)
                }
            else:
                print(f"Google API returned status {response.status_code}: {response.text}")
                return None
    except Exception as e:
        print(f"Error verifying Google access token: {e}")
        return None

def generate_csrf_token() -> str:
    """
    Generate a CSRF token
    """
    return secrets.token_hex(32)