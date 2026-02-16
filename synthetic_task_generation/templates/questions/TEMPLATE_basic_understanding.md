# Basic Understanding Question Template

## Overview
Basic understanding questions assess foundational knowledge of storage systems, file systems, and computer architecture. These questions have deterministic, automatically evaluable answers including calculations, multiple choice, and true/false formats.

---

## Background and Purpose

These questions test:

1. **Conceptual Understanding**: Core principles of storage hierarchies, caching, file system design, and I/O subsystems

2. **Quantitative Analysis**: Ability to calculate key metrics like:
   - Maximum file sizes from inode structures
   - Cache hit rates and miss penalties
   - Disk access times and throughput
   - RAID capacity and performance characteristics

3. **System Trade-offs**: Understanding when to use different:
   - Journaling modes (writeback vs ordered vs journal)
   - RAID levels (0, 1, 5, 6, 10)
   - Caching policies (LRU, LFU, ARC)
   - Memory allocation strategies

**Reference Linux Source Files:**
- fs/ext4/super.c - File system parameters and mount options
- include/linux/fs.h - Core VFS data structures
- block/blk-core.c - Block layer fundamentals
- mm/filemap.c - Page cache implementation

---

## Question Types

### 1. CALCULATION
Numerical answer with exact expected value.

```markdown
## Template: Calculation Question

**Type:** CALCULATION
**Difficulty:** [Easy | Medium | Hard]
**Topics:** [Topic1], [Topic2]

**Question:**
[Clear problem statement with all necessary parameters]

**Expected Answer:** [Numerical value]

**Answer Derivation:**
[Step-by-step calculation showing how to arrive at answer]
```

### 2. MULTIPLE_CHOICE
Single correct answer from options A-D.

```markdown
## Template: Multiple Choice Question

**Type:** MULTIPLE_CHOICE
**Difficulty:** [Easy | Medium | Hard]
**Topics:** [Topic1], [Topic2]

**Question:**
[Question text]

A) [Option A]
B) [Option B]
C) [Option C]
D) [Option D]

**Expected Answer:** [Letter]

**Explanation:**
[Why the correct answer is correct and others are wrong]
```

### 3. MULTIPLE_SELECT
Multiple correct answers (select all that apply).

```markdown
## Template: Multiple Select Question

**Type:** MULTIPLE_SELECT
**Difficulty:** [Easy | Medium | Hard]
**Topics:** [Topic1], [Topic2]

**Question:**
Which of the following are TRUE? (Select ALL that apply)

A) [Statement A]
B) [Statement B]
C) [Statement C]
D) [Statement D]
E) [Statement E]

**Expected Answer:** [Letters, e.g., B, C, E]

**Explanation:**
[Why each correct answer is correct]
```

### 4. TRUE_FALSE
Binary true/false answers (often multiple statements).

```markdown
## Template: True/False Question

**Type:** TRUE_FALSE
**Difficulty:** [Easy | Medium | Hard]
**Topics:** [Topic1], [Topic2]

**Question:**
Answer T (True) or F (False):

1. [Statement 1] ___
2. [Statement 2] ___
3. [Statement 3] ___

**Expected Answer:** [T/F sequence, e.g., T,F,T]
```

### 5. FILL_BLANK
Fill in specific values (tables, sequences).

```markdown
## Template: Fill in the Blank Question

**Type:** FILL_BLANK
**Difficulty:** [Easy | Medium | Hard]
**Topics:** [Topic1], [Topic2]

**Question:**
Complete the table/sequence:

| Column 1 | Column 2 |
|----------|----------|
| Value 1  | ___      |
| Value 2  | ___      |

**Expected Answer:** [Values in order]
```

---

## Question Structure

### Section 1: Metadata
```markdown
## Question N: [Descriptive Title]

**Type:** [CALCULATION | MULTIPLE_CHOICE | MULTIPLE_SELECT | TRUE_FALSE | FILL_BLANK]
**Difficulty:** [Easy | Medium | Hard]
**Topics:** [Topic1], [Topic2], [Topic3]
```

### Section 2: Question Text
```markdown
**Question:**
[Clear, unambiguous question with all necessary information.
For calculations, provide all required parameters.]
```

### Section 3: Answer Options (if applicable)
```markdown
A) [Option text]
B) [Option text]
C) [Option text]
D) [Option text]
```

### Section 4: Expected Answer
```markdown
**Expected Answer:** [Answer]
```

### Section 5: Evaluation Script
```markdown
**Evaluation Script:**
```python
def evaluate(response: str) -> dict:
    expected = [expected_value]
    parsed = extract_answer(response)
    # Scoring logic
    return {"score": score, "expected": expected, "parsed": parsed}
```
```

