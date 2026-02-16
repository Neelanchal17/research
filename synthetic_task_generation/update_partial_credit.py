#!/usr/bin/env python3
"""
Script to update all questions with binary 0/1 scoring to have partial credit.

Updates:
1. basic_understanding questions: Add justification field and 60/40 scoring
2. performance_modeling questions: Add graduated scoring based on answer proximity
"""

import os
import re
import glob
from pathlib import Path

BASE_DIR = Path("/home/daixuan2/Storage-System-Design-Benchmark-yq/synthetic_task_generation/generated_questions/claude-code-parsed")

# ============================================================================
# BASIC UNDERSTANDING UPDATES
# ============================================================================

NEW_OUTPUT_STRUCTURE_BASIC = '''from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for multiple choice response with justification."""
    answer: str  # Single letter answer: A, B, C, or D
    justification: str  # Brief explanation of why this answer is correct
'''

def get_updated_evaluate_basic(expected_answer: str, keywords: list) -> str:
    """Generate updated evaluate.py for basic_understanding with partial credit."""
    keywords_str = str(keywords)
    return f'''#!/usr/bin/env python3
"""
Evaluation script for basic understanding question.
Scoring: 60% for correct answer, 40% for justification quality.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re

# Keywords that indicate good understanding in justification
JUSTIFICATION_KEYWORDS = {keywords_str}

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

def evaluate_justification(justification: str) -> float:
    """Evaluate the quality of the justification (0.0 to 1.0)."""
    if not justification or len(justification.strip()) < 10:
        return 0.0

    justification_lower = justification.lower()

    # Count keyword matches
    matches = sum(1 for kw in JUSTIFICATION_KEYWORDS if kw.lower() in justification_lower)

    # Score based on keyword matches and length
    keyword_score = min(matches / max(len(JUSTIFICATION_KEYWORDS) * 0.3, 1), 1.0)

    # Length-based score (reasonable explanation should be 20-200 chars)
    length = len(justification.strip())
    if length < 20:
        length_score = 0.2
    elif length < 50:
        length_score = 0.5
    elif length < 100:
        length_score = 0.8
    else:
        length_score = 1.0

    # Combined score (keywords matter more)
    return 0.6 * keyword_score + 0.4 * length_score

def evaluate_llm_response(response: Response_structure):
    """Evaluate the response with partial credit."""
    expected = "{expected_answer}"

    # Score for correct answer (60%)
    parsed = extract_letter(response.answer)
    answer_score = 0.6 if parsed == expected else 0.0

    # Score for justification quality (40%)
    justification = getattr(response, 'justification', '')
    justification_quality = evaluate_justification(justification)
    justification_score = 0.4 * justification_quality

    # Total score
    total_score = answer_score + justification_score

    _passed = total_score >= 0.5
    _detailed = {{
        "score": total_score,
        "answer_correct": parsed == expected,
        "answer_given": parsed,
        "answer_expected": expected,
        "answer_score": answer_score,
        "justification_score": justification_score,
        "justification_quality": justification_quality
    }}

    return (_passed, _detailed, total_score, None)


if __name__ == "__main__":
    # Test
    test_response = Response_structure(answer="{expected_answer}", justification="Test justification")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {{result}}")
'''

def update_input_basic(input_path: Path) -> bool:
    """Update input.txt to ask for justification."""
    try:
        with open(input_path, 'r') as f:
            content = f.read()

        # Check if already has justification request
        if 'justification' in content.lower() or 'explain your reasoning' in content.lower():
            return False

        # Find the last line asking for answer and add justification request
        patterns_to_find = [
            r'(Provide your answer as a single letter.*)',
            r'(Answer with a single letter.*)',
            r'(Select the correct answer.*)',
            r'(\*\*Expected Answer:\*\*.*)',
        ]

        updated = False
        for pattern in patterns_to_find:
            if re.search(pattern, content, re.IGNORECASE):
                replacement = r'\1\n\nAlso provide a brief justification explaining why your chosen answer is correct.'
                content = re.sub(pattern, replacement, content, count=1, flags=re.IGNORECASE)
                updated = True
                break

        # If no specific pattern found, add at the end before any trailing whitespace
        if not updated:
            content = content.rstrip() + '\n\nProvide your answer as a single letter (A, B, C, or D) and a brief justification explaining your reasoning.\n'
            updated = True

        with open(input_path, 'w') as f:
            f.write(content)

        return updated
    except Exception as e:
        print(f"Error updating {input_path}: {e}")
        return False

def extract_expected_answer_from_evaluate(evaluate_path: Path) -> str:
    """Extract the expected answer from the evaluate.py file."""
    try:
        with open(evaluate_path, 'r') as f:
            content = f.read()

        # Look for expected = "X" pattern
        match = re.search(r'expected\s*=\s*["\']([A-D])["\']', content)
        if match:
            return match.group(1)
        return "B"  # Default
    except:
        return "B"

