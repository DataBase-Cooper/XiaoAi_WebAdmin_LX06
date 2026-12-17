/* Shared by both ASR entry points and the settings validator. */
#ifndef LX06_MUSIC_CHANNEL_RULES_H
#define LX06_MUSIC_CHANNEL_RULES_H
#include <regex.h>
#include <stdio.h>
#include <string.h>
#include "music-command.h"
#include "music-weather.h"

#define LX06_MUSIC_CONTROL_BYTES 256
#define LX06_MUSIC_CHANNEL_BYTES 1536
#define LX06_MUSIC_CHANNEL_COUNT 32
#define LX06_MUSIC_LEGACY_PREFIX \
    "^(播放歌曲|播放一首|随便播放点|随便放点|播放|我要听|我想听|放一首|放首|来一首|来首|来点|开点|听) *"
#define LX06_MUSIC_PLAY_PREFIX \
    "^(播放(歌曲|一首)?|随便(播放|放)点|我(要|想)听|(放|来)(一)?首|来点|开点|听) *"
#define LX06_MUSIC_ARTIST_SONG "(?<歌手>.+)的(?<歌名>.+)$"
#define LX06_MUSIC_ARTIST_ALBUM "(?<歌手>.+)的(?<专辑>.+)专辑$"
#define LX06_MUSIC_ARTIST_ALBUM_PREFIX "(?<歌手>.+)的专辑(?<专辑>.+)$"
#define LX06_MUSIC_ALBUM_SONG_RULE \
    "^(播放一首|播放|我要听|我想听|放首|来一首|来首|听) *(?<歌手>.+)的(专辑)?(?<专辑>.+)(专辑)?(里面|当中|里|中)的(?<歌名>.+)$"
/* Older scripts saved this equivalent preset in DATA. A song title
 * containing 里的 or 中的 alone is not an explicit album request. */
static inline int lx06_music_album_rule(const char *rule) {
    return !strcmp(rule, LX06_MUSIC_ALBUM_SONG_RULE) ||
           !strcmp(rule, "^(播放(一首)?|(我)?(要|想)听|放首|来(一)?首|听) *(?<歌手>.+)的(专辑)?(?<专辑>.+)(专辑)?(里面|当中|里|中)的(?<歌名>.+)$");
}
#define LX06_MUSIC_QUOTED_ALBUM_RULE "^(播放|我要听|我想听|放首|来首|听) *《(?<专辑>.+)》专辑$"
#define LX06_MUSIC_RANDOM_CHANNELS \
    "随便播放," \
    "随便听听," \
    "随便听," \
    "随机听歌," \
    "随便放首歌," \
    "随便放歌," \
    "抖音热曲," \
    "播放抖音热曲," \
    "抖音热歌," \
    "抖音热门歌曲,"
#define LX06_MUSIC_STANDARD_CHANNELS(prefix) \
    prefix "(?<歌名>.*(睡眠|助眠|嗨歌|主题曲|插曲|热歌|榜单|排行).*)$," \
    prefix LX06_MUSIC_ARTIST_ALBUM_PREFIX "," \
    prefix LX06_MUSIC_ARTIST_ALBUM "," \
    prefix "专辑(?<专辑>.+)$," \
    "^(播放|我要听|我想听|放一首|放首|来一首|来首|听) *(?<专辑>.+)专辑$," \
    prefix "(?<歌手>.+)的(歌|歌曲|热门歌曲|代表作)$," \
    prefix LX06_MUSIC_ARTIST_SONG "," \
    prefix "(?<歌名>.+)$"
static const char lx06_music_default_channels[] =
    LX06_MUSIC_RANDOM_CHANNELS LX06_MUSIC_ALBUM_SONG_RULE "," LX06_MUSIC_QUOTED_ALBUM_RULE ","
    LX06_MUSIC_STANDARD_CHANNELS(LX06_MUSIC_PLAY_PREFIX);
static const char lx06_music_legacy_channels[] =
    LX06_MUSIC_RANDOM_CHANNELS LX06_MUSIC_STANDARD_CHANNELS(LX06_MUSIC_LEGACY_PREFIX);
_Static_assert(sizeof(lx06_music_default_channels) <= LX06_MUSIC_CHANNEL_BYTES + 1,
               "music channel defaults exceed the settings field");

