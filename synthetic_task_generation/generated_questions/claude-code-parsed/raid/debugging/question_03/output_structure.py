from pydantic import BaseModel


class Response_structure(BaseModel):
    """Debug RAID-1 rebuild bug by identifying the loop boundary error that skips block 0."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the buggy line
    code: str  # Fixed C code for the rebuild_disk function
