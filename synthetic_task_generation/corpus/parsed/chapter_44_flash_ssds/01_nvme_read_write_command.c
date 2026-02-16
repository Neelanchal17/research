/*
 * Code: NVMe Read/Write Command Setup
 * Source: linux/drivers/nvme/host/core.c
 * Function: nvme_setup_rw()
 * Lines: 990-1065
 *
 * Description:
 * This function sets up NVMe read and write commands. NVMe is the modern
 * interface for SSDs, designed specifically for flash storage with
 * parallel I/O queues and minimal CPU overhead.
 *
 * Chapter 44 (Flash-based SSDs) Concepts:
 * - NVMe commands: Direct submission to SSD via PCIe
 * - LBA addressing: Logical block addresses mapped by FTL
 * - FUA (Force Unit Access): Bypass volatile write cache
 * - Data set management hints for FTL optimization
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* NVMe command opcodes */
enum nvme_opcode {
	nvme_cmd_flush       = 0x00,  /* Flush volatile write cache */
	nvme_cmd_write       = 0x01,  /* Write command */
	nvme_cmd_read        = 0x02,  /* Read command */
	nvme_cmd_write_uncor = 0x04,  /* Write uncorrectable */
	nvme_cmd_compare     = 0x05,  /* Compare command */
	nvme_cmd_write_zeroes = 0x08, /* Write zeroes */
	nvme_cmd_dsm         = 0x09,  /* Dataset management (TRIM) */
	nvme_cmd_verify      = 0x0c,  /* Verify command */
	nvme_cmd_resv_register = 0x0d,
	nvme_cmd_resv_report = 0x0e,
	nvme_cmd_resv_acquire = 0x11,
	nvme_cmd_resv_release = 0x15,
	nvme_cmd_zone_mgmt_send = 0x79, /* ZNS zone management */
	nvme_cmd_zone_mgmt_recv = 0x7a,
	nvme_cmd_zone_append = 0x7d,    /* ZNS zone append */
};

/* Read/Write command control flags */
#define NVME_RW_FUA            (1 << 14)  /* Force Unit Access */
#define NVME_RW_LR             (1 << 15)  /* Limited Retry */
#define NVME_RW_PRINFO_PRACT   (1 << 13)  /* Protection info action */
#define NVME_RW_PRINFO_PRCHK_GUARD (1 << 12)  /* Check guard field */
#define NVME_RW_PRINFO_PRCHK_APP   (1 << 11)  /* Check app tag */
#define NVME_RW_PRINFO_PRCHK_REF   (1 << 10)  /* Check ref tag */
#define NVME_RW_DTYPE_DPLCMT   (1 << 4)   /* Data placement type */

/* Data Set Management hints */
#define NVME_RW_DSM_FREQ_UNSPEC    0
#define NVME_RW_DSM_FREQ_TYPICAL   1
#define NVME_RW_DSM_FREQ_RARE      2
#define NVME_RW_DSM_FREQ_READS     3
#define NVME_RW_DSM_FREQ_WRITES    4
#define NVME_RW_DSM_FREQ_RW        5
#define NVME_RW_DSM_FREQ_ONCE      6
#define NVME_RW_DSM_FREQ_PREFETCH  7

/* Request flags */
#define REQ_FUA          (1 << 7)   /* Force Unit Access */
#define REQ_FAILFAST_DEV (1 << 8)   /* Fast fail on device error */
#define REQ_RAHEAD       (1 << 11)  /* Read ahead request */
#define REQ_ATOMIC       (1 << 24)  /* Atomic write */

/*
 * nvme_rw_command - NVMe Read/Write command structure
 */
struct nvme_rw_command {
	__u8  opcode;          /* Command opcode */
	__u8  flags;           /* Command flags */
	__u16 command_id;      /* Command identifier */
	__le32 nsid;           /* Namespace ID */
	__u64 rsvd2;           /* Reserved */
	__le64 metadata;       /* Metadata pointer */
	__le64 prp1;           /* PRP entry 1 / SGL */
	__le64 prp2;           /* PRP entry 2 */
	__le64 slba;           /* Starting LBA */
	__le16 length;         /* Number of blocks - 1 */
	__le16 control;        /* Control flags (FUA, LR, etc.) */
	__le32 dsmgmt;         /* Dataset management */
	__le32 reftag;         /* Reference tag */
	__le16 apptag;         /* Application tag */
	__le16 appmask;        /* Application tag mask */
};

/*
 * nvme_ns_head - Namespace head (shared across paths)
 */
struct nvme_ns_head {
	unsigned int ns_id;     /* Namespace ID */
	int instance;           /* Instance number */
	unsigned int lba_shift; /* LBA size shift */
	u16 ms;                 /* Metadata size */
	u16 nr_plids;           /* Number of placement IDs */
	u16 *plids;             /* Placement ID array */
	/* ... other fields ... */
};

