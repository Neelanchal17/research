from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_raid0_read_multiplier: float  # Sequential read throughput multiplier for RAID-0 (e.g., 4 means 4*S)
    part_b_raid4_read_multiplier: float  # Sequential read throughput multiplier for RAID-4
    part_c_raid5_write_multiplier: float  # Sequential write throughput multiplier for RAID-5
    part_d_min_write_size_kb: int  # Minimum write size for full-stripe writes in KB
    part_e_answer: str  # Answer choice for Part E (A, B, C, or D)
