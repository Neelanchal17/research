/*
 * Code: JBD2 Journal Commit Transaction (Phase 1-2)
 * Source: linux/fs/jbd2/commit.c
 * Function: jbd2_journal_commit_transaction()
 * Lines: 450-549
 *
 * Description:
 * This code shows the early phases of committing a transaction to the journal.
 * The commit process ensures all changes are safely written to the journal
 * before updating the main filesystem, providing crash consistency.
 *
 * Chapter 42 Concepts:
 * - Write-ahead logging: Log changes before applying to filesystem
 * - Transaction commit: Group of updates committed atomically
 * - Crash recovery: Replay journal after crash to restore consistency
 * - Barrier ordering: Ensure proper write order with disk barriers
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

typedef unsigned int tid_t;  /* Transaction ID */

/* Transaction states - lifecycle of a journal transaction */
enum {
	T_RUNNING,      /* Transaction accepting new updates */
	T_LOCKED,       /* Transaction locked, no new updates */
	T_SWITCH,       /* Switching to commit phase */
	T_FLUSH,        /* Writing transaction to journal */
	T_COMMIT,       /* Writing commit record */
	T_COMMIT_DFLUSH,/* Data flush before commit */
	T_COMMIT_JFLUSH,/* Journal flush after commit */
	T_COMMIT_CALLBACK, /* Running commit callbacks */
	T_FINISHED,     /* Transaction complete */
};

/*
 * journal_t - The journal structure
 * Central structure managing the journal
 */
typedef struct journal_s {
	unsigned long j_flags;           /* Journal flags */
	int j_errno;                     /* Error value */
	struct buffer_head *j_sb_buffer; /* Superblock buffer */
	struct jbd2_journal_superblock_s *j_superblock;
	int j_format_version;            /* Journal format version */
	rwlock_t j_state_lock;           /* State lock */
	int j_barrier_count;             /* Barrier count */
	struct mutex j_barrier;          /* Barrier mutex */
	transaction_t *j_running_transaction;    /* Current transaction */
	transaction_t *j_committing_transaction; /* Committing transaction */
	transaction_t *j_checkpoint_transactions;/* Checkpoint list */
	wait_queue_head_t j_wait_transaction_locked;
	wait_queue_head_t j_wait_done_commit;
	wait_queue_head_t j_wait_commit;
	wait_queue_head_t j_wait_updates;
	unsigned long j_head;            /* Current journal head */
	unsigned long j_tail;            /* Oldest transaction */
	unsigned long j_free;            /* Free journal blocks */
	unsigned long j_first;           /* First usable block */
	unsigned long j_last;            /* Last usable block */
	struct block_device *j_dev;      /* Journal device */
	struct block_device *j_fs_dev;   /* Filesystem device */
	unsigned int j_blocksize;        /* Block size */
	unsigned int j_max_transaction_buffers; /* Max buffers per txn */
	spinlock_t j_list_lock;          /* List lock */
	/* ... other fields ... */
} journal_t;

/*
 * transaction_t - Represents a single atomic transaction
 */
typedef struct transaction_s {
	journal_t *t_journal;            /* Owning journal */
	tid_t t_tid;                     /* Transaction ID */
	enum {
		T_RUNNING, T_LOCKED, T_SWITCH, T_FLUSH,
		T_COMMIT, T_COMMIT_DFLUSH, T_COMMIT_JFLUSH,
		T_COMMIT_CALLBACK, T_FINISHED
	} t_state;                       /* Current state */
	unsigned long t_log_start;       /* Journal block start */
	int t_nr_buffers;                /* Buffers on lists */
	struct journal_head *t_reserved_list;  /* Reserved buffers */
	struct journal_head *t_buffers;        /* Metadata buffers */
	struct journal_head *t_forget;         /* Buffers to forget */
	struct journal_head *t_checkpoint_list;/* Checkpoint buffers */
	struct journal_head *t_shadow_list;    /* Shadow buffers */
	atomic_t t_outstanding_credits;        /* Reserved credits */
	atomic_t t_handle_count;               /* Active handles */
	/* ... other fields ... */
} transaction_t;

/*
 * journal_head - Journal-specific buffer information
 * Attached to buffer_head for journaling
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
	struct journal_head *b_tnext;    /* Transaction list next */
	struct journal_head *b_tprev;    /* Transaction list prev */
	struct journal_head *b_cpnext;   /* Checkpoint list next */
	struct journal_head *b_cpprev;   /* Checkpoint list prev */
	/* ... other fields ... */
};

