"""Offline routing checks for the network MCP shell, including month rollover."""
import json
import os
from pathlib import Path
import subprocess
import unittest
from mcp_channel_words import OFFICIAL_STREAM

TEMPLATE = Path(__file__).with_name("network-search-mcp.sh.tpl").read_text(encoding="utf-8")
GUARD = TEMPLATE[TEMPLATE.index("music_request() {"):TEMPLATE.index("@CHANNEL_MATCHER@")]
ROUTING = GUARD + TEMPLATE[TEMPLATE.index("search_kind() {"):TEMPLATE.index("query_from_args() {")]
STUBS = r"""
quote() { printf '"%s"' "$1"; }
date() {
    if [ "$1" = +%s ]; then command date -d '2026-12-31 09:05:00' +%s
    elif [ "$1" = -d ]; then command date "$@"
    else command date -d '2026-12-31 09:05:00' "$1"; fi
}
helper_path() { echo fixture; }
query_helper() { cat; }
"""



class OfficialNewsTest(unittest.TestCase):
    def reply(self, text, url='http://localhost:8888//tmp/tts/tts_demo.mp3', error=False):
        fake = r"""
TOOL=tool
tool() {
    python3 -c 'import json,sys; data=sys.stdin.read();print(json.dumps(data) if sys.argv[1]=="quote" else json.loads(data)["message"],end="")' "$1"
}
jsonfilter() {
    python3 -c 'import json,sys;print(json.load(sys.stdin)[sys.argv[1][2:]])' "$2"
}
ubus() {
    printf '%s\n' "$6" >&2
    case "$5" in
        text_to_speech) printf '%s\n' "$SYNTH";;
        player_play_url) printf '%s\n' "$PLAY";;
        *) exit 1;;
    esac
}
"""
        env = dict(os.environ,LC_ALL='C',SYNTH=json.dumps(dict(code=0,info=json.dumps(dict(path=url)))),
                   PLAY=json.dumps(dict(code=int(error))))
        return subprocess.run(['sh','-eu','-c',fake+OFFICIAL_STREAM+'\nofficial_speech "$1"','test',
            json.dumps(dict(message=text))],text=True,capture_output=True,env=env)

    def test_native_stream(self):
        for text in ['现在是下午一点。','甲'*80,'甲'*80+'乙','日期：\n1. '+'今'*77+'欢迎晚宴。\n2. “新闻”31.73万人。\n3. 最后一条。','长'*1365]:
            with self.subTest(size=len(text.encode())):
                r=self.reply(text)
                self.assertEqual(r.returncode,0,r.stderr)
                self.assertEqual(r.stdout,'[回复] '+text+'\n')
                calls=[json.loads(q) for q in r.stderr.splitlines()]
                self.assertEqual(calls[0]['text'],text)
                self.assertEqual(calls[0]['save'],0)
                self.assertEqual(len(calls),1+(len(text.encode())>240))
                if len(calls)>1:
                    self.assertEqual(calls[0]['caller'],'mediaplayer')
                    self.assertEqual(calls[1]['media'],'tts')

    def test_bad_url_and_play_error_never_repeat(self):
        for url in ['https://example.com/a','http://localhost:8888//tmp/tts/tts_a/../bad','http://localhost:8888/tmp/tts/tts_a?x=1']:
            r=self.reply('甲'*81,url)
            self.assertNotEqual(r.returncode,0)
            self.assertEqual(len(r.stderr.splitlines()),1)
        r=self.reply('甲'*81,error=True)
        self.assertNotEqual(r.returncode,0)
        self.assertEqual(len(r.stderr.splitlines()),2)
        self.assertFalse(r.stdout)

class NetworkRoutingTest(unittest.TestCase):
    def shell(self, function, query):
        return subprocess.check_output(
            ["sh", "-eu", "-c", STUBS + ROUTING + '\n' + function + ' "$1"', "test", query],
            text=True, env=dict(os.environ, TZ="CST-8", LC_ALL="C")).strip()

    def test_playback_before_search(self):
        for code, phrases in [
            (1, ["播放南拳妈妈的下雨天","小爱同学，帮我播放南拳妈妈的下雨天。","我要听下雨天",
                 "听下雪天","我想听许嵩的降温","给我放一首坏天气","来首下雨了","想听下雨天",
                 "播放天气预报","我要听明天天气","我想听明天会下雨吗","听一首天气预报",
                 "播放下雨天的新闻","我要听今天的新闻","点一首星期几","播放现在几点",
                 "来一首今天的新闻","放首最新消息","小爱同学，请给我播放北京天气预报"]),
            (0, ["听说明天下雪","明天会下雨吗","查一下下个星期二的天气","北京下雨了吗",
                 "查询北京天气预报","播报今天的天气","告诉我现在几点","今天有什么新闻",
                 "搜一下明天天气","搜索歌曲播放量最新消息"]) ]:
            for phrase in phrases:
                with self.subTest(phrase=phrase):
                    r=subprocess.run(["sh","-eu","-c",GUARD+'\nexit 0',"test","--mcp-match",phrase])
                    self.assertEqual(r.returncode,code)

    def test_playback_does_not_reach_cache_or_provider(self):
        routes=TEMPLATE[TEMPLATE.index("query_from_args() {"):]
        stub="""
OFFICIAL_NEWS=true
search_kind() { exit 90; }
search() { exit 90; }
dated_request() { exit 90; }
news_focus() { exit 90; }
"""
        for args in [["--official-command","播放天气预报"],["--mcp-tool","播放新闻"],
                     ["--mcp-tool","我要听明天天气","--cached-weather"],
                     ["--mcp-tool","天气预报","--original","播放天气预报"],
                     ["--mcp-tool","self.news.search","听一首现在几点"]]:
            with self.subTest(args=args):
                r=subprocess.run(["sh","-eu","-c",GUARD+stub+routes,"test","--configured",*args],
                                 text=True,capture_output=True)
                self.assertEqual((r.returncode,r.stdout,r.stderr),(2,"",""))

    def test_weather_day_and_city(self):
        for query, city, day in [
            ("查询北京天气预报", "北京", "today"),
            ("播报明天天气", "", "tomorrow"),
            ("明天下雨吗？", "", "tomorrow"),
            ("帮我查一下明天天气怎么样", "", "tomorrow"),
            ("遵义明天的天气", "遵义", "tomorrow"),
            ("2027年1月1日天气", "", "tomorrow"),
            ("2027年01月01日遵义天气", "遵义", "tomorrow"),
            ("遵义2027-01-01的天气", "遵义", "tomorrow"),
            ("遵义2027/1/2天气", "遵义", "day_after"),
            ("12月31号遵义气温", "遵义", "today"),
            ("遵义1月1日天气", "遵义", "tomorrow"),
        ]:
            with self.subTest(query=query):
                self.assertEqual(json.loads(self.shell("search", query)), dict(city=city, day=day))

    def test_outside_forecast_does_not_return_today(self):
        for query in ["2027年1月3日天气", "昨天天气", "大后天天气"]:
            self.assertEqual(json.loads(self.shell("search", query))["code"], 1)

    def test_clock_and_news(self):
        self.assertEqual(json.loads(self.shell("search", "现在几点啦"))["message"], "现在是09点05分。")
        for query in ["天气新闻", "博物馆营业时间", "帮我查一下今日比特币价格"]:
            self.assertEqual(self.shell("search_kind", query), "news")
        self.assertEqual(self.shell("search_kind", "明天农历几号"), "time")


if __name__ == "__main__":
    unittest.main()
