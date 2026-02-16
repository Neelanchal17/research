from pydantic import BaseModel


class Response_structure(BaseModel):
    schedule_011100_value: int  # Final server value with schedule 011100
    schedule_010011_value: int  # Final server value with schedule 010011
    schedule_001101_value: int  # Final server value with schedule 001101
