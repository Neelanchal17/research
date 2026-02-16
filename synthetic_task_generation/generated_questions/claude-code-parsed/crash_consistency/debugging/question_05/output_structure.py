from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging ext4 ordered mode write ordering with data written after metadata commit."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug cause
    code: str  # C code implementing fixed append_to_file with correct data-before-metadata ordering
