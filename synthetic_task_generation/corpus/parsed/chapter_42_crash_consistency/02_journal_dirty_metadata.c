/*
 * Code: JBD2 Mark Dirty Metadata for Journaling
 * Source: linux/fs/jbd2/transaction.c
 * Function: jbd2_journal_dirty_metadata()
 * Lines: 1469-1499
 *
 * Description:
 * This function marks a buffer as containing dirty metadata that needs
 * to be journaled. The buffer is placed on the transaction's metadata
 * list and will be written to the journal during commit.
 *
 * Chapter 42 Concepts:
 * - Metadata journaling: Track which metadata blocks changed
 * - Transaction membership: Buffer belongs to specific transaction
 * - Frozen data: Snapshot of buffer at transaction start
 * - Write ordering: Journal write precedes filesystem write
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned int tid_t;

/*
 * handle_t - Handle to an active transaction
 * Obtained by filesystem code to perform journaled operations
 */
typedef struct jbd2_journal_handle {
	union {
		transaction_t *h_transaction;  /* Current transaction */
		journal_t *h_journal;          /* Journal (when no txn) */
	};
	handle_t *h_rsv_handle;          /* Reserved handle */
	int h_total_credits;             /* Total reserved credits */
	int h_revoke_credits;            /* Revoke table credits */
	int h_revoke_credits_requested;  /* Requested revoke credits */
	int h_ref;                       /* Reference count */
	int h_err;                       /* Error code */
	unsigned int h_sync:1;           /* Sync-on-close */
	unsigned int h_jdata:1;          /* Force data journaling */
	unsigned int h_reserved:1;       /* Reserved handle */
	unsigned int h_aborted:1;        /* Handle aborted */
	unsigned int h_type;             /* Handle type for stats */
	unsigned int h_line_no;          /* Debug line number */
	unsigned long h_start_jiffies;   /* Start time */
	unsigned int h_requested_credits; /* Requested credits */
	unsigned int h_revoke_credits_requested;
} handle_t;

/*
 * journal_head - Buffer attached to journal
 */
struct journal_head {
	struct buffer_head *b_bh;        /* The buffer */
	spinlock_t b_state_lock;         /* State lock */
	int b_jcount;                    /* Reference count */
	unsigned b_jlist;                /* Which list (BJ_*) */
	unsigned b_modified;             /* Modified since attach */
	char *b_frozen_data;             /* Frozen copy for commit */
	char *b_committed_data;          /* Committed copy for undo */
	transaction_t *b_transaction;    /* Owning transaction */
	transaction_t *b_next_transaction; /* Next transaction */
	struct journal_head *b_tnext;    /* Transaction list */
	struct journal_head *b_tprev;
};

/*
 * transaction_t - Journal transaction
 */
typedef struct transaction_s {
	journal_t *t_journal;            /* Owning journal */
	tid_t t_tid;                     /* Transaction ID */
	int t_state;                     /* Transaction state */
	struct journal_head *t_buffers;  /* Metadata buffer list */
	struct journal_head *t_forget;   /* Forget buffer list */
	/* ... other fields ... */
} transaction_t;

/* Buffer list types */
enum {
	BJ_None = 0,    /* Not journaled */
	BJ_Metadata,    /* Normal metadata buffer */
	BJ_Forget,      /* To be freed after commit */
	BJ_Shadow,      /* Shadow buffer during commit */
	BJ_Reserved,    /* Reserved for transaction */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * buffer_jbd - Check if buffer has journal_head
 * @bh: buffer to check
 *
 * Returns true if buffer is attached to a journal.
 */
static inline int buffer_jbd(struct buffer_head *bh);

/*
 * bh2jh - Get journal_head from buffer_head
 * @bh: buffer head
 *
 * Returns the journal_head attached to this buffer.
 * Buffer must have been prepared with get_write_access().
 */
static inline struct journal_head *bh2jh(struct buffer_head *bh);

/*
 * jbd_lock_bh_state / jbd_unlock_bh_state - Lock buffer state
 * @bh: buffer to lock
 *
 * Protects journal_head state during modifications.
 */
static inline void jbd_lock_bh_state(struct buffer_head *bh);
static inline void jbd_unlock_bh_state(struct buffer_head *bh);

/*
 * __jbd2_journal_file_buffer - Add buffer to transaction list
 * @jh: journal head
 * @transaction: target transaction
 * @jlist: which list (BJ_Metadata, BJ_Forget, etc.)
 *
 * Places buffer on the specified transaction list.
 * Critical for tracking which buffers need to be journaled.
 */
static void __jbd2_journal_file_buffer(struct journal_head *jh,
				       transaction_t *transaction,
				       int jlist);

/*
 * JBUFFER_TRACE - Debug tracing macro
 */
#define JBUFFER_TRACE(jh, msg)  /* Debug trace */

/*
 * J_ASSERT - Journal assertion
 * Used to verify critical invariants.
 */
#define J_ASSERT(expr)  BUG_ON(!(expr))

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/**
 * jbd2_journal_dirty_metadata() - mark a buffer as containing dirty metadata
 * @handle: transaction to add buffer to.
 * @bh: buffer to mark
 *
 * Mark dirty metadata which needs to be journaled as part of the current
 * transaction.
 *
 * The buffer must have previously had jbd2_journal_get_write_access()
 * called so that it has a valid journal_head attached to the buffer head.
 *
 * The buffer is placed on the transaction's metadata list and is marked
 * as belonging to the transaction.
 *
 * Returns error number or 0 on success.
 *
 * Special care needs to be taken if the buffer already belongs to the
 * current committing transaction (in which case we should have frozen
 * data present for that commit). In that case, we don't relink the
 * buffer: that only gets done when the old transaction finally
 * completes its commit.
 */
int jbd2_journal_dirty_metadata(handle_t *handle, struct buffer_head *bh)
{
	transaction_t *transaction = handle->h_transaction;
	journal_t *journal;
	struct journal_head *jh;
	int ret = 0;

	/* Buffer must have been prepared with get_write_access() */
	if (!buffer_jbd(bh))
		return -EUCLEAN;

	jh = bh2jh(bh);
	jbd_lock_bh_state(bh);
	journal = transaction->t_journal;

	/*
	 * Verify buffer belongs to this transaction.
	 * This is a critical consistency check - we cannot journal
	 * a buffer that wasn't properly registered with get_write_access().
	 */
	if (jh->b_transaction != transaction) {
		JBUFFER_TRACE(jh, "belongs to different transaction");

		/* Special handling for buffers in committing transaction */
		if (jh->b_transaction == journal->j_committing_transaction) {
			/* Must have frozen data for the commit */
			J_ASSERT(jh->b_next_transaction == transaction);
			J_ASSERT(jh->b_frozen_data != NULL);
		}
		goto out;
	}

	/*
	 * Mark buffer dirty in the journal's metadata list.
	 * This ensures it will be written to journal on commit.
	 */
	if (jh->b_jlist != BJ_Metadata) {
		__jbd2_journal_file_buffer(jh, transaction, BJ_Metadata);
	}

out:
	jbd_unlock_bh_state(bh);
	return ret;
}
