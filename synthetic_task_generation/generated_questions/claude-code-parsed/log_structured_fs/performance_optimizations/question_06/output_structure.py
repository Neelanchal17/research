from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing LFS hot/cold data classification for segment allocation."""
    code: str  # C code implementing hc_init, hc_record_update, hc_tick, hc_is_hot, hc_get_segment_type, hc_count_hot functions
