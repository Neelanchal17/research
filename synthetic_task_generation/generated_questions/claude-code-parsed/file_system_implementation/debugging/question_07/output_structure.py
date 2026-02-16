from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging directory size tracking issue with MCQ answer and corrected C code."""
    answer: str  # MCQ answer letter (A, B, C, or D) identifying the bug's root cause
    code: str  # Corrected C code implementing dir_add_entry, dir_remove_entry, dir_get_size functions
