from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Computed checksums for multiple different seed values
