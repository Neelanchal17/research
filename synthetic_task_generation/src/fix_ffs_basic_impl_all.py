#!/usr/bin/env python3
"""Script to fix all FFS basic implementation questions (03-12)."""

import os

base_path = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_implementation'

# Question 03: Fragment Management
ref_03 = '''#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 3: Fragment Management"""

def get_reference_answer() -> str:
    return """
#include <string.h>

void frag_init(struct frag_allocator *fa) {
    fa->num_blocks = MAX_BLOCKS;
    fa->total_free_frags = MAX_BLOCKS * FRAGS_PER_BLOCK;
    for (int i = 0; i < MAX_BLOCKS; i++) {
        fa->blocks[i].frag_bitmap = 0;
        fa->blocks[i].free_frags = FRAGS_PER_BLOCK;
    }
}

int frag_alloc(struct frag_allocator *fa, int num_frags) {
    if (num_frags <= 0 || num_frags > FRAGS_PER_BLOCK) return -1;
    for (int b = 0; b < fa->num_blocks; b++) {
        if (fa->blocks[b].free_frags < num_frags) continue;
        for (int start = 0; start <= FRAGS_PER_BLOCK - num_frags; start++) {
            int found = 1;
            for (int j = 0; j < num_frags; j++) {
                if (fa->blocks[b].frag_bitmap & (1 << (start + j))) { found = 0; break; }
            }
            if (found) {
                for (int j = 0; j < num_frags; j++) fa->blocks[b].frag_bitmap |= (1 << (start + j));
                fa->blocks[b].free_frags -= num_frags;
                fa->total_free_frags -= num_frags;
                return b * FRAGS_PER_BLOCK + start;
            }
        }
    }
    return -1;
}

void frag_free(struct frag_allocator *fa, int frag_addr, int num_frags) {
    int block = frag_addr / FRAGS_PER_BLOCK;
    int offset = frag_addr % FRAGS_PER_BLOCK;
    if (block < 0 || block >= fa->num_blocks) return;
    for (int j = 0; j < num_frags; j++) {
        if (fa->blocks[block].frag_bitmap & (1 << (offset + j))) {
            fa->blocks[block].frag_bitmap &= ~(1 << (offset + j));
            fa->blocks[block].free_frags++;
            fa->total_free_frags++;
        }
    }
}

int frag_expand(struct frag_allocator *fa, int frag_addr, int old_count, int new_count) {
    int block = frag_addr / FRAGS_PER_BLOCK;
    int offset = frag_addr % FRAGS_PER_BLOCK;
    if (block < 0 || block >= fa->num_blocks) return -1;
    if (offset + new_count > FRAGS_PER_BLOCK) return -1;
    int can_expand = 1;
    for (int j = old_count; j < new_count; j++) {
        if (fa->blocks[block].frag_bitmap & (1 << (offset + j))) { can_expand = 0; break; }
    }
    if (can_expand) {
        for (int j = old_count; j < new_count; j++) {
            fa->blocks[block].frag_bitmap |= (1 << (offset + j));
            fa->blocks[block].free_frags--;
            fa->total_free_frags--;
        }
        return frag_addr;
    }
    frag_free(fa, frag_addr, old_count);
    return frag_alloc(fa, new_count);
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Question 04: Rotational Layout Optimization
ref_04 = '''#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 4: Rotational Layout Optimization"""

def get_reference_answer() -> str:
    return """
#include <string.h>

void track_init(struct track_allocator *ta) {
    ta->track_bitmap = 0;
    ta->next_optimal = 0;
    ta->free_count = BLOCKS_PER_TRACK;
}

int track_optimal_next(int current_block) {
    int sectors_after = (current_block * SECTORS_PER_BLOCK + SECTORS_PER_BLOCK + ROTOR_ADVANCE);
    int next_block = (sectors_after / SECTORS_PER_BLOCK) % BLOCKS_PER_TRACK;
    return next_block;
}

int track_alloc_sequential(struct track_allocator *ta) {
    if (ta->free_count <= 0) return -1;
    int start = ta->next_optimal;
    for (int i = 0; i < BLOCKS_PER_TRACK; i++) {
        int block = (start + i) % BLOCKS_PER_TRACK;
        if (!(ta->track_bitmap & (1 << block))) {
            ta->track_bitmap |= (1 << block);
            ta->free_count--;
            ta->next_optimal = track_optimal_next(block);
            return block;
        }
    }
    return -1;
}

int track_alloc_any(struct track_allocator *ta) {
    if (ta->free_count <= 0) return -1;
    for (int i = 0; i < BLOCKS_PER_TRACK; i++) {
        if (!(ta->track_bitmap & (1 << i))) {
            ta->track_bitmap |= (1 << i);
            ta->free_count--;
            return i;
        }
    }
    return -1;
}

void track_free(struct track_allocator *ta, int block) {
    if (block < 0 || block >= BLOCKS_PER_TRACK) return;
    if (ta->track_bitmap & (1 << block)) {
        ta->track_bitmap &= ~(1 << block);
        ta->free_count++;
    }
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Question 05: Summary Information
ref_05 = '''#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 5: Summary Information"""

