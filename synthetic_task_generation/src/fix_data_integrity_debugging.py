#!/usr/bin/env python3
"""
Fix all 12 data_integrity debugging questions.
"""

import os

BASE_DIR = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/data_integrity/debugging'

# Output structure template (same for all debugging questions)
output_structure_content = '''from pydantic import BaseModel

class Response_structure(BaseModel):
    """Expected structure for the debugging response."""
    buggy_lines: str  # Line numbers where bugs occur (e.g., "16")
    corrected_code: str  # The corrected C code
'''

# Question data
questions = {
    'question_01': {
        'input': '''# Debugging Question 1: Checksum Mismatch False Positive

## Context
The system reports false checksum mismatches when reading data written by a different machine.

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <stdbool.h>
  4
  5  uint32_t compute_checksum(const void *data, size_t len) {
  6      const uint32_t *words = (const uint32_t*)data;
  7      uint32_t cs = 0;
  8      for (size_t i = 0; i < len / 4; i++) {
  9          cs ^= words[i];
 10      }
 11      return cs;
 12  }
 13
 14  bool verify_block(const void *data, size_t len, uint32_t stored_cs) {
 15      uint32_t computed = compute_checksum(data, len);
 16      return computed == stored_cs;  /* BUG: Works on same machine, fails across different architectures */
 17  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code that properly handles cross-architecture checksum verification
''',
        'buggy_lines': ['16'],
        'fix_keywords': ['ntohl', 'htonl', 'network', 'endian', 'byte order']
    },
    'question_02': {
        'input': '''# Debugging Question 2: Silent Corruption Not Detected

## Context
The system fails to detect some corruptions. What type of corruption will NOT be detected?

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <stdbool.h>
  4
  5  typedef struct {
  6      uint32_t checksum;
  7      char data[4096];
  8  } Block;
  9
 10  uint32_t crc32(const void *data, size_t len);
 11
 12  bool verify_block(Block *block, int expected_block_num) {
 13      /* Only verify checksum, not physical location */
 14      uint32_t computed = crc32(block->data, 4096);
 15      return computed == block->checksum;  /* BUG: Missing physical ID check */
 16  }
 17
 18  void read_and_verify(int block_num) {
 19      Block *block = disk_read(block_num);
 20      if (!verify_block(block, block_num)) {
 21          printf("Corruption detected!\\n");
 22      }
 23  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code that detects misdirected writes by verifying physical block ID
''',
        'buggy_lines': ['15'],
        'fix_keywords': ['block_num', 'expected_block_num', 'physical', 'misdirect', 'location']
    },
    'question_03': {
        'input': '''# Debugging Question 3: CRC Table Bug

## Context
What bug causes inconsistent CRC values across different runs?

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3
  4  static uint32_t crc_table[256];
  5
  6  void init_crc_table() {
  7      for (int i = 0; i < 256; i++) {
  8          uint32_t crc = i;
  9          for (int j = 0; j < 8; j++) {
 10              if (crc & 1)
 11                  crc = (crc >> 1) ^ 0xEDB88320;
 12              else
 13                  crc >>= 1;
 14          }
 15          crc_table[i] = crc;
 16      }
 17  }
 18
 19  uint32_t compute_crc(const uint8_t *data, size_t len) {
 20      /* BUG: init_crc_table() might not have been called! */
 21      uint32_t crc = 0xFFFFFFFF;
 22      for (size_t i = 0; i < len; i++) {
 23          crc = (crc >> 8) ^ crc_table[(crc ^ data[i]) & 0xFF];
 24      }
 25      return crc ^ 0xFFFFFFFF;
 26  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code that ensures CRC table is initialized before use
''',
        'buggy_lines': ['19', '20'],
        'fix_keywords': ['init', 'pthread_once', 'initialized', 'table_init', 'once']
    },
    'question_04': {
        'input': '''# Debugging Question 4: Scrubber Race Condition

## Context
Why does the scrubber report false corruptions?

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <pthread.h>
  4
  5  struct scrubber {
  6      pthread_mutex_t lock;
  7  };
  8
  9  bool scrub_block(struct scrubber *s, uint32_t block_id) {
 10      /* Read block */
 11      uint8_t *data = storage_read(block_id);
 12      uint32_t stored_cs = checksum_store_get(block_id);
 13
 14      /* BUG: Block might be modified between read and verification */
 15      /* No lock held during this window */
 16
 17      uint32_t computed_cs = compute_checksum(data);
 18      if (computed_cs != stored_cs) {
 19          report_corruption(block_id);
 20          return false;
 21      }
 22      return true;
 23  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code that prevents race conditions during block verification
''',
        'buggy_lines': ['11', '12'],
        'fix_keywords': ['lock', 'mutex', 'pthread_mutex_lock', 'atomic', 'unlock']
    },
    'question_05': {
        'input': '''# Debugging Question 5: XOR Checksum Collision

## Context
A system using XOR checksum reports data as valid, but the file content is obviously corrupted.

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <stdbool.h>
  4
  5  uint32_t xor_checksum(const uint8_t *data, size_t len) {
  6      uint32_t cs = 0;
  7      for (size_t i = 0; i < len; i += 4) {
  8          uint32_t word = *(uint32_t*)(data + i);
  9          cs ^= word;
 10      }
 11      return cs;  /* BUG: XOR cannot detect swapped bits in same positions */
 12  }
 13
 14  bool verify_data(const uint8_t *data, size_t len, uint32_t expected) {
 15      return xor_checksum(data, len) == expected;
 16  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code using a stronger checksum algorithm (e.g., CRC32)
''',
        'buggy_lines': ['9', '10', '11'],
        'fix_keywords': ['crc', 'crc32', '0xedb88320', 'polynomial']
    },
    'question_06': {
        'input': '''# Debugging Question 6: 520-Byte Sector Alignment Bug

## Context
Why does reading back immediately after writing show checksum mismatches?

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <string.h>
  4
  5  #define SECTOR_SIZE 512
  6  #define CHECKSUM_SIZE 8
  7  #define PHYSICAL_SECTOR 520
  8
  9  void write_with_checksum(int lba, const void *data) {
 10      char buffer[PHYSICAL_SECTOR];
 11
 12      memcpy(buffer, data, SECTOR_SIZE);
 13
 14      uint64_t cs = compute_checksum(data, SECTOR_SIZE);
 15      memcpy(buffer + SECTOR_SIZE, &cs, CHECKSUM_SIZE);
 16
 17      /* BUG: Writing to wrong offset due to LBA calculation */
 18      disk_write(lba, buffer, PHYSICAL_SECTOR);  /* lba should be in 520-byte units! */
 19  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code that properly handles 520-byte sector addressing
''',
        'buggy_lines': ['18'],
        'fix_keywords': ['physical_offset', 'lba * physical_sector', 'offset', '520']
    },
    'question_07': {
        'input': '''# Debugging Question 7: Lost Write False Negative

## Context
Why can this code not detect lost writes?

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  struct lost_write_detector {
  5      uint32_t checksums[1024];
  6  };
  7
  8  void lwd_write(struct lost_write_detector *d, uint32_t block_id,
  9                 const uint8_t *data, size_t len) {
 10      uint32_t new_cs = compute_checksum(data, len);
 11
 12      disk_write(block_id, data, len);
 13
 14      /* BUG: Update checksum even if write was lost! */
 15      d->checksums[block_id] = new_cs;
 16  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code that verifies writes before updating checksums
''',
        'buggy_lines': ['15'],
        'fix_keywords': ['verify', 'read', 'disk_read', 'verify_cs', 'read back']
    },
    'question_08': {
        'input': '''# Debugging Question 8: Fletcher Checksum Overflow

## Context
What causes different checksums for identical large data blocks?

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3
  4  uint16_t fletcher16(const uint8_t *data, size_t len) {
  5      uint16_t sum1 = 0;
  6      uint16_t sum2 = 0;
  7
  8      for (size_t i = 0; i < len; i++) {
  9          sum1 += data[i];      /* BUG: No modulo operation! */
 10          sum2 += sum1;         /* BUG: Accumulates without modulo! */
 11      }
 12
 13      return (sum2 << 8) | sum1;
 14  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code with proper modulo operations to prevent overflow
''',
        'buggy_lines': ['9', '10'],
        'fix_keywords': ['% 255', 'mod', 'modulo', '255']
    },
    'question_09': {
        'input': '''# Debugging Question 9: Scrubbing Missed Corruption

## Context
Why are some blocks never scrubbed?

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  struct disk_scrubber {
  5      uint32_t total_blocks;
  6      uint32_t current_position;
  7      uint32_t *pending_verify;
  8      uint32_t pending_count;
  9  };
 10
 11  void scrub_batch(struct disk_scrubber *s, uint32_t batch_size) {
 12      uint32_t end = s->current_position + batch_size;
 13      if (end > s->total_blocks) end = s->total_blocks;
 14
 15      for (uint32_t i = s->current_position; i < end; i++) {
 16          verify_block(i);
 17      }
 18
 19      s->current_position = end;
 20
 21      /* BUG: Reset without handling newly allocated blocks */
 22      if (s->current_position >= s->total_blocks) {
 23          s->current_position = 0;
 24      }
 25  }
 26
 27  uint32_t allocate_block(struct disk_scrubber *s) {
 28      /* BUG: New blocks behind scrubber position are skipped! */
 29      return get_free_block();
 30  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code that tracks newly allocated blocks for verification
''',
        'buggy_lines': ['28', '29'],
        'fix_keywords': ['pending', 'track', 'pending_verify', 'current_position']
    },
    'question_10': {
        'input': '''# Debugging Question 10: RAID Reconstruction Checksum Failure

## Context
Why might the rebuilt disk contain corrupt data?

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  #define BLOCK_SIZE 4096
  6
  7  struct raid5 {
  8      uint8_t *disks[8];
  9      int num_disks;
 10      int block_size;
 11  };
 12
 13  void reconstruct_block(struct raid5 *r, int failed_disk, int stripe,
 14                         uint8_t *output) {
 15      memset(output, 0, BLOCK_SIZE);
 16
 17      for (int disk = 0; disk < r->num_disks; disk++) {
 18          if (disk != failed_disk) {
 19              uint8_t *block = read_stripe(r, disk, stripe);
 20              /* BUG: Not verifying source block checksums! */
 21              for (int i = 0; i < BLOCK_SIZE; i++) {
 22                  output[i] ^= block[i];
 23              }
 24          }
 25      }
 26  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code that verifies source block checksums before reconstruction
''',
        'buggy_lines': ['19', '20'],
        'fix_keywords': ['verify', 'checksum', 'verify_block', 'source', 'corrupt']
    },
    'question_11': {
        'input': '''# Debugging Question 11: Timing-Based Checksum Attack

## Context
What vulnerability exists in both verification implementations?

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  bool verify_hmac(const uint8_t *computed, const uint8_t *stored, size_t len) {
  6      /* BUG: Non-constant-time comparison! */
  7      for (size_t i = 0; i < len; i++) {
  8          if (computed[i] != stored[i]) {
  9              return false;  /* Early exit reveals position */
 10          }
 11      }
 12      return true;
 13  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code with constant-time comparison to prevent timing attacks
''',
        'buggy_lines': ['8', '9'],
        'fix_keywords': ['constant', 'xor', 'volatile', 'diff', 'timing']
    },
    'question_12': {
        'input': '''# Debugging Question 12: Partial Block Checksum Error

## Context
Why does reading the block back show checksum mismatch?

## Buggy Code

```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <string.h>
  4
  5  #define BLOCK_SIZE 4096
  6
  7  void update_block_partial(int block_id, int offset, const void *data, size_t len) {
  8      char buffer[BLOCK_SIZE];
  9      disk_read(block_id, buffer, BLOCK_SIZE);
 10
 11      memcpy(buffer + offset, data, len);
 12
 13      /* BUG: Recompute checksum over wrong data! */
 14      uint32_t new_checksum = compute_crc32(data, len);  /* Only checksums new data! */
 15
 16      disk_write_with_checksum(block_id, buffer, new_checksum);
 17  }
```

## Task

1. Identify the line(s) containing the bug
2. Provide the corrected code that computes checksum over the entire modified block
''',
        'buggy_lines': ['14'],
        'fix_keywords': ['buffer', 'block_size', 'entire', 'full block']
    }
}

