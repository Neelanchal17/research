from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging response with MCQ answer and corrected code."""
    answer: str  # MCQ answer letter (A, B, C, or D) identifying the bug
    code: str  # Corrected C code implementing compute_checksum and verify_block functions
