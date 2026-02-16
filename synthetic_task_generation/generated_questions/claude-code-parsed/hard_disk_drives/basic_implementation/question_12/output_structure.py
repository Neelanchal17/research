from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for disk head position tracker implementation."""
    code: str  # C code implementing tracker_init, tracker_seek_to, tracker_get_current_position, tracker_get_total_seek_distance, tracker_get_seek_count, tracker_get_average_seek_distance, tracker_get_seek_histogram functions