def generate_evaluation_py(buggy_lines, fix_keywords):
    return f'''#!/usr/bin/env python3
"""
Evaluation script for debugging question.
Checks line identification and evaluates code fix.
"""

import re

# Expected buggy lines
EXPECTED_BUGGY_LINES = {buggy_lines}

# Keywords that should appear in the fix
REQUIRED_FIX_KEYWORDS = {fix_keywords}

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)
    return ""

def check_line_identification(response: str) -> tuple:
    """Check if response identifies the correct buggy lines."""
    response_lower = response.lower()

    found_lines = set()
    line_patterns = [
        r'line[s]?\\s*[:=]?\\s*(\\d+)',
        r'line[s]?\\s+(\\d+)',
        r'\\bline\\s*(\\d+)',
    ]

    for pattern in line_patterns:
        matches = re.findall(pattern, response_lower)
        found_lines.update(matches)

    expected_set = set(EXPECTED_BUGGY_LINES)
    correct = len(found_lines & expected_set) > 0

    return correct, found_lines

def check_code_fix(response: str) -> tuple:
    """Check if the code fix addresses the bug."""
    code = extract_c_code(response)
    response_lower = response.lower()
    code_lower = code.lower()

    has_fix = False
    for keyword in REQUIRED_FIX_KEYWORDS:
        if keyword in code_lower or keyword in response_lower:
            has_fix = True
            break

    return has_fix, code

def evaluate(response: str) -> dict:
    """Evaluate the debugging response."""
    results = {{
        "line_identification_correct": False,
        "code_fix_valid": False,
        "found_lines": [],
        "expected_lines": EXPECTED_BUGGY_LINES
    }}

    # Check line identification (30%)
    line_correct, found_lines = check_line_identification(response)
    results["line_identification_correct"] = line_correct
    results["found_lines"] = list(found_lines)
    line_score = 0.3 if line_correct else 0.0

    # Check code fix (70%)
    fix_valid, code = check_code_fix(response)
    results["code_fix_valid"] = fix_valid

    if fix_valid:
        code_score = 0.7
    elif code.strip():
        code_score = 0.2  # Partial credit for providing code
    else:
        code_score = 0.0

    final_score = line_score + code_score

    return {{
        "score": final_score,
        **results
    }}


if __name__ == "__main__":
    test_response = """
The bug is on Line {buggy_lines[0]}.

```c
// Fixed code here
int fixed_function() {{
    return 0;
}}
```
"""
    result = evaluate(test_response)
    print(f"Test result: {{result}}")
'''

def main():
    # Write all files
    for q_name, q_data in questions.items():
        q_dir = os.path.join(BASE_DIR, q_name)

        # Write input.txt
        with open(os.path.join(q_dir, 'input.txt'), 'w') as f:
            f.write(q_data['input'])

        # Write output_structure.py
        with open(os.path.join(q_dir, 'output_structure.py'), 'w') as f:
            f.write(output_structure_content)

        # Write evaluation.py
        eval_content = generate_evaluation_py(q_data['buggy_lines'], q_data['fix_keywords'])
        with open(os.path.join(q_dir, 'evaluation', 'evaluation.py'), 'w') as f:
            f.write(eval_content)

        print(f'{q_name} written successfully')

    print('All 12 questions fixed!')

if __name__ == '__main__':
    main()
