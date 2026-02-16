#!/usr/bin/env python3
"""
Evaluation script for: LFS Valid Pathnames After Operations
"""

import re
import json


def extract_letter(response: str, valid_options: list) -> str:
    """Extract a single letter answer from response."""
    response = response.strip().upper()
    if response in valid_options:
        return response
    patterns = [
        r'answer[:\s]+([A-Z])',
        r'\b([A-Z])\)',
        r'^([A-Z])$'
    ]
    for pattern in patterns:
        match = re.search(pattern, response, re.IGNORECASE)
        if match and match.group(1).upper() in valid_options:
            return match.group(1).upper()
    return ''


def evaluate(response: str) -> dict:
    """
    Evaluate the response for LFS valid pathnames analysis.

    Trace of operations:
    1. create file /foo -> /foo exists (inode 1, refs=1)
    2. create file /bar -> /bar exists (inode 2, refs=1)
    3. create directory /mydir -> /mydir exists (inode 3, refs=2)
    4. create file /mydir/baz -> /mydir/baz exists (inode 4, refs=1)
    5. delete file /bar -> /bar removed, inode 2 freed
    6. link /foo /mydir/foo_link -> /mydir/foo_link exists, inode 1 refs=2
    7. delete file /foo -> /foo removed, inode 1 refs=1 (still accessible via /mydir/foo_link)

    Final valid pathnames:
    - Directories: /, /mydir (2 directories)
    - Files: /mydir/baz, /mydir/foo_link (2 files)

    Expected answers:
    - Valid files: 2
    - Valid directories: 2
    - /foo valid: B (No)
    - /foo data accessible: A (Yes, through /mydir/foo_link)
    - /mydir/foo_link refs: 1
    """

    try:
        data = json.loads(response)
        valid_files = data.get("valid_files", -1)
        valid_directories = data.get("valid_directories", -1)
        foo_valid = data.get("foo_valid", "")
        foo_data_accessible = data.get("foo_data_accessible", "")
        foo_link_refs = data.get("foo_link_refs", -1)
    except (json.JSONDecodeError, TypeError):
        valid_files = -1
        valid_directories = -1
        foo_valid = ""
        foo_data_accessible = ""
        foo_link_refs = -1

    # Expected values
    expected_valid_files = 2
    expected_valid_directories = 2
    expected_foo_valid = "B"
    expected_foo_data_accessible = "A"
    expected_foo_link_refs = 1

    score = 0.0

    # Check valid files (20%)
    if valid_files == expected_valid_files:
        score += 0.20

    # Check valid directories (20%)
    if valid_directories == expected_valid_directories:
        score += 0.20

    # Check foo valid (20%)
    parsed_foo_valid = extract_letter(foo_valid, ['A', 'B']) if foo_valid else ""
    if parsed_foo_valid == expected_foo_valid:
        score += 0.20

    # Check foo data accessible (20%)
    parsed_foo_data = extract_letter(foo_data_accessible, ['A', 'B', 'C', 'D']) if foo_data_accessible else ""
    if parsed_foo_data == expected_foo_data_accessible:
        score += 0.20

    # Check foo_link refs (20%)
    if foo_link_refs == expected_foo_link_refs:
        score += 0.20

    return {"score": score}


if __name__ == "__main__":
    # Test with expected correct answer
    test_response = json.dumps({
        "valid_files": 2,
        "valid_directories": 2,
        "foo_valid": "B",
        "foo_data_accessible": "A",
        "foo_link_refs": 1
    })
    result = evaluate(test_response)
    print(f"Test result: {result}")
