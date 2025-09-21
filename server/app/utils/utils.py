from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
import cloudinary
import cloudinary.uploader
import os
from typing import Optional, Dict, Any

# Response utility
def send_response(
    data: Any = None,
    message: str = "",
    status_code: int = 200,
    api_version: Optional[str] = None
):
    obj = {
        "status": status_code,
        "data": data,
        "message": message,
        "apiVersion": api_version or "No Version"
    }
    return JSONResponse(status_code=status_code, content=obj)

# Status codes
class StatusType:
    OK = 200
    CREATED = 201
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    CONFLICT = 409
    INTERNAL_SERVER_ERROR = 500

# Cloudinary configuration
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET")
)

async def upload_on_cloudinary(file_path: str):
    try:
        if not file_path:
            return None
            
        response = cloudinary.uploader.upload(file_path, resource_type="auto")
        os.remove(file_path)  # Clean up local file
        return response
    except Exception as error:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload file to Cloudinary"
        )

async def delete_on_cloudinary(public_id: str):
    if not public_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Public ID is missing for deletion"
        )
    
    try:
        response = cloudinary.uploader.destroy(public_id)
        if response.get("result") not in ["ok", "not found"]:
            raise Exception("Error while deleting the image from Cloudinary")
        return response
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete image on Cloudinary"
        )