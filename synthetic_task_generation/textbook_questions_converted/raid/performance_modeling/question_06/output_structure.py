from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_raid0_4disks_ms: float  # Time for RAID-0 with 4 disks in milliseconds
    part_b_raid0_8disks_ms: float  # Time for RAID-0 with 8 disks in milliseconds
    part_c_raid4_4disks_ms: float  # Time for RAID-4 with 4 disks in milliseconds
    part_d_raid4_8disks_ms: float  # Time for RAID-4 with 8 disks in milliseconds
    part_e_answer: str  # Answer choice for overhead decrease factor (A, B, C, or D)
