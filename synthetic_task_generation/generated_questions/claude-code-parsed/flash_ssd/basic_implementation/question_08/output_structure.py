from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a sequential free page allocator."""
    code: str  # C code implementing allocator_init, allocator_destroy, allocator_allocate, allocator_free_block, allocator_get_free_count, allocator_is_block_full functions
