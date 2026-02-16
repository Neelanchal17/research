/*
 * Code: Deadline I/O Scheduler Data Structures
 * Source: linux/block/mq-deadline.c
 * Lines: 62-113
 *
 * Description:
 * These data structures implement the deadline I/O scheduler which uses
 * elevator-style SCAN algorithm for disk scheduling. The scheduler maintains:
 * - sort_list[]: Red-black tree sorted by sector address (like disk tracks)
 * - fifo_list[]: Arrival-ordered list to prevent starvation with deadlines
 * - latest_pos[]: Tracks current head position for seek optimization
 *
 * Chapter 37 Concepts:
 * - Disk Scheduling (Section 37.5): SCAN/Elevator algorithm
 * - Seek Time optimization: Sorting requests by sector position
 * - Starvation prevention: fifo_expire settings enforce deadlines
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND CONSTANTS
 * =============================================================================
 */

/* Data direction - reads vs writes have different priorities */
enum dd_data_dir {
	DD_READ  = 0,
	DD_WRITE = 1,
};
#define DD_DIR_COUNT  2

/* Priority classes - matching Linux I/O priority classes */
enum dd_prio {
	DD_RT_PRIO   = 0,  /* Real-time priority */
	DD_BE_PRIO   = 1,  /* Best-effort priority */
	DD_IDLE_PRIO = 2,  /* Idle priority */
};
#define DD_PRIO_COUNT  3

/* I/O priority classes from include/linux/ioprio.h */
enum {
	IOPRIO_CLASS_NONE = 0,  /* No class specified */
	IOPRIO_CLASS_RT   = 1,  /* Real-time class */
	IOPRIO_CLASS_BE   = 2,  /* Best-effort class */
	IOPRIO_CLASS_IDLE = 3,  /* Idle class */
};

/* sector_t - Type for sector addresses (usually 64-bit) */
typedef unsigned long long sector_t;

/*
 * rb_root - Red-black tree root
 *
 * Red-black trees provide O(log n) insertion, deletion, and lookup.
 * Used here to keep requests sorted by sector address for SCAN algorithm.
 */
struct rb_root {
	struct rb_node *rb_node;  /* Root node of tree */
};

/*
 * list_head - Doubly-linked list
 *
 * Used for FIFO ordering to track when requests arrived.
 * Essential for deadline enforcement and starvation prevention.
 */
struct list_head {
	struct list_head *next, *prev;
};

/*
 * =============================================================================
 * MAIN DATA STRUCTURES
 * =============================================================================
 */

struct io_stats_per_prio {
	uint32_t inserted;
	uint32_t merged;
	uint32_t dispatched;
	atomic_t completed;
};

/*
 * Deadline scheduler data per I/O priority (enum dd_prio). Requests are
 * present on both sort_list[] and fifo_list[].
 */
struct dd_per_prio {
	struct rb_root sort_list[DD_DIR_COUNT];     /* Sorted by sector for SCAN */
	struct list_head fifo_list[DD_DIR_COUNT];   /* Ordered by arrival time */
	/* Position of the most recently dispatched request (head position). */
	sector_t latest_pos[DD_DIR_COUNT];
	struct io_stats_per_prio stats;
};

struct deadline_data {
	/*
	 * run time data
	 */

	struct list_head dispatch;
	struct dd_per_prio per_prio[DD_PRIO_COUNT];

	/* Data direction of latest dispatched request. */
	enum dd_data_dir last_dir;
	unsigned int batching;		/* number of sequential requests made */
	unsigned int starved;		/* times reads have starved writes */

	/*
	 * settings that change how the i/o scheduler behaves
	 */
	int fifo_expire[DD_DIR_COUNT];  /* Deadline for starvation prevention */
	int fifo_batch;                  /* Batch size for sequential requests */
	int writes_starved;
	int front_merges;
	u32 async_depth;
	int prio_aging_expire;

	spinlock_t lock;
};

/* Maps an I/O priority class to a deadline scheduler priority. */
static const enum dd_prio ioprio_class_to_prio[] = {
	[IOPRIO_CLASS_NONE]	= DD_BE_PRIO,
	[IOPRIO_CLASS_RT]	= DD_RT_PRIO,
	[IOPRIO_CLASS_BE]	= DD_BE_PRIO,
	[IOPRIO_CLASS_IDLE]	= DD_IDLE_PRIO,
};
