from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing LFS optimized segment writer for write throughput."""
    code: str  # C code implementing opt_writer_init, opt_writer_add, opt_writer_flush, opt_writer_get_bytes, opt_writer_get_flushes functions
