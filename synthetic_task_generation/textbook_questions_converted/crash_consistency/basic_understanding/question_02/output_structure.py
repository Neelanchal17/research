from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_answer: str  # Single letter A, B, C, or D
    part_b_answer: str  # Single letter A, B, C, or D
    part_c_answer: str  # Single letter A, B, C, or D
    part_d_answer: str  # Single letter A or B (True/False)
