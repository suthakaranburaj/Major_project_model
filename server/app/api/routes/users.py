#app/api/routes/users.py
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.api.controllers.auth_controlller import auth_controller
from app.models.user import (
    UserCreate, 
    UserLogin, 
    UserResponse,
    GoogleLogin,
    RefreshTokenRequest
)
from app.core.security import generate_csrf_token
from app.core.config import settings

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
security = HTTPBearer(auto_error=False)

# Dependency to get current user from cookies or headers
async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Get current user from access token in cookies or Authorization header
    """
    # Try to get token from Authorization header first
    token = None
    if credentials:
        token = credentials.credentials
    else:
        # Fall back to cookies
        token = request.cookies.get("access_token")
    
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = await auth_controller.get_current_user(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user

# Dependency to verify CSRF token for state-changing operations
async def verify_csrf_token(request: Request):
    """
    Verify CSRF token for POST, PUT, PATCH, DELETE requests
    """
    if request.method in ["GET", "HEAD", "OPTIONS"]:
        return True
    
    csrf_header = request.headers.get("X-CSRF-Token")
    csrf_cookie = request.cookies.get("csrf_token")
    
    if not csrf_header or not csrf_cookie or csrf_header != csrf_cookie:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid CSRF token"
        )
    
    return True

@router.post("/register", response_model=dict)
async def register(
    user_data: UserCreate,
    response: Response,
    request: Request
):
    """
    Register a new user
    """
    user, access_token, refresh_token = await auth_controller.register(user_data)
    
    # Generate CSRF token
    csrf_token = generate_csrf_token()
    
    # Set cookies
    auth_controller.set_auth_cookies(response, access_token, refresh_token, csrf_token)
    
    return {
        "user": user,
        "access_token": access_token,
        "refresh_token": refresh_token,
        "csrf_token": csrf_token,
        "message": "Registration successful"
    }

@router.post("/login", response_model=dict)
async def login(
    login_data: UserLogin,
    response: Response,
    request: Request
):
    """
    Login with email and password
    """
    user, access_token, refresh_token = await auth_controller.login(login_data)
    
    # Generate CSRF token
    csrf_token = generate_csrf_token()
    
    # Set cookies
    auth_controller.set_auth_cookies(response, access_token, refresh_token, csrf_token)
    
    return {
        "user": user,
        "access_token": access_token,
        "refresh_token": refresh_token,
        "csrf_token": csrf_token,
        "message": "Login successful"
    }

@router.post("/google", response_model=dict)
async def google_login(
    google_data: GoogleLogin,
    response: Response,
    request: Request
):
    """
    Login or register with Google OAuth
    """
    user, access_token, refresh_token = await auth_controller.google_login(google_data)
    
    # Generate CSRF token
    csrf_token = generate_csrf_token()
    
    # Set cookies
    auth_controller.set_auth_cookies(response, access_token, refresh_token, csrf_token)
    
    return {
        "user": user,
        "access_token": access_token,
        "refresh_token": refresh_token,
        "csrf_token": csrf_token,
        "message": "Google login successful"
    }

@router.post("/refresh", response_model=dict)
async def refresh_tokens(
    response: Response,
    request: Request
):
    """
    Refresh access token using refresh token from cookies
    """
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token not found"
        )
    
    access_token, new_refresh_token = await auth_controller.refresh_tokens(refresh_token)
    
    # Generate new CSRF token
    csrf_token = generate_csrf_token()
    
    # Update cookies
    auth_controller.set_auth_cookies(response, access_token, new_refresh_token, csrf_token)
    
    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "csrf_token": csrf_token,
        "message": "Tokens refreshed successfully"
    }

@router.post("/logout")
async def logout(
    response: Response,
    request: Request,
    current_user: dict = Depends(get_current_user)
):
    """
    Logout current user
    """
    refresh_token = request.cookies.get("refresh_token")
    if refresh_token:
        await auth_controller.logout(str(current_user["_id"]), refresh_token)
    
    # Clear cookies
    auth_controller.clear_auth_cookies(response)
    
    return {"message": "Logout successful"}

@router.post("/logout/all")
async def logout_all(
    response: Response,
    current_user: dict = Depends(get_current_user),
    csrf_verified: bool = Depends(verify_csrf_token)
):
    """
    Logout from all devices
    """
    await auth_controller.logout_all(str(current_user["_id"]))
    
    # Clear cookies
    auth_controller.clear_auth_cookies(response)
    
    return {"message": "Logged out from all devices"}

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: dict = Depends(get_current_user)
):
    """
    Get current user information
    """
    return UserResponse(
        id=str(current_user["_id"]),
        email=current_user["email"],
        name=current_user.get("name"),
        avatar=current_user.get("avatar"),
        is_active=current_user.get("is_active", True),
        is_verified=current_user.get("is_verified", False),
        email_verified=current_user.get("email_verified", False),
        two_factor_enabled=current_user.get("two_factor_enabled", False),
        created_at=current_user.get("created_at")
    )

@router.get("/csrf-token")
async def get_csrf_token(
    response: Response,
    current_user: dict = Depends(get_current_user)
):
    """
    Get a new CSRF token
    """
    csrf_token = generate_csrf_token()
    
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
        domain=settings.COOKIE_DOMAIN,
        secure=settings.COOKIE_SECURE,
        httponly=False,
        samesite=settings.COOKIE_SAME_SITE
    )
    
    return {"csrf_token": csrf_token}

# Health check endpoint
@router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "authentication"}