/* Buffer list types */
enum {
	BJ_None,        /* Not on any list */
	BJ_Metadata,    /* Dirty metadata */
	BJ_Forget,      /* Buffer to be freed */
	BJ_Shadow,      /* Shadow buffer for commit */
	BJ_Reserved,    /* Reserved for this transaction */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * jbd2_journal_wait_updates - Wait for all updates to complete
 * @journal: journal to wait on
 *
 * Waits until all active handles have released the transaction.
 */
static void jbd2_journal_wait_updates(journal_t *journal);

/*
 * jbd2_journal_refile_buffer - Move buffer between transaction lists
 * @journal: journal
 * @jh: journal head to refile
 *
 * Moves buffer to appropriate list based on its state.
 */
static void jbd2_journal_refile_buffer(journal_t *journal,
				       struct journal_head *jh);

/*
 * __jbd2_journal_clean_checkpoint_list - Clean completed checkpoints
 * @journal: journal
 * @shrink_type: how aggressively to shrink
 *
 * Frees checkpoint entries for completed transactions.
 */
static int __jbd2_journal_clean_checkpoint_list(journal_t *journal,
						enum shrink_type shrink_type);

/*
 * jbd2_clear_buffer_revoked_flags - Clear revoke flags
 * @journal: journal
 *
 * Clears revoked flags for buffers in preparation for new transaction.
 */
static void jbd2_clear_buffer_revoked_flags(journal_t *journal);

/*
 * jbd2_journal_switch_revoke_table - Switch to new revoke table
 * @journal: journal
 *
 * Switches to a new revoke hash table for the next transaction.
 */
static void jbd2_journal_switch_revoke_table(journal_t *journal);

/*
 * journal_submit_data_buffers - Submit data buffers to disk
 * @journal: journal
 * @commit_transaction: transaction to submit
 *
 * Submits all data buffers for this transaction.
 * Data must reach disk before metadata commit.
 */
static int journal_submit_data_buffers(journal_t *journal,
				       transaction_t *commit_transaction);

/*
 * jbd2_journal_abort - Abort journal due to error
 * @journal: journal
 * @errno: error code
 *
 * Marks journal as aborted, preventing further operations.
 */
static void jbd2_journal_abort(journal_t *journal, int errno);

/*
 * jh2bh - Get buffer_head from journal_head
 */
static inline struct buffer_head *jh2bh(struct journal_head *jh);

/*
 * jbd2_free - Free journal memory
 */
static void jbd2_free(void *ptr, size_t size);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

void jbd2_journal_commit_transaction(journal_t *journal)
{
	/* ... earlier initialization ... */

	/* Wait for any ongoing updates to finish */
	jbd2_journal_wait_updates(journal);

	commit_transaction->t_state = T_SWITCH;

	J_ASSERT(atomic_read(&commit_transaction->t_outstanding_credits) <=
			journal->j_max_transaction_buffers);

	/*
	 * First thing we are allowed to do is to discard any remaining
	 * BJ_Reserved buffers. These must be released cleanly from the
	 * current transaction before we can proceed.
	 */
	while (commit_transaction->t_reserved_list) {
		jh = commit_transaction->t_reserved_list;
		JBUFFER_TRACE(jh, "reserved, unused: refile");

		/* Free any undo-committed data */
		if (jh->b_committed_data) {
			struct buffer_head *bh = jh2bh(jh);
			spin_lock(&jh->b_state_lock);
			jbd2_free(jh->b_committed_data, bh->b_size);
			jh->b_committed_data = NULL;
			spin_unlock(&jh->b_state_lock);
		}
		jbd2_journal_refile_buffer(journal, jh);
	}

	write_unlock(&journal->j_state_lock);

	/*
	 * Clean checkpoint lists before commit to free memory.
	 * Checkpoints track which journal blocks can be reused.
	 */
	spin_lock(&journal->j_list_lock);
	__jbd2_journal_clean_checkpoint_list(journal, JBD2_SHRINK_BUSY_STOP);
	spin_unlock(&journal->j_list_lock);

	jbd2_debug(3, "JBD2: commit phase 1\n");

	/* Clear revoked flag for next transaction */
	jbd2_clear_buffer_revoked_flags(journal);

	/* Switch to new revoke table for next transaction */
	jbd2_journal_switch_revoke_table(journal);

	write_lock(&journal->j_state_lock);
	atomic_sub(atomic_read(&journal->j_reserved_credits),
		   &commit_transaction->t_outstanding_credits);

	trace_jbd2_commit_flushing(journal, commit_transaction);

	/*
	 * State transition: T_FLUSH means we're now writing to journal.
	 * This marks the point of no return for this transaction.
	 */
	commit_transaction->t_state = T_FLUSH;
	journal->j_committing_transaction = commit_transaction;
	journal->j_running_transaction = NULL;
	commit_transaction->t_log_start = journal->j_head;

	/* Wake up anyone waiting for transaction to be locked */
	wake_up_all(&journal->j_wait_transaction_locked);
	write_unlock(&journal->j_state_lock);

	/*
	 * Phase 2a: Flush data buffers first.
	 * Data blocks must reach disk before we commit metadata.
	 */
	jbd2_debug(3, "JBD2: commit phase 2a\n");
	err = journal_submit_data_buffers(journal, commit_transaction);
	if (err)
		jbd2_journal_abort(journal, err);
}
