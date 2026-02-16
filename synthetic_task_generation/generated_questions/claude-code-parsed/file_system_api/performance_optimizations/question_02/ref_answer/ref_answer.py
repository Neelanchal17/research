#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 2: Directory Traversal Optimization

This file contains the reference implementation that passes all tests.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    """Return the reference answer as C code."""
    return """
/* Initialize stats */
void stats_init(struct index_stats *stats) {
    stats->files_indexed = 0;
    stats->dirs_indexed = 0;
    stats->stat_calls = 0;
    stats->total_entries = 0;
}

/* Index directory with optimized traversal.
 * Uses d_type to avoid stat() when possible.
 * Uses fstatat() with dirfd for efficiency.
 */
void index_directory_fast(int parent_fd, const char *name, struct index_stats *stats) {
    DIR *dir = opendir(name);
    if (!dir) return;

    int dirfd_val = openat(parent_fd, name, 0);

    struct dirent *entry;
    while ((entry = readdir(dir)) != NULL) {
        /* Skip . and .. */
        if (strcmp(entry->d_name, ".") == 0 || strcmp(entry->d_name, "..") == 0)
            continue;

        stats->total_entries++;

        if (entry->d_type == DT_REG) {
            /* Known file type - no stat needed */
            stats->files_indexed++;
        } else if (entry->d_type == DT_DIR) {
            /* Known directory type - no stat needed */
            stats->dirs_indexed++;
        } else if (entry->d_type == DT_UNKNOWN) {
            /* Unknown type - need to stat */
            struct stat st;
            if (fstatat(dirfd_val, entry->d_name, &st, 0) == 0) {
                stats->stat_calls++;
                if (S_ISREG(st.st_mode)) {
                    stats->files_indexed++;
                } else if (S_ISDIR(st.st_mode)) {
                    stats->dirs_indexed++;
                }
            }
        }
    }

    close(dirfd_val);
    closedir(dir);
}

/* Get stat call ratio (stat_calls / total_entries) */
double get_stat_ratio(struct index_stats *stats) {
    if (stats->total_entries == 0) return 0.0;
    return (double)stats->stat_calls / (double)stats->total_entries;
}
"""



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
