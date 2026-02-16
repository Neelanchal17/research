#!/usr/bin/env python3
"""
Batch test script for Google Gemini 3 Pro Preview model.
Uses the Gemini Batch API for cost savings (50% of standard API cost).

Features:
- Batch API for cost efficiency
- Async mode: submit job and quit immediately
- Automatic retry for empty responses (0 input/output tokens)
- Job tracking via gemini_batch_jobs.json
- Random sampling of questions with seed for repeatability

Usage:
  python run_batch_gemini_5trials.py                    # Run all questions (sync)
  python run_batch_gemini_5trials.py --async            # Submit and quit immediately
  python run_batch_gemini_5trials.py --skip 573         # Skip first 573, start at 574
  python run_batch_gemini_5trials.py --sample 50        # Randomly sample 50 questions
  python run_batch_gemini_5trials.py --sample 50 --seed 123  # Sample with specific seed
  python run_batch_gemini_5trials.py --resume 20260114_005633  # Resume with existing timestamp

Requirements:
  pip install google-genai python-dotenv pydantic
"""

import os
import sys
import json
import glob
import time
import statistics
import re
import argparse
import random
from datetime import datetime
import importlib.util
import traceback
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google import genai
from google.genai import types
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# Configuration
BASE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "generated_questions", "claude-code-parsed")
DEFAULT_MODEL = "gemini-3-pro-preview"
NUM_TRIALS = 1
BATCH_SIZE = 100  # Number of requests per batch (adjust based on API limits)

# Will be set in main() based on args
MODEL = None
MODEL_NAME = None  # Safe filename version

# Retry configuration for empty responses
MAX_RETRY_ATTEMPTS = 1  # Global variable - set this to control max retries for empty responses

# Random sampling
DEFAULT_SEED = 42  # Default random seed for reproducibility
SCRIPTS_DIR = os.path.dirname(__file__)

# Job tracking file
JOBS_FILE = os.path.join(os.path.dirname(__file__), "gemini_batch_jobs.json")

# Load API key from environment or file
API_KEY_FILE = os.path.join(os.path.dirname(__file__), ".gemini_api_key")
if os.path.exists(API_KEY_FILE):
    with open(API_KEY_FILE) as f:
        GEMINI_API_KEY = f.read().strip()
else:
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

if not GEMINI_API_KEY:
    raise ValueError("Gemini API key not found. Set GEMINI_API_KEY env var or create .gemini_api_key file")

# Will be set in main() based on args
RUN_TIMESTAMP = None

# Thread-safe print
print_lock = threading.Lock()


def safe_print(msg):
    with print_lock:
        print(msg, flush=True)


def model_to_filename(model: str) -> str:
    """Convert model name to safe filename format (e.g., 'gemini-3-pro-preview' -> 'gemini_3_pro')."""
    # Remove 'preview' suffix and replace hyphens with underscores
    name = model.replace("-preview", "").replace("-", "_")
    return name


def save_sampled_questions(questions: list, seed: int, timestamp: str, sample_size: int):
    """Save the list of sampled questions to a file for reproducibility."""
    sample_file = os.path.join(SCRIPTS_DIR, f"sampled_questions_{timestamp}.json")
    sample_info = {
        "timestamp": timestamp,
        "seed": seed,
        "sample_size": sample_size,
        "total_available": len(questions) + sample_size,  # Original count before sampling
        "questions": questions
    }
    with open(sample_file, 'w') as f:
        json.dump(sample_info, f, indent=2)
    safe_print(f"Sampled questions saved to: {sample_file}")
    return sample_file


def load_sampled_questions(sample_file: str) -> list:
    """Load previously sampled questions from a file."""
    with open(sample_file, 'r') as f:
        sample_info = json.load(f)
    return sample_info.get("questions", [])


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


