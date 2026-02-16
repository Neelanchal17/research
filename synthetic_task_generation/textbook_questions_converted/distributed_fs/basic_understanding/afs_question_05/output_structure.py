from pydantic import BaseModel


class Response_structure(BaseModel):
    schedule_010101_value: int  # Value Client 1 reads with schedule 010101
    schedule_000111_value: int  # Value Client 1 reads with schedule 000111
    schedule_111000_value: int  # Value Client 1 reads with schedule 111000
