#!/usr/bin/env python3
"""
Process results from a completed Gemini batch job.

Features:
- Reads job IDs from gemini_batch_jobs.json (or specify manually)
- Waits for job completion if not done
- Evaluates and saves results

Usage:
  python process_gemini_batch_results.py                     # Process latest job
  python process_gemini_batch_results.py --list              # List all tracked jobs
  python process_gemini_batch_results.py --job <job_id>      # Process specific job
  python process_gemini_batch_results.py --index 0           # Process job by index (0=latest)
  python process_gemini_batch_results.py --no-wait           # Don't wait, just check status
"""

import os
import sys
import json
import glob
import time
import re
import argparse
from datetime import datetime
import importlib.util
import traceback

from google import genai
from dotenv import load_dotenv

load_dotenv()

# Configuration
BASE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "generated_questions", "claude-code-parsed")
DEFAULT_MODEL = "gemini-3-pro-preview"
NUM_TRIALS = 1


def model_to_filename(model: str) -> str:
    """Convert model name to safe filename format (e.g., 'gemini-3-pro-preview' -> 'gemini_3_pro')."""
    # Remove 'preview' suffix and replace hyphens with underscores
    name = model.replace("-preview", "").replace("-", "_")
    return name

# Job tracking file
JOBS_FILE = os.path.join(os.path.dirname(__file__), "gemini_batch_jobs.json")

# Load API key
API_KEY_FILE = os.path.join(os.path.dirname(__file__), ".gemini_api_key")
if os.path.exists(API_KEY_FILE):
    with open(API_KEY_FILE) as f:
        GEMINI_API_KEY = f.read().strip()
else:
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

if not GEMINI_API_KEY:
    print("Error: Gemini API key not found.")
    sys.exit(1)


def load_jobs_file():
    """Load the jobs tracking file.

    New format groups batches by run_timestamp:
    {
        "runs": {
            "20260123_115834": {
                "submitted_at": "...",
                "model": "...",
                "total_requests": 150,
                "status": "submitted",
                "batches": [...]
            }
        }
    }
    """
    if os.path.exists(JOBS_FILE):
        with open(JOBS_FILE, 'r') as f:
            data = json.load(f)
            # Migrate old format if needed
            if "jobs" in data and "runs" not in data:
                return migrate_jobs_format(data)
            return data
    return {"runs": {}}


def migrate_jobs_format(old_data):
    """Migrate from old flat list format to new run-grouped format."""
    new_data = {"runs": {}}
    for job in old_data.get("jobs", []):
        run_ts = job.get("run_timestamp")
        if not run_ts:
            continue
        if run_ts not in new_data["runs"]:
            new_data["runs"][run_ts] = {
                "submitted_at": job.get("submitted_at"),
                "model": job.get("model"),
                "total_requests": 0,
                "status": "submitted",
                "batches": []
            }
        new_data["runs"][run_ts]["batches"].append({
            "job_name": job.get("job_name"),
            "batch_name": job.get("batch_name"),
            "batch_num": len(new_data["runs"][run_ts]["batches"]) + 1,
            "num_requests": job.get("num_requests", 0),
            "status": job.get("status", "submitted"),
            "request_keys": job.get("request_keys", []),
            "request_metadata": job.get("request_metadata", {})
        })
        new_data["runs"][run_ts]["total_requests"] += job.get("num_requests", 0)
    return new_data


def save_jobs_file(jobs_data):
    """Save the jobs tracking file."""
    with open(JOBS_FILE, 'w') as f:
        json.dump(jobs_data, f, indent=2)


def get_all_runs():
    """Get all runs sorted by timestamp (most recent first)."""
    jobs_data = load_jobs_file()
    runs = jobs_data.get("runs", {})
    return sorted(runs.items(), key=lambda x: x[0], reverse=True)


def get_run_by_timestamp(timestamp: str) -> dict:
    """Get run info by exact timestamp."""
    jobs_data = load_jobs_file()
    return jobs_data.get("runs", {}).get(timestamp)


