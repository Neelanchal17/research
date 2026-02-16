#!/usr/bin/env python3
"""
Reference answer for: Disk Benchmark Suite
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static unsigned int bench_rand_seed = 12345;

static unsigned int bench_rand(void) {
    bench_rand_seed = bench_rand_seed * 1103515245 + 12345;
    return (bench_rand_seed / 65536) % 32768;
}

static void add_result(DiskBenchmarkSuite *bench, const char *name, BenchmarkResult result) {
    if (bench->result_count < MAX_RESULTS) {
        strncpy(bench->results[bench->result_count].name, name, 63);
        bench->results[bench->result_count].name[63] = '\\0';
        bench->results[bench->result_count].result = result;
        bench->result_count++;
    }
}

void bench_init(DiskBenchmarkSuite *bench, Disk *disk) {
    memset(bench, 0, sizeof(DiskBenchmarkSuite));
    bench->disk = disk;
    bench->result_count = 0;
    bench_rand_seed = 12345;
}

BenchmarkResult bench_run_sequential_read(DiskBenchmarkSuite *bench, int num_iterations, int block_size_sectors) {
    BenchmarkResult result = {0};
    uint8_t buffer[65536];  /* Max 128 sectors */
    clock_t start, end;
    float total_latency = 0.0f;

    int bytes_per_block = block_size_sectors * SECTOR_SIZE;
    int total_bytes = 0;

    start = clock();
    for (int i = 0; i < num_iterations; i++) {
        clock_t io_start = clock();
        mock_disk_read(bench->disk, i * block_size_sectors, block_size_sectors, buffer);
        clock_t io_end = clock();

        float latency_ms = ((float)(io_end - io_start) / CLOCKS_PER_SEC) * 1000.0f;
        total_latency += latency_ms;
        total_bytes += bytes_per_block;
    }
    end = clock();

    float elapsed_sec = (float)(end - start) / CLOCKS_PER_SEC;
    if (elapsed_sec < 0.000001f) elapsed_sec = 0.000001f;

    result.throughput_mbps = (float)total_bytes / (1024.0f * 1024.0f) / elapsed_sec;
    result.iops = (float)num_iterations / elapsed_sec;
    result.latency_avg_ms = total_latency / (float)num_iterations;
    result.latency_p99_ms = result.latency_avg_ms * 2.0f;  /* Approximation */

    add_result(bench, "sequential_read", result);
    return result;
}

BenchmarkResult bench_run_random_read(DiskBenchmarkSuite *bench, int num_iterations, int block_size_sectors) {
    BenchmarkResult result = {0};
    uint8_t buffer[65536];
    clock_t start, end;
    float total_latency = 0.0f;
    float max_latency = 0.0f;

    int max_sector = mock_disk_get_num_sectors(bench->disk) - block_size_sectors;
    if (max_sector < 1) max_sector = 1;

    int bytes_per_block = block_size_sectors * SECTOR_SIZE;
    int total_bytes = 0;

    start = clock();
    for (int i = 0; i < num_iterations; i++) {
        int sector = bench_rand() % max_sector;
        clock_t io_start = clock();
        mock_disk_read(bench->disk, sector, block_size_sectors, buffer);
        clock_t io_end = clock();

        float latency_ms = ((float)(io_end - io_start) / CLOCKS_PER_SEC) * 1000.0f;
        total_latency += latency_ms;
        if (latency_ms > max_latency) max_latency = latency_ms;
        total_bytes += bytes_per_block;
    }
    end = clock();

    float elapsed_sec = (float)(end - start) / CLOCKS_PER_SEC;
    if (elapsed_sec < 0.000001f) elapsed_sec = 0.000001f;

    result.throughput_mbps = (float)total_bytes / (1024.0f * 1024.0f) / elapsed_sec;
    result.iops = (float)num_iterations / elapsed_sec;
    result.latency_avg_ms = total_latency / (float)num_iterations;
    result.latency_p99_ms = max_latency;

    add_result(bench, "random_read", result);
    return result;
}

int bench_run_full_suite(DiskBenchmarkSuite *bench) {
    bench->result_count = 0;

    /* Sequential read 64K */
    bench_run_sequential_read(bench, 10, 128);

    /* Random read 4K */
    bench_run_random_read(bench, 100, 8);

    return bench->result_count;
}

int bench_generate_report(DiskBenchmarkSuite *bench, char *buffer, int buffer_size) {
    int pos = 0;

    pos += snprintf(buffer + pos, buffer_size - pos,
                    "============================================================\\n");
    pos += snprintf(buffer + pos, buffer_size - pos,
                    "DISK BENCHMARK REPORT\\n");
    pos += snprintf(buffer + pos, buffer_size - pos,
                    "============================================================\\n");
    pos += snprintf(buffer + pos, buffer_size - pos,
                    "sequential and random read BENCHMARK results\\n\\n");

    for (int i = 0; i < bench->result_count && pos < buffer_size - 200; i++) {
        BenchmarkEntry *entry = &bench->results[i];
        pos += snprintf(buffer + pos, buffer_size - pos,
                        "%s:\\n", entry->name);
        pos += snprintf(buffer + pos, buffer_size - pos,
                        "----------------------------------------\\n");
        pos += snprintf(buffer + pos, buffer_size - pos,
                        "  throughput_mbps: %.2f\\n", entry->result.throughput_mbps);
        pos += snprintf(buffer + pos, buffer_size - pos,
                        "  iops: %.2f\\n", entry->result.iops);
        pos += snprintf(buffer + pos, buffer_size - pos,
                        "  latency_avg_ms: %.4f\\n", entry->result.latency_avg_ms);
        pos += snprintf(buffer + pos, buffer_size - pos,
                        "  latency_p99_ms: %.4f\\n\\n", entry->result.latency_p99_ms);
    }

    pos += snprintf(buffer + pos, buffer_size - pos,
                    "============================================================\\n");
    pos += snprintf(buffer + pos, buffer_size - pos,
                    "END OF REPORT\\n");
    pos += snprintf(buffer + pos, buffer_size - pos,
                    "============================================================\\n");

    return pos;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)


if __name__ == "__main__":
    print(get_reference_answer())
