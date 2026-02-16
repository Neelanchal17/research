#!/usr/bin/env python3
"""
Reference answer for: Fletcher Checksum C Program Answer Derivation: Implement Fletcher checksum: a = (a + byte) % 255, b = (b + a) % 255 Key: use mod 255, update a before b, handle file I/O properly.
"""


def get_reference_answer() -> str:
    """Return the reference answer."""
    return """```c
#include <stdio.h>
#include <stdlib.h> int main(int argc, char *argv[]) {
    if (argc != 2) { fprintf(stderr, "Usage: %s <filename>\\n", argv[0]); return 1; } FILE *fp = fopen(argv[1], "rb"); if (fp == NULL) { perror("Error opening file"); return 1; } unsigned int a = 0, b = 0; int byte; while ((byte = fgetc(fp)) != EOF) { a = (a + (unsigned char)byte) % 255; b = (b + a) % 255; } fclose(fp); printf("Fletcher Checksum: (%d, %d)\\n", a, b); return 0;
}
``` Key points:
- Use mod 255 (not 256)
- Update a first, then b uses new a
- Use unsigned int to prevent overflow before mod"""


if __name__ == "__main__":
    print(get_reference_answer())
