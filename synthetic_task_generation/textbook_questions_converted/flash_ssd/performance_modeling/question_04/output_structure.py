from pydantic import BaseModel

class Response_structure(BaseModel):
    part_a: int    # Total time for Workload A in microseconds
    part_b: int    # Overhead per write in Workload B in microseconds
    part_c: int    # Total time for Workload B in microseconds
    part_d: float  # Speedup ratio Time_B / Time_A
