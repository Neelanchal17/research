#!/usr/bin/env python3
"""Reference answer for File Checksum Verification Implementation"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_CODE = '''
/* Helper function to find file slot by inode_num */
static int find_file_slot(checksum_manager_t *mgr, int inode_num) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->files[i].in_use && mgr->files[i].inode_num == inode_num) {
            return i;
        }
    }
    return -1;
}

/* Helper function to find checksum slot by inode_num */
static int find_checksum_slot(checksum_manager_t *mgr, int inode_num) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->checksums[i].inode_num == inode_num && mgr->checksums[i].block_size > 0) {
            return i;
        }
    }
    return -1;
}

/* Helper function to find empty file slot */
static int find_empty_file_slot(checksum_manager_t *mgr) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (!mgr->files[i].in_use) {
            return i;
        }
    }
    return -1;
}

/* Helper function to find empty checksum slot */
static int find_empty_checksum_slot(checksum_manager_t *mgr) {
    for (int i = 0; i < MAX_FILES; i++) {
        if (mgr->checksums[i].block_size == 0) {
            return i;
        }
    }
    return -1;
}

void checksum_manager_init(checksum_manager_t *mgr, int block_size, int algorithm) {
    mgr->block_size = block_size;
    mgr->algorithm = algorithm;
    mgr->file_count = 0;
    for (int i = 0; i < MAX_FILES; i++) {
        mgr->files[i].in_use = false;
        mgr->checksums[i].block_size = 0;
    }
}

int compute_checksum(checksum_manager_t *mgr, const uint8_t *data, int data_len,
                     int algorithm, char *checksum_out) {
    int algo = (algorithm < 0) ? mgr->algorithm : algorithm;

    if (algo == ALGO_CRC32) {
        uint32_t crc = compute_crc32(data, data_len);
        sprintf(checksum_out, "%08x", crc);
    } else if (algo == ALGO_MD5) {
        uint8_t digest[16];
        md5_compute(data, data_len, digest);
        for (int i = 0; i < 16; i++) {
            sprintf(checksum_out + i*2, "%02x", digest[i]);
        }
    } else {  /* SHA256 */
        uint8_t digest[32];
        sha256_compute(data, data_len, digest);
        for (int i = 0; i < 32; i++) {
            sprintf(checksum_out + i*2, "%02x", digest[i]);
        }
    }
    return 0;
}

file_checksums_t* store_file_with_checksums(checksum_manager_t *mgr, int inode_num,
                                             const uint8_t *data, int data_len) {
    int file_slot = find_file_slot(mgr, inode_num);
    if (file_slot < 0) {
        file_slot = find_empty_file_slot(mgr);
        if (file_slot < 0) return NULL;
    }

    int cs_slot = find_checksum_slot(mgr, inode_num);
    if (cs_slot < 0) {
        cs_slot = find_empty_checksum_slot(mgr);
        if (cs_slot < 0) return NULL;
    }

    /* Store file data */
    mgr->files[file_slot].inode_num = inode_num;
    mgr->files[file_slot].data_len = data_len;
    mgr->files[file_slot].in_use = true;
    if (data_len > 0 && data != NULL) {
        memcpy(mgr->files[file_slot].data, data, data_len);
    }

    /* Initialize checksum structure */
    file_checksums_t *fc = &mgr->checksums[cs_slot];
    fc->inode_num = inode_num;
    fc->block_size = mgr->block_size;
    fc->algorithm = mgr->algorithm;
    fc->block_count = 0;

    /* Compute block checksums */
    if (data_len == 0) {
        /* Empty file - compute checksum of empty data */
        uint8_t empty = 0;
        compute_checksum(mgr, &empty, 0, -1, fc->file_checksum);
    } else {
        int offset = 0;
        while (offset < data_len) {
            int block_len = (data_len - offset > mgr->block_size) ? mgr->block_size : (data_len - offset);
            block_checksum_t *bc = &fc->block_checksums[fc->block_count];
            bc->block_num = fc->block_count;
            bc->algorithm = mgr->algorithm;
            compute_checksum(mgr, data + offset, block_len, -1, bc->checksum);
            fc->block_count++;
            offset += mgr->block_size;
        }
        /* Compute file-level checksum */
        compute_checksum(mgr, data, data_len, -1, fc->file_checksum);
    }

    mgr->file_count++;
    return fc;
}

int read_file_with_verification(checksum_manager_t *mgr, int inode_num,
                                 uint8_t *data_out, int *data_len_out,
                                 int *corrupted_blocks, int *corrupted_count) {
    int file_slot = find_file_slot(mgr, inode_num);
    if (file_slot < 0) {
        *corrupted_count = 0;
        return -1;
    }

    file_entry_t *fe = &mgr->files[file_slot];
    memcpy(data_out, fe->data, fe->data_len);
    *data_len_out = fe->data_len;

    /* Verify and get corrupted blocks */
    verify_file(mgr, inode_num, corrupted_blocks, corrupted_count);

    return 0;
}

int verify_block(checksum_manager_t *mgr, int inode_num, int block_num,
                 const uint8_t *data, int data_len) {
    int cs_slot = find_checksum_slot(mgr, inode_num);
    if (cs_slot < 0) return 0;

    file_checksums_t *fc = &mgr->checksums[cs_slot];

    for (int i = 0; i < fc->block_count; i++) {
        if (fc->block_checksums[i].block_num == block_num) {
            char current_cs[MAX_CHECKSUM_LEN];
            compute_checksum(mgr, data, data_len, fc->block_checksums[i].algorithm, current_cs);
            return (strcmp(current_cs, fc->block_checksums[i].checksum) == 0) ? 1 : 0;
        }
    }
    return 0;
}

int verify_file(checksum_manager_t *mgr, int inode_num,
                int *corrupted_blocks, int *corrupted_count) {
    *corrupted_count = 0;

    int file_slot = find_file_slot(mgr, inode_num);
    int cs_slot = find_checksum_slot(mgr, inode_num);
    if (file_slot < 0 || cs_slot < 0) return 0;

    file_entry_t *fe = &mgr->files[file_slot];
    file_checksums_t *fc = &mgr->checksums[cs_slot];

    for (int i = 0; i < fc->block_count; i++) {
        int block_num = fc->block_checksums[i].block_num;
        int start = block_num * mgr->block_size;
        int end = start + mgr->block_size;
        if (end > fe->data_len) end = fe->data_len;
        int block_len = end - start;

        char current_cs[MAX_CHECKSUM_LEN];
        compute_checksum(mgr, fe->data + start, block_len, fc->block_checksums[i].algorithm, current_cs);

        if (strcmp(current_cs, fc->block_checksums[i].checksum) != 0) {
            corrupted_blocks[*corrupted_count] = block_num;
            (*corrupted_count)++;
        }
    }

    return (*corrupted_count == 0) ? 1 : 0;
}

int get_file_checksum(checksum_manager_t *mgr, int inode_num, char *checksum_out) {
    int cs_slot = find_checksum_slot(mgr, inode_num);
    if (cs_slot < 0) return -1;

    strcpy(checksum_out, mgr->checksums[cs_slot].file_checksum);
    return 0;
}

int update_block(checksum_manager_t *mgr, int inode_num, int block_num,
                 const uint8_t *data, int data_len) {
    int file_slot = find_file_slot(mgr, inode_num);
    int cs_slot = find_checksum_slot(mgr, inode_num);
    if (file_slot < 0 || cs_slot < 0) return 0;

    file_entry_t *fe = &mgr->files[file_slot];
    file_checksums_t *fc = &mgr->checksums[cs_slot];

    int start = block_num * mgr->block_size;
    if (start > fe->data_len) return 0;

    /* Update file data */
    int copy_len = data_len;
    if (start + copy_len > MAX_FILE_SIZE) copy_len = MAX_FILE_SIZE - start;
    memcpy(fe->data + start, data, copy_len);
    if (start + copy_len > fe->data_len) {
        fe->data_len = start + copy_len;
    }

    /* Update block checksum */
    for (int i = 0; i < fc->block_count; i++) {
        if (fc->block_checksums[i].block_num == block_num) {
            compute_checksum(mgr, data, data_len, fc->algorithm, fc->block_checksums[i].checksum);
            break;
        }
    }

    /* Update file checksum */
    compute_checksum(mgr, fe->data, fe->data_len, fc->algorithm, fc->file_checksum);

    return 1;
}

int corrupt_block(checksum_manager_t *mgr, int inode_num, int block_num) {
    int file_slot = find_file_slot(mgr, inode_num);
    if (file_slot < 0) return 0;

    file_entry_t *fe = &mgr->files[file_slot];
    int start = block_num * mgr->block_size;

    if (start < fe->data_len) {
        fe->data[start] = (fe->data[start] + 1) % 256;
        return 1;
    }
    return 0;
}

int get_block_count(checksum_manager_t *mgr, int inode_num) {
    int cs_slot = find_checksum_slot(mgr, inode_num);
    if (cs_slot < 0) return 0;

    return mgr->checksums[cs_slot].block_count;
}
'''

def get_reference_answer():
    return REFERENCE_CODE


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_CODE)

if __name__ == "__main__":
    print(get_reference_answer())
