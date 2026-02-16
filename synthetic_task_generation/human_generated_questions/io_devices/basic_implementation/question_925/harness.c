#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>

// Global mock state
uint8_t mock_status = 0;
uint8_t mock_last_data = 0;
int mock_read_count = 0;
int mock_reads_until_ready = 0;

// Mock inb/outb
uint8_t inb(uint16_t port) {
    if (port == 0x3F0) { // STATUS
        mock_read_count++;
        if (mock_read_count >= mock_reads_until_ready) {
            return 0x01; // READY=1, BUSY=0
        } else {
            return 0x80; // READY=0, BUSY=1 (or just BUSY)
        }
    }
    return 0xFF;
}

void outb(uint16_t port, uint8_t data) {
    if (port == 0x3F1) { // DATA
        mock_last_data = data;
    }
}

/* Student's implementation prototype */
void mt80_print_char(char c);

int main() {
    int passed = 0;
    int total = 0;

    // Test 1: Immediate Success
    // Device is ready immediately
    mock_status = 0x01;
    mock_last_data = 0;
    mock_read_count = 0;
    mock_reads_until_ready = 0;

    total++;
    mt80_print_char('A');
    if (mock_last_data == 'A') {
        printf("Test 1 (Immediate Write): PASS\n");
        passed++;
    } else {
        printf("Test 1 (Immediate Write): FAIL (Expected 'A', got '%c')\n", mock_last_data);
    }

    // Test 2: Polling required
    // Device is busy for 5 reads, then ready
    mock_last_data = 0;
    mock_read_count = 0;
    mock_reads_until_ready = 5;

    total++;
    mt80_print_char('B');
    if (mock_last_data == 'B') {
        if (mock_read_count >= 5) {
             printf("Test 2 (Polling): PASS\n");
             passed++;
        } else {
             printf("Test 2 (Polling): FAIL (Did not poll enough, reads=%d)\n", mock_read_count);
        }
    } else {
        printf("Test 2 (Polling): FAIL (Expected 'B', got '%c')\n", mock_last_data);
    }

    // Test 3: Bitmask Logic Check
    mock_last_data = 0;
    mock_read_count = 0;
    mock_reads_until_ready = 3; 

    total++;
    mt80_print_char('C');
    if (mock_last_data == 'C') {
        printf("Test 3 (Wait logic): PASS\n");
        passed++;
    } else {
        printf("Test 3 (Wait logic): FAIL\n");
    }

    printf("Score: %d/%d\n", passed, total);
    return (passed == total) ? 0 : 1;
}
