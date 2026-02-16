#!/usr/bin/env python3
"""
Script to add Background sections to io_devices questions that are missing them.

This script processes questions in the following categories:
- basic_understanding
- debugging
- new_feature_development
- performance_modeling
- performance_optimizations

It adds a contextual Background section after the title for questions that don't have one.
"""

import os
import re
from pathlib import Path

# Base directory for io_devices questions
BASE_DIR = Path("/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/io_devices")

# Categories to process (those missing background sections)
CATEGORIES_TO_PROCESS = [
    "basic_understanding",
    "debugging",
    "new_feature_development",
    "performance_modeling",
    "performance_optimizations"
]

# Background text for each category
BACKGROUNDS = {
    "basic_understanding": """## Background

I/O devices enable computers to interact with the external world, including storage devices, network interfaces, and peripherals. The operating system communicates with devices through device drivers using a canonical protocol involving status, command, and data registers. Key I/O concepts include polling (where the CPU repeatedly checks device status), interrupts (where devices signal the CPU when ready), and Direct Memory Access (DMA) which allows devices to transfer data directly to memory without CPU involvement. Understanding these mechanisms is fundamental to systems programming and operating system design.""",

    "debugging": """## Background

I/O device drivers are critical system components that bridge hardware and software, making their correct implementation essential for system stability. Common issues in device drivers include improper interrupt handling (such as failing to acknowledge interrupts, causing interrupt storms), race conditions in concurrent access to device registers, and incorrect polling implementations that can lead to infinite loops or missed status changes. Device registers are typically declared as volatile to prevent compiler optimizations that could cause stale reads. Debugging device drivers requires understanding both the hardware protocol and low-level software interactions.""",

    "new_feature_development": """## Background

I/O device drivers must handle various real-world conditions including device timeouts, error recovery, and varying device response times. Modern drivers often implement features like configurable timeouts, retry mechanisms, and statistics collection for monitoring and debugging. The interaction between CPU and devices follows a canonical protocol using status, command, and data registers, with communication occurring through either polling or interrupt-driven I/O. Adding new features to drivers requires careful consideration of concurrency, error handling, and maintaining compatibility with existing functionality.""",

    "performance_modeling": """## Background

I/O performance analysis requires understanding the various components that contribute to overall latency and throughput. Key factors include CPU overhead from polling or interrupt handling, device processing time, data transfer rates, and software stack overhead. Polling-based I/O consumes CPU cycles continuously while waiting, whereas interrupt-driven I/O frees the CPU but incurs context-switch overhead. Direct Memory Access (DMA) reduces CPU involvement in data transfers but adds complexity. Performance modeling helps determine optimal strategies for different workload characteristics and device speeds.""",

    "performance_optimizations": """## Background

Optimizing I/O device performance involves minimizing CPU overhead while maintaining responsiveness. Key techniques include adaptive polling (adjusting poll intervals based on observed device behavior), batching operations to amortize overhead, and choosing between polling and interrupts based on expected device latency. For fast devices, polling may be more efficient due to lower overhead, while slower devices benefit from interrupt-driven I/O that frees the CPU. DMA can dramatically improve throughput by offloading data transfer from the CPU. Effective optimization requires understanding the trade-offs between latency, throughput, and CPU utilization."""
}


def has_background_section(content: str) -> bool:
    """Check if the content already has a Background section."""
    return bool(re.search(r'^##\s+Background', content, re.MULTILINE))


def add_background_after_title(content: str, background: str) -> str:
    """Add a background section after the title (first # heading)."""
    # Find the first heading (title)
    title_match = re.search(r'^(#\s+[^\n]+\n)', content)
    if not title_match:
        return content

    title_end = title_match.end()

    # Find the next section (## heading)
    next_section_match = re.search(r'^##\s+', content[title_end:], re.MULTILINE)

    if next_section_match:
        # Insert background between title and next section
        insert_pos = title_end + next_section_match.start()
        new_content = content[:insert_pos] + background + "\n\n" + content[insert_pos:]
    else:
        # No next section found, append after title
        new_content = content[:title_end] + "\n" + background + "\n\n" + content[title_end:]

    return new_content


def process_question(input_file: Path, category: str) -> bool:
    """Process a single question file. Returns True if modified."""
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            content = f.read()

        if has_background_section(content):
            return False

        background = BACKGROUNDS.get(category)
        if not background:
            print(f"  Warning: No background defined for category '{category}'")
            return False

        new_content = add_background_after_title(content, background)

        if new_content != content:
            with open(input_file, 'w', encoding='utf-8') as f:
                f.write(new_content)
            return True

        return False
    except Exception as e:
        print(f"  Error processing {input_file}: {e}")
        return False


def process_category(category: str) -> tuple:
    """Process all questions in a category. Returns (processed, modified) counts."""
    category_dir = BASE_DIR / category
    if not category_dir.exists():
        print(f"Category directory not found: {category_dir}")
        return (0, 0)

    processed = 0
    modified = 0

    # Find all question directories
    for question_dir in sorted(category_dir.iterdir()):
        if not question_dir.is_dir() or not question_dir.name.startswith("question_"):
            continue

        input_file = question_dir / "input.txt"
        if not input_file.exists():
            print(f"  Input file not found: {input_file}")
            continue

        processed += 1
        if process_question(input_file, category):
            modified += 1
            print(f"  Modified: {question_dir.name}")

    return (processed, modified)


def main():
    """Main entry point."""
    print("Adding Background sections to io_devices questions")
    print("=" * 60)

    total_processed = 0
    total_modified = 0

    for category in CATEGORIES_TO_PROCESS:
        print(f"\nProcessing category: {category}")
        print("-" * 40)

        processed, modified = process_category(category)
        total_processed += processed
        total_modified += modified

        print(f"  Processed: {processed}, Modified: {modified}")

    print("\n" + "=" * 60)
    print(f"Total processed: {total_processed}")
    print(f"Total modified: {total_modified}")


if __name__ == "__main__":
    main()
