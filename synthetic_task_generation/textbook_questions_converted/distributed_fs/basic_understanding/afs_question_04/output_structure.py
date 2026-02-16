from pydantic import BaseModel


class Response_structure(BaseModel):
    total_interleavings: int  # Total number of possible schedule interleavings
    interleavings_read_0: int  # Number of interleavings where Client 1 reads value 0
    interleavings_read_1: int  # Number of interleavings where Client 1 reads value 1
