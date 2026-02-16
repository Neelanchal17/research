from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext4-style large file handling that spans multiple block groups."""
    code: str  # C code implementing large_init, large_file_create, large_file_alloc_block, large_file_get_cg, large_file_blocks functions
