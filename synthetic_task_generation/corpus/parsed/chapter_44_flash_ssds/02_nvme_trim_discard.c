/*
 * Code: NVMe TRIM/Discard Command (Dataset Management)
 * Source: linux/drivers/nvme/host/core.c
 * Function: nvme_setup_discard()
 * Lines: 824-892
 *
 * Description:
 * This function sets up the NVMe Dataset Management (DSM) command for
 * TRIM/discard operations. TRIM tells the SSD that blocks are no longer
 * in use, enabling the FTL to reclaim them for garbage collection.
 *
 * Chapter 44 (Flash-based SSDs) Concepts:
 * - TRIM: Inform SSD that blocks are no longer needed
 * - Garbage collection: SSD can reclaim TRIMed blocks
 * - Write amplification reduction: Better GC with TRIM hints
 * - Over-provisioning: TRIMed space acts as spare area
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Maximum DSM ranges in single command */
#define NVME_DSM_MAX_RANGES  256

/* DSM command attributes */
#define NVME_DSMGMT_IDR  (1 << 0)  /* Integral Dataset for Read */
#define NVME_DSMGMT_IDW  (1 << 1)  /* Integral Dataset for Write */
#define NVME_DSMGMT_AD   (1 << 2)  /* Deallocate (TRIM) */

/* Block status values */
typedef unsigned int blk_status_t;
#define BLK_STS_OK       0
#define BLK_STS_RESOURCE 9
#define BLK_STS_IOERR    10

/* Request flags */
#define RQF_SPECIAL_PAYLOAD  (1 << 18)

/*
 * nvme_dsm_range - Dataset Management range descriptor
 * Specifies a contiguous range of LBAs to operate on
 */
struct nvme_dsm_range {
	__le32 cattr;    /* Context attributes */
	__le32 nlb;      /* Number of logical blocks */
	__le64 slba;     /* Starting LBA */
};

/*
 * nvme_dsm_cmd - Dataset Management command
 */
struct nvme_dsm_cmd {
	__u8  opcode;         /* Command opcode (0x09) */
	__u8  flags;          /* Flags */
	__u16 command_id;     /* Command ID */
	__le32 nsid;          /* Namespace ID */
	__u64 rsvd2[2];       /* Reserved */
	__le64 prp1;          /* PRP entry 1 */
	__le64 prp2;          /* PRP entry 2 */
	__le32 nr;            /* Number of ranges - 1 */
	__le32 attributes;    /* Operation attributes (AD, IDR, IDW) */
	__u32 rsvd12[4];      /* Reserved */
};

/*
 * nvme_command - Union of all NVMe commands
 */
union nvme_command {
	struct nvme_common_command common;
	struct nvme_rw_command rw;
	struct nvme_dsm_cmd dsm;
	/* ... other command types ... */
};

/*
 * nvme_ctrl - NVMe controller
 */
struct nvme_ctrl {
	struct page *discard_page;     /* Shared discard range page */
	unsigned long discard_page_busy; /* Lock for shared page */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * blk_rq_nr_discard_segments - Get number of discard segments
 */
static inline unsigned short blk_rq_nr_discard_segments(struct request *rq);

/*
 * kzalloc - Allocate zeroed memory
 */
static void *kzalloc(size_t size, gfp_t flags);

/*
 * test_and_set_bit_lock - Atomically set bit and return old value
 */
static inline bool test_and_set_bit_lock(long nr, volatile unsigned long *addr);

/*
 * clear_bit_unlock - Clear bit with release semantics
 */
static inline void clear_bit_unlock(long nr, volatile unsigned long *addr);

/*
 * page_address - Get virtual address of page
 */
static void *page_address(struct page *page);

/*
 * queue_max_discard_segments - Get max segments queue supports
 */
static inline unsigned short queue_max_discard_segments(struct request_queue *q);

/*
 * nvme_sect_to_lba - Convert sector to LBA
 */
static inline u64 nvme_sect_to_lba(struct nvme_ns_head *head, sector_t sector);

/*
 * blk_rq_pos / blk_rq_sectors - Get request position and size
 */
static inline sector_t blk_rq_pos(struct request *rq);
static inline unsigned int blk_rq_sectors(struct request *rq);

/*
 * __rq_for_each_bio - Iterate over bios in request
 */
#define __rq_for_each_bio(bio, rq)  \
	for (bio = (rq)->bio; bio; bio = bio->bi_next)

/*
 * bvec_set_virt - Set up bio_vec with virtual address
 */
static inline void bvec_set_virt(struct bio_vec *bv, void *vaddr, unsigned int len);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static blk_status_t nvme_setup_discard(struct nvme_ns *ns, struct request *req,
		struct nvme_command *cmnd)
{
	unsigned short segments = blk_rq_nr_discard_segments(req), n = 0;
	struct nvme_dsm_range *range;
	struct bio *bio;

