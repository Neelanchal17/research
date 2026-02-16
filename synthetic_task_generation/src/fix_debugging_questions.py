#!/usr/bin/env python3
"""Script to fix debugging questions: add MCQ options and create output_structure.py files."""

import os

base = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/debugging'

# MCQ questions for each question
mcq_questions = {
    2: '''A file system developer notices that fragment allocations are incorrectly finding "free" fragments that are actually already in use. What causes this allocation of already-used fragments?

A) The bitmap array size is too small to represent all fragments
B) The bit test logic checks for set bits (allocated) instead of clear bits (free)
C) The consecutive counter is not being reset properly between blocks
D) The start_frag variable is initialized to -1 instead of 0''',

    3: '''A large file spanning multiple cylinder groups has 49 blocks allocated in a single cylinder group before switching, even though the threshold is set to 48 blocks. What causes this off-by-one allocation behavior?

A) The modulo operation wraps to the wrong cylinder group
B) The threshold check uses > instead of >= allowing one extra block
C) The blocks_in_cg counter is incremented after the check instead of before
D) The next_cg calculation incorrectly skips the first available group''',

    4: '''Sequential file reads experience rotational delays because the next block is not optimally positioned. The disk head arrives before the target sector is under it. What causes this suboptimal block placement?

A) The BLOCKS_PER_TRACK constant is set incorrectly for the disk geometry
B) The next sector calculation ignores the read time delay, placing blocks too close
C) The modulo operation wraps incorrectly at track boundaries
D) The bitmap allocation search direction is reversed''',

    5: '''After allocating many inodes, the total_free_inodes counter shows incorrect values compared to summing individual cylinder group counters. What causes this counter desynchronization?

A) The is_dir parameter causes conditional updates that skip the total counter
B) The total_free_inodes counter is not decremented when allocating inodes
C) The num_dirs counter incorrectly affects the total inode count
D) The cylinder group index cg is not bounds-checked properly''',

    6: '''Block allocation performance degrades over time as the free block search starts from position 0 even when early blocks are mostly allocated. What causes the optimization hint to stop working?

A) The wrap-around search incorrectly handles the hint position
B) The first_free_hint is never updated after successful allocations
C) The bitmap byte/bit calculation incorrectly masks the wrong bits
D) The free_count is decremented before finding the actual free block''',

    7: '''Superblock verification always fails even for valid, unmodified superblocks. The calculated checksum never matches the stored value. What causes this verification failure?

A) The XOR checksum algorithm is incorrect for this data structure
B) The checksum calculation includes the checksum field itself, creating a circular dependency
C) The pointer cast to uint32_t causes alignment issues on some architectures
D) The verify function saves and restores the checksum in the wrong order''',

    8: '''Multiple inode numbers map to the same inode table entry, causing file corruption. For example, inodes 256 and 512 return the same inode structure. What causes this incorrect inode lookup?

A) The inode_table array is not large enough for all cylinder groups
B) The offset calculation uses division instead of modulo, ignoring the position within the CG
C) The bounds check allows invalid inode numbers to pass through
D) The cylinder group calculation overflows for large inode numbers''',

    9: '''Fragment deallocation creates many small free entries instead of coalescing adjacent fragments. Fragments [0-3] and [4-7] remain as separate entries instead of merging into [0-7]. What causes this fragmentation?

A) The valid flag is not checked before attempting to merge entries
B) The merge condition checks adjacency but the merge logic does not properly update both boundaries
C) The entry_count is incremented even when merging with existing entries
D) The loop terminates too early when finding a potential merge candidate''',

    10: '''Block addresses from different cylinder groups overlap, with CG 0 block 5 and CG 1 block 4 both returning global address 5. What causes this incorrect global address mapping?

A) The BLOCKS_PER_CG constant is not used in the global address calculation
B) The global block calculation adds the CG number instead of multiplying by blocks per CG
C) The local_alloc array is shared incorrectly between cylinder groups
D) The block_to_cg and block_to_local functions use inconsistent formulas''',

    11: '''New directories are placed in cylinder groups with zero free blocks, causing immediate allocation failures when creating files. What causes this poor directory placement?

A) The parent_cg parameter is not used to prefer nearby cylinder groups
B) The selection only considers directory count, ignoring available free blocks and inodes
C) The min_dirs initialization of 999999 prevents finding the actual minimum
D) The loop iterates in the wrong direction through cylinder groups''',

    12: '''Backup superblock reads from cylinder groups 1-7 all return corrupted data. Only CG 0's backup appears valid. What causes the wrong backup locations to be accessed?

A) The cg_num bounds check incorrectly rejects valid cylinder group numbers
B) The location calculation multiplies by superblock size instead of blocks per CG
C) The backup superblock offset within each CG is not accounted for
D) The read function does not seek to the correct disk position'''
}

# Update input.txt files for questions 02-12
for q_num in range(2, 13):
    q_dir = os.path.join(base, f'question_{q_num:02d}')
    input_file = os.path.join(q_dir, 'input.txt')

    # Read current content
    with open(input_file, 'r') as f:
        content = f.read()

    # Check if Bug Identification Question section exists
    if '## Bug Identification Question' in content:
        # Find the section and check if it has content
        parts = content.split('## Bug Identification Question')
        if len(parts) == 2:
            # Check if section before ## Task is empty or just whitespace
            task_split = parts[1].split('## Task')
            if len(task_split) >= 2:
                mcq_section = task_split[0].strip()
                if not mcq_section or mcq_section == '':
                    # Need to add MCQ
                    new_content = parts[0] + '## Bug Identification Question\n\n' + mcq_questions[q_num] + '\n\n## Task' + task_split[1]
                    with open(input_file, 'w') as f:
                        f.write(new_content)
                    print(f'Updated question_{q_num:02d}/input.txt with MCQ')
                else:
                    print(f'question_{q_num:02d}/input.txt already has MCQ content')
    else:
        # Need to add the entire Bug Identification Question section before ## Task
        if '## Task' in content:
            parts = content.split('## Task')
            new_content = parts[0] + '## Bug Identification Question\n\n' + mcq_questions[q_num] + '\n\n## Task' + parts[1]

            # Also update the Task section to reflect MCQ format
            new_content = new_content.replace(
                '1. Identify which line(s) contain the bug\n2. Provide a fixed implementation of the buggy functions',
                '1. Identify the correct answer (A, B, C, or D)\n2. Provide a fixed implementation of the code'
            )
            new_content = new_content.replace(
                '1. The line number(s) that contain the bug and a brief explanation\n2. A corrected version of the code in a C code block',
                '1. The letter of the correct answer (A, B, C, or D)\n2. A corrected version of the code in a C code block'
            )

            with open(input_file, 'w') as f:
                f.write(new_content)
            print(f'Added Bug Identification Question section to question_{q_num:02d}/input.txt')
        else:
            print(f'question_{q_num:02d}/input.txt has unexpected format')

# Create output_structure.py for all 12 questions
output_structure_content = '''from pydantic import BaseModel


class Response_structure(BaseModel):
    """Expected response structure for debugging question with MCQ answer and code fix."""
    answer: str  # The MCQ answer letter (A, B, C, or D)
    code: str  # The corrected C code implementation
'''

for q_num in range(1, 13):
    q_dir = os.path.join(base, f'question_{q_num:02d}')
    output_file = os.path.join(q_dir, 'output_structure.py')

    with open(output_file, 'w') as f:
        f.write(output_structure_content)
    print(f'Created question_{q_num:02d}/output_structure.py')

print('\nAll fixes applied successfully!')