def get_reference_answer() -> str:
    return """
#include <string.h>

void summary_init(struct ffs_summary *sum) {
    memset(sum, 0, sizeof(*sum));
    for (int i = 0; i < NUM_CG; i++) {
        sum->cg_sum[i].nbfree = BLOCKS_PER_CG;
        sum->cg_sum[i].nifree = INODES_PER_CG;
        sum->cg_sum[i].ndir = 0;
        sum->cg_sum[i].nffree = 0;
    }
    sum->total_free_blocks = BLOCKS_PER_CG * NUM_CG;
    sum->total_free_inodes = INODES_PER_CG * NUM_CG;
    sum->total_dirs = 0;
}

void summary_alloc_block(struct ffs_summary *sum, int cg) {
    if (cg < 0 || cg >= NUM_CG) return;
    if (sum->cg_sum[cg].nbfree > 0) {
        sum->cg_sum[cg].nbfree--;
        sum->total_free_blocks--;
    }
}

void summary_free_block(struct ffs_summary *sum, int cg) {
    if (cg < 0 || cg >= NUM_CG) return;
    sum->cg_sum[cg].nbfree++;
    sum->total_free_blocks++;
}

void summary_alloc_inode(struct ffs_summary *sum, int cg, bool is_dir) {
    if (cg < 0 || cg >= NUM_CG) return;
    if (sum->cg_sum[cg].nifree > 0) {
        sum->cg_sum[cg].nifree--;
        sum->total_free_inodes--;
        if (is_dir) {
            sum->cg_sum[cg].ndir++;
            sum->total_dirs++;
        }
    }
}

void summary_free_inode(struct ffs_summary *sum, int cg, bool was_dir) {
    if (cg < 0 || cg >= NUM_CG) return;
    sum->cg_sum[cg].nifree++;
    sum->total_free_inodes++;
    if (was_dir && sum->cg_sum[cg].ndir > 0) {
        sum->cg_sum[cg].ndir--;
        sum->total_dirs--;
    }
}

int summary_find_best_cg(struct ffs_summary *sum, bool for_dir) {
    int best_cg = 0;
    if (for_dir) {
        uint32_t min_dirs = sum->cg_sum[0].ndir;
        for (int i = 1; i < NUM_CG; i++) {
            if (sum->cg_sum[i].ndir < min_dirs && sum->cg_sum[i].nbfree > 0) {
                min_dirs = sum->cg_sum[i].ndir;
                best_cg = i;
            }
        }
    } else {
        uint32_t max_free = sum->cg_sum[0].nbfree;
        for (int i = 1; i < NUM_CG; i++) {
            if (sum->cg_sum[i].nbfree > max_free) {
                max_free = sum->cg_sum[i].nbfree;
                best_cg = i;
            }
        }
    }
    return best_cg;
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Question 06: Large File Handling
ref_06 = '''#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 6: Large File Handling"""

