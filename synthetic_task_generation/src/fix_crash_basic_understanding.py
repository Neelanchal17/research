#!/usr/bin/env python3
"""Script to fix all crash_consistency/basic_understanding questions."""

import os
import re
import json

ORIGIN = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin/crash_consistency/basic_understanding"
PARSED = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/crash_consistency/basic_understanding"


QUESTIONS_DATA = {
    1: {
        "title": "Crash Consistency - Crash Scenario Analysis",
        "type": "MULTIPLE_CHOICE",
        "difficulty": "Medium",
        "topics": ["Crash Consistency", "File System"],
        "expected": "A",
        "task": """A file system is appending data to an existing file, which requires updating three structures: the data block, the inode (to update size and add pointer), and the data bitmap (to mark the block as allocated). A crash occurs after only the data block is written to disk. What inconsistency results?

A) Space leak - block appears free in bitmap but contains valid data
B) Garbage data - inode points to uninitialized block
C) File system corruption - size mismatch between inode and actual data
D) No inconsistency - the write is simply lost

Provide your answer as a single letter (A, B, C, or D)."""
    },
    2: {
        "title": "Crash Consistency - Journaling Mode Selection",
        "type": "MULTIPLE_CHOICE",
        "difficulty": "Easy",
        "topics": ["Journaling", "Crash Consistency"],
        "expected": "C",
        "task": """In ext4, which journaling mode writes ONLY metadata to the journal (not file data), providing better performance but with the risk that file contents may be inconsistent with metadata after a crash?

A) data=journal
B) data=ordered
C) data=writeback
D) data=sync

Provide your answer as a single letter (A, B, C, or D)."""
    },
    3: {
        "title": "Crash Consistency - Transaction Structure",
        "type": "MULTIPLE_SELECT",
        "difficulty": "Medium",
        "topics": ["Journaling", "Transaction Structure"],
        "expected": "A, B, C, D",
        "task": """Which components are typically part of a complete journal transaction in a write-ahead logging file system? (Select ALL that apply)

A) Transaction Begin (TxB) block with transaction ID
B) Data blocks being modified
C) Metadata blocks being modified (inodes, bitmaps)
D) Transaction End (TxE) block with checksum
E) Pointer to previous transaction

Provide your answer as a comma-separated list of letters (e.g., A, B, C)."""
    },
    4: {
        "title": "Crash Consistency - fsck Phases",
        "type": "MULTIPLE_CHOICE",
        "difficulty": "Medium",
        "topics": ["fsck", "File System Checker"],
        "expected": "B",
        "task": """During fsck Phase 1, what type of consistency check is primarily performed?

A) Directory structure validation and path checking
B) Inode, block pointer, and size checks
C) Reference count verification for link counts
D) Superblock and group descriptor validation

Provide your answer as a single letter (A, B, C, or D)."""
    },
    5: {
        "title": "Crash Consistency - Journal Write Amplification",
        "type": "CALCULATION",
        "difficulty": "Medium",
        "topics": ["Journaling", "Write Amplification"],
        "expected": "6.5",
        "task": """A file system uses data journaling to append a single 4KB block to a file. This operation requires updating:
- 1 data block (4KB)
- 1 inode block (4KB)
- 1 data bitmap block (4KB)

The journal uses a 512-byte TxB block and a 512-byte TxE block. What is the write amplification factor for this operation (total bytes written / user data bytes)?

Assume TxB and TxE each consume 1KB when aligned to disk sector boundaries.

Provide your numerical answer (e.g., 6.5)."""
    },
    6: {
        "title": "Crash Consistency - Metadata vs Data Journaling",
        "type": "TRUE_FALSE",
        "difficulty": "Easy",
        "topics": ["Journaling", "Crash Consistency"],
        "expected": "T,F,T,T,T,T,T,F",
        "task": """Answer T (True) or F (False) for each statement about journaling modes:

1. In metadata-only journaling, file data is never written to the journal ___
2. Metadata journaling has higher write amplification than data journaling ___
3. With ordered journaling (data=ordered), data blocks are written before the journal transaction commits ___
4. Data journaling guarantees both metadata and data consistency after crash recovery ___
5. Metadata journaling can result in old/garbage data appearing in files after a crash ___
6. The journal is typically located at a fixed position on the disk ___
7. Checkpointing moves data from the journal to its final location ___
8. A crashed transaction without TxE will be replayed during recovery ___

Provide your answer as a comma-separated list of T or F (e.g., T,F,T,T,T,T,T,F)."""
    },
    7: {
        "title": "Crash Consistency - Crash Scenario Classification",
        "type": "MULTIPLE_CHOICE",
        "difficulty": "Hard",
        "topics": ["Crash Consistency", "File System Corruption"],
        "expected": "B",
        "task": """A file append operation requires writing: (1) data block, (2) inode, (3) data bitmap. Only the inode and data bitmap are written before a crash (but not the data block). What type of file system inconsistency results?

A) Space leak - allocated block appears free
B) Garbage data - file points to uninitialized/old block contents
C) Duplicate allocation - block assigned to multiple files
D) Orphaned inode - inode not referenced by any directory

Provide your answer as a single letter (A, B, C, or D)."""
    },
    8: {
        "title": "Crash Consistency - Recovery Time Comparison",
        "type": "MULTIPLE_CHOICE",
        "difficulty": "Easy",
        "topics": ["Recovery", "fsck", "Journaling"],
        "expected": "B",
        "task": """Compare recovery time after a crash between fsck-based recovery and journal-based recovery for a 1TB file system that was 95% full at the time of crash. Which statement is correct?

A) fsck is faster because it only scans modified blocks
B) Journal recovery is faster because it only replays pending transactions
C) Both take approximately the same time proportional to disk size
D) fsck is faster because it can skip the journal entirely

Provide your answer as a single letter (A, B, C, or D)."""
    },
    9: {
        "title": "Crash Consistency - Journal Superblock Purpose",
        "type": "MULTIPLE_CHOICE",
        "difficulty": "Medium",
        "topics": ["Journaling", "Journal Superblock"],
        "expected": "B",
        "task": """What is the primary purpose of the journal superblock in a journaling file system?

A) To store a backup copy of the main file system superblock
B) To track which transactions have been checkpointed (journal head/tail pointers)
C) To store checksums for all journal blocks
D) To cache frequently accessed metadata

Provide your answer as a single letter (A, B, C, or D)."""
    },
    10: {
        "title": "Crash Consistency - Write-Ahead Logging Protocol",
        "type": "MULTIPLE_SELECT",
        "difficulty": "Medium",
        "topics": ["Write-Ahead Logging", "Journaling"],
        "expected": "A, B, C",
        "task": """Which of the following are requirements of the Write-Ahead Logging (WAL) protocol for crash consistency? (Select ALL that apply)

A) All modifications must be written to the log before being applied to the actual data structures
B) The transaction commit record must be on disk before reporting success to the application
C) Log records must be written in sequential order
D) The log must be on a separate physical disk from the data
E) Checkpointing must complete before any new transactions can start

Provide your answer as a comma-separated list of letters (e.g., A, B, C)."""
    },
    11: {
        "title": "Crash Consistency - Circular Log Wrap Time",
        "type": "CALCULATION",
        "difficulty": "Medium",
        "topics": ["Journaling", "Circular Log"],
        "expected": "33",
        "task": """A journaling file system has a 64 MB circular log with 4 KB blocks. Each transaction uses an average of 5 blocks (including TxB and TxE). The system performs 100 transactions per second. After how many seconds will the log wrap around (assuming checkpointing keeps up but does not free space faster than it is consumed)?

Provide your numerical answer as an integer (e.g., 33)."""
    },
    12: {
        "title": "Crash Consistency - Revoke Records",
        "type": "MULTIPLE_CHOICE",
        "difficulty": "Hard",
        "topics": ["Journaling", "Revoke Records"],
        "expected": "B",
        "task": """In ext3/ext4 journaling, what is the purpose of revoke records?

A) To cancel uncommitted transactions after a crash
B) To prevent replaying old journal entries for blocks that have been freed and reallocated
C) To reduce journal space usage by compressing repeated writes
D) To track which blocks have been modified since the last checkpoint

Provide your answer as a single letter (A, B, C, or D)."""
    }
}


