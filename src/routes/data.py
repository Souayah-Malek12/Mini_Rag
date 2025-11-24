from fastapi import APIRouter, Depends, UploadFile, File, status, HTTPException, Request
from fastapi.responses import JSONResponse
from helpers.config import get_settings, Settings
from controllers import DataController, ProjectController, ProcessController
import logging
from models import ResponseSignal
import aiofiles
import os
from models.schemes.data import ProcessRequest
from models.ProjectModel import ProjectModel
from models.ChunkModel import ChunkModel
from models.db_schemes import DataChunk
from models.db_schemes import Asset
from models.AssetModel import AssetModel
from models.enums.AssetTypeEnum import AssetTypeEnum


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["data"]
)

@data_router.post("/upload/{project_id}")
async def upload_data(
    request : Request,
    project_id: str,
    file: UploadFile = File(...),
    app_settings: Settings = Depends(get_settings)
):
    project_model = await ProjectModel.create_instance(
            db_client = request.app.db_client
    )

    project = await project_model.get_project_or_create_one(project_id = project_id)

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
        


        #store asset 
        asset_model = await AssetModel.create_instance(
            db_client = request.app.db_client
        )

        asset_resource  = Asset(
            asset_project_id = project.id,
            asset_type = AssetTypeEnum.FILE.value,
            asset_name = file_id,
            asset_size= os.path.getsize(file_path)
        )

        asset_record = await asset_model.create_asset(asset = asset_resource)



        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "success",
                "message": "File uploaded successfully",
                "filename": file.filename,
                "file_path": file_path,
                "file_id": file_id,
                "aaseet" : str(asset_record.id)
              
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
async def process_endpoint(request: Request, project_id: str, process_request: ProcessRequest):

    
    chunk_size = process_request.chunk_size
    overlap_size = process_request.overlap_size
    do_reset = process_request.do_reset

    project_model = ProjectModel(
        db_client=request.app.db_client
    )

    project = await project_model.get_project_or_create_one(
        project_id=project_id
    )

    asset_model = await AssetModel.create_instance(
            db_client = request.app.db_client
        )
        
    process_controller = ProcessController(project_id=project_id)
    #update to search by id only 
    project_files_ids = {}

    if process_request.file_id:
        asset_record = await asset_model.get_asset_record(
            asset_project_id = project.id,
            asset_name = process_request.file_id
        )

        if asset_record is None:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "signal": ResponseSignal.NO_FILES_FOUND.value,
                    "message": "No files found for project"
                }
            )
        project_files_ids = {
            asset_record.id: asset_record.asset_name
        }
    else: 
        asset_model = await AssetModel.create_instance(
            db_client = request.app.db_client
        )
        #fetching projects
        project_files = await asset_model.get_all_project_assets(
            asset_project_id = project.id,
            asset_type = AssetTypeEnum.FILE.value
        )

        project_files_ids = {
            record.id:  record.asset_name
            for record in project_files

        }

        if len(project_files_ids) == 0:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "signal": ResponseSignal.NO_FILES_FOUND.value,
                    "message": "No files found for project"
                }
            )

    no_records = 0
    no_files = 0

    chunk_model = ChunkModel(
            db_client=request.app.db_client
        )

    if do_reset == 1:
            _ = await chunk_model.delete_chunk_by_project_id(
                project_id=project.id
            ) 

    for asset_id, file_id in project_files_ids.items():
        file_content = process_controller.get_file_content(file_id=file_id)

        if file_content is None:
            logger.error(f"Error While processing file {file_id}")
            continue

        file_chunks = process_controller.process_file_content(
            file_content=file_content,
            file_id=file_id,
            chunk_size=chunk_size,
            overlap_size=overlap_size
        )

        if file_chunks is None or len(file_chunks) == 0:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "signal": ResponseSignal.PROCESSING_FAILED.value
                }
            )

        file_chunks_records = [
            DataChunk(
            chunk_text=chunk.page_content,
                chunk_metadata=chunk.metadata,
                chunk_order=i+1,
                chunk_project_id=project.id,
                chunk_asset_id=asset_id
            )
            for i, chunk in enumerate(file_chunks)
        ]

        

        

        no_records += await chunk_model.insert_many_chunks(chunks=file_chunks_records)
        no_files += 1

    return JSONResponse(
        content={
            "signal": ResponseSignal.PROCESSING_SUCCESS.value,
            "inserted_chunks": no_records,
            "processed_files": no_files
        }
    )