def add_job_to_tracking(job_info, run_timestamp):
    """Add a new batch job to the tracking file, grouped by run_timestamp."""
    jobs_data = load_jobs_file()

    if run_timestamp not in jobs_data["runs"]:
        jobs_data["runs"][run_timestamp] = {
            "submitted_at": job_info.get("submitted_at"),
            "model": job_info.get("model"),
            "total_requests": 0,
            "status": "submitted",
            "batches": []
        }

    run_info = jobs_data["runs"][run_timestamp]
    batch_num = len(run_info["batches"]) + 1

    batch_info = {
        "job_name": job_info.get("job_name"),
        "batch_name": job_info.get("batch_name"),
        "batch_num": batch_num,
        "num_requests": job_info.get("num_requests", 0),
        "status": job_info.get("status", "submitted"),
        "request_keys": job_info.get("request_keys", []),
        "request_metadata": job_info.get("request_metadata", {})
    }

    run_info["batches"].append(batch_info)
    run_info["total_requests"] += job_info.get("num_requests", 0)

    save_jobs_file(jobs_data)
    safe_print(f"Batch {batch_num} saved to run {run_timestamp} in: {JOBS_FILE}")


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


def prepare_batch_request(question_path: str, trial_num: int) -> dict:
    """Prepare a single request for batch processing."""
    full_path = os.path.join(BASE_DIR, question_path)

    prompt_path = os.path.join(full_path, "input.txt")
    output_structure_path = os.path.join(full_path, "output_structure.py")

    with open(prompt_path, 'r') as f:
        prompt = f.read().strip()

    Response_structure = load_output_structure(output_structure_path)
    schema_prompt = get_json_schema_prompt(Response_structure)
    full_prompt = prompt + schema_prompt

    # Create unique key for this request
    key = f"{question_path}|trial_{trial_num}"

    return {
        "key": key,
        "request": {
            "contents": [
                {
                    "parts": [{"text": full_prompt}],
                    "role": "user"
                }
            ],
            "config": types.GenerateContentConfig(
                max_output_tokens=32768,  # High limit to accommodate thinking tokens + response
                temperature=0.7,
                thinking_config=types.ThinkingConfig(
                    include_thoughts=True
                )
            )
        },
        "question_path": question_path,
        "trial_num": trial_num,
        "prompt_length": len(full_prompt)
    }


def submit_batch(client, requests: list, batch_name: str) -> tuple:
    """Submit a batch job without waiting. Returns (job_name, request_metadata)."""
    safe_print(f"Submitting batch '{batch_name}' with {len(requests)} requests...")

    # Prepare inline requests format
    inline_requests = []
    request_metadata = {}  # Store metadata for later

    for req in requests:
        inline_requests.append(req["request"])
        request_metadata[req["key"]] = {
            "question_path": req["question_path"],
            "trial_num": req["trial_num"],
            "prompt_length": req["prompt_length"]
        }

    # Create batch job
    batch_job = client.batches.create(
        model=f"models/{MODEL}",
        src=inline_requests,
        config={"display_name": batch_name},
    )

    job_name = batch_job.name
    safe_print(f"Batch job created: {job_name}")

    return job_name, request_metadata


def wait_for_batch(client, job_name: str, poll_interval: int = 30) -> object:
    """Wait for a batch job to complete. Returns the batch job object."""
    completed_states = {'JOB_STATE_SUCCEEDED', 'JOB_STATE_FAILED',
                        'JOB_STATE_CANCELLED', 'JOB_STATE_EXPIRED'}

    start_time = time.time()

    while True:
        batch_job = client.batches.get(name=job_name)
        state_name = batch_job.state.name if hasattr(batch_job.state, 'name') else str(batch_job.state)

        elapsed = time.time() - start_time
        safe_print(f"  Batch status: {state_name} (elapsed: {elapsed:.0f}s)")

        if state_name in completed_states:
            break

        time.sleep(poll_interval)

    return batch_job


