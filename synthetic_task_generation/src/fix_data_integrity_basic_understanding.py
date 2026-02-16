#!/usr/bin/env python3
"""
Script to fix all data_integrity/basic_understanding questions.
1. Copy question content from ORIGIN to PARSED input.txt
2. Add missing helper functions to evaluation.py
3. Create output_structure.py with appropriate answer field
"""

import os

BASE_PARSED = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/data_integrity/basic_understanding'

# Question content from origin files
questions = {
    'question_01': {
        'input': '''# Basic Understanding Question 1: Disk Failure Modes
**Type:** MULTIPLE_CHOICE
**Difficulty:** Easy
**Topics:** Data Integrity, Disk Failures

**Question:**
What are the two types of single-block failures that modern storage systems must handle beyond complete disk failure?

A) Read errors and write errors
B) Latent sector errors (LSEs) and block corruption
C) Seek errors and rotational errors
D) Cache failures and controller failures

**Expected Answer:** B

**Answer Derivation:**
Modern disks exhibit two types of partial failures:
- Latent Sector Errors (LSEs): The disk detects the error via ECC and returns an error
- Block Corruption: Silent failures where data is corrupted but disk doesn't detect it
''',
        'type': 'MULTIPLE_CHOICE',
        'expected': 'B'
    },
    'question_02': {
        'input': '''# Basic Understanding Question 2: Silent vs Non-Silent Failures
**Type:** MULTIPLE_CHOICE
**Difficulty:** Medium
**Topics:** Data Integrity, Failure Detection

**Question:**
What is the key difference between LSEs (Latent Sector Errors) and block corruption?

A) LSEs occur on HDDs while corruption occurs on SSDs
B) LSEs are detected by the disk and reported as errors; corruption is silent
C) LSEs affect multiple blocks while corruption affects single blocks
D) LSEs are recoverable while corruption is not

**Expected Answer:** B

**Answer Derivation:**
LSEs are non-silent: the disk's internal ECC detects the error and returns an error to the host. Block corruption is silent: the disk returns bad data without any indication of a problem, making it much harder to detect.
''',
        'type': 'MULTIPLE_CHOICE',
        'expected': 'B'
    },
    'question_03': {
        'input': '''# Basic Understanding Question 3: Checksum Functions Comparison
**Type:** MULTIPLE_SELECT
**Difficulty:** Medium
**Topics:** Checksums, Data Integrity

**Question:**
Which of the following are valid checksum functions used in storage systems? (Select ALL that apply)

A) XOR-based checksum
B) Addition-based checksum (2's complement)
C) Fletcher checksum
D) Cyclic Redundancy Check (CRC)
E) SHA-256 cryptographic hash

**Expected Answer:** A, B, C, D

**Answer Derivation:**
Common checksum functions for storage integrity are XOR, addition, Fletcher, and CRC. While SHA-256 could theoretically be used, it's primarily a cryptographic hash and is too slow for typical storage checksum use cases.
''',
        'type': 'MULTIPLE_SELECT',
        'expected': '{"A", "B", "C", "D"}'
    },
    'question_04': {
        'input': '''# Basic Understanding Question 4: Misdirected Write Detection
**Type:** MULTIPLE_CHOICE
**Difficulty:** Medium
**Topics:** Data Integrity, Misdirected Writes

**Question:**
To detect misdirected writes (where data is written to the wrong location), what additional information should be stored with each block's checksum?

A) Timestamp of when the block was written
B) Physical identifier (disk number and sector offset)
C) Previous checksum value
D) Write count for the block

**Expected Answer:** B

**Answer Derivation:**
By storing the disk number and sector offset (physical ID) alongside the checksum, a misdirected write can be detected because the stored physical ID won't match the actual location where the block is found.
''',
        'type': 'MULTIPLE_CHOICE',
        'expected': 'B'
    },
    'question_05': {
        'input': '''# Basic Understanding Question 5: Lost Write Detection
**Type:** MULTIPLE_CHOICE
**Difficulty:** Hard
**Topics:** Data Integrity, Lost Writes

**Question:**
Why can't basic checksums (even with physical IDs) detect lost writes?

A) Lost writes corrupt the checksum itself
B) The old block has a valid checksum and correct physical ID
C) Lost writes only occur during power failures
D) Checksums are computed before the write completes

**Expected Answer:** B

**Answer Derivation:**
A lost write occurs when the disk reports success but never actually writes the data. The old data at that location has its original valid checksum and matching physical ID, so basic checksum verification passes. This is why systems like ZFS store checksums in parent blocks (inodes) to detect this failure mode.
''',
        'type': 'MULTIPLE_CHOICE',
        'expected': 'B'
    },
    'question_06': {
        'input': '''# Basic Understanding Question 6: Disk Scrubbing Purpose
**Type:** MULTIPLE_CHOICE
**Difficulty:** Easy
**Topics:** Data Integrity, Scrubbing

**Question:**
What is the primary purpose of disk scrubbing in storage systems?

A) To defragment the disk for better performance
B) To proactively detect data corruption before all copies are affected
C) To clear deleted file data for security
D) To balance wear across SSD cells

**Expected Answer:** B

**Answer Derivation:**
Disk scrubbing periodically reads all data and verifies checksums to detect corruption early. Without scrubbing, rarely-accessed data might become corrupted on all copies (due to "bit rot") before anyone notices, making recovery impossible.
''',
        'type': 'MULTIPLE_CHOICE',
        'expected': 'B'
    },
    'question_07': {
        'input': '''# Basic Understanding Question 7: Checksum Space Overhead
**Type:** CALCULATION
**Difficulty:** Easy
**Topics:** Checksums, Overhead

**Question:**
A storage system uses 8-byte checksums for each 4 KB data block. What is the space overhead percentage for storing checksums?

**Expected Answer:** 0.195

**Answer Derivation:**
Space overhead = checksum_size / data_size x 100
= 8 / 4096 x 100 = 0.195%
''',
        'type': 'CALCULATION',
        'expected': '0.195'
    },
    'question_08': {
        'input': '''# Basic Understanding Question 8: LSE Handling in RAID
**Type:** MULTIPLE_CHOICE
**Difficulty:** Medium
**Topics:** LSE, RAID

**Question:**
How does a RAID-5 system handle an LSE (latent sector error) encountered during normal read operation?

A) Returns an error to the application
B) Reconstructs the data from parity and other disks
C) Retries the read multiple times
D) Marks the disk as failed

**Expected Answer:** B

**Answer Derivation:**
Since LSEs are detected by the disk (returns error), RAID-5 can recover by reading the other blocks in the parity stripe and computing the missing data using XOR. This is standard RAID redundancy in action.
''',
        'type': 'MULTIPLE_CHOICE',
        'expected': 'B'
    },
    'question_09': {
        'input': '''# Basic Understanding Question 9: LSE During RAID Reconstruction
**Type:** MULTIPLE_CHOICE
**Difficulty:** Hard
**Topics:** LSE, RAID, Reconstruction

**Question:**
Why is encountering an LSE during RAID-5 disk reconstruction particularly problematic?

A) The reconstruction takes longer
B) The RAID controller must be restarted
C) Data loss occurs because there's no redundancy left to recover the missing block
D) The new replacement disk will also have errors

**Expected Answer:** C

**Answer Derivation:**
During reconstruction after a disk failure, RAID-5 has already lost its redundancy (the failed disk). If an LSE is found on one of the remaining disks while trying to reconstruct the failed disk's data, there's no way to recover that stripe - both the original disk data and the ability to compute it from parity are lost.
''',
        'type': 'MULTIPLE_CHOICE',
        'expected': 'C'
    },
    'question_10': {
        'input': '''# Basic Understanding Question 10: CRC Properties
**Type:** TRUE_FALSE
**Difficulty:** Medium
**Topics:** CRC, Checksums

**Question:**
Indicate True (T) or False (F) for each statement about CRC (Cyclic Redundancy Check):

1. CRC treats the data block as a large binary number ___
2. CRC uses division by an agreed-upon polynomial value ___
3. CRC can detect all possible data corruptions ___
4. CRC is commonly used in both storage and networking ___
5. CRC produces a fixed-size output regardless of input size ___

**Expected Answer:** T,T,F,T,T

**Answer Derivation:**
1. True - CRC treats data as a binary number and performs polynomial division
2. True - Division by a fixed polynomial (generator polynomial)
3. False - No checksum can detect all corruptions; collisions are possible
4. True - Used extensively in Ethernet, storage, and file formats
5. True - CRC-32 always produces 32 bits regardless of input
''',
        'type': 'TRUE_FALSE',
        'expected': '["T","T","F","T","T"]'
    },
    'question_11': {
        'input': '''# Basic Understanding Question 11: Checksum Collision
**Type:** MULTIPLE_CHOICE
**Difficulty:** Medium
**Topics:** Checksums, Collision

**Question:**
What is a checksum collision and why is it unavoidable?

A) When two storage devices compute different checksums for the same data
B) When two different data blocks produce the same checksum value
C) When a checksum is corrupted along with the data
D) When checksums from different algorithms are compared

**Expected Answer:** B

**Answer Derivation:**
A collision occurs when different data produces the same checksum. It's unavoidable because checksums compress large data (e.g., 4KB) into small summaries (e.g., 8 bytes). By the pigeonhole principle, many different inputs must map to the same output.
''',
        'type': 'MULTIPLE_CHOICE',
        'expected': 'B'
    },
    'question_12': {
        'input': '''# Basic Understanding Question 12: Fail-Partial Disk Model
**Type:** MULTIPLE_CHOICE
**Difficulty:** Medium
**Topics:** Disk Failure Models

**Question:**
What distinguishes the fail-partial disk model from the traditional fail-stop model?

A) Fail-partial allows for partial disk recovery
B) Fail-partial recognizes that disks can have block-level failures while otherwise functioning
C) Fail-partial only applies to SSDs
D) Fail-partial means disks fail gradually over time

**Expected Answer:** B

**Answer Derivation:**
The fail-stop model assumes disks either work completely or fail entirely. The fail-partial model (more realistic) recognizes that disks can be mostly working but have individual block failures (LSEs or corruption) - a more nuanced view needed for building reliable systems.
''',
        'type': 'MULTIPLE_CHOICE',
        'expected': 'B'
    }
}

