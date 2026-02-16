#!/usr/bin/env python3
import os

base_dir = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/file_system_api/new_feature_development'

os.makedirs(base_dir, exist_ok=True)

# Question 1: File Watch/Notify Support
q01 = r'''# New Feature Development Question 1: File Change Notification System
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** File System API, Notifications, Event-Driven
**Language:** C

**Task:**
Implement a file change notification system that can watch files and directories
for modifications, similar to inotify.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_WATCHES 256
#define MAX_PATH 256

/* Event types */
#define EVENT_MODIFY    0x01
#define EVENT_CREATE    0x02
#define EVENT_DELETE    0x04
#define EVENT_RENAME    0x08
#define EVENT_ATTRIB    0x10

typedef struct {
    int wd;             /* Watch descriptor */
    char path[MAX_PATH];
    uint32_t mask;      /* Events to watch for */
    bool in_use;
} watch_entry_t;

typedef struct {
    int wd;
    uint32_t event_type;
    char name[MAX_PATH];
} file_event_t;

typedef struct {
    watch_entry_t watches[MAX_WATCHES];
    file_event_t events[256];
    int event_head;
    int event_tail;
    int watch_count;
} watch_system_t;

/* Initialize watch system */
void watch_init(watch_system_t *ws);

/* Add watch on path for specified events. Returns watch descriptor or -1 */
int watch_add(watch_system_t *ws, const char *path, uint32_t mask);

/* Remove watch by descriptor. Returns 0 on success, -1 on error */
int watch_remove(watch_system_t *ws, int wd);

/* Simulate file event (for testing) */
void watch_trigger_event(watch_system_t *ws, const char *path, uint32_t event_type);

/* Get next event. Returns true if event available, false if queue empty */
bool watch_get_event(watch_system_t *ws, file_event_t *event);

/* Get number of pending events */
int watch_pending_count(watch_system_t *ws);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_WATCHES 256
#define MAX_PATH 256

#define EVENT_MODIFY    0x01
#define EVENT_CREATE    0x02
#define EVENT_DELETE    0x04
#define EVENT_RENAME    0x08
#define EVENT_ATTRIB    0x10

typedef struct {
    int wd;
    char path[MAX_PATH];
    uint32_t mask;
    bool in_use;
} watch_entry_t;

typedef struct {
    int wd;
    uint32_t event_type;
    char name[MAX_PATH];
} file_event_t;

typedef struct {
    watch_entry_t watches[MAX_WATCHES];
    file_event_t events[256];
    int event_head;
    int event_tail;
    int watch_count;
} watch_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    watch_system_t ws;
    file_event_t event;

    /* Test 1: Initialize and add watch */
    watch_init(&ws);
    int wd1 = watch_add(&ws, "/home/user/docs", EVENT_MODIFY | EVENT_CREATE);
    if (wd1 >= 0) {
        printf("Test 1 (add watch): PASS\n");
        passed++;
    } else {
        printf("Test 1 (add watch): FAIL\n");
    }

    /* Test 2: Trigger and receive event */
    watch_trigger_event(&ws, "/home/user/docs/file.txt", EVENT_MODIFY);
    if (watch_pending_count(&ws) == 1 &&
        watch_get_event(&ws, &event) &&
        event.event_type == EVENT_MODIFY) {
        printf("Test 2 (trigger event): PASS\n");
        passed++;
    } else {
        printf("Test 2 (trigger event): FAIL\n");
    }

    /* Test 3: Event filtering - only watched events delivered */
    watch_trigger_event(&ws, "/home/user/docs/file.txt", EVENT_DELETE);
    if (watch_pending_count(&ws) == 0) {  /* DELETE not in mask */
        printf("Test 3 (event filtering): PASS\n");
        passed++;
    } else {
        printf("Test 3 (event filtering): FAIL\n");
    }

    /* Test 4: Multiple watches */
    int wd2 = watch_add(&ws, "/tmp", EVENT_DELETE);
    watch_trigger_event(&ws, "/tmp/tempfile", EVENT_DELETE);
    if (watch_pending_count(&ws) == 1) {
        printf("Test 4 (multiple watches): PASS\n");
        passed++;
    } else {
        printf("Test 4 (multiple watches): FAIL\n");
    }

    /* Test 5: Remove watch */
    watch_get_event(&ws, &event);  /* Clear queue */
    int ret = watch_remove(&ws, wd2);
    watch_trigger_event(&ws, "/tmp/file", EVENT_DELETE);
    if (ret == 0 && watch_pending_count(&ws) == 0) {
        printf("Test 5 (remove watch): PASS\n");
        passed++;
    } else {
        printf("Test 5 (remove watch): FAIL\n");
    }

    /* Test 6: Multiple events queue */
    watch_trigger_event(&ws, "/home/user/docs/a.txt", EVENT_CREATE);
    watch_trigger_event(&ws, "/home/user/docs/b.txt", EVENT_CREATE);
    watch_trigger_event(&ws, "/home/user/docs/c.txt", EVENT_MODIFY);
    if (watch_pending_count(&ws) == 3) {
        printf("Test 6 (event queue): PASS\n");
        passed++;
    } else {
        printf("Test 6 (event queue): FAIL (count=%d)\n", watch_pending_count(&ws));
    }

    printf("Score: %d/6\n", passed);
    return passed == 6 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 6, "passed": result.passed, "total": 6}
```

**Scoring:**
- Each test case: 1 point
- Total: 6 points
- Pass threshold: 6/6 (100%)
'''

