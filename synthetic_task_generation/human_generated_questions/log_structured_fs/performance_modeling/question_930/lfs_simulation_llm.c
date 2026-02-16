/*
 * Log-Structured File System Simulation - Implementation
 * 
 * This file contains the implementation of three LFS designs:
 * 1. LFS WITHOUT inode map - suffers from wandering updates
 * 2. LFS WITH inode map - solves inode wandering updates
 * 3. LFS WITH inode map AND node map - solves both wandering updates
 */

#include "lfs_simulation_llm.h"

/* ============================================================
 * LFS WITHOUT INODE MAP - Implementation
 * ============================================================ */

void lfs_nomap_init(LFSNoMap *fs, int dir_depth) {
    memset(fs, 0, sizeof(LFSNoMap));
    fs->log_head = 0;
    for (int i = 0; i < MAX_INODES; i++) {
        fs->inode_locations[i] = -1;
        fs->inodes[i].dir_depth = dir_depth;
    }
}

/*
 * Write a data block in LFS without inode map.
 * This demonstrates the wandering update problem:
 * - Write data block
 * - Must update inode (write new inode block)
 * - Must update each directory in path to root (wandering)
 *   The number of directory updates depends on file's directory depth
 */
void lfs_nomap_write_block(LFSNoMap *fs, int inode_num, int block_offset, 
                           char *data) {
    int dir_depth = fs->inodes[inode_num].dir_depth;
    
    // Write the data block to log 
    int data_block_addr = fs->log_head++;
    
    // Determine if we need indirect blocks based on offset 
    int needs_indirect = (block_offset >= MAX_DIRECT_BLOCKS);
    
    if (needs_indirect) {
        
        // Write new indirect block
        int indirect_addr = fs->log_head++;
        
        // Write new inode (contains pointer to indirect block) 
        fs->inodes[inode_num].indirect = indirect_addr;
        int inode_addr = fs->log_head++;
        fs->inode_locations[inode_num] = inode_addr;
        
        // Wandering updates through directory hierarchy
        for (int d = 0; d < dir_depth; d++) {
            fs->log_head++;
        }
        
    } else {
        // Write new inode block (points to new data location)
        fs->inodes[inode_num].direct[block_offset] = data_block_addr;
        int inode_addr = fs->log_head++;
        fs->inode_locations[inode_num] = inode_addr;
        
        // Wandering updates through directory hierarchy
        for (int d = 0; d < dir_depth; d++) {
            fs->log_head++;
        }
    }
}

/* ============================================================
 * LFS WITH INODE MAP - Implementation
 * ============================================================ */

void lfs_withmap_init(LFSWithMap *fs, int dir_depth) {
    memset(fs, 0, sizeof(LFSWithMap));
    fs->log_head = 0;
    for (int i = 0; i < MAX_INODES; i++) {
        fs->inode_map[i] = -1;
        // Assign same random directory depth for fair comparison 
        fs->inodes[i].dir_depth = dir_depth;
    }
}

/*
 * Write a data block in LFS with inode map.
 * - Write data block
 * - Write updated inode 
 * - Update imap entry IN MEMORY (no disk write needed)
 */
void lfs_withmap_write_block(LFSWithMap *fs, int inode_num, int block_offset,
                             char *data) {
    // Write the data block to log
    int data_block_addr = fs->log_head++;
    
    // Determine if we need indirect blocks based on offset
    int needs_indirect = (block_offset >= MAX_DIRECT_BLOCKS);
    
    if (needs_indirect) {
        
        // Write new indirect block
        int indirect_addr = fs->log_head++;
        fs->inodes[inode_num].indirect = indirect_addr;
        
        // Write new inode to log 
        int inode_addr = fs->log_head++;
        
        // Update inode map
        fs->inode_map[inode_num] = inode_addr;
    } else {
        
        // Update inode and write to log
        fs->inodes[inode_num].direct[block_offset] = data_block_addr;
        int inode_addr = fs->log_head++;
        
        // Update inode map IN MEMORY 
        fs->inode_map[inode_num] = inode_addr;
    }
}

/* ============================================================
 * LFS WITH INODE MAP AND NODE MAP - Implementation
 * ============================================================ */

void lfs_withnodemap_init(LFSWithNodeMap *fs, int dir_depth) {
    memset(fs, 0, sizeof(LFSWithNodeMap));
    fs->log_head = 0;
    for (int i = 0; i < MAX_INODES; i++) {
        fs->inodes[i].dir_depth = dir_depth;
    }
    for (int i = 0; i < (MAX_INODES * MAX_DATA_BLOCKS_PER_FILE); i++) {
        fs->inode_map[i] = -1;
    }
}

//Simulates reading a specific block (doesn't return real data)
char* read_block(int block_id) {
    static char ret_block[BLOCK_SIZE];
    return ret_block;
}


/*
 * Write a data block in LFS with inode map AND node map.
 * 
 * - Write data block to log
 * - Update node map entry IN MEMORY (no disk write needed)
 */
void lfs_withnodemap_write_block(LFSWithNodeMap *fs, int inode_num, int block_offset,
                                  char *data) {
    // Write the data block to log 
    int data_block_addr = fs->log_head++;

    // Determine if we need indirect blocks based on offset
    int needs_indirect = (block_offset >= MAX_DIRECT_BLOCKS);

    if (needs_indirect) {
        //Simulate grabbing the data block number from the indirect block 
        char* indirect_block = read_block(fs->node_map[fs->inodes[inode_num].indirect]);
        fs->node_map[indirect_block[block_offset-MAX_DIRECT_BLOCKS]] = data_block_addr;
    } else {
        fs->node_map[fs->inodes[inode_num].direct[block_offset]] = data_block_addr;
    }
}
