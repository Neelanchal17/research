/*
 * Code: T10 Protection Information Verification
 * Source: linux/block/t10-pi.c
 * Function: t10_pi_verify()
 * Lines: 64-113
 *
 * Description:
 * This function verifies T10 Protection Information on data read from
 * storage. It checks both the guard tag (checksum) and reference tag
 * to detect corruption and misdirected writes.
 *
 * Chapter 45 (Data Integrity) Concepts:
 * - Guard tag verification: Detect data corruption
 * - Reference tag verification: Detect misdirected writes
 * - Escape values: Special tags that skip verification
 * - Error reporting: Return protection error on mismatch
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Block status for integrity errors */
typedef unsigned int blk_status_t;
#define BLK_STS_OK          0
#define BLK_STS_PROTECTION  6  /* Data integrity error */

/* Escape values - indicate PI should not be checked */
#define T10_PI_APP_ESCAPE   ((__be16)0xFFFF)  /* App tag escape */
#define T10_PI_REF_ESCAPE   ((__be32)0xFFFFFFFF)  /* Ref tag escape */

/* Integrity flags */
#define BLK_INTEGRITY_REF_TAG  (1 << 0)

/*
 * t10_pi_tuple - Protection Information tuple (8 bytes)
 */
struct t10_pi_tuple {
	__be16 guard_tag;    /* Checksum of data */
	__be16 app_tag;      /* Application-defined tag */
	__be32 ref_tag;      /* Reference tag (LBA) */
};

/*
 * blk_integrity - Block device integrity profile
 */
struct blk_integrity {
	unsigned char csum_type;     /* Checksum algorithm */
	unsigned char pi_offset;     /* Offset of PI in metadata */
	unsigned short metadata_size;/* Total metadata per block */
	unsigned short flags;        /* Integrity flags */
	/* ... other fields ... */
};

/*
 * blk_integrity_iter - Iterator for PI operations
 */
struct blk_integrity_iter {
	void *prot_buf;              /* Protection info buffer */
	void *data_buf;              /* Data buffer */
	sector_t seed;               /* Starting sector/LBA */
	unsigned int data_size;      /* Total data size */
	unsigned short interval;     /* Data interval (block size) */
	const char *disk_name;       /* Disk name for error messages */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * t10_pi_csum - Calculate checksum
 */
static __be16 t10_pi_csum(__be16 csum, void *data, unsigned int len,
			  unsigned char csum_type);

/*
 * be32_to_cpu / be16_to_cpu - Convert big-endian to CPU
 */
static inline __u32 be32_to_cpu(__be32 val);
static inline __u16 be16_to_cpu(__be16 val);

/*
 * lower_32_bits - Get lower 32 bits
 */
#define lower_32_bits(x)  ((__u32)(x))

/*
 * pr_err - Print error message
 */
#define pr_err(fmt, ...)  printk(KERN_ERR fmt, ##__VA_ARGS__)

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

static blk_status_t t10_pi_verify(struct blk_integrity_iter *iter,
		struct blk_integrity *bi)
{
	u8 offset = bi->pi_offset;
	unsigned int i;

	/* Verify each data interval */
	for (i = 0; i < iter->data_size; i += iter->interval) {
		struct t10_pi_tuple *pi = iter->prot_buf + offset;
		__be16 csum;

		/*
		 * Reference tag verification (misdirected write detection).
		 * The reference tag should match the expected LBA.
		 */
		if (bi->flags & BLK_INTEGRITY_REF_TAG) {
			/* App tag escape - skip this block */
			if (pi->app_tag == T10_PI_APP_ESCAPE)
				goto next;

			/* Check reference tag matches expected LBA */
			if (be32_to_cpu(pi->ref_tag) !=
			    lower_32_bits(iter->seed)) {
				pr_err("%s: ref tag error at location %llu "
				       "(rcvd %u)\n", iter->disk_name,
				       (unsigned long long)iter->seed,
				       be32_to_cpu(pi->ref_tag));
				return BLK_STS_PROTECTION;
			}
		} else {
			/* Check for escape pattern (all 1s) */
			if (pi->app_tag == T10_PI_APP_ESCAPE &&
			    pi->ref_tag == T10_PI_REF_ESCAPE)
				goto next;
		}

		/*
		 * Guard tag verification (checksum check).
		 * Recalculate checksum and compare with stored value.
		 */
		csum = t10_pi_csum(0, iter->data_buf, iter->interval,
				bi->csum_type);
		if (offset)
			csum = t10_pi_csum(csum, iter->prot_buf, offset,
					bi->csum_type);

		/*
		 * Checksum mismatch indicates data corruption!
		 * This catches bit flips, partial writes, and other errors.
		 */
		if (pi->guard_tag != csum) {
			pr_err("%s: guard tag error at sector %llu "
			       "(rcvd %04x, want %04x)\n", iter->disk_name,
			       (unsigned long long)iter->seed,
			       be16_to_cpu(pi->guard_tag), be16_to_cpu(csum));
			return BLK_STS_PROTECTION;
		}

next:
		/* Move to next block */
		iter->data_buf += iter->interval;
		iter->prot_buf += bi->metadata_size;
		iter->seed++;
	}

	return BLK_STS_OK;
}
