from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a compressed mapping table with block-level and exception maps."""
    code: str  # C code implementing cmap_init, cmap_destroy, cmap_insert, cmap_lookup, cmap_get_compression_ratio functions
