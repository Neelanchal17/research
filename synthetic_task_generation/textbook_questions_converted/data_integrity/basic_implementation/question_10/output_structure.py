from pydantic import BaseModel


class Response_structure(BaseModel):
    fletcher_a_abcd: int  # Fletcher 'a' for "ABCD"
    fletcher_b_abcd: int  # Fletcher 'b' for "ABCD"
    combined_16bit: int  # Combined 16-bit checksum (b * 256 + a)
    fletcher_a_dcba: int  # Fletcher 'a' for "DCBA"
    fletcher_b_dcba: int  # Fletcher 'b' for "DCBA"
    answer: str  # Single letter answer: A, B, C, or D
