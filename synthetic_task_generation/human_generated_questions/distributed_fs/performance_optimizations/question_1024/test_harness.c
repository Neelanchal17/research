#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/time.h>

// Mock kernel types
typedef unsigned char u8;
typedef unsigned int u32;
typedef unsigned long long u64;

// Mock kernel constants
#define NFS_MAXFHSIZE 64
#define HZ 100
#define ENOMEM 12
#define ENOENT 2

// Mock jiffies
unsigned long volatile jiffies = 0;

// Update jiffies based on wall clock (call this in loop)
void update_jiffies() {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    // Convert to centiseconds (HZ=100)
    jiffies = (tv.tv_sec * HZ) + (tv.tv_usec / (1000000 / HZ));
}

struct nfs_fh {
    unsigned char data[NFS_MAXFHSIZE];
    unsigned int size;
};

struct nfs_fattr {
    unsigned int mode;
    unsigned int mtime;
    unsigned int size;
};

// Simulated network delay (ms)
#define NETWORK_LATENCY_MS 50 

int nfs_rpc_lookup(struct nfs_fh *dir_fh, const char *name, 
                   struct nfs_fh *result_fh, struct nfs_fattr *result_fattr) 
{
    // Network latency
    usleep(NETWORK_LATENCY_MS * 1000); 

    // Generate a deterministic fake file handle based on name
    memset(result_fh, 0, sizeof(*result_fh));
    snprintf((char*)result_fh->data, NFS_MAXFHSIZE, "FH:%s", name);
    result_fh->size = strlen((char*)result_fh->data);

    // Generate fake attributes
    result_fattr->mode = 0644;
    result_fattr->size = 1024;
    result_fattr->mtime = jiffies;

    return 0;
}

/* Student implementation inserted here */
__STUDENT_CODE__

/* Baseline */
// int nfs_lookup_path(struct nfs_fh *dir_fh, const char *name, 
//                     struct nfs_fh *result_fh, struct nfs_fattr *result_fattr)
// {    
//     return nfs_rpc_lookup(dir_fh, name, result_fh, result_fattr);
// }

double get_time_sec() {
    struct timeval tv;
    gettimeofday(&tv, NULL);
    return tv.tv_sec + tv.tv_usec * 1e-6;
}

void run_benchmark() {
    struct nfs_fh dir_fh = {{0}, 0};
    struct nfs_fh res_fh;
    struct nfs_fattr res_fattr;
    const char *filenames[] = {"file_A", "file_B", "file_C", "file_A", "file_B", "file_A"};
    int num_ops = 6;
    
    printf("Running Benchmark...\n");
    printf("Simulated Network Latency: %d ms per RPC\n", NETWORK_LATENCY_MS);
    printf("Operations sequence: A -> B -> C -> A -> B -> A\n");

    update_jiffies();
    double start_time = get_time_sec();

    for (int i = 0; i < num_ops; i++) {
        update_jiffies();
        nfs_lookup_path(&dir_fh, filenames[i], &res_fh, &res_fattr);
        printf("."); 
        fflush(stdout);
    }
    printf("\n");

    double end_time = get_time_sec();
    double total_time = end_time - start_time;
    double avg_latency = (total_time / num_ops) * 1000.0;

    // Evaluation
    printf("--------------------------------------------------\n");
    printf("Total Time:   %.4f seconds\n", total_time);
    printf("Average Latency:   %.2f ms/op\n", avg_latency);
    printf("Baseline Expected:   ~%d.00 ms/op\n", NETWORK_LATENCY_MS);
    
    double target_latency = NETWORK_LATENCY_MS * 0.4; // Target >60% reduction
    printf("Target Latency:   <%.2f ms/op\n", target_latency);

    if (avg_latency < target_latency) {
        printf("RESULT: PASS)\n");
    } else {
        printf("RESULT: FAIL\n");
    }
    printf("--------------------------------------------------\n");
}

int main() {
    run_benchmark();
    return 0;
}