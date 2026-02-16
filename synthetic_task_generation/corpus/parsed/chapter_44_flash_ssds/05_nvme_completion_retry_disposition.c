/*
 * Code: NVMe Command Completion and Retry Logic
 * Source: linux/drivers/nvme/host/core.c
 * Functions: nvme_decide_disposition(), nvme_complete_rq()
 * Lines: 399-490
 *
 * Description:
 * This code implements NVMe command completion handling with sophisticated
 * retry and failover logic. It demonstrates how modern flash storage handles
 * errors, retries, multipath failover, and authentication requirements.
 *
 * Chapter 44 (Flash-based SSDs) Concepts:
 * - Completion queues: Asynchronous command completion
 * - Error handling: Distinguish transient vs permanent errors
 * - Retry limits: Don't retry forever, eventually fail
 * - Multipath: Failover to alternate path on path errors
 * - ZNS (Zoned Namespaces): Special handling for zone append
 */

/*
 * Command disposition - what to do after completion.
 */
enum nvme_disposition {
	COMPLETE,	/* Finish the request (success or permanent failure) */
	RETRY,		/* Retry the command on same path */
	FAILOVER,	/* Try alternate path (multipath) */
	AUTHENTICATE,	/* Re-authenticate before retrying */
};

/**
 * nvme_decide_disposition - decide how to handle completed command
 * @req: completed request
 *
 * DECISION TREE:
 * 1. Success (status == 0) -> COMPLETE
 * 2. No-retry conditions -> COMPLETE (report error)
 * 3. Auth required -> AUTHENTICATE
 * 4. Path error + multipath -> FAILOVER
 * 5. Otherwise -> RETRY
 *
 * KEY INSIGHT: Not all errors are equal. Some are transient and
 * should be retried, others indicate permanent failure.
 */
static inline enum nvme_disposition nvme_decide_disposition(struct request *req)
{
	/*
	 * FAST PATH: Command succeeded.
	 * This is the common case - optimize for it.
	 */
	if (likely(nvme_req(req)->status == 0))
		return COMPLETE;

	/*
	 * NO-RETRY CONDITIONS:
	 *
	 * 1. blk_noretry_request: Caller explicitly requested fast failure
	 *    (REQ_FAILFAST_* flags). Used by applications that prefer
	 *    quick failure over delayed success.
	 *
	 * 2. NVME_STATUS_DNR (Do Not Retry): Device explicitly says
	 *    don't retry - this error won't resolve with retry.
	 *    Examples: invalid opcode, invalid field, access denied.
	 *
	 * 3. Max retries exceeded: Prevent infinite retry loops.
	 *    nvme_max_retries is configurable (default: 5).
	 */
	if (blk_noretry_request(req) ||
	    (nvme_req(req)->status & NVME_STATUS_DNR) ||
	    nvme_req(req)->retries >= nvme_max_retries)
		return COMPLETE;

	/*
	 * AUTHENTICATION REQUIRED:
	 * Controller requires authentication before proceeding.
	 * This is for secure controllers (e.g., TCG Opal).
	 */
	if ((nvme_req(req)->status & NVME_SCT_SC_MASK) == NVME_SC_AUTH_REQUIRED)
		return AUTHENTICATE;

	/*
	 * MULTIPATH FAILOVER:
	 * If we have multiple paths to the device and this is a
	 * path-specific error, try another path.
	 *
	 * Path errors include:
	 * - Controller busy/not ready
	 * - Path connectivity issues
	 * - Controller dying/removing
	 *
	 * KEY INSIGHT: Multipath distinguishes between device errors
	 * (same on all paths) and path errors (may succeed on other path).
	 */
	if (req->cmd_flags & REQ_NVME_MPATH) {
		if (nvme_is_path_error(nvme_req(req)->status) ||
		    blk_queue_dying(req->q))
			return FAILOVER;
	} else {
		/* No multipath: dying queue means complete with error */
		if (blk_queue_dying(req->q))
			return COMPLETE;
	}

	/*
	 * DEFAULT: Retry on same path.
	 * Transient errors may succeed on retry:
	 * - Temporary resource exhaustion
	 * - Controller busy
	 * - Transient media errors (SSD may relocate block)
	 */
	return RETRY;
}

