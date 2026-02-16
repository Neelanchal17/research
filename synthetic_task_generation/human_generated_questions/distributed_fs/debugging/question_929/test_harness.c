#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>

/* Simulate the global kernel timer ticks */
unsigned long volatile jiffies = 1000;

/* 
 * Linux Kernel Time Macros (Simplified for user space)
 * time_after(a, b) returns true if time 'a' is after time 'b'.
 */
#define time_after(a,b)     ((long)((b) - (a)) < 0)
#define time_before(a,b)    time_after(b,a)

/* Mock Inode structures */
struct inode {
    unsigned long i_ino;
};

struct nfs_inode {
    unsigned long read_cache_jiffies;
    unsigned long attrtimeo;
};

/* Mock helper to convert VFS inode to NFS inode */
#define NFS_I(inode) ((struct nfs_inode *)(inode))

/* Student implementation inserted here */
__STUDENT_CODE__

int main(void) {
    struct nfs_inode my_nfs_inode;
    struct inode *inode = (struct inode *)&my_nfs_inode;
    int passed = 0;
    int total = 2;

    printf("--- Starting NFS Cache Validation Tests ---\n");

    printf("Test 1: Cache is FRESH (Expires in future)... ");
    jiffies = 1000;
    my_nfs_inode.read_cache_jiffies = 1000; 
    my_nfs_inode.attrtimeo = 50;
    
    /* We expect return 1 (Valid) because 1000 < 1050 */
    if (nfs_check_cache_validity(inode) == 1) {
        printf("PASS\n");
        passed++;
    } else {
        printf("FAIL (Expected 1, got 0)\n");
    }

    printf("Test 2: Cache is STALE (Expired in past)...   ");
    jiffies = 2000;
    my_nfs_inode.read_cache_jiffies = 1000; 
    my_nfs_inode.attrtimeo = 50;
    
    /* We expect return 0 (Invalid) because 2000 > 1050 */
    if (nfs_check_cache_validity(inode) == 0) {
        printf("PASS\n");
        passed++;
    } else {
        printf("FAIL (Expected 0, got 1)\n");
    }

    printf("-------------------------------------------\n");
    printf("Score: %d/%d\n", passed, total);

    return 0;
}
