"""Exercise the Mi Home script with private fixture devices. No real ubus calls."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ADAPTER = Path(__file__).resolve().parents[1] / "runtime/model-adapter"
FIXTURE = r'''#!/usr/bin/env python3
import json, os, re, sys
from pathlib import Path

cwd = Path.cwd()
kind = Path(sys.argv[0]).name
if kind == "jsonfilter":
    value = json.loads(Path(sys.argv[2]).read_text()) if sys.argv[1] == "-i" else json.load(sys.stdin)
    if sys.argv[-1] == "@.alarm[*].id":
        for entry in value["alarm"]:
            print(entry["id"])
        sys.exit(0)
    try:
        for item in re.findall(r"\.([A-Za-z_]+)|\[(\d+)\]", sys.argv[-1]):
            value = value[item[0]] if item[0] else value[int(item[1])]
    except (KeyError, IndexError, TypeError):
        sys.exit(1)
    print(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False))
elif kind == "settings":
    p = Path("settings.json")
    if sys.argv[1] == "save":
        p.write_text(sys.stdin.read())
    else:
        print(p.read_text() if p.exists() else '{"values":{"custom_devices":"[]"}}')
elif kind == "mijia-source":
    if sys.argv[1] == "catalog":
        print(Path("fixture.tsv").read_text(), end="")
    else:
        with Path("calls").open("a") as f:
            f.write(json.dumps(sys.argv[2:], ensure_ascii=False) + "\n")
        if sys.argv[3] == "书房暖气片":
            print('{"code":1,"status":"offline","message":"书房暖气片当前离线，未执行操作。"}')
        elif sys.argv[2] == "query_temperature":
            print('{"code":0,"status":"confirmed","value":24.5,"unit":"°C","message":"客厅室温 24.5 摄氏度。"}')
        elif sys.argv[2] == "query_status" and sys.argv[3] == "客厅空调":
            print('{"code":0,"status":"confirmed","message":"客厅空调当前制冷，设定温度 26 摄氏度。"}')
        elif sys.argv[2] == "query_status" and sys.argv[3] == "客厅窗帘":
            print('{"code":0,"status":"confirmed","message":"客厅窗帘：已关闭。"}')
        else:
            print('{"code":0,"status":"confirmed","message":"设备已确认。"}')
elif kind == "jshn-render":
    root = {}; stack = [root]
    for line in sys.stdin:
        op, key, value = line.rstrip("\n").split("\t", 2)
        if op == "close":
            stack.pop()
            continue
        value = {"object":{}, "array":[], "int":0}.get(op, value)
        if op in ("int", "boolean"):
            value = int(line.split("\t", 2)[2])
            if op == "boolean":
                value = bool(value)
        parent = stack[-1]
        if isinstance(parent, list):
            parent.append(value)
        else:
            parent[key] = value
        if op in ("object", "array"):
            stack.append(value)
    print(json.dumps(root, ensure_ascii=False))
elif kind == "ubus-fake":
    if "alarm_query" in sys.argv:
        print(json.dumps({"info": json.dumps({"alarm": [{"id": Path("alarm-id").read_text()}]})}))
        sys.exit(0)
    if "mediaplayer" in sys.argv:
        volume = Path("volume")
        if "player_get_context" in sys.argv:
            level = int(volume.read_text()) if volume.exists() else 39
            context = Path("volume-context")
            info = json.loads(context.read_text()) if context.exists() else {"origin_volume": level}
            print(json.dumps({"code": 0, "info": json.dumps(info)}))
        else:
            assert "player_set_volume" in sys.argv
            request = json.loads(sys.argv[-1])
            level = request["volume"]
            assert request == {"volume": level, "media": "common", "beep": 0, "tts_silence": True}
            if not Path("hold-volume").exists():
                volume.write_text(str(level))
            print('{"code":0}')
        sys.exit(0)
    request = json.loads(sys.argv[-1]); assert all(request[key] == 0 for key in ("tts", "tts_play", "tts_save"))
    with Path("native-calls").open("a") as f:
        f.write(request["nlp_text"] + "\n")
    completed = 1001 if Path("reject-native").exists() or "不存在" in request["nlp_text"] else 0
    info = {"dialog_id": "matching-dialog"}
    if Path("native-dialog").exists():
        info["dialog_id"] = Path("native-dialog").read_text()
    if Path("native-answer").exists():
        info["nlp_result"] = {"text": Path("native-answer").read_text()}
    model = Path("native-devices.json")
    if model.exists() and completed == 0:
        devices = json.loads(model.read_text())
        phrase = request["nlp_text"]
        for name, device in devices.items():
            if phrase == "打开" + name:
                device["power"] = True
            elif phrase == "关闭" + name:
                device["power"] = False
            elif phrase.startswith("把" + name + "切换到") and phrase.endswith("模式"):
                mode = phrase.removeprefix("把" + name + "切换到").removesuffix("模式")
                device["pending_mode"] = mode
                if not device.get("mode_reads_before_change", 0):
                    device["mode"] = mode
            elif phrase == name + "的运行模式是什么":
                missed = device.get("mode_reads_before_change", 0)
                if missed > 0:
                    device["mode_reads_before_change"] = missed - 1
                elif "pending_mode" in device:
                    device["mode"] = device["pending_mode"]
                info["nlp_result"] = {"text": name + "当前是" + device["mode"] + "模式。"}
            elif phrase.startswith("把" + name + "的温度设为"):
                device["temperature"] = float(phrase.removeprefix("把" + name + "的温度设为").removesuffix("度"))
            elif phrase in (name + "现在是什么状态", name + "是开着还是关着的"):
                delay = device.get("stale_power_reads", 0)
                if delay > 0:
                    device["stale_power_reads"] = delay - 1
                info["nlp_result"] = {"text": name + ("开着呢。" if device["power"] and not delay else "关着呢。")}
        model.write_text(json.dumps(devices, ensure_ascii=False))
    if Path("native-instructions").exists():
        with Path("instructions.log").open("w" if Path("reset-instructions").exists() else "a") as log:
            log.write(Path("native-instructions").read_text())
    print(json.dumps({"code": completed, "info": json.dumps(info)}))
'''

JSHN = r'''
json_init() { events=$(mktemp); }
json_event() { printf '%s\t%s\t%s\n' "$1" "$2" "$3" >> "$events"; }
json_add_string() { json_event string "$1" "$2"; }
json_add_int() { json_event int "$1" "$2"; }
json_add_boolean() { json_event boolean "$1" "$2"; }
json_add_object() { json_event object "$1" ''; }
json_add_array() { json_event array "$1" ''; }
json_close_object() { json_event close '' ''; }
json_close_array() { json_event close '' ''; }
json_dump() { jshn-render < "$events"; rm -f "$events"; }
'''

CATALOG = """LX06-HOME-1
客厅空调\ton,off,mode,temperature,query_temperature,query_status\t16\t30
主卧空调\ton,off,mode,fresh_air_on,fresh_air_off\t-\t-
浴室热水器\ttemperature\t35\t65
餐厅饮水机\ttemperature\t40\t100
阳台晾衣架\traise,lower,stop\t-\t-
客厅窗帘\ton,off,query_status\t-\t-
客厅\tquery_temperature\t-\t-
投影模式\tscene\t-\t-
书房暖气片\ton,off,temperature,query_status\t7\t32\toffline
地暖\ton,off,temperature,query_target_temperature\t5\t35.5\tonline
"""


@unittest.skipUnless(os.name == "posix", "requires shell and local process fixtures")
class MiHomeTest(unittest.TestCase):
    script_source = ADAPTER / "experiments/mijia-home-inventory/mijia_mcp.sh"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = root = Path(temp.name)
        (root / "apps").mkdir()
        (root / "jshn.sh").write_text(JSHN)
        for name in ("mijia-source", "settings", "jsonfilter", "jshn-render", "ubus-fake"):
            executable = root / name
            executable.write_text(FIXTURE)
            executable.chmod(0o700)
        (root / "fixture.tsv").write_text(CATALOG)
        self.script = root / "apps/mijia_mcp.sh"
        replacements = {
            "/data/lx06/apps": str(root / "apps"),
            "/usr/lib/lx06/script-settings": str(root / "settings"),
            "/usr/lib/lx06/mijia-home-source": str(root / "mijia-source"),
            "/tmp/lx06-native-query": str(root / "capture-dir"),
            "/tmp/lx06-mijia-home": str(root / "cache"),
            "/tmp/lx06-mijia-runtime": str(root / "runtime"),
            "/data/lx06/mijia-runtime.sqfs": str(root / "runtime.sqfs"),
            "/usr/share/libubox/jshn.sh": str(root / "jshn.sh"),
            "/bin/ubus": str(root / "ubus-fake"),
            "/tmp/mico_aivs_lab/instruction.log": str(root / "instructions.log"),
        }
        source = self.script_source.read_text(encoding="utf-8")
        for old, new in replacements.items():
            source = source.replace(old, new)
        self.script.write_text(source)

    def invoke(self, *args, payload=None, rc=0):
        result = subprocess.run(
            ["sh", str(self.script), *args], cwd=self.root, timeout=8,
            env={**os.environ, "PATH": f"{self.root}:{os.environ['PATH']}"},
            input=payload, text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, rc, result.stderr + result.stdout)
        if not result.stdout:
            return None
        merged = {}
        for line in result.stdout.splitlines():
            merged.update(json.loads(line))
        return merged

    def action(self, action, device, value=""):
        return self.invoke("--home-mcp-action", action, device, value)

    def test_inventory_controls_and_room_temperature(self):
        self.assertEqual(self.action("query_temperature", "客厅")["status"], "unavailable")
        rows = self.invoke("--web-action", "refresh")["options"]["inventory"]
        self.assertEqual(len(rows), 10)
        self.assertTrue(any("书房暖气片 · 离线" in row["label"] for row in rows))
        for action, device, value in (
            ("temperature", "浴室热水器", "60"), ("temperature", "餐厅饮水机", "100"),
            ("mode", "客厅的空调", "dry"), ("fresh_air_on", "主卧空调", ""),
            ("raise", "阳台晾衣架", ""), ("lower", "阳台晾衣架", ""),
            ("scene", "投影模式", ""), ("temperature", "地暖", "35.5"),
        ):
            self.assertEqual(self.action(action, device, value)["status"], "confirmed")
        self.assertEqual(self.action("temperature", "客厅空调", "60")["status"], "invalid")
        for bad in ("35.6", "35e0", "NaN", r"\0635", "035"):
            self.assertEqual(self.action("temperature", "地暖", bad)["status"], "invalid")
        self.assertEqual(self.action("fresh_air_on", "客厅空调")["status"], "unsupported")
        status = self.action("query_status", "客厅空调")
        self.assertEqual((status["code"], status["status"]), (0, "confirmed"))
        self.assertIn("制冷", status["message"])
        curtain = self.action("query_status", "客厅窗帘")
        self.assertEqual((curtain["code"], curtain["status"]), (0, "confirmed"))
        self.assertIn("已关闭", curtain["message"])
        self.assertEqual(self.action("on", "书桌灯")["status"], "unknown")
        self.assertEqual(self.action("on", "书房暖气片")["status"], "offline")
        self.assertEqual(self.action("query_status", "书房暖气片")["status"], "offline")
        result = self.action("query_temperature", "客厅")
        self.assertEqual((result["value"], result["unit"]), (24.5, "°C"))
        self.assertEqual(len((self.root / "calls").read_text().splitlines()), 13)

    def test_refresh_preserves_old_success_and_custom_script_does_not_touch_ubus(self):
        self.invoke("--web-action", "refresh")
        (self.root / "fixture.tsv").write_text("LX06-HOME-1\n坏数据\tinvalid\t-\t-\n")
        self.invoke("--web-action", "refresh", rc=1)
        self.assertEqual((self.root / "cache/catalog").read_text(), CATALOG)
        (self.root / "apps/fake-device.sh").write_text('''#!/bin/sh
# LX06-HOME-DEVICE-ACTION: 1
# LX06-RUN: root
[ "$1" = --home-device-action ] && [ "$2" = on ] || exit 2
printf '%s\n' '{"code":0,"status":"confirmed","message":"模拟动作完成。"}'
''')
        rows = [{"id":"sim", "fields":{"name":"模拟设备", "target":"fake-device.sh", "kind":"打开"}},
                {"id":"third", "fields":{"name":"壁炉", "target":"native", "kind":"开关"}}]
        self.invoke("--web-action", "save", payload=json.dumps({"values":{"custom_devices":json.dumps(rows)}}))
        self.assertEqual(self.action("off", "模拟设备")["status"], "unsupported")
        self.assertEqual(self.action("on", "模拟设备")["status"], "confirmed")
        self.assertFalse((self.root / "native-calls").exists())
        self.assertEqual(self.action("off", "壁炉")["status"], "accepted")
        self.assertEqual((self.root / "native-calls").read_text().strip(), "关闭壁炉")


@unittest.skipUnless(os.name == "posix", "requires shell and local process fixtures")
class ManualDevicesTest(unittest.TestCase):
    script_source = ADAPTER / "mijia_mcp.sh"
    setUp = MiHomeTest.setUp
    invoke = MiHomeTest.invoke
    action = MiHomeTest.action

    def test_confirmed_room_lights(self):
        path=self.root/'settings.json'
        def configure(room,mode='local',rows=None):
            path.write_text(json.dumps(dict(values=dict(speaker_room=room,mcp_route=mode,manual_devices=json.dumps(rows or [])))))
        configure('客厅')
        for room in ('厨房','当前房间'):
            self.assertEqual(self.invoke('--memory-room-light',room)['status'],'accepted')
        configure('')
        self.assertEqual(self.invoke('--memory-room-light','当前房间')['status'],'accepted')
        configure('客厅','cloud')
        self.assertEqual(self.invoke('--memory-room-light','厨房')['status'],'unsupported')
        configure('客厅',rows=[dict(id='row_1',fields=dict(name='打开厨房的灯',target='unsupported'))])
        self.assertEqual(self.invoke('--memory-room-light','厨房')['status'],'unsupported')
        path.write_text('{"values":{"mcp_route":"local"}}')
        self.assertEqual(self.invoke('--memory-room-light','厨房')['status'],'unsupported')
        configure('客厅')
        for bad in ['厨房然后开门','厨房和客厅','小区门','厨房;开锁']:
            self.assertEqual(self.invoke('--memory-room-light',bad)['status'],'unsupported')
        self.assertEqual((self.root/'native-calls').read_text().splitlines(),['打开厨房的灯','打开客厅的灯','打开灯'])

    def test_final_bindings_all_local_targets(self):
        worker = self.root / 'apps/fixture-power.sh'
        worker.write_text('''#!/bin/sh
# LX06-HOME-DEVICE-ACTION: 1
# LX06-HOME-DEVICE-ACTIONS: on
# LX06-RUN: root
echo "$2,$3" >>dispatch
echo '{"code":0,"status":"accepted","message":"模拟受理"}'
''')
        pairs = [('帮我冲一下厕所，冲水测试', 'native'), ('今天天气怎么样','native_query'),
                 ('启动不存在的设备','unsupported'), ('打开模拟设备',worker.name)]
        rows = [dict(id=f'm{i}', fields=dict(name=name, target=t, kind=''))
                for i,(name,t) in enumerate(pairs)]
        self.invoke('--web-action','save',payload=json.dumps(dict(values=dict(manual_devices=json.dumps(rows)))))
        def match(text):
            return subprocess.run(['sh', self.script, '--mcp-match', text], cwd=self.root,
                env=dict(os.environ,PATH=f"{self.root}:{os.environ['PATH']}"),
                capture_output=True, text=True, check=False).stdout.strip()
        for q in ('帮我冲一下厕所。','请帮我冲一下厕所','冲水测试','今天天气怎么样？','启动不存在的设备','打开模拟设备'):
            self.assertEqual(match(q), 'match', q)
        for q in ('厕所','冲一下','不要帮我冲一下厕所','如果帮我冲一下厕所','翻译帮我冲一下厕所',
                  '帮我冲一下厕所然后打开灯','打开模拟设备？','解释一下冲水测试'):
            self.assertEqual(match(q), '', q)
        self.assertFalse((self.root/'native-calls').exists())
        self.assertFalse((self.root/'dispatch').exists())
        def run(q):
            return self.invoke('--home-mcp-action','manual','MCP通道词',q,q)
        self.assertEqual(run('帮我冲一下厕所。')['status'], 'accepted')
        self.assertEqual(run('启动不存在的设备')['status'], 'unsupported')
        (self.root/'native-answer').write_text('今天阴转多云。')
        self.assertEqual(run('今天天气怎么样？')['query_message'], '今天阴转多云。')
        self.assertEqual(run('打开模拟设备')['code'], 0)
        self.assertEqual((self.root/'native-calls').read_text().splitlines(), ['帮我冲一下厕所','今天天气怎么样'])
        self.assertEqual((self.root/'dispatch').read_text().splitlines(), ['on,模拟设备'])

    def test_clock_match_without_side_effects(self):
        yes = ("明天七点叫醒我", "明天七点半提醒我吃饭", "5分钟后提醒我", "五分钟后提醒我",
               "定明天七点的闹钟", "明天下午 3:44，提醒我吃饭。", "明早6点叫我起床",
               "请帮我设一个早上八点的闹铃", "半小时后叫我", "一小时后提醒我喝水",
               "提醒我明天早上七点吃饭", "下周一上午十点提醒我开会", "每个工作日早上七点叫醒我",
               "每天早上七点叫我起床", "倒计时十五分钟", "帮我把闹钟定在明天六点", "明天12点提醒吃饭",
               "三天后提醒我复查", "明天早上七点一刻喊我起床", "一刻钟后提醒我休息")
        no = ("明天几点叫醒我", "明天早上叫醒我", "叫我小明", "明天7点天气", "我已经设了明天7点的闹钟",
              "取消明天七点的闹钟", "帮我删除所有闹钟", "提醒我五分钟后开门", "明天7点提醒我，打开玻璃门",
              "帮我定七点的闹钟然后关灯", "如果我说7点提醒我", "请翻译五分钟后提醒我",
              "不用定明早七点的闹钟", "五分钟后提醒我吗", "明天七点提醒我打电话", "5分钟后提醒我\n开灯",
              "明天七点的闹钟怎么取消", "明天早上七点的闹钟响了吗", "明天七点的闹钟我没设",
              "明天七点叫我起床，顺便打开空调", "明天七点的闹钟改到八点", "明天七点提醒我付款")
        for phrase in yes + no:
            with self.subTest(text=phrase):
                result = subprocess.run(["sh", str(self.script), "--clock-match", phrase], cwd=self.root,
                                        capture_output=True, text=True, timeout=3)
                self.assertEqual(result.returncode, 0 if phrase in yes else 1, result.stderr)
                self.assertEqual(result.stdout, "clock\n" if phrase in yes else "")
        self.assertFalse((self.root / "native-calls").exists())

    def test_clock_real_receipt_guard(self):
        dialog = "f" * 32
        (self.root / "native-dialog").write_text(dialog)
        (self.root / "alarm-id").write_text("alarm-123")
        phrase = "明天下午3点44分提醒我吃饭"
        for turn, alert, expected in ((dialog, "alarm-123", "confirmed"),
                                      ("e" * 32, "alarm-123", "unconfirmed"),
                                      (dialog, "wrong", "unconfirmed")):
            (self.root / "instructions.log").write_text(json.dumps({
                "header": {"dialog_id": turn, "namespace": "Alerts", "name": "SetAlert"},
                "payload": {"id": alert, "type": "REMINDER"}}))
            self.script.write_text(self.script.read_text().replace('while [ "$i" -lt 36 ]', 'while [ "$i" -lt 2 ]'))
            out = self.invoke("--home-mcp-action", "native", "当前房间", phrase, phrase)
            self.assertEqual(out["status"], expected)
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), [phrase] * 3)
        for original in ("不要" + phrase, phrase + "打开小区门", "七点的闹钟怎么设"):
            self.assertEqual(self.invoke("--home-mcp-action", "native", "当前房间", phrase, original)["status"], "invalid")
        self.assertEqual(len((self.root / "native-calls").read_text().splitlines()), 3)

    def test_channel_word_is_required_and_rejects_duplicate_aliases(self):
        metadata = next(line[2:] for line in self.script.read_text().splitlines() if line.startswith("# {"))
        field = json.loads(metadata)["row_types"][0]["fields"][0]
        self.assertEqual((field["label"], field["required"]), ("MCP通道词", True))
        for names in ([""], ["打开玻璃门,"], ["打开小区的门", "打开小区门"]):
            rows = [{"id": f"m{i}", "fields": {"name": name, "target": "native"}}
                    for i, name in enumerate(names)]
            self.invoke("--web-action", "save", rc=1,
                        payload=json.dumps({"values": {"manual_devices": json.dumps(rows)}}))
            self.assertFalse((self.root / "settings.json").exists())

    def test_speaker_volume_readback_adjust_and_reject(self):
        operation = lambda action, value: self.invoke("--home-mcp-volume", action, value)
        for verb, value, level in (("get", "", 39), ("set", "50", 50), ("adjust", "-10", 40),
                                   ("adjust", "100", 100), ("adjust", "-100", 0)):
            result = operation(verb, value)
            self.assertEqual(result["code"], 0)
            self.assertIn(f"{level}%", result["message"])
        for verb, value in (("get", "1"), ("set", "101"), ("adjust", "1+2"), ("set", "-1")):
            self.assertEqual(operation(verb, value)["status"], "invalid")
        (self.root / "hold-volume").touch()
        self.assertEqual(operation("set", "61")["status"], "unconfirmed")

    def test_speaker_volume_ignores_idle_origin_and_preserves_ducked_origin(self):
        context = self.root / "volume-context"
        for status, volume, origin, expected in ((0, 30, 0, 30), (3, 39, 0, 39),
                                                  (1, 12, 39, 39), (1, 0, 0, 0)):
            with self.subTest(status=status, volume=volume, origin=origin):
                context.write_text(json.dumps({"status": status, "volume": volume,
                                               "origin_volume": origin}))
                result = self.invoke("--home-mcp-volume", "get", "")
                self.assertEqual(result["status"], "confirmed")
                self.assertIn(f"{expected}%", result["message"])
        self.assertFalse((self.root / "volume").exists())

    def test_manual_phrases_are_exact_and_work_after_ten_rows(self):
        worker = self.root / "apps/fixture-power.sh"
        worker.write_text('''#!/bin/sh
# LX06-HOME-DEVICE-ACTION: 1
# LX06-HOME-DEVICE-ACTIONS: on
# LX06-RUN: root
printf '%s,%s\n' "$2" "$3" >> dispatch
printf '%s\n' '{"code":0,"status":"accepted","message":"模拟受理"}'
''')
        rows = [{"id": f"r{i}", "fields": {"name": f"操作{i}", "target":"native"}} for i in range(10)]
        rows.append({"id":"keys", "fields":{"name":"打开玻璃门，打开小区门", "target":worker.name}})
        payload = json.dumps({"values":{"manual_devices":json.dumps(rows)}})
        self.invoke("--web-action", "save", payload=payload)
        self.assertEqual(json.loads(self.invoke("--web-action", "load")["values"]["manual_devices"]), rows)
        for phrase in ("帮我打开小区的门。", "打开玻璃门"):
            self.assertEqual(self.invoke("--home-mcp-action", "manual", "手动操作词", "", phrase)["code"], 0)
        for phrase in ("不要打开玻璃门", "能打开小区门吗？", "打开玻璃门，再开灯"):
            self.assertEqual(self.invoke("--home-mcp-action", "manual", "手动操作词", "", phrase)["status"], "unknown")
        self.assertEqual((self.root / "dispatch").read_text().splitlines(), ["on,小区门", "on,玻璃门"])

    def test_manual_actions_follow_both_selected_mode_and_script_declaration(self):
        worker = self.root / "apps/fixture-power.sh"
        template = '''#!/bin/sh
# LX06-HOME-DEVICE-ACTION: 1
# LX06-RUN: root
{declaration}
printf '%s\n' "$2" >> dispatch
printf '%s\n' '{{"code":0,"status":"accepted","message":"fixture"}}'
'''
        def install(actions=None):
            line = "" if actions is None else f"# LX06-HOME-DEVICE-ACTIONS: {actions}"
            worker.write_text(template.format(declaration=line), encoding="utf-8")
        row = {"id": "power", "fields": {"name": "模拟设备", "target": worker.name, "kind": "开关"}}
        def save(kind, rc=0):
            row["fields"]["kind"] = kind
            return self.invoke("--web-action", "save", payload=json.dumps(
                {"values": {"manual_devices": json.dumps([row])}}), rc=rc)
        install()
        save("开关")  # A legacy action script can still handle both operations.
        self.assertEqual(self.action("on", "模拟设备")["status"], "accepted")
        self.assertEqual(self.action("off", "模拟设备")["status"], "accepted")
        self.assertIn("未声明", save("按脚本支持", rc=1)["message"])
        install("on,off")
        saved = save("按脚本支持")
        self.assertEqual(json.loads(saved["values"]["manual_devices"]), [row])
        self.assertEqual(self.action("on", "模拟设备")["status"], "accepted")
        self.assertEqual(self.action("off", "模拟设备")["status"], "accepted")
        self.assertEqual(self.action("raise", "模拟设备")["status"], "unsupported")
        save("关闭")
        self.assertEqual(self.action("on", "模拟设备")["status"], "unsupported")
        self.assertEqual(self.action("off", "模拟设备")["status"], "accepted")
        save("按脚本支持")
        install("on")
        self.assertEqual(self.action("off", "模拟设备")["status"], "unsupported")
        install("on,on")
        self.assertEqual(self.action("on", "模拟设备")["status"], "unavailable")
        install()
        self.assertEqual(self.action("on", "模拟设备")["status"], "unavailable")
        self.assertEqual((self.root / "dispatch").read_text().splitlines(), ["on", "off", "on", "off", "off"])

    def test_bound_actions_take_precedence_and_route_both_registered_doors(self):
        (self.root / "fixture.tsv").write_text("LX06-HOME-1\n玻璃门\tnone\t-\t-\n小区门\tnone\t-\t-\n")
        for target in ("fixture-a.sh", "fixture-b.sh"):
            (self.root / "apps" / target).write_text('''#!/bin/sh
# LX06-HOME-DEVICE-ACTION: 1
# LX06-RUN: root
[ "$1" = --home-device-action ] && [ "$2" = on ] && [ -z "$4" ] || exit 2
printf '%s:%s\n' "${LX06_HOME_DEVICE_PATH##*/}" "$3" >> simulated-dispatch
printf '%s\n' '{"code":0,"status":"accepted","message":"模拟动作已受理。"}'
''')
        rows = [{"id": str(i), "fields": {"name": device, "target": target, "kind": "打开"}}
                for i, (device, target) in enumerate((("玻璃门", "fixture-a.sh"), ("小区门", "fixture-b.sh")))]
        self.invoke("--web-action", "save", payload=json.dumps({"values": {"manual_devices": json.dumps(rows)}}))
        self.assertEqual(self.action("on", "玻璃门")["status"], "accepted")
        self.assertEqual(self.action("on", "小区的门")["status"], "accepted")
        self.assertEqual(self.action("off", "小区门")["status"], "unsupported")
        self.assertEqual((self.root / "simulated-dispatch").read_text().splitlines(),
                         ["fixture-a.sh:玻璃门", "fixture-b.sh:小区门"])
        self.assertFalse((self.root / "calls").exists())
        self.assertFalse((self.root / "native-calls").exists())

    def test_logged_out_native_query_does_not_invent_device_state(self):
        (self.root / "mijia-source").unlink()
        rows = [{"id":"study", "fields":{"name":"书房暖气片", "target":"native", "kind":"开关"}}]
        payload = json.dumps({"values":{"manual_devices":json.dumps(rows)}})
        self.invoke("--web-action", "save", payload=payload)
        receipt = self.action("query_status", "书房暖气片")
        self.assertEqual((receipt["code"], receipt["status"]), (1, "unconfirmed"))
        self.assertIn("没有回传设备状态", receipt["message"])
        self.assertEqual(self.action("on", "未登记的灯")["status"], "accepted")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), ["书房暖气片现在是什么状态", "打开未登记的灯"])

    def test_weather_uses_only_the_configured_read_only_channel(self):
        phrase = "今天天气怎么样"
        row = {"id":"weather", "fields":{"name":phrase, "target":"native_query"}}
        def save(rows):
            return json.dumps({"values":{"manual_devices":json.dumps(rows)}})
        self.invoke("--web-action", "save", payload=save([row]))
        (self.root / "native-answer").write_text("今天阴转多云，最高气温二十度。")
        reply = self.invoke("--home-mcp-action", "query_manual", "MCP通道词", "", phrase + "？")
        self.assertEqual((reply["status"], reply["query_message"]), ("confirmed", "今天阴转多云，最高气温二十度。"))
        row["fields"]["name"] = "打开客厅灯然后问今天天气怎么样"
        self.invoke("--web-action", "save", payload=save([row]), rc=1)
        self.invoke("--web-action", "save", payload=save([]))
        self.assertEqual(self.invoke("--home-mcp-action", "query_manual", "MCP通道词", "", phrase)["status"], "unknown")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), [phrase])

    def test_native_query_returns_current_dialog_readings_only(self):
        def speak(dialog, content, instruction="Speak"):
            return json.dumps({"header": {"dialog_id": dialog, "name": instruction,
                                         "namespace": "SpeechSynthesizer"},
                               "payload": {"text": content}}, ensure_ascii=False) + "\n"

        log = self.root / "instructions.log"
        log.write_text(speak("matching-dialog", "湿度为 91%。"))
        events = self.root / "native-instructions"
        events.write_text(speak("another-dialog", "湿度为 80%。")
                          + speak("matching-dialog", "湿度为 72%。", "NotSpeak")
                          + speak("matching-dialog", "温湿度计当前湿度为 58%。"))
        reply = self.action("query_humidity", "客厅温湿度计")
        self.assertEqual((reply["code"], reply["status"], reply["message"]),
                         (0, "confirmed", "温湿度计当前湿度为 58%。"))
        events.write_text(speak("another-dialog", "湿度为 84%。")
                          + speak("matching-dialog", "客厅温湿度计当前二十四摄氏度。"))
        self.assertEqual(self.action("query_climate", "客厅温湿度计")["status"], "unconfirmed")
        (self.root / "native-answer").write_text("客厅温度 24.5℃，湿度百分之五十八。")
        reply = self.invoke("--home-mcp-action", "query_climate", "客厅温湿度计", "", "打开客厅灯")
        self.assertEqual(reply["message"], "客厅温度 24.5℃，湿度百分之五十八。")
        self.assertEqual((self.root / "native-calls").read_text().splitlines()[-1],
                         "客厅温湿度计现在的温度和湿度分别是多少")

    def test_native_query_stream_survives_stock_log_truncation(self):
        dialog = "ab" * 16
        unrelated = "cd" * 16
        def stream(identifier, text):
            return json.dumps({"header":{"dialog_id":identifier, "namespace":"SpeechSynthesizer",
                                         "name":"SpeakStream"}, "payload":{"text":text}},
                              ensure_ascii=False) + "\n"
        (self.root / "native-dialog").write_text(dialog)
        (self.root / "reset-instructions").touch()
        (self.root / "instructions.log").write_text(stream(unrelated, "当前温度八十度。") * 9)
        (self.root / "native-instructions").write_text(stream(unrelated, "当前温度二十二度。") +
            stream(dialog, "") + stream(dialog, "当前温度") + stream(dialog, "19.5度。"))
        result = self.action("query_temperature", "客厅")
        self.assertEqual(result["status"], "confirmed")
        self.assertEqual(result["query_message"], "当前温度19.5度。")

    def test_spoken_lighting_preserves_room_and_alias_without_guessing_catalog_device(self):
        (self.root / "fixture.tsv").write_text("LX06-HOME-1\n客厅大灯\ton,off,brightness\t-\t-\tonline\n"
                                              "客厅洞灯\ton,off,brightness\t-\t-\tonline\n")
        for action, target, value, utterance in (
            ("on", "客厅洞灯", "", "开一下客厅灯。"),
            ("on", "客厅大灯", "", "开灯。"),
            ("on", "门厅灯", "", "打开门厅的所有灯。"),
            ("brightness", "客厅大灯", "75", "把客厅灯调亮一点。"),
            ("light_mode", "客厅灯", "moonlight", "客厅灯切换到月光模式。"),
        ):
            result = self.invoke("--home-mcp-action", action, target, value, utterance)
            self.assertEqual(result["status"], "accepted")
        self.assertEqual(self.invoke("--home-mcp-action", "native", "当前房间", "打开门厅的灯，再开门。")["status"], "unsupported")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), [
            "开一下客厅灯。", "开灯。", "打开门厅的所有灯。",
            "把客厅灯调亮一点。", "客厅灯切换到月光模式。",
        ])
        self.assertFalse((self.root / "calls").exists())
        self.assertEqual(self.action("on", "客厅大灯")["status"], "accepted")
        self.assertEqual(self.action("on", "客厅灯")["status"], "accepted")

    def test_downlight_alias_and_batch_dispatch(self):
        (self.root / "native-devices.json").write_text(
            json.dumps({"客厅空调":{"power":False,"mode":"送风","temperature":23}}))
        (self.root / "fixture.tsv").write_text(
            "LX06-HOME-1\n客厅大灯\ton,off\t-\t-\tonline\n客厅洞灯\ton,off\t-\t-\tonline\n"
            "客厅空调\ton,off,temperature\t16\t30\tonline\n")
        self.assertEqual(self.invoke("--home-mcp-action", "on", "客厅动灯", "", "打开客厅的动灯")["status"], "accepted")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), ["打开客厅的动灯"])
        batch = "on\t客厅灯\t\non\t客厅空调\t\ntemperature\t客厅空调\t26"
        self.assertEqual(self.action("batch", "多项设备", batch)["code"], 0)
        self.assertEqual(self.action("batch", "多项设备", "on\t客厅灯\t\non\t玻璃门\t")["status"], "partial")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), [
            "打开客厅的动灯", "打开客厅灯", "打开客厅空调", "客厅空调现在是什么状态",
            "把客厅空调的温度设为26度", "打开客厅灯",
        ])

    def test_mixed_batch_continues_after_failed_item_and_honours_exact_script_phrase(self):
        (self.root / "native-devices.json").write_text(
            json.dumps({"客厅空调":{"power":False,"mode":"送风","temperature":23}}))
        worker = self.root / "apps/fixture-entry.sh"
        worker.write_text("""#!/bin/sh
