from pydantic import BaseModel


class Response_structure(BaseModel):
    live_block_count: int  # Total number of live blocks
    dead_block_count: int  # Total number of dead blocks
    dead_blocks: str  # Comma-separated list of dead block numbers in ascending order
    operation_answer: str  # Single letter answer: A, B, C, or D