def update_job_status(job_name, status, **kwargs):
    """Update job status in tracking file (finds batch by job_name across all runs)."""
    jobs_data = load_jobs_file()
    for run_ts, run_info in jobs_data.get("runs", {}).items():
        for batch in run_info.get("batches", []):
            if batch["job_name"] == job_name:
                batch["status"] = status
                batch.update(kwargs)
                save_jobs_file(jobs_data)
                return
    # If not found in new format, the job_name doesn't exist
    print(f"Warning: Job {job_name} not found in tracking file")


def update_run_status(run_timestamp: str, status: str, **kwargs):
    """Update run status in tracking file."""
    jobs_data = load_jobs_file()
    if run_timestamp in jobs_data.get("runs", {}):
        jobs_data["runs"][run_timestamp]["status"] = status
        jobs_data["runs"][run_timestamp].update(kwargs)
        save_jobs_file(jobs_data)


def list_tracked_jobs():
    """List all tracked runs (new format)."""
    runs = get_all_runs()

    if not runs:
        print("No tracked runs found.")
        return

    print(f"{'='*80}")
    print(f"TRACKED GEMINI RUNS")
    print(f"{'='*80}")
    print(f"Jobs file: {JOBS_FILE}")
    print()

    for i, (ts, run_info) in enumerate(runs):
        num_batches = len(run_info.get("batches", []))
        total_requests = run_info.get("total_requests", 0)
        status = run_info.get("status", "unknown")
        model = run_info.get("model", "N/A")
        submitted = run_info.get("submitted_at", "N/A")

        print(f"[{i}] Run: {ts}")
        print(f"    Model: {model}")
        print(f"    Submitted: {submitted}")
        print(f"    Batches: {num_batches} | Total Requests: {total_requests}")
        print(f"    Status: {status}")
        print()


def get_job_by_index(index: int) -> dict:
    """Get job info by index (flattened across all runs, 0 = most recent batch)."""
    # Flatten all batches from all runs
    all_batches = []
    for ts, run_info in get_all_runs():
        for batch in run_info.get("batches", []):
            batch_with_ts = dict(batch)
            batch_with_ts["run_timestamp"] = ts
            batch_with_ts["model"] = run_info.get("model")
            all_batches.append(batch_with_ts)

    if not all_batches:
        return None

    if index < 0:
        actual_index = len(all_batches) + index
    else:
        actual_index = index

    if actual_index < 0 or actual_index >= len(all_batches):
        return None

    return all_batches[actual_index]


def get_job_by_name(job_name: str) -> dict:
    """Get job info by job name (searches across all runs)."""
    # Add prefix if not present
    if not job_name.startswith("batches/"):
        job_name = f"batches/{job_name}"

    for ts, run_info in get_all_runs():
        for batch in run_info.get("batches", []):
            if batch.get("job_name") == job_name:
                batch_with_ts = dict(batch)
                batch_with_ts["run_timestamp"] = ts
                batch_with_ts["model"] = run_info.get("model")
                return batch_with_ts

    return None