static inline int lx06_music_album_spans(const char *text, const char *start,
                                         regmatch_t *album, regmatch_t *song) {
    static const char marker[] = "专辑";
    static const char *const joins[] = {"里面的", "当中的", "里的", "中的"};
    size_t marker_len = sizeof(marker) - 1;
    int explicit_prefix = !strncmp(start, marker, marker_len);
    if (explicit_prefix) start += marker_len;
    const char *scan = start, *album_end = NULL, *song_start = NULL;
    int quoted = !strncmp(scan, "《", 3);
    if (quoted) {
        scan = strstr(scan + 3, "》");
        if (!scan) return 0;
        scan += 3;
    }
    for (const char *p = scan; *p; ++p) {
        int explicit_suffix = !strncmp(p, marker, marker_len);
        if (!explicit_prefix && !explicit_suffix && !quoted) continue;
        const char *join = p + (explicit_suffix ? marker_len : 0);
        for (unsigned i = 0; i < sizeof(joins)/sizeof(*joins); ++i) {
            size_t n = strlen(joins[i]);
            if (!strncmp(join, joins[i], n)) {
                album_end = p;
                song_start = join + n;
                break;
            }
        }
        if (song_start) break;
        if (quoted) return 0;
    }
    if (!song_start || !*song_start || album_end <= start) return 0;
    album->rm_so = (regoff_t)(start - text);
    album->rm_eo = (regoff_t)(album_end - text);
    song->rm_so = (regoff_t)(song_start - text);
    return 1;
}

