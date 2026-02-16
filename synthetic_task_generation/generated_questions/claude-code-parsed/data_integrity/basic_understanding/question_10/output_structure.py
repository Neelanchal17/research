from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str  # Comma-separated T/F values, e.g., "T,T,F,T,T"
