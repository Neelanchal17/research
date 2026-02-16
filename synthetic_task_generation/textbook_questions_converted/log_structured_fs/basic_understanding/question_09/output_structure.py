from pydantic import BaseModel


class Response_structure(BaseModel):
    inode_count: int  # Number of file inodes (not counting root)
    refs_count: int  # Reference count after all operations
    valid_pathnames: int  # Number of valid pathnames
    refs_after_delete: int  # Reference count after deleting /foo
    data_accessible: str  # Single letter: A, B, C, or D
    blocks_per_link: int  # New blocks written per hard link operation
    hardlink_statement: str  # Single letter: A, B, C, or D
