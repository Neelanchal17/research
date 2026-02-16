from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for implementing LFS segment age tracking for GC."""
    code: str  # C code implementing age_init, age_record_write, age_tick, age_get_age, age_get_oldest, age_count_older_than functions
