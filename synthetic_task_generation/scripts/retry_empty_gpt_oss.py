#!/usr/bin/env python3
"""
Retry script for GPT-OSS trials with truly EMPTY responses.
Only retries trials where the model returned an empty string (not validation errors).
Saves raw response even when JSON parsing fails.

Usage:
  python retry_empty_gpt_oss.py                              # Use default timestamp
  python retry_empty_gpt_oss.py --timestamp 20260117_150344  # Specify timestamp
  python retry_empty_gpt_oss.py --dry-run                    # Just count, don't retry
"""

import os
import sys
import json
import glob
import time
import re
import argparse
import subprocess
from datetime import datetime
import importlib.util
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openai import OpenAI
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# Configuration
BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
MODEL = "gpt-oss-120b"
MODEL_NAME = "openai/gpt-oss-120b"
BASE_URL = "http://192.17.101.39:30000/v1"
MAX_RETRIES = 10
MAX_WORKERS = 16

# Thread-safe print
print_lock = threading.Lock()

def safe_print(msg):
    with print_lock:
        print(msg, flush=True)

def check_api_online():
    """Check if the API endpoint is online."""
    try:
        result = subprocess.run(
            ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}",
             "--connect-timeout", "10", f"{BASE_URL}/models"],
            capture_output=True, text=True, timeout=15
        )
        http_code = result.stdout.strip()
        return http_code == "200"
    except Exception as e:
        safe_print(f"Error checking API: {e}")
        return False

def load_output_structure(output_structure_path: str):
    for mod_name in list(sys.modules.keys()):
        if 'output_structure' in mod_name:
            del sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location("output_structure", output_structure_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Response_structure

def load_evaluator(evaluate_path: str):
    for mod_name in list(sys.modules.keys()):
        if 'evaluator' in mod_name or 'evaluate' in mod_name:
            del sys.modules[mod_name]
    evaluator_dir = os.path.dirname(evaluate_path)
    sys.path.insert(0, evaluator_dir)
    spec = importlib.util.spec_from_file_location("evaluator", evaluate_path)
    evaluator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    evaluate_fn = evaluator.evaluate_llm_response
    sys.path.pop(0)
    return evaluate_fn

def get_json_schema_prompt(response_structure):
    """Generate a prompt suffix describing the expected JSON schema."""
    schema = response_structure.model_json_schema()
    properties = schema.get('properties', {})
    required = schema.get('required', [])

    fields = []
    for name, prop in properties.items():
        field_type = prop.get('type', 'string')
        desc = prop.get('description', '')
        req = "(required)" if name in required else "(optional)"
        fields.append(f'  "{name}": <{field_type}> {req} {desc}')

    return "\n\nRespond with a JSON object in this exact format:\n{\n" + ",\n".join(fields) + "\n}"

def query_model_raw(prompt: str, response_structure, question_path: str = "", attempt: int = 0):
    """Query GPT-OSS model and return raw content along with parsed response."""
    client = OpenAI(api_key="dummy", base_url=BASE_URL, timeout=600.0)

    schema_prompt = get_json_schema_prompt(response_structure)
    full_prompt = prompt + schema_prompt

    messages = [{"role": "user", "content": full_prompt}]

    safe_print(f"  [{question_path}] Attempt {attempt}: Sending API request...")

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        max_tokens=10000,
        extra_body={"thinking": {"type": "enabled"}}
    )

    input_tokens = response.usage.prompt_tokens if response.usage else 0
    output_tokens = response.usage.completion_tokens if response.usage else 0

    content = response.choices[0].message.content
    raw_content = content  # Save raw content

    # Log raw response info
    content_len = len(content) if content else 0
    safe_print(f"  [{question_path}] Attempt {attempt}: Got response ({content_len} chars, {output_tokens} tokens)")

    # Check for empty content
    if not content or content.strip() == "":
        safe_print(f"  [{question_path}] Attempt {attempt}: EMPTY RESPONSE")
        return None, raw_content, input_tokens, output_tokens, "Empty response from model"

    # Log first 200 chars of response
    preview = content[:200].replace('\n', ' ')
    safe_print(f"  [{question_path}] Attempt {attempt}: Preview: {preview}...")

    # Try to parse JSON
    json_data = None
    try:
        json_data = json.loads(content)
        safe_print(f"  [{question_path}] Attempt {attempt}: JSON parsed directly")
    except json.JSONDecodeError:
        # Try to extract JSON after <|channel|>final<|message|> marker (GPT-OSS format)
        final_match = re.search(r'<\|channel\|>final<\|message\|>\s*(\{.*)', content, re.DOTALL)
        if final_match:
            json_text = final_match.group(1)
            try:
                json_data = json.loads(json_text)
                safe_print(f"  [{question_path}] Attempt {attempt}: JSON extracted after final marker")
            except json.JSONDecodeError:
                # Try to find just the JSON object part
                brace_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', json_text)
                if brace_match:
                    try:
                        json_data = json.loads(brace_match.group())
                        safe_print(f"  [{question_path}] Attempt {attempt}: JSON extracted via nested regex")
                    except json.JSONDecodeError:
                        pass

        # Fallback: try general regex from the end of the content
        if json_data is None:
            # Find the last complete JSON object
            matches = list(re.finditer(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content))
            if matches:
                for match in reversed(matches):
                    try:
                        json_data = json.loads(match.group())
                        safe_print(f"  [{question_path}] Attempt {attempt}: JSON extracted via fallback regex")
                        break
                    except json.JSONDecodeError:
                        continue

        if json_data is None:
            safe_print(f"  [{question_path}] Attempt {attempt}: JSON PARSE FAILED - no valid JSON found")
            return None, raw_content, input_tokens, output_tokens, f"JSON parse error: no valid JSON found"

    # Try to validate with pydantic
    try:
        parsed_response = response_structure(**json_data)
        safe_print(f"  [{question_path}] Attempt {attempt}: Pydantic validation OK")
        return parsed_response, raw_content, input_tokens, output_tokens, None
    except Exception as e:
        safe_print(f"  [{question_path}] Attempt {attempt}: VALIDATION ERROR: {str(e)[:50]}")
        return None, raw_content, input_tokens, output_tokens, f"Validation error: {str(e)}"

