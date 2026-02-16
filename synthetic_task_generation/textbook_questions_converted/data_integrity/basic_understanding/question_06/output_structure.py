from pydantic import BaseModel


class Response_structure(BaseModel):
    xor_a: int  # XOR checksum for Data Set A [1, 2, 3, 4]
    xor_b: int  # XOR checksum for Data Set B [4, 3, 2, 1]
    xor_c: int  # XOR checksum for Data Set C [0, 0, 0, 5]
    xor_d: int  # XOR checksum for Data Set D [1, 1, 0, 5]
    answer: str  # Single letter answer: A, B, C, or D
