#!/usr/bin/env python3
"""
Reference answer for: Block Checksum Tools Answer Derivation: create-csum.c: Read 4KB blocks, compute XOR checksum, write to output file. check-csum.c: Read 4KB blocks, compute checksum, compare with stored, report corruption.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """create-csum.c:
```c
#define BLOCK_SIZE 4096 unsigned char compute_checksum(unsigned char *block, size_t size) { unsigned char checksum = 0; for (size_t i = 0; i < size; i++) checksum ^= block[i]; return checksum;
} int main(int argc, char *argv[]) { FILE *input = fopen(argv[1], "rb"); FILE *output = fopen(argv[2], "wb"); unsigned char block[BLOCK_SIZE]; size_t bytes_read; while ((bytes_read = fread(block, 1, BLOCK_SIZE, input)) > 0) { unsigned char cs = compute_checksum(block, bytes_read); fwrite(&cs, 1, 1, output); } fclose(input); fclose(output);
}
``` check-csum.c compares computed vs stored checksums for each block.
Reports which blocks are corrupted and returns non-zero on failure. Testing: Create file, generate checksums, corrupt file, verify to detect corruption."""


if __name__ == "__main__":
    print(get_reference_answer())
