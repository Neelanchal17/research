from pydantic import BaseModel


class Response_structure(BaseModel):
    part_a_stripe_size_kb: int  # Stripe data size in KB
    part_b_io_operations: int  # Number of physical I/Os for 4KB write
    part_c_io_operations: int  # Number of physical I/Os for 12KB full-stripe write
    part_d_min_write_size_kb: int  # Minimum write size for full-stripe writes in KB
    part_e_answer: str  # Answer choice for Part E (A, B, C, or D)
