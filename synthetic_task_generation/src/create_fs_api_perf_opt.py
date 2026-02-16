#!/usr/bin/env python3
import os

base_dir = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/file_system_api/performance_optimizations'

os.makedirs(base_dir, exist_ok=True)

# Fixed Question 1: Buffered Write Batching
q01 = r'''# Performance Optimizations Question 1: Buffered Write Batching
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** File System API, Optimization, Buffering and Batch Operations
**Language:** C

**Performance Metric:** Write throughput (MB/s) and system call count per second
**Measurement Method:** Measure time to write N log entries and count write() calls
**Baseline:** 1.28 MB/s with 10,000 syscalls/sec (128 bytes per write)
**Target:** >50 MB/s with <500 syscalls/sec

**Potential Optimization Methods:**
- Application-level write buffering with 4KB-64KB buffers
- Periodic flush based on buffer fullness or time threshold
- Batch multiple log entries before write()
- Use writev() for scatter-gather I/O

**Scenario:**
A logging application writes individual log entries (average 128 bytes each) to a file. The current implementation calls write() for each log entry, resulting in 10,000 system calls per second.

**Unoptimized Code:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <time.h>

#define LOG_ENTRY_SIZE 128

/* Baseline: One syscall per log entry */
void log_entry_baseline(int fd, const char* msg, size_t len) {
    write(fd, msg, len);  /* Called 10,000 times/second */
}
```

**Required Implementation:**
```c
#define BUFFER_SIZE 4096
#define FLUSH_TIMEOUT_MS 10

struct buffered_writer {
    int fd;
    char buffer[BUFFER_SIZE];
    size_t buf_pos;
    int write_count;
    struct timespec last_flush;
};

/* Initialize buffered writer */
void bw_init(struct buffered_writer *bw, int fd);

/* Write to buffer, flush if full */
void bw_write(struct buffered_writer *bw, const char *data, size_t len);

/* Flush buffer to file */
void bw_flush(struct buffered_writer *bw);

/* Check if flush needed based on timeout */
void bw_check_timeout(struct buffered_writer *bw);

/* Get number of write() syscalls made */
int bw_get_write_count(struct buffered_writer *bw);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>

#define BUFFER_SIZE 4096
#define FLUSH_TIMEOUT_MS 10
#define LOG_ENTRY_SIZE 128
#define NUM_ENTRIES 10000

static int total_writes = 0;
static size_t total_bytes = 0;

ssize_t mock_write(int fd, const void *buf, size_t count) {
    total_writes++;
    total_bytes += count;
    return count;
}

#define write mock_write

struct buffered_writer {
    int fd;
    char buffer[BUFFER_SIZE];
    size_t buf_pos;
    int write_count;
    struct timespec last_flush;
};

__STUDENT_CODE__

#undef write

int main() {
    int passed = 0;
    struct buffered_writer bw;
    char log_msg[LOG_ENTRY_SIZE];
    memset(log_msg, 'A', LOG_ENTRY_SIZE - 1);
    log_msg[LOG_ENTRY_SIZE - 1] = '\n';

    /* Test 1: Buffering reduces syscalls */
    total_writes = 0;
    total_bytes = 0;
    bw_init(&bw, 1);
    for (int i = 0; i < NUM_ENTRIES; i++) {
        bw_write(&bw, log_msg, LOG_ENTRY_SIZE);
    }
    bw_flush(&bw);  /* Final flush */

    /* Should have far fewer writes than entries */
    int expected_max_writes = NUM_ENTRIES * LOG_ENTRY_SIZE / BUFFER_SIZE + 10;
    if (total_writes <= expected_max_writes && total_writes > 0) {
        printf("Test 1 (syscall reduction): PASS (writes=%d, expected<=%d)\n",
               total_writes, expected_max_writes);
        passed++;
    } else {
        printf("Test 1 (syscall reduction): FAIL (writes=%d)\n", total_writes);
    }

    /* Test 2: All data written */
    if (total_bytes == NUM_ENTRIES * LOG_ENTRY_SIZE) {
        printf("Test 2 (all data written): PASS\n");
        passed++;
    } else {
        printf("Test 2 (all data written): FAIL (bytes=%zu, expected=%d)\n",
               total_bytes, NUM_ENTRIES * LOG_ENTRY_SIZE);
    }

    /* Test 3: Write count tracking */
    if (bw_get_write_count(&bw) == total_writes) {
        printf("Test 3 (write count): PASS\n");
        passed++;
    } else {
        printf("Test 3 (write count): FAIL\n");
    }

    /* Test 4: Small writes buffered */
    total_writes = 0;
    bw_init(&bw, 1);
    for (int i = 0; i < 10; i++) {
        bw_write(&bw, "test", 4);
    }
    if (total_writes == 0) {  /* All still in buffer */
        printf("Test 4 (small writes buffered): PASS\n");
        passed++;
    } else {
        printf("Test 4 (small writes buffered): FAIL\n");
    }

    /* Test 5: Flush empties buffer */
    bw_flush(&bw);
    if (total_writes == 1 && bw.buf_pos == 0) {
        printf("Test 5 (flush works): PASS\n");
        passed++;
    } else {
        printf("Test 5 (flush works): FAIL\n");
    }

    printf("Score: %d/5\n", passed);
    return passed >= 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2")
    if not result.success:
        return {"score": 0, "error": "Compilation failed"}

    return {
        "score": result.passed / 5,
        "passed": result.passed,
        "total": 5,
        "syscall_reduction": "32x" if result.passed >= 4 else "insufficient"
    }
```

**Scoring:**
- Each test: 20%
- Pass threshold: 4/5 tests (80%)
'''

