/* Wake history has no capture input or inference work of its own. */
enum {
    OWW_LOG_NEAR_POINTS = 50,
    OWW_LOG_GAP = 4 * OWW_HOP,
    OWW_LOG_TAIL = 2 * OWW_HOP,
    OWW_LOG_POST = 6 * OWW_HOP, /* 480 ms after the decision */
};
static struct oww_log_event {
    uint64_t last, clip_end, copied_to, stop_at;
    unsigned count, matched;
    int16_t *clip;
    struct oww_log_score {
        unsigned score, reason;
    } models[OWW_MODELS];
    uint32_t matched_result;
} wake_event;
static int oww_log_thresholds[OWW_MODELS];

static void oww_log_copy_clip(const int16_t *head, unsigned first,
                              const int16_t *tail, unsigned count)
{
    int16_t *clip = realloc(wake_event.clip, count * sizeof(*clip));
    if (!clip) return;
    memcpy(clip, head, first * sizeof(*clip));
    memcpy(clip + first, tail, (count - first) * sizeof(*clip));
    wake_event.clip = clip;
    wake_event.count = count;
}

static void oww_log_copy_history(uint64_t end, unsigned count)
{
    unsigned from = (unsigned)((end - count) % RING_SAMPLES);
    unsigned first = RING_SAMPLES - from;
    if (first > count) first = count;
    oww_log_copy_clip(history + from, first, history, count);
}

/* Sample the original-length window when its tail reaches the ring. Later
 * scores can keep the event open long after the ring overwrites its onset. */
static void oww_log_snapshot(uint64_t now)
{
    if (!wake_event.clip_end || now < wake_event.clip_end) return;
    uint64_t end = wake_event.clip_end;
    wake_event.clip_end = 0;
    if (end < SAMPLE_RATE / 2 || now - end >= HISTORY) return;
    unsigned count = HISTORY - (unsigned)(now - end);
    if (count > end) count = (unsigned)end;
    if (count < SAMPLE_RATE / 2) return;
    oww_log_copy_history(end, count);
    wake_event.copied_to = end;
    wake_event.stop_at = end + 2*OWW_HOP;
}

/* Append only contiguous samples from the scored microphone. Pin the
 * original start, including when the ticket is confirmed 160ms late. */
static void oww_log_append(void)
{
    uint64_t from = wake_event.copied_to, now = p05_stream_end;
    if (!wake_event.count || !from || from >= wake_event.stop_at ||
        now <= from || now - from > HISTORY) return;
    if (now > wake_event.stop_at) now = wake_event.stop_at;
    unsigned n = (unsigned)(now - from), pos = from % RING_SAMPLES;
    unsigned first = RING_SAMPLES - pos;
    if (first > n) first = n;
    if (wake_event.count + n > LOG_PREROLL + OWW_LOG_POST) return;
    int16_t *clip = realloc(wake_event.clip, (wake_event.count+n)*sizeof(*clip));
    if (!clip) return;
    wake_event.clip = clip;
    memcpy(clip+wake_event.count, history+pos, first*sizeof(*clip));
    memcpy(clip+wake_event.count+first, history, (n-first)*sizeof(*clip));
    wake_event.count += n;
    wake_event.copied_to = now;
}

static void oww_log_finish(void)
{
    unsigned primary = OWW_MODELS;
    enum wake_log_word words[OWW_MODELS];
    for (unsigned i = 0; i < OWW_MODELS; ++i) {
        words[i] = wake_log_local_word(oww_label(i));
        if (words[i] && wake_event.models[i].score &&
            (primary == OWW_MODELS || wake_event.models[i].score > wake_event.models[primary].score))
            primary = i;
    }
    if (wake_event.matched) primary = wake_event.matched - 1;
    if (primary != OWW_MODELS) {
        struct wake_log_candidate alternatives[OWW_MODELS];
        uint32_t result = wake_event.matched_result;
        unsigned count = 0;
        for (unsigned i = 0; i < OWW_MODELS; ++i) {
            const struct oww_log_score *model = &wake_event.models[i];
            if (!words[i] || !model->score || (i == primary && wake_event.matched)) continue;
            uint32_t miss = wake_log_scored(model->score, oww_log_thresholds[i], 1);
            miss |= model->reason << WAKE_LOG_REASON_SHIFT;
            if (i == primary) result = miss;
            else alternatives[count++] = (struct wake_log_candidate){words[i], miss};
        }
        (void)wake_log_store_candidates(words[primary], 0, result, wake_event.clip,
                                        wake_event.count * sizeof(*wake_event.clip), NULL, 0,
                                        alternatives, count);
    }
    free(wake_event.clip);
    wake_event = (struct oww_log_event){0};
}

