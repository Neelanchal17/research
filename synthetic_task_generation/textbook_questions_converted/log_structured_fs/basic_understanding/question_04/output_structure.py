from pydantic import BaseModel


class Response_structure(BaseModel):
    valid_files: int  # Number of valid file pathnames (not directories)
    valid_directories: int  # Number of valid directory pathnames (including /)
    foo_valid: str  # Single letter: A or B
    foo_data_accessible: str  # Single letter: A, B, C, or D
    foo_link_refs: int  # Reference count of /mydir/foo_link inode
