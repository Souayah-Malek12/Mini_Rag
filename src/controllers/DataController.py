from .BaseController import BaseController
from .ProjectController import ProjectController
from fastapi import  UploadFile
from models import ResponseSignal
import re
import os

class DataController(BaseController):
    def __init__(self):
        super().__init__() 
        self.size_scale = 1048576  #convert MB to Bytes

    def validate_file(self, file: UploadFile):
        if not file or not file.filename:
            return False, ResponseSignal.FILE_VALIDATED_FAILED.value
            
        if file.content_type not in self.app_settings.FILE_ALLOWED_TYPES:
            return False, ResponseSignal.FILE_TYPE_NOT_ALLOWED.value
            
        file_size = 0
        if hasattr(file, 'size'):
            file_size = file.size
        else:
            # If size is not available, read the file to get size
            file.file.seek(0, 2)  # Go to the end of the file
            file_size = file.file.tell()
            file.file.seek(0)  # Reset file pointer
            
        if file_size > (self.app_settings.FILE_MAX_SIZE * self.size_scale):
            return False, ResponseSignal.FILE_SIZE_TOO_LARGE.value
            
        return True, ResponseSignal.FILE_VALIDATED_SUCCESS.value

    def generate_unique_filepath(self, orig_file_name : str , project_id : str):
        random_key = self.generate_random_string()
        project_path =ProjectController().get_project_path(project_id=project_id)
        cleaned_file_name = self.get_clean_file_name(
             orig_file_name = orig_file_name
             )
        new_file_path = os.path.join(
            project_path,
            random_key + "_" + cleaned_file_name

        )

        while os.path.exists(new_file_path):
            random_key = self.generate_random_string()
            new_file_path = os.path.join(
                project_path,
                random_key + "_" + cleaned_file_name

            )
        return new_file_path , random_key + "_" + cleaned_file_name


    def get_clean_file_name(self, orig_file_name:str):
        cleaned_file_name = re.sub(r'[^a-zA-Z0-9_.]', '', orig_file_name)
        cleaned_file_name = cleaned_file_name.replace(" ", "_")
        return cleaned_file_name

  