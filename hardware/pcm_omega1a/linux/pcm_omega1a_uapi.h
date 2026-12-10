#ifndef PCM_OMEGA1A_UAPI_H
#define PCM_OMEGA1A_UAPI_H

#include <stdint.h>
#include <sys/ioctl.h>

#define PCM_OMEGA1A_ABI_VERSION 1u
#define PCM_OMEGA1A_IOC_MAGIC   'P'

enum pcm_omega1a_mode {
    PCM_OMEGA1A_MODE_SAFE = 0,
    PCM_OMEGA1A_MODE_PERSISTENT = 1,
    PCM_OMEGA1A_MODE_AI = 2,
    PCM_OMEGA1A_MODE_OMEGA = 3,
};

enum pcm_omega1a_bank {
    PCM_OMEGA1A_BANK_A = 0,
    PCM_OMEGA1A_BANK_B = 1,
    PCM_OMEGA1A_BANK_C = 2,
    PCM_OMEGA1A_BANK_D = 3,
};

struct pcm_omega1a_info {
    uint32_t abi_version;
    uint32_t mode;
    uint32_t journal_seq;
    uint32_t reserved0;
    uint64_t bank_size_bytes;
};

struct pcm_omega1a_mode_request {
    uint32_t mode;
    uint32_t approval_handle;
};

struct pcm_omega1a_map_request {
    uint32_t bank;
    uint32_t approval_handle;
    uint64_t offset;
    uint64_t length;
};

struct pcm_omega1a_telemetry {
    uint32_t temp_millic;
    uint32_t voltage_mv;
    uint32_t current_ma;
    uint32_t ecc_correctable;
    uint32_t ecc_uncorrectable;
    uint32_t reserved0;
};

#define PCM_OMEGA1A_IOC_GET_INFO \
    _IOR(PCM_OMEGA1A_IOC_MAGIC, 0x00, struct pcm_omega1a_info)

#define PCM_OMEGA1A_IOC_SET_MODE \
    _IOW(PCM_OMEGA1A_IOC_MAGIC, 0x01, struct pcm_omega1a_mode_request)

#define PCM_OMEGA1A_IOC_MAP_BANK \
    _IOW(PCM_OMEGA1A_IOC_MAGIC, 0x02, struct pcm_omega1a_map_request)

#define PCM_OMEGA1A_IOC_GET_TELEMETRY \
    _IOR(PCM_OMEGA1A_IOC_MAGIC, 0x03, struct pcm_omega1a_telemetry)

#endif