def _convert_to_serializable(obj):
    if obj is None:
        return None
    if hasattr(obj, "item"):
        return obj.item()
    elif hasattr(obj, "model_dump"):
        return obj.model_dump()
    elif hasattr(obj, "__dict__"):
        return {k: _convert_to_serializable(v) for k, v in obj.__dict__.items()}
    elif isinstance(obj, dict):
        return {k: _convert_to_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_convert_to_serializable(item) for item in obj]
    elif isinstance(obj, (int, float, str, bool, type(None))):
        return obj
    else:
        return str(obj)

def is_truly_empty_response(log_file):
    """Check if a trial has a truly empty response (model returned nothing)."""
    try:
        with open(log_file, 'r') as f:
            data = json.load(f)

        # Check error_traceback for the specific empty response error
        error_traceback = data.get('error_traceback', '')
        error = data.get('error', '')

        # Truly empty: "Expecting value: line 1 column 1 (char 0)" means empty string
        if 'Expecting value: line 1 column 1 (char 0)' in error_traceback:
            return True

        # Also check for explicit empty response error
        if 'Empty response from model' in error:
            return True

        return False
    except Exception as e:
        return False

def find_empty_trials(timestamp):
    """Find all trial files with truly empty responses."""
    empty_trials = []

    # Find all log directories with the given timestamp
    pattern = os.path.join(BASE_DIR, "*", "*", "*", "logs", timestamp, "trial_*_gpt_oss_120b.json")
    log_files = glob.glob(pattern)

    safe_print(f"Found {len(log_files)} total trial log files")

    for log_file in log_files:
        if is_truly_empty_response(log_file):
            try:
                with open(log_file, 'r') as f:
                    data = json.load(f)

                # Extract question path and trial number
                parts = log_file.split('/')
                logs_idx = parts.index('logs')
                question_path = '/'.join(parts[parts.index('claude-code-parsed')+1:logs_idx])
                trial_num = int(data.get('trial', 0))

                empty_trials.append({
                    'log_file': log_file,
                    'question_path': question_path,
                    'trial_num': trial_num
                })
            except Exception as e:
                safe_print(f"Error reading {log_file}: {e}")

    return empty_trials

