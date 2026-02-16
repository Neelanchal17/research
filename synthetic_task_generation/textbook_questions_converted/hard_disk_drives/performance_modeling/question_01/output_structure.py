from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_seek_time: int  # Seek time in time units
    part_b_rotation_time: int  # Rotation time in time units
    part_c_transfer_time: int  # Transfer time in time units
    part_d_total_time: int  # Total time in time units
