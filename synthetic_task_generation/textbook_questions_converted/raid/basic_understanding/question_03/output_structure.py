from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_logical_block: int  # Logical block address for RAID-0 read from disk 2, offset 5
    part_b_logical_block: int  # Logical block address for RAID-0 read from disk 0, offset 3
    part_c_operation: str  # "read" or "write" for RAID-1 observation
    part_d_operation: str  # "read" or "write" for RAID-1 observation
    part_e_answer: str  # Answer choice for Part E (A, B, C, or D)