def process_batch_results(batch_job, requests: list, request_metadata: dict) -> dict:
    """Process results from a completed batch job. Returns results dict keyed by request key."""
    results = {}
    state_name = batch_job.state.name if hasattr(batch_job.state, 'name') else str(batch_job.state)

    if state_name == 'JOB_STATE_SUCCEEDED':
        # Get inline responses
        if hasattr(batch_job, 'dest') and hasattr(batch_job.dest, 'inlined_responses'):
            for i, inline_response in enumerate(batch_job.dest.inlined_responses):
                # The key should match the order of inline_requests
                key = requests[i]["key"]
                meta = request_metadata.get(key, {})

                result = {
                    "key": key,
                    "question_path": meta.get("question_path"),
                    "trial_num": meta.get("trial_num"),
                    "prompt_length": meta.get("prompt_length", 0),
                    "response_text": None,
                    "thinking_output": None,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "thoughts_tokens": 0,
                    "error": None,
                    "is_empty": True
                }

                if inline_response.response:
                    # Extract response text and thinking output
                    resp = inline_response.response
                    if hasattr(resp, 'text'):
                        result["response_text"] = resp.text
                    elif hasattr(resp, 'candidates') and resp.candidates:
                        candidate = resp.candidates[0]
                        if hasattr(candidate, 'content') and candidate.content:
                            parts = candidate.content.parts
                            if parts:
                                for part in parts:
                                    # Extract thinking content if available
                                    if hasattr(part, 'thought') and part.thought:
                                        result["thinking_output"] = part.thought
                                    # Extract text content
                                    if hasattr(part, 'text') and part.text and result["response_text"] is None:
                                        result["response_text"] = part.text

                    # Extract token counts
                    if hasattr(resp, 'usage_metadata'):
                        usage = resp.usage_metadata
                        result["input_tokens"] = getattr(usage, 'prompt_token_count', 0) or 0
                        result["output_tokens"] = getattr(usage, 'candidates_token_count', 0) or 0
                        result["thoughts_tokens"] = getattr(usage, 'thoughts_token_count', 0) or 0

                    # Check if response is empty
                    result["is_empty"] = (result["input_tokens"] == 0 and result["output_tokens"] == 0)

                elif inline_response.error:
                    result["error"] = str(inline_response.error)

                results[key] = result
        else:
            safe_print(f"Warning: Could not find inlined_responses in batch job")
    else:
        safe_print(f"Batch job failed with state: {state_name}")
        # Mark all as error
        for req in requests:
            results[req["key"]] = {
                "key": req["key"],
                "question_path": req["question_path"],
                "trial_num": req["trial_num"],
                "prompt_length": req.get("prompt_length", 0),
                "response_text": None,
                "thinking_output": None,
                "input_tokens": 0,
                "output_tokens": 0,
                "thoughts_tokens": 0,
                "error": f"Batch job failed: {state_name}",
                "is_empty": True
            }

    return results