def retry_trial(trial_info, timestamp):
    """Retry a single trial with up to MAX_RETRIES attempts."""
    question_path = trial_info['question_path']
    trial_num = trial_info['trial_num']
    log_file = trial_info['log_file']

    full_path = os.path.join(BASE_DIR, question_path)
    prompt_path = os.path.join(full_path, "input.txt")
    output_structure_path = os.path.join(full_path, "output_structure.py")
    evaluate_path = os.path.join(full_path, "evaluate.py")

    # Read prompt
    with open(prompt_path, 'r') as f:
        prompt = f.read().strip()

    Response_structure = load_output_structure(output_structure_path)

    # Load evaluator if it exists
    evaluate_fn = None
    if os.path.exists(evaluate_path):
        evaluate_fn = load_evaluator(evaluate_path)

    last_raw_content = None
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            parsed_response, raw_content, input_tokens, output_tokens, parse_error = query_model_raw(
                prompt, Response_structure, question_path=f"{question_path} t{trial_num}", attempt=attempt
            )
            last_raw_content = raw_content

            # Check if we got a non-empty response (even if parsing failed)
            if raw_content and raw_content.strip():
                if parsed_response is not None:
                    # Successfully parsed - evaluate and save
                    try:
                        if evaluate_fn:
                            eval_result = evaluate_fn(parsed_response)
                            # Handle different return types: object with .score, dict with 'score', or tuple (score, details)
                            if hasattr(eval_result, 'score'):
                                score = eval_result.score
                            elif isinstance(eval_result, dict):
                                score = eval_result.get('score', 0.0)
                            elif isinstance(eval_result, tuple):
                                score = eval_result[0] if len(eval_result) > 0 else 0.0
                            else:
                                score = float(eval_result) if eval_result is not None else 0.0
                        else:
                            eval_result = {"note": "No evaluator available"}
                            score = 0.0
                    except Exception as eval_err:
                        safe_print(f"  [{question_path} t{trial_num}] EVALUATE ERROR: {str(eval_err)[:100]}")
                        eval_result = {"error": str(eval_err)}
                        score = 0.0

                    log_entry = {
                        "trial": trial_num,
                        "timestamp": datetime.now().isoformat(),
                        "model": MODEL,
                        "run_timestamp": timestamp,
                        "question_path": question_path,
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": input_tokens + output_tokens,
                        "prompt_length": len(prompt),
                        "llm_response": _convert_to_serializable(parsed_response),
                        "raw_response": raw_content,
                        "score": float(score),
                        "passed": float(score) >= 0.5,
                        "evaluation_result": _convert_to_serializable(eval_result),
                        "error": None,
                        "error_traceback": None,
                        "retry_attempt": attempt
                    }

                    with open(log_file, 'w') as f:
                        json.dump(log_entry, f, indent=2)

                    return {
                        'question_path': question_path,
                        'trial_num': trial_num,
                        'success': True,
                        'score': float(score),
                        'attempts': attempt,
                        'had_content': True
                    }
                else:
                    # Got content but parsing failed - save raw and mark as done (not empty)
                    log_entry = {
                        "trial": trial_num,
                        "timestamp": datetime.now().isoformat(),
                        "model": MODEL,
                        "run_timestamp": timestamp,
                        "question_path": question_path,
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": input_tokens + output_tokens,
                        "prompt_length": len(prompt),
                        "llm_response": None,
                        "raw_response": raw_content,
                        "score": 0.0,
                        "passed": False,
                        "evaluation_result": None,
                        "error": parse_error,
                        "error_traceback": None,
                        "retry_attempt": attempt
                    }

                    with open(log_file, 'w') as f:
                        json.dump(log_entry, f, indent=2)

                    return {
                        'question_path': question_path,
                        'trial_num': trial_num,
                        'success': False,
                        'score': 0.0,
                        'attempts': attempt,
                        'had_content': True,
                        'error': parse_error
                    }
            else:
                # Still empty, continue retrying
                last_error = "Empty response"
                if attempt < MAX_RETRIES:
                    time.sleep(1)
                    continue

        except Exception as e:
            last_error = str(e)
            last_raw_content = None
            if attempt < MAX_RETRIES:
                time.sleep(1)
                continue

    # All retries exhausted, still empty
    log_entry = {
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "model": MODEL,
        "run_timestamp": timestamp,
        "question_path": question_path,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "prompt_length": len(prompt),
        "llm_response": None,
        "raw_response": last_raw_content,
        "score": 0.0,
        "passed": False,
        "evaluation_result": None,
        "error": f"Still empty after {MAX_RETRIES} retries: {last_error}",
        "error_traceback": None,
        "retry_attempts": MAX_RETRIES
    }

    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2)

    return {
        'question_path': question_path,
        'trial_num': trial_num,
        'success': False,
        'error': last_error,
        'attempts': MAX_RETRIES,
        'had_content': False
    }

def verify_no_empty_responses(timestamp):
    """Double-check that no empty responses remain."""
    empty_count = 0
    empty_trials = []

    pattern = os.path.join(BASE_DIR, "*", "*", "*", "logs", timestamp, "trial_*_gpt_oss_120b.json")
    log_files = glob.glob(pattern)

    for log_file in log_files:
        if is_truly_empty_response(log_file):
            empty_count += 1
            empty_trials.append(log_file)

    return empty_count, empty_trials

