/*
 * Code: Interrupt vs Polling - ATA Command Issue
 * Source: linux/drivers/ata/libata-sff.c
 * Function: ata_sff_qc_issue()
 * Lines: 1282-1359
 *
 * Description:
 * This function demonstrates the choice between interrupt-driven and
 * polling-based I/O. When the ATA_FLAG_PIO_POLLING flag is set, the driver
 * uses polling mode instead of waiting for interrupts. The function shows
 * different handling paths based on the protocol type (PIO read/write).
 *
 * Chapter 36 Concepts:
 * - Interrupts vs Polling (Section 36.4): Choosing between interrupt-driven
 *   and polling-based I/O based on device characteristics
 * - Hybrid approach: Some devices use polling for fast operations and
 *   interrupts for slow ones
 * - Canonical Protocol (Section 36.3): Device selection, command issue
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND CONSTANTS
 * =============================================================================
 */

/* Port flags - determine I/O handling mode */
#define ATA_FLAG_PIO_POLLING  (1 << 9)  /* Use polling for PIO operations */

/* Taskfile flags */
#define ATA_TFLAG_POLLING     (1 << 2)  /* This command uses polling */
#define ATA_TFLAG_WRITE       (1 << 3)  /* Data transfer direction: write */

/* Device flags */
#define ATA_DFLAG_CDB_INTR    (1 << 3)  /* Device supports CDB interrupt */

/* Error codes */
#define AC_ERR_SYSTEM         (1 << 0)  /* System error */

/* ATA protocol types - determines how data is transferred */
enum ata_prot_type {
	ATA_PROT_NODATA,    /* No data transfer */
	ATA_PROT_PIO,       /* PIO (Programmed I/O) - CPU moves data */
	ATAPI_PROT_PIO,     /* ATAPI PIO protocol */
	ATAPI_PROT_NODATA,  /* ATAPI no data */
	/* ... other protocols (DMA, NCQ, etc.) ... */
};

/* Host State Machine states */
enum hsm_task_states {
	HSM_ST_IDLE,        /* Idle, no active command */
	HSM_ST,             /* Awaiting data transfer */
	HSM_ST_FIRST,       /* First data transfer pending */
	HSM_ST_LAST,        /* Last operation before completion */
	HSM_ST_ERR,         /* Error occurred */
};

/*
 * ata_taskfile - ATA command parameters
 */
struct ata_taskfile {
	unsigned long flags;    /* Taskfile flags (POLLING, WRITE, etc.) */
	u8 protocol;            /* Transfer protocol */
	u8 command;             /* Command opcode */
	/* ... register values ... */
};

/*
 * ata_device - ATA device information
 */
struct ata_device {
	struct ata_link *link;  /* Link this device is on */
	unsigned int devno;     /* Device number on port (0 or 1) */
	unsigned int flags;     /* Device flags */
	/* ... other fields ... */
};

/*
 * ata_link - ATA link (connection between port and device)
 */
struct ata_link {
	struct ata_port *ap;    /* Parent port */
	/* ... other fields ... */
};

/*
 * ata_port - ATA port
 */
struct ata_port {
	unsigned int flags;             /* Port flags (PIO_POLLING, etc.) */
	enum hsm_task_states hsm_task_state;  /* Current state machine state */
	/* ... other fields ... */
};

/*
 * ata_queued_cmd - Queued ATA command
 *
 * Represents a command that has been submitted for execution.
 */