/**
 * nvme_end_req_zoned - handle ZNS zone append completion
 * @req: completed request
 *
 * ZONED NAMESPACES (ZNS) SPECIAL CASE:
 * For zone append commands, the SSD chooses where to write
 * within the zone. The actual written LBA is returned in the
 * completion and must be extracted for the caller.
 *
 * KEY INSIGHT: ZNS inverts the normal read/write model.
 * Host requests write to zone, SSD returns actual location.
 * This allows SSD-side optimization of write placement.
 */
static inline void nvme_end_req_zoned(struct request *req)
{
	if (IS_ENABLED(CONFIG_BLK_DEV_ZONED) &&
	    req_op(req) == REQ_OP_ZONE_APPEND) {
		struct nvme_ns *ns = req->q->queuedata;

		/*
		 * Extract actual write location from completion.
		 * The result field contains the LBA where data landed.
		 */
		req->__sector = nvme_lba_to_sect(ns->head,
			le64_to_cpu(nvme_req(req)->result.u64));
	}
}

/**
 * nvme_complete_rq - complete an NVMe request
 * @req: request to complete
 *
 * Main completion handler: logs errors, handles ZNS, and
 * routes based on disposition.
 */
void nvme_complete_rq(struct request *req)
{
	struct nvme_ctrl *ctrl = nvme_req(req)->ctrl;

	trace_nvme_complete_rq(req);
	nvme_cleanup_cmd(req);

	/*
	 * KEEP-ALIVE HANDLING:
	 * Long-running commands shouldn't prevent keep-alives.
	 * Track that we've seen completion activity.
	 *
	 * KEY INSIGHT: NVMe keep-alives maintain controller connection.
	 * Without them, controller may timeout and reset.
	 */
	if (ctrl->kas &&
	    req->deadline - req->timeout >= ctrl->ka_last_check_time)
		ctrl->comp_seen = true;

	/*
	 * ROUTE BASED ON DISPOSITION:
	 */
	switch (nvme_decide_disposition(req)) {
	case COMPLETE:
		/* Finish the request, report any error */
		nvme_end_req(req);
		return;
	case RETRY:
		/* Resubmit to same controller/queue */
		nvme_retry_req(req);
		return;
	case FAILOVER:
		/* Hand off to multipath layer for alternate path */
		nvme_failover_req(req);
		return;
	case AUTHENTICATE:
		/* Queue for authentication before retry */
		nvme_auth_req(req);
		return;
	}
}

/**
 * __nvme_end_req - internal request completion handling
 * @req: request to complete
 *
 * Common completion path: logging, tracing, multipath notification.
 */
static inline void __nvme_end_req(struct request *req)
{
	/*
	 * ERROR LOGGING:
	 * Log errors for debugging, but respect RQF_QUIET flag
	 * to avoid flooding logs for expected failures.
	 */
	if (unlikely(nvme_req(req)->status && !(req->rq_flags & RQF_QUIET))) {
		if (blk_rq_is_passthrough(req))
			nvme_log_err_passthru(req);
		else
			nvme_log_error(req);
	}

	/* Handle ZNS zone append result extraction */
	nvme_end_req_zoned(req);

	/* Tracing for performance analysis */
	nvme_trace_bio_complete(req);

	/* Notify multipath layer for path statistics */
	if (req->cmd_flags & REQ_NVME_MPATH)
		nvme_mpath_end_request(req);
}

/*
 * ERROR HANDLING TRADE-OFFS:
 *
 * RETRY vs FAILOVER:
 * - Retry: Same path, hope error is transient
 * - Failover: Different path, avoids potentially failed component
 *
 * RETRY COUNT:
 * - More retries: Better chance of success for transient errors
 * - Fewer retries: Faster failure detection, less wasted time
 *
 * DNR (DO NOT RETRY):
 * - Respecting DNR saves time on permanent errors
 * - But requires trusting device error classification
 *
 * FAILFAST:
 * - For latency-sensitive applications
 * - Accept occasional failure for faster average response
 */

