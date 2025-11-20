from helpers.config import Settings,get_settings
import os

class BaseController:

    def __init__(self):
        self.app_settings : Settings = get_settings()

        self.base = os.path.dirname(os.path.dirname(__file__))
        self.files_dir = os.path.join(
            self.base,
            "assets/files"
        )
        
