from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_disk: int  # Disk number for block 13 with 4KB chunks (0-3)
    part_b_disk: int  # Disk number for block 13 with 16KB chunks (0-3)
    part_c_num_disks: int  # Number of disks involved in 64KB read with 4KB chunks
    part_d_num_disks: int  # Number of disks involved in 64KB read with 64KB chunks
    part_e_answer: str  # Answer choice for Part E (A, B, C, or D)
