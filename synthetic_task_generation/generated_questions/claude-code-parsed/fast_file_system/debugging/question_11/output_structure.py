from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging symbolic link resolution bug with chain not followed."""
    answer: str  # MCQ answer letter (A, B, C, or D) identifying the root cause
    code: str  # Corrected C code for resolve_symlink function
