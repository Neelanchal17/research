from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # The answer letter (A, B, C, or D)
