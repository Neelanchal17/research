from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_seek_time: int  # Seek time from track 0 to track 1 in time units
    part_b_rotation_degrees: int  # Degrees rotated during seek
    part_c_optimal_skew_S1: int  # Optimal track skew in blocks with -S 1
    part_d_optimal_skew_S2: int  # Optimal track skew in blocks with -S 2
    part_e_optimal_skew_S4: int  # Optimal track skew in blocks with -S 4
