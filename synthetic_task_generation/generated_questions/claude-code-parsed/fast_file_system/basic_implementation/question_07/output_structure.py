from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext2-style directory block allocation with Orlov spreading."""
    code: str  # C code implementing dir_alloc_init, dir_alloc_first_block, dir_alloc_extend, dir_free_block, dir_get_count functions
