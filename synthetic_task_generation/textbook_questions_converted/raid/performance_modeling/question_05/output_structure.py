from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_raid0_time_ms: float  # Estimated time for RAID-0 in milliseconds
    part_b_raid1_time_ms: float  # Estimated time for RAID-1 in milliseconds
    part_c_raid4_time_ms: float  # Estimated time for RAID-4 in milliseconds
    part_d_raid5_time_ms: float  # Estimated time for RAID-5 in milliseconds
    part_e_answer: str  # Answer choice for worst performance (A, B, C, or D)
