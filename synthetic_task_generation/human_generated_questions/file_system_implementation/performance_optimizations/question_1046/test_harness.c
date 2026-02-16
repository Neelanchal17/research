#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

/* Simulated device with variable latency */
static int poll_count = 0;
static int device_ready_after = 1000;
static volatile uint32_t sim_status = STATUS_BUSY;
static volatile uint32_t sim_data = 0x12345678;

struct device sim_dev = {&sim_status, &sim_data};

void reset_simulation(int ready_after) {
    device_ready_after = ready_after;
    poll_count = 0;
    sim_status = STATUS_BUSY;
}

/* Called by student code to check status */
uint32_t check_status(struct device *dev) {
    poll_count++;
    if (poll_count >= device_ready_after) {
        sim_status = STATUS_READY;
    }
    return sim_status;
}

/* Student's optimized implementation */
__STUDENT_CODE__

int main() {
    char buf[64];

    /* Test 1: Measure CPU efficiency (fewer polls = less CPU) */
    reset_simulation(10000);

    device_read_optimized(&sim_dev, buf, sizeof(buf));

    printf("Polls performed: %d (target: <1000 for 10%% CPU)\n", poll_count);
    printf("Test CPU efficiency: %s\n", poll_count < 1000 ? "PASS" : "FAIL");

    /* Test 2: Verify functionality */
    reset_simulation(100);
    int ret = device_read_optimized(&sim_dev, buf, sizeof(buf));
    printf("Test functionality: %s\n", ret == 0 ? "PASS" : "FAIL");

    return (poll_count < 1000 && ret == 0) ? 0 : 1;
}