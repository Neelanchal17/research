from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_file_count: int  # Number of regular files in the file system
    part_b_answer: str  # Single letter A, B, C, or D
    part_c_inode_number: int  # Inode number for /m
    part_d_subdirectory_count: int  # Number of subdirectories in /p/n
