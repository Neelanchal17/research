from pydantic import BaseModel


class Response_structure(BaseModel):
    """Debug hot spare activation bug by fixing state transition timing."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the buggy line
    code: str  # Fixed C code for init_spare_block and activate_spare functions
