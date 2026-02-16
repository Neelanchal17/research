from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for Zone Bit Recording disk simulator implementation."""
    code: str  # C code implementing zbr_init, zbr_get_sectors_per_track, zbr_get_total_capacity, zbr_lba_to_track functions
