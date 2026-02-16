/*
 * Code: T10 Protection Information Checksum Calculation
 * Source: linux/block/t10-pi.c
 * Function: t10_pi_csum()
 * Lines: 24-30
 *
 * Description:
 * This function calculates checksums for T10 Protection Information.
 * It supports both CRC-T10DIF and IP checksum, providing end-to-end
 * data integrity protection between host and storage device.
 *
 * Chapter 45 (Data Integrity) Concepts:
 * - Checksums: Detect data corruption during transfer/storage
 * - CRC-T10DIF: 16-bit CRC for storage devices
 * - IP checksum: Alternative checksum algorithm
 * - Guard tag: Checksum stored in protection information
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* Checksum types for T10 Protection Information */
enum blk_integrity_checksum {
	BLK_INTEGRITY_CSUM_NONE = 0,  /* No checksum */
	BLK_INTEGRITY_CSUM_IP   = 1,  /* IP checksum (one's complement) */
	BLK_INTEGRITY_CSUM_CRC  = 2,  /* CRC-T10DIF */
};

/*
 * CRC-T10DIF polynomial: x^16 + x^15 + x^11 + x^9 + x^8 + x^7 + x^5 + x^4 + x^2 + x + 1
 * Represented in normal form: 0x8BB7
 * Represented in reversed form: 0xEDD1
 *
 * This polynomial is specifically designed for storage systems
 * and provides excellent error detection properties for block data.
 */
#define CRC_T10DIF_POLY  0x8BB7

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * ip_compute_csum - Compute IP-style checksum
 * @buff: data buffer
 * @len: length of data
 *
 * Computes one's complement sum of 16-bit words.
 * Fast but provides weaker error detection than CRC.
 */
static __sum16 ip_compute_csum(const void *buff, int len);

/*
 * crc_t10dif_update - Update CRC-T10DIF with new data
 * @crc: current CRC value
 * @data: data to add
 * @len: length of data
 *
 * Updates running CRC with additional data.
 * May use hardware acceleration if available.
 */
static __u16 crc_t10dif_update(__u16 crc, const unsigned char *data,
			       size_t len);

/*
 * cpu_to_be16 / be16_to_cpu - Endianness conversion
 * PI uses big-endian format on disk.
 */
static inline __be16 cpu_to_be16(__u16 val);
static inline __u16 be16_to_cpu(__be16 val);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/*
 * Calculate checksum for T10 Protection Information.
 * Supports two checksum types for flexibility.
 */
static __be16 t10_pi_csum(__be16 csum, void *data, unsigned int len,
		unsigned char csum_type)
{
	/*
	 * IP checksum: Simple one's complement sum.
	 * Faster but less robust than CRC.
	 */
	if (csum_type == BLK_INTEGRITY_CSUM_IP)
		return (__force __be16)ip_compute_csum(data, len);

	/*
	 * CRC-T10DIF: 16-bit CRC polynomial x^16 + x^15 + x^11 + x^9 +
	 * x^8 + x^7 + x^5 + x^4 + x^2 + x + 1
	 *
	 * Provides better error detection than IP checksum:
	 * - Detects all single-bit errors
	 * - Detects all double-bit errors
	 * - Detects any odd number of errors
	 * - Detects burst errors up to 16 bits
	 */
	return cpu_to_be16(crc_t10dif_update(be16_to_cpu(csum), data, len));
}