# LX06-HOME-DEVICE-ACTION: 1
# LX06-HOME-DEVICE-PHRASE: 1
# LX06-RUN: root
[ "$1:$2" = "--home-device-phrase:打开玻璃门" ] || exit 2
printf '%s\\n' '绑定脚本' >>native-calls
printf '%s\\n' '{"code":0,"status":"accepted","message":"脚本回执。"}'
""")
        saved = [{"id":"glass", "fields":{"name":"打开玻璃门", "target":"fixture-entry.sh"}}]
        self.invoke("--web-action", "save", payload=json.dumps({"values":{"manual_devices":json.dumps(saved)}}))
        batch = "\n".join((
            "manual\tMCP通道词\t打开玻璃门", "on\t客厅灯\t", "brightness\t客厅灯\t100",
            "on\t不存在的灯\t", "on\t客厅空调\t", "mode\t客厅空调\theat", "temperature\t客厅空调\t26",
        ))
        voice = "打开玻璃门，打开客厅灯，灯光调到最亮，打开不存在的灯，打开客厅空调，空调制热模式，温度调整到26度"
        result = self.invoke("--home-mcp-action", "batch", "多项设备", batch, voice)
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("query_message", result)
        calls = self.root / "native-calls"
        self.assertEqual(calls.read_text().splitlines(), [
            "绑定脚本", "打开客厅灯", "把客厅灯亮度设为百分之100", "打开不存在的灯",
            "打开客厅空调", "把客厅空调切换到制热模式", "客厅空调的运行模式是什么", "把客厅空调的温度设为26度",
        ])
        calls.unlink()
        result = self.invoke("--home-mcp-action", "batch", "多项设备",
                             "manual\tMCP通道词\t打开玻璃门\non\t客厅灯\t",
                             "不要打开玻璃门，然后打开客厅灯")
        self.assertEqual(result["status"], "partial")
        self.assertEqual(calls.read_text().splitlines(), ["打开客厅灯"])
        calls.unlink()
        result = self.invoke("--home-mcp-action", "native", "当前房间", voice, voice)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(calls.read_text().splitlines(), [
            "绑定脚本", "打开客厅灯", "客厅灯调到最亮", "打开不存在的灯",
            "打开客厅空调", "把客厅空调切换到制热模式", "客厅空调的运行模式是什么", "把客厅空调的温度设为26度",
        ])

    def test_native_query_and_canonical_aliases_in_same_batch(self):
        saved = [
            {"id":"lamp", "fields":{"name":"打开客厅洞灯,打开客厅动灯", "target":"native"}},
            {"id":"reading", "fields":{"name":"查询客厅湿度,客厅湿度是多少", "target":"native_query"}},
        ]
        values = {"speaker_room":"客厅","manual_devices":json.dumps(saved)}
        result = self.invoke("--web-action", "save", payload=json.dumps({"values":values}))
        self.assertEqual(result["values"]["speaker_room"], "客厅")
        self.assertIn("native_query", [x["value"] for x in result["options"]["device_scripts"]])
        self.assertEqual(self.action("inventory", "当前房间")["message"], "本音箱配置在客厅。")
        (self.root / "native-answer").write_text("客厅湿度 58%。")
        result = self.invoke("--home-mcp-action", "batch", "多项设备",
                             "native\t当前房间\t打开客厅动灯\nquery_manual\tMCP通道词\t客厅湿度是多少",
                             "打开客厅动灯，客厅湿度是多少")
        self.assertEqual(result["query_message"], "第2项查询：客厅湿度 58%。")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(),
                         ["打开客厅洞灯", "查询客厅湿度"])

    def test_bound_glass_door_between_native_lights_and_short_feedback(self):
        worker=self.root / 'apps/open-door.sh'
        worker.write_text("""#!/bin/sh
