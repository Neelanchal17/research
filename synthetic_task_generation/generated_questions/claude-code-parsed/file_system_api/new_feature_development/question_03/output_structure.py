from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of sparse file hole detection with SEEK_HOLE and SEEK_DATA functionality."""
    code: str  # C code implementing sparse_init, sparse_write, sparse_punch_hole, sparse_seek_data, sparse_seek_hole, sparse_is_hole, sparse_allocated_size functions
