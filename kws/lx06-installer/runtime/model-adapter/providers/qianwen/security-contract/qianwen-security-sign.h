/* Independently implemented byte contract from public Qianwen Web4.12.6.
 * This is not an account/client authorization or device-registration SDK.
 * Callers must obtain their own valid device state from the real provider.
 */
#ifndef QIANWEN_SECURITY_SIGN_H
#define QIANWEN_SECURITY_SIGN_H
#include <stddef.h>

#define QW_SIGN_DEVICE_MAX 256U
#define QW_SIGN_VERSION_MAX 32U
#define QW_SIGN_KP_MAX 1024U
#define QW_SIGN_VALUES_MAX 8192U
#define QW_SIGN_SACSFT_MAX 1024U
#define QW_SIGN_TIMESTAMP_MAX 20U
#define QW_SIGN_BODY_MAX 65536U

struct qw_sign_bytes { const unsigned char *data; size_t bytes; };
struct qw_sign_input {
    struct qw_sign_bytes device, version, kp, values, sacsft, timestamp, body;
};
struct qw_sign_output { char sign[45]; char body_sign[45]; };

/* values is the exact UTF-8 concatenation of Object.keys(data).map(k=>data[k])
 * in JS property enumeration order. body is already serialized exactly once;
 * empty body means the official JS truthy-body branch is absent.
 * No account, network, file, environment, clock, random or logging operations.
 * The caller owns token allocation/one-use semantics, headers and secure I/O.
 */
int qw_security_sign(const struct qw_sign_input *input,
                     struct qw_sign_output *output);
#endif
