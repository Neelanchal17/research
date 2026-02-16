from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Single letter answer: A, B, C, or D
