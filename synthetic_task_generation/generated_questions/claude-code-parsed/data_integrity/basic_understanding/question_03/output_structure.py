from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str  # Comma-separated letters, e.g., "A, B, C, D"