# LX06-HOME-DEVICE-ACTION: 1
# LX06-HOME-DEVICE-ACTIONS: on
# LX06-RUN: root
[ "$1:$2:$3:$4" = "--home-device-action:on:玻璃门:" ] || exit 2
echo 玻璃门脚本 >>native-calls
if [ -f reject-door ]; then echo '{"code":1,"status":"failed","message":"门禁失败。"}'
else echo '{"code":0,"status":"accepted","message":"门禁已受理。"}'; fi
""")
        rows=[{"id":"row_1","fields":{"name":"打开玻璃门","target":"open-door.sh","kind":""}}]
        self.invoke("--web-action","save",payload=json.dumps({"values":{"manual_devices":json.dumps(rows)}}))
        for sep in ("，","","然后"):
            voice=sep.join(["打开客厅大灯","打开玻璃门","打开门厅所有灯"])
            log=self.root/"native-calls"
            log.write_text("")
            reply=self.invoke("--home-mcp-action","native","当前房间",voice,voice)
            self.assertEqual(log.read_text().splitlines(),["打开客厅大灯","玻璃门脚本","打开门厅所有灯"],reply)
            self.assertEqual(reply["speech_message"],"好的，控制指令已受理。")
            self.assertIn("第3项",reply["message"])
        pair="关闭客厅大灯，打开玻璃门。"
        other={"id":"row_2","fields":{"name":"打开小区门","target":"open-door.sh","kind":""}}
        for saved, expect in (([other],False),(rows+[other],True)):
            self.invoke("--web-action","save",payload=json.dumps({"values":{"manual_devices":json.dumps(saved)}}))
            log.write_text("")
            result=self.invoke("--home-mcp-action","native","当前房间",pair,pair)
            self.assertEqual(log.read_text().splitlines(),["关闭客厅大灯"]+(["玻璃门脚本"] if expect else []),result)
            self.assertEqual(result["code"],0 if expect else 1)
            self.assertNotIn("。。",result["message"])
            if not expect:
                self.assertIn("玻璃门未匹配专用脚本",result["speech_message"])
                self.assertIn("打开玻璃门",result["message"])
        (self.root/"reject-door").touch()
        reply=self.invoke("--home-mcp-action","native","当前房间",voice,voice)
        self.assertEqual(reply["speech_message"],"第2项未完成。其余控制指令已受理。")
        voice="关闭客厅大灯打开门厅的所有灯"
        reply=self.invoke("--home-mcp-action","native","当前房间",voice,voice)
        self.assertEqual(reply["speech_message"],"好的，控制指令已受理。")
        self.assertEqual(log.read_text().splitlines()[-2:],["关闭客厅大灯","打开门厅的所有灯"])

    def test_original_mixed_room_lights_bound_door_and_spoken_query(self):
        door = self.root / "apps/fixture-entry.sh"
        door.write_text("""#!/bin/sh
