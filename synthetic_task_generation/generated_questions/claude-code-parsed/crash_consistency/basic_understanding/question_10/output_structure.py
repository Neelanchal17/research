from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str  # Comma-separated list of letters
