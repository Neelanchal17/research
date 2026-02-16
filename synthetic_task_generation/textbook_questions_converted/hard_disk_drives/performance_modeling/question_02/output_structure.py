from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_seek_time_S1: int  # Seek time with -S 1 in time units
    part_b_seek_time_S2: int  # Seek time with -S 2 in time units
    part_c_seek_time_S4: int  # Seek time with -S 4 in time units
    part_d_seek_time_S01: int  # Seek time with -S 0.1 in time units