/*
 * nvme_ns - NVMe namespace
 */
struct nvme_ns {
	struct nvme_ns_head *head;  /* Namespace head */
	struct nvme_ctrl *ctrl;     /* Controller */
	struct request_queue *queue;/* Request queue */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * cpu_to_le64 / cpu_to_le32 / cpu_to_le16 - Convert to little-endian
 * NVMe uses little-endian for all fields.
 */
static inline __le64 cpu_to_le64(__u64 val);
static inline __le32 cpu_to_le32(__u32 val);
static inline __le16 cpu_to_le16(__u16 val);

/*
 * nvme_sect_to_lba - Convert sector to LBA
 * @head: namespace head
 * @sector: sector number
 *
 * Converts Linux sector (512 bytes) to NVMe LBA.
 */
static inline u64 nvme_sect_to_lba(struct nvme_ns_head *head, sector_t sector);

/*
 * blk_rq_pos - Get request starting sector
 */
static inline sector_t blk_rq_pos(struct request *rq);

/*
 * blk_rq_bytes - Get request size in bytes
 */
static inline unsigned int blk_rq_bytes(struct request *rq);

/*
 * blk_integrity_rq - Check if request has integrity data
 */
static inline bool blk_integrity_rq(struct request *rq);

/*
 * bio_integrity_flagged - Check bio integrity flags
 */
static inline bool bio_integrity_flagged(struct bio *bio, unsigned int flag);

/*
 * nvme_ns_has_pi - Check if namespace has protection info
 */
static inline bool nvme_ns_has_pi(struct nvme_ns_head *head);

/*
 * nvme_valid_atomic_write - Validate atomic write request
 */
static bool nvme_valid_atomic_write(struct request *req);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static inline blk_status_t nvme_setup_rw(struct nvme_ns *ns,
		struct request *req, struct nvme_command *cmnd,
		enum nvme_opcode op)
{
	u16 control = 0;
	u32 dsmgmt = 0;

	/*
	 * FUA - Force Unit Access
	 * Ensures data is written to non-volatile storage before
	 * completion is signaled. Critical for data integrity.
	 */
	if (req->cmd_flags & REQ_FUA)
		control |= NVME_RW_FUA;

	/* Limited Retry - for fast fail scenarios */
	if (req->cmd_flags & (REQ_FAILFAST_DEV | REQ_RAHEAD))
		control |= NVME_RW_LR;

	/* Data set management hint for read-ahead prefetch */
	if (req->cmd_flags & REQ_RAHEAD)
		dsmgmt |= NVME_RW_DSM_FREQ_PREFETCH;

	/*
	 * Write stream placement hints.
	 * Tells SSD which data has similar lifetime for better
	 * garbage collection and wear leveling.
	 */
	if (op == nvme_cmd_write && ns->head->nr_plids) {
		u16 write_stream = req->bio->bi_write_stream;
		if (write_stream) {
			dsmgmt |= ns->head->plids[write_stream - 1] << 16;
			control |= NVME_RW_DTYPE_DPLCMT;
		}
	}

	/* Validate atomic write constraints */
	if (req->cmd_flags & REQ_ATOMIC && !nvme_valid_atomic_write(req))
		return BLK_STS_INVAL;

	/* Set up the command */
	cmnd->rw.opcode = op;
	cmnd->rw.flags = 0;
	cmnd->rw.nsid = cpu_to_le32(ns->head->ns_id);

	/*
	 * Convert sector address to LBA.
	 * The FTL in the SSD will map this logical address
	 * to physical flash pages.
	 */
	cmnd->rw.slba =
		cpu_to_le64(nvme_sect_to_lba(ns->head, blk_rq_pos(req)));

	/* Length in logical blocks (minus 1 per NVMe spec) */
	cmnd->rw.length =
		cpu_to_le16((blk_rq_bytes(req) >> ns->head->lba_shift) - 1);

	/*
	 * Handle metadata/protection information.
	 * T10-PI provides end-to-end data integrity protection.
	 */
	if (ns->head->ms) {
		if (!blk_integrity_rq(req)) {
			if (WARN_ON_ONCE(!nvme_ns_has_pi(ns->head)))
				return BLK_STS_NOTSUPP;
			control |= NVME_RW_PRINFO_PRACT;
		}

		/* Set up integrity checks */
		if (bio_integrity_flagged(req->bio, BIP_CHECK_GUARD))
			control |= NVME_RW_PRINFO_PRCHK_GUARD;
		if (bio_integrity_flagged(req->bio, BIP_CHECK_REFTAG))
			control |= NVME_RW_PRINFO_PRCHK_REF;
	}

	cmnd->rw.control = cpu_to_le16(control);
	cmnd->rw.dsmgmt = cpu_to_le32(dsmgmt);
	return 0;
}