static inline int lx06_music_rule(const char *rule, const char *text, char query[257]) {
    /* Negated UTF-8 character classes in the saved preset reject individual
     * bytes under the firmware's C locale, including the first byte of 田. */
    static const char saved_artist[] = "^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|来点|开点|听) *(?<歌手>[^的]+)的(?<歌名>.+)$";
    static const char artist_utf8[] = "^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|来点|开点|听) *(?<歌手>.+)的(?<歌名>.+)$";
    int saved = !strcmp(rule, saved_artist);
    if (saved) rule = artist_utf8;
    enum { FIELDS = 3, GROUP_LIMIT = 16 };
    const char *names[FIELDS] = {"歌手", "歌名", "专辑"};
    unsigned position[FIELDS] = {0}, groups = 0;
    char pattern[320], captures[FIELDS][257] = {{0}};
    size_t n = strlen(rule);
    if (!n || n >= 256) return -1;
    if (rule[0] != '^') {
        if (strstr(rule, "(?<")) return -1;
        if (!text) return 0;
        if (strcmp(text, rule)) return 0;
        memcpy(query, rule, n + 1);
        return 1;
    }
    if (rule[n - 1] != '$') return -1;
    char *out = pattern;
    int bracket = 0;
    for (const char *p = rule; *p; ++p) {
        /* POSIX ERE under C locale treats multi-byte UTF-8 "一?" as optional
         * trailing byte only; normalize to "(一)?" while preserving group indices. */
        if (!bracket && !strncmp(p, "一?", 4)) {
            if (++groups > GROUP_LIMIT) return -1;
            if ((size_t)(out - pattern) + 6 >= sizeof(pattern)) return -1;
            memcpy(out, "(一)?", 6);
            out += 6;
            p += 3;
            continue;
        }
        if ((size_t)(out - pattern) + 1 >= sizeof(pattern)) return -1;
        *out++ = *p;
        if (*p == '{' || *p == '}') return -1;
        if (*p == '\\' && p[1]) {
            if (p[1] >= '0' && p[1] <= '9') return -1;
            if ((size_t)(out - pattern) + 1 >= sizeof(pattern)) return -1;
            *out++ = *++p;
            continue;
        }
        if (*p == '[') { bracket = 1; continue; }
        if (*p == ']') { bracket = 0; continue; }
        if (bracket || *p != '(') continue;
        if (++groups > GROUP_LIMIT) return -1;
        if (!strncmp(p, "(?:", 3)) { p += 2; continue; }
        if (strncmp(p, "(?<", 3)) continue;
        const char *close = strchr(p + 3, '>');
        if (!close) return -1;
        size_t length = (size_t)(close - (p + 3));
        unsigned k = 0;
        while (k < FIELDS && (strlen(names[k]) != length || memcmp(p + 3, names[k], length))) ++k;
        if (k == FIELDS || position[k]) return -1;
        position[k] = groups;
        p = close;
    }
    *out = '\0';
    if (!position[0] && !position[1] && !position[2]) return -1;
    regex_t regex;
    if (regcomp(&regex, pattern, REG_EXTENDED)) return -1;
    if (!text) { regfree(&regex); return 0; }
    regmatch_t spans[GROUP_LIMIT + 1];
    int result = regexec(&regex, text, GROUP_LIMIT + 1, spans, 0);
    regfree(&regex);
    if (result || spans[0].rm_so != 0 || (size_t)spans[0].rm_eo != strlen(text)) return 0;
    int album_song = lx06_music_album_rule(rule);
    int album_prefix = !strcmp(rule, LX06_MUSIC_PLAY_PREFIX LX06_MUSIC_ARTIST_ALBUM_PREFIX) ||
                       !strcmp(rule, LX06_MUSIC_LEGACY_PREFIX LX06_MUSIC_ARTIST_ALBUM_PREFIX);
    if (saved || album_song || album_prefix || !strcmp(rule, LX06_MUSIC_PLAY_PREFIX LX06_MUSIC_ARTIST_SONG) ||
        !strcmp(rule, LX06_MUSIC_LEGACY_PREFIX LX06_MUSIC_ARTIST_SONG) ||
        !strcmp(rule, LX06_MUSIC_PLAY_PREFIX LX06_MUSIC_ARTIST_ALBUM) ||
        !strcmp(rule, LX06_MUSIC_LEGACY_PREFIX LX06_MUSIC_ARTIST_ALBUM)) {
        /* Keep every possessive after the artist in the built-in rules. */
        regmatch_t *artist = &spans[position[0]];
        regmatch_t *title = &spans[position[position[2] ? 2 : 1]];
        const char *start = text + artist->rm_so;
        const char *separator = strstr(start, "的");
        const char *explicit_album = strstr(start, "的专辑");
        if (!strncmp(start, "《", 3)) {
            const char *close = strstr(start + 3, "》");
            separator = close ? close + 3 : NULL;
            if (!separator || strncmp(separator, "的", strlen("的"))) return 0;
            explicit_album = !strncmp(separator, "的专辑", strlen("的专辑")) ? separator : NULL;
        }
        if (!separator || separator == start) return 0;
        if (album_song) {
            if (explicit_album && lx06_music_album_spans(text, explicit_album + strlen("的"),
                                                        title, &spans[position[1]])) {
                separator = explicit_album;
            } else if (!lx06_music_album_spans(text, separator + strlen("的"),
                                              title, &spans[position[1]])) return 0;
            artist->rm_eo = (regoff_t)(separator - text);
        } else if (album_prefix) {
            if (!explicit_album) return 0;
            artist->rm_eo = (regoff_t)(explicit_album - text);
            title->rm_so = artist->rm_eo + (regoff_t)strlen("的专辑");
        } else {
            artist->rm_eo = (regoff_t)(separator - text);
            title->rm_so = artist->rm_eo + (regoff_t)strlen("的");
        }
    }
    for (unsigned k = 0; k < FIELDS; ++k) {
        if (!position[k]) continue;
        regmatch_t span = spans[position[k]];
        if (span.rm_so < 0) continue;
        if (span.rm_so >= span.rm_eo) return 0;
        while (span.rm_so < span.rm_eo && text[span.rm_so] == ' ') ++span.rm_so;
        while (span.rm_eo > span.rm_so && text[span.rm_eo-1] == ' ') --span.rm_eo;
        const regoff_t book = (regoff_t)strlen("《");
        if (span.rm_eo - span.rm_so > 2 * book &&
            !memcmp(text + span.rm_so, "《", (size_t)book) &&
            !memcmp(text + span.rm_eo - book, "》", (size_t)book)) {
            span.rm_so += book;
            span.rm_eo -= book;
        }
        if (span.rm_so == span.rm_eo) continue;
        if (((unsigned char)text[span.rm_so] & 0xc0) == 0x80 ||
            ((unsigned char)text[span.rm_eo] & 0xc0) == 0x80) return 0;
        size_t length = (size_t)(span.rm_eo - span.rm_so);
        memcpy(captures[k], text + span.rm_so, length);
        if (strpbrk(captures[k], "|\r\n\t")) return 0;
    }
    if (!captures[0][0] && !captures[1][0] && !captures[2][0]) return 0;
    int length = snprintf(query, 257, "@lx06:%s|%s|%s", captures[0], captures[1], captures[2]);
    if (length < 0 || length >= 257) query[0] = '\0';
    return length > 0 && length < 257;
}