# evaluation.py templates
def get_multiple_choice_eval(title, expected):
    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""
import re

def extract_letter(response: str) -> str:
    """Extract a single letter answer (A, B, C, or D) from response."""
    response = response.strip().upper()
    # Check if response is just the letter
    if response in ['A', 'B', 'C', 'D']:
        return response
    # Try to find pattern like 'Answer: X' or 'The answer is X'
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
    # Test with expected answer
    test_response = "{expected}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

def get_multiple_select_eval(title, expected_set):
    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""
import re

def extract_letters(response: str) -> set:
    """Extract multiple letter answers from response."""
    response = response.strip().upper()
    # Find all capital letters A-E
    letters = set(re.findall(r'\\b([A-E])\\b', response))
    return letters

def evaluate(response: str) -> dict:
    expected = {expected_set}
    parsed = extract_letters(response)
    if parsed == expected:
        return {{"score": 1.0}}
    intersection = len(parsed & expected)
    union = len(parsed | expected)
    return {{"score": intersection / union if union > 0 else 0.0}}


if __name__ == "__main__":
    # Test with expected answer
    test_response = "A, B, C, D"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

def get_calculation_eval(title, expected_value, tolerance=0.01):
    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""
import re

def extract_number(response: str) -> float:
    """Extract a numerical answer from response."""
    # Look for decimal numbers
    numbers = re.findall(r'(\\d+\\.\\d+|\\d+)', response)
    if numbers:
        return float(numbers[-1])
    return None

