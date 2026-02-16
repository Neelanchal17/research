/*
 * Code: NVMe Command Setup and Dispatch
 * Source: linux/drivers/nvme/host/core.c
 * Function: nvme_setup_cmd()
 * Lines: 1081-1120
 *
 * Description:
 * This function routes I/O requests to the appropriate NVMe command
 * setup function based on the operation type. It handles reads, writes,
 * discards, flushes, and zone operations.
 *
 * Chapter 44 (Flash-based SSDs) Concepts:
 * - Command queues: NVMe uses submission/completion queue pairs
 * - Operation types: Read, write, flush, discard, zone management
 * - Zero-copy I/O: Direct data transfer without CPU involvement
 * - Atomic operations: Single-command data consistency
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Block layer request operations */
enum req_op {
	REQ_OP_READ      = 0,   /* Read from device */
	REQ_OP_WRITE     = 1,   /* Write to device */
	REQ_OP_FLUSH     = 2,   /* Flush volatile cache */
	REQ_OP_DISCARD   = 3,   /* Discard/TRIM blocks */
	REQ_OP_ZONE_RESET = 4,  /* Reset zone */
	REQ_OP_ZONE_RESET_ALL = 5, /* Reset all zones */
	REQ_OP_ZONE_OPEN = 6,   /* Open zone */
	REQ_OP_ZONE_CLOSE = 7,  /* Close zone */
	REQ_OP_ZONE_FINISH = 8, /* Finish zone */
	REQ_OP_ZONE_APPEND = 9, /* Zone append write */
	REQ_OP_WRITE_ZEROES = 10, /* Write zeroes */
	REQ_OP_DRV_IN    = 34,  /* Driver-specific input */
	REQ_OP_DRV_OUT   = 35,  /* Driver-specific output */
};

/* Zone management actions */
enum nvme_zone_action {
	NVME_ZONE_OPEN   = 0x03,
	NVME_ZONE_CLOSE  = 0x04,
	NVME_ZONE_FINISH = 0x05,
	NVME_ZONE_RESET  = 0x08,
};

/* Block status */
typedef unsigned int blk_status_t;
#define BLK_STS_OK       0
#define BLK_STS_NOTSUPP  1
#define BLK_STS_IOERR    10
#define BLK_STS_INVAL    11

/* Request flags */
#define RQF_DONTPREP  (1 << 7)

/*
 * nvme_request - NVMe-specific request data
 */
struct nvme_request {
	struct nvme_command *cmd;    /* Command structure */
	union nvme_result result;    /* Command result */
	u8 retries;                  /* Retry count */
	u8 flags;                    /* Request flags */
	u16 status;                  /* Completion status */
	/* ... other fields ... */
};

/*
 * nvme_command - NVMe command structure
 * Common 64-byte structure for all NVMe commands
 */
