/*
 * Code: IRQ Handler Registration for ATA Host
 * Source: linux/drivers/ata/libata-core.c
 * Function: ata_host_activate()
 * Lines: 6081-6119
 *
 * Description:
 * This function activates an ATA host controller by registering an
 * interrupt handler or setting up polling mode. It demonstrates the
 * choice between interrupt-driven and polling I/O at initialization time.
 * When irq=0, the driver uses polling mode; otherwise, it registers an
 * interrupt handler with devm_request_irq().
 *
 * Chapter 36 Concepts:
 * - Interrupts (Section 36.4): Registering ISR to handle device completion
 * - Polling fallback: When no IRQ is available, use polling mode
 * - Interrupt handler (ISR): irq_handler processes device interrupts
 */

/*
 * =============================================================================
 * REFERENCED DATA STRUCTURES AND TYPES
 * =============================================================================
 */

/* IRQ handler return values */
enum irqreturn {
	IRQ_NONE        = 0,  /* Interrupt was not from this device */
	IRQ_HANDLED     = 1,  /* Interrupt was handled */
	IRQ_WAKE_THREAD = 2,  /* Wake threaded handler */
};
typedef enum irqreturn irqreturn_t;

/*
 * irq_handler_t - Type for interrupt handler functions
 *
 * @irq: IRQ number that fired
 * @dev_id: device identifier passed during registration
 *
 * Returns: IRQ_HANDLED if interrupt was for this device, IRQ_NONE otherwise
 *
 * KEY INSIGHT: The handler is called every time the device raises an
 * interrupt. It must quickly determine if this interrupt is ours and
 * process it or acknowledge it as fast as possible.
 */
typedef irqreturn_t (*irq_handler_t)(int irq, void *dev_id);

/* Common IRQ flags */
#define IRQF_SHARED   (1 << 7)  /* IRQ shared between multiple devices */

/*
 * ata_port - ATA port
 */
struct ata_port {
	unsigned int port_no;    /* Port number */
	/* ... other fields ... */
};

/*
 * ata_host - ATA host controller
 *
 * Represents a physical controller that may have multiple ports.
 */
struct ata_host {
	struct device *dev;       /* Parent device */
	unsigned int n_ports;     /* Number of ports */
	struct ata_port **ports;  /* Array of port pointers */
	/* ... other fields ... */
};

/*
 * scsi_host_template - SCSI host driver template
 *
 * ATA devices are exposed through the SCSI subsystem.
 * This template defines how to interact with the host.
 */
struct scsi_host_template {
	const char *name;
	/* ... operations ... */
};

/*
 * =============================================================================
 * REFERENCED HELPER FUNCTIONS
 * =============================================================================
 */

/*
 * ata_host_start - Start ATA host
 * @host: host to start
 *
 * Initializes the host hardware and prepares it for operation.
 * Must be called before registering IRQ handler.
 */
static int ata_host_start(struct ata_host *host);

/*
 * ata_host_register - Register ATA host with SCSI subsystem
 * @host: host to register
 * @sht: SCSI host template
 *
 * Makes the host available to the system. After this, the host
 * can process I/O requests.
 */
static int ata_host_register(struct ata_host *host,
			     const struct scsi_host_template *sht);

/*
 * devm_request_irq - Request IRQ with automatic cleanup
 * @dev: device requesting the IRQ
 * @irq: IRQ number to request
 * @handler: interrupt handler function
 * @flags: IRQ flags (SHARED, etc.)
 * @name: name for /proc/interrupts
 * @dev_id: cookie passed to handler
 *
 * Registers an interrupt handler that will be automatically freed
 * when the device is removed. The handler is called whenever the
 * device raises an interrupt.
 *
 * KEY INSIGHT: This is how devices notify the CPU of completion.
 * Instead of polling status registers, the CPU can do other work
 * and be interrupted when the device is done.
 */
static int devm_request_irq(struct device *dev, unsigned int irq,
			    irq_handler_t handler, unsigned long flags,
			    const char *name, void *dev_id);

/*
 * devm_free_irq - Free a device-managed IRQ
 * @dev: device that requested the IRQ
 * @irq: IRQ number to free
 * @dev_id: cookie used when registering
 */
static void devm_free_irq(struct device *dev, unsigned int irq, void *dev_id);

/*
 * devm_kasprintf - Allocate and format a string with automatic cleanup
 * @dev: device for allocation
 * @gfp: allocation flags
 * @fmt: format string
 *
 * Used here to create a descriptive name for /proc/interrupts.
 */
static char *devm_kasprintf(struct device *dev, gfp_t gfp, const char *fmt, ...);

/*
 * ata_port_desc_misc - Add IRQ info to port description
 * @ap: port
 * @irq: IRQ number
 */
static void ata_port_desc_misc(struct ata_port *ap, int irq);

/*
 * =============================================================================
 * MAIN FUNCTION
 * =============================================================================
 */

/**
 *	ata_host_activate - start host, request IRQ and register it
 *	@host: target ATA host
 *	@irq: IRQ to request (0 for polling mode)
 *	@irq_handler: irq_handler used when requesting IRQ
 *	@irq_flags: irq_flags used when requesting IRQ
 *	@sht: scsi_host_template to use when registering the host
 *
 *	An invalid IRQ skips the IRQ registration and expects the host to
 *	have set polling mode on the port. In this case, @irq_handler
 *	should be NULL.
 *
 *	LOCKING:
 *	Inherited from calling layer (may sleep).
 *
 *	RETURNS:
 *	0 on success, -errno otherwise.
 */
int ata_host_activate(struct ata_host *host, int irq,
		      irq_handler_t irq_handler, unsigned long irq_flags,
		      const struct scsi_host_template *sht)
{
	int i, rc;
	char *irq_desc;

	rc = ata_host_start(host);
	if (rc)
		return rc;

	/* Special case for polling mode */
	if (!irq) {
		WARN_ON(irq_handler);
		return ata_host_register(host, sht);  /* Polling mode - no IRQ */
	}

	irq_desc = devm_kasprintf(host->dev, GFP_KERNEL, "%s[%s]",
				  dev_driver_string(host->dev),
				  dev_name(host->dev));
	if (!irq_desc)
		return -ENOMEM;

	/* Request IRQ and register interrupt handler */
	rc = devm_request_irq(host->dev, irq, irq_handler, irq_flags,
			      irq_desc, host);
	if (rc)
		return rc;

	for (i = 0; i < host->n_ports; i++)
		ata_port_desc_misc(host->ports[i], irq);

	rc = ata_host_register(host, sht);
	/* if failed, just free the IRQ and leave ports alone */
	if (rc)
		devm_free_irq(host->dev, irq, host);

	return rc;
}
EXPORT_SYMBOL_GPL(ata_host_activate);
