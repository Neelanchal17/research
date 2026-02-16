/*
 * Code: JBD2 Journal Recovery - Replay Transactions
 * Source: linux/fs/jbd2/recovery.c
 * Function: jbd2_do_replay()
 * Lines: 490-580
 *
 * Description:
 * This function replays committed transactions from the journal during
 * recovery. It reads each journaled block and writes it back to its
 * original filesystem location, restoring the filesystem to a consistent state.
 *
 * Chapter 42 Concepts:
 * - Redo logging: Replay committed transactions after crash
 * - Revoke records: Skip blocks that were freed after journaling
 * - Checksum verification: Detect corruption in journal
 * - Idempotent replay: Safe to replay multiple times
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Journal magic number for block identification */
#define JBD2_MAGIC_NUMBER  0xc03b3998U

/* Tag flags for recovery */
#define JBD2_FLAG_ESCAPE    1  /* Block had magic number escaped */
#define JBD2_FLAG_SAME_UUID 2  /* Same UUID as previous block */
#define JBD2_FLAG_DELETED   4  /* Block was deleted */
#define JBD2_FLAG_LAST_TAG  8  /* Last tag in descriptor block */

/*
 * recovery_info - Recovery statistics
 */
struct recovery_info {
	tid_t start_transaction;       /* First transaction to replay */
	tid_t end_transaction;         /* Last transaction replayed */
	int nr_replays;                /* Blocks replayed */
	int nr_revokes;                /* Revoke records */
	int nr_revoke_hits;            /* Blocks skipped due to revoke */
};

/*
 * journal_block_tag_t - Tag in descriptor block
 * Each tag describes one journaled block
 */
typedef struct journal_block_tag_s {
	__be32 t_blocknr;              /* Target block number (low) */
	__be16 t_checksum;             /* Block checksum */
	__be16 t_flags;                /* Tag flags */
	__be32 t_blocknr_high;         /* Target block number (high) */
} journal_block_tag_t;

/*
 * journal_block_tag3_t - Extended tag with full checksum
 */
typedef struct journal_block_tag3_s {
	__be32 t_blocknr;              /* Target block number */
	__be32 t_flags;                /* Tag flags */
	__be32 t_blocknr_high;         /* Block number high bits */
	__be32 t_checksum;             /* Full checksum */
} journal_block_tag3_t;

/*
 * journal_header_t - Common journal block header
 */
typedef struct journal_header_s {
	__be32 h_magic;                /* JBD2_MAGIC_NUMBER */
	__be32 h_blocktype;            /* Block type */
	__be32 h_sequence;             /* Sequence (transaction ID) */
} journal_header_t;

/*
 * jbd2_journal_block_tail - Tail structure for checksums
 */
