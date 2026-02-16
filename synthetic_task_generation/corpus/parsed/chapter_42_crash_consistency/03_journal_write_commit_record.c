/*
 * Code: JBD2 Journal Write and Commit Record
 * Source: linux/fs/jbd2/commit.c
 * Lines: 700-800
 *
 * Description:
 * This code shows the final phases of journal commit: writing descriptor
 * blocks, data blocks, and the commit record. The commit record marks
 * the transaction as safely committed.
 *
 * Chapter 42 Concepts:
 * - Descriptor blocks: List of blocks in this transaction
 * - Commit record: Final block marking transaction complete
 * - Checksums: Verify integrity of journal data
 * - Barrier/flush: Ensure writes reach stable storage
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Journal block types */
#define JBD2_DESCRIPTOR_BLOCK  1  /* Descriptor block */
#define JBD2_COMMIT_BLOCK      2  /* Commit record */
#define JBD2_SUPERBLOCK_V1     3  /* Superblock v1 */
#define JBD2_SUPERBLOCK_V2     4  /* Superblock v2 */
#define JBD2_REVOKE_BLOCK      5  /* Revoke record */

/* Tag flags */
#define JBD2_FLAG_ESCAPE       1  /* Block contains magic number */
#define JBD2_FLAG_SAME_UUID    2  /* Same UUID as previous */
#define JBD2_FLAG_DELETED      4  /* Block deleted */
#define JBD2_FLAG_LAST_TAG     8  /* Last tag in descriptor */

/* Journal request flags */
#define JBD2_JOURNAL_REQ_FLAGS  (REQ_META | REQ_SYNC | REQ_IDLE)

/* Maximum buffers per descriptor block */
#define BUFS_PER_DESC  64

/*
 * journal_header_t - Common journal block header
 */
typedef struct journal_header_s {
	__be32 h_magic;      /* JBD2_MAGIC_NUMBER */
	__be32 h_blocktype;  /* Block type (descriptor, commit, etc.) */
	__be32 h_sequence;   /* Transaction ID */
} journal_header_t;

/*
 * journal_block_tag_t - Tag describing a journaled block
 * Found in descriptor blocks
 */
typedef struct journal_block_tag_s {
	__be32 t_blocknr;    /* Block number (low 32 bits) */
	__be16 t_checksum;   /* Block checksum */
	__be16 t_flags;      /* Tag flags */
	__be32 t_blocknr_high; /* Block number (high 32 bits) */
} journal_block_tag_t;

/*
 * jbd2_journal_commit_s - Commit block structure
 */
struct commit_header {
	journal_header_t h_header;    /* Common header */
	unsigned char h_chksum_type;  /* Checksum type */
	unsigned char h_chksum_size;  /* Checksum size */
	unsigned char h_padding[2];   /* Padding */
	__be32 h_chksum[JBD2_CHECKSUM_BYTES]; /* Transaction checksum */
	__be64 h_commit_sec;          /* Commit timestamp (seconds) */
	__be32 h_commit_nsec;         /* Commit timestamp (nanoseconds) */
};

/*
 * blk_plug - Block I/O plugging structure
 */