struct nvme_command {
	union {
		struct nvme_common_command common;
		struct nvme_rw_command rw;
		struct nvme_dsm_cmd dsm;
		struct nvme_zone_mgmt_send_cmd zms;
		/* ... other command types ... */
	};
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * nvme_req - Get NVMe request from block request
 */
static inline struct nvme_request *nvme_req(struct request *req);

/*
 * req_op - Get operation type from request
 */
static inline enum req_op req_op(const struct request *req);

/*
 * nvme_clear_nvme_request - Initialize NVMe request fields
 */
static void nvme_clear_nvme_request(struct request *req);

/*
 * nvme_setup_flush - Set up flush command
 * @ns: namespace
 * @cmd: command structure
 *
 * Flush ensures all data in volatile cache reaches stable storage.
 */
static void nvme_setup_flush(struct nvme_ns *ns, struct nvme_command *cmd);

/*
 * nvme_setup_zone_mgmt_send - Set up zone management command
 * @ns: namespace
 * @req: request
 * @cmd: command structure
 * @action: zone action (open, close, finish, reset)
 */
static blk_status_t nvme_setup_zone_mgmt_send(struct nvme_ns *ns,
					      struct request *req,
					      struct nvme_command *cmd,
					      enum nvme_zone_action action);

/*
 * nvme_setup_write_zeroes - Set up write zeroes command
 */
static blk_status_t nvme_setup_write_zeroes(struct nvme_ns *ns,
					    struct request *req,
					    struct nvme_command *cmd);

/*
 * nvme_setup_discard - Set up discard/TRIM command
 */
static blk_status_t nvme_setup_discard(struct nvme_ns *ns,
				       struct request *req,
				       struct nvme_command *cmd);

/*
 * nvme_setup_rw - Set up read/write command
 * @ns: namespace
 * @req: request
 * @cmd: command structure
 * @op: operation (read/write/zone_append)
 */
static blk_status_t nvme_setup_rw(struct nvme_ns *ns, struct request *req,
				  struct nvme_command *cmd, enum nvme_opcode op);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

blk_status_t nvme_setup_cmd(struct nvme_ns *ns, struct request *req)
{
	struct nvme_command *cmd = nvme_req(req)->cmd;
	blk_status_t ret = BLK_STS_OK;

	/* Initialize request state if not already done */
	if (!(req->rq_flags & RQF_DONTPREP))
		nvme_clear_nvme_request(req);

	/*
	 * Route to appropriate command setup based on request type.
	 * Each operation has specific NVMe command format.
	 */
	switch (req_op(req)) {
	case REQ_OP_DRV_IN:
	case REQ_OP_DRV_OUT:
		/* Driver-specific commands - already set up */
		break;

	case REQ_OP_FLUSH:
		/*
		 * Flush command ensures all previous writes are
		 * committed to non-volatile storage.
		 */
		nvme_setup_flush(ns, cmd);
		break;

	case REQ_OP_ZONE_RESET_ALL:
	case REQ_OP_ZONE_RESET:
		/*
		 * Zoned namespace operations for ZNS SSDs.
		 * Reset zones to prepare for sequential writes.
		 */
		ret = nvme_setup_zone_mgmt_send(ns, req, cmd, NVME_ZONE_RESET);
		break;

	case REQ_OP_ZONE_OPEN:
		ret = nvme_setup_zone_mgmt_send(ns, req, cmd, NVME_ZONE_OPEN);
		break;

	case REQ_OP_ZONE_CLOSE:
		ret = nvme_setup_zone_mgmt_send(ns, req, cmd, NVME_ZONE_CLOSE);
		break;

	case REQ_OP_ZONE_FINISH:
		ret = nvme_setup_zone_mgmt_send(ns, req, cmd, NVME_ZONE_FINISH);
		break;

	case REQ_OP_WRITE_ZEROES:
		/*
		 * Write zeroes - can be used for secure erase.
		 * Some SSDs implement this as deallocation.
		 */
		ret = nvme_setup_write_zeroes(ns, req, cmd);
		break;

	case REQ_OP_DISCARD:
		/*
		 * TRIM/discard - inform FTL that blocks are unused.
		 * Crucial for SSD performance and longevity.
		 */
		ret = nvme_setup_discard(ns, req, cmd);
		break;

	case REQ_OP_READ:
		/*
		 * Read command - FTL translates LBA to flash page,
		 * reads data from NAND flash.
		 */
		ret = nvme_setup_rw(ns, req, cmd, nvme_cmd_read);
		break;

	case REQ_OP_WRITE:
		/*
		 * Write command - FTL finds free page, programs data,
		 * updates mapping table.
		 */
		ret = nvme_setup_rw(ns, req, cmd, nvme_cmd_write);
		break;

	case REQ_OP_ZONE_APPEND:
		/*
		 * Zone append for ZNS - SSD chooses write location
		 * within zone. Returns actual written LBA.
		 */
		ret = nvme_setup_rw(ns, req, cmd, nvme_cmd_zone_append);
		break;

	default:
		WARN_ON_ONCE(1);
		return BLK_STS_IOERR;
	}

	return ret;
}
