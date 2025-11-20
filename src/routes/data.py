from fastapi import APIRouter, Depends, UploadFile, File, status, HTTPException
from fastapi.responses import JSONResponse
from helpers.config import get_settings, Settings
from controllers import DataController, ProjectController
import logging
from models import ResponseSignal
import aiofiles
import os
from models.schemes.data import ProcessRequest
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
    logger.info(f"Received file upload request for project {project_id}")
    
    try:
        # Create instances of controllers
        data_controller = DataController()
        
        # Validate the file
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
        
        # Get project directory and generate unique filename
        project_dir_path = ProjectController().get_project_path(project_id=project_id)
        file_path , file_id= data_controller.generate_unique_filepath(
            orig_file_name=file.filename,
            project_id=project_id
        )
        
        # Save the file
        async with aiofiles.open(file_path, "wb") as f:
            while chunk := await file.read(app_settings.FILE_DEFAULT_CHUNK_SIZE):
                if not chunk:  # End of file
                    break
                await f.write(chunk)
        
        logger.info(f"File {file.filename} uploaded successfully to {file_path}")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "success",
                "message": "File uploaded successfully",
                "filename": file.filename,
                "file_path": file_path,
                "file_id": file_id,
                "project_id": project_id
            }
        )
        
    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "status": "error",
                "message": f"Failed to upload file: {str(e)}"
            }
        )
    

@data_router.post("/process/{project_id}")
async def process_endpoint(project_id : str , process_request:ProcessRequest):
    file = process_request.file_id
    logger.info(" uploaded successfully to "+file)

    return file

    