def get_reference_answer() -> str:
    return """
#include <string.h>

void large_init(struct ffs_large *lf) {
    memset(lf, 0, sizeof(*lf));
    for (int i = 0; i < NUM_CG; i++) {
        lf->cg[i].free_blocks = BLOCKS_PER_CG;
    }
    lf->file_count = 0;
}

int large_file_create(struct ffs_large *lf, int preferred_cg) {
    if (lf->file_count >= 16) return -1;
    if (preferred_cg < 0 || preferred_cg >= NUM_CG) preferred_cg = 0;

    int file_id = lf->file_count++;
    lf->files[file_id].inode_cg = preferred_cg;
    lf->files[file_id].current_cg = preferred_cg;
    lf->files[file_id].blocks_in_current_cg = 0;
    lf->files[file_id].total_blocks = 0;
    return file_id;
}

int large_file_alloc_block(struct ffs_large *lf, int file_id) {
    if (file_id < 0 || file_id >= lf->file_count) return -1;

    struct large_file *f = &lf->files[file_id];

    if (f->blocks_in_current_cg >= MAX_BLOCKS_PER_CG) {
        int next_cg = (f->current_cg + 1) % NUM_CG;
        f->current_cg = next_cg;
        f->blocks_in_current_cg = 0;
    }

    if (lf->cg[f->current_cg].free_blocks <= 0) return -1;

    lf->cg[f->current_cg].free_blocks--;
    f->blocks_in_current_cg++;
    f->total_blocks++;

    return f->current_cg * BLOCKS_PER_CG + (BLOCKS_PER_CG - lf->cg[f->current_cg].free_blocks - 1);
}

int large_file_get_cg(struct ffs_large *lf, int file_id) {
    if (file_id < 0 || file_id >= lf->file_count) return -1;
    return lf->files[file_id].current_cg;
}

int large_file_blocks(struct ffs_large *lf, int file_id) {
    if (file_id < 0 || file_id >= lf->file_count) return 0;
    return lf->files[file_id].total_blocks;
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Question 07: Directory Block Allocation
ref_07 = '''#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 7: Directory Block Allocation"""

def get_reference_answer() -> str:
    return """
#include <string.h>

void dir_alloc_init(struct dir_allocator *da) {
    for (int i = 0; i < NUM_CG; i++) {
        da->dir_reserve[i] = DIR_BLOCK_RESERVE;
        da->data_free[i] = BLOCKS_PER_CG - DIR_BLOCK_RESERVE;
        da->dir_count[i] = 0;
    }
}

int dir_alloc_first_block(struct dir_allocator *da) {
    int best_cg = 0;
    int min_dirs = da->dir_count[0];
    for (int i = 1; i < NUM_CG; i++) {
        if (da->dir_count[i] < min_dirs && da->dir_reserve[i] > 0) {
            min_dirs = da->dir_count[i];
            best_cg = i;
        }
    }
    if (da->dir_reserve[best_cg] > 0) {
        da->dir_reserve[best_cg]--;
        da->dir_count[best_cg]++;
    }
    return best_cg;
}

int dir_alloc_extend(struct dir_allocator *da, int current_cg) {
    if (current_cg < 0 || current_cg >= NUM_CG) return -1;
    if (da->dir_reserve[current_cg] > 0) {
        da->dir_reserve[current_cg]--;
        return current_cg;
    }
    if (da->data_free[current_cg] > 0) {
        da->data_free[current_cg]--;
        return current_cg;
    }
    for (int i = 0; i < NUM_CG; i++) {
        if (da->dir_reserve[i] > 0) {
            da->dir_reserve[i]--;
            return i;
        }
    }
    return -1;
}

void dir_free_block(struct dir_allocator *da, int cg) {
    if (cg < 0 || cg >= NUM_CG) return;
    da->dir_reserve[cg]++;
}

int dir_get_count(struct dir_allocator *da, int cg) {
    if (cg < 0 || cg >= NUM_CG) return 0;
    return da->dir_count[cg];
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Question 08: Inode Table Per Cylinder Group
ref_08 = '''#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 8: Inode Table Per Cylinder Group"""

