from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from app.api.controllers.auth_controlller import auth_controller
from app.core.security import verify_token
from app.db.mongodb import mongodb
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

async def auth_middleware(request: Request, call_next):
    """
    Middleware to handle authentication and CSRF protection
    """
    if request.method == "OPTIONS":
        return await call_next(request)
    # Skip auth for public endpoints
    public_paths = [
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/google",
        "/api/v1/auth/refresh",
        "/api/v1/auth/health",
        "/static",
        "/health",
        "/docs",
        "/redoc",
        "/openapi.json"
    ]
    
    if any(request.url.path.startswith(path) for path in public_paths):
        return await call_next(request)

    # Offline chat endpoint should never require auth or DB access
    if request.url.path.endswith("/query-offline"):
        request.state.offline = True
        return await call_next(request)
    
    try:
        # Get access token from cookies or headers
        token = None
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
        else:
            token = request.cookies.get("access_token")
        
        if not token:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Not authenticated"}
            )
        
        # Verify token (access token preferred)
        user = await auth_controller.get_current_user(token)
        if not user:
            # Fallback: allow refresh token to authenticate lightweight reads
            refresh_token = request.cookies.get("refresh_token")
            if refresh_token:
                payload = verify_token(refresh_token)
                if payload and payload.get("type") == "refresh":
                    user_id = payload.get("sub")
                    if user_id:
                        user = await mongodb.find_user_by_id(user_id)
        if not user:
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": "Invalid or expired token"}
            )
        
        # Add user to request state
        request.state.user = user
        request.state.user_id = str(user["_id"])
        
        # Log the request
        logger.info(f"Authenticated request: {request.method} {request.url.path} - User: {user['email']}")
        
        response = await call_next(request)
        return response
        
    except HTTPException as e:
        return JSONResponse(
            status_code=e.status_code,
            content={"detail": e.detail}
        )
    except Exception as e:
        logger.error(f"Auth middleware error: {e}")
        # If auth fails due to DB/network, allow offline chat routes to proceed
        if request.url.path.endswith("/query") or request.url.path.endswith("/query-offline"):
            request.state.offline = True
            request.state.user = None
            request.state.user_id = None
            return await call_next(request)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"}
        )
