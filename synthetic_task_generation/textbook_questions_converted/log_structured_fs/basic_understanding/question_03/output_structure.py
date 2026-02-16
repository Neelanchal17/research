from pydantic import BaseModel


class Response_structure(BaseModel):
    total_blocks: int  # Total number of blocks on disk (including block 0)
    foo_size: int  # Final size value in /foo's inode
    foo_data_blocks: int  # Number of data blocks for /foo
    live_blocks: int  # Total number of live blocks
    foo_inode_block: int  # Block number containing final inode for /foo