def evaluate(response: str) -> dict:
    expected = {expected_value}
    parsed = extract_number(response)
    # Accept answers within tolerance
    correct = abs(parsed - expected) < {tolerance} if parsed is not None else False
    return {{"score": 1.0 if correct else 0.0}}


if __name__ == "__main__":
    # Test with expected answer
    test_response = "{expected_value}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

def get_true_false_eval(title, expected_list, count):
    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
"""
import re

def extract_tf_list(response: str) -> list:
    """Extract True/False answers from response."""
    response = response.strip().upper()
    # Find T or F patterns
    tf_list = re.findall(r'\\b([TF])\\b', response)
    return tf_list

def evaluate(response: str) -> dict:
    expected = {expected_list}
    parsed = extract_tf_list(response)
    correct = sum(1 for i, v in enumerate(parsed) if i < len(expected) and v == expected[i])
    return {{"score": correct / {count}}}


if __name__ == "__main__":
    # Test with expected answer
    test_response = "{','.join(expected_list)}"
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

def get_output_structure(question_type):
    if question_type == 'MULTIPLE_CHOICE':
        return '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str  # Single letter answer: A, B, C, or D
'''
    elif question_type == 'MULTIPLE_SELECT':
        return '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str  # Comma-separated letters, e.g., "A, B, C, D"
'''
    elif question_type == 'CALCULATION':
        return '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: float  # Numerical answer
'''
    elif question_type == 'TRUE_FALSE':
        return '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str  # Comma-separated T/F values, e.g., "T,T,F,T,T"
'''
    return '''from pydantic import BaseModel

class Response_structure(BaseModel):
    answer: str
'''

def fix_question(q_name, q_data):
    q_dir = os.path.join(BASE_PARSED, q_name)

    # 1. Write input.txt
    input_path = os.path.join(q_dir, 'input.txt')
    with open(input_path, 'w') as f:
        f.write(q_data['input'])
    print(f"  - Updated {input_path}")

    # 2. Write evaluation.py
    eval_path = os.path.join(q_dir, 'evaluation', 'evaluation.py')
    q_type = q_data['type']
    title = q_name.replace('_', ' ').title()

    if q_type == 'MULTIPLE_CHOICE':
        eval_content = get_multiple_choice_eval(title, q_data['expected'])
    elif q_type == 'MULTIPLE_SELECT':
        eval_content = get_multiple_select_eval(title, q_data['expected'])
    elif q_type == 'CALCULATION':
        eval_content = get_calculation_eval(title, q_data['expected'])
    elif q_type == 'TRUE_FALSE':
        expected_list = q_data['expected'].strip('[]').replace('"', '').split(',')
        eval_content = get_true_false_eval(title, expected_list, len(expected_list))
    else:
        eval_content = get_multiple_choice_eval(title, q_data['expected'])

    with open(eval_path, 'w') as f:
        f.write(eval_content)
    print(f"  - Updated {eval_path}")

    # 3. Write output_structure.py
    output_path = os.path.join(q_dir, 'output_structure.py')
    output_content = get_output_structure(q_type)
    with open(output_path, 'w') as f:
        f.write(output_content)
    print(f"  - Created {output_path}")

def main():
    print("Fixing data_integrity/basic_understanding questions...")
    print("=" * 60)

    for q_name, q_data in questions.items():
        print(f"\nProcessing {q_name}...")
        fix_question(q_name, q_data)

    print("\n" + "=" * 60)
    print("All questions fixed successfully!")

if __name__ == '__main__':
    main()
