/*
 * Code: NVMe Command Completion Handling
 * Source: linux/drivers/nvme/host/core.c
 * Functions: nvme_decide_disposition(), nvme_end_req()
 * Lines: 399-450
 *
 * Description:
 * These functions handle NVMe command completion, including error
 * handling, retry logic, and multipath failover. They demonstrate
 * the robust error handling needed for flash storage.
 *
 * Chapter 44 (Flash-based SSDs) Concepts:
 * - Completion queues: Asynchronous command completion
 * - Error handling: Retry, fail, or failover decisions
 * - Status codes: NVMe-specific error reporting
 * - Multipath: Failover between multiple paths to SSD
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* NVMe status code masks */
#define NVME_STATUS_DNR      (1 << 14)  /* Do Not Retry */
#define NVME_SCT_SC_MASK     0x1ff      /* Status Code Type + Status Code */

/* NVMe status codes */
#define NVME_SC_SUCCESS      0x0
#define NVME_SC_AUTH_REQUIRED 0x21      /* Authentication required */

/* Request flags */
#define REQ_NVME_MPATH       (1 << 25)  /* Multipath request */
#define RQF_QUIET            (1 << 11)  /* Suppress error logging */

/*
 * nvme_result - Command completion result
 */
union nvme_result {
	__le16 u16;
	__le32 u32;
	__le64 u64;
};

/*
 * nvme_request - NVMe request info attached to block request
 */
struct nvme_request {
	struct nvme_command *cmd;     /* Command structure */
	union nvme_result result;     /* Completion result */
	u8 retries;                   /* Current retry count */
	u8 flags;                     /* Request flags */
	u16 status;                   /* Completion status */
	struct nvme_ctrl *ctrl;       /* Controller */
};

/*
 * nvme_completion - Completion queue entry
 */
struct nvme_completion {
	union nvme_result result;     /* Command-specific result */
	__le16 sq_head;               /* Submission queue head */
	__le16 sq_id;                 /* Submission queue ID */
	__u16 command_id;             /* Command ID */
	__le16 status;                /* Status field */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * nvme_req - Get nvme_request from block request
 */
static inline struct nvme_request *nvme_req(struct request *req);

/*
 * nvme_max_retries - Maximum retry count (module parameter)
 */
extern int nvme_max_retries;

/*
 * blk_noretry_request - Check if request should not be retried
 */
static inline bool blk_noretry_request(struct request *req);

/*
 * nvme_is_path_error - Check if error is path-related
 * @status: completion status
 *
 * Path errors indicate the path to device is broken,
 * not necessarily the device itself. Good for multipath failover.
 */
static bool nvme_is_path_error(u16 status);

/*
 * blk_queue_dying - Check if queue is being torn down
 */
static inline bool blk_queue_dying(struct request_queue *q);

/*
 * nvme_lba_to_sect - Convert LBA to sector
 * @head: namespace head
 * @lba: logical block address
 *
 * Used for zone append to update request with actual written location.
 */
static inline sector_t nvme_lba_to_sect(struct nvme_ns_head *head, u64 lba);

/*
 * le64_to_cpu - Convert little-endian to CPU
 */
static inline __u64 le64_to_cpu(__le64 val);

/*
 * blk_rq_is_passthrough - Check if request is passthrough
 */
static inline bool blk_rq_is_passthrough(struct request *rq);

/*
 * nvme_log_error / nvme_log_err_passthru - Log command errors
 */
static void nvme_log_error(struct request *req);
static void nvme_log_err_passthru(struct request *req);

/*
 * nvme_trace_bio_complete - Trace point for bio completion
 */
static void nvme_trace_bio_complete(struct request *req);

/*
 * nvme_mpath_end_request - Notify multipath layer of completion
 */
static void nvme_mpath_end_request(struct request *req);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

enum nvme_disposition {
	COMPLETE,	/* Command done, report to upper layer */
	RETRY,		/* Retry the command */
	FAILOVER,	/* Try alternate path (multipath) */
	AUTHENTICATE,	/* Re-authentication required */
};

/*
 * Decide what to do with a completed command based on status.
 */
static inline enum nvme_disposition nvme_decide_disposition(struct request *req)
{
	/* Success - most common case */
	if (likely(nvme_req(req)->status == 0))
		return COMPLETE;

	/*
	 * Check if we should complete without retry:
	 * - REQ_FAILFAST: Application requested fast failure
	 * - DNR (Do Not Retry): Device says don't retry
	 * - Max retries exceeded
	 */
	if (blk_noretry_request(req) ||
	    (nvme_req(req)->status & NVME_STATUS_DNR) ||
	    nvme_req(req)->retries >= nvme_max_retries)
		return COMPLETE;

	/* Authentication required - rare but important */
	if ((nvme_req(req)->status & NVME_SCT_SC_MASK) == NVME_SC_AUTH_REQUIRED)
		return AUTHENTICATE;

	/*
	 * Multipath handling: If we have multiple paths to the device,
	 * try failover on path errors.
	 */
	if (req->cmd_flags & REQ_NVME_MPATH) {
		if (nvme_is_path_error(nvme_req(req)->status) ||
		    blk_queue_dying(req->q))
			return FAILOVER;
	} else {
		if (blk_queue_dying(req->q))
			return COMPLETE;
	}

	/* Default: retry the command */
	return RETRY;
}

/*
 * Handle zoned namespace specifics for zone append commands.
 * Zone append returns the actual written LBA in the result field.
 */
static inline void nvme_end_req_zoned(struct request *req)
{
	if (IS_ENABLED(CONFIG_BLK_DEV_ZONED) &&
	    req_op(req) == REQ_OP_ZONE_APPEND) {
		struct nvme_ns *ns = req->q->queuedata;

		/*
		 * Update the request with actual written location.
		 * This is key for ZNS SSDs where the SSD chooses
		 * the write location within the zone.
		 */
		req->__sector = nvme_lba_to_sect(ns->head,
			le64_to_cpu(nvme_req(req)->result.u64));
	}
}

/*
 * Final request completion handler.
 */
static inline void __nvme_end_req(struct request *req)
{
	/* Log errors (rate-limited to avoid flooding) */
	if (unlikely(nvme_req(req)->status && !(req->rq_flags & RQF_QUIET))) {
		if (blk_rq_is_passthrough(req))
			nvme_log_err_passthru(req);
		else
			nvme_log_error(req);
	}

	/* Handle zoned namespace completion */
	nvme_end_req_zoned(req);

	/* Trace for performance analysis */
	nvme_trace_bio_complete(req);

	/* Notify multipath layer */
	if (req->cmd_flags & REQ_NVME_MPATH)
		nvme_mpath_end_request(req);
}
