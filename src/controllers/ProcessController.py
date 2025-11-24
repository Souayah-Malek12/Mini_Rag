from .BaseController import BaseController
from .ProjectController import ProjectController
import os
from langchain_community.document_loaders import TextLoader 
from langchain_community.document_loaders import PyMuPDFLoader
from models.enums.ProcessingEnum import ProcessingEnum
from langchain_text_splitters import RecursiveCharacterTextSplitter
import logging

logger = logging.getLogger(__name__)

class ProcessController(BaseController):
    def __init__(self, project_id: str):
        super().__init__()

        self.project_id=project_id
        self.project_path = ProjectController().get_project_path(project_id = project_id)

    def get_file_extension(self, file_id : str):
        return os.path.splitext(file_id)[-1]

    def get_file_loader(self, file_id):
        file_ext = self.get_file_extension(file_id= file_id)
        file_path = os.path.join(
            self.project_path,
            file_id
        )
        if not os.path.exists(file_path):
            return None

        if file_ext == ProcessingEnum.TXT.value:
            return TextLoader(file_path, encoding="utf-8")

        if file_ext == ProcessingEnum.PDF.value:
            return PyMuPDFLoader(file_path)
    
    #def get_file_content(self, file_id:str):
    #    loader =self.get_file_loader(file_id=file_id) 
    #    return loader.load()

    def get_file_content(self, file_id: str):
        try:
            # Get the file loader
            loader = self.get_file_loader(file_id=file_id)
            
            # Check if loader is None (unsupported file type)
            if loader is None:
                file_ext = self.get_file_extension(file_id)
                raise ValueError(f"Unsupported file type: {file_ext}")
                
            # Check if file exists
            file_path = os.path.join(self.project_path, file_id)
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
                
            # Load and return the file content
            return loader.load()
            
        except Exception as e:
            logger.error(f"Error loading file {file_id}: {str(e)}")
            raise  # Re-raise the exception to be handled by the endpoint

    def process_file_content(self, file_content : list,
    file_id:str, chunk_size: int=100 , overlap_size: int=20 ):
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap_size,
            length_function=len,
          
        )

        file_content_texts = [
            rec.page_content
            for rec in file_content
        ]
        file_content_metadata =[
            rec.metadata
            for rec in file_content
        ]

        chunks = text_splitter.create_documents(
            texts=file_content_texts,
            metadatas=file_content_metadata
        )

        return chunks
        