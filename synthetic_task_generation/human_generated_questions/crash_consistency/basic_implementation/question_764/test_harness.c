#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

typedef uint32_t u32;
typedef uint8_t u8;

struct Event {
    u32 eventid;
    u8 type;
    u32 value;
};


typedef struct WALog WALog;

WALog* walog_create(int capacity);
void log_destroy(WALog* wl);
bool log_write(WALog* wl, struct Event evt);
void commit_log(WALog* wl);
struct Event* recover_from_wal(WALog* wl, int *out_count);
int compact_log(WALog* wl);

/* Student code */
__STUDENT_CODE__


int main() {
    int passed = 0;
    int total_tests = 5;

  

    /* Test 1: Creation and Basic Write */
    WALog* wal = walog_create(5);
    
    struct Event e1 = {101, 1, 1000};
    struct Event e2 = {102, 1, 2000};
    
    if (wal != NULL && log_write(wal, e1) && log_write(wal, e2)) {
        printf("PASS\n");
        passed++;
    } else {
        printf("FAIL (Create returned NULL or Write failed)\n");
        return 1;
    }

    /* Test 2: Uncommitted Data Check */
 
    int count = 0;
    struct Event* events = recover_from_wal(wal, &count);
    
    if (count == 0 && events == NULL) {
        printf("PASS\n");
        passed++;
    } else {
        printf("FAIL (Recovered %d events, expected 0 before commit)\n", count);
        if (events) free(events);
    }

    /* Test 3: Commit and Verify Data */
 
    commit_log(wal); 
    
    events = recover_from_wal(wal, &count);
    
    bool t3_pass = true;
    if (count != 2) t3_pass = false;
    else if (events[0].eventid != 101 || events[1].eventid != 102) t3_pass = false;
    
    if (t3_pass) {
        printf("PASS\n");
        passed++;
    } else {
        printf("FAIL\n   Expected 2 events [101, 102].\n   Got %d events.", count);
        if (count > 0 && events) printf(" First ID: %d", events[0].eventid);
        printf("\n");
    }
    if (events) free(events); 

    /* Test 4: Capacity Limits */
  

    log_write(wal, (struct Event){103, 1, 3000});
    log_write(wal, (struct Event){104, 1, 4000});
    log_write(wal, (struct Event){105, 1, 5000});
    
 
    if (log_write(wal, (struct Event){106, 1, 6000}) == false) {
        printf("PASS\n");
        passed++;
    } else {
        printf("FAIL (Allowed writing beyond capacity)\n");
    }

    /* Test 5: Compaction */
  
    commit_log(wal); // Commit the rest before compacting
    
    int cleared = compact_log(wal);
 
    if (log_write(wal, (struct Event){201, 2, 9999}) == true) {
        printf("PASS (Cleared %d events)\n", cleared);
        passed++;
    } else {
        printf("FAIL (Log still full after compaction)\n");
    }

    /* Cleanup */
    log_destroy(wal);
    
    return passed;
}