struct jbd2_journal_block_tail {
	__be32 t_checksum;             /* Block checksum */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * journal_tag_bytes - Get size of journal tags
 * @journal: journal
 *
 * Returns the size of block tags based on journal features.
 */
static int journal_tag_bytes(journal_t *journal);

/*
 * jbd2_journal_has_csum_v2or3 - Check for v2/v3 checksums
 * @journal: journal
 *
 * Returns true if journal uses v2 or v3 checksum format.
 */
static inline bool jbd2_journal_has_csum_v2or3(journal_t *journal);

/*
 * wrap - Handle journal wrap-around
 * @journal: journal
 * @block: block number to wrap
 *
 * Wraps block number when it reaches end of journal.
 */
static inline void wrap(journal_t *journal, unsigned long *block);

/*
 * jread - Read a journal block
 * @bhp: output buffer head
 * @journal: journal
 * @offset: block offset in journal
 *
 * Reads a block from the journal area.
 */
static int jread(struct buffer_head **bhp, journal_t *journal,
		 unsigned long offset);

/*
 * read_tag_block - Read block number from tag
 * @journal: journal
 * @tag: block tag
 *
 * Extracts the 64-bit block number from a journal tag.
 */
static unsigned long long read_tag_block(journal_t *journal,
					 journal_block_tag_t *tag);

/*
 * jbd2_journal_test_revoke - Check if block is revoked
 * @journal: journal
 * @blocknr: block number to check
 * @sequence: transaction sequence number
 *
 * Returns true if block was freed (revoked) after being journaled.
 * Such blocks must NOT be replayed - would corrupt free space.
 */
static int jbd2_journal_test_revoke(journal_t *journal,
				    unsigned long long blocknr,
				    tid_t sequence);

/*
 * jbd2_block_tag_csum_verify - Verify block checksum
 * @journal: journal
 * @tag: block tag
 * @tag3: extended tag (for v3)
 * @buf: block data
 * @sequence: transaction sequence
 *
 * Verifies the checksum of a journaled block.
 * Returns true if checksum is valid.
 */
static bool jbd2_block_tag_csum_verify(journal_t *journal,
				       journal_block_tag_t *tag,
				       journal_block_tag3_t *tag3,
				       void *buf, __u32 sequence);

/*
 * __getblk - Get a buffer for a block
 * @bdev: block device
 * @block: block number
 * @size: block size
 *
 * Gets or creates a buffer_head for the specified block.
 */
static struct buffer_head *__getblk(struct block_device *bdev,
				    sector_t block, unsigned size);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static __always_inline int jbd2_do_replay(journal_t *journal,
					  struct recovery_info *info,
					  struct buffer_head *bh,
					  unsigned long *next_log_block,
					  unsigned int next_commit_ID)
{
	char *tagp;
	int flags;
	int ret = 0;
	int tag_bytes = journal_tag_bytes(journal);
	int descr_csum_size = 0;
	unsigned long io_block;
	journal_block_tag_t tag;
	struct buffer_head *obh;  /* Original journal block */
	struct buffer_head *nbh;  /* Target filesystem block */

	if (jbd2_journal_has_csum_v2or3(journal))
		descr_csum_size = sizeof(struct jbd2_journal_block_tail);

	/* Parse descriptor block entries */
	tagp = &bh->b_data[sizeof(journal_header_t)];
	while (tagp - bh->b_data + tag_bytes <=
	       journal->j_blocksize - descr_csum_size) {
		int err;

		memcpy(&tag, tagp, sizeof(tag));
		flags = be16_to_cpu(tag.t_flags);

		/* Read the journaled block */
		io_block = (*next_log_block)++;
		wrap(journal, *next_log_block);
		err = jread(&obh, journal, io_block);
		if (err) {
			ret = err;
			pr_err("JBD2: IO error %d recovering block %lu\n",
			       err, io_block);
		} else {
			unsigned long long blocknr;
			J_ASSERT(obh != NULL);
			blocknr = read_tag_block(journal, &tag);

			/*
			 * Check revoke table: if block was later freed,
			 * don't replay it (would corrupt free space).
			 */
			if (jbd2_journal_test_revoke(journal, blocknr,
						     next_commit_ID)) {
				brelse(obh);
				++info->nr_revoke_hits;
				goto skip_write;
			}

			/* Verify block checksum for corruption detection */
			if (!jbd2_block_tag_csum_verify(journal, &tag,
					(journal_block_tag3_t *)tagp,
					obh->b_data, next_commit_ID)) {
				brelse(obh);
				ret = -EFSBADCRC;
				pr_err("JBD2: Invalid checksum recovering block %llu\n",
				       blocknr);
				goto skip_write;
			}

			/*
			 * Get buffer for target filesystem location.
			 * We will copy the journaled data here.
			 */
			nbh = __getblk(journal->j_fs_dev, blocknr,
				       journal->j_blocksize);
			if (nbh == NULL) {
				pr_err("JBD2: Out of memory during recovery.\n");
				brelse(obh);
				return -ENOMEM;
			}

			/*
			 * Copy journaled block to filesystem location.
			 * This restores the block to its committed state.
			 */
			lock_buffer(nbh);
			memcpy(nbh->b_data, obh->b_data, journal->j_blocksize);

			/* Handle escaped magic number */
			if (flags & JBD2_FLAG_ESCAPE) {
				*((__be32 *)nbh->b_data) =
					cpu_to_be32(JBD2_MAGIC_NUMBER);
			}

			BUFFER_TRACE(nbh, "marking dirty");
			set_buffer_uptodate(nbh);
			mark_buffer_dirty(nbh);
			++info->nr_replays;  /* Track replay count */
			unlock_buffer(nbh);
			brelse(obh);
			brelse(nbh);
		}

skip_write:
		tagp += tag_bytes;
		if (!(flags & JBD2_FLAG_SAME_UUID))
			tagp += 16;

		if (flags & JBD2_FLAG_LAST_TAG)
			break;
	}

	return ret;
}
