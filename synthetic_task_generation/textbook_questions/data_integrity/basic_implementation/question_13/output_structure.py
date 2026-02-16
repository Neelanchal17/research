from pydantic import BaseModel


class Response_structure(BaseModel):
    answer: str  # Two complete C programs: create-csum.c and check-csum.c for block-level checksums
