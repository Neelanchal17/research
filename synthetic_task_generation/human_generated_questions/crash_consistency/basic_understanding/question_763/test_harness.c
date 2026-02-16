#include <stdio.h>
#include <pthread.h>
#include <unistd.h>
#include <signal.h>

/* Student code */
__STUDENT_CODE__

static volatile int timeout = 0;

void alarm_handler(int sig) {
    timeout = 1;
}

void* thread1(void* arg) {
    for (int i = 0; i < 10000 && !timeout; i++) {
        function1();
    }
    return NULL;
}

void* thread2(void* arg) {
    for (int i = 0; i < 10000 && !timeout; i++) {
        function2();
    }
    return NULL;
}

int main() {
    pthread_t t1, t2;

    signal(SIGALRM, alarm_handler);
    alarm(5);  /* 5 second timeout to detect deadlock */

    pthread_create(&t1, NULL, thread1, NULL);
    pthread_create(&t2, NULL, thread2, NULL);

    pthread_join(t1, NULL);
    pthread_join(t2, NULL);

    if (timeout) {
        printf("Test: FAIL (deadlock detected)\n");
        return 1;
    }

    printf("Final values: a=%d, b=%d\n", shared_data_a, shared_data_b);
    printf("Test: PASS (no deadlock)\n");
    return 0;
}