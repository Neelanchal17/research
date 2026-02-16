/*
 * Code: Elevator SCAN Algorithm Implementation
 * Source: linux/block/mq-deadline.c
 * Function: deadline_from_pos()
 * Lines: 130-149
 *
 * Description:
 * This function implements the core of the SCAN (elevator) algorithm.
 * It searches the red-black tree (sorted by sector position) to find
 * the next request at or after the current head position. This minimizes
 * seek time by servicing requests in sector order, like an elevator
 * moving in one direction.
 *
 * Chapter 37 Concepts:
 * - Elevator/SCAN Algorithm (Section 37.5): Moves in one direction
 *   servicing requests in order of sector position
 * - Seek Time optimization: blk_rq_pos() returns sector address
 * - Track-based scheduling: Requests sorted like tracks on disk
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned long long sector_t;

/* Data direction */
enum dd_data_dir {
	DD_READ  = 0,
	DD_WRITE = 1,
};

/*
 * rb_node - Red-black tree node
 *
 * Each node contains pointers to left/right children and parent,
 * plus color information for tree balancing.
 */
struct rb_node {
	unsigned long __rb_parent_color;  /* Parent and color */
	struct rb_node *rb_right;         /* Right child */
	struct rb_node *rb_left;          /* Left child */
};

/*
 * rb_root - Red-black tree root
 */
struct rb_root {
	struct rb_node *rb_node;
};

/*
 * request - Block I/O request
 */
struct request {
	sector_t __sector;          /* Starting sector (accessed via blk_rq_pos) */
	struct rb_node rb_node;     /* Node in sort_list tree */
	/* ... other fields ... */
};

/*
 * dd_per_prio - Per-priority data for deadline scheduler
 */
struct dd_per_prio {
	struct rb_root sort_list[2];     /* Sorted by sector [READ/WRITE] */
	struct list_head fifo_list[2];   /* Sorted by arrival time */
	sector_t latest_pos[2];          /* Current head position */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * rb_entry_rq - Get request from rb_node
 * @node: rb_node pointer
 *
 * Converts an rb_node pointer to its containing request structure.
 */
#define rb_entry_rq(node)  rb_entry((node), struct request, rb_node)

/*
 * blk_rq_pos - Get starting sector of request
 * @rq: request
 *
 * Returns the sector address where this request's I/O begins.
 * This is the key used for sorting in the SCAN algorithm.
 */
static inline sector_t blk_rq_pos(const struct request *rq);

/*
 * deadline_rb_root - Get the rb_root for a request
 * @per_prio: per-priority data
 * @rq: request
 *
 * Returns the appropriate sort_list based on request direction.
 */
static inline struct rb_root *deadline_rb_root(struct dd_per_prio *per_prio,
					       struct request *rq);

/*
 * elv_rb_add - Add request to red-black tree
 * @root: tree root
 * @rq: request to add
 *
 * Inserts request into the tree sorted by sector position.
 */
static void elv_rb_add(struct rb_root *root, struct request *rq);

/*
 * elv_rb_del - Remove request from red-black tree
 * @root: tree root
 * @rq: request to remove
 */
static void elv_rb_del(struct rb_root *root, struct request *rq);

/*
 * =============================================================================
 * MAIN FUNCTIONS
 * =============================================================================
 */

/*
 * Return the first request for which blk_rq_pos() >= @pos.
 * This implements SCAN by finding the next sector in the sweep direction.
 */
static inline struct request *deadline_from_pos(struct dd_per_prio *per_prio,
				enum dd_data_dir data_dir, sector_t pos)
{
	struct rb_node *node = per_prio->sort_list[data_dir].rb_node;
	struct request *rq, *res = NULL;

	/* Binary search in red-black tree sorted by sector position */
	while (node) {
		rq = rb_entry_rq(node);
		if (blk_rq_pos(rq) >= pos) {
			/* This request is at or after current position */
			res = rq;
			node = node->rb_left;  /* Look for earlier sector */
		} else {
			node = node->rb_right; /* Need higher sector */
		}
	}
	return res;
}

/*
 * Add request to the red-black tree sorted by sector position.
 * This maintains the sorted order needed for SCAN algorithm.
 */
static void
deadline_add_rq_rb(struct dd_per_prio *per_prio, struct request *rq)
{
	struct rb_root *root = deadline_rb_root(per_prio, rq);

	elv_rb_add(root, rq);  /* Insert sorted by sector */
}

static inline void
deadline_del_rq_rb(struct dd_per_prio *per_prio, struct request *rq)
{
	elv_rb_del(deadline_rb_root(per_prio, rq), rq);
}