static void oww_log_reset(const int thresholds[OWW_MODELS])
{
    oww_log_finish();
    memcpy(oww_log_thresholds, thresholds, sizeof(oww_log_thresholds));
}

static void oww_log_observe(const float scores[OWW_MODELS], unsigned enabled)
{
    uint64_t now = p05_stream_end;
    oww_log_append();
    if (wake_event.last && now - wake_event.last > OWW_LOG_GAP &&
        (!wake_event.matched || now >= wake_event.stop_at)) oww_log_finish();
    oww_log_snapshot(now);
    for (unsigned i = 0; i < OWW_MODELS; ++i) {
        if (!(enabled & (1u << i))) continue;
        unsigned threshold = (unsigned)oww_log_thresholds[i];
        unsigned floor = threshold * 10 > OWW_LOG_NEAR_POINTS ?
                         threshold * 10 - OWW_LOG_NEAR_POINTS : 5;
        if (!(scores[i] * 1000 >= floor)) continue;
        if (!wake_event.last) wake_event.clip_end = now + OWW_LOG_TAIL;
        wake_event.last = now;
        struct oww_log_score *model = &wake_event.models[i];
        unsigned score = (unsigned)(scores[i] * 1000 + .5f);
        if (!model->reason) model->reason = WAKE_LOG_BELOW_THRESHOLD;
        if (score >= threshold * 10 && model->reason == WAKE_LOG_BELOW_THRESHOLD)
            model->reason = WAKE_LOG_CONFIRMATION;
        if (score > model->score) model->score = score;
    }
}

static void oww_log_reason(unsigned model, enum wake_log_reason reason)
{
    struct oww_log_score *score = &wake_event.models[model];
    if (score->score && score->reason < (unsigned)reason) score->reason = reason;
}

static void oww_log_capture_pending(const char *label)
{
    for (unsigned i = 0; i < OWW_MODELS; ++i) {
        if (!strcmp(label, oww_label(i))) {
            oww_log_reason(i, WAKE_LOG_CAPTURE);
            break;
        }
    }
}

static void oww_log_match(const char *label, float score, unsigned samples, uint64_t end)
{
    if (!wake_log_local_word(label)) return;
    for (unsigned i = 0; i < OWW_MODELS; ++i) {
        if (strcmp(label, oww_label(i))) continue;
        if (wake_event.matched) oww_log_finish();
        wake_event.matched = i + 1;
        wake_event.last = p05_stream_end;
        wake_event.clip_end = 0;
        wake_event.matched_result = wake_log_scored((unsigned)(score * 1000 + .5f),
                                                    oww_log_thresholds[i], 0);
        break;
    }
    /* Replay the scored primary PCM at the original decision boundary.
     * A delayed capture ticket may contain newer auxiliary samples. */
    wake_event.count = 0;
    /* A delayed capture ticket is shorter than the replay window. */
    (void)samples;
    if (end > p05_stream_end || p05_stream_end - end >= LOG_PREROLL + 8 * BLOCK_SAMPLES) return;
    unsigned count = LOG_PREROLL + 8 * BLOCK_SAMPLES - (unsigned)(p05_stream_end - end);
    if (count > LOG_PREROLL) count = LOG_PREROLL;
    if (count > end) count = (unsigned)end;
    if (count >= SAMPLE_RATE / 2) {
        oww_log_copy_history(end, count);
        wake_event.copied_to = end;
        wake_event.stop_at = end + OWW_LOG_POST;
        oww_log_append();
    }
}
