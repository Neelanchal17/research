from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_same_or_different: str  # "same" or "different"
    part_b_sstf_order: str  # Comma-separated block numbers e.g., "7,8,30"
    part_c_answer: str  # Single letter A, B, C, or D
    part_d_answer: str  # Single letter A, B, C, or D
