from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of inode bitmap allocation functions."""
    code: str  # C code implementing inode_bitmap_init, inode_alloc, inode_free, inode_is_allocated, inode_get_free_count functions
