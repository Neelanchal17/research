from pydantic import BaseModel


class Response_structure(BaseModel):
    """Debug RAID-0 striping bug by identifying the off-by-one error in disk offset calculation."""
    answer: str  # MCQ answer (A, B, C, or D) identifying the buggy line
    code: str  # Fixed C code for the raid0_read function
