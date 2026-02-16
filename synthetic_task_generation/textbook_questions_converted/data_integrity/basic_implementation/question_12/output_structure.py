from pydantic import BaseModel


class Response_structure(BaseModel):
    unique_values: int  # Number of unique CRC-16 checksum values
    table_entries: int  # Number of entries in CRC-16 lookup table
    bytes_to_store: int  # Number of bytes needed to store CRC-16
    answer: str  # Single letter answer: A, B, C, or D
