/*
 * Log-Structured File System Simulation - Test Harness
 * 
 * This file contains the testing, statistics printing, and main program
 * for comparing the three LFS implementations.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lfs_simulation.h"

/* ============================================================
 * STATISTICS AND PRINTING
 * ============================================================ */

void print_stats(const char *name, WriteStats *stats) {
    printf("\n=== %s ===\n", name);
    printf("Total log writes:      %lu\n", stats->log_writes);
    printf("  Data block writes:   %lu\n", stats->data_block_writes);
    printf("  Inode writes:        %lu\n", stats->inode_writes);
    printf("  Indirect writes:     %lu\n", stats->indirect_writes);
    printf("  Directory writes:    %lu\n", stats->directory_writes);
    printf("  Total logical bytes:    %lu\n", stats->data_written_logical);
    printf("  Total bytes:    %lu\n", stats->data_written_actual);
    printf("Write operation amplification:   %.2fx\n", 
           (double)stats->log_writes / stats->data_block_writes);
    printf("Write amplification:   %.2fx\n", 
           (double)stats->data_written_actual / stats->data_written_logical);
}

/* ============================================================
 * TEST FUNCTIONS
 * ============================================================ */

void run_comparison(int num_files, int blocks_per_file, int dir_depth, const char *test_name) {
    static LFSNoMap fs_nomap;
    static LFSWithMap fs_withmap;
    static LFSWithNodeMap fs_withnodemap;
    char dummy_data[BLOCK_SIZE];
    
    lfs_nomap_init(&fs_nomap, dir_depth);
    lfs_withmap_init(&fs_withmap, dir_depth);
    lfs_withnodemap_init(&fs_withnodemap, dir_depth);
    
    printf("\n");
    printf("############################################################\n");
    printf("# %s\n", test_name);
    printf("# Files: %d, Blocks per file: %d, Directory Depth: %d\n", num_files, blocks_per_file, dir_depth);
    printf("############################################################\n");
    
    /* Simulate writing blocks to all three file systems */
    for (int file = 0; file < num_files; file++) {
        for (int block = 0; block < blocks_per_file; block++) {
            
            lfs_nomap_write_block(&fs_nomap, file, block, 
                                  dummy_data);
            lfs_withmap_write_block(&fs_withmap, file, block,
                                    dummy_data);
            lfs_withnodemap_write_block(&fs_withnodemap, file, block,
                                        dummy_data);
        }
    }
    
    print_stats("LFS WITHOUT Inode Map", &fs_nomap.stats);
    print_stats("LFS WITH Inode Map", &fs_withmap.stats);
    print_stats("LFS WITH Inode Map + Node Map", &fs_withnodemap.stats);
    
    printf("\n--- Comparison ---\n");
    long diff_imap = (long)fs_nomap.stats.log_writes - (long)fs_withmap.stats.log_writes;
    long diff_nmap_vs_nomap = (long)fs_nomap.stats.log_writes - (long)fs_withnodemap.stats.log_writes;
    long diff_nmap_vs_imap = (long)fs_withmap.stats.log_writes - (long)fs_withnodemap.stats.log_writes;
    
    printf("Imap vs No-map reduction:      %.1f%% (%ld writes)\n",
           100.0 * (1.0 - (double)fs_withmap.stats.log_writes / 
                          fs_nomap.stats.log_writes),
           diff_imap);
    printf("Imap+Nmap vs No-map reduction: %.1f%% (%ld writes)\n",
           100.0 * (1.0 - (double)fs_withnodemap.stats.log_writes / 
                          fs_nomap.stats.log_writes),
           diff_nmap_vs_nomap);
    printf("Imap+Nmap vs Imap reduction:   %.1f%% (%ld writes)\n",
           100.0 * (1.0 - (double)fs_withnodemap.stats.log_writes / 
                          fs_withmap.stats.log_writes),
           diff_nmap_vs_imap);
}

int main(int argc, char *argv[]) {
    
    // Test 1: Simple direct block writes
    //run_comparison(10, 5, 2, "TEST 1: Small files with direct blocks");
    
    // Test 2: Writes using indirect blocks (deeper tree = more wandering) 
    run_comparison(1, 20, 2, "TEST 2: Files using indirect blocks");

    // Run the same tests with deeper directories
    //run_comparison(10, 5, 5, "TEST 1: Small files with direct blocks");
    //run_comparison(10, 20, 5, "TEST 2: Files using indirect blocks");
    
    return 0;
}
