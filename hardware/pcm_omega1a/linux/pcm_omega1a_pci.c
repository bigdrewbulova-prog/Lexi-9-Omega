// SPDX-License-Identifier: GPL-2.0
/*
 * PCM-Ω1A EVT-2 Linux PCI probe driver.
 *
 * This driver deliberately exposes only read-only status/telemetry ioctls.
 * Privileged mode changes and bank mappings stay disabled until an authenticated
 * mailbox implementation can validate approval handles in hardware.
 */

#include <linux/fs.h>
#include <linux/io.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/pci.h>
#include <linux/slab.h>
#include <linux/uaccess.h>

#include "pcm_omega1a_uapi.h"

#define DRV_NAME "pcm_omega1a"

/*
 * 0xffff/0xffff is intentionally non-production. Replace with the FPGA board's
 * assigned vendor/device IDs, or use the PCI core's dynamic new_id mechanism
 * during controlled lab bring-up.
 */
#define PCM_OMEGA1A_VENDOR_ID 0xffff
#define PCM_OMEGA1A_DEVICE_ID 0xffff

#define PCM_BAR_CONTROL 0
#define PCM_BAR_MEMORY  2
#define PCM_CONTROL_MIN_LEN 0x48
#define PCM_BANK_SIZE_BYTES (256ULL * 1024ULL * 1024ULL)

#define REG_STATUS            0x0004
#define REG_MODE              0x0008
#define REG_ECC_CORRECTABLE   0x0014
#define REG_ECC_UNCORRECTABLE 0x0018
#define REG_TEMP_MILLIC       0x0020
#define REG_VOLTAGE_MV        0x0024
#define REG_CURRENT_MA        0x0028
#define REG_JOURNAL_SEQ       0x0030

struct pcm_omega1a_dev {
    struct pci_dev *pdev;
    void __iomem *ctrl;
    struct miscdevice miscdev;
};

static u32 pcm_readl(struct pcm_omega1a_dev *pcm, u32 offset)
{
    return readl(pcm->ctrl + offset);
}

static int pcm_omega1a_open(struct inode *inode, struct file *file)
{
    struct miscdevice *misc = file->private_data;
    struct pcm_omega1a_dev *pcm;

    pcm = container_of(misc, struct pcm_omega1a_dev, miscdev);
    file->private_data = pcm;
    return 0;
}

static long pcm_omega1a_ioctl(struct file *file, unsigned int cmd,
                              unsigned long arg)
{
    struct pcm_omega1a_dev *pcm = file->private_data;
    void __user *argp = (void __user *)arg;

    switch (cmd) {
    case PCM_OMEGA1A_IOC_GET_INFO: {
        struct pcm_omega1a_info info = {
            .abi_version = PCM_OMEGA1A_ABI_VERSION,
            .mode = pcm_readl(pcm, REG_MODE) & 0x3,
            .journal_seq = pcm_readl(pcm, REG_JOURNAL_SEQ),
            .bank_size_bytes = PCM_BANK_SIZE_BYTES,
        };

        if (copy_to_user(argp, &info, sizeof(info)))
            return -EFAULT;
        return 0;
    }

    case PCM_OMEGA1A_IOC_GET_TELEMETRY: {
        struct pcm_omega1a_telemetry telemetry = {
            .temp_millic = pcm_readl(pcm, REG_TEMP_MILLIC),
            .voltage_mv = pcm_readl(pcm, REG_VOLTAGE_MV),
            .current_ma = pcm_readl(pcm, REG_CURRENT_MA),
            .ecc_correctable = pcm_readl(pcm, REG_ECC_CORRECTABLE),
            .ecc_uncorrectable = pcm_readl(pcm, REG_ECC_UNCORRECTABLE),
        };

        if (copy_to_user(argp, &telemetry, sizeof(telemetry)))
            return -EFAULT;
        return 0;
    }

    case PCM_OMEGA1A_IOC_SET_MODE:
    case PCM_OMEGA1A_IOC_MAP_BANK:
        /* Fail closed until approval-handle verification exists in hardware. */
        return -EOPNOTSUPP;

    default:
        return -ENOTTY;
    }
}

