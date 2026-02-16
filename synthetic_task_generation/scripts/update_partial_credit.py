#!/usr/bin/env python3
"""
Script to update all questions with proper partial credit scoring.

This script updates evaluate.py files for all question types to ensure
partial credit is available instead of binary (0 or 1) scoring.
"""

import os
import re
import glob
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent / "generated_questions" / "claude-code-parsed"


def extract_expected_and_tolerance(content: str):
    """Extract expected value and tolerance from evaluate.py content."""
    # Pattern 1: Simple expected = X with abs() < tolerance (absolute tolerance, no variable)
    exp_match = re.search(r'\bexpected\s*=\s*([0-9.]+)', content)
    tol_match = re.search(r'\btolerance\s*=\s*([0-9.]+)', content)
    if exp_match and tol_match:
        expected = exp_match.group(1)
        tolerance = tol_match.group(1)
        # Check for absolute vs relative
        if 'relative_error' in content:
            return expected, tolerance, "percentage"
        else:
            return expected, tolerance, "absolute"

    # Pattern 2: EXPECTED_VALUE and TOLERANCE with percentage
    exp_match = re.search(r'EXPECTED_VALUE\s*=\s*([0-9.]+)', content)
    tol_match = re.search(r'TOLERANCE\s*=\s*([0-9.]+)', content)
    if exp_match and tol_match:
        return exp_match.group(1), tol_match.group(1), "percentage"

    # Pattern 3: EXPECTED_NUMERIC with hardcoded tolerance
    exp_match = re.search(r'EXPECTED_NUMERIC\s*=\s*([0-9.]+)', content)
    tol_match = re.search(r'abs\([^)]*-\s*EXPECTED_NUMERIC\)\s*<\s*([0-9.]+)', content)
    if exp_match and tol_match:
        return exp_match.group(1), tol_match.group(1), "absolute"

    # Pattern 4: EXPECTED_ANSWER with calculated tolerance
    exp_match = re.search(r'EXPECTED_ANSWER\s*=\s*([0-9.]+)', content)
    if exp_match:
        # Check for calculated tolerance like max(abs(EXPECTED_ANSWER) * 0.1, 1)
        tol_match = re.search(r'max\(abs\(EXPECTED_ANSWER\)\s*\*\s*([0-9.]+)', content)
        if tol_match:
            expected = exp_match.group(1)
            tolerance_pct = float(tol_match.group(1))
            # Use the percentage
            return expected, str(tolerance_pct), "percentage"
        # Otherwise use default tolerance
        return exp_match.group(1), "0.1", "percentage"

    # Pattern 5: expected = X with hardcoded tolerance in abs comparison
    exp_match = re.search(r'\bexpected\s*=\s*([0-9.]+)', content)
    tol_match = re.search(r'abs\(parsed\s*-\s*expected\)\s*<\s*([0-9.]+)', content)
    if exp_match and tol_match:
        return exp_match.group(1), tol_match.group(1), "absolute"

    return None, None, None


def create_tiered_evaluate_absolute(expected: str, tolerance: str) -> str:
    """Create tiered evaluation function for absolute tolerance."""
    return f'''def evaluate_llm_response(response: Response_structure):
    """
    Evaluate with tiered partial credit based on answer accuracy.

    Scoring tiers:
    - 1.0: Within {tolerance} of expected ({expected})
    - 0.75: Within {float(tolerance)*2} of expected
    - 0.5: Within {float(tolerance)*4} of expected
    - 0.25: Within {float(tolerance)*8} of expected
    - 0.0: Outside all tolerances
    """
    response_str = response.answer
    import re
    expected = {expected}
    tolerance = {tolerance}

    numbers = re.findall(r"(\\d+\\.?\\d*)", response_str)
    if numbers:
        parsed = float(numbers[-1])
        diff = abs(parsed - expected)

        # Tiered partial credit scoring
        if diff < tolerance:
            _score = 1.0
        elif diff < tolerance * 2:
            _score = 0.75
        elif diff < tolerance * 4:
            _score = 0.5
        elif diff < tolerance * 8:
            _score = 0.25
        else:
            _score = 0.0

        _passed = _score >= 0.5
        return (_passed, {{"score": _score, "expected": expected, "parsed": parsed, "diff": diff}}, _score, None)

    _score = 0.0
    _passed = _score >= 0.5
    return (_passed, {{"score": 0.0, "error": "Could not parse number from response"}}, _score, None)'''


