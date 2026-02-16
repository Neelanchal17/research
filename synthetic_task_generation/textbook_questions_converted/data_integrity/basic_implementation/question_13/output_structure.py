from pydantic import BaseModel


class Response_structure(BaseModel):
    num_blocks: int  # Number of 4KB blocks in 40KB file
    xor_checksum_bytes: int  # Size of checksum file using XOR (1 byte per block)
    crc32_checksum_bytes: int  # Size of checksum file using CRC-32 (4 bytes per block)
    corruption_percentage: float  # Percentage of data to rewrite for 1 corrupted block
    answer: str  # Single letter answer: A, B, C, or D
