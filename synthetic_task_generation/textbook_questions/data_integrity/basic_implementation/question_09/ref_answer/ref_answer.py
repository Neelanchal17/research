#!/usr/bin/env python3
"""
Reference answer for: XOR Checksum C Program Answer Derivation: Implement a C program that reads a file and XORs all bytes together. Key elements: fopen with "rb", unsigned char for checksum, fgetc loop.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """```c
#include <stdio.h>
#include <stdlib.h> int main(int argc, char *argv[]) {
    if (argc != 2) { fprintf(stderr, "Usage: %s <filename>\\n", argv[0]); return 1; } FILE *fp = fopen(argv[1], "rb"); if (fp == NULL) { perror("Error opening file"); return 1; } unsigned char checksum = 0; int byte; while ((byte = fgetc(fp)) != EOF) { checksum ^= (unsigned char)byte; } fclose(fp); printf("XOR Checksum: 0x%02x (%d)\\n", checksum, checksum); return 0;
}
``` Key points:
- Use "rb" for binary reading
- unsigned char for 8-bit checksum
- fgetc returns int for EOF detection
- XOR each byte with running checksum"""


if __name__ == "__main__":
    print(get_reference_answer())