def get_reference_answer() -> str:
    return """
#include <string.h>

void ffs_inode_init(struct ffs_inodes *fi) {
    memset(fi, 0, sizeof(*fi));
    fi->total_free = TOTAL_INODES;
    for (int i = 0; i < NUM_CG; i++) {
        fi->cg_tables[i].free_count = INODES_PER_CG;
        memset(fi->cg_tables[i].bitmap, 0, sizeof(fi->cg_tables[i].bitmap));
        for (int j = 0; j < INODES_PER_CG; j++) {
            fi->cg_tables[i].inodes[j].allocated = false;
        }
    }
}

int ffs_inode_cg(int inum) {
    return inum / INODES_PER_CG;
}

int ffs_inode_alloc(struct ffs_inodes *fi, int preferred_cg) {
    if (preferred_cg < 0 || preferred_cg >= NUM_CG) preferred_cg = 0;
    int cg = preferred_cg;
    for (int tries = 0; tries < NUM_CG; tries++) {
        if (fi->cg_tables[cg].free_count > 0) {
            for (int i = 0; i < INODES_PER_CG; i++) {
                int byte = i / 8;
                int bit = i % 8;
                if (!(fi->cg_tables[cg].bitmap[byte] & (1 << bit))) {
                    fi->cg_tables[cg].bitmap[byte] |= (1 << bit);
                    fi->cg_tables[cg].inodes[i].allocated = true;
                    fi->cg_tables[cg].free_count--;
                    fi->total_free--;
                    return cg * INODES_PER_CG + i;
                }
            }
        }
        cg = (cg + 1) % NUM_CG;
    }
    return -1;
}

void ffs_inode_free(struct ffs_inodes *fi, int inum) {
    int cg = ffs_inode_cg(inum);
    int idx = inum % INODES_PER_CG;
    if (cg < 0 || cg >= NUM_CG || idx < 0 || idx >= INODES_PER_CG) return;
    int byte = idx / 8;
    int bit = idx % 8;
    if (fi->cg_tables[cg].bitmap[byte] & (1 << bit)) {
        fi->cg_tables[cg].bitmap[byte] &= ~(1 << bit);
        fi->cg_tables[cg].inodes[idx].allocated = false;
        fi->cg_tables[cg].free_count++;
        fi->total_free++;
    }
}

struct inode* ffs_inode_get(struct ffs_inodes *fi, int inum) {
    int cg = ffs_inode_cg(inum);
    int idx = inum % INODES_PER_CG;
    if (cg < 0 || cg >= NUM_CG || idx < 0 || idx >= INODES_PER_CG) return 0;
    return &fi->cg_tables[cg].inodes[idx];
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Question 09: Block Bitmap Per Cylinder Group
ref_09 = '''#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 9: Block Bitmap Per Cylinder Group"""

def get_reference_answer() -> str:
    return """
#include <string.h>

void ffs_block_init(struct ffs_blocks *fb) {
    memset(fb, 0, sizeof(*fb));
    fb->total_free = BLOCKS_PER_CG * NUM_CG;
    for (int i = 0; i < NUM_CG; i++) {
        memset(fb->cg_maps[i].bitmap, 0, BITMAP_SIZE);
        fb->cg_maps[i].free_count = BLOCKS_PER_CG;
        fb->cg_maps[i].first_free_hint = 0;
    }
}

int ffs_block_alloc(struct ffs_blocks *fb, int cg) {
    if (cg < 0 || cg >= NUM_CG) return -1;
    if (fb->cg_maps[cg].free_count <= 0) return -1;
    int start = fb->cg_maps[cg].first_free_hint;
    for (int i = 0; i < BLOCKS_PER_CG; i++) {
        int block = (start + i) % BLOCKS_PER_CG;
        int byte = block / 8;
        int bit = block % 8;
        if (!(fb->cg_maps[cg].bitmap[byte] & (1 << bit))) {
            fb->cg_maps[cg].bitmap[byte] |= (1 << bit);
            fb->cg_maps[cg].free_count--;
            fb->total_free--;
            fb->cg_maps[cg].first_free_hint = (block + 1) % BLOCKS_PER_CG;
            return block;
        }
    }
    return -1;
}

void ffs_block_free(struct ffs_blocks *fb, int cg, int block) {
    if (cg < 0 || cg >= NUM_CG) return;
    if (block < 0 || block >= BLOCKS_PER_CG) return;
    int byte = block / 8;
    int bit = block % 8;
    if (fb->cg_maps[cg].bitmap[byte] & (1 << bit)) {
        fb->cg_maps[cg].bitmap[byte] &= ~(1 << bit);
        fb->cg_maps[cg].free_count++;
        fb->total_free++;
        if (block < fb->cg_maps[cg].first_free_hint) {
            fb->cg_maps[cg].first_free_hint = block;
        }
    }
}

bool ffs_block_is_free(struct ffs_blocks *fb, int cg, int block) {
    if (cg < 0 || cg >= NUM_CG) return false;
    if (block < 0 || block >= BLOCKS_PER_CG) return false;
    int byte = block / 8;
    int bit = block % 8;
    return !(fb->cg_maps[cg].bitmap[byte] & (1 << bit));
}

int ffs_block_count_free(struct ffs_blocks *fb, int cg) {
    if (cg < 0 || cg >= NUM_CG) return 0;
    return fb->cg_maps[cg].free_count;
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Question 10: Superblock Replication
ref_10 = '''#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 10: Superblock Replication"""

