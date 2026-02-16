# Performance Modeling Question Template

## Overview
Performance modeling questions require students to analyze C code that models storage system behavior and derive quantitative performance characteristics. Students must extract implicit formulas from code and calculate specific metrics.

---

## Background and Purpose

Unlike basic understanding questions that test known formulas, performance modeling questions require:

1. **Code Analysis**: Reading C code that models storage system behavior and extracting the implicit performance formulas

2. **Parameter Identification**: Identifying key parameters from code:
   - Queue depths and service rates
   - Cache sizes and replacement policies
   - Block sizes and addressing schemes
   - Parallelism factors (channels, disks, cores)

3. **Metric Calculation**: Computing performance metrics including:
   - Throughput (IOPS, MB/s, ops/sec)
   - Latency (average, tail, percentile)
   - Utilization and efficiency ratios
   - Queue lengths and wait times

4. **System Modeling**: Understanding common models:
   - M/M/1 queuing for I/O subsystems
   - Multi-level caching with working sets
   - Parallel disk arrays (RAID striping)
   - Flash translation layer mapping

**Reference Linux Source Files:**
- block/blk-mq.c - Multi-queue block layer (queue modeling)
- drivers/nvme/host/core.c - NVMe driver (SSD performance)
- drivers/md/raid0.c - RAID-0 striping implementation
- mm/workingset.c - Working set detection for caching

**Key Formulas (derived from code analysis):**
- M/M/1: L = ρ/(1-ρ), W = 1/(μ-λ), where ρ = λ/μ
- RAID-0: Throughput = N × single_disk_throughput
- HDD: Access_time = Seek + Rotation/2 + Transfer
- Multi-level index: Reads = 1 + indirection_level + 1

---

## Question Structure

### Section 1: Metadata
```markdown
## Performance Modeling Question N: [Descriptive Title]

**Type:** CALCULATION
**Difficulty:** [Easy | Medium | Hard]
**Topics:** [Topic1], [Topic2], Performance Modeling
```

### Section 2: System Code
Provide C code that models the system behavior. The code should:
- Be self-contained and readable
- Include clear structure definitions with parameters
- Implement the performance-relevant logic
- Have embedded numerical values for calculation

```markdown
**System Code:**
```c
#include <stdio.h>

typedef struct {
    int parameter1;
    double parameter2;
    // ... configuration values
} SystemConfig;

// Function that implements the performance model
double calculate_metric(SystemConfig *cfg, int input) {
    // Performance logic here
    return result;
}

int main() {
    SystemConfig cfg = {
        .parameter1 = 8,
        .parameter2 = 150.0,
        // ... specific values for this question
    };

    // Task: Calculate [specific metric]
    return 0;
}
```
```

### Section 3: Task Description
```markdown
**Task:**
Analyze the [system type] implementation above. Calculate [specific metric]
with units [units].
```

### Section 4: Expected Answer
```markdown
**Expected Answer:** [Numerical value with units]
```

### Section 5: Evaluation Script
```markdown
**Evaluation Script:**
```python
def evaluate(response: str) -> dict:
    import re
    expected = [expected_value]
    numbers = re.findall(r"(\d+(?:\.\d+)?)", response)
    if numbers:
        parsed = float(numbers[-1])
        tolerance = expected * 0.02  # 2% tolerance
        return {"score": 1.0 if abs(parsed - expected) < tolerance else 0.0}
    return {"score": 0.0}
```
```

### Section 6: Answer Derivation
```markdown
**Answer Derivation:**
Formulas from code:
- [Formula 1 derived from function logic]
- [Formula 2 derived from struct parameters]
- [Step-by-step calculation]
- [Final result]
```

---

## Performance Model Categories

### 1. Storage Array Models (RAID)
```c
typedef struct {
    int num_disks;
    double seq_bandwidth_per_disk;  // MB/s
    double random_iops_per_disk;
    int stripe_size_kb;
} RAID0Config;

double raid0_throughput(RAID0Config *cfg) {
    return cfg->num_disks * cfg->seq_bandwidth_per_disk;
}
```

