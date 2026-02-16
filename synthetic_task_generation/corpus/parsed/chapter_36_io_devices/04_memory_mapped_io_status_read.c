/*
 * Code: Memory-Mapped I/O - Reading Device Status Register
 * Source: linux/drivers/ata/libata-sff.c
 * Function: ata_sff_check_status()
 * Lines: 63-66
 *
 * Description:
 * This function demonstrates memory-mapped I/O to read the ATA device
 * status register. Instead of using explicit I/O instructions (in/out),
 * the hardware makes device registers available as memory locations.
 * The ioread8() function performs a memory-mapped read operation.
 *
 * Chapter 36 Concepts:
 * - Memory-Mapped I/O (Section 36.6): Hardware makes device registers
 *   available as if they were memory locations
 * - Device Status Register (Section 36.3): Reading status to check if
 *   device is BUSY or READY
 * - IDE Disk Driver (Section 36.8): Status Register at 0x1F7
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/* ATA Status Register bits (returned by ata_sff_check_status) */
#define ATA_BUSY    0x80  /* Device is busy */
#define ATA_DRDY    0x40  /* Device is ready */
#define ATA_DF      0x20  /* Device fault */
#define ATA_DSC     0x10  /* Seek complete */
#define ATA_DRQ     0x08  /* Data request - ready for data transfer */
#define ATA_CORR    0x04  /* Corrected error */
#define ATA_IDX     0x02  /* Index mark */
#define ATA_ERR     0x01  /* Error occurred */

/*
 * ata_ioports - I/O port addresses for ATA device
 *
 * Contains memory-mapped addresses for all device registers.
 */
struct ata_ioports {
	void __iomem *cmd_addr;      /* Command block base */
	void __iomem *data_addr;     /* Data register */
	void __iomem *error_addr;    /* Error/Features register */
	void __iomem *status_addr;   /* Status/Command register (0x1F7) */
	void __iomem *ctl_addr;      /* Control register */
	/* ... other registers ... */
};

/*
 * ata_port - ATA port (connection to device)
 */
struct ata_port {
	struct ata_ioports ioaddr;   /* I/O addresses */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * ioread8 - Memory-mapped I/O read (8-bit)
 * @addr: memory-mapped register address
 *
 * Reads a byte from a memory-mapped device register.
 * The hardware translates this memory access into a device register read.
 *
 * KEY INSIGHT: Unlike port I/O (inb/outb), memory-mapped I/O uses
 * regular load/store instructions but to special addresses that the
 * hardware routes to device registers instead of RAM.
 */
static inline u8 ioread8(void __iomem *addr);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/**
 *	ata_sff_check_status - Read device status reg
 *	@ap: port where the device is
 *
 *	Reads ATA taskfile status register for currently-selected device
 *	and return its value. This also clears pending interrupts
 *	from this device
 *
 *	LOCKING:
 *	Inherited from caller.
 */
u8 ata_sff_check_status(struct ata_port *ap)
{
	return ioread8(ap->ioaddr.status_addr);  /* Memory-mapped I/O read */
}
EXPORT_SYMBOL_GPL(ata_sff_check_status);