def get_reference_answer() -> str:
    return """
#include <string.h>

uint32_t sb_checksum(struct ffs_superblock *sb) {
    uint32_t sum = 0;
    uint8_t *p = (uint8_t *)sb;
    size_t len = sizeof(*sb) - sizeof(sb->checksum);
    for (size_t i = 0; i < len; i++) {
        sum = (sum << 1) ^ p[i];
    }
    return sum;
}

void sb_init(struct ffs_sb_manager *sm, uint32_t blk_size, uint32_t blks_per_cg) {
    memset(sm, 0, sizeof(*sm));
    sm->primary.magic = SB_MAGIC;
    sm->primary.block_size = blk_size;
    sm->primary.frag_size = blk_size / 8;
    sm->primary.blocks_per_cg = blks_per_cg;
    sm->primary.inodes_per_cg = blks_per_cg / 4;
    sm->primary.num_cg = NUM_CG;
    sm->primary.checksum = sb_checksum(&sm->primary);
    sm->backup_count = 0;
}

void sb_replicate(struct ffs_sb_manager *sm) {
    for (int i = 0; i < NUM_CG; i++) {
        memcpy(&sm->backups[i], &sm->primary, sizeof(struct ffs_superblock));
    }
    sm->backup_count = NUM_CG;
}

int sb_verify(struct ffs_sb_manager *sm) {
    if (sm->primary.magic != SB_MAGIC) return 0;
    uint32_t expected = sb_checksum(&sm->primary);
    if (sm->primary.checksum != expected) return 0;
    return 1;
}

int sb_recover(struct ffs_sb_manager *sm) {
    for (int i = 0; i < sm->backup_count; i++) {
        if (sm->backups[i].magic == SB_MAGIC) {
            uint32_t expected = sb_checksum(&sm->backups[i]);
            if (sm->backups[i].checksum == expected) {
                memcpy(&sm->primary, &sm->backups[i], sizeof(struct ffs_superblock));
                return i;
            }
        }
    }
    return -1;
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Question 11: Free Block Clustering
ref_11 = '''#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 11: Free Block Clustering"""

def get_reference_answer() -> str:
    return """
#include <string.h>

void cluster_init(struct cluster_allocator *ca) {
    memset(ca, 0, sizeof(*ca));
    ca->clusters[0].start = 0;
    ca->clusters[0].length = BLOCKS_PER_CG;
    ca->clusters[0].valid = true;
    ca->cluster_count = 1;
    ca->total_free = BLOCKS_PER_CG;
}

int cluster_find_best(struct cluster_allocator *ca, uint32_t count) {
    int best = -1;
    uint32_t best_len = 0xFFFFFFFF;
    for (int i = 0; i < ca->cluster_count; i++) {
        if (ca->clusters[i].valid && ca->clusters[i].length >= count) {
            if (ca->clusters[i].length < best_len) {
                best_len = ca->clusters[i].length;
                best = i;
            }
        }
    }
    return best;
}

int cluster_alloc(struct cluster_allocator *ca, uint32_t count) {
    int idx = cluster_find_best(ca, count);
    if (idx < 0) return -1;
    uint32_t start = ca->clusters[idx].start;
    ca->clusters[idx].start += count;
    ca->clusters[idx].length -= count;
    ca->total_free -= count;
    if (ca->clusters[idx].length == 0) {
        ca->clusters[idx].valid = false;
    }
    return start;
}

void cluster_free(struct cluster_allocator *ca, uint32_t start, uint32_t count) {
    uint32_t end = start + count;
    for (int i = 0; i < ca->cluster_count; i++) {
        if (!ca->clusters[i].valid) continue;
        uint32_t c_end = ca->clusters[i].start + ca->clusters[i].length;
        if (c_end == start) {
            ca->clusters[i].length += count;
            ca->total_free += count;
            for (int j = 0; j < ca->cluster_count; j++) {
                if (j != i && ca->clusters[j].valid && ca->clusters[j].start == end) {
                    ca->clusters[i].length += ca->clusters[j].length;
                    ca->clusters[j].valid = false;
                }
            }
            return;
        }
        if (ca->clusters[i].start == end) {
            ca->clusters[i].start = start;
            ca->clusters[i].length += count;
            ca->total_free += count;
            return;
        }
    }
    for (int i = 0; i < MAX_CLUSTERS; i++) {
        if (!ca->clusters[i].valid) {
            ca->clusters[i].start = start;
            ca->clusters[i].length = count;
            ca->clusters[i].valid = true;
            if (i >= ca->cluster_count) ca->cluster_count = i + 1;
            ca->total_free += count;
            return;
        }
    }
}

uint32_t cluster_largest(struct cluster_allocator *ca) {
    uint32_t max_len = 0;
    for (int i = 0; i < ca->cluster_count; i++) {
        if (ca->clusters[i].valid && ca->clusters[i].length > max_len) {
            max_len = ca->clusters[i].length;
        }
    }
    return max_len;
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Question 12: Cylinder Group Descriptor
ref_12 = '''#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 12: Cylinder Group Descriptor"""

