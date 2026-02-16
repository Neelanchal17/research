/*
 * Code: RAID-5 XOR Parity Computation
 * Source: linux/drivers/md/raid5.c
 * Function: ops_run_compute5()
 * Lines: 1547-1587
 *
 * Description:
 * This function computes a missing data block using XOR of all other
 * blocks in the stripe. This is the core of RAID-5 parity-based recovery.
 * To reconstruct any missing block, XOR all remaining blocks together.
 *
 * Chapter 38 Concepts:
 * - RAID-5 Parity (Section 38.6): Uses XOR for redundancy
 * - XOR property: XOR of all bits (including parity) = 0
 * - Recovery: XOR surviving blocks to reconstruct failed block
 * - Parity calculation: P = D0 XOR D1 XOR D2 XOR ... XOR Dn
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned long long sector_t;

/* Device flags */
#define R5_Wantcompute  (1 << 4)  /* Need to compute this block */

/* Async submit flags */
#define ASYNC_TX_FENCE        (1 << 0)
#define ASYNC_TX_XOR_ZERO_DST (1 << 1)  /* Zero destination before XOR */

/*
 * r5dev - Per-disk data for a stripe
 */
struct r5dev {
	struct page *page;      /* Data page */
	unsigned int offset;    /* Offset within page */
	unsigned long flags;    /* State flags */
};

/*
 * stripe_head - RAID-5 stripe tracking structure
 *
 * A stripe is one row across all disks in the array.
 * Parity rotates position across stripes.
 */
struct stripe_head {
	sector_t sector;               /* Stripe's logical sector */
	int disks;                     /* Number of disks in array */
	struct r5dev dev[];            /* Per-disk data */
	atomic_t count;                /* Reference count */
	int batch_head;                /* Batching state */
	struct {
		int target;            /* Block to compute */
	} ops;
	struct r5conf *raid_conf;      /* RAID configuration */
};

/*
 * raid5_percpu - Per-CPU working data
 */
struct raid5_percpu {
	/* Working arrays for XOR sources */
	struct page **xor_srcs;
	/* ... other fields ... */
};

/*
 * async_submit_ctl - Async submission control
 */
struct async_submit_ctl {
	unsigned long flags;
	void (*callback)(void *);
	void *callback_param;
};

/*
 * dma_async_tx_descriptor - DMA transaction descriptor
 */
struct dma_async_tx_descriptor {
	/* ... fields for async DMA ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * to_addr_page - Get XOR source page array
 * @percpu: per-CPU data
 * @i: index
 */
static inline struct page **to_addr_page(struct raid5_percpu *percpu, int i);

/*
 * to_addr_offs - Get XOR source offset array
 */
static inline unsigned int *to_addr_offs(struct stripe_head *sh,
					 struct raid5_percpu *percpu);

/*
 * RAID5_STRIPE_SIZE - Get stripe size
 * @conf: RAID configuration
 */
#define RAID5_STRIPE_SIZE(conf)  /* stripe size in bytes */

/*
 * init_async_submit - Initialize async submit control
 * @submit: control structure
 * @flags: operation flags
 * @depend_tx: dependency
 * @callback: completion callback
 * @callback_param: callback parameter
 * @addr_conv: address conversion
 */
static void init_async_submit(struct async_submit_ctl *submit,
			      unsigned long flags,
			      struct dma_async_tx_descriptor *depend_tx,
			      void (*callback)(void *),
			      void *callback_param,
			      void *addr_conv);

/*
 * async_memcpy - Async memory copy
 */
static struct dma_async_tx_descriptor *async_memcpy(
	struct page *dst, struct page *src,
	unsigned int dst_off, unsigned int src_off,
	size_t len, struct async_submit_ctl *submit);

/*
 * async_xor_offs - Async XOR with offsets
 * @dst: destination page
 * @dst_off: destination offset
 * @src_list: array of source pages
 * @src_offs: array of source offsets
 * @src_cnt: number of sources
 * @len: length in bytes
 * @submit: submission control
 *
 * Computes: dst = src[0] XOR src[1] XOR ... XOR src[n-1]
 *
 * This is the core RAID-5 operation:
 * - For parity calculation: XOR all data blocks
 * - For recovery: XOR all surviving blocks to get missing block
 */
static struct dma_async_tx_descriptor *async_xor_offs(
	struct page *dst, unsigned int dst_off,
	struct page **src_list, unsigned int *src_offs,
	int src_cnt, size_t len, struct async_submit_ctl *submit);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static struct dma_async_tx_descriptor *
ops_run_compute5(struct stripe_head *sh, struct raid5_percpu *percpu)
{
	int disks = sh->disks;
	struct page **xor_srcs = to_addr_page(percpu, 0);
	unsigned int *off_srcs = to_addr_offs(sh, percpu);
	int target = sh->ops.target;        /* The block we need to compute */
	struct r5dev *tgt = &sh->dev[target];
	struct page *xor_dest = tgt->page;  /* Destination for computed data */
	unsigned int off_dest = tgt->offset;
	int count = 0;
	struct dma_async_tx_descriptor *tx;
	struct async_submit_ctl submit;
	int i;

	BUG_ON(sh->batch_head);

	pr_debug("%s: stripe %llu block: %d\n",
		__func__, (unsigned long long)sh->sector, target);
	BUG_ON(!test_bit(R5_Wantcompute, &tgt->flags));

	/*
	 * Collect all blocks EXCEPT the target for XOR operation.
	 * XOR property: A XOR B XOR C = D means D XOR B XOR C = A
	 * So to recover any block, XOR all other blocks together.
	 */
	for (i = disks; i--; ) {
		if (i != target) {
			off_srcs[count] = sh->dev[i].offset;
			xor_srcs[count++] = sh->dev[i].page;
		}
	}

	atomic_inc(&sh->count);

	init_async_submit(&submit, ASYNC_TX_FENCE|ASYNC_TX_XOR_ZERO_DST, NULL,
			  ops_complete_compute, sh, to_addr_conv(sh, percpu, 0));

	if (unlikely(count == 1))
		/* Only one source - just copy it */
		tx = async_memcpy(xor_dest, xor_srcs[0], off_dest, off_srcs[0],
				RAID5_STRIPE_SIZE(sh->raid_conf), &submit);
	else
		/*
		 * XOR all source blocks together to compute the target.
		 * This is the core RAID-5 operation: async_xor computes
		 * xor_dest = xor_srcs[0] XOR xor_srcs[1] XOR ... XOR xor_srcs[count-1]
		 */
		tx = async_xor_offs(xor_dest, off_dest, xor_srcs, off_srcs, count,
				RAID5_STRIPE_SIZE(sh->raid_conf), &submit);

	return tx;
}
