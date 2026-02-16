/*
 * Code: T10 PI Reference Tag Remapping
 * Source: linux/block/t10-pi.c
 * Functions: t10_pi_type1_prepare(), t10_pi_type1_complete()
 * Lines: 125-209
 *
 * Description:
 * These functions handle reference tag remapping for partitioning and
 * device mapper. The reference tag must match the physical LBA on disk,
 * but the block layer uses virtual addresses that may differ.
 *
 * Chapter 45 (Data Integrity) Concepts:
 * - Virtual vs physical LBA: May differ due to partitioning
 * - Reference tag remapping: Convert between virtual and physical
 * - Device mapper support: Works across DM/MD layers
 * - End-to-end integrity: Maintained across all layers
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* BIP flags */
#define BIP_MAPPED_INTEGRITY  (1 << 0)  /* Already remapped */

/*
 * t10_pi_tuple - Protection Information tuple
 */
struct t10_pi_tuple {
	__be16 guard_tag;    /* Checksum */
	__be16 app_tag;      /* Application tag */
	__be32 ref_tag;      /* Reference tag (physical LBA) */
};

/*
 * bio_integrity_payload - Integrity metadata for bio
 */
struct bio_integrity_payload {
	struct bio *bip_bio;         /* Parent bio */
	struct bvec_iter bip_iter;   /* Iterator for integrity data */
	unsigned short bip_vcnt;     /* Number of integrity vectors */
	unsigned short bip_max_vcnt; /* Max vectors */
	unsigned short bip_flags;    /* BIP flags */
	struct bio_vec *bip_vec;     /* Integrity vectors */
	/* ... other fields ... */
};

/*
 * blk_integrity - Device integrity profile
 */
struct blk_integrity {
	unsigned char csum_type;
	unsigned char pi_offset;
	unsigned short metadata_size;
	unsigned char interval_exp;  /* log2(interval) */
	/* ... other fields ... */
};

/*
 * queue_limits - Request queue limits
 */
struct queue_limits {
	struct blk_integrity integrity;
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * t10_pi_ref_tag - Get physical reference tag for request
 * @rq: request
 *
 * Returns the physical LBA for the start of the request.
 * This accounts for partition offset and DM remapping.
 */
static u32 t10_pi_ref_tag(struct request *rq);

/*
 * bio_integrity - Get integrity payload from bio
 * @bio: the bio
 *
 * Returns the bio_integrity_payload if present, NULL otherwise.
 */
static inline struct bio_integrity_payload *bio_integrity(struct bio *bio);

/*
 * bip_get_seed - Get virtual seed LBA from integrity payload
 */
static inline sector_t bip_get_seed(struct bio_integrity_payload *bip);

/*
 * __rq_for_each_bio - Iterate over bios in request
 */
#define __rq_for_each_bio(bio, rq)  \
	for (bio = (rq)->bio; bio; bio = bio->bi_next)

/*
 * bip_for_each_vec - Iterate over integrity vectors
 */
#define bip_for_each_vec(bv, bip, iter)  \
	for (iter = (bip)->bip_iter; \
	     iter.bi_size && ((bv = mp_bvec_iter_bvec((bip)->bip_vec, iter)), 1); \
	     bio_advance_iter((bip)->bip_bio, &iter, bv.bv_len))

/*
 * bvec_kmap_local - Map bio_vec for local access
 */
static void *bvec_kmap_local(struct bio_vec *bv);

/*
 * kunmap_local - Unmap locally mapped page
 */
static void kunmap_local(void *addr);

/*
 * cpu_to_be32 / be32_to_cpu - Endianness conversion
 */
static inline __be32 cpu_to_be32(__u32 val);
static inline __u32 be32_to_cpu(__be32 val);

/*
 * =============================================================================
 * MAIN FUNCTIONS
 * =============================================================================
 */

/**
 * t10_pi_type1_prepare - prepare PI prior submitting request to device
 * @rq:              request with PI that should be prepared
 *
 * For Type 1/Type 2, the virtual start sector is the one that was
 * originally submitted by the block layer for the ref_tag usage. Due to
 * partitioning, MD/DM cloning, etc. the actual physical start sector is
 * likely to be different. Remap protection information to match the
 * physical LBA.
 */
static void t10_pi_type1_prepare(struct request *rq)
{
	struct blk_integrity *bi = &rq->q->limits.integrity;
	const int tuple_sz = bi->metadata_size;
	u32 ref_tag = t10_pi_ref_tag(rq);  /* Physical LBA */
	u8 offset = bi->pi_offset;
	struct bio *bio;

	__rq_for_each_bio(bio, rq) {
		struct bio_integrity_payload *bip = bio_integrity(bio);
		u32 virt = bip_get_seed(bip) & 0xffffffff;  /* Virtual LBA */
		struct bio_vec iv;
		struct bvec_iter iter;

		/* Already remapped? */
		if (bip->bip_flags & BIP_MAPPED_INTEGRITY)
			break;

		/* Iterate through protection information buffers */
		bip_for_each_vec(iv, bip, iter) {
			unsigned int j;
			void *p;

			p = bvec_kmap_local(&iv);
			for (j = 0; j < iv.bv_len; j += tuple_sz) {
				struct t10_pi_tuple *pi = p + offset;

				/*
				 * If ref tag matches virtual LBA,
				 * replace with physical LBA.
				 */
				if (be32_to_cpu(pi->ref_tag) == virt)
					pi->ref_tag = cpu_to_be32(ref_tag);
				virt++;
				ref_tag++;
				p += tuple_sz;
			}
			kunmap_local(p);
		}

		bip->bip_flags |= BIP_MAPPED_INTEGRITY;
	}
}

/**
 * t10_pi_type1_complete - prepare PI prior returning request to the blk layer
 * @rq:              request with PI that should be prepared
 * @nr_bytes:        total bytes to prepare
 *
 * After read from device, remap physical LBAs back to virtual values
 * expected by the block layer and applications.
 */
static void t10_pi_type1_complete(struct request *rq, unsigned int nr_bytes)
{
	struct blk_integrity *bi = &rq->q->limits.integrity;
	unsigned intervals = nr_bytes >> bi->interval_exp;
	const int tuple_sz = bi->metadata_size;
	u32 ref_tag = t10_pi_ref_tag(rq);  /* Physical LBA */
	u8 offset = bi->pi_offset;
	struct bio *bio;

	__rq_for_each_bio(bio, rq) {
		struct bio_integrity_payload *bip = bio_integrity(bio);
		u32 virt = bip_get_seed(bip) & 0xffffffff;  /* Virtual LBA */
		struct bio_vec iv;
		struct bvec_iter iter;

		bip_for_each_vec(iv, bip, iter) {
			unsigned int j;
			void *p;

			p = bvec_kmap_local(&iv);
			for (j = 0; j < iv.bv_len && intervals; j += tuple_sz) {
				struct t10_pi_tuple *pi = p + offset;

				/*
				 * Remap physical LBA back to virtual.
				 * This ensures upper layers see expected values.
				 */
				if (be32_to_cpu(pi->ref_tag) == ref_tag)
					pi->ref_tag = cpu_to_be32(virt);
				virt++;
				ref_tag++;
				intervals--;
				p += tuple_sz;
			}
			kunmap_local(p);
		}
	}
}
