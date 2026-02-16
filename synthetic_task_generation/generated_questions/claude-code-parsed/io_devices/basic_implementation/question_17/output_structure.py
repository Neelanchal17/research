from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a memory-mapped I/O device register interface."""
    code: str  # C code implementing mmio_init, mmio_read_status, mmio_write_command, mmio_write_data, mmio_read_data, mmio_get_access_count, mmio_get_access functions
