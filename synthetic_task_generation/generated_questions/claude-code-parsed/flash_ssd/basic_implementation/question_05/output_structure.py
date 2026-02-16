from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of a wear leveling erase count tracker."""
    code: str  # C code implementing wl_tracker_init, wl_tracker_destroy, wl_tracker_record_erase, wl_tracker_get_erase_count, wl_tracker_get_min_erased_block, wl_tracker_get_max_erased_block, wl_tracker_needs_wear_leveling, wl_tracker_get_total_erases functions