# Question 2: Extended Attributes Support
q02 = r'''# New Feature Development Question 2: Extended Attributes (xattr) Support
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** File System API, Extended Attributes, Metadata
**Language:** C

**Task:**
Implement extended attribute support for files, allowing arbitrary key-value
metadata storage.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_XATTR_NAME 256
#define MAX_XATTR_VALUE 4096
#define MAX_XATTRS 64
#define MAX_FILES 100

typedef struct {
    char name[MAX_XATTR_NAME];
    uint8_t value[MAX_XATTR_VALUE];
    size_t value_len;
    bool in_use;
} xattr_entry_t;

typedef struct {
    int inode;
    xattr_entry_t attrs[MAX_XATTRS];
    int count;
} file_xattrs_t;

typedef struct {
    file_xattrs_t files[MAX_FILES];
    int file_count;
} xattr_system_t;

/* Initialize xattr system */
void xattr_init(xattr_system_t *xs);

/* Set extended attribute. Creates or updates.
 * Returns 0 on success, -1 on error.
 */
int xattr_set(xattr_system_t *xs, int inode, const char *name,
              const void *value, size_t size);

/* Get extended attribute value.
 * Returns size of value, -1 if not found.
 */
ssize_t xattr_get(xattr_system_t *xs, int inode, const char *name,
                  void *value, size_t size);

/* Remove extended attribute.
 * Returns 0 on success, -1 if not found.
 */
int xattr_remove(xattr_system_t *xs, int inode, const char *name);

/* List all attribute names for a file.
 * Returns total length needed, fills buffer with null-separated names.
 */
ssize_t xattr_list(xattr_system_t *xs, int inode, char *list, size_t size);

/* Get count of attributes on file */
int xattr_count(xattr_system_t *xs, int inode);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <sys/types.h>

#define MAX_XATTR_NAME 256
#define MAX_XATTR_VALUE 4096
#define MAX_XATTRS 64
#define MAX_FILES 100

typedef struct {
    char name[MAX_XATTR_NAME];
    uint8_t value[MAX_XATTR_VALUE];
    size_t value_len;
    bool in_use;
} xattr_entry_t;

typedef struct {
    int inode;
    xattr_entry_t attrs[MAX_XATTRS];
    int count;
} file_xattrs_t;

typedef struct {
    file_xattrs_t files[MAX_FILES];
    int file_count;
} xattr_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    xattr_system_t xs;
    char buf[256];

    /* Test 1: Set and get xattr */
    xattr_init(&xs);
    int ret = xattr_set(&xs, 100, "user.comment", "test value", 10);
    ssize_t len = xattr_get(&xs, 100, "user.comment", buf, sizeof(buf));
    if (ret == 0 && len == 10 && memcmp(buf, "test value", 10) == 0) {
        printf("Test 1 (set/get xattr): PASS\n");
        passed++;
    } else {
        printf("Test 1 (set/get xattr): FAIL\n");
    }

    /* Test 2: Update existing xattr */
    xattr_set(&xs, 100, "user.comment", "new value", 9);
    len = xattr_get(&xs, 100, "user.comment", buf, sizeof(buf));
    if (len == 9 && memcmp(buf, "new value", 9) == 0) {
        printf("Test 2 (update xattr): PASS\n");
        passed++;
    } else {
        printf("Test 2 (update xattr): FAIL\n");
    }

    /* Test 3: Multiple xattrs */
    xattr_set(&xs, 100, "user.author", "john", 4);
    xattr_set(&xs, 100, "user.date", "2024-01-01", 10);
    if (xattr_count(&xs, 100) == 3) {
        printf("Test 3 (multiple xattrs): PASS\n");
        passed++;
    } else {
        printf("Test 3 (multiple xattrs): FAIL (count=%d)\n", xattr_count(&xs, 100));
    }

    /* Test 4: Remove xattr */
    ret = xattr_remove(&xs, 100, "user.author");
    len = xattr_get(&xs, 100, "user.author", buf, sizeof(buf));
    if (ret == 0 && len == -1 && xattr_count(&xs, 100) == 2) {
        printf("Test 4 (remove xattr): PASS\n");
        passed++;
    } else {
        printf("Test 4 (remove xattr): FAIL\n");
    }

    /* Test 5: List xattrs */
    char list_buf[1024];
    ssize_t list_len = xattr_list(&xs, 100, list_buf, sizeof(list_buf));
    if (list_len > 0) {
        printf("Test 5 (list xattrs): PASS\n");
        passed++;
    } else {
        printf("Test 5 (list xattrs): FAIL\n");
    }

    /* Test 6: Non-existent xattr */
    len = xattr_get(&xs, 100, "user.nonexistent", buf, sizeof(buf));
    if (len == -1) {
        printf("Test 6 (non-existent): PASS\n");
        passed++;
    } else {
        printf("Test 6 (non-existent): FAIL\n");
    }

    /* Test 7: Different files */
    xattr_set(&xs, 200, "user.type", "image", 5);
    len = xattr_get(&xs, 200, "user.type", buf, sizeof(buf));
    ssize_t other = xattr_get(&xs, 100, "user.type", buf, sizeof(buf));
    if (len == 5 && other == -1) {
        printf("Test 7 (different files): PASS\n");
        passed++;
    } else {
        printf("Test 7 (different files): FAIL\n");
    }

    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Question 3: File Hole Detection
q03 = r'''# New Feature Development Question 3: Sparse File Hole Detection
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** File System API, Sparse Files, SEEK_HOLE/SEEK_DATA
**Language:** C

