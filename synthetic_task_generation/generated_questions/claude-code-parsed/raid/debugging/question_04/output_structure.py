from pydantic import BaseModel


class Response_structure(BaseModel):
    """Debug RAID-5 parity rotation bug by identifying the wrong modulo in parity disk calculation."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the buggy line
    code: str  # Fixed C code for the get_parity_disk and get_data_disk functions