def evaluate_and_save(result: dict):
    """Evaluate LLM response and save results."""
    question_path = result["question_path"]
    trial_num = result["trial_num"]
    full_path = os.path.join(BASE_DIR, question_path)

    logs_dir = os.path.join(full_path, "logs", RUN_TIMESTAMP)
    os.makedirs(logs_dir, exist_ok=True)

    log_entry = {
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "model": MODEL,
        "run_timestamp": RUN_TIMESTAMP,
        "question_path": question_path,
        "input_tokens": result.get("input_tokens", 0),
        "output_tokens": result.get("output_tokens", 0),
        "thoughts_tokens": result.get("thoughts_tokens", 0),
        "total_tokens": result.get("input_tokens", 0) + result.get("output_tokens", 0) + result.get("thoughts_tokens", 0),
        "prompt_length": result.get("prompt_length", 0),
        "llm_response_raw": result.get("response_text"),  # Raw text response from LLM
        "llm_response": None,  # Parsed JSON response
        "thinking_output": result.get("thinking_output"),  # Thinking/reasoning content (if available)
        "score": 0.0,
        "passed": False,
        "evaluation_result": None,
        "error": result.get("error"),
        "retry_count": result.get("retry_count", 0)
    }

    if result.get("error"):
        pass  # Keep default score of 0
    elif result.get("response_text"):
        try:
            response_text = result["response_text"]
            output_structure_path = os.path.join(full_path, "output_structure.py")
            evaluator_path = os.path.join(full_path, "evaluate.py")

            Response_structure = load_output_structure(output_structure_path)

            # Parse JSON response
            try:
                json_data = json.loads(response_text)
            except json.JSONDecodeError:
                # Try to extract JSON from content
                match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if match:
                    json_data = json.loads(match.group())
                else:
                    raise ValueError(f"Could not parse JSON from response: {response_text[:500]}")

            # Create pydantic model instance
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

    log_file = os.path.join(logs_dir, f"trial_{trial_num}_{MODEL_NAME}.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry


def run_batch_with_retries(client, all_tasks: list, async_mode: bool = False) -> dict:
    """
    Run batch processing with retries for empty responses.

    Args:
        client: Gemini API client
        all_tasks: List of (question_path, trial_num) tuples
        async_mode: If True, submit and return immediately without waiting

    Returns:
        Dictionary mapping (question_path, trial_num) to log_entry (empty dict if async)
    """
    # Prepare all requests
    pending_requests = []
    for q, trial_num in all_tasks:
        try:
            req = prepare_batch_request(q, trial_num)
            req["retry_count"] = 0
            pending_requests.append(req)
        except Exception as e:
            safe_print(f"Error preparing request for {q} trial {trial_num}: {e}")

    if async_mode:
        # Submit all batches and return immediately
        batch_num = 0
        job_infos = []

        for i in range(0, len(pending_requests), BATCH_SIZE):
            batch_requests = pending_requests[i:i + BATCH_SIZE]
            batch_num += 1
            batch_name = f"benchmark_{RUN_TIMESTAMP}_batch{batch_num}"

            job_name, request_metadata = submit_batch(client, batch_requests, batch_name)

            # Save job info
            job_info = {
                "job_name": job_name,
                "batch_name": batch_name,
                "run_timestamp": RUN_TIMESTAMP,
                "submitted_at": datetime.now().isoformat(),
                "model": MODEL,
                "num_requests": len(batch_requests),
                "skip": getattr(args, 'skip', 0) if 'args' in dir() else 0,
                "status": "submitted",
                "request_keys": [req["key"] for req in batch_requests],
                "request_metadata": request_metadata
            }
            job_infos.append(job_info)
            add_job_to_tracking(job_info, RUN_TIMESTAMP)

        safe_print(f"\nSubmitted {len(job_infos)} batch job(s) in async mode.")
        safe_print(f"Use process_gemini_batch_results.py to check status and retrieve results.")
        return {}

    # Synchronous mode - wait for completion and process
    all_results = {}
    retry_attempt = 0

    while pending_requests and retry_attempt <= MAX_RETRY_ATTEMPTS:
        if retry_attempt > 0:
            safe_print(f"\n=== RETRY ATTEMPT {retry_attempt}/{MAX_RETRY_ATTEMPTS} for {len(pending_requests)} empty responses ===\n")

        # Process in batches
        batch_num = 0
        next_pending = []

        for i in range(0, len(pending_requests), BATCH_SIZE):
            batch_requests = pending_requests[i:i + BATCH_SIZE]
            batch_num += 1
            batch_name = f"benchmark_{RUN_TIMESTAMP}_batch{batch_num}_retry{retry_attempt}"

            # Submit and wait
            job_name, request_metadata = submit_batch(client, batch_requests, batch_name)
            batch_job = wait_for_batch(client, job_name)
            batch_results = process_batch_results(batch_job, batch_requests, request_metadata)

            # Process each result
            for req in batch_requests:
                key = req["key"]
                result = batch_results.get(key, {})
                result["retry_count"] = req.get("retry_count", 0)

                q = req["question_path"]
                trial_num = req["trial_num"]

                # Check if response is empty (0 input and 0 output tokens)
                is_empty = result.get("is_empty", True)
                input_tokens = result.get("input_tokens", 0)
                output_tokens = result.get("output_tokens", 0)

                if is_empty and retry_attempt < MAX_RETRY_ATTEMPTS:
                    # Mark for retry
                    safe_print(f"  Empty response for {q} trial {trial_num} (tokens: {input_tokens}/{output_tokens}) - will retry")
                    req["retry_count"] = retry_attempt + 1
                    next_pending.append(req)
                else:
                    # Evaluate and save
                    if is_empty:
                        safe_print(f"  Empty response for {q} trial {trial_num} after {retry_attempt} retries - giving up")

                    log_entry = evaluate_and_save(result)
                    all_results[(q, trial_num)] = log_entry

                    score = log_entry.get('score', 0)
                    safe_print(f"  Completed: {q} trial {trial_num}: score={score:.2f}")

        pending_requests = next_pending
        retry_attempt += 1

    return all_results


def main():
    global RUN_TIMESTAMP, MAX_RETRY_ATTEMPTS, MODEL, MODEL_NAME

    parser = argparse.ArgumentParser(description='Gemini Batch Test')
    parser.add_argument('--model', type=str, default=DEFAULT_MODEL, help=f'Model name (default: {DEFAULT_MODEL})')
    parser.add_argument('--skip', type=int, default=0, help='Number of questions to skip from the beginning')
    parser.add_argument('--resume', type=str, default=None, help='Resume with existing timestamp (e.g., 20260114_005633)')
    parser.add_argument('--max-retries', type=int, default=MAX_RETRY_ATTEMPTS, help='Max retry attempts for empty responses')
    parser.add_argument('--async', dest='async_mode', action='store_true', help='Submit batch job(s) and quit immediately')
    parser.add_argument('--sample', type=int, default=0, help='Randomly sample N questions (0 = no sampling)')
    parser.add_argument('--seed', type=int, default=DEFAULT_SEED, help=f'Random seed for sampling (default: {DEFAULT_SEED})')
    parser.add_argument('--sample-file', type=str, default=None, help='Load questions from a previous sample file')
    args = parser.parse_args()

    MAX_RETRY_ATTEMPTS = args.max_retries
    MODEL = args.model
    MODEL_NAME = model_to_filename(MODEL)

    # Set timestamp
    if args.resume:
        RUN_TIMESTAMP = args.resume
    else:
        RUN_TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

    print(f"=" * 80)
    print(f"Gemini Batch Test")
    print(f"=" * 80)
    print(f"Model: {MODEL_NAME}")
    print(f"Start time: {datetime.now().isoformat()}")
    print(f"Run timestamp: {RUN_TIMESTAMP}")
    print(f"Trials per question: {NUM_TRIALS}")
    print(f"Batch size: {BATCH_SIZE}")
    print(f"Max retry attempts for empty responses: {MAX_RETRY_ATTEMPTS}")
    print(f"Async mode: {args.async_mode}")
    if args.skip > 0:
        print(f"Skipping first: {args.skip} questions")
    if args.sample > 0:
        print(f"Random sampling: {args.sample} questions (seed: {args.seed})")
    if args.sample_file:
        print(f"Loading from sample file: {args.sample_file}")
    if args.resume:
        print(f"Resuming with timestamp: {args.resume}")
    print(f"=" * 80)
    print()

    # Initialize Gemini client
    client = genai.Client(api_key=GEMINI_API_KEY)

    # Load or get questions
    if args.sample_file:
        # Load questions from a previous sample file
        all_questions = load_sampled_questions(args.sample_file)
        total_questions = len(all_questions)
        print(f"Loaded {total_questions} questions from sample file")
    else:
        all_questions = get_all_questions()
        total_questions = len(all_questions)
        print(f"Total questions: {total_questions}")

        # Apply skip
        if args.skip > 0:
            all_questions = all_questions[args.skip:]
            print(f"Running questions {args.skip + 1} to {total_questions} ({len(all_questions)} remaining)")

        # Apply random sampling
        if args.sample > 0:
            if args.sample > len(all_questions):
                print(f"Warning: Sample size ({args.sample}) > available questions ({len(all_questions)}). Using all questions.")
            else:
                random.seed(args.seed)
                all_questions = random.sample(all_questions, args.sample)
                print(f"Randomly sampled {len(all_questions)} questions (seed: {args.seed})")
                # Save sampled questions to file
                save_sampled_questions(all_questions, args.seed, RUN_TIMESTAMP, len(all_questions))

    print()

    # Build list of all (question, trial) pairs
    all_tasks = []
    for q in all_questions:
        for trial_num in range(NUM_TRIALS):
            all_tasks.append((q, trial_num))

    print(f"Total tasks (questions x trials): {len(all_tasks)}")
    print()

    # Store skip value for job tracking
    global args_skip
    args_skip = args.skip

    # Run batch processing
    all_results = run_batch_with_retries(client, all_tasks, async_mode=args.async_mode)

    if args.async_mode:
        # Already printed info in run_batch_with_retries
        return

    # Aggregate results by question
    question_results = {}
    for (q, trial_num), log_entry in all_results.items():
        if q not in question_results:
            question_results[q] = []
        question_results[q].append(log_entry)

    # Calculate statistics
    results = {'questions': {}}
    total_passed = 0

    for q, trial_logs in question_results.items():
        scores = [r.get('score', 0.0) for r in trial_logs]
        result = {
            'question_path': q,
            'scores': scores,
            'mean': statistics.mean(scores) if scores else 0,
            'max': max(scores) if scores else 0,
            'min': min(scores) if scores else 0,
            'std': statistics.stdev(scores) if len(scores) > 1 else 0,
            'passed': max(scores) >= 0.5 if scores else False,
            'pass_count': sum(1 for s in scores if s >= 0.5),
            'total_input_tokens': sum(r.get('input_tokens', 0) for r in trial_logs),
            'total_output_tokens': sum(r.get('output_tokens', 0) for r in trial_logs),
            'errors': [r.get('error') for r in trial_logs if r.get('error')]
        }
        results['questions'][q] = result
        if result['passed']:
            total_passed += 1

    running_total = len(question_results)
    print(f"\n{'='*80}")
    print(f"COMPLETED - {running_total} questions (skipped {args.skip})")
    print(f"{'='*80}")
    print(f"Gemini Pass Rate: {total_passed}/{running_total} ({100*total_passed/running_total:.1f}%)" if running_total > 0 else "No questions run")
    print(f"{'='*80}")

    analysis_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "analysis")
    output_file = os.path.join(analysis_dir, f"batch_test_results_gemini_{RUN_TIMESTAMP}.json")
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    final_results = {
        "timestamp": datetime.now().isoformat(),
        "run_timestamp": RUN_TIMESTAMP,
        "model": MODEL,
        "model_name": MODEL_NAME,
        "num_trials": NUM_TRIALS,
        "max_retry_attempts": MAX_RETRY_ATTEMPTS,
        "skip": args.skip,
        "questions": results['questions'],
        "summary": {
            "total_questions": running_total,
            "total_passed": total_passed,
            "pass_rate": total_passed / running_total if running_total > 0 else 0,
        }
    }

    with open(output_file, 'w') as f:
        json.dump(final_results, f, indent=2, default=str)

    print(f"\nResults saved to: {output_file}")


if __name__ == '__main__':
    main()