**Task:**
Implement sparse file support with hole detection, similar to lseek with
SEEK_HOLE and SEEK_DATA functionality.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>
#include <sys/types.h>

#define BLOCK_SIZE 4096
#define MAX_BLOCKS 1024

typedef struct {
    bool allocated[MAX_BLOCKS];  /* false = hole, true = data */
    size_t file_size;
} sparse_file_t;

/* Initialize sparse file with size (all holes initially) */
void sparse_init(sparse_file_t *sf, size_t size);

/* Write data at offset, allocates blocks as needed */
int sparse_write(sparse_file_t *sf, off_t offset, size_t len);

/* Punch hole in file (deallocate blocks) */
int sparse_punch_hole(sparse_file_t *sf, off_t offset, size_t len);

/* Seek to next data region at or after offset.
 * Returns offset of data, or file_size if no data found.
 */
off_t sparse_seek_data(sparse_file_t *sf, off_t offset);

/* Seek to next hole at or after offset.
 * Returns offset of hole, or file_size if no hole found.
 */
off_t sparse_seek_hole(sparse_file_t *sf, off_t offset);

/* Check if offset is in a hole */
bool sparse_is_hole(sparse_file_t *sf, off_t offset);

/* Get actual allocated size (non-hole bytes) */
size_t sparse_allocated_size(sparse_file_t *sf);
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
#define MAX_BLOCKS 1024

