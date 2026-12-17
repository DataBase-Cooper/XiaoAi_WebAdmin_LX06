/* The provider controls and the saved script values use the same action IDs. */
#ifndef LX06_MUSIC_CONTROL_SETTINGS_H
#define LX06_MUSIC_CONTROL_SETTINGS_H
#include "music-channel-rules.h"

struct lx06_music_control_setting {
    const char *key;
    const char *action;
    const char *defaults;
    const char *legacy_switch_defaults;
    const char *legacy_regex;
};

static const struct lx06_music_control_setting lx06_music_controls[] = {
    {"next_words", "next", "下一首,下一集,下一个,下一条,下一首歌,播放下一首,播放下一首歌,切到下一首,换一首,换首歌,切歌,下一个故事,换个故事,换一个故事,下一期,播放下一集,换一集,换一条,下一条视频",
     "下一首,播放下一首,换一首,换首歌,切歌,切到下一首",
     "^((播放)?下一首(歌)?|切到下一首|换一首|换首歌|切歌)$"},
    {"previous_words", "previous", "上一首,上一集,上一个,上一条,上一首歌,播放上一首,播放上一首歌,切到上一首,上一个故事,上一期,播放上一集,讲上一集,听上一集,上一条视频,上一个视频,上个视频",
     "上一首,上一首歌,播放上一首,播放上一首歌,切到上一首",
     "^((播放)?上一首(歌)?|切到上一首)$"},
    {"stop_words", "stop", "停止播放,退出播放,闭嘴,关闭音乐,关闭故事,关闭播放,停止,停止音乐,停止播放音乐,停止播放故事,停止播放视频,停止讲故事,停止视频,结束播放,结束讲故事,别放了,别播了,不听了",
     "停止播放,停止播放音乐,停止音乐,结束播放,结束音乐播放,闭嘴,音乐停止,关掉音乐,退出音乐播放,不要放音乐了,不要放了,别放了",
     "^((停止|结束)播放(音乐)?|停止音乐|闭嘴|音乐停止|关掉音乐|退出音乐播放|(不要|别)放(音乐)?了)$"},
    {"single_words", "single", "单条循环,单曲循环,单集循环,单个循环,循环这一首,循环这一集,循环这一个,循环这一条,循环当前,重复播放,开启单曲循环,打开单曲循环,这首歌单曲循环,故事循环,循环讲故事,单曲循环故事",
     "单曲循环,开启单曲循环,打开单曲循环,这首歌单曲循环",
     "^(开启|打开|这首歌)?单曲循环$"},
    {"cancel_single_words", "cancel", "取消单条循环,取消单曲循环,取消单集循环,取消单个循环,取消循环,关闭循环,退出循环,停止循环,结束循环,取消循环播放,关闭单曲循环,退出单曲循环,不要单曲循环,取消故事循环,关闭故事循环",
     "取消单曲循环,关闭单曲循环,退出单曲循环,不要单曲循环",
     "^(取消|关闭|退出|不要)单曲循环$"},
};

static inline const char *lx06_music_control_from_settings(const xz_json_doc *doc, const char *text) {
    for (size_t i = 0; i < sizeof(lx06_music_controls) / sizeof(*lx06_music_controls); ++i) {
        const struct lx06_music_control_setting *setting = &lx06_music_controls[i];
        char aliases[LX06_MUSIC_CONTROL_BYTES + 1];
        if (!doc || xz_json_get_string(doc, doc->root, setting->key, aliases, sizeof(aliases)) ||
            !strcmp(aliases, setting->legacy_switch_defaults) || !strcmp(aliases, setting->legacy_regex))
            strcpy(aliases, setting->defaults);
        if (lx06_music_switch_rules(aliases, text) == 1) return setting->action;
    }
    const char *legacy = lx06_music_control(text);
    return legacy && (!strcmp(legacy, "replay") || !strcmp(legacy, "resume")) ? legacy : NULL;
}

static inline int lx06_music_is_configurable_control(const char *text) {
    const char *result = lx06_music_control_from_settings(NULL, text);
    return result && strcmp(result, "replay") && strcmp(result, "resume");
}
#endif
