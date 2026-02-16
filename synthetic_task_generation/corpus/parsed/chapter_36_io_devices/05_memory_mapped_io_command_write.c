/*
 * Code: Memory-Mapped I/O - Writing Command to Device
 * Source: linux/drivers/ata/libata-sff.c
 * Function: ata_sff_exec_command()
 * Lines: 420-435
 *
 * Description:
 * This function demonstrates writing an ATA command to the device's
 * command register using memory-mapped I/O. The iowrite8() function
 * performs a write to the device register mapped into memory space.
 * This triggers the device to start executing the command.
 *
 * Chapter 36 Concepts:
 * - Memory-Mapped I/O (Section 36.6): OS issues store to device register
 *   address, hardware routes it to the device
 * - Canonical Protocol (Section 36.3): Writing command to COMMAND register
 *   starts the device and executes the command
 * - IDE Disk Driver (Section 36.8): Command Register at 0x1F7
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES
 * =============================================================================
 */

/*
 * ata_ioports - I/O port addresses for ATA device
 *
 * Contains memory-mapped addresses for all device registers.
 */
struct ata_ioports {
	void __iomem *cmd_addr;      /* Command block base */
	void __iomem *data_addr;     /* Data register */
	void __iomem *error_addr;    /* Error/Features register */
	void __iomem *feature_addr;  /* Features register (alias) */
	void __iomem *nsect_addr;    /* Sector count register */
	void __iomem *lbal_addr;     /* LBA low */
	void __iomem *lbam_addr;     /* LBA mid */
	void __iomem *lbah_addr;     /* LBA high */
	void __iomem *device_addr;   /* Device/head register */
	void __iomem *status_addr;   /* Status register */
	void __iomem *command_addr;  /* Command register (0x1F7) - writing here triggers command */
	void __iomem *ctl_addr;      /* Control register */
};

/*
 * ata_port - ATA port (connection to device)
 */
struct ata_port {
	struct ata_ioports ioaddr;   /* I/O addresses for registers */
	unsigned int flags;          /* Port flags */
	/* ... other fields ... */
};

/*
 * ata_taskfile - ATA command parameters
 *
 * Contains all the registers needed to issue an ATA command.
 * The 'command' field holds the opcode to execute.
 */
struct ata_taskfile {
	unsigned long flags;         /* Taskfile flags */
	u8 protocol;                 /* Protocol type */

	u8 ctl;                      /* Control register */

	u8 hob_feature;              /* HOB (High Order Byte) feature */
	u8 hob_nsect;                /* HOB sector count */
	u8 hob_lbal;                 /* HOB LBA low */
	u8 hob_lbam;                 /* HOB LBA mid */
	u8 hob_lbah;                 /* HOB LBA high */

	u8 feature;                  /* Feature register */
	u8 nsect;                    /* Sector count */
	u8 lbal;                     /* LBA low */
	u8 lbam;                     /* LBA mid */
	u8 lbah;                     /* LBA high */

	u8 device;                   /* Device/head register */

	u8 command;                  /* COMMAND opcode - triggers device action */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * iowrite8 - Memory-mapped I/O write (8-bit)
 * @value: value to write
 * @addr: memory-mapped register address
 *
 * Writes a byte to a memory-mapped device register.
 * The hardware translates this memory access into a device register write.
 *
 * KEY INSIGHT: Unlike port I/O (outb), memory-mapped I/O uses
 * regular store instructions but to special addresses that the
 * hardware routes to device registers instead of RAM.
 */
static inline void iowrite8(u8 value, void __iomem *addr);

/*
 * ata_sff_pause - Pause after command issue
 * @ap: port to pause
 *
 * Provides a small delay after writing to the command register.
 * This ensures the command has been properly latched by the device
 * before subsequent operations. Required by ATA timing specifications.
 */
static inline void ata_sff_pause(struct ata_port *ap);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/**
 *	ata_sff_exec_command - issue ATA command to host controller
 *	@ap: port to which command is being issued
 *	@tf: ATA taskfile register set
 *
 *	Issues ATA command, with proper synchronization with interrupt
 *	handler / other threads.
 *
 *	LOCKING:
 *	spin_lock_irqsave(host lock)
 */
void ata_sff_exec_command(struct ata_port *ap, const struct ata_taskfile *tf)
{
	iowrite8(tf->command, ap->ioaddr.command_addr);  /* Write to command register */
	ata_sff_pause(ap);  /* Synchronization delay */
}
EXPORT_SYMBOL_GPL(ata_sff_exec_command);
