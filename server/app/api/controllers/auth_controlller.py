#app/api/controllers/auth_controlller.py
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple
from fastapi import HTTPException, status, Response
from app.db.mongodb import mongodb
from app.core.security import (
    create_access_token, 
    create_refresh_token, 
    verify_token,
    get_password_hash, 
    verify_password,
    verify_google_token,
    generate_csrf_token
)
from app.models.user import (
    UserDocument, 
    UserCreate, 
    UserLogin, 
    UserResponse,
    GoogleLogin,
    RefreshTokenRequest
)
from app.core.config import settings
import pytz
from bson import ObjectId

class AuthController:
    
    @staticmethod
    async def register(user_data: UserCreate) -> Tuple[Dict[str, Any], str, str]:
        """
        Register a new user
        """
        # Check if user already exists
        existing_user = await mongodb.find_user_by_email(user_data.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists"
            )
        
        # Hash password
        password_hash = get_password_hash(user_data.password)
        
        # Create user document
        user_doc = UserDocument(
            email=user_data.email,
            password_hash=password_hash,
            name=user_data.name,
            created_at=datetime.now(pytz.UTC),
            updated_at=datetime.now(pytz.UTC)
        )
        
        # Save to database
        user_dict = user_doc.dict(by_alias=True)
        user_dict.pop('_id', None)  # Remove id for insertion
        
        created_user = await mongodb.create_user(user_dict)
        
        # Create tokens
        access_token = create_access_token(
            data={"sub": str(created_user["_id"]), "email": user_data.email}
        )
        refresh_token = create_refresh_token(
            data={"sub": str(created_user["_id"])}
        )
        
        # Store refresh token
        await mongodb.add_refresh_token(str(created_user["_id"]), refresh_token)
        
        user_response = UserResponse(
            id=str(created_user["_id"]),
            email=created_user["email"],
            name=created_user.get("name"),
            avatar=created_user.get("avatar"),
            is_active=created_user.get("is_active", True),
            is_verified=created_user.get("is_verified", False),
            email_verified=created_user.get("email_verified", False),
            two_factor_enabled=created_user.get("two_factor_enabled", False),
            created_at=created_user.get("created_at")
        )
        
        return user_response.dict(), access_token, refresh_token
    
    @staticmethod
    async def login(login_data: UserLogin) -> Tuple[Dict[str, Any], str, str]:
        """
        Login user with email and password
        """
        # Find user
        user = await mongodb.find_user_by_email(login_data.email)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password"
            )
        
        # Check if user is active
        if not user.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated"
            )
        
        # Verify password
        if not user.get("password_hash"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Please use Google login for this account"
            )
        
        if not verify_password(login_data.password, user["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password"
            )
        
        # Update last login
        await mongodb.update_user(
            str(user["_id"]),
            {"last_login": datetime.now(pytz.UTC)}
        )
        
        # Create tokens
        access_token = create_access_token(
            data={"sub": str(user["_id"]), "email": user["email"]}
        )
        refresh_token = create_refresh_token(
            data={"sub": str(user["_id"])}
        )
        
        # Store refresh token
        await mongodb.add_refresh_token(str(user["_id"]), refresh_token)
        
        user_response = UserResponse(
            id=str(user["_id"]),
            email=user["email"],
            name=user.get("name"),
            avatar=user.get("avatar"),
            is_active=user.get("is_active", True),
            is_verified=user.get("is_verified", False),
            email_verified=user.get("email_verified", False),
            two_factor_enabled=user.get("two_factor_enabled", False),
            created_at=user.get("created_at")
        )
        
        return user_response.dict(), access_token, refresh_token
    
    @staticmethod
    async def google_login(google_data: GoogleLogin) -> Tuple[Dict[str, Any], str, str]:
        """
        Login or register user with Google OAuth
        """
        # Verify Google token - NOW AWAITED
        google_info = await verify_google_token(google_data.token)
        if not google_info:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid Google token"
            )
        
        # Rest of the method remains the same...
        # Check if user exists by Google ID
        user = await mongodb.find_user_by_google_id(google_info["google_id"])
        
        if not user:
            # Check if user exists by email
            user = await mongodb.find_user_by_email(google_info["email"])
            
            if user:
                # Link Google account to existing user
                await mongodb.update_user(
                    str(user["_id"]),
                    {
                        "google_id": google_info["google_id"],
                        "avatar": google_info.get("picture"),
                        "email_verified": google_info.get("email_verified", False),
                        "updated_at": datetime.now(pytz.UTC)
                    }
                )
            else:
                # Create new user
                user_doc = UserDocument(
                    email=google_info["email"],
                    name=google_info.get("name"),
                    avatar=google_info.get("picture"),
                    google_id=google_info["google_id"],
                    email_verified=google_info.get("email_verified", False),
                    created_at=datetime.now(pytz.UTC),
                    updated_at=datetime.now(pytz.UTC)
                )
                
                user_dict = user_doc.dict(by_alias=True)
                user_dict.pop('_id', None)
                user = await mongodb.create_user(user_dict)
        else:
            # Update last login for existing user
            await mongodb.update_user(
                str(user["_id"]),
                {"last_login": datetime.now(pytz.UTC)}
            )
        
        # Check if user is active
        if not user.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated"
            )
        
        # Create tokens
        access_token = create_access_token(
            data={"sub": str(user["_id"]), "email": user["email"]}
        )
        refresh_token = create_refresh_token(
            data={"sub": str(user["_id"])}
        )
        
        # Store refresh token
        await mongodb.add_refresh_token(str(user["_id"]), refresh_token)
        
        user_response = UserResponse(
            id=str(user["_id"]),
            email=user["email"],
            name=user.get("name"),
            avatar=user.get("avatar"),
            is_active=user.get("is_active", True),
            is_verified=user.get("is_verified", False),
            email_verified=user.get("email_verified", False),
            two_factor_enabled=user.get("two_factor_enabled", False),
            created_at=user.get("created_at")
        )
        
        return user_response.dict(), access_token, refresh_token
    
    @staticmethod
    async def refresh_tokens(refresh_token: str) -> Tuple[str, str]:
        """
        Refresh access token using refresh token
        """
        # Verify refresh token
        payload = verify_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        # Check if user exists
        user = await mongodb.find_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        # Check if refresh token is in user's valid tokens
        if refresh_token not in user.get("refresh_tokens", []):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is invalid or expired"
            )
        
        # Create new tokens
        new_access_token = create_access_token(
            data={"sub": user_id, "email": user["email"]}
        )
        new_refresh_token = create_refresh_token(
            data={"sub": user_id}
        )
        
        # Update refresh tokens
        await mongodb.remove_refresh_token(user_id, refresh_token)
        await mongodb.add_refresh_token(user_id, new_refresh_token)
        
        return new_access_token, new_refresh_token
    
    @staticmethod
    async def logout(user_id: str, refresh_token: str):
        """
        Logout user by removing refresh token
        """
        if refresh_token:
            await mongodb.remove_refresh_token(user_id, refresh_token)
    
    @staticmethod
    async def logout_all(user_id: str):
        """
        Logout user from all devices
        """
        await mongodb.remove_all_refresh_tokens(user_id)
    
    @staticmethod
    def set_auth_cookies(
        response: Response,
        access_token: str,
        refresh_token: str,
        csrf_token: str = None
    ):
        """
        Set authentication cookies
        """
        # Access token cookie (short-lived)
        response.set_cookie(
            key="access_token",
            value=access_token,
            max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            path="/",
            domain=settings.COOKIE_DOMAIN,
            secure=settings.COOKIE_SECURE,
            httponly=settings.COOKIE_HTTP_ONLY,
            samesite=settings.COOKIE_SAME_SITE
        )
        
        # Refresh token cookie (long-lived, httpOnly)
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
            path="/",
            domain=settings.COOKIE_DOMAIN,
            secure=settings.COOKIE_SECURE,
            httponly=True,  # Always httpOnly for refresh token
            samesite=settings.COOKIE_SAME_SITE
        )
        
        # CSRF token cookie (not httpOnly, accessible by frontend)
        if csrf_token:
            response.set_cookie(
                key="csrf_token",
                value=csrf_token,
                max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
                path="/",
                domain=settings.COOKIE_DOMAIN,
                secure=settings.COOKIE_SECURE,
                httponly=False,  # Accessible by JavaScript
                samesite=settings.COOKIE_SAME_SITE
            )
    
    @staticmethod
    def clear_auth_cookies(response: Response):
        """
        Clear authentication cookies
        """
        cookies_to_clear = ["access_token", "refresh_token", "csrf_token"]
        for cookie in cookies_to_clear:
            response.delete_cookie(
                key=cookie,
                path="/",
                domain=settings.COOKIE_DOMAIN
            )
    
    @staticmethod
    async def get_current_user(token: str) -> Dict[str, Any]:
        """
        Get current user from token
        """
        if not token:
            return None
        
        payload = verify_token(token)
        if not payload or payload.get("type") != "access":
            return None
        
        user_id = payload.get("sub")
        if not user_id:
            return None
        
        user = await mongodb.find_user_by_id(user_id)
        if not user or not user.get("is_active", True):
            return None
        
        return user

# Create controller instance
auth_controller = AuthController()