#!/usr/bin/env python3
"""
Gemini Batch Job Manager

A utility script to manage Google Gemini batch jobs:
- List all batch jobs (from API and local tracking file)
- Check status of a specific job
- Cancel a running job
- Delete a job

Usage:
  python gemini_batch_manager.py list                    # List all batch jobs from API
  python gemini_batch_manager.py list --tracked         # List tracked jobs from local file
  python gemini_batch_manager.py list --limit 10        # List with pagination
  python gemini_batch_manager.py status <job_name>      # Check job status
  python gemini_batch_manager.py status --index 0       # Check latest tracked job
  python gemini_batch_manager.py status --index -1      # Check latest tracked job (same as 0)
  python gemini_batch_manager.py status --index -2      # Check second to last job
  python gemini_batch_manager.py cancel <job_name>      # Cancel a job
  python gemini_batch_manager.py delete <job_name>      # Delete a job
  python gemini_batch_manager.py cancel-all             # Cancel all pending/running jobs
  python gemini_batch_manager.py delete-all             # Delete all jobs

Environment:
  Set GEMINI_API_KEY environment variable or create .gemini_api_key file
"""

import os
import sys
import json
import argparse
from datetime import datetime

from google import genai
from dotenv import load_dotenv

load_dotenv()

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
    print("Error: Gemini API key not found.")
    print("Set GEMINI_API_KEY env var or create .gemini_api_key file")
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
    # Sort by timestamp descending
    return sorted(runs.items(), key=lambda x: x[0], reverse=True)


def get_run_by_timestamp(timestamp: str) -> dict:
    """Get run info by exact timestamp."""
    jobs_data = load_jobs_file()
    return jobs_data.get("runs", {}).get(timestamp)


def get_run_by_index(index: int) -> tuple:
    """Get run info by index (0 = most recent).

    Returns (timestamp, run_info) tuple or (None, None) if not found.
    """
    runs = get_all_runs()
    if not runs:
        return None, None

    if index < 0:
        actual_index = len(runs) + index
    else:
        actual_index = index

    if actual_index < 0 or actual_index >= len(runs):
        return None, None

    return runs[actual_index]


def get_job_by_index(index: int) -> dict:
    """Get job info by index (flattened across all runs).

    Supports both positive and negative indexing:
    - Positive: 0 = most recent, 1 = second most recent, etc.
    - Negative: -1 = most recent (last), -2 = second to last, etc.
    """
    # Flatten all batches from all runs, sorted by timestamp
    all_batches = []
    for ts, run_info in get_all_runs():
        for batch in run_info.get("batches", []):
            batch_with_ts = dict(batch)
            batch_with_ts["run_timestamp"] = ts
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


def get_client():
    """Initialize and return Gemini client."""
    return genai.Client(api_key=GEMINI_API_KEY)


def format_job_info(job):
    """Format batch job info for display."""
    name = job.name if hasattr(job, 'name') else str(job)
    state = job.state.name if hasattr(job.state, 'name') else str(job.state)

    # Try to get display name
    display_name = ""
    if hasattr(job, 'display_name') and job.display_name:
        display_name = f" ({job.display_name})"

    # Try to get creation time
    create_time = ""
    if hasattr(job, 'create_time') and job.create_time:
        create_time = f" | Created: {job.create_time}"

    # Try to get request/response counts
    counts = ""
    if hasattr(job, 'src') and job.src:
        if hasattr(job.src, 'inlined_requests') and job.src.inlined_requests:
            counts = f" | Requests: {len(job.src.inlined_requests)}"

    return f"{name}{display_name} | State: {state}{create_time}{counts}"


def cmd_list_runs(args):
    """List all runs (grouped experiment batches)."""
    runs = get_all_runs()

    print("=" * 80)
    print("TRACKED GEMINI RUNS (grouped by timestamp)")
    print(f"Jobs file: {JOBS_FILE}")
    print("=" * 80)

    if not runs:
        print("No tracked runs found.")
        return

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

        if args.limit and (i + 1) >= args.limit:
            break

    print("-" * 80)
    print(f"Total: {len(runs)} run(s)")


