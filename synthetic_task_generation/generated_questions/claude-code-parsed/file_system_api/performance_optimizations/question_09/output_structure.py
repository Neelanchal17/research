from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation of I/O request scheduling that sorts requests by offset to minimize seek distance."""
    code: str  # C code implementing sched_init, sched_add_read, sched_execute, sched_get_seeks, sched_efficiency functions