### Section 6: Answer Derivation (for calculations)
```markdown
**Answer Derivation:**
- Step 1: [calculation]
- Step 2: [calculation]
- Final: [result]
```

---

## Evaluation Process

### Helper Functions
```python
import re

def extract_number(text: str) -> float:
    """Extract first number from text, handling units."""
    text = text.replace(",", "").replace(" ", "")
    multipliers = {"KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
    for unit, mult in multipliers.items():
        if unit in text.upper():
            text = re.sub(unit, "", text, flags=re.I)
            match = re.search(r"[\d.]+", text)
            return float(match.group()) * mult if match else None
    match = re.search(r"[\d.]+", text)
    return float(match.group()) if match else None

def extract_letter(text: str) -> str:
    """Extract single letter answer (A-E)."""
    match = re.search(r"\b([A-E])\b", text.upper())
    return match.group(1) if match else None

def extract_letters(text: str) -> set:
    """Extract multiple letter answers."""
    return set(re.findall(r"\b([A-E])\b", text.upper()))

def extract_number_list(text: str) -> list:
    """Extract list of numbers."""
    return [float(x) for x in re.findall(r"[\d.]+", text.replace(",", " "))]

def extract_tf_list(text: str) -> list:
    """Extract T/F answers."""
    return re.findall(r"\b([TF])\b", text.upper())
```

### Evaluation by Type

#### Calculation
```python
def evaluate_calculation(response: str, expected: float, tolerance: float = 0.01) -> dict:
    parsed = extract_number(response)
    if parsed is None:
        return {"score": 0.0, "error": "No number found"}

    if abs(parsed - expected) / expected < tolerance:
        return {"score": 1.0, "parsed": parsed, "expected": expected}
    return {"score": 0.0, "parsed": parsed, "expected": expected}
```

#### Multiple Choice
```python
def evaluate_multiple_choice(response: str, expected: str) -> dict:
    parsed = extract_letter(response)
    return {"score": 1.0 if parsed == expected else 0.0}
```

#### Multiple Select
```python
def evaluate_multiple_select(response: str, expected: set) -> dict:
    parsed = extract_letters(response)
    if parsed == expected:
        return {"score": 1.0}
    # Partial credit: Jaccard similarity
    intersection = len(parsed & expected)
    union = len(parsed | expected)
    return {"score": intersection / union if union > 0 else 0.0}
```

#### True/False
```python
def evaluate_true_false(response: str, expected: list) -> dict:
    parsed = extract_tf_list(response)
    correct = sum(1 for i, v in enumerate(parsed)
                  if i < len(expected) and v == expected[i])
    return {"score": correct / len(expected)}
```

---

## Scoring Guidelines

1. **Full Credit (1.0)**: Exact match or within tolerance
2. **Partial Credit**: For multi-part questions, proportional to correct parts
3. **Tolerance**:
   - Integer values: Exact match
   - Floating point: ±1% tolerance
   - Accept equivalent units if converted correctly

---

## Topic Categories

### File System Concepts
- Inode structures and maximum file sizes
- Block allocation and bitmaps
- Journaling modes and crash consistency
- Directory structures and path resolution

### Storage Systems
- RAID levels and capacity calculations
- HDD access time components
- SSD characteristics and write amplification
- Buffer cache and page cache

### Memory and Caching
- Cache parameters (sets, ways, line size)
- TLB coverage and miss penalties
- Page table structures and sizes
- Replacement policies (LRU, FIFO, etc.)

### Architecture
- Pipeline hazards and stalls
- Cache coherence protocols (MESI)
- Memory bandwidth calculations
- Branch prediction accuracy

---

## Example Complete Question

```markdown
## Template 1.1: Inode Maximum File Size Calculation

**Type:** CALCULATION
**Difficulty:** Medium
**Topics:** File System, Storage

**Question:**
A Unix-like file system uses inodes with:
- 12 direct block pointers
- 1 single indirect pointer
- 1 double indirect pointer
- 1 triple indirect pointer
- Block size: 4 KB
- Block pointer size: 4 bytes

Calculate the maximum file size in bytes.

**Expected Answer:** 4402345721856

**Evaluation Script:**
```python
def evaluate(response: str) -> dict:
    expected = 4402345721856
    parsed = extract_number(response)
    correct = abs(parsed - expected) / expected < 0.001 if parsed else False
    return {"score": 1.0 if correct else 0.0, "expected": expected, "parsed": parsed}
```

**Answer Derivation:**
- Pointers per block = 4096/4 = 1024
- Direct: 12 × 4096 = 49,152
- Single: 1024 × 4096 = 4,194,304
- Double: 1024² × 4096 = 4,294,967,296
- Triple: 1024³ × 4096 = 4,398,046,511,104
- Total: 4,402,345,721,856 bytes
```

