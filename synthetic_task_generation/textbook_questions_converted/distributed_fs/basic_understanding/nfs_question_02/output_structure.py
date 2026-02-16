from pydantic import BaseModel


class Response_structure(BaseModel):
    total_operations: int  # Total number of NFS operations in the trace
    read_write_ratio: float  # Ratio of READ to WRITE operations
    is_read_heavy: int  # 1 if read-heavy, 0 if not