def extract_keywords_from_input(input_path: Path) -> list:
    """Extract relevant keywords from the input.txt for justification evaluation."""
    try:
        with open(input_path, 'r') as f:
            content = f.read().lower()

        # Extract common technical terms
        common_keywords = [
            'block', 'sector', 'disk', 'file', 'inode', 'cache', 'buffer',
            'write', 'read', 'sync', 'async', 'journal', 'log', 'metadata',
            'checksum', 'integrity', 'corruption', 'failure', 'recovery',
            'allocation', 'bitmap', 'pointer', 'directory', 'extent',
            'raid', 'stripe', 'parity', 'mirror', 'consistency', 'atomic',
            'ssd', 'flash', 'nand', 'wear', 'leveling', 'garbage',
            'latency', 'throughput', 'bandwidth', 'seek', 'rotation',
            'fsync', 'durability', 'crash', 'transaction', 'commit'
        ]

        found = [kw for kw in common_keywords if kw in content]
        return found[:10] if found else ['correct', 'answer', 'because']
    except:
        return ['correct', 'answer', 'because']


def update_ref_answer_basic(ref_path: Path) -> bool:
    """Update ref_answer.py to include justification."""
    try:
        with open(ref_path, 'r') as f:
            content = f.read()

        # Check if already has justification
        if 'justification' in content.lower():
            return False

        # Extract the derivation for justification
        derivation_match = re.search(r'Answer Derivation:\s*\n(.*?)(?:"""|\ndef)', content, re.DOTALL)
        justification = ""
        if derivation_match:
            derivation = derivation_match.group(1).strip()
            # Clean up the derivation for use as justification
            lines = [line.strip().lstrip('-').strip() for line in derivation.split('\n') if line.strip()]
            justification = ' '.join(lines)[:200]

        if not justification:
            justification = "This is the correct answer based on the technical concepts described."

        # Update the get_reference_answer function to return a dict
        old_return = re.search(r'return\s+["\']([A-D])["\']', content)
        if old_return:
            answer = old_return.group(1)
            new_content = re.sub(
                r'def get_reference_answer\(\)[^:]*:.*?return\s+["\'][A-D]["\']',
                f'''def get_reference_answer() -> dict:
    """Return the reference answer with justification."""
    return {{
        "answer": "{answer}",
        "justification": "{justification}"
    }}''',
                content,
                flags=re.DOTALL
            )

            with open(ref_path, 'w') as f:
                f.write(new_content)
            return True

        return False
    except Exception as e:
        print(f"Error updating ref_answer {ref_path}: {e}")
        return False

# ============================================================================
# PERFORMANCE MODELING UPDATES
# ============================================================================

NEW_OUTPUT_STRUCTURE_PERF = '''from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for numerical answer with reasoning."""
    answer: str  # The numerical answer
    reasoning: str  # Step-by-step reasoning showing how the answer was derived
'''

