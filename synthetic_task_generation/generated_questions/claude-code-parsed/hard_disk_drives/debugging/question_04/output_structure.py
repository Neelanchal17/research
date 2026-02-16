from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for debugging CHS to LBA conversion with 1-based sector numbering."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the bug root cause
    code: str  # C code implementing chs_to_lba and lba_to_chs with correct sector offset