def fix_question(i, data):
    parsed_dir = os.path.join(PARSED, f"question_{i:02d}")

    if not os.path.exists(parsed_dir):
        os.makedirs(parsed_dir, exist_ok=True)
        print(f"Created directory: {parsed_dir}")

    title = data["title"]
    qtype = data["type"]
    diff = data["difficulty"]
    topics = data["topics"]
    expected = data["expected"]
    task = data["task"]

    # Write input.txt
    input_txt = f"# {title}\n\n## Task\n\n{task}\n"
    with open(os.path.join(parsed_dir, 'input.txt'), 'w') as f:
        f.write(input_txt)

    # Write metadata.json
    metadata = {
        "title": title,
        "type": qtype,
        "difficulty": diff,
        "topics": topics,
        "category": "basic_understanding"
    }
    with open(os.path.join(parsed_dir, 'metadata.json'), 'w') as f:
        json.dump(metadata, f, indent=2)

    # Write evaluation.py
    eval_dir = os.path.join(parsed_dir, 'evaluation')
    os.makedirs(eval_dir, exist_ok=True)

    if qtype == "CALCULATION":
        eval_code = f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""

import re

def extract_number(response: str) -> float:
    """Extract a numerical answer from response."""
    numbers = re.findall(r'(\\d+(?:\\.\\d+)?)', response)
    if numbers:
        return float(numbers[-1])
    return None