def get_reference_answer() -> str:
    return """
#include <string.h>

void cgd_init(struct cg_manager *cm) {
    memset(cm, 0, sizeof(*cm));
    for (int i = 0; i < NUM_CG; i++) {
        cm->descs[i].cg_magic = CG_MAGIC;
        cm->descs[i].cg_num = i;
        cm->descs[i].cg_cgx = i;
        cm->descs[i].cg_time = 0;
        cm->descs[i].cg_ndblk = BLOCKS_PER_CG;
        cm->descs[i].cg_nifree = INODES_PER_CG;
        cm->descs[i].cg_nbfree = BLOCKS_PER_CG;
        cm->descs[i].cg_nffree = BLOCKS_PER_CG * FRAGS_PER_BLOCK;
        cm->descs[i].cg_ndir = 0;
        cm->descs[i].cg_inode_offset = 2;
        cm->descs[i].cg_block_offset = 2 + (INODES_PER_CG / 8);
    }
}

void cgd_update_time(struct cg_manager *cm, int cg, uint32_t time) {
    if (cg < 0 || cg >= NUM_CG) return;
    cm->descs[cg].cg_time = time;
}

void cgd_alloc_inode(struct cg_manager *cm, int cg, bool is_dir) {
    if (cg < 0 || cg >= NUM_CG) return;
    if (cm->descs[cg].cg_nifree > 0) {
        cm->descs[cg].cg_nifree--;
        if (is_dir) cm->descs[cg].cg_ndir++;
    }
}

void cgd_free_inode(struct cg_manager *cm, int cg, bool was_dir) {
    if (cg < 0 || cg >= NUM_CG) return;
    cm->descs[cg].cg_nifree++;
    if (was_dir && cm->descs[cg].cg_ndir > 0) cm->descs[cg].cg_ndir--;
}

void cgd_alloc_blocks(struct cg_manager *cm, int cg, int count) {
    if (cg < 0 || cg >= NUM_CG) return;
    if (cm->descs[cg].cg_nbfree >= (uint32_t)count) {
        cm->descs[cg].cg_nbfree -= count;
    }
}

void cgd_free_blocks(struct cg_manager *cm, int cg, int count) {
    if (cg < 0 || cg >= NUM_CG) return;
    cm->descs[cg].cg_nbfree += count;
}

struct cg_descriptor* cgd_get(struct cg_manager *cm, int cg) {
    if (cg < 0 || cg >= NUM_CG) return 0;
    return &cm->descs[cg];
}
"""

if __name__ == "__main__":
    print(get_reference_answer())
'''

# Write all ref_answers
refs = {
    '03': ref_03, '04': ref_04, '05': ref_05, '06': ref_06,
    '07': ref_07, '08': ref_08, '09': ref_09, '10': ref_10,
    '11': ref_11, '12': ref_12
}

for q_num, content in refs.items():
    path = f'{base_path}/question_{q_num}/ref_answer/ref_answer.py'
    with open(path, 'w') as f:
        f.write(content)
    print(f'Created ref_answer for question {q_num}')

print('All done!')
