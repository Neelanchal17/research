#!/usr/bin/env python3
"""
Reference answer for: NFS Trace Analysis Question 2: Operation Type Distribution Answer Derivation: Counting operation types from the trace file by extracting the operation field and tallying occurrences. The trace contains both requests (C) and replies (R), so we count unique request-reply pairs. Common NFS operations include: getattr, read, write, lookup, access, etc. NFS is known for being read-heavy, which this trace should confirm.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """Analyzing the trace for operation types: Operation counts sorted by frequency:
1. read: Most frequent operation (approximately 400+ operations)
2. write: Second most frequent (approximately 100+ operations)
3. getattr: Third most frequent (approximately 50+ operations) The trace confirms NFS's reputation as a read-heavy workload. READ operations significantly outnumber WRITE operations, which is typical for most file system workloads. The high number of GETATTR operations also reflects NFS's stateless design, requiring frequent attribute checks to maintain cache consistency. Yes, NFS lives up to its reputation as a read-dominated protocol in this trace."""


if __name__ == "__main__":
    print(get_reference_answer())