def cmd_list(args):
    """List all batch jobs."""
    if args.tracked:
        # List runs (new format)
        return cmd_list_runs(args)

    # List from API
    client = get_client()

    print("=" * 80)
    print("GEMINI BATCH JOBS (from API)")
    print("=" * 80)

    config = {}
    if args.limit:
        config['page_size'] = args.limit

    try:
        batch_jobs = client.batches.list(config=config) if config else client.batches.list()

        count = 0
        for job in batch_jobs:
            count += 1
            print(format_job_info(job))

            if args.limit and count >= args.limit:
                break

        if count == 0:
            print("No batch jobs found.")
        else:
            print("-" * 80)
            print(f"Total: {count} job(s)")

    except Exception as e:
        print(f"Error listing jobs: {e}")
        sys.exit(1)


def cmd_status(args):
    """Check status of batch job(s)."""
    client = get_client()

    # Check if --run is specified (status for entire run)
    if hasattr(args, 'run') and args.run:
        return cmd_status_run(client, args.run, args.verbose)

    # Get job name from args or index
    job_name = None
    run_timestamp = None

    if hasattr(args, 'job_name') and args.job_name:
        job_name = args.job_name
    elif hasattr(args, 'index') and args.index is not None:
        job_info = get_job_by_index(args.index)
        if job_info:
            job_name = job_info.get("job_name")
            run_timestamp = job_info.get("run_timestamp")
        else:
            print(f"No job found at index {args.index}")
            sys.exit(1)

    if not job_name:
        print("Please specify a job name, --index, or --run")
        sys.exit(1)

    # Add prefix if not present
    if not job_name.startswith("batches/"):
        job_name = f"batches/{job_name}"

    print(f"Checking status of: {job_name}")
    if run_timestamp:
        print(f"Run timestamp: {run_timestamp}")
    print("=" * 80)

    try:
        job = client.batches.get(name=job_name)

        print(f"Name: {job.name}")
        print(f"State: {job.state.name if hasattr(job.state, 'name') else job.state}")

        if hasattr(job, 'display_name') and job.display_name:
            print(f"Display Name: {job.display_name}")

        if hasattr(job, 'create_time') and job.create_time:
            print(f"Created: {job.create_time}")

        if hasattr(job, 'update_time') and job.update_time:
            print(f"Updated: {job.update_time}")

        # Check for results if succeeded
        state_name = job.state.name if hasattr(job.state, 'name') else str(job.state)
        if state_name == 'JOB_STATE_SUCCEEDED':
            if hasattr(job, 'dest') and job.dest:
                if hasattr(job.dest, 'inlined_responses') and job.dest.inlined_responses:
                    print(f"Responses: {len(job.dest.inlined_responses)}")
                if hasattr(job.dest, 'file_name') and job.dest.file_name:
                    print(f"Output File: {job.dest.file_name}")

        # Print full job object for debugging if verbose
        if args.verbose:
            print("\nFull job object:")
            print(job)

    except Exception as e:
        print(f"Error getting job status: {e}")
        sys.exit(1)


