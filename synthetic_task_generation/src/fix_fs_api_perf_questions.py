#!/usr/bin/env python3
"""
Fix script for file_system_api/performance_optimizations questions.
"""

import os

BASE_DIR = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/file_system_api/performance_optimizations'

# Question 02 ref_answer fix
q02_ref = r'''#!/usr/bin/env python3
"""
Reference answer for question 2
"""

def get_reference_answer() -> str:
    return r"""
void stats_init(struct index_stats *stats) {
    stats->files_indexed = 0;
    stats->dirs_indexed = 0;
    stats->stat_calls = 0;
    stats->total_entries = 0;
}

void index_directory_fast(int parent_fd, const char *name, struct index_stats *stats) {
    DIR *dir = opendir(name);
    if (!dir) return;

    struct dirent *entry;
    while ((entry = readdir(dir)) != NULL) {
        if (entry->d_name[0] == '.' &&
            (entry->d_name[1] == '\0' ||
             (entry->d_name[1] == '.' && entry->d_name[2] == '\0'))) {
            continue;
        }

        stats->total_entries++;

        if (entry->d_type == DT_REG) {
            stats->files_indexed++;
        } else if (entry->d_type == DT_DIR) {
            stats->dirs_indexed++;
        } else if (entry->d_type == DT_UNKNOWN) {
            struct stat st;
            fstatat(parent_fd, entry->d_name, &st, 0);
            stats->stat_calls++;
            if (S_ISDIR(st.st_mode)) {
                stats->dirs_indexed++;
            } else {
                stats->files_indexed++;
            }
        }
    }

    closedir(dir);
}

double get_stat_ratio(struct index_stats *stats) {
    if (stats->total_entries == 0) return 0.0;
    return (double)stats->stat_calls / (double)stats->total_entries;
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Question 02 evaluation fix - use macro overrides
q02_eval = r'''#!/usr/bin/env python3
"""
Evaluation script for implementation question.
Compiles C code with gcc, runs tests, and parses Score: X/Y output.
"""

import subprocess
import tempfile
import os
import re

TEST_HARNESS = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <dirent.h>
#include <fcntl.h>
#include <sys/stat.h>

#undef DT_REG
#undef DT_DIR
#undef DT_UNKNOWN
#define DT_REG 8
#define DT_DIR 4
#define DT_UNKNOWN 0

struct index_stats {
    int files_indexed;
    int dirs_indexed;
    int stat_calls;
    int total_entries;
};

static struct dirent sim_entries[100];
static int sim_entry_count = 0;
static int sim_entry_idx = 0;

void setup_sim_dir(int num_files, int num_dirs, int num_unknown) {
    sim_entry_count = 0;
    sim_entry_idx = 0;

    /* Add . and .. */
    strcpy(sim_entries[sim_entry_count].d_name, ".");
    sim_entries[sim_entry_count].d_type = DT_DIR;
    sim_entry_count++;
    strcpy(sim_entries[sim_entry_count].d_name, "..");
    sim_entries[sim_entry_count].d_type = DT_DIR;
    sim_entry_count++;

    for (int i = 0; i < num_files; i++) {
        snprintf(sim_entries[sim_entry_count].d_name, 256, "file%d.txt", i);
        sim_entries[sim_entry_count].d_type = DT_REG;
        sim_entry_count++;
    }
    for (int i = 0; i < num_dirs; i++) {
        snprintf(sim_entries[sim_entry_count].d_name, 256, "dir%d", i);
        sim_entries[sim_entry_count].d_type = DT_DIR;
        sim_entry_count++;
    }
    for (int i = 0; i < num_unknown; i++) {
        snprintf(sim_entries[sim_entry_count].d_name, 256, "unknown%d", i);
        sim_entries[sim_entry_count].d_type = DT_UNKNOWN;
        sim_entry_count++;
    }
}

static DIR* mock_opendir(const char *name) { (void)name; return (DIR*)1; }
static int mock_closedir(DIR *dir) { (void)dir; return 0; }
static struct dirent* mock_readdir(DIR *dir) {
    (void)dir;
    if (sim_entry_idx >= sim_entry_count) return NULL;
    return &sim_entries[sim_entry_idx++];
}
static int mock_fstatat(int fd, const char *path, struct stat *st, int flag) {
    (void)fd; (void)path; (void)flag;
    st->st_mode = S_IFREG;  /* Default to file */
    return 0;
}

