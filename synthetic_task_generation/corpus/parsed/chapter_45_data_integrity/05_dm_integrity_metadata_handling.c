/*
 * Code: DM-Integrity Metadata and Checksum Handling
 * Source: linux/drivers/md/dm-integrity.c
 * Function: integrity_metadata()
 * Lines: 1877-2000
 *
 * Description:
 * This code implements dm-integrity's core metadata handling for
 * data integrity protection. It calculates and verifies checksums
 * for each data block, storing metadata separately from data.
 *
 * Chapter 45 (Data Integrity) Concepts:
 * - Block-level checksums: Detect corruption per data block
 * - Metadata separation: Tags stored separately from data
 * - Read verification: Compare computed vs stored checksum
 * - Write generation: Calculate and store new checksums
 * - Discard handling: Clear metadata for discarded blocks
 */

/*
 * DM-INTEGRITY OVERVIEW:
 *
 * dm-integrity is a device mapper target that adds data integrity
 * protection to any block device. For each data block, it stores
 * a cryptographic checksum (tag) in separate metadata area.
 *
 * Layout:
 *   [Superblock][Journal][Metadata Area][Data Area]
 *
 * The metadata area stores checksums for each data block.
 * On write: compute checksum, store with data
 * On read: read data, verify against stored checksum
 */

/*
 * Constants controlling checksum behavior
 */
#define DISCARD_FILLER			0xf6	/* Fill pattern for discards */
#define MAX_TAG_SIZE			64	/* Maximum checksum size */

/**
 * integrity_metadata - process integrity metadata for I/O
 * @w: work struct containing dm_integrity_io
 *
 * CORE FUNCTION: Handles checksum generation (writes) and
 * verification (reads) for each I/O request.
 *
 * KEY INSIGHT: This runs asynchronously in workqueue to avoid
 * blocking the I/O path with crypto operations.
 */
