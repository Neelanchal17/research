from pydantic import BaseModel


class Response_structure(BaseModel):
    # Data Set 1: [1, 2, 3, 4]
    additive_1: int  # Additive checksum for data set 1
    xor_1: int  # XOR checksum for data set 1
    fletcher_a_1: int  # Fletcher 'a' for data set 1
    fletcher_b_1: int  # Fletcher 'b' for data set 1

    # Data Set 2: [4, 3, 2, 1]
    additive_2: int  # Additive checksum for data set 2
    xor_2: int  # XOR checksum for data set 2
    fletcher_a_2: int  # Fletcher 'a' for data set 2
    fletcher_b_2: int  # Fletcher 'b' for data set 2

    answer: str  # Single letter answer: A, B, C, or D