#define opendir mock_opendir
#define closedir mock_closedir
#define readdir mock_readdir
#define fstatat mock_fstatat

__STUDENT_CODE__

#undef opendir
#undef closedir
#undef readdir
#undef fstatat

int main() {
    int passed = 0;
    struct index_stats stats;

    /* Test 1: Files with known d_type don't need stat */
    setup_sim_dir(50, 0, 0);  /* 50 files, all DT_REG */
    stats_init(&stats);
    index_directory_fast(-1, "/test", &stats);
    double ratio1 = get_stat_ratio(&stats);
    if (ratio1 < 0.1) {  /* Should need almost no stat calls */
        printf("Test 1 (known file types): PASS (ratio=%.2f)\n", ratio1);
        passed++;
    } else {
        printf("Test 1 (known file types): FAIL (ratio=%.2f)\n", ratio1);
    }

    /* Test 2: Unknown types need stat */
    setup_sim_dir(0, 0, 20);  /* 20 unknown type */
    stats_init(&stats);
    index_directory_fast(-1, "/test", &stats);
    double ratio2 = get_stat_ratio(&stats);
    (void)ratio2;
    if (stats.stat_calls >= 18) {  /* Should stat most unknowns */
        printf("Test 2 (unknown types): PASS (stat_calls=%d)\n", stats.stat_calls);
        passed++;
    } else {
        printf("Test 2 (unknown types): FAIL\n");
    }

    /* Test 3: Mixed directory */
    setup_sim_dir(40, 5, 5);  /* 40 files, 5 dirs, 5 unknown */
    stats_init(&stats);
    index_directory_fast(-1, "/test", &stats);
    double ratio3 = get_stat_ratio(&stats);
    if (ratio3 < 0.3) {  /* Should be efficient */
        printf("Test 3 (mixed types): PASS (ratio=%.2f)\n", ratio3);
        passed++;
    } else {
        printf("Test 3 (mixed types): FAIL (ratio=%.2f)\n", ratio3);
    }

    /* Test 4: Entry counting */
    if (stats.files_indexed + stats.dirs_indexed >= 45) {
        printf("Test 4 (entry count): PASS\n");
        passed++;
    } else {
        printf("Test 4 (entry count): FAIL\n");
    }

    printf("Score: %d/4\n", passed);
    return passed >= 3 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    # Try to find code in ```c blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Try generic code blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Return raw response as fallback
    return response


def evaluate(response: str) -> dict:
    """Evaluate the C implementation."""
    student_code = extract_c_code(response)

    if not student_code.strip():
        return {"score": 0.0, "compiled": False, "error": "No code found in response"}

    # Replace placeholder with student code
    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return {"score": 0.0, "compiled": False, "error": "Compilation timed out"}

        if compile_result.returncode != 0:
            return {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr[:500]
            }

        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            # Parse score
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                score = passed / total if total > 0 else 0.0
                return {
                    "score": score,
                    "compiled": True,
                    "passed": passed,
                    "total": total,
                    "output": output
                }
            else:
                return {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
        except subprocess.TimeoutExpired:
            return {"score": 0.0, "compiled": True, "error": "Execution timed out"}
        except Exception as e:
            return {"score": 0.0, "compiled": True, "error": str(e)}


if __name__ == "__main__":
    # Test with a sample implementation
    test_response = """
```c
// Sample implementation placeholder
```
"""
    result = evaluate(test_response)
    print(f"Test result: {result}")
'''

output_structure = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    code: str
'''

def fix_question_02():
    """Fix question 02."""
    qdir = os.path.join(BASE_DIR, 'question_02')

    # Fix ref_answer.py
    ref_path = os.path.join(qdir, 'ref_answer', 'ref_answer.py')
    with open(ref_path, 'w') as f:
        f.write(q02_ref)
    print(f'Fixed {ref_path}')

    # Fix evaluation.py completely
    eval_path = os.path.join(qdir, 'evaluation', 'evaluation.py')
    with open(eval_path, 'w') as f:
        f.write(q02_eval)
    print(f'Fixed {eval_path}')

    # Add output_structure.py if not exists
    out_path = os.path.join(qdir, 'output_structure.py')
    with open(out_path, 'w') as f:
        f.write(output_structure)
    print(f'Created {out_path}')

if __name__ == '__main__':
    fix_question_02()
    print('Done!')
