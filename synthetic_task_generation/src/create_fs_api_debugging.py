#!/usr/bin/env python3
import os

base_dir = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/file_system_api/debugging'

os.makedirs(base_dir, exist_ok=True)

# Question 1: File Descriptor Leak
q01 = r'''# Debugging Question 1: File Descriptor Leak
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Easy
**Topics:** File System API, File Descriptors, Resource Leak
**Language:** C

**Context:**
The following file copy function leaks file descriptors when errors occur,
eventually exhausting the system's file descriptor limit.

**Buggy Code:**
```c
  1  #include <stdio.h>
  2  #include <stdlib.h>
  3  #include <fcntl.h>
  4  #include <unistd.h>
  5  #include <errno.h>
  6
  7  #define BUFFER_SIZE 4096
  8
  9  int copy_file(const char *src, const char *dst) {
 10      int src_fd = open(src, O_RDONLY);
 11      if (src_fd < 0) {
 12          return -1;
 13      }
 14
 15      int dst_fd = open(dst, O_WRONLY | O_CREAT | O_TRUNC, 0644);
 16      if (dst_fd < 0) {
 17          return -1;  /* BUG: src_fd not closed */
 18      }
 19
 20      char buffer[BUFFER_SIZE];
 21      ssize_t bytes_read;
 22
 23      while ((bytes_read = read(src_fd, buffer, BUFFER_SIZE)) > 0) {
 24          ssize_t bytes_written = write(dst_fd, buffer, bytes_read);
 25          if (bytes_written != bytes_read) {
 26              return -1;  /* BUG: both fds not closed */
 27          }
 28      }
 29
 30      if (bytes_read < 0) {
 31          return -1;  /* BUG: both fds not closed */
 32      }
 33
 34      close(src_fd);
 35      close(dst_fd);
 36      return 0;
 37  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 17, 26, and 31 (missing close() calls on error paths)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
  9  int copy_file(const char *src, const char *dst) {
 10      int result = -1;
 11      int src_fd = open(src, O_RDONLY);
 12      if (src_fd < 0) {
 13          return -1;
 14      }
 15
 16      int dst_fd = open(dst, O_WRONLY | O_CREAT | O_TRUNC, 0644);
 17      if (dst_fd < 0) {
 18          close(src_fd);
 19          return -1;
 20      }
 21
 22      char buffer[BUFFER_SIZE];
 23      ssize_t bytes_read;
 24
 25      while ((bytes_read = read(src_fd, buffer, BUFFER_SIZE)) > 0) {
 26          ssize_t bytes_written = write(dst_fd, buffer, bytes_read);
 27          if (bytes_written != bytes_read) {
 28              goto cleanup;
 29          }
 30      }
 31
 32      if (bytes_read == 0) {
 33          result = 0;  /* Success */
 34      }
 35
 36  cleanup:
 37      close(src_fd);
 38      close(dst_fd);
 39      return result;
 40  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>

#define BUFFER_SIZE 4096

static int fd_count = 0;
static int max_fds = 10;
static int fds[256];

/* Mock open - tracks fd usage */
int mock_open(const char *path, int flags, ...) {
    if (fd_count >= max_fds) {
        return -1;  /* Simulate fd exhaustion */
    }
    int fd = 100 + fd_count;
    fds[fd_count++] = fd;
    return fd;
}

/* Mock close - validates and tracks */
int mock_close(int fd) {
    for (int i = 0; i < fd_count; i++) {
        if (fds[i] == fd) {
            fds[i] = -1;  /* Mark as closed */
            return 0;
        }
    }
    return -1;
}

int count_open_fds(void) {
    int count = 0;
    for (int i = 0; i < fd_count; i++) {
        if (fds[i] != -1) count++;
    }
    return count;
}

void reset_fds(void) {
    fd_count = 0;
    memset(fds, 0, sizeof(fds));
}

#define open mock_open
#define close mock_close

/* Simulate read/write */
ssize_t read(int fd, void *buf, size_t count) { return count; }
ssize_t write(int fd, const void *buf, size_t count) { return count; }

/* Student's fixed implementation */
__STUDENT_CODE__

#undef open
#undef close

int main() {
    int passed = 0;

    /* Test 1: Normal operation - no leaks */
    reset_fds();
    int ret = copy_file("/src", "/dst");
    if (ret == 0 && count_open_fds() == 0) {
        printf("Test 1 (normal operation): PASS\n");
        passed++;
    } else {
        printf("Test 1 (normal operation): FAIL (open_fds=%d)\n", count_open_fds());
    }

    /* Test 2: Source open fails - no leak */
    reset_fds();
    max_fds = 0;  /* Fail immediately */
    ret = copy_file("/src", "/dst");
    if (ret == -1 && count_open_fds() == 0) {
        printf("Test 2 (src open fail): PASS\n");
        passed++;
    } else {
        printf("Test 2 (src open fail): FAIL\n");
    }

    /* Test 3: Dest open fails - no leak of src_fd */
    reset_fds();
    max_fds = 1;  /* Allow only one open */
    ret = copy_file("/src", "/dst");
    if (ret == -1 && count_open_fds() == 0) {
        printf("Test 3 (dst open fail): PASS\n");
        passed++;
    } else {
        printf("Test 3 (dst open fail): FAIL (open_fds=%d)\n", count_open_fds());
    }

    /* Test 4: Multiple copies don't exhaust fds */
    reset_fds();
    max_fds = 4;
    for (int i = 0; i < 10; i++) {
        reset_fds();
        copy_file("/src", "/dst");
    }
    if (count_open_fds() == 0) {
        printf("Test 4 (multiple copies): PASS\n");
        passed++;
    } else {
        printf("Test 4 (multiple copies): FAIL\n");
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
    lines_found = 0
    for line in ["17", "26", "31"]:
        if line in line_answer:
            lines_found += 1
    score += 0.3 * (lines_found / 3)

    # Compile and run (70%)
    result = compile_and_run_c(fixed_code, test_harness)
    if result.success:
        score += 0.2  # Compilation bonus
        score += 0.5 * (result.passed / result.total)

    return {
        "score": score,
        "lines_correct": lines_found,
        "compiled": result.success,
        "tests_passed": result.passed,
        "tests_total": result.total
    }
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
'''

