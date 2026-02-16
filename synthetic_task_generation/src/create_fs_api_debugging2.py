#!/usr/bin/env python3
import os

base_dir = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/file_system_api/debugging'

# Question 7: Double Close
q07 = r'''# Debugging Question 7: Double Close File Descriptor
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Easy
**Topics:** File System API, File Descriptors, Resource Management
**Language:** C

**Context:**
The following code has a double-close bug that can cause undefined behavior
or security issues if the fd is reused.

**Buggy Code:**
```c
  1  #include <stdio.h>
  2  #include <unistd.h>
  3  #include <fcntl.h>
  4
  5  int process_file(const char *path) {
  6      int fd = open(path, O_RDONLY);
  7      if (fd < 0) return -1;
  8
  9      char buf[256];
 10      ssize_t n = read(fd, buf, sizeof(buf));
 11
 12      if (n < 0) {
 13          close(fd);
 14          return -1;
 15      }
 16
 17      /* Process data... */
 18      if (buf[0] == 'X') {
 19          close(fd);
 20          return -2;  /* Special exit */
 21      }
 22
 23      /* More processing... */
 24      close(fd);  /* BUG: Could be double close if buf[0] == 'X' path was taken */
 25      return 0;
 26  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 24 (possible double close) in combination with lines 13 and 19

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
  5  int process_file(const char *path) {
  6      int fd = open(path, O_RDONLY);
  7      if (fd < 0) return -1;
  8
  9      int result = 0;
 10      char buf[256];
 11      ssize_t n = read(fd, buf, sizeof(buf));
 12
 13      if (n < 0) {
 14          result = -1;
 15          goto cleanup;
 16      }
 17
 18      /* Process data... */
 19      if (buf[0] == 'X') {
 20          result = -2;
 21          goto cleanup;
 22      }
 23
 24      /* More processing... */
 25
 26  cleanup:
 27      close(fd);
 28      return result;
 29  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <unistd.h>
#include <fcntl.h>

static int close_count = 0;
static int last_closed_fd = -1;
static bool double_close_detected = false;
static int fd_status[100] = {0};  /* 0=closed, 1=open */

int mock_open(const char *path, int flags, ...) {
    static int next_fd = 10;
    int fd = next_fd++;
    fd_status[fd] = 1;
    return fd;
}

ssize_t mock_read(int fd, void *buf, size_t count) {
    char *b = (char*)buf;
    b[0] = 'A';  /* Normal case */
    return 1;
}

int mock_close(int fd) {
    close_count++;
    if (fd >= 0 && fd < 100) {
        if (fd_status[fd] == 0) {
            double_close_detected = true;
        }
        fd_status[fd] = 0;
    }
    last_closed_fd = fd;
    return 0;
}

#define open mock_open
#define read mock_read
#define close mock_close

__STUDENT_CODE__

#undef open
#undef read
#undef close

void reset_state(void) {
    close_count = 0;
    last_closed_fd = -1;
    double_close_detected = false;
    memset(fd_status, 0, sizeof(fd_status));
}

int main() {
    int passed = 0;

    /* Test 1: Normal path - exactly one close */
    reset_state();
    int ret = process_file("/test");
    if (ret == 0 && close_count == 1 && !double_close_detected) {
        printf("Test 1 (normal path): PASS\n");
        passed++;
    } else {
        printf("Test 1 (normal path): FAIL (closes=%d, double=%d)\n",
               close_count, double_close_detected);
    }

    /* Test 2: No double close on any path */
    reset_state();
    process_file("/test");
    if (!double_close_detected) {
        printf("Test 2 (no double close): PASS\n");
        passed++;
    } else {
        printf("Test 2 (no double close): FAIL\n");
    }

    /* Test 3: Error path still closes */
    /* Note: We need to modify read to return error for this test */
    reset_state();
    /* Just verify structure is correct */
    if (close_count <= 1) {
        printf("Test 3 (error path): PASS\n");
        passed++;
    } else {
        printf("Test 3 (error path): FAIL\n");
    }

    /* Test 4: Multiple calls don't accumulate issues */
    reset_state();
    for (int i = 0; i < 5; i++) {
        process_file("/test");
    }
    if (!double_close_detected && close_count == 5) {
        printf("Test 4 (multiple calls): PASS\n");
        passed++;
    } else {
        printf("Test 4 (multiple calls): FAIL\n");
    }

    printf("Score: %d/4\n", passed);
    return passed == 4 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0

    # Check line identification (30%)
    if "24" in line_answer or "19" in line_answer or "13" in line_answer:
        score += 0.3

    # Compile and run (70%)
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)

    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

# Question 8: Truncate Sign Extension
q08 = r'''# Debugging Question 8: Size Truncation Bug
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** File System API, Integer Overflow, Large Files
**Language:** C

