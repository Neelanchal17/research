#!/usr/bin/env python3
"""
Fix evaluate.py files to add performance testing.
This script directly modifies files while preserving escape sequences.
"""

import os
import re
import subprocess

BASE_PATH = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/raid"

# Performance test code for each question (with proper escapes)
# Format: (category, question_num, perf_test_code)
PERF_TESTS = {
    # performance_optimizations
    ("performance_optimizations", 3): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct raid_array perf_arr;
        array_init(&perf_arr);
        uint8_t perf_data[NUM_DATA_DISKS][BLOCK_SIZE];
        for (int s = 0; s < 10; s++) {
            for (int d = 0; d < NUM_DATA_DISKS; d++) {
                memset(perf_data[d], s * 10 + d, BLOCK_SIZE);
            }
            write_full_stripe_optimized(&perf_arr, s, perf_data);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("performance_optimizations", 4): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct raid_mirror perf_m;
        mirror_init(&perf_m);
        for (int i = 0; i < 100; i++) {
            int block = i % NUM_BLOCKS;
            int mirror = select_mirror_optimized(&perf_m, block);
            record_read(&perf_m, mirror);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("performance_optimizations", 5): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct aligned_io perf_aio;
        aio_init(&perf_aio);
        for (int i = 0; i < 100; i++) {
            int offset = i * 10;
            int length = 32 + (i % 40);
            aio_write_optimized(&perf_aio, offset, length);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("performance_optimizations", 6): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct parity_stats perf_stats;
        uint8_t perf_disk0[BLOCK_SIZE], perf_disk1[BLOCK_SIZE], perf_disk2[BLOCK_SIZE];
        uint8_t perf_disk3[BLOCK_SIZE], perf_parity[BLOCK_SIZE];
        uint8_t *perf_disks[4] = {perf_disk0, perf_disk1, perf_disk2, perf_disk3};
        for (int i = 0; i < BLOCK_SIZE; i++) {
            perf_disk0[i] = i;
            perf_disk1[i] = i * 2;
            perf_disk2[i] = i * 3;
            perf_disk3[i] = i * 5;
        }
        parity_init(&perf_stats);
        for (int b = 0; b < 100; b++) {
            compute_parity_optimized(&perf_stats, perf_disks, 4, perf_parity, BLOCK_SIZE);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("performance_optimizations", 7): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct coalescer perf_c;
        coalesce_init(&perf_c);
        for (int i = 0; i < 32; i++) {
            coalesce_submit(&perf_c, 0, 0, i * 8, 8, true);
        }
        coalesce_flush(&perf_c);
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("performance_optimizations", 8): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 1000; perf_iter++) {
        struct degraded_cache perf_dc;
        uint8_t perf_disks[NUM_DISKS][100][BLOCK_SIZE];
        uint8_t perf_output[BLOCK_SIZE];
        setup_array(perf_disks);
        dcache_init(&perf_dc, 2);
        for (int round = 0; round < 5; round++) {
            for (int s = 0; s < 10; s++) {
                dcache_read(&perf_dc, perf_disks, s, perf_output);
            }
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("performance_optimizations", 9): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 1000; perf_iter++) {
        struct hot_tracker perf_ht;
        tracker_init(&perf_ht);
        srand(42);
        for (int i = 0; i < 1000; i++) {
            int block;
            if (rand() % 100 < 80) {
                block = rand() % 16;
            } else {
                block = 16 + rand() % (NUM_BLOCKS - 16);
            }
            tracker_access(&perf_ht, block);
        }
        tracker_identify_hot(&perf_ht);
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("performance_optimizations", 10): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct prefetcher perf_pf;
        prefetch_init(&perf_pf);
        for (int s = 0; s < 100; s++) {
            prefetch_access(&perf_pf, s);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("performance_optimizations", 11): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct write_batcher perf_wb;
        uint8_t perf_data[BLOCK_SIZE];
        batcher_init(&perf_wb);
        for (int round = 0; round < 10; round++) {
            for (int d = 0; d < NUM_DATA_DISKS; d++) {
                memset(perf_data, round * 10 + d, BLOCK_SIZE);
                batcher_write(&perf_wb, 0, d, perf_data);
            }
        }
        batcher_flush(&perf_wb);
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("performance_optimizations", 12): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 1000; perf_iter++) {
        struct locality_optimizer perf_lo;
        srand(42);
        int perf_requests[50][2];
        for (int i = 0; i < 50; i++) {
            perf_requests[i][0] = rand() % NUM_DISKS;
            perf_requests[i][1] = rand() % 10000;
        }
        locality_init(&perf_lo);
        for (int i = 0; i < 50; i++) {
            locality_submit(&perf_lo, perf_requests[i][0], perf_requests[i][1], false);
        }
        while (perf_lo.queue_size > 0) {
            locality_process_optimized(&perf_lo);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    # new_feature_development
    ("new_feature_development", 1): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        RAID1Mirror perf_raid;
        raid1_init(&perf_raid, 4, 100);
        uint8_t perf_data[64];
        for (int b = 0; b < 50; b++) {
            memset(perf_data, b, 64);
            raid1_write(&perf_raid, b, perf_data, 64);
        }
        for (int b = 0; b < 50; b++) {
            raid1_read(&perf_raid, b, -1);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 2): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        RAID6Array perf_arr;
        raid6_init(&perf_arr);
        for (int d = 0; d < NUM_DATA_DISKS; d++) {
            for (int i = 0; i < BLOCK_SIZE; i++) {
                perf_arr.data[d][0][i] = d * 0x11 + i;
            }
        }
        raid6_compute_p(&perf_arr, 0);
        raid6_compute_q(&perf_arr, 0);
        raid6_verify_stripe(&perf_arr, 0);
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 3): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct spare_pool perf_pool;
        spare_init(&perf_pool, 4);
        for (int i = 0; i < 3; i++) {
            spare_allocate(&perf_pool);
        }
        for (int i = 0; i < 3; i++) {
            spare_deallocate(&perf_pool, i);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 4): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct scrub_state perf_ss;
        scrub_init(&perf_ss);
        for (int s = 0; s < 50; s++) {
            scrub_stripe(&perf_ss, s);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 5): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct bitmap_array perf_bm;
        bitmap_init(&perf_bm, 1024);
        for (int i = 0; i < 100; i++) {
            bitmap_mark_dirty(&perf_bm, i);
        }
        for (int i = 0; i < 100; i++) {
            bitmap_mark_clean(&perf_bm, i);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 6): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct reshape_state perf_rs;
        reshape_init(&perf_rs, 4, 6);
        for (int i = 0; i < 10; i++) {
            reshape_process_stripe(&perf_rs, i);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 7): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct journal perf_j;
        journal_init(&perf_j, 16);
        uint8_t perf_data[64];
        for (int i = 0; i < 10; i++) {
            memset(perf_data, i, 64);
            journal_write(&perf_j, i, perf_data);
        }
        journal_flush(&perf_j);
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 8): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct raid_monitor perf_mon;
        monitor_init(&perf_mon);
        for (int i = 0; i < 50; i++) {
            monitor_record_io(&perf_mon, 0, i * 64, 64, true);
        }
        monitor_get_stats(&perf_mon, 0);
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 9): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct raid_cache perf_cache;
        cache_init(&perf_cache, 16);
        uint8_t perf_data[64];
        for (int i = 0; i < 50; i++) {
            memset(perf_data, i, 64);
            cache_write(&perf_cache, i % 16, perf_data);
        }
        for (int i = 0; i < 50; i++) {
            cache_read(&perf_cache, i % 16);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 10): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct error_handler perf_eh;
        error_init(&perf_eh);
        for (int i = 0; i < 10; i++) {
            error_report(&perf_eh, 0, i, ERR_READ);
        }
        error_get_disk_status(&perf_eh, 0);
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 11): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        struct stripe_queue perf_sq;
        queue_init(&perf_sq);
        for (int i = 0; i < 16; i++) {
            queue_add(&perf_sq, i, true);
        }
        for (int i = 0; i < 16; i++) {
            queue_get_next(&perf_sq);
        }
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
    ("new_feature_development", 12): """
    /* Performance test */
    clock_t perf_start = clock();
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        DeferredRAID perf_arr;
        uint8_t perf_data[BLOCK_SIZE];
        deferred_init(&perf_arr);
        for (int d = 0; d < NUM_DISKS - 1; d++) {
            memset(perf_data, d + 1, BLOCK_SIZE);
            deferred_write(&perf_arr, 0, d, perf_data);
        }
        deferred_flush_stripe(&perf_arr, 0);
    }
    clock_t perf_end = clock();
    double perf_time = (double)(perf_end - perf_start) / CLOCKS_PER_SEC;
    printf("PERF_TIME: %f\\\\n", perf_time);
""",
}

# Helper functions to add
HELPER_FUNCTIONS = '''

def get_reference_code():
    """Load reference code from ref_answer.py"""
    ref_answer_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref_answer', 'ref_answer.py')
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", ref_answer_path)
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output: str) -> float:
    """Parse PERF_TIME from output."""
    match = re.search(r'PERF_TIME:\\s*([\\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')

'''

# New evaluate function
NEW_EVAL_FUNCTIONS = '''def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', code)

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-O2', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )
        if compile_result.returncode != 0:
            return (False, None, compile_result.stderr)
    except subprocess.TimeoutExpired:
        return (False, None, "Compilation timed out")

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, None)
    except subprocess.TimeoutExpired:
        return (False, None, "Execution timed out")
    except Exception as e:
        return (False, None, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation with performance comparison."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', student_output)
        if not score_match:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio to reference
        if ref_time > 0 and student_time < float('inf'):
            ratio = student_time / ref_time
            if ratio <= 1.5:
                perf_score = 1.0
            elif ratio <= 2.0:
                perf_score = 0.75
            elif ratio <= 3.0:
                perf_score = 0.5
            else:
                perf_score = 0.0
        else:
            perf_score = 0.0

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf')
        }

        _passed = final_score >= 0.5

        return (_passed, _result, final_score, None)


'''


def process_file(filepath, category, q_num):
    """Process a single evaluate.py file."""
    print(f"Processing: {filepath}")

    with open(filepath, 'r') as f:
        content = f.read()

    # Check if already modified
    if 'get_reference_code' in content and 'PERF_TIME' in content:
        print(f"  Already modified, skipping")
        return True

    # Get the performance test code for this question
    key = (category, q_num)
    if key not in PERF_TESTS:
        print(f"  No perf test defined for {key}, skipping")
        return False

    perf_test = PERF_TESTS[key]

    # 1. Add helper functions after imports
    if 'import tempfile' in content:
        content = content.replace(
            'import tempfile\n\nTEST_HARNESS',
            'import tempfile' + HELPER_FUNCTIONS + '\nTEST_HARNESS'
        )

    # 2. Add time.h if not present
    if '#include <time.h>' not in content:
        content = content.replace(
            '#include <string.h>\n\n',
            '#include <string.h>\n#include <time.h>\n\n'
        )

    # 3. Add performance test before return
    # Find the pattern: printf("Score: %d/X\\n", passed);\n    return
    score_pattern = re.search(r'(printf\("Score: %d/\d+\\\\n", passed\);)\s*\n(\s*return )', content)
    if score_pattern:
        insert_point = score_pattern.end(1)
        return_part = content[score_pattern.start(2):]
        content = content[:insert_point] + '\n' + perf_test + '\n' + return_part

    # 4. Replace evaluate_llm_response function
    pattern = r'def evaluate_llm_response\(response: Response_structure\) -> tuple:.*?(?=\nif __name__)'
    match = re.search(pattern, content, flags=re.DOTALL)
    if match:
        content = content[:match.start()] + NEW_EVAL_FUNCTIONS + content[match.end():]

    with open(filepath, 'w') as f:
        f.write(content)

    print(f"  Modified successfully")
    return True


def test_file(filepath):
    """Test that the modified file works with the reference answer."""
    question_dir = os.path.dirname(filepath)

    test_code = f'''
import sys
sys.path.insert(0, "{question_dir}")
from evaluate import evaluate_llm_response, get_reference_code
from output_structure import Response_structure

ref_code = get_reference_code()
response = Response_structure(code=ref_code)
result = evaluate_llm_response(response)
print(f"Score: {{result[2]:.2f}}")
print(f"Passed: {{result[0]}}")
if result[1].get('time_ratio'):
    print(f"Time ratio: {{result[1]['time_ratio']:.2f}}")
'''

    try:
        result = subprocess.run(
            ['python3', '-c', test_code],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=question_dir
        )
        if result.returncode == 0:
            print(f"  Test: {result.stdout.strip()}")
            return True
        else:
            print(f"  Test FAILED: {result.stderr[:200]}")
            return False
    except Exception as e:
        print(f"  Test ERROR: {e}")
        return False


def main():
    # Process performance_optimizations questions 3-12
    for q_num in range(3, 13):
        filepath = os.path.join(BASE_PATH, "performance_optimizations", f"question_{q_num:02d}", "evaluate.py")
        if os.path.exists(filepath):
            success = process_file(filepath, "performance_optimizations", q_num)
            if success:
                test_file(filepath)

    # Process new_feature_development questions 1-12
    for q_num in range(1, 13):
        filepath = os.path.join(BASE_PATH, "new_feature_development", f"question_{q_num:02d}", "evaluate.py")
        if os.path.exists(filepath):
            success = process_file(filepath, "new_feature_development", q_num)
            if success:
                test_file(filepath)


if __name__ == "__main__":
    main()