def get_updated_evaluate_perf(expected_value: float, tolerance: float = 0.05) -> str:
    """Generate updated evaluate.py for performance_modeling with graduated scoring."""
    return f'''#!/usr/bin/env python3
"""
Evaluation script for performance modeling question.
Graduated scoring based on answer proximity to expected value.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import math

EXPECTED_VALUE = {expected_value}
BASE_TOLERANCE = {tolerance}

def extract_number(response: str) -> float:
    """Extract a numerical value from the response."""
    # Try to find numbers in the response
    numbers = re.findall(r"[-+]?\\d*\\.?\\d+(?:[eE][-+]?\\d+)?", response)
    if numbers:
        # Return the last number found (usually the final answer)
        return float(numbers[-1])
    return None

def calculate_proximity_score(given: float, expected: float) -> float:
    """Calculate score based on how close the answer is to expected value."""
    if expected == 0:
        if given == 0:
            return 1.0
        return 0.0

    # Calculate relative error
    relative_error = abs(given - expected) / abs(expected)

    # Graduated scoring
    if relative_error <= BASE_TOLERANCE:  # Within 5%
        return 1.0
    elif relative_error <= BASE_TOLERANCE * 2:  # Within 10%
        return 0.8
    elif relative_error <= BASE_TOLERANCE * 4:  # Within 20%
        return 0.6
    elif relative_error <= BASE_TOLERANCE * 10:  # Within 50%
        return 0.4
    elif relative_error <= 1.0:  # Within 100%
        return 0.2
    else:
        return 0.0

def evaluate_reasoning(reasoning: str) -> float:
    """Evaluate the quality of the reasoning (0.0 to 1.0)."""
    if not reasoning or len(reasoning.strip()) < 10:
        return 0.0

    # Check for mathematical expressions and steps
    has_formula = bool(re.search(r'[=*/+\\-]', reasoning))
    has_numbers = bool(re.search(r'\\d+\\.?\\d*', reasoning))
    has_units = bool(re.search(r'(MB|GB|KB|ms|us|ns|s|%|bytes?|blocks?)', reasoning, re.IGNORECASE))

    length = len(reasoning.strip())

    score = 0.0
    if has_formula:
        score += 0.3
    if has_numbers:
        score += 0.3
    if has_units:
        score += 0.2
    if length > 50:
        score += 0.2

    return min(score, 1.0)

def evaluate_llm_response(response: Response_structure):
    """Evaluate the response with graduated partial credit."""
    # Parse the numerical answer (70% weight)
    parsed = extract_number(response.answer)

    if parsed is None:
        answer_score = 0.0
        proximity = 0.0
    else:
        proximity = calculate_proximity_score(parsed, EXPECTED_VALUE)
        answer_score = 0.7 * proximity

    # Evaluate reasoning quality (30% weight)
    reasoning = getattr(response, 'reasoning', '')
    reasoning_quality = evaluate_reasoning(reasoning)
    reasoning_score = 0.3 * reasoning_quality

    # Total score
    total_score = answer_score + reasoning_score

    _passed = total_score >= 0.5
    _detailed = {{
        "score": total_score,
        "answer_given": parsed,
        "answer_expected": EXPECTED_VALUE,
        "answer_proximity": proximity,
        "answer_score": answer_score,
        "reasoning_score": reasoning_score,
        "reasoning_quality": reasoning_quality
    }}

    return (_passed, _detailed, total_score, None)


if __name__ == "__main__":
    # Test
    test_response = Response_structure(answer=str(EXPECTED_VALUE), reasoning="Calculated using formula")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {{result}}")
'''

def extract_expected_value_from_evaluate_perf(evaluate_path: Path) -> tuple:
    """Extract the expected numerical value and tolerance from evaluate.py."""
    try:
        with open(evaluate_path, 'r') as f:
            content = f.read()

        # Look for expected = X.X pattern
        match = re.search(r'expected\s*=\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)', content)
        expected = float(match.group(1)) if match else 1.0

        # Look for tolerance
        tol_match = re.search(r'(?:abs\([^)]+\)\s*<\s*)([\d.]+)', content)
        tolerance = float(tol_match.group(1)) if tol_match else 0.05

        return expected, tolerance
    except:
        return 1.0, 0.05

def update_input_perf(input_path: Path) -> bool:
    """Update input.txt to ask for reasoning."""
    try:
        with open(input_path, 'r') as f:
            content = f.read()

        # Check if already has reasoning request
        if 'reasoning' in content.lower() or 'show your work' in content.lower() or 'step-by-step' in content.lower():
            return False

        # Add reasoning request
        content = content.rstrip() + '\n\nShow your step-by-step reasoning and calculations to arrive at the answer.\n'

        with open(input_path, 'w') as f:
            f.write(content)

        return True
    except Exception as e:
        print(f"Error updating {input_path}: {e}")
        return False

def update_ref_answer_perf(ref_path: Path) -> bool:
    """Update ref_answer.py to include reasoning."""
    try:
        with open(ref_path, 'r') as f:
            content = f.read()

        # Check if already has reasoning
        if 'reasoning' in content.lower() and 'return {' in content:
            return False

        # Extract the derivation for reasoning
        derivation_match = re.search(r'Answer Derivation:\s*\n(.*?)(?:"""|\ndef)', content, re.DOTALL)
        reasoning = ""
        if derivation_match:
            reasoning = derivation_match.group(1).strip()
            # Clean up
            reasoning = reasoning.replace('\n', ' ').replace('"', '\\"')[:300]

        if not reasoning:
            reasoning = "Calculated using the provided formulas and values."

        # Extract the answer value
        answer_match = re.search(r'return\s+["\']([^"\']+)["\']', content)
        if answer_match:
            answer = answer_match.group(1)
            new_content = re.sub(
                r'def get_reference_answer\(\)[^:]*:.*?return\s+["\'][^"\']+["\']',
                f'''def get_reference_answer() -> dict:
    """Return the reference answer with reasoning."""
    return {{
        "answer": "{answer}",
        "reasoning": "{reasoning}"
    }}''',
                content,
                flags=re.DOTALL
            )

            with open(ref_path, 'w') as f:
                f.write(new_content)
            return True

        return False
    except Exception as e:
        print(f"Error updating ref_answer {ref_path}: {e}")
        return False

# ============================================================================
# MAIN PROCESSING
# ============================================================================

