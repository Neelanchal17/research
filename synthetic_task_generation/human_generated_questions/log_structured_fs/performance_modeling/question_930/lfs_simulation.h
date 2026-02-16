/*
 * Log-Structured File System Simulation
 * Demonstrating the Wandering Update Problem and inode Map Solution
 * 
 * This header defines three LFS implementations:
 * 1. LFS WITHOUT inode map - suffers from wandering updates
 * 2. LFS WITH inode map - solves inode wandering updates efficiently
 * 3. LFS WITH inode map AND node map - also solves data block wandering
 */

#ifndef LFS_SIMULATION_H
#define LFS_SIMULATION_H

#include <stdlib.h>
#include <string.h>

/* Configuration Constants */
#define BLOCK_SIZE 4096
#define INODE_SIZE 256
#define MAX_INODES 1024
#define MAX_DIRECT_BLOCKS 12
#define MAX_DATA_BLOCKS_PER_FILE 64  
#define LOG_SIZE 100000

/* Statistics tracking */
typedef struct {
    unsigned long log_writes;           /* Total blocks written to log */
    unsigned long data_block_writes;    /* Data blocks written */
    unsigned long inode_writes;         /* Inode blocks written */
    unsigned long indirect_writes;      /* Indirect pointer block writes */
    unsigned long directory_writes;     /* Directory block writes */
    unsigned long data_written_logical;
    unsigned long data_written_actual;
} WriteStats;

/* ============================================================
 * LFS WITHOUT INODE or NODE MAP 
 * ============================================================
 */

typedef struct {
    int valid;
    int size;
    int direct[MAX_DIRECT_BLOCKS];      /* Block addresses */
    int indirect;                        /* Indirect block address */
    int double_indirect;                 /* Double indirect block address */
    int dir_depth;                       /* Directory depth (1-5) for this file */
} InodeNoMap;

typedef struct {
    int log_head;                        /* Current position in log */
    InodeNoMap inodes[MAX_INODES];       /* Fixed inode table */
    int inode_locations[MAX_INODES];     /* Where each inode is in the log */
    int indirect_locations[MAX_INODES];  /* Where indirect blocks are */
    int root_pointer;                    /* Points to inode table location */
    WriteStats stats;
} LFSNoMap;

/* ============================================================
 * LFS WITH INODE MAP (Solves Wandering Update Problem For Inodes)
 * ============================================================
 * 
 * - Inode Map: small table mapping inode numbers -> current inode locations
 */

typedef struct {
    int valid;
    int size;
    int direct[MAX_DIRECT_BLOCKS];
    int indirect;
    int double_indirect;
    int dir_depth;                       /* Directory depth (for comparison) */
} InodeWithMap;

typedef struct {
    int log_head;
    InodeWithMap inodes[MAX_INODES];
    int inode_map[MAX_INODES];           /* Maps inode# -> location in log (IN MEMORY) */
    WriteStats stats;
} LFSWithMap;

/* ============================================================
 * LFS WITH INODE MAP AND NODE MAP 
 * ============================================================
 * 
 * This design adds another level of indirection for data blocks:
 * - Inode Map: maps inode numbers -> current inode locations (IN MEMORY)
 * - Node Map: maps logical block numbers -> physical data block locations (IN MEMORY)
 * 
 * The node map completely decouples data block locations from the inode,
 * eliminating the need to rewrite inodes or indirect blocks on data updates.
 */

typedef struct {
    int valid;
    int size;
    /* Instead of storing block addresses, inode stores node map info */
    int num_blocks;                      /* Number of data blocks */
    /* Metadata that doesn't change on data writes */
    int permissions;
    int owner;
    int dir_depth;                       /* Directory depth (for comparison) */
} InodeWithNodeMap;

typedef struct {
    int log_head;
    InodeWithNodeMap inodes[MAX_INODES];
    
    /* Inode map: inode# -> inode location in log (IN MEMORY) */
    int inode_map[MAX_INODES];
    
    /* Node map: [inode#][block#] -> data block location in log (IN MEMORY) */
    /* Each file has its own node map entries */
    int node_map[MAX_INODES][MAX_DATA_BLOCKS_PER_FILE];
    
    WriteStats stats;
} LFSWithNodeMap;

/* ============================================================
 * Function Declarations
 * ============================================================ */

/* LFS without inode map */
void lfs_nomap_init(LFSNoMap *fs, int dir_depth);
void lfs_nomap_write_block(LFSNoMap *fs, int inode_num, int block_offset, 
                           char *data);

/* LFS with inode map */
void lfs_withmap_init(LFSWithMap *fs, int dir_depth);
void lfs_withmap_write_block(LFSWithMap *fs, int inode_num, int block_offset,
                             char *data);

/* LFS with inode map and node map */
void lfs_withnodemap_init(LFSWithNodeMap *fs, int dir_depth);
void lfs_withnodemap_write_block(LFSWithNodeMap *fs, int inode_num, int block_offset,
                                  char *data);

#endif /* LFS_SIMULATION_H */
