from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Computed additive, XOR, and Fletcher checksums with step-by-step calculations
