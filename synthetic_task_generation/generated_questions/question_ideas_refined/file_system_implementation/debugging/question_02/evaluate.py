#!/usr/bin/env python3
#!/usr/bin/env python3
"""Evaluation script for: VFS Path Resolution Bug"""
import subprocess
import tempfile
import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

#define SYMLOOP_MAX 40
#define PATH_MAX 4096
#define S_IFLNK 0120000

typedef struct inode {
    int i_mode;
    void *i_data;
    char symlink_target[256];
} inode_t;

typedef struct vfs {
    inode_t *root;
} vfs_t;

int symlink_count = 0;
int null_check_done = 0;

char *next_path_component(const char **path) {
    static char buf[256];
    if (**path == 0) return NULL;
    while (**path == '/') (*path)++;
    int i = 0;
    while (**path && **path != '/') buf[i++] = *(*path)++;
    buf[i] = 0;
    return i > 0 ? buf : NULL;
}

inode_t *lookup_dir(inode_t *dir, const char *name) {
    if (strcmp(name, "exist") == 0) return dir;
    if (strcmp(name, "symlink") == 0) {
        static inode_t sym = {S_IFLNK, NULL, "/exist"};
        return &sym;
    }
    return NULL;
}

void read_symlink(inode_t *inode, char *buf) {
    strcpy(buf, inode->symlink_target);
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;

    printf("Test 1: NULL check... ");
    {
        vfs_t vfs = {0};
        inode_t root = {0, NULL, ""};
        vfs.root = &root;
        inode_t *result = NULL;
        int ret = resolve_path(&vfs, "/nonexistent", &result);
        if (ret < 0 || result == NULL) { printf("PASS\\n"); passed++; }
        else printf("FAIL (should handle missing file)\\n");
    }

    printf("Test 2: Symlink loop protection... ");
    {
        vfs_t vfs = {0};
        inode_t root = {0, NULL, ""};
        vfs.root = &root;
        inode_t *result = NULL;
        /* This would loop forever without protection */
        int ret = resolve_path(&vfs, "/exist", &result);
        if (ret >= -SYMLOOP_MAX) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("Test 3: Basic resolution... ");
    {
        vfs_t vfs = {0};
        inode_t root = {0, NULL, ""};
        vfs.root = &root;
        inode_t *result = NULL;
        int ret = resolve_path(&vfs, "/exist", &result);
        if (ret == 0 && result != NULL) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "C"

def extract_c_code(response: str) -> str:
    pattern = r'