static void integrity_metadata(struct work_struct *w)
{
	struct dm_integrity_io *dio = container_of(w, struct dm_integrity_io, work);
	struct dm_integrity_c *ic = dio->ic;
	int r;

	/*
	 * INTERNAL HASH MODE:
	 * dm-integrity computes checksums itself using kernel crypto API.
	 * This is the common case for data-at-rest integrity.
	 */
	if (ic->internal_hash) {
		struct bvec_iter iter;
		struct bio_vec bv;
		unsigned int digest_size = ic->internal_hash_digestsize;
		struct bio *bio = dm_bio_from_per_bio_data(dio, sizeof(*dio));
		char *checksums;
		unsigned int extra_space;
		char checksums_onstack[HASH_MAX_DIGESTSIZE];
		sector_t sector;
		unsigned int sectors_to_process;

		/* Recovery mode - skip I/O processing */
		if (unlikely(ic->mode == 'R'))
			goto skip_io;

		/*
		 * MEMORY ALLOCATION STRATEGY:
		 * Try kmalloc first, fall back to stack buffer.
		 * GFP_NOIO: can't do disk I/O to reclaim memory
		 * __GFP_NORETRY: fail fast if no memory
		 *
		 * KEY INSIGHT: Stack fallback ensures we always succeed,
		 * but with reduced batching efficiency.
		 */
		extra_space = (digest_size > ic->tag_size) ?
			      digest_size - ic->tag_size : 0;

		if (likely(dio->op != REQ_OP_DISCARD))
			checksums = kmalloc((PAGE_SIZE >> SECTOR_SHIFT >>
					ic->sb->log2_sectors_per_block) *
					ic->tag_size + extra_space,
					GFP_NOIO | __GFP_NORETRY | __GFP_NOWARN);
		else
			checksums = kmalloc(PAGE_SIZE,
					GFP_NOIO | __GFP_NORETRY | __GFP_NOWARN);

		if (!checksums) {
			checksums = checksums_onstack;
			/* Validate stack buffer is large enough */
			if (WARN_ON(extra_space &&
				    digest_size > sizeof(checksums_onstack))) {
				r = -EINVAL;
				goto error;
			}
		}

		/*
		 * DISCARD HANDLING:
		 * When discarding blocks, fill metadata with known pattern.
		 * This invalidates checksums so stale data won't verify.
		 */
		if (unlikely(dio->op == REQ_OP_DISCARD)) {
			unsigned int bi_size = dio->bio_details.bi_iter.bi_size;
			unsigned int max_size = (checksums != checksums_onstack) ?
						PAGE_SIZE : HASH_MAX_DIGESTSIZE;
			unsigned int max_blocks = max_size / ic->tag_size;

			/* Fill with discard pattern */
			memset(checksums, DISCARD_FILLER, max_size);

			/*
			 * Write discard pattern to metadata area.
			 * Process in batches up to max_blocks at a time.
			 */
			while (bi_size) {
				unsigned int this_step_blocks =
					bi_size >> (SECTOR_SHIFT +
						    ic->sb->log2_sectors_per_block);
				this_step_blocks = min(this_step_blocks, max_blocks);

				r = dm_integrity_rw_tag(ic, checksums,
							&dio->metadata_block,
							&dio->metadata_offset,
							this_step_blocks * ic->tag_size,
							TAG_WRITE);
				if (unlikely(r)) {
					if (checksums != checksums_onstack)
						kfree(checksums);
					goto error;
				}

				bi_size -= this_step_blocks <<
					   (SECTOR_SHIFT +
					    ic->sb->log2_sectors_per_block);
			}

			if (checksums != checksums_onstack)
				kfree(checksums);
			goto skip_io;
		}

		/*
		 * NORMAL READ/WRITE PATH:
		 * Process each bio_vec (memory segment) in the I/O.
		 */
		sector = dio->range.logical_sector;
		sectors_to_process = dio->range.n_sectors;

		__bio_for_each_segment(bv, bio, iter, dio->bio_details.bi_iter) {
			struct bio_vec bv_copy = bv;
			unsigned int pos;
			char *mem, *checksums_ptr;

again:
			/*
			 * MAP DATA PAGE AND COMPUTE CHECKSUMS:
			 * For each block within the segment:
			 * 1. Calculate checksum over data
			 * 2. Store in checksums buffer
			 */
			mem = integrity_kmap(ic, bv_copy.bv_page);
			pos = 0;
			checksums_ptr = checksums;

			do {
				/*
				 * COMPUTE BLOCK CHECKSUM:
				 * Uses configured hash algorithm (e.g., crc32c, sha256).
				 * Sector is included for misdirected write detection.
				 */
				integrity_sector_checksum(ic, &dio->ahash_req, sector,
							  mem, bv_copy.bv_offset + pos,
							  checksums_ptr);
				checksums_ptr += ic->tag_size;
				sectors_to_process -= ic->sectors_per_block;
				pos += ic->sectors_per_block << SECTOR_SHIFT;
				sector += ic->sectors_per_block;
			} while (pos < bv_copy.bv_len &&
				 sectors_to_process &&
				 checksums != checksums_onstack);

			integrity_kunmap(ic, mem);

			/*
			 * READ VS WRITE HANDLING:
			 * - READ (TAG_CMP): Compare computed vs stored checksums
			 * - WRITE (TAG_WRITE): Store new checksums
			 */
			r = dm_integrity_rw_tag(ic, checksums,
						&dio->metadata_block,
						&dio->metadata_offset,
						checksums_ptr - checksums,
						dio->op == REQ_OP_READ ?
							TAG_CMP : TAG_WRITE);

			if (unlikely(r)) {
				if (checksums != checksums_onstack)
					kfree(checksums);
				if (r > 0) {
					/*
					 * CHECKSUM MISMATCH ON READ:
					 * Data corruption detected!
					 * Trigger re-check and error handling.
					 */
					integrity_recheck(dio, checksums_onstack);
					goto skip_io;
				}
				goto error;
			}

			/* All blocks processed? */
			if (!sectors_to_process)
				break;

			/* Handle partial segment processing */
			if (unlikely(pos < bv_copy.bv_len)) {
				bv_copy.bv_offset += pos;
				bv_copy.bv_len -= pos;
				goto again;
			}
		}

		if (checksums != checksums_onstack)
			kfree(checksums);
	}
	/* ... external hash handling (bio integrity payload) ... */

skip_io:
	/* Complete the I/O */
	return;

error:
	/* Handle errors */
	dio->bi_status = errno_to_blk_status(r);
}

/*
 * INTEGRITY TRADE-OFFS:
 *
 * CHECKSUM ALGORITHM:
 * - CRC32C: Fast, good error detection, not cryptographic
 * - SHA-256: Cryptographic, slower, protects against malicious changes
 * - HMAC: Adds authentication, requires key management
 *
 * METADATA LAYOUT:
 * - Interleaved: Metadata with data, simple but inefficient seeks
 * - Separate: Metadata area before/after data, better for sequential
 *
 * JOURNAL MODE:
 * - Journaled: Write metadata and data atomically, slower but crash-safe
 * - No journal: Faster but metadata/data may be inconsistent after crash
 *
 * PERFORMANCE:
 * - Every I/O requires crypto operation (CPU-bound)
 * - Metadata I/O doubles effective I/O for writes
 * - Worth it for mission-critical data
 */