static const struct file_operations pcm_omega1a_fops = {
    .owner = THIS_MODULE,
    .open = pcm_omega1a_open,
    .unlocked_ioctl = pcm_omega1a_ioctl,
#ifdef CONFIG_COMPAT
    .compat_ioctl = pcm_omega1a_ioctl,
#endif
    .llseek = noop_llseek,
};

static int pcm_omega1a_probe(struct pci_dev *pdev,
                             const struct pci_device_id *id)
{
    struct pcm_omega1a_dev *pcm;
    int ret;
    u32 status;

    ret = pci_enable_device_mem(pdev);
    if (ret)
        return ret;

    ret = pci_request_regions(pdev, DRV_NAME);
    if (ret)
        goto err_disable;

    if (!(pci_resource_flags(pdev, PCM_BAR_CONTROL) & IORESOURCE_MEM) ||
        pci_resource_len(pdev, PCM_BAR_CONTROL) < PCM_CONTROL_MIN_LEN) {
        dev_err(&pdev->dev, "BAR0 is missing or smaller than 0x%x bytes\n",
                PCM_CONTROL_MIN_LEN);
        ret = -ENODEV;
        goto err_regions;
    }

    pcm = devm_kzalloc(&pdev->dev, sizeof(*pcm), GFP_KERNEL);
    if (!pcm) {
        ret = -ENOMEM;
        goto err_regions;
    }

    pcm->pdev = pdev;
    pcm->ctrl = pci_iomap(pdev, PCM_BAR_CONTROL, 0);
    if (!pcm->ctrl) {
        ret = -ENOMEM;
        goto err_regions;
    }

    status = pcm_readl(pcm, REG_STATUS);
    if (!(status & 0x1)) {
        dev_err(&pdev->dev, "controller did not report READY\n");
        ret = -ENODEV;
        goto err_iounmap;
    }

    pcm->miscdev.minor = MISC_DYNAMIC_MINOR;
    pcm->miscdev.name = devm_kasprintf(&pdev->dev, GFP_KERNEL,
                                       "pcm_omega1a_%s", pci_name(pdev));
    if (!pcm->miscdev.name) {
        ret = -ENOMEM;
        goto err_iounmap;
    }
    pcm->miscdev.fops = &pcm_omega1a_fops;
    pcm->miscdev.parent = &pdev->dev;
    pcm->miscdev.mode = 0600;

    ret = misc_register(&pcm->miscdev);
    if (ret)
        goto err_iounmap;

    pci_set_drvdata(pdev, pcm);

    dev_info(&pdev->dev,
             "PCM-Ω1A EVT-2 probe ready: mode=%u journal=%u; BAR2 remains unmapped\n",
             pcm_readl(pcm, REG_MODE) & 0x3,
             pcm_readl(pcm, REG_JOURNAL_SEQ));
    return 0;

err_iounmap:
    pci_iounmap(pdev, pcm->ctrl);
err_regions:
    pci_release_regions(pdev);
err_disable:
    pci_disable_device(pdev);
    return ret;
}

static void pcm_omega1a_remove(struct pci_dev *pdev)
{
    struct pcm_omega1a_dev *pcm = pci_get_drvdata(pdev);

    if (pcm) {
        misc_deregister(&pcm->miscdev);
        if (pcm->ctrl)
            pci_iounmap(pdev, pcm->ctrl);
    }

    pci_release_regions(pdev);
    pci_disable_device(pdev);
}

static const struct pci_device_id pcm_omega1a_ids[] = {
    { PCI_DEVICE(PCM_OMEGA1A_VENDOR_ID, PCM_OMEGA1A_DEVICE_ID) },
    { 0, }
};
MODULE_DEVICE_TABLE(pci, pcm_omega1a_ids);

static struct pci_driver pcm_omega1a_driver = {
    .name = DRV_NAME,
    .id_table = pcm_omega1a_ids,
    .probe = pcm_omega1a_probe,
    .remove = pcm_omega1a_remove,
};
module_pci_driver(pcm_omega1a_driver);

MODULE_AUTHOR("Lexi.PHYS / Lexi-9-OMEGA");
MODULE_DESCRIPTION("PCM-Ω1A EVT-2 read-only PCI probe driver");
MODULE_LICENSE("GPL");
