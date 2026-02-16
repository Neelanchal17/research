from pydantic import BaseModel


class Response_structure(BaseModel):
    file_create_blocks: int  # New blocks written for file creation
    dir_create_blocks: int  # New blocks written for directory creation
    file_refs: int  # Reference count of /foo inode
    dir_refs: int  # Reference count of /bar inode
    root_refs_after_dir: int  # Root directory refs after creating /bar
    root_refs_after_file: int  # Root directory refs after creating /foo
    more_blocks_reason: str  # Single letter: A, B, C, or D
