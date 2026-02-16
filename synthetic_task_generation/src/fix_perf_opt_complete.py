#!/usr/bin/env python3
"""
Complete fix script for file_system_api/performance_optimizations questions.

Run this script to fix all questions in the performance_optimizations folder.
"""

import os
import subprocess
import sys

BASE_PARSED = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/file_system_api/performance_optimizations'
BASE_ORIGIN = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-origin/file_system_api/performance_optimizations'

OUTPUT_STRUCTURE = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    code: str
'''

# Reference implementations for each question
REF_ANSWERS = {}

REF_ANSWERS[1] = r'''#!/usr/bin/env python3
"""Reference answer for question 1"""

def get_reference_answer() -> str:
    return """
void bw_init(struct buffered_writer *bw, int fd) {
    bw->fd = fd;
    bw->buf_pos = 0;
    bw->write_count = 0;
    clock_gettime(CLOCK_MONOTONIC, &bw->last_flush);
}

void bw_flush(struct buffered_writer *bw) {
    if (bw->buf_pos > 0) {
        write(bw->fd, bw->buffer, bw->buf_pos);
        bw->write_count++;
        bw->buf_pos = 0;
        clock_gettime(CLOCK_MONOTONIC, &bw->last_flush);
    }
}

void bw_write(struct buffered_writer *bw, const char *data, size_t len) {
    size_t remaining = len;
    size_t offset = 0;
    while (remaining > 0) {
        size_t available = BUFFER_SIZE - bw->buf_pos;
        size_t to_copy = remaining < available ? remaining : available;
        memcpy(bw->buffer + bw->buf_pos, data + offset, to_copy);
        bw->buf_pos += to_copy;
        offset += to_copy;
        remaining -= to_copy;
        if (bw->buf_pos >= BUFFER_SIZE) {
            bw_flush(bw);
        }
    }
}

void bw_check_timeout(struct buffered_writer *bw) {
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    long elapsed_ms = (now.tv_sec - bw->last_flush.tv_sec) * 1000 +
                      (now.tv_nsec - bw->last_flush.tv_nsec) / 1000000;
    if (elapsed_ms >= FLUSH_TIMEOUT_MS && bw->buf_pos > 0) {
        bw_flush(bw);
    }
}

int bw_get_write_count(struct buffered_writer *bw) {
    return bw->write_count;
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

REF_ANSWERS[2] = r'''#!/usr/bin/env python3
"""Reference answer for question 2"""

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

REF_ANSWERS[3] = r'''#!/usr/bin/env python3
"""Reference answer for question 3"""

def get_reference_answer() -> str:
    return """
static char copy_buffer[LARGE_BUFFER];

void copy_stats_init(struct copy_stats *stats) {
    stats->bytes_copied = 0;
    stats->read_calls = 0;
    stats->write_calls = 0;
    stats->copy_file_range_calls = 0;
}

ssize_t copy_large_buffer(int src_fd, int dst_fd, size_t size, struct copy_stats *stats) {
    ssize_t total = 0;
    ssize_t bytes;
    while ((bytes = read(src_fd, copy_buffer, LARGE_BUFFER)) > 0) {
        stats->read_calls++;
        ssize_t written = write(dst_fd, copy_buffer, bytes);
        stats->write_calls++;
        if (written > 0) {
            total += written;
            stats->bytes_copied += written;
        }
    }
    return total;
}

ssize_t copy_cfr(int src_fd, int dst_fd, size_t size, struct copy_stats *stats) {
    ssize_t total = 0;
    ssize_t copied;
    while (total < (ssize_t)size) {
        copied = copy_file_range(src_fd, NULL, dst_fd, NULL, LARGE_BUFFER, 0);
        if (copied <= 0) break;
        stats->copy_file_range_calls++;
        total += copied;
        stats->bytes_copied += copied;
    }
    return total;
}

double get_syscalls_per_mb(struct copy_stats *stats) {
    if (stats->bytes_copied == 0) return 0.0;
    double mb = (double)stats->bytes_copied / (1024.0 * 1024.0);
    double syscalls = stats->read_calls + stats->write_calls + stats->copy_file_range_calls;
    return syscalls / mb;
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Default reference answer template for questions without specific implementation
DEFAULT_REF = '''#!/usr/bin/env python3
"""Reference answer - placeholder"""

def get_reference_answer() -> str:
    return """
/* Placeholder implementation - needs manual fix */
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

def fix_evaluation_harness(qdir):
    """Fix evaluation.py harness issues."""
    eval_path = os.path.join(qdir, 'evaluation', 'evaluation.py')
    if not os.path.exists(eval_path):
        return False

    with open(eval_path, 'r') as f:
        content = f.read()

    modified = False

    # Fix raw string issue
    if 'TEST_HARNESS = """' in content and 'TEST_HARNESS = r"""' not in content:
        content = content.replace('TEST_HARNESS = """', 'TEST_HARNESS = r"""', 1)
        modified = True

    # Fix double r""" issue
    if 'TEST_HARNESS = r\"\"\"' in content:
        content = content.replace('r\"\"\"', 'r"""')
        modified = True

    if modified:
        with open(eval_path, 'w') as f:
            f.write(content)
        return True
    return False

def fix_question(qnum):
    """Fix a single question."""
    print(f'\nFixing question_{qnum:02d}...')
    qdir = os.path.join(BASE_PARSED, f'question_{qnum:02d}')

    if not os.path.exists(qdir):
        print(f'  ERROR: Directory not found')
        return False

    # Add output_structure.py
    out_path = os.path.join(qdir, 'output_structure.py')
    if not os.path.exists(out_path):
        with open(out_path, 'w') as f:
            f.write(OUTPUT_STRUCTURE)
        print(f'  Created output_structure.py')

    # Fix evaluation.py
    if fix_evaluation_harness(qdir):
        print(f'  Fixed evaluation.py')

    # Fix ref_answer.py
    ref_path = os.path.join(qdir, 'ref_answer', 'ref_answer.py')
    if qnum in REF_ANSWERS:
        with open(ref_path, 'w') as f:
            f.write(REF_ANSWERS[qnum])
        print(f'  Fixed ref_answer.py')

    return True

def main():
    print("Complete fix for performance_optimizations questions")
    print("=" * 50)

    for qnum in range(1, 13):
        fix_question(qnum)

    print("\n" + "=" * 50)
    print("Done! Run evaluation tests to verify.")

if __name__ == '__main__':
    main()
