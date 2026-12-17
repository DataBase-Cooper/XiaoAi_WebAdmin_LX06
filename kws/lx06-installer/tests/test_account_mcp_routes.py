"""Verify final-ASR dispatch and duplicate plan isolation without cloud or devices."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "runtime/model-adapter"
TOOLS = {
    "home": ("mijia_mcp.sh", "HOME-MCP: 1", "关闭客厅大灯打开玻璃门"),
    "news": ("news_mcp.sh", "MCP-TOOL: self.news.search", "今天的天气怎么样"),
    "music": ("online_music_mcp.sh", "MUSIC-MCP: 1", "播放田馥甄的魔鬼中的天使"),
    "story": ("kids_story_mcp.sh", "MCP-TOOL: self.story.playback", "讲一个小兔子的故事"),
    "task": ("mcp_task_watch.sh", "MCP-TOOL: self.task.run", "运行后台测试"),
}
HELPER = r'''#!/usr/bin/env python3
import json, sys,re
from pathlib import Path
if sys.argv[1]=="quote":
    print(json.dumps(sys.stdin.read(),ensure_ascii=False))
elif sys.argv[1]=="clip":
    print(sys.stdin.read(),end="")
else:
    try:
        v=json.loads(Path(sys.argv[2]).read_text()) if sys.argv[1]=="-i" else json.load(sys.stdin)
        for key,idx in re.findall(r"\.([a-zA-Z_]+)|\[(-?\d+)\]",sys.argv[-1]):
            v=v[key] if key else v[int(idx)]
        print(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False))
    except (ValueError,KeyError,IndexError,TypeError,FileNotFoundError):
        sys.exit(1)
'''


class AccountRouteTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = root = Path(temp.name)
        (root/"jsonfilter").write_text(HELPER)
        (root/"jsonfilter").chmod(0o700)
        for kind, (name, header, query) in TOOLS.items():
            (root/name).write_text(f"""#!/bin/sh
# LX06-{header}
# LX06-MCP-CHANNEL-WORDS: 1
if [ "$1" = --mcp-match ]; then [ "$2" = '{query}' ]; exit; fi
echo {kind} >>calls
cat result
""")
        code = "\n".join((ROOT/p).read_text() for p in ["account-mcp.sh", "account-route.sh"])
        for path in ["/data/lx06/apps", "/data/lx06/script-settings", "/tmp/lx06-keeper-logs"]:
            code = code.replace(path, str(root))
        (root/"run").write_text('set -eu\nTOOL="$PWD/jsonfilter"\nWORK=$PWD\n'+code+'''
if account_mcp_try_handle; then exit 0; fi
echo cloud >>calls
account_run_plan "$ACCOUNT_ORIGINAL" || :
''')

    def dispatch(self, tool, mode, *, text=None, enabled=True, role="user", failure=False, plan=None):
        root = self.work
        name, _, query = TOOLS[tool]
        (root/"calls").write_text("")
        (root/"result").write_text(json.dumps(dict(code=int(failure), message="诊断详情",
            speech_message="玻璃门未完成。" if failure else "已受理。"), ensure_ascii=False))
        (root/"request").write_text(json.dumps({"input":[dict(role=role,content=text or query)]}))
        (root/(name+".json")).write_text(json.dumps(dict(mcp_route=mode)))
        calls = [dict(tool=kind,kind="weather") for kind in (plan or [tool]*3)]
        (root/"plan").write_text(json.dumps(dict(calls=calls)))
        enabled_names = [v[0] for v in TOOLS.values()] if enabled else []
        env = dict(os.environ, MODEL_MCP_SCRIPTS=json.dumps(enabled_names), PATH=f"{root}:{os.environ['PATH']}")
        out = subprocess.check_output(["sh","run"],cwd=root,env=env,text=True)
        return (root/"calls").read_text().splitlines(), [json.loads(i) for i in out.splitlines()]

    def test_switch_and_repeated_tool(self):
        for tool in TOOLS:
            for route in ["local","ai"]:
                with self.subTest(tool=tool, route=route):
                    calls, chunks = self.dispatch(tool,route)
                    self.assertEqual(calls, (["cloud"] if route=="ai" else [])+[tool])
                    self.assertEqual(chunks, [{"delta":"已受理。"},{"done":True}])

    def test_platform_query_overrides_keywords(self):
        story = self.work/TOOLS["story"][0]
        story.write_text(story.read_text().replace("echo story", '# LX06-MEDIA-SEARCH: 1\necho "$2" >args\necho story'))
        for mode in ("local", "ai"):
            for text in ("嗯，帮我抖音搜索闪电新闻", "B站 搜索闹钟提醒", "哔哩哔哩搜索关闭客厅灯",
                         "抖音播放闪电新闻", "哔哩哔哩播放天气预报", "B站播放闹钟提醒", "视频搜索闹钟提醒"):
                with self.subTest(mode=mode, text=text):
                    calls, _ = self.dispatch("story", mode, text=text, plan=["home","news","story"])
                    self.assertEqual(calls, (["cloud"] if mode=="ai" else [])+["story"])
                    self.assertEqual(json.loads((self.work/"args").read_text())["query"], text)

    def test_play_and_tell_use_the_original_verb(self):
        # Simulate an old or custom story matcher claiming every title.
        story = self.work/TOOLS["story"][0]
        story.write_text(story.read_text().replace('then [ "$2"', 'then exit 0; [ "$2"'))
        for mode in ["local", "ai"]:
            for kind in ["story", "music"]:
                (self.work/(TOOLS[kind][0]+".json")).write_text(json.dumps(dict(mcp_route=mode)))
            for phrase,expected in [("播放春天的故事", "music"), ("请给我播放晴天", "music"),
                                    ("我要听小猪佩奇第16集", "music"), ("讲春天的故事", "story"),
                                    ("给我讲晴天", "story"), ("讲小猪佩奇第16集", "story"),
                                    ("讲一下故宫", None), ("讲个笑话", None)]:
                with self.subTest(mode=mode, phrase=phrase):
                    target = expected or "music"
                    other = "music" if target == "story" else "story"
                    calls, _ = self.dispatch(target, mode, text=phrase, plan=[other, target, target])
                    wanted = ["cloud"] if mode == "ai" or not expected else []
                    if expected:
                        wanted.append(expected)
                    self.assertEqual(calls, wanted)

    def test_missing_authorization_and_failure(self):
        for mode in ["local","ai"]:
            self.assertEqual(self.dispatch("home",mode,enabled=False), (["cloud"],[]))
            self.assertEqual(self.dispatch("home",mode,role="assistant"), (["cloud"],[]))
            self.assertEqual(self.dispatch("home",mode,text="不要打开玻璃门"), (["cloud"],[]))
            _, chunks = self.dispatch("home",mode,failure=True)
            self.assertEqual(chunks,[{"delta":"玻璃门未完成。"},{"done":True}])