def cmd_status_run(client, run_timestamp: str, verbose: bool = False):
    """Check status of all batches in a run."""
    run_info = get_run_by_timestamp(run_timestamp)
    if not run_info:
        print(f"Run not found: {run_timestamp}")
        sys.exit(1)

    batches = run_info.get("batches", [])
    total_requests = run_info.get("total_requests", 0)
    model = run_info.get("model", "N/A")

    print("=" * 80)
    print(f"RUN STATUS: {run_timestamp}")
    print("=" * 80)
    print(f"Model: {model}")
    print(f"Total Batches: {len(batches)}")
    print(f"Total Requests: {total_requests}")
    print()

    # Check status of each batch from API
    status_counts = {}
    all_succeeded = True
    any_failed = False

    for batch in batches:
        job_name = batch.get("job_name")
        batch_name = batch.get("batch_name")
        batch_num = batch.get("batch_num")
        num_requests = batch.get("num_requests", 0)

        try:
            job = client.batches.get(name=job_name)
            state_name = job.state.name if hasattr(job.state, 'name') else str(job.state)
        except Exception as e:
            state_name = f"ERROR: {e}"

        status_counts[state_name] = status_counts.get(state_name, 0) + 1

        if state_name != 'JOB_STATE_SUCCEEDED':
            all_succeeded = False
        if state_name in ('JOB_STATE_FAILED', 'JOB_STATE_CANCELLED', 'JOB_STATE_EXPIRED'):
            any_failed = True

        print(f"  Batch {batch_num}: {state_name} ({num_requests} requests)")

        if verbose:
            print(f"    Job: {job_name}")
            print(f"    Name: {batch_name}")

    # Summary
    print()
    print("-" * 80)
    print("Summary:")
    for state, count in sorted(status_counts.items()):
        print(f"  {state}: {count}")

    # Aggregate status
    if all_succeeded:
        agg_status = "COMPLETED"
    elif any_failed:
        agg_status = "FAILED"
    elif 'JOB_STATE_RUNNING' in status_counts:
        agg_status = "RUNNING"
    elif 'JOB_STATE_PENDING' in status_counts:
        agg_status = "PENDING"
    else:
        agg_status = "UNKNOWN"

    print(f"\nAggregate Status: {agg_status}")


def cmd_cancel(args):
    """Cancel a batch job or all jobs in a run."""
    client = get_client()

    # Check if --run is specified
    if hasattr(args, 'run') and args.run:
        return cmd_cancel_run(client, args.run, args.force if hasattr(args, 'force') else False)

    job_name = args.job_name
    if not job_name:
        print("Please specify a job name or --run timestamp")
        sys.exit(1)

    # Add prefix if not present
    if not job_name.startswith("batches/"):
        job_name = f"batches/{job_name}"

    print(f"Cancelling job: {job_name}")

    try:
        client.batches.cancel(name=job_name)
        print("Job cancelled successfully.")
    except Exception as e:
        print(f"Error cancelling job: {e}")
        sys.exit(1)