def main():
    parser = argparse.ArgumentParser(description='Retry GPT-OSS trials with truly empty responses')
    parser.add_argument('--timestamp', type=str, default='20260117_150344',
                        help='Run timestamp to process (default: 20260117_150344)')
    parser.add_argument('--workers', type=int, default=MAX_WORKERS,
                        help=f'Number of parallel workers (default: {MAX_WORKERS})')
    parser.add_argument('--dry-run', action='store_true',
                        help='Just count empty trials, do not retry')
    args = parser.parse_args()

    timestamp = args.timestamp

    print("=" * 80)
    print("GPT-OSS Empty Response Retry Script")
    print("=" * 80)
    print(f"Timestamp: {timestamp}")
    print(f"Max retries per trial: {MAX_RETRIES}")
    print(f"Workers: {args.workers}")
    print(f"Mode: {'DRY RUN' if args.dry_run else 'LIVE'}")
    print("=" * 80)

    # Find empty trials first
    print("\nFinding trials with truly empty responses...")
    print("(Only retrying where model returned empty string, NOT validation errors)")
    empty_trials = find_empty_trials(timestamp)
    print(f"Found {len(empty_trials)} trials with truly empty responses")

    if not empty_trials:
        print("No empty trials to retry!")
        return

    # Show some examples
    print("\nExample empty trials:")
    for trial in empty_trials[:5]:
        print(f"  - {trial['question_path']} trial {trial['trial_num']}")
    if len(empty_trials) > 5:
        print(f"  ... and {len(empty_trials) - 5} more")

    if args.dry_run:
        print("\nDry run complete. Use without --dry-run to actually retry.")
        return

    # Check API is online
    print("\nChecking if API is online...")
    if not check_api_online():
        print(f"ERROR: API at {BASE_URL} is not responding!")
        print("Please ensure the server is running before retrying.")
        sys.exit(1)
    print("API is online!")

    # Retry with progress
    print(f"\nRetrying {len(empty_trials)} trials with up to {MAX_RETRIES} attempts each...")
    print("-" * 80)

    success_count = 0
    fail_count = 0
    had_content_count = 0
    total_attempts = 0

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(retry_trial, trial, timestamp): trial
                   for trial in empty_trials}

        for i, future in enumerate(as_completed(futures), 1):
            result = future.result()
            total_attempts += result.get('attempts', 0)

            if result.get('had_content', False):
                had_content_count += 1

            if result['success']:
                success_count += 1
                safe_print(f"[{i}/{len(empty_trials)}] {result['question_path']} trial {result['trial_num']}: "
                          f"SUCCESS (score={result['score']:.2f}, attempts={result['attempts']})")
            else:
                fail_count += 1
                error_msg = result.get('error', 'Unknown error')
                if result.get('had_content'):
                    safe_print(f"[{i}/{len(empty_trials)}] {result['question_path']} trial {result['trial_num']}: "
                              f"GOT CONTENT (parse failed, attempts={result['attempts']}) - {error_msg[:50]}")
                else:
                    safe_print(f"[{i}/{len(empty_trials)}] {result['question_path']} trial {result['trial_num']}: "
                              f"STILL EMPTY after {result['attempts']} attempts")

    # Verify no empty responses remain
    print("\n" + "=" * 80)
    print("VERIFICATION: Checking for remaining empty responses...")
    remaining_empty, remaining_trials = verify_no_empty_responses(timestamp)

    # Summary
    print("=" * 80)
    print("RETRY COMPLETE")
    print("=" * 80)
    print(f"Total trials processed: {len(empty_trials)}")
    print(f"Successful (parsed & scored): {success_count} ({100*success_count/len(empty_trials):.1f}%)")
    print(f"Got content (but parse failed): {had_content_count - success_count}")
    print(f"Still empty after retries: {len(empty_trials) - had_content_count}")
    print(f"Total API attempts: {total_attempts}")
    print(f"Average attempts per trial: {total_attempts/len(empty_trials):.1f}")
    print("-" * 80)
    print(f"REMAINING EMPTY RESPONSES: {remaining_empty}")
    if remaining_empty > 0:
        print("WARNING: Some trials still have empty responses!")
        for trial in remaining_trials[:10]:
            print(f"  - {trial}")
        if remaining_empty > 10:
            print(f"  ... and {remaining_empty - 10} more")
    else:
        print("SUCCESS: No empty responses remain!")
    print("=" * 80)

if __name__ == "__main__":
    main()
