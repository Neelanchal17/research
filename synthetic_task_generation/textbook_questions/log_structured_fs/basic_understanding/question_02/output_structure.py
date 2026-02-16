from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Explanation of disk updates for different LFS operations
