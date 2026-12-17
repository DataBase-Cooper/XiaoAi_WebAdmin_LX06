"""Run 100 ordered mixed requests through the production adapter with fake devices."""
from concurrent.futures import ThreadPoolExecutor
import json
import random
import unittest

import test_mijia_mcp


DEVICE_CASES = (
    ("打开客厅灯", ("打开客厅灯",), None),
    ("把客厅灯调成黄色", ("把客厅灯调成黄色",), None),
    ("客厅灯调到最亮", ("客厅灯调到最亮",), None),
    ("切换到投顶模式", ("切换到投影模式",), None),
    ("打开回家模式", ("打开回家模式",), None),
    ("进入离家模式", ("进入离家模式",), None),
    ("打开玻璃门", ("门禁脚本",), None),
    ("主卧空调的状态是什么", ("主卧空调现在是什么状态",), "主卧空调"),
    ("查询客厅洞灯状态", ("客厅洞灯现在是什么状态",), "客厅洞灯"),
    ("主卧灯是开着还是关着的", ("主卧灯是开着还是关着的",), "主卧灯"),
    ("打开门厅的所有灯", ("打开门厅的所有灯",), None),
    ("关闭门厅的所有灯", ("关闭门厅的所有灯",), None),
    ("打开客厅动灯", ("打开客厅洞灯",), None),
    ("把客厅空调切换到制热模式", ("把客厅空调切换到制热模式",), None),
)


def combinations():
    source = random.Random(166)
    cases = set()
    for index in range(100):
        length = 2 + index % 4
        while True:
            actions = tuple(source.sample(DEVICE_CASES, length))
            if actions not in cases:
                cases.add(actions)
                break
        items = list(actions)
        items.insert(index % (length + 1), ("讲个笑话", ("讲个笑话",) if index % 5 == 0 else (),
                                            "这是小爱的笑话" if index % 5 == 0 else None))
        items.insert((index * 3) % (length + 2), ("查个天气", ("查个天气",) if index % 2 == 0 else (),
                                                "今天阴转多云" if index % 2 == 0 else None))
        yield index + 1, items


class MixedMatrixTest(unittest.TestCase):
    def test_ordered_routes(self):
        def run(case):
            index, items = case
            fixture = test_mijia_mcp.ManualDevicesTest()
            try:
                fixture.setUp()
                root = fixture.root
                door = root / "apps/fixture-entry.sh"
                door.write_text(
                    "#!/bin/sh\n# LX06-HOME-DEVICE-ACTION: 1\n# LX06-HOME-DEVICE-PHRASE: 1\n"
                    '# LX06-RUN: root\n[ "$1:$2" = "--home-device-phrase:打开玻璃门" ] || exit 2\n'
                    "printf '%s\\n' '门禁脚本' >>native-calls\n"
                    """printf '%s\\n' '{"code":0,"status":"accepted"}'\n"""
                )
                rows = [
                    {"id": "door", "fields": {"name": "打开玻璃门", "target": door.name}},
                    {"id": "light", "fields": {"name": "打开客厅洞灯,打开客厅动灯", "target": "native"}},
                    {"id": "room-scene", "fields": {"name": "切换到投影模式,切换到投顶模式", "target": "native"}},
                    {"id": "home-scene", "fields": {"name": "打开回家模式", "target": "native"}},
                    {"id": "away-scene", "fields": {"name": "进入离家模式", "target": "native"}},
                ]
                for phrase, calls, answer in items:
                    if phrase in ("查个天气", "讲个笑话") and calls:
                        rows.append({"id": "weather" if phrase == "查个天气" else "joke",
                                     "fields": {"name": phrase, "target": "native_query" if phrase == "查个天气" else "native"}})
                (root / "settings.json").write_text(json.dumps(
                    {"values": {"manual_devices": json.dumps(rows, ensure_ascii=False)}}, ensure_ascii=False))
                (root / "native-devices.json").write_text(json.dumps(
                    {name: {"power": False} for name in ("主卧灯", "客厅洞灯", "主卧空调", "客厅空调")},
                    ensure_ascii=False))
                (root / "native-answer").write_text("今天阴转多云。这是小爱的笑话。")
                utterance = "，".join(phrase for phrase, _, _ in items)
                if index % 2 == 0:
                    utterance = utterance.replace("查个天气，主卧空调的状态是什么", "查个天气主卧空调的状态是什么")
                    utterance = utterance.replace("打开客厅灯，主卧空调的状态是什么", "打开客厅灯主卧空调的状态是什么")
                result = fixture.invoke("--home-mcp-action", "native", "当前房间", utterance, utterance)
                expected = [sent for _, calls, _ in items for sent in calls]
                actual = (root / "native-calls").read_text().splitlines()
                self.assertEqual(actual, expected, (index, utterance))
                self.assertEqual(result["code"], 0, (index, utterance, result))
                queries = result.get("query_message", "")
                positions = []
                for number, (_, _, answer) in enumerate(items, 1):
                    if not answer:
                        continue
                    key = f"第{number}项查询："
                    offset = queries.find(key)
                    self.assertGreaterEqual(offset, 0, (index, utterance, queries))
                    start = offset + len(key)
                    self.assertIn(answer, queries[start:].split(" 第", 1)[0], (index, utterance, queries))
                    positions.append(offset)
                self.assertEqual(queries.count("项查询："), len(positions), (index, utterance, queries))
                self.assertEqual(positions, sorted(positions))
            finally:
                fixture.doCleanups()

        with ThreadPoolExecutor(max_workers=4) as workers:
            errors = []
            for future in [workers.submit(run, case) for case in combinations()]:
                try:
                    future.result()
                except Exception as error:
                    errors.append(str(error))
        self.assertFalse(errors, "\n".join(errors[:12]))


if __name__ == "__main__":
    unittest.main(defaultTest="MixedMatrixTest")