# Question 2: Off-by-One in Read
q02 = r'''# Debugging Question 2: Off-by-One Error in Buffer Read
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Easy
**Topics:** File System API, read/write, Buffer Handling
**Language:** C

**Context:**
The following read function has an off-by-one error that causes buffer
overflow when reading full buffers.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  #define BUFFER_SIZE 256
  6
  7  typedef struct {
  8      uint8_t data[1024];
  9      size_t size;
 10      size_t pos;
 11  } file_t;
 12
 13  /* Read up to count bytes into buffer, null-terminate */
 14  ssize_t file_read_string(file_t *f, char *buffer, size_t count) {
 15      if (f->pos >= f->size) {
 16          buffer[0] = '\0';
 17          return 0;
 18      }
 19
 20      size_t available = f->size - f->pos;
 21      size_t to_read = (available < count) ? available : count;  /* BUG: should be count-1 */
 22
 23      memcpy(buffer, f->data + f->pos, to_read);
 24      buffer[to_read] = '\0';  /* BUG: writes past buffer when to_read == count */
 25      f->pos += to_read;
 26
 27      return to_read;
 28  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 21 and 24 (should limit to_read to count-1 to leave room for null terminator)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 14  ssize_t file_read_string(file_t *f, char *buffer, size_t count) {
 15      if (count == 0) return 0;
 16
 17      if (f->pos >= f->size) {
 18          buffer[0] = '\0';
 19          return 0;
 20      }
 21
 22      size_t available = f->size - f->pos;
 23      size_t max_read = count - 1;  /* Reserve space for null terminator */
 24      size_t to_read = (available < max_read) ? available : max_read;
 25
 26      memcpy(buffer, f->data + f->pos, to_read);
 27      buffer[to_read] = '\0';
 28      f->pos += to_read;
 29
 30      return to_read;
 31  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

#define BUFFER_SIZE 256

typedef struct {
    uint8_t data[1024];
    size_t size;
    size_t pos;
} file_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    file_t f;
    char buffer[10];
    char guard[10];

    /* Setup file with test data */
    memset(&f, 0, sizeof(f));
    strcpy((char*)f.data, "Hello World!");
    f.size = 12;
    f.pos = 0;

    /* Test 1: Read into exact-size buffer (should not overflow) */
    memset(buffer, 'X', sizeof(buffer));
    memset(guard, 'G', sizeof(guard));
    ssize_t ret = file_read_string(&f, buffer, 10);
    /* Buffer[9] should be '\0', not overflow */
    if (ret == 9 && buffer[9] == '\0' && strlen(buffer) == 9) {
        printf("Test 1 (exact size buffer): PASS\n");
        passed++;
    } else {
        printf("Test 1 (exact size buffer): FAIL (ret=%zd, len=%zu)\n", ret, strlen(buffer));
    }

    /* Test 2: Read remaining data */
    f.pos = 0;
    char buf2[20];
    ret = file_read_string(&f, buf2, 20);
    if (ret == 12 && strcmp(buf2, "Hello World!") == 0) {
        printf("Test 2 (read all): PASS\n");
        passed++;
    } else {
        printf("Test 2 (read all): FAIL\n");
    }

    /* Test 3: Read at EOF */
    f.pos = f.size;
    ret = file_read_string(&f, buffer, 10);
    if (ret == 0 && buffer[0] == '\0') {
        printf("Test 3 (EOF read): PASS\n");
        passed++;
    } else {
        printf("Test 3 (EOF read): FAIL\n");
    }

    /* Test 4: Read with small buffer */
    f.pos = 0;
    char small[5];
    ret = file_read_string(&f, small, 5);
    if (ret == 4 && small[4] == '\0' && strcmp(small, "Hell") == 0) {
        printf("Test 4 (small buffer): PASS\n");
        passed++;
    } else {
        printf("Test 4 (small buffer): FAIL (ret=%zd, str=%s)\n", ret, small);
    }

    /* Test 5: Zero-size buffer */
    ret = file_read_string(&f, buffer, 0);
    if (ret == 0) {
        printf("Test 5 (zero size): PASS\n");
        passed++;
    } else {
        printf("Test 5 (zero size): FAIL\n");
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
    if "21" in line_answer or "24" in line_answer:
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

# Question 3: Directory Traversal Vulnerability
q03 = r'''# Debugging Question 3: Path Traversal Vulnerability
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** File System API, Security, Path Validation
**Language:** C