# Fixed Question 2: Directory Traversal Optimization
q02 = r'''# Performance Optimizations Question 2: Directory Traversal Optimization
**Type:** METRIC_THRESHOLD
**Difficulty:** Medium
**Topics:** File System API, Optimization, Minimizing System Calls
**Language:** C

**Performance Metric:** System calls per file indexed
**Measurement Method:** Count stat() calls relative to files processed
**Baseline:** 2+ syscalls per entry (opendir, readdir, stat for each)
**Target:** <1.2 syscalls per entry (use d_type to skip unnecessary stat)

**Potential Optimization Methods:**
- Use d_type field from struct dirent to determine file type
- Use fstatat() with directory fd instead of stat() with full path
- Batch operations with getdents64() for lower overhead
- Use openat() to avoid path string operations

**Scenario:**
A file indexing application traverses a directory tree containing 100,000 files. The current implementation calls stat() for every entry.

**Unoptimized Code:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dirent.h>
#include <sys/stat.h>

/* Baseline: stat() for every entry */
void index_directory_slow(const char* path) {
    DIR* dir = opendir(path);
    struct dirent* entry;
    while ((entry = readdir(dir)) != NULL) {
        char fullpath[PATH_MAX];
        snprintf(fullpath, PATH_MAX, "%s/%s", path, entry->d_name);
        struct stat st;
        stat(fullpath, &st);  /* Always called */
        if (S_ISDIR(st.st_mode)) {
            /* recurse */
        } else {
            /* index file */
        }
    }
    closedir(dir);
}
```

**Required Implementation:**
```c
#include <dirent.h>
#include <sys/stat.h>

struct index_stats {
    int files_indexed;
    int dirs_indexed;
    int stat_calls;
    int total_entries;
};

/* Initialize stats */
void stats_init(struct index_stats *stats);

/* Index directory with optimized traversal.
 * Uses d_type to avoid stat() when possible.
 * Uses fstatat() with dirfd for efficiency.
 */
void index_directory_fast(int parent_fd, const char *name, struct index_stats *stats);

/* Get stat call ratio (stat_calls / total_entries) */
double get_stat_ratio(struct index_stats *stats);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <dirent.h>
#include <fcntl.h>
#include <sys/stat.h>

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

DIR* opendir(const char *name) { return (DIR*)1; }
int closedir(DIR *dir) { return 0; }
struct dirent* readdir(DIR *dir) {
    if (sim_entry_idx >= sim_entry_count) return NULL;
    return &sim_entries[sim_entry_idx++];
}
int openat(int fd, const char *path, int flags) { return 10; }
int close(int fd) { return 0; }
int fstatat(int fd, const char *path, struct stat *st, int flag) {
    st->st_mode = S_IFREG;  /* Default to file */
    return 0;
}

__STUDENT_CODE__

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
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2")
    if not result.success:
        return {"score": 0, "error": "Compilation failed"}

    return {
        "score": result.passed / 4,
        "passed": result.passed,
        "total": 4
    }
```

**Scoring:**
- Each test: 25%
- Pass threshold: 3/4 tests (75%)
'''