# LX06-HOME-DEVICE-ACTION: 1
# LX06-HOME-DEVICE-PHRASE: 1
# LX06-RUN: root
[ "$1:$2" = "--home-device-phrase:打开玻璃门" ] || exit 2
printf '%s\\n' '门禁脚本' >>native-calls
printf '%s\\n' '{"code":0,"status":"accepted","message":"门禁已受理"}'
""")
        saved = [
            {"id":"lamp", "fields":{"name":"打开客厅洞灯,开客厅动灯", "target":"native"}},
            {"id":"door", "fields":{"name":"打开玻璃门", "target":"fixture-entry.sh"}},
        ]
        self.invoke("--web-action", "save",
                    payload=json.dumps({"values":{"manual_devices":json.dumps(saved)}}))
        (self.root / "native-answer").write_text("主卧灯开着呢。")
        voice = "打开门厅灯，再开客厅动灯，门厅灯调成月光模式，打开玻璃门，查询主卧灯状态。"
        action = self.invoke("--home-mcp-action", "native", "当前房间", voice, voice)
        self.assertEqual(action["code"], 0)
        self.assertEqual(action["query_message"], "第5项查询：主卧灯开着呢。")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(),
                         ["打开门厅灯", "打开客厅洞灯", "门厅灯调成月光模式",
                          "门禁脚本", "主卧灯现在是什么状态"])

    def test_four_clauses_light_status_bound_door_and_max_brightness(self):
        door = self.root / "apps/fixture-entry.sh"
        door.write_text("""#!/bin/sh