def load_output_structure(output_structure_path: str):
    for mod_name in list(sys.modules.keys()):
        if 'output_structure' in mod_name:
            del sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location("output_structure", output_structure_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Response_structure


def load_evaluator(evaluator_path: str):
    for mod_name in list(sys.modules.keys()):
        if 'evaluator' in mod_name or 'evaluate' in mod_name:
            del sys.modules[mod_name]
    evaluator_dir = os.path.dirname(evaluator_path)
    sys.path.insert(0, evaluator_dir)
    spec = importlib.util.spec_from_file_location("evaluator", evaluator_path)
    evaluator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    evaluate_fn = evaluator.evaluate_llm_response
    sys.path.pop(0)
    return evaluate_fn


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


def get_all_questions():
    questions = []
    for topic_dir in glob.glob(os.path.join(BASE_DIR, "*")):
        if not os.path.isdir(topic_dir):
            continue
        topic = os.path.basename(topic_dir)
        for qtype_dir in glob.glob(os.path.join(topic_dir, "*")):
            if not os.path.isdir(qtype_dir):
                continue
            qtype = os.path.basename(qtype_dir)
            for q_dir in sorted(glob.glob(os.path.join(qtype_dir, "question_*"))):
                if not os.path.isdir(q_dir):
                    continue
                if os.path.exists(os.path.join(q_dir, 'input.txt')) and \
                   os.path.exists(os.path.join(q_dir, 'evaluate.py')) and \
                   os.path.exists(os.path.join(q_dir, 'output_structure.py')):
                    q_name = os.path.basename(q_dir)
                    questions.append(f"{topic}/{qtype}/{q_name}")
    return questions


def extract_response_data(response):
    """Extract text and thinking content from a GenerateContentResponse."""
    response_text = None
    thinking_output = None

    if hasattr(response, 'text'):
        response_text = response.text

    if hasattr(response, 'candidates') and response.candidates:
        candidate = response.candidates[0]
        if hasattr(candidate, 'content') and candidate.content:
            parts = candidate.content.parts
            if parts and len(parts) > 0:
                for part in parts:
                    if hasattr(part, 'thought') and part.thought:
                        thinking_output = part.thought
                    if hasattr(part, 'text') and part.text and response_text is None:
                        response_text = part.text

    return response_text, thinking_output


def extract_usage(response):
    """Extract token usage from response."""
    input_tokens = 0
    output_tokens = 0
    thoughts_tokens = 0

    if hasattr(response, 'usage_metadata') and response.usage_metadata:
        usage = response.usage_metadata
        input_tokens = getattr(usage, 'prompt_token_count', 0) or 0
        output_tokens = getattr(usage, 'candidates_token_count', 0) or 0
        thoughts_tokens = getattr(usage, 'thoughts_token_count', 0) or 0

    return input_tokens, output_tokens, thoughts_tokens


def process_and_save(question_path: str, trial_num: int, response_text: str,
                     input_tokens: int, output_tokens: int, thoughts_tokens: int,
                     thinking_output: str, run_timestamp: str, model: str = None):
    """Process a response and save results."""
    if model is None:
        model = DEFAULT_MODEL
    model_name = model_to_filename(model)

    full_path = os.path.join(BASE_DIR, question_path)

    logs_dir = os.path.join(full_path, "logs", run_timestamp)
    os.makedirs(logs_dir, exist_ok=True)

    log_entry = {
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "model": model,
        "run_timestamp": run_timestamp,
        "question_path": question_path,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "thoughts_tokens": thoughts_tokens,
        "total_tokens": input_tokens + output_tokens + thoughts_tokens,
        "llm_response_raw": response_text,
        "llm_response": None,
        "thinking_output": thinking_output,
        "score": 0.0,
        "passed": False,
        "evaluation_result": None,
        "error": None
    }

    if response_text:
        try:
            output_structure_path = os.path.join(full_path, "output_structure.py")
            evaluator_path = os.path.join(full_path, "evaluate.py")

            Response_structure = load_output_structure(output_structure_path)

            try:
                json_data = json.loads(response_text)
            except json.JSONDecodeError:
                json_data = None

                # Method 1: Look for JSON in code block (```json ... ```)
                code_block_match = re.search(r'```json\s*(\{.*?\})\s*```', response_text, re.DOTALL)
                if code_block_match:
                    try:
                        json_data = json.loads(code_block_match.group(1))
                    except json.JSONDecodeError:
                        pass

                # Method 2: Look for JSON object starting with {"
                if json_data is None:
                    # Find all potential JSON objects (starting with {" which indicates a proper JSON with string key)
                    json_pattern = r'\{\s*"[^"]+"\s*:'
                    for match in re.finditer(json_pattern, response_text):
                        start = match.start()
                        # Try to find the matching closing brace
                        brace_count = 0
                        end = start
                        for i, char in enumerate(response_text[start:]):
                            if char == '{':
                                brace_count += 1
                            elif char == '}':
                                brace_count -= 1
                                if brace_count == 0:
                                    end = start + i + 1
                                    break
                        if end > start:
                            try:
                                json_data = json.loads(response_text[start:end])
                                break
                            except json.JSONDecodeError:
                                continue

                # Method 3: Fall back to greedy regex (original behavior)
                if json_data is None:
                    match = re.search(r'\{.*\}', response_text, re.DOTALL)
                    if match:
                        json_data = json.loads(match.group())
                    else:
                        raise ValueError(f"Could not parse JSON from response: {response_text[:500]}")

            parsed_response = Response_structure(**json_data)

            if hasattr(parsed_response, 'model_dump'):
                log_entry["llm_response"] = parsed_response.model_dump()
            elif hasattr(parsed_response, '__dict__'):
                log_entry["llm_response"] = {k: str(v) for k, v in parsed_response.__dict__.items()}
            else:
                log_entry["llm_response"] = str(parsed_response)

            evaluate_fn = load_evaluator(evaluator_path)
            passed, detailed_result, score, _ = evaluate_fn(parsed_response)

            log_entry["score"] = float(score) if score else 0.0
            log_entry["passed"] = bool(passed)
            log_entry["evaluation_result"] = _convert_to_serializable(detailed_result)

        except Exception as e:
            log_entry["error"] = str(e)
            log_entry["error_traceback"] = traceback.format_exc()
    else:
        log_entry["error"] = "Empty response"

    log_file = os.path.join(logs_dir, f"trial_{trial_num}_{model_name}.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry


def wait_for_job(client, job_name: str, poll_interval: int = 30) -> object:
    """Wait for a batch job to complete."""
    completed_states = {'JOB_STATE_SUCCEEDED', 'JOB_STATE_FAILED',
                        'JOB_STATE_CANCELLED', 'JOB_STATE_EXPIRED'}

    start_time = time.time()

    while True:
        batch_job = client.batches.get(name=job_name)
        state_name = batch_job.state.name if hasattr(batch_job.state, 'name') else str(batch_job.state)

        elapsed = time.time() - start_time
        print(f"  Batch status: {state_name} (elapsed: {elapsed:.0f}s)")

        if state_name in completed_states:
            break

        time.sleep(poll_interval)

    return batch_job


def process_job(client, job_info: dict, wait: bool = True) -> bool:
    """Process a single job. Returns True if successful."""
    job_name = job_info.get("job_name")
    run_timestamp = job_info.get("run_timestamp")
    request_metadata = job_info.get("request_metadata", {})
    request_keys = job_info.get("request_keys", [])
    model = job_info.get("model", DEFAULT_MODEL)

    print(f"Processing job: {job_name}")
    print(f"Model: {model}")
    print(f"Run timestamp: {run_timestamp}")
    print(f"Requests: {len(request_keys)}")
    print()

    # Get current job status
    try:
        batch_job = client.batches.get(name=job_name)
    except Exception as e:
        print(f"Error retrieving job: {e}")
        return False

    state_name = batch_job.state.name if hasattr(batch_job.state, 'name') else str(batch_job.state)
    print(f"Current status: {state_name}")

    completed_states = {'JOB_STATE_SUCCEEDED', 'JOB_STATE_FAILED',
                        'JOB_STATE_CANCELLED', 'JOB_STATE_EXPIRED'}

    if state_name not in completed_states:
        if not wait:
            print("Job not complete. Use without --no-wait to wait for completion.")
            update_job_status(job_name, state_name.lower())
            return False

        print("Waiting for job completion...")
        batch_job = wait_for_job(client, job_name)
        state_name = batch_job.state.name if hasattr(batch_job.state, 'name') else str(batch_job.state)

    # Extract timing information
    job_timing = {}
    if hasattr(batch_job, 'create_time') and batch_job.create_time:
        job_timing['create_time'] = batch_job.create_time.isoformat()
    if hasattr(batch_job, 'end_time') and batch_job.end_time:
        job_timing['end_time'] = batch_job.end_time.isoformat()
    elif hasattr(batch_job, 'update_time') and batch_job.update_time:
        # Fallback to update_time if end_time not available
        job_timing['end_time'] = batch_job.update_time.isoformat()

    # Calculate elapsed time
    if hasattr(batch_job, 'create_time') and batch_job.create_time:
        end = batch_job.end_time if hasattr(batch_job, 'end_time') and batch_job.end_time else batch_job.update_time
        if end:
            elapsed = end - batch_job.create_time
            job_timing['elapsed_seconds'] = elapsed.total_seconds()
            # Format as human-readable
            hours, remainder = divmod(int(elapsed.total_seconds()), 3600)
            minutes, seconds = divmod(remainder, 60)
            job_timing['elapsed_formatted'] = f"{hours}h {minutes}m {seconds}s"

    print(f"Job timing: {job_timing.get('elapsed_formatted', 'N/A')}")

    # Update status in tracking file
    update_job_status(job_name, state_name.lower(), completed_at=datetime.now().isoformat())

    if state_name != 'JOB_STATE_SUCCEEDED':
        print(f"Job failed with state: {state_name}")
        return False

    # Process results
    if not hasattr(batch_job, 'dest') or not batch_job.dest:
        print("Error: No destination found in batch job")
        return False

    if not hasattr(batch_job.dest, 'inlined_responses') or not batch_job.dest.inlined_responses:
        print("Error: No inlined responses found")
        return False

    responses = batch_job.dest.inlined_responses
    print(f"Responses received: {len(responses)}")
    print()

    # Process each response
    results = []
    total_passed = 0

    for i, inline_response in enumerate(responses):
        if i >= len(request_keys):
            print(f"Warning: More responses than request keys, skipping response {i}")
            break

        key = request_keys[i]
        meta = request_metadata.get(key, {})
        q = meta.get("question_path")
        trial_num = meta.get("trial_num", 0)

        if not q:
            # Try to parse from key
            parts = key.split("|")
            if len(parts) >= 2:
                q = parts[0]
                trial_num = int(parts[1].replace("trial_", ""))

        response_text = None
        thinking_output = None
        input_tokens = 0
        output_tokens = 0
        thoughts_tokens = 0

        if inline_response.response:
            response_text, thinking_output = extract_response_data(inline_response.response)
            input_tokens, output_tokens, thoughts_tokens = extract_usage(inline_response.response)
        elif hasattr(inline_response, 'error') and inline_response.error:
            print(f"  Error for {q}: {inline_response.error}")

        log_entry = process_and_save(q, trial_num, response_text, input_tokens, output_tokens,
                                     thoughts_tokens, thinking_output, run_timestamp, model)
        results.append(log_entry)

        score = log_entry.get('score', 0)
        passed = log_entry.get('passed', False)
        if passed:
            total_passed += 1

        status = "PASS" if passed else "FAIL"
        print(f"[{i+1}/{len(responses)}] {q}: {status} (score={score:.2f}, tokens={input_tokens}/{output_tokens}, thoughts={thoughts_tokens})")

    # Summary
    print()
    print(f"{'='*80}")
    print(f"RESULTS SUMMARY")
    print(f"{'='*80}")
    print(f"Total processed: {len(results)}")
    print(f"Passed: {total_passed}/{len(results)} ({100*total_passed/len(results):.1f}%)" if results else "No results")

    # Save summary
    analysis_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "analysis")
    summary_file = os.path.join(analysis_dir, f"batch_results_gemini_{run_timestamp}.json")
    os.makedirs(os.path.dirname(summary_file), exist_ok=True)

    summary = {
        "timestamp": datetime.now().isoformat(),
        "run_timestamp": run_timestamp,
        "job_name": job_name,
        "model": model,
        "total_processed": len(results),
        "total_passed": total_passed,
        "pass_rate": total_passed / len(results) if results else 0,
        "timing": job_timing,
        "results": [{"question": r["question_path"], "score": r["score"], "passed": r["passed"]} for r in results]
    }

    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)

    print(f"\nSummary saved to: {summary_file}")

    # Update job status
    update_job_status(job_name, "processed",
                      processed_at=datetime.now().isoformat(),
                      total_processed=len(results),
                      total_passed=total_passed)

    return True


