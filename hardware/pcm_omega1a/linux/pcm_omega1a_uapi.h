#ifndef PCM_OMEGA1A_UAPI_H
#define PCM_OMEGA1A_UAPI_H

#ifdef __KERNEL__
#include <linux/ioctl.h>
#include <linux/types.h>
typedef __u32 pcm_u32;
typedef __u64 pcm_u64;
#else
#include <stdint.h>
#include <sys/ioctl.h>
typedef uint32_t pcm_u32;
typedef uint64_t pcm_u64;
#endif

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
    pcm_u32 abi_version;
    pcm_u32 mode;
    pcm_u32 journal_seq;
    pcm_u32 reserved0;
    pcm_u64 bank_size_bytes;
};

struct pcm_omega1a_mode_request {
    pcm_u32 mode;
    pcm_u32 approval_handle;
};

struct pcm_omega1a_map_request {
    pcm_u32 bank;
    pcm_u32 approval_handle;
    pcm_u64 offset;
    pcm_u64 length;
};

struct pcm_omega1a_telemetry {
    pcm_u32 temp_millic;
    pcm_u32 voltage_mv;
    pcm_u32 current_ma;
    pcm_u32 ecc_correctable;
    pcm_u32 ecc_uncorrectable;
    pcm_u32 reserved0;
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
