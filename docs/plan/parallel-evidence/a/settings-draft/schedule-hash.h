/* Bounded digest adapter; algorithm and context are owned by the repository's
 * existing LibTomCrypt implementation, also used by the OTA verifier. */
#ifndef LX06_SCHEDULE_HASH_H
#define LX06_SCHEDULE_HASH_H
#include <stddef.h>
/* Opaque bytes are copied into the vendor's correctly typed local context;
 * no layout declarations, pointer casts or alignment assumptions escape it. */
struct eo_schedule_hash { unsigned char state[256]; };
int eo_schedule_hash_init(struct eo_schedule_hash *context);
int eo_schedule_hash_update(struct eo_schedule_hash *context,const void *data,size_t length);
int eo_schedule_hash_done(struct eo_schedule_hash *context,unsigned char result[32]);
int eo_schedule_hash_fd(int fd,size_t length,unsigned char *buffer,size_t capacity,
                        unsigned char result[32]);
#endif