def evaluate(response: str) -> dict:
    expected = {expected}
    parsed = extract_number(response)
    if parsed is None:
        return {{"score": 0.0, "error": "No number found"}}
    if expected == 0:
        correct = abs(parsed) < 0.01
    else:
        correct = abs(parsed - expected) / expected < 0.05
    return {{"score": 1.0 if correct else 0.0, "expected": expected, "parsed": parsed}}


if __name__ == "__main__":
    test_response = "{expected}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''
    elif qtype == "MULTIPLE_SELECT":
        # Parse expected answers for multi-select
        expected_set = set([x.strip() for x in expected.split(',')])
        expected_set_str = str(expected_set)
        eval_code = f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""

import re

def extract_letters(response: str) -> set:
    """Extract multiple letter answers from response."""
    response = response.upper()
    letters = set(re.findall(r'\\b([A-E])\\b', response))
    return letters

def evaluate(response: str) -> dict:
    expected = {expected_set_str}
    parsed = extract_letters(response)
    if parsed == expected:
        return {{"score": 1.0}}
    intersection = len(parsed & expected)
    union = len(parsed | expected)
    return {{"score": intersection / union if union > 0 else 0.0}}


if __name__ == "__main__":
    test_response = "{expected}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''
    elif qtype == "TRUE_FALSE":
        # Parse expected T/F list
        expected_list = [x.strip() for x in expected.split(',')]
        num_items = len(expected_list)
        eval_code = f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""

import re

def extract_tf_list(response: str) -> list:
    """Extract a list of T/F answers from response."""
    response = response.upper()
    tf_list = re.findall(r'\\b([TF])\\b', response)
    return tf_list

def evaluate(response: str) -> dict:
    expected = {expected_list}
    parsed = extract_tf_list(response)
    correct = sum(1 for i, v in enumerate(parsed) if i < {num_items} and v == expected[i])
    return {{"score": correct / {num_items}}}


if __name__ == "__main__":
    test_response = "{expected}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''
    else:  # MULTIPLE_CHOICE
        eval_code = f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""

import re

def extract_letter(response: str) -> str:
    """Extract a single letter answer (A, B, C, or D) from response."""
    response = response.strip().upper()
    if response in ['A', 'B', 'C', 'D']:
        return response
    patterns = [
        r'answer[:\\s]+([A-D])',
        r'\\b([A-D])\\)',
        r'\\b([A-D])\\b'
    ]
    for pattern in patterns:
        match = re.search(pattern, response, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return ''

def evaluate(response: str) -> dict:
    expected = "{expected}"
    parsed = extract_letter(response)
    return {{"score": 1.0 if parsed == expected else 0.0}}


if __name__ == "__main__":
    test_response = "{expected}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

    with open(os.path.join(eval_dir, 'evaluation.py'), 'w') as f:
        f.write(eval_code)

    # Write ref_answer.py
    ref_dir = os.path.join(parsed_dir, 'ref_answer')
    os.makedirs(ref_dir, exist_ok=True)
    ref_code = f'''#!/usr/bin/env python3
"""
Reference answer for: {title}
"""

def get_reference_answer():
    return "{expected}"

if __name__ == "__main__":
    print(get_reference_answer())
'''
    with open(os.path.join(ref_dir, 'ref_answer.py'), 'w') as f:
        f.write(ref_code)

    # Write output_structure.py
    if qtype == "CALCULATION":
        output_struct = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: float  # Numerical answer
'''
    elif qtype == "MULTIPLE_SELECT":
        output_struct = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str  # Comma-separated list of letters
'''
    elif qtype == "TRUE_FALSE":
        output_struct = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str  # Comma-separated list of T or F
'''
    else:
        output_struct = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str  # Single letter answer: A, B, C, or D
'''
    with open(os.path.join(parsed_dir, 'output_structure.py'), 'w') as f:
        f.write(output_struct)

    print(f"Processed question_{i:02d}: {title}")


if __name__ == "__main__":
    for i, data in QUESTIONS_DATA.items():
        fix_question(i, data)
    print("\nDone! All 12 crash_consistency/basic_understanding questions have been fixed.")