/* Only unescaped separators outside a bracket expression split a rule. */
static inline char *lx06_music_next_rule(char **cursor) {
    char *rule = *cursor;
    char *p = rule;
    size_t separator = 0;
    int bracket = 0;
    while (*p) {
        if (*p == '\\' && p[1]) { p += 2; continue; }
        if (*p == '[') bracket = 1;
        if (*p == ']') bracket = 0;
        if (*p == '\r' || *p == '\n' || (!bracket && (*p == ',' || !strncmp(p, "，", 3)))) {
            separator = (unsigned char)*p >= 128 ? 3 : 1;
            break;
        }
        ++p;
    }
    *p = 0;
    *cursor = p + separator;
    while (*rule == ' ' || *rule == '\t') ++rule;
    p = rule + strlen(rule);
    while (p > rule && (p[-1] == ' ' || p[-1] == '\t')) *--p = 0;
    return rule;
}

/* Switch settings accept whole-utterance POSIX EREs and saved literal aliases.
 * Pass NULL speech to validate all entries before saving. */
static inline int lx06_music_switch_rules(char *rules, const char *speech) {
    char input[LX06_MUSIC_CONTROL_BYTES + 1];
    size_t length = 0;
    if (strlen(rules) > LX06_MUSIC_CONTROL_BYTES) return -1;
    if (speech) {
        length = strlen(speech);
        if (!length || length >= sizeof(input) || strpbrk(speech, "\r\n\t")) return 0;
        length = lx06_music_command_end(speech, length);
        if (!length) return 0;
        memcpy(input, speech, length);
        input[length] = 0;
    }

    unsigned count = 0;
    while (*rules) {
        const char *entry = lx06_music_next_rule(&rules);
        if (!*entry) continue;
        if (++count > LX06_MUSIC_CHANNEL_COUNT) return -1;
        if (*entry != '^') {
            if (speech && lx06_music_exact(speech, entry)) return 1;
            continue;
        }
        if (entry[strlen(entry) - 1] != '$') return -1;
        /* Bound regex compilation on the speaker, as for song search rules. */
        for (const char *p = entry; *p; ++p) {
            if (*p == '{' || *p == '}') return -1;
            if (*p == '\\' && p[1]) {
                ++p;
                if (*p >= '0' && *p <= '9') return -1;
            }
        }
        regex_t regex;
        if (regcomp(&regex, entry, REG_EXTENDED)) return -1;
        regmatch_t span;
        int matched = speech && !regexec(&regex, input, 1, &span, 0) &&
                      span.rm_so == 0 && (size_t)span.rm_eo == length;
        regfree(&regex);
        if (matched) return 1;
    }
    return 0;
}

/* Use the original verb before a tool strips the title or rewrites the query.
 * The two exact episode controls predate the separate start commands. */
enum lx06_media_kind { LX06_MEDIA_UNSPECIFIED, LX06_MEDIA_MUSIC, LX06_MEDIA_STORY, LX06_MEDIA_CHAT };

static inline enum lx06_media_kind lx06_media_choice(const char *speech) {
    if (!speech || !*speech) return LX06_MEDIA_UNSPECIFIED;
    const char *text = lx06_media_command(speech);
    if (lx06_music_exact(text, "播放下一集") || lx06_music_exact(text, "听下一集"))
        return LX06_MEDIA_STORY;
    if (!strncmp(text, "听说", strlen("听说"))) return LX06_MEDIA_CHAT;
    if (lx06_music_request(text) || lx06_music_exact(text, "播放") || !strncmp(text, "放个", strlen("放个")) ||
        !strncmp(text, "放故事", strlen("放故事"))) return LX06_MEDIA_MUSIC;
    static const char *const chat[] = {"讲一下", "讲一讲", "讲讲", "讲解", "讲个笑话", "讲一个笑话", "讲笑话", NULL};
    for (unsigned i = 0; chat[i]; ++i)
        if (!strncmp(text, chat[i], strlen(chat[i]))) return LX06_MEDIA_CHAT;
    static const char *const story[] = {"讲", "随机讲", "随便讲",
        "给宝宝讲", "给孩子讲", "给小朋友讲", NULL};
    for (unsigned i = 0; story[i]; ++i)
        if (!strncmp(text, story[i], strlen(story[i]))) return LX06_MEDIA_STORY;
    if (!strncmp(text, "说", strlen("说")) || !strncmp(text, "来个", strlen("来个")) ||
        !strncmp(text, "来一个", strlen("来一个"))) {
        size_t n = lx06_music_command_end(text, strlen(text));
        if (n >= strlen("故事") && !memcmp(text + n - strlen("故事"), "故事", strlen("故事")))
            return LX06_MEDIA_STORY;
    }
    return LX06_MEDIA_UNSPECIFIED;
}

