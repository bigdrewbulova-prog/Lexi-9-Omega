#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#include "pcm_omega1a_uapi.h"

static const char *mode_name(pcm_u32 mode)
{
    switch (mode) {
    case PCM_OMEGA1A_MODE_SAFE: return "SAFE";
    case PCM_OMEGA1A_MODE_PERSISTENT: return "PERSISTENT";
    case PCM_OMEGA1A_MODE_AI: return "AI";
    case PCM_OMEGA1A_MODE_OMEGA: return "OMEGA";
    default: return "UNKNOWN";
    }
}

int main(int argc, char **argv)
{
    struct pcm_omega1a_info info = {0};
    struct pcm_omega1a_telemetry telemetry = {0};
    const char *path;
    int fd;

    if (argc != 2) {
        fprintf(stderr, "usage: %s /dev/pcm_omega1a_<pci-id>\n", argv[0]);
        return 2;
    }

    path = argv[1];
    fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        fprintf(stderr, "open %s: %s\n", path, strerror(errno));
        return 1;
    }

    if (ioctl(fd, PCM_OMEGA1A_IOC_GET_INFO, &info) < 0) {
        fprintf(stderr, "GET_INFO: %s\n", strerror(errno));
        close(fd);
        return 1;
    }

    if (ioctl(fd, PCM_OMEGA1A_IOC_GET_TELEMETRY, &telemetry) < 0) {
        fprintf(stderr, "GET_TELEMETRY: %s\n", strerror(errno));
        close(fd);
        return 1;
    }

    printf("PCM-Ω1A ABI: %u\n", info.abi_version);
    printf("mode: %s (%u)\n", mode_name(info.mode), info.mode);
    printf("journal_seq: %u\n", info.journal_seq);
    printf("bank_size_bytes: %llu\n", (unsigned long long)info.bank_size_bytes);
    printf("temperature_millic: %u\n", telemetry.temp_millic);
    printf("voltage_mv: %u\n", telemetry.voltage_mv);
    printf("current_ma: %u\n", telemetry.current_ma);
    printf("ecc_correctable: %u\n", telemetry.ecc_correctable);
    printf("ecc_uncorrectable: %u\n", telemetry.ecc_uncorrectable);

    close(fd);
    return 0;
}
