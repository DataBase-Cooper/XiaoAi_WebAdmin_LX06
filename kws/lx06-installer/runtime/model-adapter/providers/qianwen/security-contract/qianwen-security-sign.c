/* Public byte-level signing arithmetic only. No fixed provider key, fake
 * device state or bypass is embedded. The ephemeral sacsft belongs to the
 * caller's legitimately registered device and is never returned or logged.
 */
#define OPENSSL_SUPPRESS_DEPRECATED
#include "qianwen-security-sign.h"
#include <limits.h>
#include <openssl/evp.h>
#include <openssl/hmac.h>
#include <stdint.h>
#include <string.h>

static void wipe(void *memory, size_t bytes) {
    volatile unsigned char *p = memory;
    while (bytes--) *p++ = 0;
}
static int bounded(struct qw_sign_bytes s, size_t maximum, int required) {
    return s.bytes <= maximum && (!s.bytes || s.data) && (!required || s.bytes);
}
static int signature(const unsigned char *key, size_t key_bytes,
                     const unsigned char *data, size_t bytes, char result[45]) {
    unsigned char digest[EVP_MAX_MD_SIZE]; unsigned length = 0;
    int ok = key_bytes <= INT_MAX &&
        HMAC(EVP_sha256(), key, (int)key_bytes, data, bytes, digest, &length) &&
        length == 32 && EVP_EncodeBlock((unsigned char *)result, digest, 32) == 44;
    wipe(digest, sizeof(digest));
    if (!ok) { wipe(result, 45); return -1; }
    result[44] = 0; return 0;
}
int qw_security_sign(const struct qw_sign_input *in, struct qw_sign_output *out) {
    if (!out) return -1;
    memset(out, 0, sizeof(*out));
    if (!in || !bounded(in->device, QW_SIGN_DEVICE_MAX, 1) ||
        !bounded(in->version, QW_SIGN_VERSION_MAX, 1) ||
        !bounded(in->kp, QW_SIGN_KP_MAX, 0) ||
        !bounded(in->values, QW_SIGN_VALUES_MAX, 0) ||
        !bounded(in->sacsft, QW_SIGN_SACSFT_MAX, 1) ||
        !bounded(in->timestamp, QW_SIGN_TIMESTAMP_MAX, 1) ||
        !bounded(in->body, QW_SIGN_BODY_MAX, 0)) return -1;
    for (size_t i = 0; i < in->timestamp.bytes; ++i)
        if (in->timestamp.data[i] < '0' || in->timestamp.data[i] > '9') return -1;
    unsigned char key[QW_SIGN_SACSFT_MAX + 1 + QW_SIGN_TIMESTAMP_MAX];
    unsigned char canonical[QW_SIGN_DEVICE_MAX + QW_SIGN_VERSION_MAX +
                            QW_SIGN_KP_MAX + QW_SIGN_VALUES_MAX + 44];
    size_t key_bytes = in->sacsft.bytes + 1 + in->timestamp.bytes, used = 0;
    memcpy(key, in->sacsft.data, in->sacsft.bytes);
    key[in->sacsft.bytes] = ':';
    memcpy(key + in->sacsft.bytes + 1, in->timestamp.data, in->timestamp.bytes);
    int result = -1;
    if (in->body.bytes && signature(key, key_bytes, in->body.data, in->body.bytes, out->body_sign)) goto done;
    const struct qw_sign_bytes parts[] = {in->device, in->version, in->kp, in->values};
    for (unsigned i = 0; i < sizeof(parts)/sizeof(parts[0]); ++i) {
        if (parts[i].bytes) memcpy(canonical + used, parts[i].data, parts[i].bytes);
        used += parts[i].bytes;
    }
    if (out->body_sign[0]) { memcpy(canonical + used, out->body_sign, 44); used += 44; }
    result = signature(key, key_bytes, canonical, used, out->sign);
done:
    wipe(key, sizeof(key)); wipe(canonical, sizeof(canonical));
    if (result) wipe(out, sizeof(*out));
    return result;
}