def process_basic_understanding():
    """Process all basic_understanding questions."""
    print("\n" + "="*60)
    print("Processing basic_understanding questions...")
    print("="*60)

    count = 0
    errors = []

    for topic_dir in BASE_DIR.iterdir():
        if not topic_dir.is_dir():
            continue

        basic_dir = topic_dir / "basic_understanding"
        if not basic_dir.exists():
            continue

        for question_dir in basic_dir.iterdir():
            if not question_dir.is_dir() or not question_dir.name.startswith("question_"):
                continue

            evaluate_path = question_dir / "evaluate.py"
            output_path = question_dir / "output_structure.py"
            input_path = question_dir / "input.txt"
            ref_path = question_dir / "ref_answer" / "ref_answer.py"

            if not evaluate_path.exists():
                continue

            try:
                # Check if this has binary scoring
                with open(evaluate_path, 'r') as f:
                    eval_content = f.read()

                if '_score = 1.0 if' not in eval_content and 'score = 1.0 if' not in eval_content:
                    continue  # Already has partial credit

                # Extract expected answer
                expected = extract_expected_answer_from_evaluate(evaluate_path)

                # Extract keywords for justification evaluation
                keywords = extract_keywords_from_input(input_path)

                # Update output_structure.py
                with open(output_path, 'w') as f:
                    f.write(NEW_OUTPUT_STRUCTURE_BASIC)

                # Update evaluate.py
                new_evaluate = get_updated_evaluate_basic(expected, keywords)
                with open(evaluate_path, 'w') as f:
                    f.write(new_evaluate)

                # Update input.txt
                update_input_basic(input_path)

                # Update ref_answer
                if ref_path.exists():
                    update_ref_answer_basic(ref_path)

                count += 1
                print(f"  Updated: {question_dir.relative_to(BASE_DIR)}")

            except Exception as e:
                errors.append((str(question_dir), str(e)))
                print(f"  ERROR: {question_dir.relative_to(BASE_DIR)}: {e}")

    print(f"\nUpdated {count} basic_understanding questions")
    if errors:
        print(f"Errors: {len(errors)}")
    return count, errors

def process_performance_modeling():
    """Process all performance_modeling questions."""
    print("\n" + "="*60)
    print("Processing performance_modeling questions...")
    print("="*60)

    count = 0
    errors = []

    for topic_dir in BASE_DIR.iterdir():
        if not topic_dir.is_dir():
            continue

        perf_dir = topic_dir / "performance_modeling"
        if not perf_dir.exists():
            continue

        for question_dir in perf_dir.iterdir():
            if not question_dir.is_dir() or not question_dir.name.startswith("question_"):
                continue

            evaluate_path = question_dir / "evaluate.py"
            output_path = question_dir / "output_structure.py"
            input_path = question_dir / "input.txt"
            ref_path = question_dir / "ref_answer" / "ref_answer.py"

            if not evaluate_path.exists():
                continue

            try:
                # Check if this has binary scoring
                with open(evaluate_path, 'r') as f:
                    eval_content = f.read()

                if '_score = 1.0 if' not in eval_content and 'score = 1.0 if' not in eval_content:
                    continue  # Already has partial credit

                # Extract expected value and tolerance
                expected_value, tolerance = extract_expected_value_from_evaluate_perf(evaluate_path)

                # Update output_structure.py
                with open(output_path, 'w') as f:
                    f.write(NEW_OUTPUT_STRUCTURE_PERF)

                # Update evaluate.py
                new_evaluate = get_updated_evaluate_perf(expected_value, tolerance)
                with open(evaluate_path, 'w') as f:
                    f.write(new_evaluate)

                # Update input.txt
                update_input_perf(input_path)

                # Update ref_answer
                if ref_path.exists():
                    update_ref_answer_perf(ref_path)

                count += 1
                print(f"  Updated: {question_dir.relative_to(BASE_DIR)}")

            except Exception as e:
                errors.append((str(question_dir), str(e)))
                print(f"  ERROR: {question_dir.relative_to(BASE_DIR)}: {e}")

    print(f"\nUpdated {count} performance_modeling questions")
    if errors:
        print(f"Errors: {len(errors)}")
    return count, errors

def main():
    """Main entry point."""
    print("="*60)
    print("Updating questions to include partial credit scoring")
    print("="*60)

    basic_count, basic_errors = process_basic_understanding()
    perf_count, perf_errors = process_performance_modeling()

    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Basic understanding questions updated: {basic_count}")
    print(f"Performance modeling questions updated: {perf_count}")
    print(f"Total questions updated: {basic_count + perf_count}")

    total_errors = len(basic_errors) + len(perf_errors)
    if total_errors > 0:
        print(f"\nTotal errors: {total_errors}")
        print("\nError details:")
        for path, error in basic_errors + perf_errors:
            print(f"  {path}: {error}")

if __name__ == "__main__":
    main()
