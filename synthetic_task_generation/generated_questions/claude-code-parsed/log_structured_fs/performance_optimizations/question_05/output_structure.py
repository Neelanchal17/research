from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing LFS read-ahead prefetching for sequential access."""
    code: str  # C code implementing ra_init, ra_read, ra_prefetch, ra_is_cached, ra_add_to_cache, ra_get_hit_rate functions
