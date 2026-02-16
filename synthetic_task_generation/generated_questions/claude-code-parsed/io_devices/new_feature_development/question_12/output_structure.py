from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of an I/O prioritization framework with multiple priority classes."""
    code: str  # C code implementing priomgr_init, priomgr_set_process_priority, priomgr_submit_io, priomgr_get_next_io, priomgr_get_queue_depths, priomgr_set_priority_weight, priomgr_get_stats_by_priority, priomgr_complete_io functions