	/*
	 * Some devices do not consider the DSM 'Number of Ranges' field when
	 * determining how much data to DMA. Always allocate memory for maximum
	 * number of segments to prevent device reading beyond end of buffer.
	 */
	static const size_t alloc_size = sizeof(*range) * NVME_DSM_MAX_RANGES;

	range = kzalloc(alloc_size, GFP_ATOMIC | __GFP_NOWARN);
	if (!range) {
		/*
		 * If we fail allocation our range, fallback to the controller
		 * discard page. If that's also busy, it's safe to return
		 * busy, as we know we can make progress once that's freed.
		 */
		if (test_and_set_bit_lock(0, &ns->ctrl->discard_page_busy))
			return BLK_STS_RESOURCE;

		range = page_address(ns->ctrl->discard_page);
	}

	/*
	 * Build the discard range(s).
	 * Each range specifies LBA start and length of blocks to TRIM.
	 */
	if (queue_max_discard_segments(req->q) == 1) {
		/* Single segment case - common for SSDs */
		u64 slba = nvme_sect_to_lba(ns->head, blk_rq_pos(req));
		u32 nlb = blk_rq_sectors(req) >> (ns->head->lba_shift - 9);

		range[0].cattr = cpu_to_le32(0);  /* Context attributes */
		range[0].nlb = cpu_to_le32(nlb);  /* Number of logical blocks */
		range[0].slba = cpu_to_le64(slba); /* Starting LBA */
		n = 1;
	} else {
		/* Multiple segments - coalesce bio ranges */
		__rq_for_each_bio(bio, req) {
			u64 slba = nvme_sect_to_lba(ns->head,
						    bio->bi_iter.bi_sector);
			u32 nlb = bio->bi_iter.bi_size >> ns->head->lba_shift;

			if (n < segments) {
				range[n].cattr = cpu_to_le32(0);
				range[n].nlb = cpu_to_le32(nlb);
				range[n].slba = cpu_to_le64(slba);
			}
			n++;
		}
	}

	if (WARN_ON_ONCE(n != segments)) {
		if (virt_to_page(range) == ns->ctrl->discard_page)
			clear_bit_unlock(0, &ns->ctrl->discard_page_busy);
		else
			kfree(range);
		return BLK_STS_IOERR;
	}

	/*
	 * Set up the DSM command.
	 * NVME_DSMGMT_AD means "deallocate" - the TRIM operation.
	 */
	memset(cmnd, 0, sizeof(*cmnd));
	cmnd->dsm.opcode = nvme_cmd_dsm;
	cmnd->dsm.nsid = cpu_to_le32(ns->head->ns_id);
	cmnd->dsm.nr = cpu_to_le32(segments - 1);  /* Number of ranges - 1 */
	cmnd->dsm.attributes = cpu_to_le32(NVME_DSMGMT_AD);  /* Deallocate */

	/* Set up the data pointer to the range list */
	bvec_set_virt(&req->special_vec, range, alloc_size);
	req->rq_flags |= RQF_SPECIAL_PAYLOAD;

	return BLK_STS_OK;
}
