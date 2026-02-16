#!/usr/bin/env python3
"""
Reference answer for: NFS Trace Analysis Question 4: Sequential vs Random Access Patterns Answer Derivation: Analyzing READ and WRITE operations by: 1. Grouping operations by file handle (fh) 2. Examining offset progression within each file 3. Comparing offset increments with operation sizes (count) Sequential: offset[n+1] = offset[n] + count[n] Random: non-contiguous offset jumps
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Analyzing READ and WRITE operations for access patterns: To determine access patterns, group operations by file handle (fh) and examine the offset progression: Sequential Access Indicators:
- Consecutive operations to the same file with offsets incrementing by the read/write size
- Example: off 0x1000, count 0x1000 followed by off 0x2000, count 0x1000
- The trace shows evidence of sequential reads (streaming file access) Random Access Indicators:
- Operations to the same file with non-contiguous offsets
- Large jumps in offset values between operations Observations from the trace:
- Many READ operations show sequential patterns (offsets increasing by count size)
- Some files are accessed with large, sequential reads (e.g., 0x4000 byte chunks)
- WRITE operations also show sequential patterns in some cases
- The workload appears to be predominantly sequential, which is common for activities like: - File copying - Media streaming - Log file reading - Backup operations The sequential nature is good for NFS performance as it enables effective read-ahead caching and write batching."""


if __name__ == "__main__":
    print(get_reference_answer())
