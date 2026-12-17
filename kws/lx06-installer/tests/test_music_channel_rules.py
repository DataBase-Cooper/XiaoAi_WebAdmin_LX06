"""The on-device regex parser accepts the exact presets shown in settings."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
DRIVER = r'''
#include "json.h"
#include "music-control-settings.h"
#include <assert.h>

static void match(const char *rules, const char *speech, const char *expected)
{
    char copy[1537], query[257];
    strcpy(copy, rules);
    int matched = lx06_music_channels(copy, speech, query);
    if (matched != (expected != NULL) || (expected && strcmp(query, expected))) {
        fprintf(stderr, "%s: matched=%d, got %s, expected %s\n",
                speech, matched, matched == 1 ? query : "-", expected ? expected : "-");
        assert(0);
    }
}

int main(int argc, char **argv)
{
    assert(argc == 8);
    for (int i = 0; i < 3; i++) {
        const char *preset = i == 0 ? lx06_music_default_channels : argv[i == 1 ? 1 : 7];
        char saved[1537];
        assert(strlen(preset) <= LX06_MUSIC_CHANNEL_BYTES);
        strcpy(saved, preset);
        assert(!lx06_music_channels(saved, NULL, NULL));
        match(preset, "播放南拳妈妈的下雨天", "@lx06:南拳妈妈|下雨天|");
        match(preset, "我要听南拳妈妈的下雨天", "@lx06:南拳妈妈|下雨天|");
        match(preset, "来一首许嵩的降温", "@lx06:许嵩|降温|");
        match(preset, "听孙燕姿的坏天气", "@lx06:孙燕姿|坏天气|");
        match(preset, "我要听明天会下雨吗", "@lx06:|明天会下雨吗|");
        match(preset, "播放北京天气预报", "@lx06:|北京天气预报|");
        match(preset, "我要听天气预报", "@lx06:|天气预报|");
        match(preset, "来一首今天的新闻", "@lx06:今天|新闻|");
        match(preset, "点一首天气预报", "@lx06:|天气预报|");
        match(preset, "听一首新闻", "@lx06:|新闻|");
        match(preset, "播放现在几点", "@lx06:|现在几点|");
        match(preset, "我想听星期几", "@lx06:|星期几|");
        match(preset, "听说明天下雨", NULL);
        match(preset, "播报明天的天气", NULL);
        match(preset, "查询北京天气预报", NULL);
        match(preset, "播放田馥甄的魔鬼中的天使", "@lx06:田馥甄|魔鬼中的天使|");
        match(preset, "播放刀郎的手心里的温柔", "@lx06:刀郎|手心里的温柔|");
        match(preset, "播放田馥甄的专辑My Love中的魔鬼中的天使",
              "@lx06:田馥甄|魔鬼中的天使|My Love");
        match(preset, "听孙燕姿的《我要的幸福》中的《坏天气》",
              "@lx06:孙燕姿|坏天气|我要的幸福");
    }
    for (size_t i=0; i<sizeof(lx06_music_controls)/sizeof(*lx06_music_controls); ++i)
        assert(!strcmp(argv[i+2], lx06_music_controls[i].defaults));
    char copy[1537];
    strcpy(copy, lx06_music_default_channels);
    assert(lx06_music_channels(copy, NULL, NULL) == 0);
    const char *rules = lx06_music_default_channels;
    match(rules, "播放林俊杰的江南。", "@lx06:林俊杰|江南|");
    match(rules, "播放周杰伦的最后的战役", "@lx06:周杰伦|最后的战役|");
    match(rules, "要听幸福降临", "@lx06:|幸福降临|");
    match(rules, "想听周杰伦的最后的战役！", "@lx06:周杰伦|最后的战役|");
    match(rules, "要听个笑话", NULL);
    match(lx06_music_legacy_channels, "要听幸福降临", "@lx06:|幸福降临|");
    match("^我要听(?<歌名>.+)$", "要听幸福降临", NULL);
    match(rules, "我要听歌手的我的她的歌名！", "@lx06:歌手|我的她的歌名|");
    match(rules, "播放最后的战役", "@lx06:最后|战役|");
    match("^播放(?<歌手>寂寞的乐队)的(?<歌名>.+)$",
          "播放寂寞的乐队的平凡之路", "@lx06:寂寞的乐队|平凡之路|");
    match(rules, "播放周杰伦的歌", "@lx06:周杰伦||");
    match(rules, "来首晴天", "@lx06:|晴天|");
    match(rules, "来一首嗨歌", "@lx06:|嗨歌|");
    match(rules, "播放利于睡眠的歌", "@lx06:|利于睡眠的歌|");
    match(rules, "播放周杰伦的专辑叶惠美", "@lx06:周杰伦||叶惠美");
    match(rules, "播放周杰伦的七里香专辑", "@lx06:周杰伦||七里香");
    match(rules, "播放周杰伦的最伟大的作品专辑", "@lx06:周杰伦||最伟大的作品");
    match(rules, "播放专辑我要的幸福", "@lx06:||我要的幸福");
    match(rules, "播放《我要的幸福》专辑", "@lx06:||我要的幸福");
    match(rules, "播放周杰伦的专辑《最伟大的作品》里的《错过的烟火》",
          "@lx06:周杰伦|错过的烟火|最伟大的作品");
    match(rules, "我要听周杰伦的最伟大的作品专辑里面的错过的烟火",
          "@lx06:周杰伦|错过的烟火|最伟大的作品");
    match(rules, "播放周杰伦的专辑最伟大的作品里的手心里的温柔",
          "@lx06:周杰伦|手心里的温柔|最伟大的作品");
    match(rules, "播放孙燕姿的专辑我要的幸福中的我要的幸福",
          "@lx06:孙燕姿|我要的幸福|我要的幸福");
    match(rules, "播放孙燕姿的《我要的幸福》中的《我要的幸福》",
          "@lx06:孙燕姿|我要的幸福|我要的幸福");
    match(rules, "播放我的乐队的专辑想你的夜里的过去的夏天",
          "@lx06:我的乐队|过去的夏天|想你的夜");
    match(rules, "播放我的乐队的专辑想你的夜", "@lx06:我的乐队||想你的夜");
    match(rules, "播放《我的乐队》的《想你的夜》专辑里的《过去的夏天》",
          "@lx06:我的乐队|过去的夏天|想你的夜");
    match(rules, "播放《你的大表哥曲甲》的《加了你的微信你不理我》",
          "@lx06:你的大表哥曲甲|加了你的微信你不理我|");
    match(rules, "播放《最后的战役》", "@lx06:|最后的战役|");
    match(lx06_music_legacy_channels, "播放周杰伦的专辑最伟大的作品里的错过的烟火",
          "@lx06:周杰伦|错过的烟火|最伟大的作品");
    match(rules, "播放刀郎的手心里的温柔", "@lx06:刀郎|手心里的温柔|");
    match(rules, "来首叶惠美专辑", "@lx06:||叶惠美");
    match(rules, "随机听歌", "随机听歌");
    match(rules, "播放音乐。", "@lx06:|音乐|");
    match(rules, "播放来迟", "@lx06:|来迟|");
    match(rules, "播放戴佩妮的来迟", "@lx06:戴佩妮|来迟|");
    match(rules, "播放抖音热曲", "播放抖音热曲");
    match(rules, "放首李雨婷的故事停在花开那天深情版",
          "@lx06:李雨婷|故事停在花开那天深情版|");
    match(rules, "播放歌曲李雨婷的故事停在花开那天",
          "@lx06:李雨婷|故事停在花开那天|");
    match(rules, "播放春天的故事", "@lx06:春天|故事|");
    match(rules, "播放《春天的故事》", "@lx06:|春天的故事|");
    match(rules, "放一首董文华的春天的故事", "@lx06:董文华|春天的故事|");
    match(rules, "给我讲个春天的故事", NULL);
    match(rules, "放首白雪公主的故事", "@lx06:白雪公主|故事|");
    match(rules, "听个故事", "@lx06:|个故事|");
    match(rules, "播放晴天的故事", "@lx06:晴天|故事|");
    match(rules, "播放小猪佩奇第16集", "@lx06:|小猪佩奇第16集|");
    match(rules, "播放故事晴天", "@lx06:|故事晴天|");
    match(rules, "播放下一集", NULL);
    match(rules, "听下一集", NULL);
    assert(lx06_media_choice("给我播放春天的故事。") == LX06_MEDIA_MUSIC);
    assert(lx06_media_choice("讲晴天") == LX06_MEDIA_STORY);
    assert(lx06_media_choice("小爱同学，帮我讲小猪佩奇第16集") == LX06_MEDIA_STORY);
    assert(lx06_media_choice("讲一下故宫") == LX06_MEDIA_CHAT);
    assert(lx06_media_choice("讲个笑话") == LX06_MEDIA_CHAT);
    match(rules, "听天气", "@lx06:|天气|");
    match(rules, "听孙燕姿的《我要的幸福》中的《坏天气》",
          "@lx06:孙燕姿|坏天气|我要的幸福");
    match("随便播放， ^来点(?<歌手>.+)的(?<专辑>.+)中的(?<歌名>.+)$,随机听歌",
          "来点周杰伦的叶惠美中的晴天", "@lx06:周杰伦|晴天|叶惠美");
    match("^搜(?<歌名>[^,]+)$,随机听歌", "搜夜曲", "@lx06:|夜曲|");
    match("随机听歌", "播放林俊杰的江南", NULL);
    strcpy(copy, "^搜(?<歌名>.+)(?<歌名>.+)$");
    assert(lx06_music_channels(copy, NULL, NULL) < 0);
    strcpy(copy, "^搜(?<歌名>.+)$,^播放(.+)$");
    assert(lx06_music_channels(copy, NULL, NULL) < 0);
    const char *const next[] = {
        "下一首", "下一首歌", "播放下一首", "播放下一首歌", "换一首", "换首歌", "切歌", "切到下一首",
    };
    const char *const previous[] = {"上一首", "上一首歌", "播放上一首", "播放上一首歌", "切到上一首"};
    for (size_t i = 0; i < sizeof(next) / sizeof(*next); ++i)
        assert(!strcmp(lx06_music_control_from_settings(NULL, next[i]), "next"));
    for (size_t i = 0; i < sizeof(previous) / sizeof(*previous); ++i)
        assert(!strcmp(lx06_music_control_from_settings(NULL, previous[i]), "previous"));
    assert(!strcmp(lx06_music_control_from_settings(NULL, "播放下一首歌。"), "next"));
    assert(!strcmp(lx06_music_control_from_settings(NULL, "播放上一首歌！"), "previous"));
    assert(!lx06_music_control_from_settings(NULL, "播放下一首歌专辑"));
    assert(!lx06_music_control_from_settings(NULL, "播放上一首歌给你"));
    assert(lx06_music_is_configurable_control("播放下一首歌"));
    for (size_t i = 0; i < sizeof(lx06_music_controls) / sizeof(*lx06_music_controls); ++i) {
        strcpy(copy, lx06_music_controls[i].defaults);
        assert(!lx06_music_switch_rules(copy, NULL));
    }

    const char saved[] = "{\"next_words\":\"往后放一首，接着换歌\",\"previous_words\":\"\","
        "\"single_words\":\"一直听这首\",\"cancel_single_words\":\"继续按歌单听\"}";
    xz_json_doc config;
    assert(!xz_json_parse(&config, saved, sizeof(saved)-1));
    assert(!strcmp(lx06_music_control_from_settings(&config, "往后放一首。"), "next"));
    assert(!strcmp(lx06_music_control_from_settings(&config, "接着换歌"), "next"));
    assert(!strcmp(lx06_music_control_from_settings(&config, "停止播放"), "stop"));
    assert(!strcmp(lx06_music_control_from_settings(&config, "一直听这首"), "single"));
    assert(!strcmp(lx06_music_control_from_settings(&config, "继续按歌单听"), "cancel"));
    assert(!strcmp(lx06_music_control_from_settings(&config, "再放一遍"), "replay"));
    assert(!lx06_music_control_from_settings(&config, "播放下一首"));
    assert(!lx06_music_control_from_settings(&config, "上一首"));
    assert(lx06_music_is_configurable_control("单曲循环"));

    const char legacy_defaults[] = "{\"next_words\":\"下一首,播放下一首,换一首,换首歌,切歌,切到下一首\"}";
    assert(!xz_json_parse(&config, legacy_defaults, sizeof(legacy_defaults) - 1));
    assert(!strcmp(lx06_music_control_from_settings(&config, "播放下一首歌"), "next"));

    const char custom[] = "{\"next_words\":\"^(接着|继续)放一首(歌)?$，往后放\","
                          "\"previous_words\":\"^回到上(一)?首$\"}";
    assert(!xz_json_parse(&config, custom, sizeof(custom) - 1));
    assert(!strcmp(lx06_music_control_from_settings(&config, "接着放一首歌!"), "next"));
    assert(!strcmp(lx06_music_control_from_settings(&config, "往后放"), "next"));
    assert(!strcmp(lx06_music_control_from_settings(&config, "回到上首"), "previous"));
    assert(!lx06_music_control_from_settings(&config, "播放下一首歌"));
    assert(!lx06_music_control_from_settings(&config, "回到上首的歌"));

    const char regex_modes[] = "{\"stop_words\":\"^(停止|结束)音乐$\","
        "\"single_words\":\"^把这首歌(一直)?循环$\","
        "\"cancel_single_words\":\"稍后换歌,^(退出|关闭)循环$\"}";
    assert(!xz_json_parse(&config, regex_modes, sizeof(regex_modes) - 1));
    assert(!strcmp(lx06_music_control_from_settings(&config, "结束音乐。"), "stop"));
    assert(!strcmp(lx06_music_control_from_settings(&config, "把这首歌一直循环"), "single"));
    assert(!strcmp(lx06_music_control_from_settings(&config, "关闭循环"), "cancel"));
    assert(!lx06_music_control_from_settings(&config, "先结束音乐吧"));

    strcpy(copy, "^(接着放$");
    assert(lx06_music_switch_rules(copy, NULL) < 0);
    strcpy(copy, "^接着放");
    assert(lx06_music_switch_rules(copy, NULL) < 0);
    strcpy(copy, "^上一首|下一首$");
    assert(!lx06_music_switch_rules(copy, "上一首歌"));
}
'''


class MusicChannelRules(unittest.TestCase):
    def test_shared_presets_and_custom_captures(self):
        from runpy import run_path
        with tempfile.TemporaryDirectory() as work:
            build = run_path(str(ROOT / 'runtime/model-adapter/build_combined_media.py'))['build']
            script = build(Path(work), 'V20261217-rc160').read_text(encoding='utf-8')
        fields = json.loads(script.split('# LX06-EXTENSION-BEGIN\n# ')[1].splitlines()[0])['fields']
        defaults = {field['name']:field.get('default') for field in fields}
        self.assertEqual(defaults['preflight_seconds'], '2')
        self.assertEqual(defaults['story_preflight_seconds'], '2')
        self.assertIn('\n  # LX06-NORMALIZE:', script)
        self.assertNotIn('\n# LX06-NORMALIZE:', script)
        self.assertIn("'@.values.story_preflight_seconds') || probe_seconds=2", script)
        self.assertIn("'@.values.preflight_seconds') || probe_seconds=2", script)
        self.assertEqual(script.count('[1-5]) ;; *) probe_seconds=2;; esac'), 2)
        # DATA saved by the original RC130 scripts stays on the speaker.
        saved = defaults['mcp_channel_words'].replace(
            '^(播放一首|播放|我要听|我想听|放首|来一首|来首|听) *(?<歌手>.+)的(专辑)?(?<专辑>.+)(专辑)?(里面|当中|里|中)的(?<歌名>.+)$',
            '^(播放(一首)?|(我)?(要|想)听|放首|来(一)?首|听) *(?<歌手>.+)的(专辑)?(?<专辑>.+)(专辑)?(里面|当中|里|中)的(?<歌名>.+)$').replace(
            '^(播放(歌曲|一首)?|随便(播放|放)点|我(要|想)听|(放|来)(一)?首|来点|开点|听) *(?<歌手>.+)的(?<歌名>.+)$',
            '^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|来点|开点|听) *(?<歌手>[^的]+)的(?<歌名>.+)$')
        self.assertNotEqual(saved, defaults['mcp_channel_words'])
        with tempfile.TemporaryDirectory() as folder:
            binary = Path(folder) / 'channel-test'
            json_source = ROOT / 'runtime/doubao/src'
            subprocess.run(['cc', '-x', 'c', '-std=c11', '-Wall', '-Wextra', '-Werror',
                            '-I', str(ROOT / 'runtime/common'), '-I', str(json_source),
                            '-o', binary, '-', str(json_source / 'json.c')],
                           input=DRIVER, text=True, check=True)
            controls = ('next_words', 'previous_words', 'stop_words', 'single_words', 'cancel_single_words')
            subprocess.run([binary, defaults['mcp_channel_words'], *(defaults[name] for name in controls), saved],
                           check=True, timeout=5)


if __name__ == '__main__':
    unittest.main()
