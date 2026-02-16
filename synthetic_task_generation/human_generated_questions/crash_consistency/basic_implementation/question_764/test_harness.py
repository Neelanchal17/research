#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define PAGE_SIZE 4096
#define INVALID_PPA 0xFFFFFFFF
#define OOB_SIZE 64
#define NUM_PAGES 1000

/* Simulated NAND */
static char nand_data[NUM_PAGES][PAGE_SIZE];
static struct page_oob nand_oob[NUM_PAGES];

struct page_oob {
    uint32_t lpa;
    uint32_t sequence;
    uint32_t checksum;
};

void nand_write_page_with_oob(uint32_t ppa, void *data, struct page_oob *oob) {
    memcpy(nand_data[ppa], data, PAGE_SIZE);
    memcpy(&nand_oob[ppa], oob, sizeof(struct page_oob));
}

void nand_read_page(uint32_t ppa, void *data) {
    memcpy(data, nand_data[ppa], PAGE_SIZE);
}

void nand_read_oob(uint32_t ppa, struct page_oob *oob) {
    memcpy(oob, &nand_oob[ppa], sizeof(struct page_oob));
}

uint32_t calculate_checksum(void *data, int len) { return 0; }

/* Student code */
__STUDENT_CODE__

int main() {
    /* Initialize FTL */
    struct ftl_state ftl;
    ftl.l2p_map = calloc(100, sizeof(uint32_t));
    for (int i = 0; i < 100; i++) ftl.l2p_map[i] = INVALID_PPA;
    ftl.num_lpages = 100;
    ftl.next_free_ppa = 0;
    ftl.sequence = 0;

    /* Initialize OOB as invalid */
    for (int i = 0; i < NUM_PAGES; i++) nand_oob[i].lpa = INVALID_PPA;

    /* Write some data */
    char test_data[PAGE_SIZE] = "TEST DATA";
    ftl_write(&ftl, 5, test_data);
    ftl_write(&ftl, 10, test_data);

    /* Simulate power loss - clear RAM mapping */
    memset(ftl.l2p_map, 0xFF, 100 * sizeof(uint32_t));
    ftl.next_free_ppa = 0;

    /* Recover from NAND */
    ftl_recover(&ftl, NUM_PAGES);

    /* Verify mapping recovered */
    int pass = (ftl.l2p_map[5] != INVALID_PPA) && (ftl.l2p_map[10] != INVALID_PPA);
    printf("Test recovery: %s\n", pass ? "PASS" : "FAIL");

    free(ftl.l2p_map);
    return pass ? 0 : 1;
}