struct ata_queued_cmd {
	struct ata_port *ap;            /* Port this command is on */
	struct ata_device *dev;         /* Target device */
	struct ata_taskfile tf;         /* Command parameters */
	unsigned int tag;               /* Command tag for tracking */
	/* ... other fields ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * ata_dev_select - Select device on port
 * @ap: port
 * @devno: device number (0 = master, 1 = slave)
 * @wait: wait for device selection
 * @can_sleep: can sleep during wait
 *
 * Selects which device on the port will receive commands.
 * IDE/ATA supports up to 2 devices per port (master/slave).
 */
static void ata_dev_select(struct ata_port *ap, unsigned int devno,
			   unsigned int wait, unsigned int can_sleep);

/*
 * ata_qc_set_polling - Configure command for polling mode
 * @qc: queued command
 *
 * Sets up the command to use polling instead of interrupts.
 * Polling is used when hardware doesn't support interrupts
 * or for very fast operations where interrupt overhead dominates.
 */
static void ata_qc_set_polling(struct ata_queued_cmd *qc);

/*
 * ata_tf_to_host - Write taskfile registers to device
 * @ap: port
 * @tf: taskfile to write
 * @tag: command tag
 *
 * Writes all the taskfile registers to the device, then
 * writes the command register to start execution.
 */
static void ata_tf_to_host(struct ata_port *ap, const struct ata_taskfile *tf,
			   unsigned int tag);

/*
 * ata_sff_queue_pio_task - Queue polling task
 * @link: ATA link
 * @delay: delay before running
 *
 * Schedules a workqueue task to poll the device for completion.
 * The task will repeatedly check device status until complete.
 *
 * KEY INSIGHT: This is the polling alternative to interrupt-driven I/O.
 * Instead of waiting for an interrupt, we periodically check status.
 */
static void ata_sff_queue_pio_task(struct ata_link *link, unsigned long delay);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/**
 *	ata_sff_qc_issue - issue taskfile to a SFF controller
 *	@qc: command to issue to device
 *
 *	LOCKING:
 *	spin_lock_irqsave(host lock)
 *
 *	RETURNS:
 *	Zero on success, AC_ERR_* mask on failure
 */
unsigned int ata_sff_qc_issue(struct ata_queued_cmd *qc)
{
	struct ata_port *ap = qc->ap;
	struct ata_link *link = qc->dev->link;

	/* Use polling pio if the LLD doesn't handle
	 * interrupt driven pio and atapi CDB interrupt.
	 */
	if (ap->flags & ATA_FLAG_PIO_POLLING)
		qc->tf.flags |= ATA_TFLAG_POLLING;  /* Choose polling over interrupts */

	/* select the device */
	ata_dev_select(ap, qc->dev->devno, 1, 0);

	/* start the command */
	switch (qc->tf.protocol) {
	case ATA_PROT_NODATA:
		if (qc->tf.flags & ATA_TFLAG_POLLING)
			ata_qc_set_polling(qc);

		ata_tf_to_host(ap, &qc->tf, qc->tag);
		ap->hsm_task_state = HSM_ST_LAST;

		if (qc->tf.flags & ATA_TFLAG_POLLING)
			ata_sff_queue_pio_task(link, 0);  /* Queue polling task */

		break;

	case ATA_PROT_PIO:
		if (qc->tf.flags & ATA_TFLAG_POLLING)
			ata_qc_set_polling(qc);

		ata_tf_to_host(ap, &qc->tf, qc->tag);

		if (qc->tf.flags & ATA_TFLAG_WRITE) {
			/* PIO data out protocol */
			ap->hsm_task_state = HSM_ST_FIRST;
			ata_sff_queue_pio_task(link, 0);
		} else {
			/* PIO data in protocol */
			ap->hsm_task_state = HSM_ST;

			if (qc->tf.flags & ATA_TFLAG_POLLING)
				ata_sff_queue_pio_task(link, 0);

			/* if polling, ata_sff_pio_task() handles the rest.
			 * otherwise, interrupt handler takes over from here.
			 */
		}
		break;

	case ATAPI_PROT_PIO:
	case ATAPI_PROT_NODATA:
		if (qc->tf.flags & ATA_TFLAG_POLLING)
			ata_qc_set_polling(qc);

		ata_tf_to_host(ap, &qc->tf, qc->tag);
		ap->hsm_task_state = HSM_ST_FIRST;

		/* send cdb by polling if no cdb interrupt */
		if ((!(qc->dev->flags & ATA_DFLAG_CDB_INTR)) ||
		    (qc->tf.flags & ATA_TFLAG_POLLING))
			ata_sff_queue_pio_task(link, 0);
		break;

	default:
		return AC_ERR_SYSTEM;
	}

	return 0;
}
EXPORT_SYMBOL_GPL(ata_sff_qc_issue);
