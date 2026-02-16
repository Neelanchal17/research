#!/usr/bin/env python3
"""
Reference answer for: NFS Trace Analysis Question 1: Determining Trace Time Period Answer Derivation: Using head -1 and tail -1 on the trace file to extract first and last timestamps: - First timestamp: 1034787600.773984 - Last timestamp: 1034787601.433721 - Duration: 0.659737 seconds (approximately 660 milliseconds) Converting Unix timestamp 1034787600 to human-readable: - Date: October 16, 2002 (Wednesday) - Time: Around 12:00:00 PM - Week 42 of 2002
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """The trace file spans approximately 0.66 seconds (from timestamp 1034787600.773984 to 1034787601.433721). Converting the Unix timestamp 1034787600 to human-readable format:
- Date: Wednesday, October 16, 2002
- Time: Around 12:00:00 PM (noon)
- This was in Week 42 of 2002 Duration calculation: 1034787601.433721 - 1034787600.773984 = 0.659737 seconds (approximately 660 milliseconds) The timestamp corresponds to mid-October 2002, which should match any hint in the filename."""


if __name__ == "__main__":
    print(get_reference_answer())
