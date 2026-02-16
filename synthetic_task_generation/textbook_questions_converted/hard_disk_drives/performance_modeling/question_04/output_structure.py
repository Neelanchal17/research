from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_fifo_total_time: int  # Total time with FIFO scheduling in time units
    part_b_sstf_total_time: int  # Total time with SSTF scheduling in time units
    part_c_time_saved: int  # Time units saved by using SSTF instead of FIFO