**Metrics to calculate:**
- Sequential throughput (MB/s)
- Random IOPS
- Effective capacity
- Rebuild time

### 2. HDD Access Time Models
```c
typedef struct {
    int rpm;
    double avg_seek_ms;
    double transfer_rate_mbs;
} HDDConfig;

double hdd_access_time_ms(HDDConfig *hdd, int block_size_bytes) {
    double rotation_time_ms = (60.0 / hdd->rpm) * 1000.0;
    double avg_rotational_latency = rotation_time_ms / 2.0;
    double transfer_time_ms = (block_size_bytes / (1024.0 * 1024.0)) /
                               hdd->transfer_rate_mbs * 1000.0;
    return hdd->avg_seek_ms + avg_rotational_latency + transfer_time_ms;
}
```

**Metrics to calculate:**
- Average access time
- Maximum IOPS
- Sequential vs random performance ratio

### 3. SSD Channel Models
```c
typedef struct {
    int num_channels;
    double page_read_latency_us;
    int page_size_bytes;
    int queue_depth;
} SSDConfig;

double ssd_max_iops(SSDConfig *ssd) {
    double single_channel_iops = 1000000.0 / ssd->page_read_latency_us;
    return single_channel_iops * ssd->num_channels;
}
```

**Metrics to calculate:**
- Maximum IOPS
- Bandwidth (MB/s)
- Queue depth requirements
- Channel utilization

### 4. Cache/Buffer Models
```c
typedef struct {
    int cache_size_blocks;
    int total_unique_blocks;
    double temporal_locality;
    double hot_set_fraction;
} CacheWorkload;

double estimate_hit_rate(CacheWorkload *wl) {
    int hot_blocks = wl->total_unique_blocks * wl->hot_set_fraction;
    bool hot_fits = (hot_blocks <= wl->cache_size_blocks);
    double hot_hit_rate = hot_fits ? 1.0 :
                          (double)wl->cache_size_blocks / hot_blocks;
    // ... working set model
}
```

**Metrics to calculate:**
- Hit rate percentage
- Miss rate
- Effective access time
- Working set coverage

### 5. Queuing Models (M/M/1)
```c
typedef struct {
    double arrival_rate;    // lambda (requests/sec)
    double service_rate;    // mu (requests/sec)
} QueueModel;

double queue_utilization(QueueModel *q) {
    return q->arrival_rate / q->service_rate;
}

double queue_avg_length(QueueModel *q) {
    double rho = queue_utilization(q);
    return rho / (1.0 - rho);
}

double queue_avg_wait_time(QueueModel *q) {
    return 1.0 / (q->service_rate - q->arrival_rate);
}
```

**Metrics to calculate:**
- Utilization (ρ)
- Average queue length (L)
- Average wait time (W)
- Average queue wait (Wq)

### 6. File System Index Models
```c
typedef struct {
    int block_size;
    int pointer_size;
    int direct_pointers;
    int ptrs_per_block;  // computed
} InodeConfig;

int get_indirection_level(InodeConfig *cfg, long block_num) {
    if (block_num < cfg->direct_pointers) return 0;
    block_num -= cfg->direct_pointers;

    if (block_num < cfg->ptrs_per_block) return 1;
    block_num -= cfg->ptrs_per_block;

    long double_range = (long)cfg->ptrs_per_block * cfg->ptrs_per_block;
    if (block_num < double_range) return 2;

    return 3;
}
```

**Metrics to calculate:**
- Indirection level for byte offset
- Number of block reads required
- Maximum file size

---

## Evaluation Process

### Step 1: Parse Response
Extract numerical answer from student response:

```python
import re

def extract_answer(response: str) -> float:
    """Extract numerical answer, handling various formats."""
    # Remove commas in numbers
    response = response.replace(",", "")

    # Find all numbers
    numbers = re.findall(r"(\d+(?:\.\d+)?)", response)

    if not numbers:
        return None

    # Usually the last number is the answer
    return float(numbers[-1])
```