def process_run(client, run_timestamp: str, wait: bool = True) -> bool:
    """Process all batches in a run. Returns True if all successful."""
    run_info = get_run_by_timestamp(run_timestamp)
    if not run_info:
        print(f"Run not found: {run_timestamp}")
        return False

    batches = run_info.get("batches", [])
    model = run_info.get("model", DEFAULT_MODEL)

    print(f"{'='*80}")
    print(f"Processing Run: {run_timestamp}")
    print(f"{'='*80}")
    print(f"Model: {model}")
    print(f"Total Batches: {len(batches)}")
    print(f"Total Requests: {run_info.get('total_requests', 0)}")
    print()

    all_results = []
    total_passed = 0
    all_success = True

    for batch in batches:
        batch_info = dict(batch)
        batch_info["run_timestamp"] = run_timestamp
        batch_info["model"] = model

        print(f"\n--- Batch {batch.get('batch_num')} ---")
        success = process_job(client, batch_info, wait=wait)
        if not success:
            all_success = False

    # Update run status
    if all_success:
        update_run_status(run_timestamp, "processed", processed_at=datetime.now().isoformat())
    else:
        update_run_status(run_timestamp, "partial", processed_at=datetime.now().isoformat())

    return all_success


def main():
    parser = argparse.ArgumentParser(description='Process Gemini batch job results')
    parser.add_argument('--list', action='store_true', help='List all tracked runs')
    parser.add_argument('--job', type=str, help='Job name/ID to process (single batch)')
    parser.add_argument('--run', type=str, help='Run timestamp to process ALL batches (e.g., 20260123_115926)')
    parser.add_argument('--index', type=int, default=None, help='Job index to process (0=latest batch)')
    parser.add_argument('--no-wait', action='store_true', help="Don't wait for job completion")
    parser.add_argument('--poll-interval', type=int, default=30, help='Polling interval in seconds (default: 30)')
    args = parser.parse_args()

    if args.list:
        list_tracked_jobs()
        return

    # Initialize client
    client = genai.Client(api_key=GEMINI_API_KEY)

    # Process entire run if --run is specified
    if args.run:
        success = process_run(client, args.run, wait=not args.no_wait)
        if not success:
            sys.exit(1)
        return

    # Get job info for single batch processing
    job_info = None

    if args.job:
        # Try to find in tracking file first
        job_info = get_job_by_name(args.job)
        if not job_info:
            # Create minimal job info for manual job ID
            job_name = args.job
            if not job_name.startswith("batches/"):
                job_name = f"batches/{job_name}"
            job_info = {
                "job_name": job_name,
                "run_timestamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
                "request_metadata": {},
                "request_keys": []
            }
            print(f"Job not found in tracking file, using manual mode.")
            print(f"Note: Without tracking data, questions will be inferred from response order.")
    elif args.index is not None:
        job_info = get_job_by_index(args.index)

    if not job_info:
        print("No job found. Use --list to see tracked runs, --run <timestamp> to process a run, or --job to specify a job ID.")
        return

    print(f"{'='*80}")
    print(f"Processing Gemini Batch Results")
    print(f"{'='*80}")

    success = process_job(client, job_info, wait=not args.no_wait)

    if not success:
        sys.exit(1)


if __name__ == '__main__':
    main()