typedef struct {
    bool allocated[MAX_BLOCKS];
    size_t file_size;
} sparse_file_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    sparse_file_t sf;

    /* Test 1: Initial file is all holes */
    sparse_init(&sf, 10 * BLOCK_SIZE);
    if (sparse_is_hole(&sf, 0) && sparse_allocated_size(&sf) == 0) {
        printf("Test 1 (initial holes): PASS\n");
        passed++;
    } else {
        printf("Test 1 (initial holes): FAIL\n");
    }

    /* Test 2: Write creates data region */
    sparse_write(&sf, 0, BLOCK_SIZE);  /* Write first block */
    if (!sparse_is_hole(&sf, 0) && sparse_is_hole(&sf, BLOCK_SIZE)) {
        printf("Test 2 (write data): PASS\n");
        passed++;
    } else {
        printf("Test 2 (write data): FAIL\n");
    }

    /* Test 3: Seek data */
    sparse_write(&sf, 5 * BLOCK_SIZE, BLOCK_SIZE);  /* Write block 5 */
    off_t data_pos = sparse_seek_data(&sf, 2 * BLOCK_SIZE);
    if (data_pos == 5 * BLOCK_SIZE) {
        printf("Test 3 (seek data): PASS\n");
        passed++;
    } else {
        printf("Test 3 (seek data): FAIL (pos=%ld)\n", (long)data_pos);
    }

    /* Test 4: Seek hole */
    off_t hole_pos = sparse_seek_hole(&sf, 0);
    if (hole_pos == BLOCK_SIZE) {  /* Hole starts after first block */
        printf("Test 4 (seek hole): PASS\n");
        passed++;
    } else {
        printf("Test 4 (seek hole): FAIL (pos=%ld)\n", (long)hole_pos);
    }

    /* Test 5: Punch hole */
    sparse_punch_hole(&sf, 0, BLOCK_SIZE);  /* Deallocate first block */
    if (sparse_is_hole(&sf, 0)) {
        printf("Test 5 (punch hole): PASS\n");
        passed++;
    } else {
        printf("Test 5 (punch hole): FAIL\n");
    }

    /* Test 6: Allocated size */
    size_t alloc = sparse_allocated_size(&sf);
    if (alloc == BLOCK_SIZE) {  /* Only block 5 allocated now */
        printf("Test 6 (allocated size): PASS\n");
        passed++;
    } else {
        printf("Test 6 (allocated size): FAIL (size=%zu)\n", alloc);
    }

    /* Test 7: Seek data at end of file */
    data_pos = sparse_seek_data(&sf, 8 * BLOCK_SIZE);
    if (data_pos == sf.file_size) {
        printf("Test 7 (seek data past end): PASS\n");
        passed++;
    } else {
        printf("Test 7 (seek data past end): FAIL\n");
    }

    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Question 4: File Lease Support
