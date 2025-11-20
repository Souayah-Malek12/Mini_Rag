from fastapi import APIRouter, Depends, UploadFile, File, status, HTTPException
from fastapi.responses import JSONResponse
from helpers.config import get_settings, Settings
from controllers import DataController, ProjectController
import logging
from models import ResponseSignal
import aiofiles
import os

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


        project_dir_path= ProjectController().get_project_path(project_id= project_id)
        file_path = data_controller.generate_unique_filename(
            orig_file_name = file.filename,
            project_id = project_id
        )

        async with aiofiles.open(file_path, "wb") as f:
            while chunk:= await file.read(app_settings.FILE_DEFAULT_CHUNK_SIZE):
                await f.write(chunk)
        return JSONResponse(
            content={
                "status": "success",
                "signal": ResponseSignal.FILE_UPLOAD_SUCCESS.value,
    }
        )

        # If we get here, the file is valid
        logger.info(f"File {file.filename} uploaded successfully")
        return True, "success"
    

   
