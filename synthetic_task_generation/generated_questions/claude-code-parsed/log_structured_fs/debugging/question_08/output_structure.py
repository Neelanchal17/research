from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging LFS cleaning cost-benefit formula inverted bug."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause of the bug
    code: str  # C code implementing calc_cleaning_benefit function