q04 = r'''# New Feature Development Question 4: File Lease Support
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** File System API, File Leases, Delegation
**Language:** C

**Task:**
Implement file lease support that allows processes to request exclusive or
read leases on files, with break notifications when conflicts arise.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_LEASES 256
#define LEASE_NONE   0
#define LEASE_READ   1
#define LEASE_WRITE  2

typedef struct {
    int inode;
    int holder_pid;
    int lease_type;
    bool breaking;      /* Lease break in progress */
    int break_to;       /* Type to break to (for read downgrade) */
} lease_entry_t;

typedef struct {
    lease_entry_t leases[MAX_LEASES];
    int count;
} lease_system_t;

/* Initialize lease system */
void lease_init(lease_system_t *ls);

/* Request lease on file.
 * Returns 0 if granted, -1 if conflict (would block).
 */
int lease_request(lease_system_t *ls, int inode, int pid, int lease_type);

/* Release lease on file.
 * Returns 0 on success, -1 if no lease held.
 */
int lease_release(lease_system_t *ls, int inode, int pid);

/* Check if access would conflict with existing lease.
 * Returns holder_pid if conflict, 0 if no conflict.
 */
int lease_check_conflict(lease_system_t *ls, int inode, int access_type);

/* Initiate lease break for conflicting access.
 * Returns 0 if break initiated, -1 if no lease to break.
 */
int lease_break(lease_system_t *ls, int inode, int break_to);

/* Complete lease break (holder acknowledges).
 * Returns 0 on success.
 */
int lease_break_complete(lease_system_t *ls, int inode, int pid);

/* Get current lease type on file, or LEASE_NONE */
int lease_get_type(lease_system_t *ls, int inode, int pid);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_LEASES 256
#define LEASE_NONE   0
#define LEASE_READ   1
#define LEASE_WRITE  2

typedef struct {
    int inode;
    int holder_pid;
    int lease_type;
    bool breaking;
    int break_to;
} lease_entry_t;

typedef struct {
    lease_entry_t leases[MAX_LEASES];
    int count;
} lease_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    lease_system_t ls;

    /* Test 1: Request write lease */
    lease_init(&ls);
    int ret = lease_request(&ls, 100, 1, LEASE_WRITE);
    if (ret == 0 && lease_get_type(&ls, 100, 1) == LEASE_WRITE) {
        printf("Test 1 (write lease): PASS\n");
        passed++;
    } else {
        printf("Test 1 (write lease): FAIL\n");
    }

    /* Test 2: Conflict detection */
    int conflict = lease_check_conflict(&ls, 100, LEASE_WRITE);
    if (conflict == 1) {  /* pid 1 holds conflicting lease */
        printf("Test 2 (conflict detect): PASS\n");
        passed++;
    } else {
        printf("Test 2 (conflict detect): FAIL\n");
    }

    /* Test 3: Second process blocked */
    ret = lease_request(&ls, 100, 2, LEASE_WRITE);
    if (ret == -1) {
        printf("Test 3 (blocked): PASS\n");
        passed++;
    } else {
        printf("Test 3 (blocked): FAIL\n");
    }

    /* Test 4: Release and re-grant */
    lease_release(&ls, 100, 1);
    ret = lease_request(&ls, 100, 2, LEASE_WRITE);
    if (ret == 0) {
        printf("Test 4 (release/re-grant): PASS\n");
        passed++;
    } else {
        printf("Test 4 (release/re-grant): FAIL\n");
    }

    /* Test 5: Multiple read leases allowed */
    lease_release(&ls, 100, 2);
    lease_request(&ls, 100, 1, LEASE_READ);
    ret = lease_request(&ls, 100, 2, LEASE_READ);
    if (ret == 0) {
        printf("Test 5 (multiple reads): PASS\n");
        passed++;
    } else {
        printf("Test 5 (multiple reads): FAIL\n");
    }

    /* Test 6: Write conflicts with read */
    ret = lease_request(&ls, 100, 3, LEASE_WRITE);
    if (ret == -1) {
        printf("Test 6 (write vs read): PASS\n");
        passed++;
    } else {
        printf("Test 6 (write vs read): FAIL\n");
    }

    /* Test 7: Lease break mechanism */
    lease_init(&ls);
    lease_request(&ls, 100, 1, LEASE_WRITE);
    ret = lease_break(&ls, 100, LEASE_READ);
    if (ret == 0) {
        printf("Test 7 (lease break): PASS\n");
        passed++;
    } else {
        printf("Test 7 (lease break): FAIL\n");
    }

    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Question 5: Access Control Lists (ACL)
q05 = r'''# New Feature Development Question 5: Access Control Lists
**Type:** FUNCTIONAL_TEST
**Difficulty:** Hard
**Topics:** File System API, ACL, Fine-grained Permissions
**Language:** C