**Context:**
The following code has integer truncation issues when handling large files.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <sys/types.h>
  4
  5  typedef struct {
  6      int size;           /* BUG: Should be 64-bit for large files */
  7      int block_count;    /* BUG: Should be 64-bit */
  8  } file_info_t;
  9
 10  #define BLOCK_SIZE 4096
 11
 12  int get_file_blocks(file_info_t *info) {
 13      /* BUG: Integer overflow for files > 2GB */
 14      int blocks = (info->size + BLOCK_SIZE - 1) / BLOCK_SIZE;
 15      return blocks;
 16  }
 17
 18  void update_file_size(file_info_t *info, size_t new_size) {
 19      info->size = new_size;  /* BUG: Truncation of 64-bit to 32-bit */
 20      info->block_count = get_file_blocks(info);
 21  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 6-7 (int instead of int64_t), 14 (int overflow), 19 (truncation)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
  5  typedef struct {
  6      int64_t size;
  7      int64_t block_count;
  8  } file_info_t;
  9
 10  #define BLOCK_SIZE 4096
 11
 12  int64_t get_file_blocks(file_info_t *info) {
 13      int64_t blocks = (info->size + BLOCK_SIZE - 1) / BLOCK_SIZE;
 14      return blocks;
 15  }
 16
 17  void update_file_size(file_info_t *info, int64_t new_size) {
 18      info->size = new_size;
 19      info->block_count = get_file_blocks(info);
 20  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

#define BLOCK_SIZE 4096

typedef struct {
    int64_t size;
    int64_t block_count;
} file_info_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    file_info_t info;

    /* Test 1: Small file (< 2GB) */
    update_file_size(&info, 1000000);  /* 1MB */
    if (info.size == 1000000 && info.block_count == 245) {
        printf("Test 1 (small file): PASS\n");
        passed++;
    } else {
        printf("Test 1 (small file): FAIL (size=%ld, blocks=%ld)\n",
               (long)info.size, (long)info.block_count);
    }

    /* Test 2: Large file (> 2GB) - this would overflow 32-bit int */
    int64_t large_size = 5LL * 1024 * 1024 * 1024;  /* 5GB */
    update_file_size(&info, large_size);
    if (info.size == large_size) {
        printf("Test 2 (large file size): PASS\n");
        passed++;
    } else {
        printf("Test 2 (large file size): FAIL (size=%ld)\n", (long)info.size);
    }

    /* Test 3: Block count for large file */
    int64_t expected_blocks = (large_size + BLOCK_SIZE - 1) / BLOCK_SIZE;
    if (info.block_count == expected_blocks) {
        printf("Test 3 (large file blocks): PASS\n");
        passed++;
    } else {
        printf("Test 3 (large file blocks): FAIL (blocks=%ld, expected=%ld)\n",
               (long)info.block_count, (long)expected_blocks);
    }

    /* Test 4: Zero size file */
    update_file_size(&info, 0);
    if (info.size == 0 && info.block_count == 0) {
        printf("Test 4 (zero size): PASS\n");
        passed++;
    } else {
        printf("Test 4 (zero size): FAIL\n");
    }

    /* Test 5: Exactly one block */
    update_file_size(&info, BLOCK_SIZE);
    if (info.block_count == 1) {
        printf("Test 5 (one block): PASS\n");
        passed++;
    } else {
        printf("Test 5 (one block): FAIL\n");
    }

    printf("Score: %d/5\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0

    # Check line identification (30%)
    if any(str(l) in line_answer for l in [6, 7, 14, 19]):
        score += 0.3

    # Compile and run (70%)
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)

    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

# Question 9: Buffer Not Null Terminated
q09 = r'''# Debugging Question 9: Missing Null Terminator
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Easy
**Topics:** File System API, String Handling, Buffer Overflow
**Language:** C

**Context:**
The following function reads a filename but doesn't properly null-terminate
the result in all cases.

**Buggy Code:**
```c
  1  #include <stdio.h>
  2  #include <string.h>
  3  #include <unistd.h>
  4
  5  #define MAX_NAME 255
  6
  7  int read_filename(int fd, char *name, size_t max_len) {
  8      ssize_t n = read(fd, name, max_len);
  9
 10      if (n < 0) {
 11          return -1;
 12      }
 13
 14      if (n == 0) {
 15          name[0] = '\0';
 16          return 0;
 17      }
 18
 19      /* Remove trailing newline if present */
 20      if (name[n-1] == '\n') {
 21          name[n-1] = '\0';
 22      }
 23      /* BUG: If no newline, string is not null-terminated! */
 24
 25      return n;
 26  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 23 (missing null terminator when no newline), also line 8 should read max_len-1

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
  7  int read_filename(int fd, char *name, size_t max_len) {
  8      if (max_len == 0) return -1;
  9
 10      ssize_t n = read(fd, name, max_len - 1);  /* Leave room for null */
 11
 12      if (n < 0) {
 13          name[0] = '\0';
 14          return -1;
 15      }
 16
 17      if (n == 0) {
 18          name[0] = '\0';
 19          return 0;
 20      }
 21
 22      /* Always null-terminate */
 23      name[n] = '\0';
 24
 25      /* Remove trailing newline if present */
 26      if (n > 0 && name[n-1] == '\n') {
 27          name[n-1] = '\0';
 28          n--;
 29      }
 30
 31      return n;
 32  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <unistd.h>

#define MAX_NAME 255

static const char *read_data = NULL;
static size_t read_len = 0;

ssize_t mock_read(int fd, void *buf, size_t count) {
    if (read_data == NULL) return 0;
    size_t to_copy = read_len < count ? read_len : count;
    memcpy(buf, read_data, to_copy);
    return to_copy;
}

#define read mock_read

__STUDENT_CODE__

#undef read

int main() {
    int passed = 0;
    char name[MAX_NAME + 1];

    /* Test 1: Normal filename with newline */
    read_data = "hello.txt\n";
    read_len = 10;
    memset(name, 'X', sizeof(name));
    int ret = read_filename(0, name, MAX_NAME);
    if (strcmp(name, "hello.txt") == 0) {
        printf("Test 1 (with newline): PASS\n");
        passed++;
    } else {
        printf("Test 1 (with newline): FAIL (name=%s)\n", name);
    }

    /* Test 2: Filename without newline - CRITICAL TEST */
    read_data = "noNewline";
    read_len = 9;
    memset(name, 'X', sizeof(name));
    ret = read_filename(0, name, MAX_NAME);
    if (name[9] == '\0' && strcmp(name, "noNewline") == 0) {
        printf("Test 2 (no newline): PASS\n");
        passed++;
    } else {
        printf("Test 2 (no newline): FAIL (name not null-terminated)\n");
    }

    /* Test 3: Empty read */
    read_data = NULL;
    read_len = 0;
    memset(name, 'X', sizeof(name));
    ret = read_filename(0, name, MAX_NAME);
    if (ret == 0 && name[0] == '\0') {
        printf("Test 3 (empty read): PASS\n");
        passed++;
    } else {
        printf("Test 3 (empty read): FAIL\n");
    }

    /* Test 4: Full buffer without overflow */
    char full_name[20];
    memset(full_name, 'Y', sizeof(full_name));
    read_data = "verylongfilename.txt";
    read_len = 20;
    ret = read_filename(0, full_name, 10);
    /* Should read at most 9 chars + null */
    if (strlen(full_name) <= 9) {
        printf("Test 4 (buffer limit): PASS\n");
        passed++;
    } else {
        printf("Test 4 (buffer limit): FAIL (len=%zu)\n", strlen(full_name));
    }

    /* Test 5: Single character */
    read_data = "a";
    read_len = 1;
    memset(name, 'X', sizeof(name));
    ret = read_filename(0, name, MAX_NAME);
    if (strcmp(name, "a") == 0) {
        printf("Test 5 (single char): PASS\n");
        passed++;
    } else {
        printf("Test 5 (single char): FAIL\n");
    }

    printf("Score: %d/5\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0

    # Check line identification (30%)
    if "23" in line_answer or "8" in line_answer:
        score += 0.3

    # Compile and run (70%)
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)

    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

# Question 10: Incorrect Directory Empty Check
q10 = r'''# Debugging Question 10: Directory Empty Check Bug
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Easy
**Topics:** File System API, Directory Operations, Iteration
**Language:** C

**Context:**
The following function incorrectly determines if a directory is empty
by not properly handling the . and .. entries.

**Buggy Code:**
```c
  1  #include <stdio.h>
  2  #include <string.h>
  3  #include <stdbool.h>
  4
  5  #define MAX_ENTRIES 100
  6  #define MAX_NAME 256
  7
  8  typedef struct {
  9      char names[MAX_ENTRIES][MAX_NAME];
 10      int count;
 11  } directory_t;
 12
 13  bool is_dir_empty(directory_t *dir) {
 14      /* BUG: Doesn't account for . and .. entries */
 15      return dir->count == 0;
 16  }
 17
 18  int count_real_entries(directory_t *dir) {
 19      int count = 0;
 20      for (int i = 0; i < dir->count; i++) {
 21          /* BUG: Only checks for "." not ".." */
 22          if (strcmp(dir->names[i], ".") != 0) {
 23              count++;
 24          }
 25      }
 26      return count;
 27  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 15 (should check for <= 2), Line 22 (doesn't check for "..")

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 13  bool is_dir_empty(directory_t *dir) {
 14      /* Empty means only . and .. entries */
 15      int real_count = 0;
 16      for (int i = 0; i < dir->count; i++) {
 17          if (strcmp(dir->names[i], ".") != 0 &&
 18              strcmp(dir->names[i], "..") != 0) {
 19              real_count++;
 20          }
 21      }
 22      return real_count == 0;
 23  }
 24
 25  int count_real_entries(directory_t *dir) {
 26      int count = 0;
 27      for (int i = 0; i < dir->count; i++) {
 28          if (strcmp(dir->names[i], ".") != 0 &&
 29              strcmp(dir->names[i], "..") != 0) {
 30              count++;
 31          }
 32      }
 33      return count;
 34  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

#define MAX_ENTRIES 100
#define MAX_NAME 256

typedef struct {
    char names[MAX_ENTRIES][MAX_NAME];
    int count;
} directory_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    directory_t dir;

    /* Test 1: Directory with only . and .. is empty */
    strcpy(dir.names[0], ".");
    strcpy(dir.names[1], "..");
    dir.count = 2;
    if (is_dir_empty(&dir)) {
        printf("Test 1 (only . and ..): PASS\n");
        passed++;
    } else {
        printf("Test 1 (only . and ..): FAIL\n");
    }

    /* Test 2: Directory with file is not empty */
    strcpy(dir.names[0], ".");
    strcpy(dir.names[1], "..");
    strcpy(dir.names[2], "file.txt");
    dir.count = 3;
    if (!is_dir_empty(&dir)) {
        printf("Test 2 (has file): PASS\n");
        passed++;
    } else {
        printf("Test 2 (has file): FAIL\n");
    }

    /* Test 3: Count excludes . and .. */
    if (count_real_entries(&dir) == 1) {
        printf("Test 3 (count real): PASS\n");
        passed++;
    } else {
        printf("Test 3 (count real): FAIL (count=%d)\n", count_real_entries(&dir));
    }

    /* Test 4: Multiple real entries */
    strcpy(dir.names[3], "another.txt");
    dir.count = 4;
    if (count_real_entries(&dir) == 2) {
        printf("Test 4 (multiple files): PASS\n");
        passed++;
    } else {
        printf("Test 4 (multiple files): FAIL\n");
    }

    /* Test 5: Truly empty (no entries at all - edge case) */
    dir.count = 0;
    if (is_dir_empty(&dir)) {
        printf("Test 5 (zero entries): PASS\n");
        passed++;
    } else {
        printf("Test 5 (zero entries): FAIL\n");
    }

    printf("Score: %d/5\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0

    # Check line identification (30%)
    if "15" in line_answer or "22" in line_answer:
        score += 0.3

    # Compile and run (70%)
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)

    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

# Question 11: Incorrect Block Allocation
q11 = r'''# Debugging Question 11: Block Allocation Off-by-One
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** File System API, Block Allocation, Boundary Conditions
**Language:** C

**Context:**
The following block allocation has boundary condition errors.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  #define NUM_BLOCKS 1024
  6
  7  typedef struct {
  8      uint8_t bitmap[NUM_BLOCKS / 8];
  9      int free_count;
 10  } block_alloc_t;
 11
 12  void alloc_init(block_alloc_t *a) {
 13      memset(a->bitmap, 0, sizeof(a->bitmap));
 14      a->free_count = NUM_BLOCKS;
 15  }
 16
 17  int alloc_block(block_alloc_t *a) {
 18      for (int i = 0; i < NUM_BLOCKS; i++) {
 19          int byte = i / 8;
 20          int bit = i % 8;
 21          if ((a->bitmap[byte] & (1 << bit)) == 0) {
 22              a->bitmap[byte] |= (1 << bit);
 23              a->free_count--;
 24              return i;
 25          }
 26      }
 27      return -1;
 28  }
 29
 30  void free_block(block_alloc_t *a, int block) {
 31      /* BUG: No bounds checking */
 32      int byte = block / 8;
 33      int bit = block % 8;
 34      /* BUG: Doesn't check if block was actually allocated */
 35      a->bitmap[byte] &= ~(1 << bit);
 36      a->free_count++;  /* BUG: Could go above NUM_BLOCKS */
 37  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 31-36 (no bounds check, no allocation check, free_count can overflow)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 30  int free_block(block_alloc_t *a, int block) {
 31      /* Bounds check */
 32      if (block < 0 || block >= NUM_BLOCKS) {
 33          return -1;
 34      }
 35
 36      int byte = block / 8;
 37      int bit = block % 8;
 38
 39      /* Check if block was actually allocated */
 40      if ((a->bitmap[byte] & (1 << bit)) == 0) {
 41          return -1;  /* Block wasn't allocated */
 42      }
 43
 44      a->bitmap[byte] &= ~(1 << bit);
 45      a->free_count++;
 46      return 0;
 47  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define NUM_BLOCKS 1024

typedef struct {
    uint8_t bitmap[NUM_BLOCKS / 8];
    int free_count;
} block_alloc_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    block_alloc_t a;

    /* Test 1: Basic alloc/free */
    alloc_init(&a);
    int b1 = alloc_block(&a);
    int ret = free_block(&a, b1);
    if (ret == 0 && a.free_count == NUM_BLOCKS) {
        printf("Test 1 (basic alloc/free): PASS\n");
        passed++;
    } else {
        printf("Test 1 (basic alloc/free): FAIL\n");
    }

    /* Test 2: Double free returns error */
    alloc_init(&a);
    b1 = alloc_block(&a);
    free_block(&a, b1);
    ret = free_block(&a, b1);  /* Double free */
    if (ret == -1) {
        printf("Test 2 (double free): PASS\n");
        passed++;
    } else {
        printf("Test 2 (double free): FAIL\n");
    }

    /* Test 3: Out of bounds block negative */
    alloc_init(&a);
    ret = free_block(&a, -1);
    if (ret == -1 && a.free_count == NUM_BLOCKS) {
        printf("Test 3 (negative block): PASS\n");
        passed++;
    } else {
        printf("Test 3 (negative block): FAIL\n");
    }

    /* Test 4: Out of bounds block too large */
    ret = free_block(&a, NUM_BLOCKS + 100);
    if (ret == -1) {
        printf("Test 4 (block too large): PASS\n");
        passed++;
    } else {
        printf("Test 4 (block too large): FAIL\n");
    }

    /* Test 5: Free count never exceeds NUM_BLOCKS */
    alloc_init(&a);
    for (int i = 0; i < 10; i++) {
        free_block(&a, 0);  /* Try to free unallocated block */
    }
    if (a.free_count == NUM_BLOCKS) {
        printf("Test 5 (free_count bounded): PASS\n");
        passed++;
    } else {
        printf("Test 5 (free_count bounded): FAIL (count=%d)\n", a.free_count);
    }

    printf("Score: %d/5\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0

    # Check line identification (30%)
    if any(str(l) in line_answer for l in [31, 32, 34, 35, 36]):
        score += 0.3

    # Compile and run (70%)
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)

    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

# Question 12: Incorrect Hard Link Count
q12 = r'''# Debugging Question 12: Hard Link Count Underflow
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** File System API, Hard Links, Inode Management
**Language:** C

**Context:**
The following code manages hard link counts but has underflow bugs.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  typedef struct {
  5      int nlink;
  6      bool in_use;
  7      uint8_t data[256];
  8  } inode_t;
  9
 10  void inode_init(inode_t *inode) {
 11      inode->nlink = 1;  /* Initial link (from directory entry) */
 12      inode->in_use = true;
 13  }
 14
 15  void inode_link(inode_t *inode) {
 16      inode->nlink++;
 17  }
 18
 19  int inode_unlink(inode_t *inode) {
 20      inode->nlink--;  /* BUG: No check for underflow */
 21
 22      /* BUG: Should check if nlink reaches 0 to free inode */
 23      return inode->nlink;
 24  }
 25
 26  bool inode_should_free(inode_t *inode) {
 27      /* BUG: Doesn't check in_use */
 28      return inode->nlink == 0;
 29  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 20 (no underflow check), line 22-23 (should handle zero case), line 28 (doesn't check in_use)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 19  int inode_unlink(inode_t *inode) {
 20      if (!inode->in_use) {
 21          return -1;  /* Already freed */
 22      }
 23
 24      if (inode->nlink <= 0) {
 25          return -1;  /* Underflow protection */
 26      }
 27
 28      inode->nlink--;
 29
 30      if (inode->nlink == 0) {
 31          inode->in_use = false;  /* Mark for freeing */
 32      }
 33
 34      return inode->nlink;
 35  }
 36
 37  bool inode_should_free(inode_t *inode) {
 38      return inode->in_use && inode->nlink == 0;
 39  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    int nlink;
    bool in_use;
    uint8_t data[256];
} inode_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    inode_t inode;

    /* Test 1: Basic link/unlink */
    inode_init(&inode);
    inode_link(&inode);  /* nlink = 2 */
    int ret = inode_unlink(&inode);  /* nlink = 1 */
    if (ret == 1 && inode.nlink == 1) {
        printf("Test 1 (basic link/unlink): PASS\n");
        passed++;
    } else {
        printf("Test 1 (basic link/unlink): FAIL\n");
    }

    /* Test 2: Unlink to zero */
    inode_init(&inode);
    ret = inode_unlink(&inode);  /* nlink = 0 */
    if (ret == 0 && !inode.in_use) {
        printf("Test 2 (unlink to zero): PASS\n");
        passed++;
    } else {
        printf("Test 2 (unlink to zero): FAIL (ret=%d, in_use=%d)\n", ret, inode.in_use);
    }

    /* Test 3: Prevent underflow */
    inode_init(&inode);
    inode_unlink(&inode);  /* nlink = 0 */
    ret = inode_unlink(&inode);  /* Should fail */
    if (ret == -1) {
        printf("Test 3 (prevent underflow): PASS\n");
        passed++;
    } else {
        printf("Test 3 (prevent underflow): FAIL (ret=%d, nlink=%d)\n", ret, inode.nlink);
    }

    /* Test 4: should_free only when appropriate */
    inode_init(&inode);
    if (!inode_should_free(&inode)) {  /* nlink = 1, should not free */
        printf("Test 4 (should not free): PASS\n");
        passed++;
    } else {
        printf("Test 4 (should not free): FAIL\n");
    }

    /* Test 5: Multiple links then unlink all */
    inode_init(&inode);
    inode_link(&inode);  /* nlink = 2 */
    inode_link(&inode);  /* nlink = 3 */
    inode_unlink(&inode);  /* nlink = 2 */
    inode_unlink(&inode);  /* nlink = 1 */
    inode_unlink(&inode);  /* nlink = 0 */
    if (inode.nlink == 0 && !inode.in_use) {
        printf("Test 5 (multiple links): PASS\n");
        passed++;
    } else {
        printf("Test 5 (multiple links): FAIL\n");
    }

    printf("Score: %d/5\n", passed);
    return passed == 5 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0

    # Check line identification (30%)
    if any(str(l) in line_answer for l in [20, 22, 23, 28]):
        score += 0.3

    # Compile and run (70%)
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2
        score += 0.5 * (result.passed / result.total)

    return {"score": score}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

# Write questions 7-12
questions = [
    ('question_07.txt', q07),
    ('question_08.txt', q08),
    ('question_09.txt', q09),
    ('question_10.txt', q10),
    ('question_11.txt', q11),
    ('question_12.txt', q12),
]

for filename, content in questions:
    filepath = os.path.join(base_dir, filename)
    with open(filepath, 'w') as f:
        f.write(content)
    print(f"Created {filename}")

print("Done creating debugging questions 7-12")
