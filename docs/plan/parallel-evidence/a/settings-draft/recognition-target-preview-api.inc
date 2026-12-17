/* HOST ONLY. Preview result owns bytes, never the loaded editor revision. */
#ifndef LX06_RECOGNITION_TARGET_VIEW_FIXTURE
#error "complete target preview requires the private view fixture"
#endif
const char *recognition_target_preview_data(const struct rtv_snapshot *s,size_t *bytes) {
    if(!s||s->revision||!s->data||!bytes) return NULL;
    *bytes=s->bytes;return s->data;
}
