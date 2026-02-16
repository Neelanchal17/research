/*
 * Code: T10 Protection Information Generation
 * Source: linux/block/t10-pi.c
 * Function: t10_pi_generate()
 * Lines: 37-62
 *
 * Description:
 * This function generates T10 Protection Information for data blocks.
 * It creates guard tags (checksums), application tags, and reference
 * tags that travel with the data to the storage device.
 *
 * Chapter 45 (Data Integrity) Concepts:
 * - Guard tag: Checksum protecting data content
 * - Application tag: Application-defined metadata
 * - Reference tag: Logical block address for misdirected write detection
 * - Per-block protection: Each block has its own PI tuple
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Integrity flags */
#define BLK_INTEGRITY_REF_TAG  (1 << 0)  /* Reference tag enabled */

/*
 * blk_integrity - Block device integrity profile
 */
struct blk_integrity {
	unsigned char csum_type;    /* Checksum type (CRC/IP) */
	unsigned char pi_offset;    /* Offset of PI in metadata */
	unsigned short metadata_size; /* Total metadata size */
	unsigned short flags;       /* Integrity flags */
	unsigned char interval_exp; /* Data interval exponent */
	/* ... other fields ... */
};

/*
 * blk_integrity_iter - Iterator for integrity operations
 */
struct blk_integrity_iter {
	void *prot_buf;             /* Protection info buffer */
	void *data_buf;             /* Data buffer */
	sector_t seed;              /* Starting LBA */
	unsigned int data_size;     /* Total data size */
	unsigned short interval;    /* Data interval size */
	const char *disk_name;      /* For error messages */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * t10_pi_csum - Calculate T10 PI checksum
 * @csum: initial/running checksum value
 * @data: data buffer
 * @len: data length
 * @csum_type: checksum type (CRC or IP)
 *
 * Returns big-endian checksum value.
 */
static __be16 t10_pi_csum(__be16 csum, void *data, unsigned int len,
			  unsigned char csum_type);

/*
 * cpu_to_be32 - Convert CPU to big-endian 32-bit
 */
static inline __be32 cpu_to_be32(__u32 val);

/*
 * lower_32_bits - Get lower 32 bits of 64-bit value
 */
#define lower_32_bits(x)  ((__u32)(x))

/*
 * =============================================================================
 * MAIN DATA STRUCTURE
 * =============================================================================
 */

/*
 * T10 PI tuple format:
 * - 16-bit guard tag (checksum)
 * - 16-bit application tag (app-defined)
 * - 32-bit reference tag (LBA)
 */
struct t10_pi_tuple {
	__be16 guard_tag;	/* Checksum of data */
	__be16 app_tag;		/* Application-defined tag */
	__be32 ref_tag;		/* Reference/LBA tag */
};

/*
 * Type 1 and Type 2 protection use the same format: 16 bit guard tag,
 * 16 bit app tag, 32 bit reference tag. Type 3 does not define the ref
 * tag.
 */
static void t10_pi_generate(struct blk_integrity_iter *iter,
		struct blk_integrity *bi)
{
	u8 offset = bi->pi_offset;
	unsigned int i;

	/* Generate PI for each data interval */
	for (i = 0; i < iter->data_size; i += iter->interval) {
		struct t10_pi_tuple *pi = iter->prot_buf + offset;

		/*
		 * Calculate guard tag (checksum) over the data.
		 * This is the primary integrity protection mechanism.
		 */
		pi->guard_tag = t10_pi_csum(0, iter->data_buf, iter->interval,
				bi->csum_type);

		/* Include PI offset area in checksum if present */
		if (offset)
			pi->guard_tag = t10_pi_csum(pi->guard_tag,
					iter->prot_buf, offset, bi->csum_type);

		/* Application tag - typically unused (set to 0) */
		pi->app_tag = 0;

		/*
		 * Reference tag - contains logical block address.
		 * Used to detect misdirected writes:
		 * If data lands at wrong LBA, ref tag won't match.
		 */
		if (bi->flags & BLK_INTEGRITY_REF_TAG)
			pi->ref_tag = cpu_to_be32(lower_32_bits(iter->seed));
		else
			pi->ref_tag = 0;

		/* Move to next block */
		iter->data_buf += iter->interval;
		iter->prot_buf += bi->metadata_size;
		iter->seed++;
	}
}