# LX06-HOME-DEVICE-ACTION: 1
# LX06-HOME-DEVICE-PHRASE: 1
# LX06-RUN: root
[ "$1:$2" = "--home-device-phrase:打开玻璃门" ] || exit 2
printf '%s\\n' '玻璃门脚本' >>native-calls
printf '%s\\n' '{"code":0,"status":"accepted","message":"门禁已受理"}'
""")
        saved = [{"id":"door", "fields":{"name":"打开玻璃门", "target":"fixture-entry.sh"}}]
        self.invoke("--web-action", "save",
                    payload=json.dumps({"values":{"manual_devices":json.dumps(saved)}}))
        (self.root / "native-devices.json").write_text(json.dumps({
            "客厅空调":{"power":False,"mode":"制热","temperature":23},
        }))
        model = self.root / "native-devices.json"
        devices = json.loads(model.read_text())
        devices["主卧空调"] = {"power": False, "temperature": 26}
        model.write_text(json.dumps(devices, ensure_ascii=False))
        for air, scene in (("客厅空调", ""), ("主卧空调", "切换到投影模式")):
            with self.subTest(air=air, scene=scene):
                voice = f"打开客厅灯，{air}的状态是什么，打开玻璃门，客厅灯调到最亮{scene}"
                calls = self.root / "native-calls"
                calls.unlink(missing_ok=True)
                reply = self.invoke("--home-mcp-action", "native", "当前房间", voice, voice)
                self.assertEqual(reply["code"], 0)
                self.assertIn(f"第2项查询：{air}", reply["query_message"])
                expected = ["打开客厅灯", f"{air}现在是什么状态", "玻璃门脚本", "客厅灯调到最亮"]
                if scene:
                    expected.append(scene)
                self.assertEqual(calls.read_text().splitlines(), expected)

    def test_mixed_queries_keep_order_and_hvac_waits_for_mode(self):
        model = self.root / "native-devices.json"
        model.write_text(json.dumps({
            "门厅灯":{"power":False,"stale_power_reads":1},
            "主卧灯":{"power":True},
            "客厅空调":{"power":False,"mode":"送风","temperature":23,"mode_reads_before_change":1}}))
        spoken = ("打开门厅灯，打开客厅灯，查询门厅灯状态，主卧灯是开着还是关着的？"
                  "打开客厅灯，打开客厅空调，调整成制热模式，温度调整到26度")
        reply = self.invoke("--home-mcp-action", "native", "当前房间", spoken, spoken)
        self.assertEqual(reply["code"],0)
        self.assertEqual(reply["query_message"],"第3项查询：门厅灯开着呢。 第4项查询：主卧灯开着呢。")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(),[
            "打开门厅灯","打开客厅灯","门厅灯现在是什么状态","门厅灯现在是什么状态",
            "主卧灯是开着还是关着的","打开客厅灯","打开客厅空调","把客厅空调切换到制热模式",
            "客厅空调的运行模式是什么","客厅空调的运行模式是什么","把客厅空调的温度设为26度",
        ])

    def test_ten_spoken_clauses_keep_light_and_air_targets_and_query_order(self):
        (self.root / "native-devices.json").write_text(json.dumps({
            "门厅灯": {"power":False}, "客厅灯": {"power":False}, "主卧灯": {"power":True},
            "客厅空调": {"power":False, "mode":"送风", "temperature":23},
        }))
        spoken = ("打开门厅灯，灯光调整成黄色，打开客厅灯，灯光调整到最亮，"
                  "查询门厅灯状态，主卧灯是开着还是关着的？打开客厅灯，"
                  "打开客厅空调，调整成制热模式，温度调整到26度")
        reply = self.invoke("--home-mcp-action", "native", "当前房间", spoken, spoken)
        self.assertEqual(reply["code"], 0)
        self.assertEqual(reply["query_message"], "第5项查询：门厅灯开着呢。 第6项查询：主卧灯开着呢。")
        calls = self.root / "native-calls"
        self.assertEqual(calls.read_text().splitlines(), [
            "打开门厅灯", "门厅灯调整成黄色", "打开客厅灯", "客厅灯调整到最亮",
            "门厅灯现在是什么状态", "主卧灯是开着还是关着的", "打开客厅灯", "打开客厅空调",
            "把客厅空调切换到制热模式", "客厅空调的运行模式是什么", "把客厅空调的温度设为26度",
        ])
        calls.unlink()
        too_long = "，".join(["打开门厅灯"] * 13)
        reply = self.invoke("--home-mcp-action", "native", "当前房间", too_long, too_long)
        self.assertEqual(reply["status"], "invalid")
        self.assertFalse(calls.exists())

    def test_missing_asr_punctuation_preserves_adjacent_device_settings(self):
        (self.root / "native-devices.json").write_text(json.dumps({
            "客厅空调": {"power":False, "mode":"送风", "temperature":23},
            "主卧空调": {"power":False, "mode":"送风", "temperature":24},
        }))
        spoken = "打开门厅灯灯光调整成黄色，打开客厅灯灯光调整到最亮，打开客厅空调，打开主卧空调切换到制热模式，温度调整到27度。"
        reply = self.invoke("--home-mcp-action", "native", "当前房间", spoken, spoken)
        self.assertEqual(reply["code"], 0)
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), [
            "打开门厅灯", "门厅灯调整成黄色", "打开客厅灯", "客厅灯调整到最亮", "打开客厅空调",
            "打开主卧空调", "把主卧空调切换到制热模式", "主卧空调的运行模式是什么", "把主卧空调的温度设为27度",
        ])

    def test_latest_air_and_projection_remain_independent(self):
        model=self.root / "native-devices.json"
        calls=self.root / "native-calls"
        for first, last in (("客厅空调","主卧空调"),("主卧空调","客厅空调")):
            with self.subTest(last=last):
                calls.unlink(missing_ok=True)
                model.write_text(json.dumps({n:{"power":False,"mode":"制冷","temperature":23} for n in (first,last)}))
                spoken=f"打开{first}打开{last}，切换到投影模式，切换到制热模式，温度调整到二十七度"
                reply=self.invoke("--home-mcp-action","native","当前房间",spoken,spoken)
                self.assertEqual(reply["code"],0)
                self.assertEqual(calls.read_text().splitlines(),[
                    "打开"+first,"打开"+last,"切换到投影模式","把"+last+"切换到制热模式",
                    last+"的运行模式是什么","把"+last+"的温度设为27度",
                ])
                states=json.loads(model.read_text())
                self.assertEqual((states[first]["mode"],states[first]["temperature"]),("制冷",23))
                self.assertEqual((states[last]["mode"],states[last]["temperature"]),("制热",27))

    def test_two_status_questions_include_configured_homophone_with_tail_particle(self):
        rows=[{"id":"bedroom", "fields":{
            "name":"查询主卧灯状态,主播灯是开着还是关着呢", "target":"native_query"}}]
        saved=self.invoke("--web-action","save",payload=json.dumps({"values":{"manual_devices":json.dumps(rows)}}))
        self.assertEqual(json.loads(saved["values"]["manual_devices"]),rows)
        model=self.root / "native-devices.json"
        model.write_text(json.dumps({"门厅灯":{"power":False},"主卧灯":{"power":True}}))
        spoken="查询门厅灯状态，主播灯是开着还是关着呢？"
        result=self.invoke("--home-mcp-action","native","当前房间",spoken,spoken)
        self.assertEqual(result["query_message"],"第1项查询：门厅灯关着呢。 第2项查询：主卧灯开着呢。")

    def test_false_start_and_control_receipt_protect_only_real_command(self):
        gate=self.root/"capture-dir"
        gate.mkdir(mode=0o700)
        s=self.script.read_text()
        self.script.write_text(s.replace("capture_ready() {", "capture_ready() { return 0;"))
        for i,spoken in enumerate(("打，关闭所有灯。","打开书房灯。")):
            marker="%032x"%(i+1)
            (self.root/"native-dialog").write_text(marker)
            result=self.invoke("--home-mcp-action","native","当前房间",spoken,spoken)
            self.assertEqual(result["code"],0,result)
            expiry,dialog=(gate/"capture").read_text().split()
            self.assertTrue(expiry.isdecimal())
            self.assertEqual(dialog,marker)
            self.assertEqual((gate/"capture").stat().st_mode&0o777,0o600)
        self.assertEqual((self.root/"native-calls").read_text().splitlines(),["关闭所有灯","打开书房灯。"])

    def test_rejected_receipt_still_blocks_native_error_speech(self):
        gate=self.root/"capture-dir"
        gate.mkdir(mode=0o700)
        self.script.write_text(self.script.read_text().replace("capture_ready() {", "capture_ready() { return 0;"))
        (self.root/"reject-native").touch()
        spoken="打开书房灯"
        reply=self.invoke("--home-mcp-action","native","当前房间",spoken,spoken)
        self.assertEqual(reply["status"],"failed")
        self.assertEqual((gate/"capture").read_text().split()[1],"matching-dialog")
        self.assertEqual((self.root/"native-calls").read_text().splitlines(),[spoken])

    def test_truncated_switch_verb_never_reaches_native_or_suppresses_a_query(self):
        model=self.root / "native-devices.json"
        model.write_text(json.dumps({"主卧灯":{"power":True}}))
        spoken="查询主卧灯状态。打开。"
        result=self.invoke("--home-mcp-action","native","当前房间",spoken,spoken)
        self.assertEqual(result["status"],"partial")
        self.assertEqual(result["query_message"],"第1项查询：主卧灯开着呢。")
        self.assertEqual((self.root/"native-calls").read_text().splitlines(),["主卧灯现在是什么状态"])

    def test_unconfirmed_mode_skips_temperature_but_query_still_runs(self):
        model=self.root / "native-devices.json"
        model.write_text(json.dumps({"客厅空调":{"power":False,"mode":"送风","mode_reads_before_change":9},
                                     "主卧灯":{"power":True}}))
        spoken="打开客厅空调，切换到制热模式，温度调整到26度，查询主卧灯状态"
        reply=self.invoke("--home-mcp-action","native","当前房间",spoken,spoken)
        self.assertEqual(reply["status"],"partial")
        calls=(self.root/"native-calls").read_text().splitlines()
        self.assertNotIn("把客厅空调的温度设为26度",calls)
        self.assertEqual(calls.count("客厅空调的运行模式是什么"),3)
        self.assertEqual(reply["query_message"],"第4项查询：主卧灯开着呢。")

    def test_homophone_alias_recovers_both_light_switches_from_one_tool_call(self):
        saved = [{"id":"lamp", "fields":{
            "name":"打开客厅洞灯,打开客厅动灯,开客厅动灯", "target":"native"}}]
        self.invoke("--web-action", "save",
                    payload=json.dumps({"values":{"manual_devices":json.dumps(saved)}}))
        calls = self.root / "native-calls"
        cases = (
            ("客厅灯", "打开客厅灯打开客厅动灯，把客厅灯调成月光模式，打开玻璃门。"),
            ("客厅洞灯", "打开客厅灯，再打开客厅动灯，然后把客厅灯调成月光模式。"),
            ("客厅灯", "打开客厅灯，再开客厅动灯。"),
        )
        for device, spoken in cases:
            with self.subTest(spoken=spoken):
                calls.unlink(missing_ok=True)
                outcome = self.invoke("--home-mcp-action", "on", device, "", spoken)
                self.assertEqual(outcome["status"], "accepted")
                self.assertEqual(calls.read_text().splitlines(), ["打开客厅灯", "打开客厅洞灯"])
        calls.unlink()
        self.assertEqual(self.action("on", "客厅动灯")["status"], "accepted")
        self.assertEqual(calls.read_text().splitlines(), ["打开客厅洞灯"])
        calls.unlink()
        outcome = self.invoke("--home-mcp-action", "on", "客厅灯", "",
                              "打开客厅灯，不要打开客厅动灯。")
        self.assertEqual(outcome["status"], "accepted")
        self.assertEqual(calls.read_text().splitlines(), ["打开客厅灯，不要打开客厅动灯。"])

    def test_explicitly_unsupported_fresh_air_never_becomes_fan_mode(self):
        saved = [{"id":"living-fresh-air", "fields":{
            "name":"打开客厅空调的新风,关闭客厅空调的新风", "target":"unsupported"}}]
        self.invoke("--web-action", "save",
                    payload=json.dumps({"values":{"manual_devices":json.dumps(saved)}}))
        for op in ("fresh_air_on", "fresh_air_off"):
            self.assertEqual(self.action(op, "客厅空调")["status"], "unsupported")
        utterance = "打开客厅空调的新风，打开主卧空调的新风"
        for first in ("fresh_air_on\t客厅空调\t", "mode\t客厅空调\tfan"):
            result = self.invoke("--home-mcp-action", "batch", "多项设备",
                                 first + "\nfresh_air_on\t主卧空调\t", utterance)
            self.assertEqual(result["status"], "partial")
        result = self.invoke("--home-mcp-action", "native", "当前房间", utterance, utterance)
        self.assertEqual(result["status"], "partial")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), ["打开主卧空调的新风"] * 3)

    def test_contextual_power_leaves_group_resolution_to_stock(self):
        header = "LX06-HOME-1\n"
        main = "客厅大灯\ton,off,brightness\t-\t-\tonline\n"
        fixture = self.root / "fixture.tsv"
        fixture.write_text(header + main)
        self.assertEqual(self.invoke("--home-mcp-action", "on", "客厅灯", "", "我现在客厅太黑了。 ")["status"], "accepted")
        fixture.write_text(header + main + "客厅主灯\ton,off\t-\t-\tonline\n")
        self.assertEqual(self.invoke("--home-mcp-action", "on", "客厅灯", "", "客厅有点暗。 ")["status"], "accepted")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), ["打开客厅灯", "打开客厅灯"])
        self.assertFalse((self.root / "calls").exists())

    def test_six_actions_wait_for_and_report_each_result(self):
        (self.root / "native-devices.json").write_text(
            json.dumps({"客厅空调":{"power":False,"mode":"送风","temperature":23}}))
        (self.root / "fixture.tsv").write_text(
            "LX06-HOME-1\n客厅窗帘\ton,off\t-\t-\tonline\n客厅大灯\ton,off\t-\t-\tonline\n"
            "客厅空调\ton,off,mode,temperature\t16\t30\tonline\n门厅灯\ton,off\t-\t-\tonline\n")
        ops = [["on", "客厅窗帘", ""], ["on", "客厅灯", ""], ["on", "客厅空调", ""],
               ["mode", "客厅空调", "heat"], ["temperature", "客厅空调", "27"], ["on", "门厅灯", ""]]
        result = self.action("batch", "多项设备", "\n".join("\t".join(row) for row in ops))
        self.assertEqual(result["code"], 0)
        self.assertIn("第6项", result["message"])
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), [
            "打开客厅窗帘", "打开客厅灯", "打开客厅空调", "把客厅空调切换到制热模式", "客厅空调的运行模式是什么",
            "把客厅空调的温度设为27度", "打开门厅灯",
        ])

    def test_comfort_resolves_supported_ac_to_one_native_command(self):
        (self.root / "fixture.tsv").write_text(
            "LX06-HOME-1\n客厅空调\ton,off,mode\t-\t-\tonline\n"
            "书房空调\ton,off\t-\t-\tonline\n"
            "主卧空调\ton,off,mode\t-\t-\toffline\n")
        self.assertEqual(self.invoke("--home-mcp-action", "comfort", "客厅的空调", "heat", "我有点冷。")["status"], "accepted")
        self.assertEqual(self.action("comfort", "书房空调", "heat")["status"], "accepted")
        self.assertEqual(self.action("comfort", "主卧空调", "cool")["status"], "accepted")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), ["把客厅的空调切换到制热模式", "把书房空调切换到制热模式", "把主卧空调切换到制冷模式"])

    def test_spoken_hvac_leaves_capability_resolution_to_stock(self):
        (self.root / "fixture.tsv").write_text(
            "LX06-HOME-1\n主卧空调\ton,off,mode,fresh_air_on,fresh_air_off\t-\t-\tonline\n"
            "客厅空调\ton,off,mode\t-\t-\tonline\n")
        for action, device, value, utterance in (
            ("on", "客厅空调", "", "打开客厅的空调。"),
            ("off", "客厅空调", "", "关闭客厅空调。"),
            ("fresh_air_on", "主卧空调", "", "打开主卧空调的新风。"),
            ("mode", "客厅空调", "cool", "把客厅的空调切换到制冷模式。"),
        ):
            self.assertEqual(self.invoke("--home-mcp-action", action, device, value, utterance)["status"], "accepted")
        self.assertEqual(self.invoke("--home-mcp-action", "fresh_air_on", "客厅空调", "",
                                     "打开客厅空调的新风。")["status"], "accepted")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), [
            "打开客厅的空调。", "关闭客厅空调。",
            "打开主卧空调的新风。", "把客厅的空调切换到制冷模式。", "打开客厅空调的新风。",
        ])
        self.assertFalse((self.root / "calls").exists())

    def test_spoken_curtain_batch_and_unsynced_pump_use_stock(self):
        self.assertEqual(self.invoke("--home-mcp-action", "on", "水泵", "", "打开水泵")["status"], "accepted")
        self.assertEqual(self.invoke("--home-mcp-action", "off", "窗帘", "", "帮我关闭窗帘。")["status"], "accepted")
        batch = "off\t窗帘\t\non\t水泵\t"
        result = self.invoke("--home-mcp-action", "batch", "多项设备", batch, "关闭窗帘并打开水泵")
        self.assertEqual(result["status"], "accepted")
        self.assertIn("第2项", result["message"])
        self.assertEqual((self.root / "native-calls").read_text().splitlines(),
                         ["打开水泵", "帮我关闭窗帘。", "关闭窗帘", "打开水泵"])
        self.assertFalse((self.root / "calls").exists())

    def test_spoken_lift_and_user_named_scene_keep_the_original_words(self):
        """The stock assistant, not this adapter, defines every scene name and lift verb."""
        for action, device, utterance in (
            ("raise", "阳台晾衣架", "把阳台晾衣架升起来"),
            ("lower", "阳台晾衣架", "把阳台晾衣架放下"),
            ("raise", "阳台晾衣架", "收回阳台晾衣架"),
            ("scene", "离家模式", "启用离家模式"),
            ("scene", "回家模式", "进入回家模式"),
            ("scene", "观影模式", "观影模式"),
            ("scene", "投影模式", "切换到投影模式"),
        ):
            result = self.invoke("--home-mcp-action", action, device, "", utterance)
            self.assertEqual(result["status"], "accepted")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), [
            "把阳台晾衣架升起来", "把阳台晾衣架放下", "收回阳台晾衣架",
            "启用离家模式", "进入回家模式", "观影模式", "切换到投影模式",
        ])

    def test_previously_requested_light_socket_toilet_and_scene_expressions(self):
        cases = (
            ("on", "门厅灯", "", "打开门厅灯"),
            ("on", "客厅大灯", "", "打开客厅灯"),
            ("on", "客厅射灯", "", "打开客厅射灯"),
            ("off", "客厅射灯", "", "关闭客厅射灯"),
            ("brightness", "客厅灯", "100", "灯光调到最亮"),
            ("native", "当前房间", "把客厅灯调亮一点", ""),
            ("native", "当前房间", "客厅灯调暗一点", ""),
            ("native", "当前房间", "亮度调暗一点", ""),
            ("light_color", "客厅灯", "white", "切换成白光"),
            ("light_color", "客厅灯", "yellow", "灯光变成黄色"),
            ("light_mode", "门厅灯", "moonlight", "门厅灯调整成月光模式"),
            ("on", "客厅插座", "", "打开客厅插座"),
            ("off", "客厅插座", "", "关闭客厅插座"),
            ("flush", "厕所", "", "冲厕所"),
            ("scene", "投影模式", "", "打开投影模式"),
            ("scene", "投影模式", "", "切换到投影模式"),
        )
        expected = []
        for action, device, value, phrase in cases:
            with self.subTest(phrase=phrase or value):
                reply = self.invoke("--home-mcp-action", action, device, value, phrase)
                self.assertEqual(reply["status"],"accepted")
                expected.append("把客厅灯调成黄色" if phrase == "灯光变成黄色" else phrase or value)
        self.assertEqual((self.root/"native-calls").read_text().splitlines(),expected)

    def test_hvac_bare_mode_and_setpoint_keep_stock_standby_behavior(self):
        calls = self.root / "native-calls"
        for action, value, spoken in (
            ("comfort", "heat", "空调制热"),
            ("temperature", "25", "空调调整到25度"),
        ):
            self.assertEqual(self.invoke("--home-mcp-action", action, "空调", value, spoken)["status"],
                             "accepted")
        self.assertEqual(calls.read_text().splitlines(),["把空调切换到制热模式","空调调整到25度"])

    def test_stock_only_ui_and_control(self):
        extension = self.invoke("--web-action", "load")
        self.assertEqual(set(extension["options"]), {"device_scripts"})
        self.assertEqual(self.action("inventory", "家庭")["status"], "unavailable")
        self.invoke("--web-action", "login", rc=2)
        for action, name, value in (
            ("temperature", "饮水机", "100"), ("temperature", "热水器", "60.5"),
            ("open_to", "客厅窗帘", "50"), ("close_to", "卧室窗帘", "25"),
            ("raise", "晾衣架", ""), ("lower", "晾衣架", ""), ("stop", "晾衣架", ""),
            ("scene", "下雨天模式", ""),
        ):
            result = self.action(action, name, value)
            self.assertEqual(result["status"], "accepted")
            self.assertNotIn("交给小爱", result["message"])
        self.assertEqual(self.invoke("--home-mcp-action", "close_to", "窗帘", "50", "把窗帘关闭到一半")['status'], 'accepted')
        self.assertEqual(self.action("open_to", "窗帘", "101")["status"], "invalid")
        self.assertEqual(self.action("batch", "多项设备", "on\t客厅灯\t\nclose_to\t窗帘\t-1")["status"], "invalid")
        self.assertEqual((self.root / "native-calls").read_text().splitlines(), [
            "把饮水机的温度设为100度", "把热水器的温度设为60.5度", "把客厅窗帘打开到百分之50",
            "把卧室窗帘关闭到百分之25", "升起晾衣架", "降下晾衣架", "停止晾衣架",
            "执行下雨天模式", "把窗帘关闭到一半",
        ])
        (self.root / "reject-native").touch()
        self.assertEqual(self.action("off", "窗帘")["status"], "failed")

    def test_logged_out_save_and_typed_dispatch(self):
        (self.root / "mijia-source").unlink()
        worker = self.root / "apps/open-door.sh"
        worker.write_text('''#!/bin/sh
# LX06-HOME-DEVICE-ACTION: 1
# LX06-RUN: root
[ "$1" = --home-device-action ] && [ "$2" = on ] && [ "$3" = 小区门 ] && [ -z "$4" ] || exit 2
printf '%s\n' '{"code":0,"status":"accepted","message":"模拟操作。"}'
''', encoding="utf-8")
        rows = [{"id":"fixture", "fields":{"name":"小区门", "target":"open-door.sh", "kind":"打开"}},
                {"id":"register", "fields":{"name":"落地灯", "target":"unbound", "kind":"仅登记"}}]
        old = {"values":{"custom_devices":json.dumps(rows)}}
        (self.root / "settings.json").write_text(json.dumps(old))
        self.assertEqual(self.action("on", "小区门")["status"], "unavailable")
        self.assertIn("open-door.sh", [x["value"] for x in self.invoke(
            "--web-action", "load")["options"]["device_scripts"]])
        payload = json.dumps({"values":{"manual_devices":json.dumps(rows)}})
        self.invoke("--web-action", "save", payload=payload)
        self.assertEqual(json.loads(self.invoke("--web-action", "load")["values"]["manual_devices"]), rows)
        self.assertEqual(self.action("on", "小区的门")["status"], "accepted")
        self.assertEqual(self.action("off", "小区门")["status"], "unsupported")
        self.assertEqual(self.action("on", "落地灯")["status"], "unavailable")
        self.assertFalse((self.root / "native-calls").exists())
        worker.unlink()
        self.assertEqual(self.action("on", "小区门")["status"], "unavailable")


if __name__ == "__main__":
    unittest.main()
