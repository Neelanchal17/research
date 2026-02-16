from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Description of file types that remain and operations that fail with limited data blocks
