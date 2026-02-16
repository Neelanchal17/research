from pydantic import BaseModel


class Response_structure(BaseModel):
    foo_size: int  # Logical file size of /foo in blocks
    bar_size: int  # Logical file size of /bar in blocks
    foo_data_blocks: int  # Actual data blocks for /foo on disk
    bar_data_blocks: int  # Actual data blocks for /bar on disk
    foo_holes: int  # Number of holes in /foo
    bar_holes: int  # Number of holes in /bar
    sparse_statement: str  # Single letter: A, B, C, or D