struct blk_plug {
	struct list_head mq_list;     /* Request list */
	struct list_head cb_list;     /* Callback list */
	unsigned short rq_count;      /* Request count */
	bool multiple_queues;         /* Multiple queues */
	bool nowait;                  /* No wait flag */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * jbd2_descriptor_block_csum_set - Set checksum on descriptor block
 * @journal: journal
 * @descriptor: descriptor buffer
 *
 * Calculates and sets the checksum for a descriptor block.
 */
static void jbd2_descriptor_block_csum_set(journal_t *journal,
					   struct buffer_head *descriptor);

/*
 * jbd2_has_feature_checksum - Check if journal has checksum feature
 * @journal: journal
 *
 * Returns true if CRC32 checksums are enabled.
 */
static inline bool jbd2_has_feature_checksum(journal_t *journal);

/*
 * jbd2_checksum_data - Compute running checksum
 * @crc: current CRC value
 * @bh: buffer to add to checksum
 *
 * Adds buffer data to running CRC32 checksum.
 */
static inline __u32 jbd2_checksum_data(__u32 crc, struct buffer_head *bh);

/*
 * journal_finish_inode_data_buffers - Complete inode data writes
 * @journal: journal
 * @commit_transaction: transaction
 *
 * Waits for all inode data buffers to complete.
 */
static int journal_finish_inode_data_buffers(journal_t *journal,
					     transaction_t *commit_transaction);

/*
 * jbd2_journal_get_log_tail - Get oldest transaction info
 * @journal: journal
 * @tid: output oldest transaction ID
 * @block: output oldest block number
 *
 * Returns info about oldest uncommitted transaction.
 */
static int jbd2_journal_get_log_tail(journal_t *journal,
				     tid_t *tid, unsigned long *block);

/*
 * blkdev_issue_flush - Issue flush to block device
 * @bdev: block device
 *
 * Issues a cache flush/barrier to ensure data reaches stable storage.
 * Critical for crash consistency.
 */
static int blkdev_issue_flush(struct block_device *bdev);

/*
 * jbd2_has_feature_async_commit - Check async commit feature
 * @journal: journal
 *
 * Returns true if asynchronous commit is enabled.
 */
static inline bool jbd2_has_feature_async_commit(journal_t *journal);

/*
 * journal_submit_commit_record - Write commit record
 * @journal: journal
 * @commit_transaction: transaction
 * @cbh: output commit buffer
 * @crc32_sum: checksum of all blocks
 *
 * Writes the commit record to complete the transaction.
 * Once on disk, the transaction will survive crashes.
 */
static int journal_submit_commit_record(journal_t *journal,
					transaction_t *commit_transaction,
					struct buffer_head **cbh,
					__u32 crc32_sum);

/*
 * blk_finish_plug - Flush plugged I/O
 * @plug: plug structure
 *
 * Submits all I/O that was batched in the plug.
 */
static void blk_finish_plug(struct blk_plug *plug);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/* Part of jbd2_journal_commit_transaction() - writing journal blocks */

/* Write descriptor and data blocks to journal */
static void write_journal_blocks(journal_t *journal,
				 transaction_t *commit_transaction)
{
	struct buffer_head *wbuf[BUFS_PER_DESC];
	struct buffer_head *descriptor = NULL;
	journal_block_tag_t *tag = NULL;
	int bufs = 0;
	__u32 crc32_sum = 0;

	/* ... iterate through metadata buffers ... */

	/* Write an end-of-descriptor marker before submitting IOs */
	tag->t_flags |= cpu_to_be16(JBD2_FLAG_LAST_TAG);

start_journal_io:
	/* Set checksum on descriptor block */
	if (descriptor)
		jbd2_descriptor_block_csum_set(journal, descriptor);

	/* Submit all buffered writes */
	for (i = 0; i < bufs; i++) {
		struct buffer_head *bh = wbuf[i];

		/* Compute running checksum of all journal blocks */
		if (jbd2_has_feature_checksum(journal)) {
			crc32_sum = jbd2_checksum_data(crc32_sum, bh);
		}

		lock_buffer(bh);
		clear_buffer_dirty(bh);
		set_buffer_uptodate(bh);
		bh->b_end_io = journal_end_buffer_io_sync;
		submit_bh(REQ_OP_WRITE | JBD2_JOURNAL_REQ_FLAGS, bh);
	}
	cond_resched();

	/* Finish writing inode data buffers */
	err = journal_finish_inode_data_buffers(journal, commit_transaction);
	if (err) {
		printk(KERN_WARNING
			"JBD2: Detected IO errors %d while flushing file data\n",
			err);
	}

	/*
	 * Get current oldest transaction before flushing.
	 * After flush, we can safely update journal superblock.
	 */
	update_tail = jbd2_journal_get_log_tail(journal, &first_tid, &first_block);

	write_lock(&journal->j_state_lock);
	J_ASSERT(commit_transaction->t_state == T_COMMIT);
	commit_transaction->t_state = T_COMMIT_DFLUSH;
	write_unlock(&journal->j_state_lock);

	/*
	 * Issue disk barrier/flush before commit record.
	 * This ensures all data blocks are on stable storage
	 * before we write the commit record.
	 */
	if ((commit_transaction->t_need_data_flush || update_tail) &&
	    (journal->j_fs_dev != journal->j_dev) &&
	    (journal->j_flags & JBD2_BARRIER))
		blkdev_issue_flush(journal->j_fs_dev);

	/*
	 * Write the commit record asynchronously.
	 * This is the final step - once commit record is on disk,
	 * the transaction is considered complete and will survive crashes.
	 */
	if (jbd2_has_feature_async_commit(journal)) {
		err = journal_submit_commit_record(journal, commit_transaction,
						 &cbh, crc32_sum);
		if (err)
			jbd2_journal_abort(journal, err);
	}

	/* Wait for all IO to complete before proceeding */
	blk_finish_plug(&plug);
}