**Task:**
Implement POSIX-style Access Control Lists for fine-grained file permissions.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_ACL_ENTRIES 32
#define ACL_USER_OBJ   0x01  /* Owner permissions */
#define ACL_USER       0x02  /* Named user */
#define ACL_GROUP_OBJ  0x04  /* Owning group */
#define ACL_GROUP      0x08  /* Named group */
#define ACL_MASK       0x10  /* Maximum group/named permissions */
#define ACL_OTHER      0x20  /* Other permissions */

#define ACL_READ   4
#define ACL_WRITE  2
#define ACL_EXEC   1

typedef struct {
    int tag;            /* ACL_USER, ACL_GROUP, etc. */
    int qualifier;      /* uid or gid (0 for OBJ types) */
    int permissions;    /* rwx bits */
} acl_entry_t;

typedef struct {
    acl_entry_t entries[MAX_ACL_ENTRIES];
    int count;
} acl_t;

/* Initialize ACL from base mode (owner/group/other) */
void acl_init_from_mode(acl_t *acl, int mode, int owner_uid, int owner_gid);

/* Add or update ACL entry */
int acl_set_entry(acl_t *acl, int tag, int qualifier, int permissions);

/* Remove ACL entry */
int acl_remove_entry(acl_t *acl, int tag, int qualifier);

/* Check if user has requested access.
 * user_uid: user's uid
 * user_gid: user's primary gid
 * groups: supplementary groups
 * ngroups: number of supplementary groups
 * Returns 0 if access granted, -1 if denied.
 */
int acl_check_access(acl_t *acl, int owner_uid, int owner_gid,
                     int user_uid, int user_gid,
                     int *groups, int ngroups,
                     int access_mode);

/* Calculate effective permissions after applying mask */
int acl_get_effective(acl_t *acl, int tag, int qualifier);

/* Convert ACL to mode bits (for compatibility) */
int acl_to_mode(acl_t *acl);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define MAX_ACL_ENTRIES 32
#define ACL_USER_OBJ   0x01
#define ACL_USER       0x02
#define ACL_GROUP_OBJ  0x04
#define ACL_GROUP      0x08
#define ACL_MASK       0x10
#define ACL_OTHER      0x20

#define ACL_READ   4
#define ACL_WRITE  2
#define ACL_EXEC   1

typedef struct {
    int tag;
    int qualifier;
    int permissions;
} acl_entry_t;

