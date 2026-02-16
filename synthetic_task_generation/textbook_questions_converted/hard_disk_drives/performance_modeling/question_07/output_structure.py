from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_outer_blocks: int  # Number of blocks on outer track
    part_b_inner_blocks: int  # Number of blocks on inner track
    part_c_outer_transfer_time: int  # Transfer time for one block on outer track
    part_d_inner_transfer_time: int  # Transfer time for one block on inner track
    part_e_bandwidth_ratio: float  # Outer bandwidth / inner bandwidth
