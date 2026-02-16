from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for disk workload analyzer and pattern detection implementation."""
    code: str  # C code implementing analyzer_init, analyzer_record_io, analyzer_get_pattern, analyzer_get_read_write_ratio, analyzer_get_hot_tracks, analyzer_recommend_scheduler, analyzer_reset functions