def cmd_cancel_run(client, run_timestamp: str, force: bool = False):
    """Cancel all batches in a run."""
    run_info = get_run_by_timestamp(run_timestamp)
    if not run_info:
        print(f"Run not found: {run_timestamp}")
        sys.exit(1)

    batches = run_info.get("batches", [])

    print(f"Found {len(batches)} batch(es) in run {run_timestamp}")

    if not force:
        confirm = input("Cancel all batches in this run? (y/N): ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return

    cancelled = 0
    for batch in batches:
        job_name = batch.get("job_name")
        batch_num = batch.get("batch_num")
        try:
            client.batches.cancel(name=job_name)
            print(f"  Batch {batch_num}: Cancelled")
            cancelled += 1
        except Exception as e:
            print(f"  Batch {batch_num}: Error - {e}")

    print(f"\nCancelled {cancelled}/{len(batches)} batches")


def cmd_delete(args):
    """Delete a batch job."""
    client = get_client()
    job_name = args.job_name

    # Add prefix if not present
    if not job_name.startswith("batches/"):
        job_name = f"batches/{job_name}"

    print(f"Deleting job: {job_name}")

    if not args.force:
        confirm = input("Are you sure? (y/N): ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            return

    try:
        client.batches.delete(name=job_name)
        print("Job deleted successfully.")
    except Exception as e:
        print(f"Error deleting job: {e}")
        sys.exit(1)


def cmd_cancel_all(args):
    """Cancel all pending/running batch jobs."""
    client = get_client()

    print("Finding all pending/running jobs...")

    try:
        batch_jobs = list(client.batches.list())

        cancellable_states = {'JOB_STATE_PENDING', 'JOB_STATE_RUNNING'}
        jobs_to_cancel = []

        for job in batch_jobs:
            state_name = job.state.name if hasattr(job.state, 'name') else str(job.state)
            if state_name in cancellable_states:
                jobs_to_cancel.append(job)

        if not jobs_to_cancel:
            print("No pending/running jobs to cancel.")
            return

        print(f"Found {len(jobs_to_cancel)} job(s) to cancel:")
        for job in jobs_to_cancel:
            print(f"  - {format_job_info(job)}")

        if not args.force:
            confirm = input("\nCancel all these jobs? (y/N): ")
            if confirm.lower() != 'y':
                print("Cancelled.")
                return

        for job in jobs_to_cancel:
            try:
                client.batches.cancel(name=job.name)
                print(f"Cancelled: {job.name}")
            except Exception as e:
                print(f"Error cancelling {job.name}: {e}")

        print("Done.")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def cmd_delete_all(args):
    """Delete all batch jobs."""
    client = get_client()

    print("Finding all jobs...")

    try:
        batch_jobs = list(client.batches.list())

        if not batch_jobs:
            print("No jobs to delete.")
            return

        print(f"Found {len(batch_jobs)} job(s) to delete:")
        for job in batch_jobs:
            print(f"  - {format_job_info(job)}")

        if not args.force:
            confirm = input("\nDelete all these jobs? This cannot be undone! (y/N): ")
            if confirm.lower() != 'y':
                print("Cancelled.")
                return

        for job in batch_jobs:
            try:
                client.batches.delete(name=job.name)
                print(f"Deleted: {job.name}")
            except Exception as e:
                print(f"Error deleting {job.name}: {e}")

        print("Done.")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='Gemini Batch Job Manager',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s list                         List all batch jobs from API
  %(prog)s list --tracked               List tracked runs from local file
  %(prog)s list --limit 5               List first 5 jobs/runs
  %(prog)s status <job_id>              Check single job status
  %(prog)s status --run 20260123_115926 Check status of ALL batches in a run
  %(prog)s status --index 0             Check status of latest tracked job
  %(prog)s cancel <job_id>              Cancel a single job
  %(prog)s cancel --run 20260123_115926 Cancel ALL batches in a run
  %(prog)s delete <job_id>              Delete a job
  %(prog)s cancel-all                   Cancel all pending/running jobs
  %(prog)s delete-all                   Delete all jobs
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # list command
    list_parser = subparsers.add_parser('list', help='List all batch jobs')
    list_parser.add_argument('--limit', type=int, help='Maximum number of jobs/runs to list')
    list_parser.add_argument('--tracked', action='store_true', help='List tracked runs from local file (grouped by timestamp)')

    # status command
    status_parser = subparsers.add_parser('status', help='Check status of a batch job or run')
    status_parser.add_argument('job_name', nargs='?', help='Job name/ID (e.g., batches/abc123 or just abc123)')
    status_parser.add_argument('--run', type=str, help='Run timestamp to check ALL batches (e.g., 20260123_115926)')
    status_parser.add_argument('--index', type=int, help='Job index from tracking file (0 or -1=latest, -2=second to last, etc.)')
    status_parser.add_argument('-v', '--verbose', action='store_true', help='Show full job details')

    # cancel command
    cancel_parser = subparsers.add_parser('cancel', help='Cancel a batch job or all jobs in a run')
    cancel_parser.add_argument('job_name', nargs='?', help='Job name/ID to cancel')
    cancel_parser.add_argument('--run', type=str, help='Run timestamp to cancel ALL batches')
    cancel_parser.add_argument('-f', '--force', action='store_true', help='Skip confirmation')

    # delete command
    delete_parser = subparsers.add_parser('delete', help='Delete a batch job')
    delete_parser.add_argument('job_name', help='Job name/ID to delete')
    delete_parser.add_argument('-f', '--force', action='store_true', help='Skip confirmation')

    # cancel-all command
    cancel_all_parser = subparsers.add_parser('cancel-all', help='Cancel all pending/running jobs')
    cancel_all_parser.add_argument('-f', '--force', action='store_true', help='Skip confirmation')

    # delete-all command
    delete_all_parser = subparsers.add_parser('delete-all', help='Delete all jobs')
    delete_all_parser.add_argument('-f', '--force', action='store_true', help='Skip confirmation')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Dispatch to command handler
    commands = {
        'list': cmd_list,
        'status': cmd_status,
        'cancel': cmd_cancel,
        'delete': cmd_delete,
        'cancel-all': cmd_cancel_all,
        'delete-all': cmd_delete_all,
    }

    commands[args.command](args)


if __name__ == '__main__':
    main()
