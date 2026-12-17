"""Offline verification of the shipped music script. All network inputs are fixtures."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/examples/user-scripts/V20261213-rc130/online_music_mcp.sh"


class MusicReleaseQuality(unittest.TestCase):
    def test_manifest_and_cache_order_without_probing(self):
        runtime = ROOT / "runtime"
        shared = runtime / "doubao/src"
        with tempfile.TemporaryDirectory() as td:
            parser = Path(td) / "parser"
            subprocess.run([os.environ.get("CC", "cc"), "-O2", "-DXZ_JSON_ENABLE_EVENTS",
                            "-DXZ_JSON_EVENT_MAX_TOKENS=131072", "-DXZ_JSON_MAX_TOKENS=16",
                            "-I", str(shared), "-o", parser,
                            runtime / "music-provider/bili-lite/bilibili-catalog.c", shared / "json.c"],
                           check=True)
            script = SCRIPT.read_text(encoding="utf-8")
            part = script[script.index("set -e\nmusic_entry"):script.index('if [ "${1:-}" = --official-music')]
            fixture = r"""
state_dir=$PWD
get(){ [ "$2" = '@.code' ] && printf '%s' "$1" | python3 -c 'import sys,json;print(json.load(sys.stdin)["code"])'; }
bili_parser(){ ./parser "$@"; }

music_log(){ echo "$*" >> events; }
bili_cache_cid_for_bv(){ return 1; }
bili_in_cooldown(){ return 1; }
bili_api(){
    echo "$1" >> calls
    case "$1" in
        x/player/playurl) cat manifest;;
        *) return 1;;
    esac
}
row(){ printf 'bilibili:BV000000000%s\t267000\t哔哩哔哩\t泡沫\t邓紫棋\tfull\t\n' "$1"; }
printf '%s\n' '{"code":0,"data":{"timelength":267000,"is_preview":false,"dash":{"audio":[{"id":30216,"bandwidth":64000,"codecs":"mp4a.40.2","baseUrl":"https://t.bilivideo.com/low.m4s"},{"id":30280,"bandwidth":129000,"codecs":"mp4a.40.2","baseUrl":"https://t.bilivideo.com/normal.m4s"},{"id":30232,"bandwidth":192000,"codecs":"mp4a.40.2","baseUrl":"https://t.bilivideo.com/best.m4s"},{"id":30280,"bandwidth":420000,"codecs":"mp4a.40.2","baseUrl":"https://invalid.example/reject.m4s"}]}}}' >manifest
out=$(bili_resolve_audio BV0000000003 267000 '' 3123)
[ "$out" = "$(printf '%s\n' https://t.bilivideo.com/best.m4s https://t.bilivideo.com/normal.m4s https://t.bilivideo.com/low.m4s)" ]
grep -q 192000 events
bili_note_audio_rate BV0000000001 267000 64000
bili_note_audio_rate BV0000000002 267000 129000
printf 'BV0000000004\t267000\t500000\t1\n' >>"$state_dir/bili-rates.tsv"
rows=$(row 4;row 1;row 2;row 3)
[ "$(public_rank_song_rows "$rows")" = "$(row 3;row 2;row 4;row 1)" ]
[ "$(wc -l <calls)" = 1 ]
sed -i 's/"is_preview":false/"is_preview":true/' manifest
if bili_resolve_audio BV0000000003 267000 '' 3123 >/dev/null;then exit 2;fi
[ "$(wc -l <calls)" = 2 ]
echo PASS-BILI
"""
            result = subprocess.run(["sh", "-s", "test"], cwd=td, text=True, input=part + fixture,
                                    capture_output=True, timeout=10, check=True)
            self.assertIn("PASS-BILI", result.stdout)


if __name__ == "__main__":
    unittest.main()
