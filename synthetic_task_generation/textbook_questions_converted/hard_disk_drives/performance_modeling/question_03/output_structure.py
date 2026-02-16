from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_rotation_time_R1: int  # Rotation time with -R 1 in time units
    part_b_transfer_time_R1: int  # Transfer time with -R 1 in time units
    part_c_rotation_time_R05: int  # Rotation time with -R 0.5 in time units
    part_d_transfer_time_R05: int  # Transfer time with -R 0.5 in time units
    part_e_rotation_time_R01: int  # Rotation time with -R 0.1 in time units
    part_f_transfer_time_R01: int  # Transfer time with -R 0.1 in time units
