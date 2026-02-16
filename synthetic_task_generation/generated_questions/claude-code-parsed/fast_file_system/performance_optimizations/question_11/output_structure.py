from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of ext4-style hash-based directory index (htree)."""
    code: str  # C code implementing hd_init, dirhash, hd_insert, hd_lookup, hd_avg_comparisons functions
