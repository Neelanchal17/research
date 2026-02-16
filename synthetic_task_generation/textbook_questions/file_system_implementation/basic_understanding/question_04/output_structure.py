from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Description of operations that succeed/fail with limited inodes and final state
