from pydantic import BaseModel


class Response_structure(BaseModel):
    total_size_bytes: int  # Total size of all files in bytes
    average_size_bytes: int  # Average file size in bytes
    largest_file_bytes: int  # Size of the largest file in bytes