typedef struct {
    acl_entry_t entries[MAX_ACL_ENTRIES];
    int count;
} acl_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    acl_t acl;

    /* Test 1: Initialize from mode 0755 */
    acl_init_from_mode(&acl, 0755, 1000, 100);
    int mode = acl_to_mode(&acl);
    if (mode == 0755) {
        printf("Test 1 (init from mode): PASS\n");
        passed++;
    } else {
        printf("Test 1 (init from mode): FAIL (mode=%o)\n", mode);
    }

    /* Test 2: Owner has full access */
    int ret = acl_check_access(&acl, 1000, 100, 1000, 100, NULL, 0, ACL_READ | ACL_WRITE | ACL_EXEC);
    if (ret == 0) {
        printf("Test 2 (owner access): PASS\n");
        passed++;
    } else {
        printf("Test 2 (owner access): FAIL\n");
    }

    /* Test 3: Named user entry */
    acl_set_entry(&acl, ACL_USER, 2000, ACL_READ | ACL_WRITE);  /* User 2000 gets rw */
    ret = acl_check_access(&acl, 1000, 100, 2000, 200, NULL, 0, ACL_READ | ACL_WRITE);
    if (ret == 0) {
        printf("Test 3 (named user): PASS\n");
        passed++;
    } else {
        printf("Test 3 (named user): FAIL\n");
    }

    /* Test 4: Named user denied exec */
    ret = acl_check_access(&acl, 1000, 100, 2000, 200, NULL, 0, ACL_EXEC);
    if (ret == -1) {
        printf("Test 4 (named user no exec): PASS\n");
        passed++;
    } else {
        printf("Test 4 (named user no exec): FAIL\n");
    }

    /* Test 5: Mask limits effective permissions */
    acl_set_entry(&acl, ACL_MASK, 0, ACL_READ);  /* Mask = r-- */
    int eff = acl_get_effective(&acl, ACL_USER, 2000);
    if (eff == ACL_READ) {  /* rw & r = r */
        printf("Test 5 (mask effective): PASS\n");
        passed++;
    } else {
        printf("Test 5 (mask effective): FAIL (eff=%d)\n", eff);
    }

    /* Test 6: Named group access */
    acl_set_entry(&acl, ACL_MASK, 0, ACL_READ | ACL_WRITE | ACL_EXEC);  /* Reset mask */
    acl_set_entry(&acl, ACL_GROUP, 300, ACL_READ | ACL_EXEC);
    int groups[] = {300};
    ret = acl_check_access(&acl, 1000, 100, 3000, 400, groups, 1, ACL_READ);
    if (ret == 0) {
        printf("Test 6 (named group): PASS\n");
        passed++;
    } else {
        printf("Test 6 (named group): FAIL\n");
    }

    /* Test 7: Remove entry */
    acl_remove_entry(&acl, ACL_USER, 2000);
    ret = acl_check_access(&acl, 1000, 100, 2000, 200, NULL, 0, ACL_READ);
    /* Should now fall through to other permissions */
    if (ret == 0) {  /* 0755 other = r-x */
        printf("Test 7 (remove entry): PASS\n");
        passed++;
    } else {
        printf("Test 7 (remove entry): FAIL\n");
    }

    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Question 6: Quota Management
