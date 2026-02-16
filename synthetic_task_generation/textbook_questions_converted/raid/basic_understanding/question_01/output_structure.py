from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_disk: int  # Disk number for logical block 10 in RAID-0 (0-3)
    part_a_offset: int  # Offset on disk for logical block 10 in RAID-0
    part_b_disk: int  # Data disk number for logical block 10 in RAID-4 (0-2)
    part_b_offset: int  # Offset on disk for logical block 10 in RAID-4
    part_b_parity_disk: int  # Parity disk number for the stripe containing block 10
    part_c_data_disks: str  # Comma-separated list of disk numbers containing data blocks in stripe 1 (e.g., "0,1,3")
    part_c_parity_disk: int  # Disk number containing parity in stripe 1
    part_d_answer: str  # Answer choice for Part D (A, B, C, or D)