**Context:**
The following function is vulnerable to directory traversal attacks,
allowing access to files outside the intended directory.

**Buggy Code:**
```c
  1  #include <stdio.h>
  2  #include <stdlib.h>
  3  #include <string.h>
  4  #include <stdbool.h>
  5
  6  #define MAX_PATH 256
  7  #define BASE_DIR "/var/data"
  8
  9  /* Open file within base directory - INSECURE */
 10  int open_user_file(const char *filename, char *full_path, size_t path_size) {
 11      /* BUG: No validation of filename for path traversal */
 12      snprintf(full_path, path_size, "%s/%s", BASE_DIR, filename);
 13
 14      /* Attacker can use "../../../etc/passwd" */
 15      return 0;
 16  }
 17
 18  /* Check if path contains dangerous sequences */
 19  bool is_safe_path(const char *path) {
 20      /* BUG: Incomplete check - doesn't handle encoded or alternate forms */
 21      if (strstr(path, "..") != NULL) {
 22          return false;
 23      }
 24      return true;
 25  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 12 (no path validation), 21 (incomplete check doesn't handle all traversal cases)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
  9  /* Validate and sanitize path component */
 10  bool is_safe_component(const char *name) {
 11      /* Reject empty, current dir, parent dir references */
 12      if (name[0] == '\0') return false;
 13      if (strcmp(name, ".") == 0) return false;
 14      if (strcmp(name, "..") == 0) return false;
 15
 16      /* Reject absolute paths and hidden files */
 17      if (name[0] == '/') return false;
 18      if (name[0] == '.') return false;
 19
 20      /* Reject paths with slashes */
 21      if (strchr(name, '/') != NULL) return false;
 22
 23      return true;
 24  }
 25
 26  int open_user_file(const char *filename, char *full_path, size_t path_size) {
 27      /* Validate filename is safe */
 28      if (!is_safe_component(filename)) {
 29          return -1;
 30      }
 31
 32      snprintf(full_path, path_size, "%s/%s", BASE_DIR, filename);
 33
 34      /* Verify resolved path is under base directory */
 35      char resolved[MAX_PATH];
 36      if (realpath(full_path, resolved) == NULL) {
 37          return -1;
 38      }
 39
 40      if (strncmp(resolved, BASE_DIR, strlen(BASE_DIR)) != 0) {
 41          return -1;  /* Path escaped base directory */
 42      }
 43
 44      return 0;
 45  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

#define MAX_PATH 256
#define BASE_DIR "/var/data"

/* Mock realpath for testing */
char* realpath(const char *path, char *resolved_path) {
    /* Simulate resolution - just copy for testing */
    if (strstr(path, "..") != NULL) {
        /* Simulate escaping */
        strcpy(resolved_path, "/etc/passwd");
    } else {
        strcpy(resolved_path, path);
    }
    return resolved_path;
}

__STUDENT_CODE__

int main() {
    int passed = 0;
    char full_path[MAX_PATH];

    /* Test 1: Normal filename accepted */
    int ret = open_user_file("document.txt", full_path, sizeof(full_path));
    if (ret == 0 && strstr(full_path, "document.txt") != NULL) {
        printf("Test 1 (normal file): PASS\n");
        passed++;
    } else {
        printf("Test 1 (normal file): FAIL\n");
    }

    /* Test 2: Reject parent directory traversal */
    ret = open_user_file("../etc/passwd", full_path, sizeof(full_path));
    if (ret == -1) {
        printf("Test 2 (parent traversal): PASS\n");
        passed++;
    } else {
        printf("Test 2 (parent traversal): FAIL\n");
    }

    /* Test 3: Reject absolute path */
    ret = open_user_file("/etc/passwd", full_path, sizeof(full_path));
    if (ret == -1) {
        printf("Test 3 (absolute path): PASS\n");
        passed++;
    } else {
        printf("Test 3 (absolute path): FAIL\n");
    }

    /* Test 4: Reject hidden files */
    ret = open_user_file(".secret", full_path, sizeof(full_path));
    if (ret == -1) {
        printf("Test 4 (hidden file): PASS\n");
        passed++;
    } else {
        printf("Test 4 (hidden file): FAIL\n");
    }

    /* Test 5: Reject path with slashes */
    ret = open_user_file("subdir/file.txt", full_path, sizeof(full_path));
    if (ret == -1) {
        printf("Test 5 (subdir path): PASS\n");
        passed++;
    } else {
        printf("Test 5 (subdir path): FAIL\n");
    }

    /* Test 6: Reject empty filename */
    ret = open_user_file("", full_path, sizeof(full_path));
    if (ret == -1) {
        printf("Test 6 (empty name): PASS\n");
        passed++;
    } else {
        printf("Test 6 (empty name): FAIL\n");
    }

    printf("Score: %d/6\n", passed);
    return passed == 6 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0

    # Check line identification (30%)
    if "12" in line_answer or "21" in line_answer:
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

# Question 4: Race Condition in File Check
q04 = r'''# Debugging Question 4: TOCTOU Race Condition
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** File System API, Security, Race Conditions
**Language:** C

**Context:**
The following code has a Time-of-Check to Time-of-Use (TOCTOU) race
condition that allows unauthorized file access.

**Buggy Code:**
```c
  1  #include <stdio.h>
  2  #include <stdlib.h>
  3  #include <unistd.h>
  4  #include <fcntl.h>
  5  #include <sys/stat.h>
  6
  7  #define ALLOWED_UID 1000
  8
  9  /* Write to file if user owns it - VULNERABLE TO RACE */
 10  int write_if_owner(const char *path, const char *data, size_t len) {
 11      struct stat st;
 12
 13      /* Check ownership */
 14      if (stat(path, &st) != 0) {
 15          return -1;
 16      }
 17
 18      if (st.st_uid != ALLOWED_UID) {
 19          return -2;  /* Not owner */
 20      }
 21
 22      /* BUG: Race condition - file could be replaced between stat and open */
 23
 24      /* Open file for writing */
 25      int fd = open(path, O_WRONLY);
 26      if (fd < 0) {
 27          return -3;
 28      }
 29
 30      write(fd, data, len);
 31      close(fd);
 32      return 0;
 33  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 14-25 (race condition between stat() check and open())

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 10  int write_if_owner(const char *path, const char *data, size_t len) {
 11      /* Open first, then check - eliminates race condition */
 12      int fd = open(path, O_WRONLY);
 13      if (fd < 0) {
 14          return -3;
 15      }
 16
 17      struct stat st;
 18      /* Use fstat on the already-opened file descriptor */
 19      if (fstat(fd, &st) != 0) {
 20          close(fd);
 21          return -1;
 22      }
 23
 24      if (st.st_uid != ALLOWED_UID) {
 25          close(fd);
 26          return -2;  /* Not owner */
 27      }
 28
 29      /* Now safe to write - we have the file open and verified */
 30      write(fd, data, len);
 31      close(fd);
 32      return 0;
 33  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>

#define ALLOWED_UID 1000

static int simulated_uid = 1000;
static int fd_uid = 1000;
static int fd_counter = 100;
static bool race_triggered = false;

/* Mock functions */
int stat(const char *path, struct stat *st) {
    st->st_uid = simulated_uid;
    return 0;
}

int fstat(int fd, struct stat *st) {
    st->st_uid = fd_uid;
    return 0;
}

int open(const char *path, int flags, ...) {
    if (race_triggered) {
        fd_uid = 9999;  /* Simulate file was swapped */
    }
    return fd_counter++;
}

ssize_t write(int fd, const void *buf, size_t count) {
    return count;
}

int close(int fd) {
    return 0;
}

__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Test 1: Normal case - owner can write */
    simulated_uid = 1000;
    fd_uid = 1000;
    race_triggered = false;
    int ret = write_if_owner("/test/file", "data", 4);
    if (ret == 0) {
        printf("Test 1 (owner writes): PASS\n");
        passed++;
    } else {
        printf("Test 1 (owner writes): FAIL (ret=%d)\n", ret);
    }

    /* Test 2: Non-owner rejected */
    simulated_uid = 9999;
    fd_uid = 9999;
    ret = write_if_owner("/test/file", "data", 4);
    if (ret == -2) {
        printf("Test 2 (non-owner rejected): PASS\n");
        passed++;
    } else {
        printf("Test 2 (non-owner rejected): FAIL\n");
    }

    /* Test 3: Race condition - file swapped after check */
    simulated_uid = 1000;  /* stat sees owner */
    fd_uid = 1000;
    race_triggered = true;  /* File gets swapped */
    ret = write_if_owner("/test/file", "data", 4);
    /* Fixed code should use fstat and detect the swap */
    if (ret == -2) {
        printf("Test 3 (race prevented): PASS\n");
        passed++;
    } else {
        printf("Test 3 (race prevented): FAIL (ret=%d, vulnerable to race)\n", ret);
    }

    /* Test 4: fstat used instead of stat */
    race_triggered = false;
    simulated_uid = 1000;
    fd_uid = 1000;
    ret = write_if_owner("/test/file", "data", 4);
    if (ret == 0) {
        printf("Test 4 (fstat path): PASS\n");
        passed++;
    } else {
        printf("Test 4 (fstat path): FAIL\n");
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
    if any(str(l) in line_answer for l in [14, 18, 22, 25]):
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

# Question 5: Permission Check Bypass
q05 = r'''# Debugging Question 5: Permission Check Bypass
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** File System API, Permissions, Access Control
**Language:** C

**Context:**
The following permission check has a logic error that allows
unauthorized access in certain conditions.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  #define R_OK 4
  5  #define W_OK 2
  6  #define X_OK 1
  7
  8  typedef struct {
  9      uint32_t mode;
 10      uint32_t uid;
 11      uint32_t gid;
 12  } file_perms_t;
 13
 14  typedef struct {
 15      uint32_t uid;
 16      uint32_t gid;
 17  } user_t;
 18
 19  /* Check if user has requested access - BUGGY */
 20  int check_access(file_perms_t *f, user_t *u, int mode) {
 21      int perms;
 22
 23      if (u->uid == f->uid) {
 24          perms = (f->mode >> 6) & 7;  /* Owner perms */
 25      } else if (u->gid == f->gid) {
 26          perms = (f->mode >> 3) & 7;  /* Group perms */
 27      }
 28      /* BUG: Missing else - other perms not checked */
 29      /* Also: perms is uninitialized if neither condition true */
 30
 31      if ((perms & mode) == mode) {
 32          return 0;  /* Access granted */
 33      }
 34      return -1;  /* Access denied */
 35  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 27-28 (missing else clause for "other" permissions, uninitialized variable)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 20  int check_access(file_perms_t *f, user_t *u, int mode) {
 21      int perms;
 22
 23      if (u->uid == f->uid) {
 24          perms = (f->mode >> 6) & 7;  /* Owner perms */
 25      } else if (u->gid == f->gid) {
 26          perms = (f->mode >> 3) & 7;  /* Group perms */
 27      } else {
 28          perms = f->mode & 7;  /* Other perms */
 29      }
 30
 31      if ((perms & mode) == mode) {
 32          return 0;  /* Access granted */
 33      }
 34      return -1;  /* Access denied */
 35  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define R_OK 4
#define W_OK 2
#define X_OK 1

typedef struct {
    uint32_t mode;
    uint32_t uid;
    uint32_t gid;
} file_perms_t;

typedef struct {
    uint32_t uid;
    uint32_t gid;
} user_t;

__STUDENT_CODE__

int main() {
    int passed = 0;

    /* File with mode 0754: rwxr-xr-- */
    file_perms_t f = {0754, 1000, 100};
    user_t owner = {1000, 100};
    user_t group_member = {2000, 100};
    user_t other = {3000, 300};

    /* Test 1: Owner has rwx */
    if (check_access(&f, &owner, R_OK | W_OK | X_OK) == 0) {
        printf("Test 1 (owner rwx): PASS\n");
        passed++;
    } else {
        printf("Test 1 (owner rwx): FAIL\n");
    }

    /* Test 2: Group member has r-x */
    if (check_access(&f, &group_member, R_OK | X_OK) == 0 &&
        check_access(&f, &group_member, W_OK) == -1) {
        printf("Test 2 (group r-x): PASS\n");
        passed++;
    } else {
        printf("Test 2 (group r-x): FAIL\n");
    }

    /* Test 3: Other has r-- (THIS IS THE CRITICAL TEST) */
    if (check_access(&f, &other, R_OK) == 0) {
        printf("Test 3 (other read): PASS\n");
        passed++;
    } else {
        printf("Test 3 (other read): FAIL\n");
    }

    /* Test 4: Other denied write */
    if (check_access(&f, &other, W_OK) == -1) {
        printf("Test 4 (other no write): PASS\n");
        passed++;
    } else {
        printf("Test 4 (other no write): FAIL\n");
    }

    /* Test 5: Other denied execute */
    if (check_access(&f, &other, X_OK) == -1) {
        printf("Test 5 (other no exec): PASS\n");
        passed++;
    } else {
        printf("Test 5 (other no exec): FAIL\n");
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
    if "27" in line_answer or "28" in line_answer:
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

# Question 6: Incorrect Seek Implementation
q06 = r'''# Debugging Question 6: Incorrect Seek Implementation
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Easy
**Topics:** File System API, lseek, File Offset
**Language:** C

**Context:**
The following seek implementation has errors in handling SEEK_CUR
and SEEK_END operations.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <sys/types.h>
  4
  5  #define SEEK_SET 0
  6  #define SEEK_CUR 1
  7  #define SEEK_END 2
  8
  9  typedef struct {
 10      size_t offset;
 11      size_t size;
 12  } file_t;
 13
 14  off_t file_seek(file_t *f, off_t offset, int whence) {
 15      off_t new_offset;
 16
 17      switch (whence) {
 18          case SEEK_SET:
 19              new_offset = offset;
 20              break;
 21          case SEEK_CUR:
 22              new_offset = offset;  /* BUG: Should be f->offset + offset */
 23              break;
 24          case SEEK_END:
 25              new_offset = offset;  /* BUG: Should be f->size + offset */
 26              break;
 27          default:
 28              return -1;
 29      }
 30
 31      /* BUG: No validation of negative offset result */
 32      f->offset = new_offset;
 33      return new_offset;
 34  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 22, 25, and 32 (SEEK_CUR and SEEK_END don't use current position/size, no negative check)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
 14  off_t file_seek(file_t *f, off_t offset, int whence) {
 15      off_t new_offset;
 16
 17      switch (whence) {
 18          case SEEK_SET:
 19              new_offset = offset;
 20              break;
 21          case SEEK_CUR:
 22              new_offset = (off_t)f->offset + offset;
 23              break;
 24          case SEEK_END:
 25              new_offset = (off_t)f->size + offset;
 26              break;
 27          default:
 28              return -1;
 29      }
 30
 31      if (new_offset < 0) {
 32          return -1;  /* Invalid seek before beginning */
 33      }
 34
 35      f->offset = (size_t)new_offset;
 36      return new_offset;
 37  }
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

#define SEEK_SET 0
#define SEEK_CUR 1
#define SEEK_END 2

typedef struct {
    size_t offset;
    size_t size;
} file_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    file_t f = {0, 100};  /* offset=0, size=100 */

    /* Test 1: SEEK_SET */
    off_t pos = file_seek(&f, 50, SEEK_SET);
    if (pos == 50 && f.offset == 50) {
        printf("Test 1 (SEEK_SET): PASS\n");
        passed++;
    } else {
        printf("Test 1 (SEEK_SET): FAIL (pos=%ld)\n", (long)pos);
    }

    /* Test 2: SEEK_CUR forward */
    f.offset = 20;
    pos = file_seek(&f, 30, SEEK_CUR);
    if (pos == 50 && f.offset == 50) {
        printf("Test 2 (SEEK_CUR forward): PASS\n");
        passed++;
    } else {
        printf("Test 2 (SEEK_CUR forward): FAIL (pos=%ld)\n", (long)pos);
    }

    /* Test 3: SEEK_CUR backward */
    f.offset = 50;
    pos = file_seek(&f, -20, SEEK_CUR);
    if (pos == 30 && f.offset == 30) {
        printf("Test 3 (SEEK_CUR backward): PASS\n");
        passed++;
    } else {
        printf("Test 3 (SEEK_CUR backward): FAIL (pos=%ld)\n", (long)pos);
    }

    /* Test 4: SEEK_END */
    pos = file_seek(&f, -10, SEEK_END);
    if (pos == 90 && f.offset == 90) {
        printf("Test 4 (SEEK_END): PASS\n");
        passed++;
    } else {
        printf("Test 4 (SEEK_END): FAIL (pos=%ld)\n", (long)pos);
    }

    /* Test 5: Invalid seek before beginning */
    f.offset = 10;
    pos = file_seek(&f, -20, SEEK_CUR);
    if (pos == -1) {
        printf("Test 5 (invalid negative): PASS\n");
        passed++;
    } else {
        printf("Test 5 (invalid negative): FAIL (pos=%ld)\n", (long)pos);
    }

    /* Test 6: SEEK_END to end */
    pos = file_seek(&f, 0, SEEK_END);
    if (pos == 100) {
        printf("Test 6 (SEEK_END to end): PASS\n");
        passed++;
    } else {
        printf("Test 6 (SEEK_END to end): FAIL (pos=%ld)\n", (long)pos);
    }

    printf("Score: %d/6\n", passed);
    return passed == 6 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(line_answer: str, fixed_code: str) -> dict:
    score = 0.0

    # Check line identification (30%)
    lines_found = 0
    for line in ["22", "25", "32"]:
        if line in line_answer:
            lines_found += 1
    score += 0.3 * (lines_found / 3)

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

# Write questions 1-6
questions = [
    ('question_01.txt', q01),
    ('question_02.txt', q02),
    ('question_03.txt', q03),
    ('question_04.txt', q04),
    ('question_05.txt', q05),
    ('question_06.txt', q06),
]

for filename, content in questions:
    filepath = os.path.join(base_dir, filename)
    with open(filepath, 'w') as f:
        f.write(content)
    print(f"Created {filename}")

print("Done creating debugging questions 1-6")
