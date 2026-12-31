// SPDX-License-Identifier: GPL-2.0-only
#include <linux/iopoll.h>
#include <linux/module.h>
#include <linux/pci.h>

#define CONTROL_MASK (PCI_EXP_LNKCTL2_TLS | PCI_EXP_LNKCTL2_HASD)
#define GEN4_FIXED (PCI_EXP_LNKCTL2_TLS_16_0GT | PCI_EXP_LNKCTL2_HASD)
#define STATUS_MASK (PCI_EXP_LNKSTA_CLS | PCI_EXP_LNKSTA_NLW | PCI_EXP_LNKSTA_LT)
#define GEN4_X4 (PCI_EXP_LNKSTA_CLS_16_0GB | PCI_EXP_LNKSTA_NLW_X4)

static const struct pci_device_id sonnet_ids[] = {
	{ PCI_DEVICE_SUB(PCI_VENDOR_ID_NVIDIA, 0x2c02, 0x1462, 0x5315) },
	{}
};

static bool link_idle(struct pci_dev *port)
{
	u16 status;
	int rc;

	return !poll_timeout_us(rc = pcie_capability_read_word(port, PCI_EXP_LNKSTA, &status),
				rc || !(status & PCI_EXP_LNKSTA_LT), 2000, 1000000, false) && !rc;
}

static bool verify(struct pci_dev *dev)
{
	u16 control, status;

	if (pcie_capability_read_word(dev, PCI_EXP_LNKCTL2, &control) ||
	    pcie_capability_read_word(dev, PCI_EXP_LNKSTA, &status))
		return false;
	pci_info(dev, "sonnet_gen4: LnkCtl2=%04x LnkSta=%04x\n", control, status);
	return (control & CONTROL_MASK) == GEN4_FIXED && (status & STATUS_MASK) == GEN4_X4;
}

static int sonnet_probe(struct pci_dev *gpu, const struct pci_device_id *id)
{
	struct pci_dev *port = pci_upstream_bridge(gpu);

	if (!pci_match_id(sonnet_ids, gpu))
		return -ENODEV;
	if (!port || port->vendor != PCI_VENDOR_ID_INTEL || port->device != 0x5786 ||
	    pci_pcie_type(port) != PCI_EXP_TYPE_DOWNSTREAM || !pci_is_pcie(gpu)) {
		pci_err(gpu, "sonnet_gen4: expected PCIe endpoint directly under JHL9480\n");
		goto hold;
	}

	if (pcie_capability_clear_and_set_word(port, PCI_EXP_LNKCTL2, CONTROL_MASK, GEN4_FIXED) ||
	    pcie_capability_clear_and_set_word(gpu, PCI_EXP_LNKCTL2, CONTROL_MASK, GEN4_FIXED) ||
	    !link_idle(port) ||
	    pcie_capability_set_word(port, PCI_EXP_LNKCTL, PCI_EXP_LNKCTL_RL) ||
	    !link_idle(port))
		goto hold;

	msleep(2000);
	if (!verify(port) || !verify(gpu))
		goto hold;

	/* Decline the device so NVIDIA probes it only after both readbacks pass. */
	pci_info(gpu, "sonnet_gen4: verified 16 GT/s x4 on both ends; releasing GPU\n");
	return -ENODEV;

hold:
	pci_err(gpu, "sonnet_gen4: link check failed; withholding GPU from NVIDIA\n");
	return 0;
}

static int after_bind(struct notifier_block *nb, unsigned long event, void *data)
{
	struct device *dev = data;
	struct pci_dev *gpu = to_pci_dev(dev);
	struct pci_dev *port;
	bool port_ok, gpu_ok;

	if (event != BUS_NOTIFY_BOUND_DRIVER || !pci_match_id(sonnet_ids, gpu) ||
	    strcmp(dev->driver->name, "nvidia"))
		return NOTIFY_DONE;

	port = pci_upstream_bridge(gpu);
	port_ok = port && verify(port);
	gpu_ok = verify(gpu);
	pci_info(gpu, "sonnet_gen4: after NVIDIA bind: %s\n",
		 port_ok && gpu_ok ? "verified 16 GT/s x4" : "lock not verified");
	return NOTIFY_OK;
}

static struct notifier_block sonnet_notifier = { .notifier_call = after_bind };

static struct pci_driver sonnet_driver = {
	.name = "sonnet_gen4",
	.id_table = sonnet_ids,
	.probe = sonnet_probe,
	.driver.probe_type = PROBE_FORCE_SYNCHRONOUS,
};

static int __init sonnet_init(void)
{
	int rc = bus_register_notifier(&pci_bus_type, &sonnet_notifier);

	if (rc)
		return rc;
	rc = pci_register_driver(&sonnet_driver);
	if (rc)
		bus_unregister_notifier(&pci_bus_type, &sonnet_notifier);
	return rc;
}
module_init(sonnet_init);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Train the MSI RTX 5080 behind the Sonnet JHL9480 at Gen4 before NVIDIA probes");
