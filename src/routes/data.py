from fastapi import APIRouter, Depends, UploadFile, File, status, HTTPException
from fastapi.responses import JSONResponse
from helpers.config import get_settings, Settings
from controllers import DataController
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["data"]
)

@data_router.post("/upload/{project_id}")
async def upload_data(
    project_id: str,
    file: UploadFile = File(...),
    app_settings: Settings = Depends(get_settings)
):
    try:
        logger.info(f"Received file upload request for project {project_id}")
        
        # Create an instance of DataController
        data_controller = DataController()
        
        # Call the instance method
        is_valid, result_signal = data_controller.validate_file(file=file)
        
        if not is_valid:
            logger.warning(f"File validation failed: {result_signal}")
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "status": "error",
                    "message": result_signal,
                    "is_valid": is_valid
                }
            )
            
        # If we get here, the file is valid
        logger.info(f"File {file.filename} uploaded successfully")
        return {
            "status": "success",
            "message": "File uploaded successfully",
            "filename": file.filename,
            "content_type": file.content_type,
            "project_id": project_id
        }
        
    except Exception as e:
        logger.error(f"Error processing file upload: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing file: {str(e)}"
        )
        