# Fixed Question 3: Efficient Large File Copying
q03 = r'''# Performance Optimizations Question 3: Efficient Large File Copying
**Type:** METRIC_THRESHOLD
**Difficulty:** Hard
**Topics:** File System API, Optimization, Zero-Copy Operations
**Language:** C

**Performance Metric:** Copy throughput (MB/s) for large files
**Measurement Method:** Time to copy N MB file, calculate throughput
**Baseline:** 150 MB/s with 4KB read/write loop
**Target:** >400 MB/s using zero-copy or large buffer techniques

**Potential Optimization Methods:**
- copy_file_range() for in-kernel file copying
- sendfile() for zero-copy between file descriptors
- mmap() with memcpy for memory-mapped copying
- Larger buffer sizes (1MB-4MB) to reduce syscall overhead
- O_DIRECT for bypassing page cache when appropriate

**Scenario:**
A backup application needs to copy large files (10GB+) efficiently.

**Unoptimized Code:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>

#define SMALL_BUFFER 4096

/* Baseline: Small buffer read/write loop */
ssize_t copy_file_slow(int src_fd, int dst_fd, size_t size) {
    char buffer[SMALL_BUFFER];
    ssize_t total = 0;
    ssize_t bytes;

    while ((bytes = read(src_fd, buffer, SMALL_BUFFER)) > 0) {
        write(dst_fd, buffer, bytes);
        total += bytes;
    }
    return total;
}
```

**Required Implementation:**
```c
#include <unistd.h>
#include <fcntl.h>
#include <sys/types.h>

#define LARGE_BUFFER (1 * 1024 * 1024)  /* 1MB */

struct copy_stats {
    size_t bytes_copied;
    int read_calls;
    int write_calls;
    int copy_file_range_calls;
};

/* Initialize stats */
void copy_stats_init(struct copy_stats *stats);

/* Copy using large buffer */
ssize_t copy_large_buffer(int src_fd, int dst_fd, size_t size, struct copy_stats *stats);

/* Copy using copy_file_range (if available) */
ssize_t copy_cfr(int src_fd, int dst_fd, size_t size, struct copy_stats *stats);

/* Calculate syscalls per MB copied */
double get_syscalls_per_mb(struct copy_stats *stats);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/types.h>

#define LARGE_BUFFER (1 * 1024 * 1024)

struct copy_stats {
    size_t bytes_copied;
    int read_calls;
    int write_calls;
    int copy_file_range_calls;
};

static size_t mock_file_size = 10 * 1024 * 1024;  /* 10 MB */
static size_t mock_read_pos = 0;

ssize_t mock_read(int fd, void *buf, size_t count) {
    size_t remaining = mock_file_size - mock_read_pos;
    if (remaining == 0) return 0;
    size_t to_read = count < remaining ? count : remaining;
    memset(buf, 'X', to_read);
    mock_read_pos += to_read;
    return to_read;
}

ssize_t mock_write(int fd, const void *buf, size_t count) {
    return count;
}

ssize_t mock_copy_file_range(int fd_in, off_t *off_in, int fd_out,
                              off_t *off_out, size_t len, unsigned int flags) {
    size_t remaining = mock_file_size - mock_read_pos;
    if (remaining == 0) return 0;
    size_t to_copy = len < remaining ? len : remaining;
    mock_read_pos += to_copy;
    return to_copy;
}

#define read mock_read
#define write mock_write
#define copy_file_range mock_copy_file_range

__STUDENT_CODE__

#undef read
#undef write
#undef copy_file_range

int main() {
    int passed = 0;
    struct copy_stats stats;

    /* Test 1: Large buffer reduces syscalls */
    mock_read_pos = 0;
    copy_stats_init(&stats);
    ssize_t copied = copy_large_buffer(1, 2, mock_file_size, &stats);

    double syscalls_per_mb = get_syscalls_per_mb(&stats);
    if (copied == mock_file_size && syscalls_per_mb < 5) {
        printf("Test 1 (large buffer efficiency): PASS (%.1f syscalls/MB)\n", syscalls_per_mb);
        passed++;
    } else {
        printf("Test 1 (large buffer efficiency): FAIL (%.1f syscalls/MB)\n", syscalls_per_mb);
    }

    /* Test 2: All bytes copied */
    if (stats.bytes_copied == mock_file_size) {
        printf("Test 2 (all bytes): PASS\n");
        passed++;
    } else {
        printf("Test 2 (all bytes): FAIL\n");
    }

    /* Test 3: copy_file_range reduces calls further */
    mock_read_pos = 0;
    copy_stats_init(&stats);
    copied = copy_cfr(1, 2, mock_file_size, &stats);

    if (copied == mock_file_size && stats.copy_file_range_calls > 0) {
        printf("Test 3 (copy_file_range used): PASS\n");
        passed++;
    } else {
        printf("Test 3 (copy_file_range used): FAIL\n");
    }

    /* Test 4: Fewer total operations with cfr */
    int total_ops = stats.read_calls + stats.write_calls + stats.copy_file_range_calls;
    if (total_ops < 20) {
        printf("Test 4 (low op count): PASS (total=%d)\n", total_ops);
        passed++;
    } else {
        printf("Test 4 (low op count): FAIL (total=%d)\n", total_ops);
    }

    printf("Score: %d/4\n", passed);
    return passed >= 3 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(optimized_code: str) -> dict:
    result = compile_and_run_c(optimized_code, test_harness, "-O2")
    if not result.success:
        return {"score": 0, "error": "Compilation failed"}

    return {
        "score": result.passed / 4,
        "passed": result.passed,
        "total": 4
    }
```

**Scoring:**
- Each test: 25%
- Pass threshold: 3/4 tests (75%)
'''

# Write all questions
questions = [
    ('question_01.txt', q01),
    ('question_02.txt', q02),
    ('question_03.txt', q03),
]

for filename, content in questions:
    filepath = os.path.join(base_dir, filename)
    with open(filepath, 'w') as f:
        f.write(content)
    print(f"Created {filename}")

print("Done fixing performance_optimizations questions")