### Step 2: Compare with Expected
```python
def evaluate_performance_model(response: str, expected: float,
                                tolerance_pct: float = 2.0) -> dict:
    parsed = extract_answer(response)

    if parsed is None:
        return {"score": 0.0, "error": "No numerical answer found"}

    # Calculate tolerance
    tolerance = expected * (tolerance_pct / 100.0)

    if abs(parsed - expected) <= tolerance:
        return {
            "score": 1.0,
            "parsed": parsed,
            "expected": expected,
            "within_tolerance": True
        }

    return {
        "score": 0.0,
        "parsed": parsed,
        "expected": expected,
        "within_tolerance": False
    }
```

### Step 3: Multi-Part Questions
For questions with multiple metrics:

```python
def evaluate_multi_part(response: str, expected_values: list,
                        tolerance_pct: float = 2.0) -> dict:
    parsed = extract_number_list(response)

    if len(parsed) < len(expected_values):
        return {"score": 0.0, "error": "Not enough values provided"}

    correct = 0
    for i, expected in enumerate(expected_values):
        tolerance = expected * (tolerance_pct / 100.0)
        if abs(parsed[i] - expected) <= tolerance:
            correct += 1

    return {
        "score": correct / len(expected_values),
        "correct": correct,
        "total": len(expected_values)
    }
```

---

## Scoring Guidelines

1. **Numerical Tolerance:**
   - Integer values: Exact match or ±1
   - Floating point: ±1-5% tolerance
   - Large numbers: ±2% tolerance

2. **Partial Credit:**
   - Multi-part questions: Proportional to correct parts
   - Correct formula but calculation error: 50%
   - Correct approach but wrong parameters: 30%

3. **Unit Handling:**
   - Accept equivalent units (MB vs MiB with conversion)
   - Penalize unit errors in final answer

---

## Example Complete Question

```markdown
## Template 3.2: HDD Access Time Model

**Type:** CALCULATION
**Difficulty:** Medium
**Topics:** Hard Disk Drive, Performance Modeling

**System Code:**
```c
#include <stdio.h>

typedef struct {
    int rpm;                    // Rotational speed
    double avg_seek_ms;         // Average seek time in ms
    double transfer_rate_mbs;   // Transfer rate in MB/s
} HDDConfig;

double hdd_random_read_time_ms(HDDConfig *hdd, int block_size_bytes) {
    double rotation_time_ms = (60.0 / hdd->rpm) * 1000.0;
    double avg_rotational_latency = rotation_time_ms / 2.0;
    double transfer_time_ms = (block_size_bytes / (1024.0 * 1024.0)) /
                               hdd->transfer_rate_mbs * 1000.0;
    return hdd->avg_seek_ms + avg_rotational_latency + transfer_time_ms;
}

int main() {
    HDDConfig hdd = {
        .rpm = 7200,
        .avg_seek_ms = 8.0,
        .transfer_rate_mbs = 150.0
    };
    int block_size = 4096;  // 4 KB
    // Task: Calculate the average time for a random 4KB read
    return 0;
}
```

**Task:**
Analyze the HDD model above. Calculate the average time to read a random
4KB block in milliseconds.

**Expected Answer:** 12.2 ms

**Evaluation Script:**
```python
def evaluate(response: str) -> dict:
    import re
    expected = 12.2
    numbers = re.findall(r"(\d+(?:\.\d+)?)", response)
    if numbers:
        parsed = float(numbers[-1])
        return {"score": 1.0 if abs(parsed - expected) < 0.5 else 0.0}
    return {"score": 0.0}
```

**Answer Derivation:**
Formulas from code:
- Rotational latency = (60/rpm)/2 * 1000 = (60/7200)/2 * 1000 = 4.17 ms
- Transfer time = (4096/1024/1024) / 150 * 1000 = 0.026 ms
- Total = seek + rotation + transfer = 8 + 4.17 + 0.026 = 12.2 ms
```