q06 = r'''# New Feature Development Question 6: Disk Quota Management
**Type:** FUNCTIONAL_TEST
**Difficulty:** Medium
**Topics:** File System API, Quotas, Resource Management
**Language:** C

**Task:**
Implement disk quota management for users and groups.

**Required Implementation:**
```c
#include <stdint.h>
#include <stdbool.h>

#define MAX_QUOTAS 256
#define QUOTA_USER  1
#define QUOTA_GROUP 2

typedef struct {
    int type;           /* QUOTA_USER or QUOTA_GROUP */
    int id;             /* uid or gid */
    uint64_t block_soft;    /* Soft limit (blocks) */
    uint64_t block_hard;    /* Hard limit (blocks) */
    uint64_t inode_soft;    /* Soft limit (inodes) */
    uint64_t inode_hard;    /* Hard limit (inodes) */
    uint64_t blocks_used;   /* Current block usage */
    uint64_t inodes_used;   /* Current inode usage */
    time_t block_grace;     /* Time limit expires */
    time_t inode_grace;     /* Time limit expires */
    bool in_use;
} quota_entry_t;

typedef struct {
    quota_entry_t quotas[MAX_QUOTAS];
    int count;
    time_t grace_period;    /* Default grace period (seconds) */
} quota_system_t;

/* Initialize quota system */
void quota_init(quota_system_t *qs, time_t grace_period);

/* Set quota limits. Returns 0 on success. */
int quota_set_limits(quota_system_t *qs, int type, int id,
                     uint64_t block_soft, uint64_t block_hard,
                     uint64_t inode_soft, uint64_t inode_hard);

/* Check if allocation allowed.
 * Returns 0 if OK, -1 if would exceed hard limit.
 */
int quota_check_alloc(quota_system_t *qs, int uid, int gid,
                      uint64_t blocks, uint64_t inodes);

/* Record allocation (after successful write) */
void quota_record_alloc(quota_system_t *qs, int uid, int gid,
                        uint64_t blocks, uint64_t inodes);

/* Record deallocation (after delete) */
void quota_record_free(quota_system_t *qs, int uid, int gid,
                       uint64_t blocks, uint64_t inodes);

/* Check if over soft limit */
bool quota_over_soft(quota_system_t *qs, int type, int id);

/* Get current usage */
void quota_get_usage(quota_system_t *qs, int type, int id,
                     uint64_t *blocks, uint64_t *inodes);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define MAX_QUOTAS 256
#define QUOTA_USER  1
#define QUOTA_GROUP 2

typedef struct {
    int type;
    int id;
    uint64_t block_soft;
    uint64_t block_hard;
    uint64_t inode_soft;
    uint64_t inode_hard;
    uint64_t blocks_used;
    uint64_t inodes_used;
    time_t block_grace;
    time_t inode_grace;
    bool in_use;
} quota_entry_t;

typedef struct {
    quota_entry_t quotas[MAX_QUOTAS];
    int count;
    time_t grace_period;
} quota_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    quota_system_t qs;
    uint64_t blocks, inodes;

    /* Test 1: Set quotas */
    quota_init(&qs, 604800);  /* 1 week grace */
    int ret = quota_set_limits(&qs, QUOTA_USER, 1000, 1000, 2000, 100, 200);
    if (ret == 0) {
        printf("Test 1 (set quotas): PASS\n");
        passed++;
    } else {
        printf("Test 1 (set quotas): FAIL\n");
    }

    /* Test 2: Allocation within limits */
    ret = quota_check_alloc(&qs, 1000, 100, 500, 50);
    if (ret == 0) {
        printf("Test 2 (within limits): PASS\n");
        passed++;
    } else {
        printf("Test 2 (within limits): FAIL\n");
    }

    /* Test 3: Record and check usage */
    quota_record_alloc(&qs, 1000, 100, 500, 50);
    quota_get_usage(&qs, QUOTA_USER, 1000, &blocks, &inodes);
    if (blocks == 500 && inodes == 50) {
        printf("Test 3 (usage tracking): PASS\n");
        passed++;
    } else {
        printf("Test 3 (usage tracking): FAIL\n");
    }

    /* Test 4: Hard limit enforcement */
    ret = quota_check_alloc(&qs, 1000, 100, 2000, 10);  /* Would exceed hard */
    if (ret == -1) {
        printf("Test 4 (hard limit): PASS\n");
        passed++;
    } else {
        printf("Test 4 (hard limit): FAIL\n");
    }

    /* Test 5: Soft limit warning */
    quota_record_alloc(&qs, 1000, 100, 600, 60);  /* Now at 1100 blocks */
    if (quota_over_soft(&qs, QUOTA_USER, 1000)) {
        printf("Test 5 (soft limit): PASS\n");
        passed++;
    } else {
        printf("Test 5 (soft limit): FAIL\n");
    }

    /* Test 6: Free space */
    quota_record_free(&qs, 1000, 100, 400, 40);
    quota_get_usage(&qs, QUOTA_USER, 1000, &blocks, &inodes);
    if (blocks == 700 && inodes == 70) {
        printf("Test 6 (free space): PASS\n");
        passed++;
    } else {
        printf("Test 6 (free space): FAIL (blocks=%lu)\n", (unsigned long)blocks);
    }

    /* Test 7: Group quotas */
    quota_set_limits(&qs, QUOTA_GROUP, 100, 5000, 10000, 500, 1000);
    ret = quota_check_alloc(&qs, 2000, 100, 100, 10);
    if (ret == 0) {
        printf("Test 7 (group quota): PASS\n");
        passed++;
    } else {
        printf("Test 7 (group quota): FAIL\n");
    }

    printf("Score: %d/7\n", passed);
    return passed == 7 ? 0 : 1;
}
```

**Evaluation Script:**
```python
def evaluate(submission_code: str) -> dict:
    result = compile_and_run_c(submission_code, test_harness)
    return {"score": result.passed / 7, "passed": result.passed, "total": 7}
```

**Scoring:**
- Each test case: 1 point
- Total: 7 points
- Pass threshold: 7/7 (100%)
'''

# Write all questions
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

print("Done creating new_feature_development questions 1-6")
