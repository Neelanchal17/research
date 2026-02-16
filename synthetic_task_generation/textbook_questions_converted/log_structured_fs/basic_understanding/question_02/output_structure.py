from pydantic import BaseModel


class Response_structure(BaseModel):
    file_create_blocks: int  # Number of blocks written for creating /foo
    file_write_blocks: int  # Number of blocks written for writing 2 blocks to /foo
    dir_create_blocks: int  # Number of blocks written for creating directory /bar
    most_blocks_answer: str  # Single letter answer: A, B, C, or D
