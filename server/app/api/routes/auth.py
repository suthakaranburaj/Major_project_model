from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordRequestForm
from app.models.user import UserCreate, Token
from app.api.controllers.auth_controlller import create_user, authenticate_user, refresh_tokens
from app.utils.utils import send_response, StatusType

router = APIRouter()

@router.post("/register", response_model=dict)
async def register(user: UserCreate):
    new_user = await create_user(user)
    return send_response(
        data=new_user.model_dump(mode="json"),
        message="User created successfully",
        status_code=StatusType.CREATED
    )

@router.post("/login", response_model=dict)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    tokens = await authenticate_user(form_data.username, form_data.password)
    return send_response(
        data=tokens.dict(),
        message="Login successful",
        status_code=StatusType.OK
    )

@router.post("/refresh", response_model=dict)
async def refresh(token: str):
    tokens = await refresh_tokens(token)
    return send_response(
        data=tokens.dict(),
        message="Tokens refreshed successfully",
        status_code=StatusType.OK
    )