static inline int lx06_media_allows(const char *speech, enum lx06_media_kind target) {
    enum lx06_media_kind choice = lx06_media_choice(speech);
    return choice == LX06_MEDIA_UNSPECIFIED || choice == target;
}

/* A NULL utterance validates every entry on save. A match returns the query
 * as a single argv item and keeps text for acknowledgments at the caller. */
static inline int lx06_music_channels(char *rules, const char *speech, char query[257]) {
    char input[257];
    if (speech) {
        const char *const endings[] = {"。", "！", "？", ".", "!", "?"};
        size_t n = strlen(speech);
        if (!n || n >= sizeof(input) || strpbrk(speech, "\r\n\t")) return 0;
        /* Stock ASR can drop the initial subject. Repair it for the built-in
         * presets only, before applying the configured whole-utterance rules. */
        static const char subject[] = "我";
        size_t prefix = 0;
        if (n <= sizeof(input) - sizeof(subject) &&
            (!strncmp(speech, "要听", sizeof("要听") - 1) ||
             !strncmp(speech, "想听", sizeof("想听") - 1)) &&
            !strcmp(rules, lx06_music_default_channels)) {
            prefix = sizeof(subject) - 1;
            memcpy(input, subject, prefix);
        }
        memcpy(input + prefix, speech, n + 1);
        n += prefix;
        for (unsigned i = 0; i < sizeof(endings) / sizeof(*endings); ++i) {
            size_t tail = strlen(endings[i]);
            if (n >= tail && !strcmp(input + n - tail, endings[i])) {
                input[n - tail] = 0;
                break;
            }
        }
        if (strstr(input, "然后") || strstr(input, "同时") ||
            !lx06_media_allows(input, LX06_MEDIA_MUSIC) || strstr(input, "有声书") || strstr(input, "视频") ||
            strstr(input, "笑话") || !strncmp(input,"听说",strlen("听说"))) return 0;
        /* Saved stock channel expressions predate these song classifiers.
         * Normalize only stock sets. Do not broaden a custom regex. */
        if (strstr(rules, LX06_MUSIC_ALBUM_SONG_RULE) ||
            strstr(rules, "^(播放(一首)?|(我)?(要|想)听|放首|来(一)?首|听) *(?<歌手>")) {
            static const char *const aliases[] = {"点一首","点首","听一首","听首","播一首","播首",
                "放一下","放一曲","来一曲","我要听一首","我想听一首","要听一首","想听一首",NULL};
            for (unsigned i=0; aliases[i]; ++i) {
                size_t len=strlen(aliases[i]);
                if (strncmp(input,aliases[i],len) || !input[len]) continue;
                memmove(input+strlen("放首"),input+len,strlen(input+len)+1);
                memcpy(input,"放首",strlen("放首"));
                break;
            }
        }
    }
    if (speech && !strcmp(rules, lx06_music_legacy_channels)) {
        char updated[sizeof(lx06_music_default_channels)];
        memcpy(updated, lx06_music_default_channels, sizeof(updated));
        return lx06_music_channels(updated, speech, query);
    }
    unsigned count = 0;
    while (*rules) {
        char *entry = lx06_music_next_rule(&rules);
        if (!*entry) continue;
        if (++count > LX06_MUSIC_CHANNEL_COUNT) return -1;
        int result = lx06_music_rule(entry, speech ? input : NULL, query);
        if (result) return result;
    }
    return 0;
}
#endif
