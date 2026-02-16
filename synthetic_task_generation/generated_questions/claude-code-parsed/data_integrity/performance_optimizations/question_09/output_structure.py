from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of lazy checksum verification optimization."""
    code: str  # C code implementing compute_checksum, lazy_init, lazy_add_block, lazy_get_data, lazy_discard_block, is_at_trust_boundary functions
