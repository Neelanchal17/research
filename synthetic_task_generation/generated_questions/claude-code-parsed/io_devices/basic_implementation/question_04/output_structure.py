from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a memory-mapped device register interface."""
    code: str  # C code implementing regs_init, regs_read_status, regs_write_command, regs_read_data, regs_write_data, regs_read_config, regs_write_config, regs_get_address functions
