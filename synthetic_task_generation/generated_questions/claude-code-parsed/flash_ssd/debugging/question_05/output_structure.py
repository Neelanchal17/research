from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging wear management issue causing high write amplification."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the root cause
    code: str  # C code implementing check_wear_leveling function with proper data update frequency consideration
