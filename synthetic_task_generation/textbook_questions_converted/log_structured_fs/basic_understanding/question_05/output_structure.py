from pydantic import BaseModel


class Response_structure(BaseModel):
    total_blocks: int  # Total number of blocks on disk
    live_blocks: int  # Number of live blocks
    dead_blocks: int  # Number of dead blocks (garbage)
    dead_inode_blocks: int  # Number of dead inode blocks
    dead_imap_blocks: int  # Number of dead imap chunk blocks
    gc_statement: str  # Single letter: A, B, C, or D