def create_tiered_evaluate_percentage(expected: str, tolerance: str) -> str:
    """Create tiered evaluation function for percentage tolerance."""
    return f'''EXPECTED_VALUE = {expected}
TOLERANCE = {tolerance}  # Base tolerance for full credit

def extract_number(response: str) -> float:
    """Extract the numerical answer from response."""
    import re
    numbers = re.findall(r'(\\d+(?:\\.\\d+)?)', response)
    if numbers:
        return float(numbers[-1])
    return None

def evaluate_llm_response(response: Response_structure):
    """
    Evaluate with tiered partial credit based on answer accuracy.

    Scoring tiers (based on percentage error):
    - 1.0: Within {float(tolerance)*100}% of expected ({expected})
    - 0.75: Within {float(tolerance)*200}% of expected
    - 0.5: Within {float(tolerance)*400}% of expected
    - 0.25: Within {float(tolerance)*800}% of expected
    - 0.0: Outside all tolerances
    """
    parsed_value = extract_number(response.answer)

    if parsed_value is None:
        return (False, {{"score": 0.0, "error": "Could not extract numerical answer"}}, 0.0, None)

    # Calculate percentage error
    if EXPECTED_VALUE == 0:
        error_pct = abs(parsed_value) if parsed_value != 0 else 0
    else:
        error_pct = abs(parsed_value - EXPECTED_VALUE) / abs(EXPECTED_VALUE)

    # Tiered partial credit scoring
    if error_pct <= TOLERANCE:
        score = 1.0
    elif error_pct <= TOLERANCE * 2:
        score = 0.75
    elif error_pct <= TOLERANCE * 4:
        score = 0.5
    elif error_pct <= TOLERANCE * 8:
        score = 0.25
    else:
        score = 0.0

    _result = {{
        "score": score,
        "expected": EXPECTED_VALUE,
        "parsed": parsed_value,
        "error_pct": error_pct
    }}

    _passed = score >= 0.5
    return (_passed, _result, score, None)'''


def update_performance_modeling_evaluate(file_path: str) -> bool:
    """Update performance_modeling evaluate.py to use tiered partial credit."""
    with open(file_path, 'r') as f:
        content = f.read()

    # Skip if already updated (has tiered scoring docstring)
    if "tiered partial credit" in content.lower():
        return False

    expected, tolerance, tol_type = extract_expected_and_tolerance(content)

    if not expected or not tolerance:
        print(f"  Could not extract expected/tolerance from: {file_path}")
        return False

    # Extract the docstring for the evaluation script name
    docstring_match = re.search(r'"""[^"]*(?:Evaluation script for:)?\s*([^"]+)"""', content)
    docstring_title = docstring_match.group(1).strip() if docstring_match else "Performance Modeling Question"

    # Build header
    header = f'''#!/usr/bin/env python3
"""
Evaluation script for: {docstring_title}
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

'''

    # Create appropriate tiered function
    if tol_type == "absolute":
        new_func = create_tiered_evaluate_absolute(expected, tolerance)
    else:
        new_func = create_tiered_evaluate_percentage(expected, tolerance)

    # Preserve the main block
    main_block = f'''

if __name__ == "__main__":
    # Test with expected answer
    test_response = Response_structure(answer=str({expected}))
    result = evaluate_llm_response(test_response)
    print(f"Test result: {{result}}")
'''

    new_content = header + new_func + main_block

    with open(file_path, 'w') as f:
        f.write(new_content)

    return True


def update_performance_modeling_input(file_path: str) -> bool:
    """Update input.txt to mention partial credit scoring."""
    with open(file_path, 'r') as f:
        content = f.read()

    # Skip if already mentions partial credit
    if "partial credit" in content.lower():
        return False

    # Add partial credit note to guidelines section
    guidelines_pattern = r'(## Important Guidelines\n)'
    if re.search(guidelines_pattern, content):
        new_note = r'''\1
**Note: Partial credit is available.** Answers closer to the correct value receive higher scores.

'''
        content = re.sub(guidelines_pattern, new_note, content)
        with open(file_path, 'w') as f:
            f.write(content)
        return True

    return False


def process_all_performance_modeling():
    """Process all performance_modeling questions."""
    pattern = str(BASE_DIR / "**/performance_modeling/**/evaluate.py")
    files = glob.glob(pattern, recursive=True)

    updated_count = 0
    skipped_count = 0
    failed_files = []
    for f in files:
        if update_performance_modeling_evaluate(f):
            updated_count += 1
            print(f"Updated: {f}")
        else:
            with open(f, 'r') as fh:
                if "tiered partial credit" not in fh.read().lower():
                    failed_files.append(f)
            skipped_count += 1

    # Also update input.txt files
    input_pattern = str(BASE_DIR / "**/performance_modeling/**/input.txt")
    input_files = glob.glob(input_pattern, recursive=True)

    input_updated = 0
    for f in input_files:
        if update_performance_modeling_input(f):
            input_updated += 1

    print(f"\nUpdated {updated_count} evaluate.py files")
    print(f"Skipped {skipped_count} evaluate.py files (already updated or parse error)")
    print(f"Updated {input_updated} input.txt files")

    if failed_files:
        print(f"\nFailed to parse {len(failed_files)} files:")
        for f in failed_files[:10]:
            print(f"  - {f}")
        if len(failed_files) > 10:
            print(f"  ... and {len(failed_files) - 10} more")

    return updated_count, failed_files


if __name__ == "__main__":
    print("Updating performance_modeling questions with partial credit...\n")
    process_all_performance_modeling()
