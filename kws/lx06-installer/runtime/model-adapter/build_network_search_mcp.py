#!/usr/bin/env python3
"""Build the single network search extension for the current LX06 firmware."""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import build_time_mcp as calendar
import build_web_mcps as web
from mcp_channel_words import channel_shell, OFFICIAL_STREAM


RULES = (
    "^.*(天气|气温|下雨|降雨|下雪|降雪|带伞|打伞|降温|冷不冷|热不热|几度|多少度).*$,"
    "^.*(几点|报时|当前时间|现在时间|什么时间|日期|几月几|几号|星期几|周几|礼拜几|农历|阴历|公历|"
    "阳历|万年历|黄历|宜忌|冲煞|节气|星座|时辰|闰月|闰年|干支|生肖|春节|清明|端午|中秋|"
    "冬至|元旦|什么节日|什么日子|哪天过年).*$,"
    "^.*(新闻|头条|热点|热搜|要闻|最新消息|大事|价格|多少钱|行情|报价|币价|金价|汇率|股价|比分|赛果|比赛结果).*$,"
    "^.*("
    "路况|航班|赛程|票房|股市|实时|最新|限行|余票|台风|空气质量|近况).*$"
)


def settings():
    fields = [
        {"name":"mcp_route","label":"调用方式","type":"select","default":"ai","options":["local","ai"],"optionLabels":["本地直连","云端 AI 判断"]},
        {"name": "weather_city", "env": "WEATHER_CITY", "label": "天气默认城市", "type": "text",
         "maxBytes": 64, "default": "北京", "placeholder": "例如遵义。问句中说出城市时优先使用。"},
        {"name": "official_news", "env": "OFFICIAL_NEWS", "label": "小爱网络搜索（打开小爱也会用该插件）",
         "type": "checkbox", "widget": "switch", "default": "false"},
        {"name": "network_cache_seconds", "env": "NETWORK_CACHE_SECONDS", "label": "缓存时间（秒）",
         "type": "number", "min": 600, "max": 604800, "step": 1, "format": "integer", "default": "600"},
        {"name": "mcp_channel_words", "label": "通道词（MCP / 小爱共用）", "type": "textarea",
         "maxBytes": 760, "default": RULES, "placeholder": "常用说法已内置，可用逗号分隔添加。留空关闭。"},
    ]
    return {
        "version": 1, "title": "网络搜索",
        "description": "查天气可以说「查询北京天气预报」或「明天会下雨吗」，听新闻说「今天有什么新闻」，查时间说「现在几点」。不说城市时用下方默认城市。「播放」「我要听」「来一首」用于点歌，查天气请用「查询」或「播报」。使用小爱同学时请打开「小爱网络搜索」。",
        "load": "load", "fields": fields,
        "actions": [
            {"id": "load", "label": "读取配置", "fields": []},
            {"id": "save", "label": "保存配置", "fields": [f["name"] for f in fields]},
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"V\d{8}-rc[1-9]\d*", args.version) or len(RULES.encode()) > 760:
        parser.error("Invalid script version or channel rules exceed the device limit")

    with tempfile.TemporaryDirectory(prefix="lx06-network-search-") as tmp:
        work = Path(tmp)
        web.OUT_DIR = work
        helper = work / "mcp-web-tool"
        web.build_arm(web.ROOT / "mcp-web-tool.c", helper, max_json_tokens=4096)
        _, web_hash, emit, _ = web.make_payload_fn(helper.read_bytes())
        (work / "time_tables.h").write_text(calendar.generate_tables(), encoding="utf-8")
        (work / "mcp-time-tool.c").write_text(calendar.C_SOURCE, encoding="utf-8")
        calendar_helper, _ = calendar.build_arm_calendar(work)
        _, calendar_hash, calendar_emit, _ = web.make_payload_fn(calendar_helper.read_bytes())
        extension = settings()

    template = Path(__file__).with_name("network-search-mcp.sh.tpl").read_text(encoding="utf-8")
    replacements = {
        "VERSION": args.version, "CHANNEL_WORDS": RULES,
        "SCHEMA": json.dumps(extension, ensure_ascii=False, separators=(",", ":")),
        "WEB_EMIT": emit.replace("emit_helper_gz", "emit_web_gz", 1).rstrip(),
        "WEB_SHA": web_hash, "CALENDAR_SHA": calendar_hash,
        "CALENDAR_EMIT": calendar_emit.replace("emit_helper_gz", "emit_calendar_gz", 1).rstrip(),
        "CHANNEL_MATCHER": channel_shell().strip(), "OFFICIAL_STREAM": OFFICIAL_STREAM.strip(),
    }
    result = re.sub(r"@([A-Z_]+)@", lambda m: replacements[m[1]], template)
    # Xiaozhi and Doubao inspect only the first KiB of each provider.
    header = result.partition("# LX06-EXTENSION-BEGIN")[0].encode()
    if len(header) > 1024 or not header.endswith(b"\n"):
        parser.error("MCP metadata exceeds the 1024-byte provider header")
    subprocess.run(["sh", "-n"], input=result.encode(), check=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(result.encode())
    args.output.chmod(0o755)


if __name__ == "__main__":
    main()
