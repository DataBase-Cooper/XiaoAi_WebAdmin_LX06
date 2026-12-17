"""Test actual shell queue transitions against a bounded fake player."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'runtime/model-adapter/online_music_mcp.sh'
FUNCTIONS = SCRIPT.read_text(encoding='utf8').split('\nif [ "${1:-}" = --official-music ]', 1)[0]


class SharedPlaylist(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        runtime = SCRIPT.parents[1]
        shared = runtime / 'doubao/src'
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.parser = Path(scratch.name) / 'catalog'
        subprocess.run([os.environ.get('CC', 'cc'), '-O2', '-Wall', '-Wextra', '-Werror',
                        '-DXZ_JSON_ENABLE_EVENTS', '-DXZ_JSON_EVENT_MAX_TOKENS=131072',
                        '-DXZ_JSON_MAX_TOKENS=16', '-I', str(shared), '-o', str(cls.parser),
                        str(runtime / 'music-provider/bili-lite/bilibili-catalog.c'),
                        str(shared / 'json.c')], check=True)

    def run_fixture(self, fixture, *args, mem_fixture=False):
        with tempfile.TemporaryDirectory() as temp:
            functions = FUNCTIONS.replace('/tmp/lx06-music-duck', '${test_root}/duck')
            functions = functions.replace('/tmp/lx06-dialog-led', '${test_root}/led')
            functions = functions.replace('/tmp/silent.flag', '${test_root}/silent.flag')
            functions = functions.replace('/bin/wakeup.sh', 'wake_mock')
            if mem_fixture:
                functions = functions.replace('/proc/sys/vm/watermark_scale_factor', '${test_root}/watermark_scale_factor')
                functions = functions.replace('/proc/sys/vm/min_free_kbytes', '${test_root}/min_free_kbytes')
                functions = functions.replace('/proc/meminfo', '${test_root}/meminfo')
            script = Path(temp) / 'fixture.sh'
            script.write_text('test_root=$1\n' + functions + '\n' + fixture, encoding='utf-8')
            proc = subprocess.run(['sh', '-e', str(script), temp, *args],
                                  capture_output=True, text=True, timeout=5)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_dialogue_yields_background_network_to_foreground_music_request(self):
        self.run_fixture(r'''
state_dir=$1
public_request_current() { [ -f "$state_dir/foreground" ] && [ "${1:-front}" = front ]; }
public_dialog_busy() { [ -f "$state_dir/dialogue" ]; }
public_background=1 public_network_allowed
touch "$state_dir/dialogue"
if public_background=1 public_network_allowed; then exit 90; fi
public_network_allowed
touch "$state_dir/foreground"
public_request=front public_network_allowed
if public_request=old public_network_allowed; then exit 91; fi
''')

    def test_running_background_catalog_yields_network_lock_to_new_song(self):
        self.run_fixture(r'''
state_dir=$1
bili_account="$state_dir/account"
printf '%s\n' 'DedeUserID=1; SESSDATA=fixture' >"$bili_account"
chmod 600 "$bili_account"
public_request_current() { [ -f "$state_dir/foreground" ] && [ "${1:-new}" = new ]; }
public_dialog_busy() { return 1; }
curl() (
    IFS= read -r header
    [ "$header" = 'header = "Cookie: DedeUserID=1; SESSDATA=fixture"' ] || exit 8
    if [ "${public_background:-0}" = 1 ]; then
        printf '%s\n' 'background started' >"$state_dir/started"
        exec sleep 15
    fi
    printf '%s\n' 'foreground response'
)
public_background=1 public_network bili_api x/web-interface/wbi/search/type &
job=$!
for attempt in 1 2 3 4 5 6 7 8 9 10; do
    [ ! -f "$state_dir/started" ] || break
    sleep .05
done
[ -f "$state_dir/started" ]
touch "$state_dir/foreground"
result=$(public_request=new public_network bili_api x/web-interface/wbi/search/type)
[ "$result" = 'foreground response' ]
result=0
wait "$job" || result=$?
[ "$result" = 5 ]
''')

    def test_full_nominal_128kbps_stream_is_not_discarded_for_rounding(self):
        self.run_fixture(r'''
bili_parser() { return 2; }
bili_api() {
    case "$1" in
        x/player/pagelist) echo pages;;
        x/player/playurl) echo play;;
        *) return 1;;
    esac
}
get() {
    case "$1:$2" in
        pages:@.code|play:@.code|play:@.data.is_preview) echo 0;;
        'pages:@.data[0].page'|'pages:@.data[0].cid') echo 1;;
        'pages:@.data[1]') [ "${multipart:-0}" = 1 ];;
        play:@.data.timelength) echo 317850;;
        'play:@.data.dash.audio[*]') printf '%s\n' standard low;;
        standard:@.id) echo 30280;;
        low:@.id) echo 30216;;
        *@.codecs) echo mp4a.40.2;;
        standard:@.bandwidth) echo 127200;;
        low:@.bandwidth) echo 67140;;
        standard:@.baseUrl) echo https://audio.bilivideo.com/complete.m4s;;
        *) return 1;;
    esac
}
[ "$(bili_resolve_audio BV0000000001 318000)" = https://audio.bilivideo.com/complete.m4s ]
! multipart=1 bili_resolve_audio BV0000000001 318000
''')

    def test_manual_skip_keeps_old_decoder_if_the_candidate_cannot_start(self):
        self.run_fixture(r'''
state_dir=$1
refill_skip=manual-skip
refill_receipt=owned
exec 9>"$state_dir/control.lock"
flock -n 9
printf '%s\n' a >"$state_dir/public-slot"
mkdir "$state_dir/public-a.pcm"
public_refill_can_commit() { return 0; }
public_pcm_prepare_job() {
    [ -d "$state_dir/public-a.pcm" ] || return 45
    return 3
}
result=0
public_start_pcm candidate b BV0000000001 318000 /pcm || result=$?
[ "$result" = 3 ] && [ -d "$state_dir/public-a.pcm" ]
''')

    def test_pcm_budget_accounts_for_the_larger_reclaim_watermark(self):
        self.run_fixture(r'''
budget() {
    printf 'MemAvailable: %s kB\nMemFree: %s kB\nCmaFree: %s kB\nSwapFree: %s kB\n' \
        "$1" "$2" "$3" "$4" >"$test_root/meminfo"
    printf '%s\n' "$5" >"$test_root/watermark_scale_factor"
    printf '%s\n' "${6:-1344}" >"$test_root/min_free_kbytes"
    public_pcm_memory_available
}
budget 25000 7000 500 4096 10
budget 23140 7100 512 9000 100
if budget 23140 7100 512 9000 10; then exit 91; fi
if budget 23140 7100 1024 9000 100; then exit 92; fi
if budget 23140 7100 512 8000 100; then exit 93; fi
if budget 22000 7100 512 9000 100; then exit 94; fi
if budget 32000 6000 100 9000 100; then exit 95; fi
budget 21440 9216 512 18504 100 3072
if budget 21440 8000 512 18504 100 3072; then exit 96; fi
if budget 21440 9216 512 12000 100 3072; then exit 97; fi
if budget 21440 9216 512 18504 10 3072; then exit 98; fi
''', mem_fixture=True)

    def test_official_song_can_defer_when_pcm_memory_admission_is_denied(self):
        self.run_fixture(r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
flock -n 9
music_trace() { :; }
bili_account_ready() { :; }
public_clear_idle_scratch() { :; }
public_request_begin() { public_request=current; }
public_request_current() { [ "$1" = current ]; }
public_search_pick() { printf '%s\n' 'exact candidate'; }
public_wait_pending() { :; }
public_read_receipt() { return 1; }
public_snapshot() { return 1; }
public_begin_pick() { return "${candidate_failure:-3}"; }
public_defer_pcm_pick() {
    [ "$public_request" = current ] && [ "$1" = 'exact candidate' ] || exit 81
    printf '%s\n' "$music_entry" >"$state_dir/retained-request"
}
music_entry=official
play_from_sources
[ "$(cat "$state_dir/retained-request")" = official ]
rm "$state_dir/retained-request"
rc=0
music_entry=mcp play_from_sources || rc=$?
[ "$rc" = 3 ] && [ ! -f "$state_dir/retained-request" ]
rc=0
candidate_failure=5 play_from_sources || rc=$?
[ "$rc" = 9 ] && [ ! -f "$state_dir/retained-request" ]
''')

    def test_skip_wait_accepts_only_its_own_committed_result(self):
        self.run_fixture(r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
flock -n 9
refill_skip=old public_skip_complete played
(
    exec 9>&-
    exec 8>"$state_dir/control.lock"
    flock 8
    refill_skip=wanted public_skip_complete unavailable
) &
worker=$!
rc=0
public_wait_skip_result wanted || rc=$?
wait "$worker"
[ "$rc" = 1 ]
''')

    def test_manual_skip_reports_title_while_preparing_and_natural_next_stays_silent(self):
        self.run_fixture(r'''
state_dir=$1
current=first index=1
music_local_choices() { printf 'id2\t1\t哔哩哔哩\t第二首\n'; }
exec 9>"$state_dir/control.lock"
flock -n 9
printf 'id1\t1\t哔哩哔哩\t第一首\n' >"$state_dir/public-queue"
printf 'id2\t1\t哔哩哔哩\t第二首\n' >>"$state_dir/public-queue"
public_start() {
    case "${refill_skip:-}" in
        wanted)
            [ ! -e "$state_dir/skip-title" ]
            public_announce_skip "$1"
            printf 'wanted\t第二首\n' | cmp - "$state_dir/skip-title"
            attempt=0
            while ! grep -q '第二首' "$state_dir/command-out"; do
                attempt=$((attempt + 1))
                [ "$attempt" -lt 20 ] || return 9
                sleep .025
            done;;
        *) [ ! -e "$state_dir/skip-title" ];;
    esac
}
public_start_next 1 2 a ordered
[ ! -e "$state_dir/skip-title" ]
(
    exec 9>"$state_dir/control.lock"
    flock 9
    refill_skip=wanted skip_entry=mcp
    public_start_next 1 2 a ordered next && public_skip_complete played
) &
worker=$!
LX06_MCP_SKIP_TITLE=1 public_wait_skip_result wanted > "$state_dir/command-out"
wait "$worker"
printf 'title\t第二首\n' | cmp - "$state_dir/command-out"
''')

    def test_pending_wait_yields_lock_and_rechecks_request(self):
        for newer in ('0', '1'):
            with self.subTest(newer=newer):
                self.run_fixture('newer='+newer+'\n'+r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
flock -n 9
until=$(( $(uptime_seconds) + 90 ))
touch "$state_dir/pending-slot" "$state_dir/public-b.m4a"
printf '%s\n' "$until" >"$state_dir/pending-until"
public_request_begin
sleep() (
    exec 9>&-
    exec 8>"$state_dir/control.lock"
    flock -n 8 || exit 21
    test -e "$state_dir/pending-slot" && test -e "$state_dir/public-b.m4a" || exit 22
    touch "$state_dir/yielded"
    rm "$state_dir/pending-slot"
    if [ "$newer" = 1 ]; then printf 'new %s %s\n' "$$" "$until" >"$state_dir/play-request"; fi
)
rc=0
public_wait_pending 4 || rc=$?
[ "$rc" = "$newer" ]
[ -f "$state_dir/yielded" ] && [ -f "$state_dir/public-b.m4a" ]
''')

    def test_live_pcm_dialogue_defers_catalog_work_without_deferring_music_control(self):
        self.run_fixture(r'''
state_dir=$1
uptime_seconds() { printf '100\n'; }
mkdir "$state_dir/public-a.pcm"
printf 'a\n' >"$state_dir/public-slot"
printf '99\n' >"$state_dir/pcm-stock-effects"
public_dialog_busy
if public_music_switch_waits; then exit 1; fi
if public_background=1 public_network_allowed; then exit 2; fi
public_network_allowed
printf '97\n' >"$state_dir/pcm-stock-effects"
if public_dialog_busy; then exit 3; fi
public_background=1 public_network_allowed
''')

    def test_foreground_eof_requires_receipt_and_rejects_pause_or_rewind(self):
        self.run_fixture(r'''
state_dir=$1
public_guard_receipt=current
uptime_millis() { echo 20000; }
printf 'current a 1 1:4096\n' >"$state_dir/current"
play_status=0 play_type=3 play_id= play_position=0
printf 'other 12000\n' >"$state_dir/ended"
if public_can_replace '1::200000' 190000 10000; then exit 21; fi
printf 'current 9999\n' >"$state_dir/ended"
if public_can_replace '1::200000' 190000 10000; then exit 22; fi
printf 'current 12000\n' >"$state_dir/ended"
public_can_replace '1::200000' 190000 10000
if public_can_replace '2::200000' 190000 10000; then exit 23; fi
play_status=1 play_duration=200000 play_position=189999
if public_can_replace '1::200000' 190000 10000; then exit 24; fi
play_status=2 play_position=190000
if public_can_replace '1::200000' 190000 10000; then exit 25; fi
''')

    def test_stock_tools_commit_receipt_and_launch_refill(self):
        self.run_fixture(r'''
state_dir=$1
scope=song
LX06_MCP_SESSION=0
stat() { echo 'unexpected stat call' >&2; return 127; }
public_start() {
    printf 'fixture audio' >"$state_dir/public-$2.m4a"
    public_submission=id-new
    play_duration=200000 play_position=800 public_started_at=5000
}
stop_refill() { :; }
note_batch() { :; }
music_stock_light() { :; }
json_init() { :; }
json_add_int() { :; }
json_add_string() { :; }
json_dump() { :; }
start_music_worker() {
    [ "$#" = 9 ] && [ "$1:$2:$3:$4:$5:$6" = '--music-public-refill:200000:800:5000:id-new:song' ] || return 1
    read -r id slot index fid <"$state_dir/current" || return 1
    [ "$id:$slot:$index" = id-new:a:1 ] || return 1
    case "$fid" in *:13) ;; *) return 1;; esac
    touch "$state_dir/launched"
}
row=$(printf 'bilibili:id\t200000\t哔哩哔哩\t题目\t歌手\tfull\tdigest')
begin_public_playlist "$row"
[ -f "$state_dir/launched" ]
public_submission=id-bad
if public_record_current b 1 2>/dev/null; then exit 20; fi
read -r id _ <"$state_dir/current"
[ "$id" = id-new ]
''')

    def test_unavailable_candidate_skips_to_next_without_restarting_current(self):
        self.run_fixture(r'''
state_dir=$1
current=current index=1
music_local_choices() { printf 'missing\nvalid\n'; }
printf 'current\n' >"$state_dir/public-queue"
printf 'current audio' >"$state_dir/public-a.m4a"
public_start() {
    printf '%s:%s\n' "$1" "$2" >>"$state_dir/attempts"
    [ "$1" = valid ]
}
public_start_next 1 1 a ordered
# Unplayable candidates do not consume a playback history slot.
[ "$next_index:$next_row:$next_slot" = '2:valid:b' ]
printf 'missing:b\nvalid:b\n' | cmp - "$state_dir/attempts"
[ "$(cat "$state_dir/public-a.m4a")" = 'current audio' ]
''')

    def test_next_tries_another_complete_copy_of_the_same_song(self):
        self.run_fixture(r'''
state_dir=$1
refill_receipt=owned
refill_skip=manual
skip_entry=mcp
bad=$(printf 'bilibili:BV0000000001\t318000\t哔哩哔哩\t黑夜问白天\t林俊杰\tfull\tbad')
good=$(printf 'bilibili:BV0000000002\t315000\t哔哩哔哩\t黑夜问白天\t林俊杰\tfull\tgood')
printf 'current\n%s\nother\n' "$bad" >"$state_dir/public-queue"
printf 'current audio' >"$state_dir/public-a.m4a"
exec 9>"$state_dir/control.lock"
flock -n 9
public_refill_can_commit() { [ ! -e "$state_dir/cancelled" ]; }
public_network() { "$@"; }
public_network_allowed() { public_refill_can_commit; }
bili_resolve_audio() { printf '64000\n'; }
bili_search() {
    [ "$1:$3:$4" = 'song:黑夜问白天:林俊杰' ] || return 5
    printf '%s\n%s\n' "$bad" "$good"
}
public_start() {
    [ -z "${public_ordered_minimum_bps:-}" ] || exit 39
    printf '%s\n' "$1" >>"$state_dir/attempts"
    [ "$2" = b ] && [ "$1" = "$good" ]
}
public_start_next 1 3 a ordered
[ "$next_index" = 2 ] && [ "$next_row" = "$good" ]
[ "$(sed -n '2p' "$state_dir/public-queue")" = "$bad" ]
public_store_queue_source "$next_index" "$next_original_row" "$next_row"
printf 'current\n%s\nother\n' "$good" | cmp - "$state_dir/public-queue"
[ "$(cat "$state_dir/public-a.m4a")" = 'current audio' ]
printf '%s\n%s\n' "$bad" "$good" | cmp - "$state_dir/attempts"

printf 'current\n%s\nother\n' "$bad" >"$state_dir/public-queue"
: >"$state_dir/attempts"
touch "$state_dir/cancelled"
rc=0
public_start_next 1 3 a ordered || rc=$?
[ "$rc" = 5 ]
[ ! -s "$state_dir/attempts" ]
''')

    def test_unconfirmed_submission_keeps_both_slots_and_never_retries(self):
        self.run_fixture(r'''
state_dir=$1
current=current index=1
music_local_choices() { printf 'late\nother\n'; }
printf 'current\nlate\nother\n' >"$state_dir/public-queue"
touch "$state_dir/public-a.m4a"
public_start() {
    printf '%s\n' "$1" >>"$state_dir/attempts"
    printf '%s\n' "$2" >"$state_dir/pending-slot"
    touch "$state_dir/public-$2.m4a"
    return 2
}
result=0
public_start_next 1 3 a ordered || result=$?
[ "$result" = 2 ]
printf 'late\n' | cmp - "$state_dir/attempts"
[ -f "$state_dir/public-a.m4a" ] && [ -f "$state_dir/public-b.m4a" ]
[ "$(cat "$state_dir/pending-slot")" = b ]
''')

    def test_loop_reuses_current_file(self):
        self.run_fixture(r'''
state_dir=$1
printf 'first\nsecond\n' >"$state_dir/public-queue"
public_start() { [ "$1:$2:$3" = 'second:b:repeat' ]; }
public_start_next 2 2 b single
[ "$next_index:$next_row:$next_slot" = '2:second:b' ]
''')

    def test_one_track_does_not_loop_in_ordered_or_shuffle(self):
        self.run_fixture(r'''
state_dir=$1
printf 'first\n' >"$state_dir/public-queue"
public_start() { touch "$state_dir/started"; }
for mode in ordered shuffle; do
    ! public_start_next 1 1 a "$mode"
done
[ ! -e "$state_dir/started" ]
''')

    def test_build_queue_retries_preempted_page_and_releases_control_lock(self):
        self.run_fixture(r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
first=$(printf 'bilibili:first\t200000\t哔哩哔哩\t十年\t陈奕迅\tfull')
printf '%s\n' "$first" >"$state_dir/public-queue"
printf 'id-first\n' >"$state_dir/playlist-id"
sleep() { :; }
public_network() {
    [ ! -e /proc/self/fd/9 ] || return 99
    printf '%s\n' "$2" >>"$state_dir/pages"
    if [ ! -e "$state_dir/interrupted" ]; then touch "$state_dir/interrupted"; return 5; fi
    "$@"
}
bili_catalog() {
    if [ "$1" = 1 ]; then
        printf 'bilibili:next\t210000\t哔哩哔哩\t浮夸\t陈奕迅\tfull\n'
    fi
}
bili_parser() { [ "$1" = --merge-shuffle ] && cat; }
public_build_queue id-first "$first" artist 十年 陈奕迅 '播放陈奕迅的十年'
printf '1\n1\n2\n3\n' | cmp - "$state_dir/pages"
[ "$(sed -n '1p' "$state_dir/public-queue")" = "$first" ]
[ "$(sed -n '2p' "$state_dir/public-queue" | cut -f4)" = 浮夸 ]
''')

    def test_skip_builds_a_usable_queue_during_stale_stock_effect(self):
        self.run_fixture(r'''
state_dir=$1
printf 'first\n' >"$state_dir/public-queue"
printf 'generation\n' >"$state_dir/playlist-id"
printf '%s\n' "$(uptime_seconds)" >"$state_dir/pcm-stock-effects"
if ! public_dialog_busy || public_dialog_busy 1; then exit 91; fi
public_background=1 public_catalog_job=1 public_network_allowed
printf '%s\n' "$(uptime_seconds)" >"$state_dir/pcm-stock-focus"
if public_background=1 public_catalog_job=1 public_network_allowed; then exit 92; fi
printf 'current request\n' >"$state_dir/skip"
public_background=1 public_catalog_job=1 public_network_allowed
bili_catalog() { [ "$1" = 1 ] && printf 'second\n'; }
bili_parser() { [ "$*" = --merge ] && cat; }
public_build_queue generation first chart 华语经典榜 '' '播放华语经典榜'
printf 'first\nsecond\n' | cmp - "$state_dir/public-queue"
''')

    def test_cached_artist_queue_keeps_requested_song_and_artist(self):
        self.run_fixture(r'''
state_dir=$1
scope=artist now=100
parser=$2
uptime_seconds() { echo "$now"; }
bili_parser() { "$parser" "$@"; }
row() { printf 'bilibili:BV%010d\t260000\t哔哩哔哩\t%s\t%s\tfull\t' "$1" "$2" "$3"; }
first=$(row 1 江南 林俊杰)
second=$(row 2 黑夜问白天 林俊杰)
other=$(row 3 枫 周杰伦)
printf '%s\n%s\n%s\n' "$first" "$second" "$other" >"$state_dir/public-queue"
public_store_artist_queue "$first"
scope=song
public_cached_artist_queue "$second" >"$state_dir/actual"
printf '%s\n%s\n' "$second" "$first" | cmp - "$state_dir/actual"
if public_cached_artist_queue "$other"; then exit 91; fi
now=1300
if public_cached_artist_queue "$second"; then exit 92; fi
''', self.parser)

    def test_lower_bandwidth_next_tries_same_song_before_known_source(self):
        self.run_fixture(r'''
state_dir=$1
printf 'opening\nnext-song\n' >"$state_dir/public-queue"
public_start() {
    printf 'start %s %s\n' "$1" "${public_preferred_bitrate:-base}" >>"$state_dir/actions"
    [ "${public_preferred_bitrate:-}" != 192000 ] || return 10
}
public_start_same_queue_song() {
    printf 'alternate %s %s\n' "$1" "${public_preferred_bitrate:-base}" >>"$state_dir/actions"
    [ "$offer" = yes ] || return 1
    next_row=better-copy
}
offer=yes
public_start_next 1 2 a ordered
[ "$next_row" = better-copy ]
printf 'start next-song 192000\nalternate next-song 192000\n' | cmp - "$state_dir/actions"
: >"$state_dir/actions"
offer=no
public_start_next 1 2 a ordered
[ "$next_row" = next-song ]
printf 'start next-song 192000\nalternate next-song 192000\nstart next-song base\n' | cmp - "$state_dir/actions"
''')

    def test_possessive_and_repeated_titles_keep_the_whole_song_name(self):
        self.run_fixture(r'''
bili_search() {
    case "$1|$2|$3|$4" in
        'song|周杰伦 最后的战役|最后的战役|周杰伦'|'search|最后的战役|最后的战役|')
            printf '%s\n' 'exact battle';;
        'song|寂寞的乐队 平凡之路|平凡之路|寂寞的乐队')
            printf '%s\n' 'exact artist';;
    esac
    return 0
}
for speech in '播放周杰伦的最后的战役' '@lx06:周杰伦的最后|战役|' '@lx06:周杰伦|最后的战役|'; do
    music_scope "$speech"
    [ "$(bili_catalog)" = 'exact battle' ]
done
for speech in '播放最后的战役' '@lx06:最后|战役|' \
    '播放最后的战役这首歌，这首歌的歌名叫最后的战役' \
    '@lx06:最后的战役这首歌这首歌的歌名叫最后|战役|'; do
    music_scope "$speech"
    [ "$(bili_catalog)" = 'exact battle' ]
done
music_scope '@lx06:周杰伦的最后的战役这首歌，这首歌叫最后|战役|'
[ "$scope|$artist|$music_title" = 'song|周杰伦|最后的战役' ]
music_scope '播放海边的歌这首歌，这首歌叫海边的歌'
[ "$scope|$artist|$music_title" = 'search||海边的歌' ]
for speech in '@lx06:寂寞的乐队|平凡之路|' '@lx06:寂寞|乐队的平凡之路|'; do
    music_scope "$speech"
    [ "$(bili_catalog)" = 'exact artist' ]
done
music_scope '播放山间之歌这首歌，这首歌叫海边的歌'
[ -z "$music_title" ]
''')

    def test_seventeen_digits_and_hanzi_use_same_exact_search(self):
        self.run_fixture(r'''
parser=$2
bili_parser() { "$parser" "$@"; }
bili_search() { printf '%s|%s|%s|%s\n' "$1" "$2" "$3" "$4"; }
for title in 17岁 17歲 十七岁 十七歲; do
    music_scope "我要听刘德华的$title"
    [ "$(bili_catalog)" = 'song|刘德华 十七岁|十七岁|刘德华' ]
done
music_scope '@lx06:劉德華|17歲|'
[ "$(bili_catalog)" = 'song|劉德華 十七岁|十七岁|劉德華' ]
music_scope '我要听1001夜'
[ "$(bili_catalog)" = 'search|一千零一夜|一千零一夜|' ]
''', self.parser)

    def test_numeric_queries_use_original_digits_if_normalized_query_has_no_results(self):
        self.run_fixture(r'''
parser=$2
bili_parser() { "$parser" "$@"; }
bili_search() {
    case "$1|$2|$3|$4" in
        'song|刘德华 十七岁|十七岁|刘德华'|'search|一千零一夜|一千零一夜|') return 0;;
        'song|刘德华 17岁|十七岁|刘德华'|'search|1001夜|一千零一夜|') printf 'exact\n';;
        *) return 4;;
    esac
}
music_scope '我要听刘德华的17岁'
[ "$(bili_catalog)" = exact ]
music_scope '来首1001夜'
[ "$(bili_catalog)" = exact ]
''', self.parser)

    def test_first_play_prefers_a_high_quality_copy_before_standard_quality(self):
        self.run_fixture(r'''
state_dir=$1
scope=song
artist=刘德华
row() { printf 'bilibili:%s\t200000\t哔哩哔哩\t十七岁\t刘德华\tfull\tdigest\n' "$1"; }
rows=$(row standard; row high)
public_start() {
    id=${1%%"$tab"*}
    printf '%s:%s\n' "$id" "${public_preferred_bitrate:-standard}" >>"$state_dir/choices"
    case "$id:${public_preferred_bitrate:-}:$high_available" in
        bilibili:standard:192000:*) return 10;;
        bilibili:high:192000:no) return 1;;
    esac
    public_submission=id-new
    play_duration=200000 play_position=800 public_started_at=5000
}
public_commit_slot() { :; }
public_clear_slot() { :; }
public_begin_queue() { :; }
stop_refill() { :; }
start_music_worker() { :; }
music_stock_light() { :; }
json_init() { :; }
json_add_int() { :; }
json_add_string() { :; }
json_dump() { :; }
high_available=yes
begin_public_playlist "$rows"
printf 'bilibili:standard:192000\nbilibili:high:192000\n' | cmp - "$state_dir/choices"
: >"$state_dir/choices"
high_available=no
begin_public_playlist "$rows"
printf 'bilibili:standard:192000\nbilibili:high:192000\nbilibili:standard:standard\n' | cmp - "$state_dir/choices"
''')

    def test_same_song_ranks_all_bounded_matching_copies_by_validated_bitrate(self):
        self.run_fixture(r'''
row() { printf 'bilibili:BV%010d\t200000\t哔哩哔哩\t十七岁\t刘德华\tfull\tdigest\n' "$1"; }
public_network_allowed() { :; }
bili_resolve_audio() {
    [ "$2:$3" = 200000:rate ] || return 3
    case "$1" in
        BV0000000001) printf '224000\n';;
        BV0000000002) printf '319000\n';;
        BV0000000003) printf '188000\n';;
        *) return 5;;
    esac
}
rows=$(row 1; row 2; row 3; row 4)
[ "$(public_rank_song_rows "$rows")" = "$(row 2; row 1; row 3; row 4)" ]
''')

    def test_known_homophone_is_only_tried_after_exact_and_for_requested_artist(self):
        self.run_fixture(r'''
bili_search() {
    case "$3:$4" in
        风:周杰伦) [ "$has_exact" != yes ] || printf 'exact\n';;
        枫:周杰伦) printf 'corrected\n';;
        风:陈奕迅) :;;
        *) exit 44;;
    esac
}
music_scope '我要听周杰伦的风'
[ "$(has_exact=yes bili_catalog)" = exact ]
[ "$(has_exact=no bili_catalog)" = corrected ]
music_scope '我要听陈奕迅的风'
[ -z "$(bili_catalog)" ]
''')

    def test_four_unavailable_tracks_skip_to_next_playable_and_stop_at_new_request(self):
        self.run_fixture(r'''
state_dir=$1
printf 'first\nbad1\nbad2\nbad3\nbad4\ngood\n' >"$state_dir/public-queue"
public_start() {
    printf '%s\n' "$1" >>"$state_dir/attempts"
    [ "$1" != "${cancel_at:-}" ] || return 5
    [ "$1" = good ]
}
public_clear_slot() { :; }
public_start_next 1 6 a ordered
[ "$next_index:$next_row" = '6:good' ]
printf 'bad1\nbad2\nbad3\nbad4\ngood\n' | cmp - "$state_dir/attempts"
: >"$state_dir/attempts"
cancel_at=bad2
rc=0
public_start_next 1 6 a ordered || rc=$?
[ "$rc" = 5 ]
printf 'bad1\nbad2\n' | cmp - "$state_dir/attempts"
''')

    def test_explicit_title_miss_releases_managed_player_without_touching_stock(self):
        self.run_fixture(r'''
state_dir=$1
music_entry=mcp
scope=song
selection=你的大表哥
exec 9>"$state_dir/control.lock"
flock 9
mkdir "$state_dir/public-a.pcm"
printf 'a\n' >"$state_dir/public-slot"
printf 'test-playlist\n' >"$state_dir/playlist-id"
printf 'opening\nnext\n' >"$state_dir/public-queue"
printf 'request\n' >"$state_dir/play-request"
public_clear_slot() { [ ! -d "$state_dir/public-$1.pcm" ] || rmdir "$state_dir/public-$1.pcm"; }
public_clear_idle_scratch() { :; }
public_lane_stop() { :; }
stop_refill() { printf 'stopped\n' >"$state_dir/worker"; }
stop_player() { printf 'unexpected\n' >"$state_dir/stock"; }
music_stock_light() { :; }
wake_mock() { :; }
out=$(public_missing_title)
[ "$out" = '{"code":1,"message":"我听到的是「你的大表哥」，没找到对应的歌曲。"}' ]
[ ! -e "$state_dir/public-a.pcm" ] && [ ! -e "$state_dir/public-queue" ]
[ ! -e "$state_dir/playlist-id" ] && [ ! -e "$state_dir/play-request" ]
[ -f "$state_dir/worker" ] && [ ! -e "$state_dir/stock" ]
''')

    def test_artist_fallback_runs_after_catalog_copies_deduplicate(self):
        self.run_fixture(r'''
state_dir=$1
parser=$2
exec 9>"$state_dir/control.lock"
row() { printf 'bilibili:BV%010d\t266000\t哔哩哔哩\t%s\t周杰伦\tfull\t\n' "$1" "$2"; }
ranked_row() { printf '%s\t100\t0\n' "$(row "$1" "$2")"; }
first=$(row 1 晴天)
printf '%s\n' "$first" >"$state_dir/public-queue"
printf 'id-first\n' >"$state_dir/playlist-id"
public_network() { "$@"; }
bili_catalog() { if [ "$1" = 1 ]; then ranked_row 2 晴天; fi; }
bili_search() {
    [ "$1:$3:$4:$5" = 'page-artist::周杰伦:1' ] || return 23
    ranked_row 3 花海
}
bili_parser() { "$parser" "$@"; }
public_build_queue id-first "$first" artist 晴天 周杰伦 '播放周杰伦的晴天'
{ row 1 晴天; row 3 花海; } | cmp - "$state_dir/public-queue"
''', str(self.parser))

    def test_build_queue_preserves_current_queue_on_empty_error_or_race(self):
        for scenario in ('empty', 'error', 'new-generation', 'already-expanded', 'pending'):
            with self.subTest(scenario=scenario):
                self.run_fixture(f'scenario={scenario}\n' + r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
printf 'id-first\n' >"$state_dir/playlist-id"
printf 'first\n' >"$state_dir/public-queue"
cp "$state_dir/public-queue" "$state_dir/expected"
sleep() { :; }
public_network() { "$@"; }
bili_catalog() {
    [ "$1" = 1 ] || return 0
    case "$scenario" in
        empty) return 0;;
        error) return 4;;
        new-generation) printf 'other\n' >"$state_dir/playlist-id";;
        already-expanded)
            printf 'first\nother-track\n' >"$state_dir/expected"
            cp "$state_dir/expected" "$state_dir/public-queue";;
        pending) touch "$state_dir/pending-slot";;
    esac
    printf 'next\n'
}
bili_parser() { [ "$*" = --merge ] && cat; }
public_build_queue id-first first chart 抖音热歌 '' '播放抖音热歌'
cmp "$state_dir/expected" "$state_dir/public-queue"
set -- "$state_dir"/catalog.*
[ ! -e "$1" ]
''')

    def test_refill_handles_stock_paused_status_at_bilibili_eof(self):
        for scenario in ('playing-to-paused', 'paused-end', 'idle-after-end',
                         'last-track', 'mid-track-pause', 'already-paused',
                         'rewound', 'foreign', 'new-receipt', 'changed-after-stage',
                         'memory-recovers', 'memory-stop'):
            with self.subTest(scenario=scenario):
                self.run_fixture('scenario='+scenario+'\n'+r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
printf 'a\n' >"$state_dir/public-slot"
printf 'id-first a 1 123:100\n' >"$state_dir/current"
printf audio >"$state_dir/public-a.m4a"
printf 'bilibili:first\t269504\t哔哩哔哩\t晴天\t-\tfull\n' >"$state_dir/public-queue"
if [ "$scenario" != last-track ]; then
    printf 'bilibili:next\t260000\t哔哩哔哩\t下一首\t-\tfull\n' >>"$state_dir/public-queue"
fi
tick=0
sleep() {
    [ "$1" = 0.5 ] || return 0
    tick=$((tick + 1))
    case "$scenario" in
        memory-recovers|memory-stop)
            if [ -f "$state_dir/memory-deferred" ]; then
                [ -s "$state_dir/public-queue" ] && [ ! -e "$state_dir/stopped" ] || exit 97
                if [ "$scenario" = memory-stop ]; then
                    rm -f "$state_dir/public-slot"
                fi
            fi
            [ "$tick" -lt 16 ] || exit 98
            return 0;;
    esac
    [ "$tick" -lt 8 ] && return 0
    case "$scenario" in mid-track-pause|already-paused) exit 0;; *) exit 91;; esac
}
uptime_millis() { echo $((10000 + 500 * tick)); }
music_stock_light() {
    if [ "$tick" -ge 2 ] && [ "$1" = 269504 ]; then exit 90; fi
    return 0
}
public_snapshot() {
    play_status=2 play_type=3 play_id= play_duration=269504 play_position=269504
    case "$scenario:$tick" in
        playing-to-paused:1) play_status=1; play_position=269000;;
        playing-to-paused:2) play_status=1;;
        mid-track-pause:*) play_position=269000;;
        already-paused:1) play_position=269000;;
        rewound:4) play_position=268000;;
        foreign:4|changed-after-stage:7) play_id=42;;
        new-receipt:4) printf 'replacement a 1 123:100\n' >"$state_dir/current";;
        idle-after-end:7) play_status=0;;
    esac
    return 0
}
stop_player() { touch "$state_dir/stopped"; echo ok; }
get() { [ "$1" = ok ] && echo 0; }
stopped_status() { :; }
status() { [ -f "$state_dir/stopped" ] && echo idle; }
player_fields() { play_status=0 play_type=3; }
public_start_next() {
    case "$scenario" in last-track|mid-track-pause|already-paused|rewound|foreign|new-receipt) exit 92;; esac
    [ "$*" = '1 2 a ordered next' ] && [ "$public_proven_eof" = 1 ] || exit 93
    case "$scenario" in
        memory-recovers|memory-stop)
            if [ ! -e "$state_dir/memory-deferred" ]; then
                printf '%s\n' "$tick" >"$state_dir/memory-deferred"
                return 3
            fi
            read -r deferred <"$state_dir/memory-deferred"
            [ "$scenario" = memory-recovers ] && [ "$((tick-deferred))" -ge 6 ] || exit 99
            [ ! -e "$state_dir/stopped" ] || exit 100
            touch "$state_dir/advanced"
            exit 0;;
    esac
    # Recheck against the real replacement guard, as after staging a download.
    tick=7
    public_refill_can_commit || exit 94
    if [ "$scenario" = changed-after-stage ]; then
        if public_prepare_player; then exit 95; fi
        exit 0
    fi
    public_prepare_player || exit 96
    touch "$state_dir/advanced"
    exit 0
}
(public_refill 269504 268600 10000 id-first)
case "$scenario" in
    last-track) [ -f "$state_dir/stopped" ] && [ ! -e "$state_dir/public-a.m4a" ] && [ ! -e "$state_dir/public-slot" ];;
    idle-after-end) [ -f "$state_dir/advanced" ] && [ ! -f "$state_dir/stopped" ];;
    playing-to-paused|paused-end) [ -f "$state_dir/advanced" ] && [ -f "$state_dir/stopped" ];;
    memory-recovers) [ -f "$state_dir/memory-deferred" ] && [ -f "$state_dir/advanced" ] && [ ! -e "$state_dir/stopped" ];;
    memory-stop) [ -f "$state_dir/memory-deferred" ] && [ ! -e "$state_dir/advanced" ] && [ ! -e "$state_dir/stopped" ];;
    foreign) [ ! -f "$state_dir/advanced" ] && [ ! -f "$state_dir/stopped" ] && [ ! -e "$state_dir/public-a.m4a" ];;
    *) [ ! -f "$state_dir/advanced" ] && [ ! -f "$state_dir/stopped" ] && [ -f "$state_dir/public-a.m4a" ];;
esac
''')

    def test_terminal_cache_cleanup_rechecks_player_and_owner(self):
        for change in ('terminal', 'idle', 'pause', 'rewind', 'unknown', 'new-request'):
            with self.subTest(change=change):
                self.run_fixture('change='+change+'\n'+r'''
state_dir=$1
printf 'a\n' >"$state_dir/public-slot"
touch "$state_dir/public-a.m4a"
public_proven_eof=1 public_guard_key=1::200000 public_guard_position=200000 public_guard_stamp=10000 count=0
public_refill_can_commit() { [ "$count:$change" != '1:new-request' ]; }
public_snapshot() {
    count=$((count + 1))
    play_status=1 play_type=3 play_id= play_position=200000 play_duration=200000
    [ "$count" = 2 ] || return 0
    case "$change" in
        idle) play_status=0;;
        pause) play_status=2;;
        rewind) play_position=199999;;
        unknown) play_type=;;
    esac
}
stop_player() { touch "$state_dir/stopped"; echo ok; }
get() { [ "$1" = ok ] && echo 0; }
public_reclaim_stopped_cache() { rm "$state_dir/public-slot" "$state_dir/public-a.m4a"; }
music_stock_light() { [ "$1" = off ]; }
case "$change" in
    terminal|idle|pause)
        public_finish_eof a
        [ ! -e "$state_dir/public-a.m4a" ]
        if [ "$change" = idle ]; then [ ! -e "$state_dir/stopped" ]; else [ -e "$state_dir/stopped" ]; fi;;
    *)
        if public_finish_eof a; then exit 20; fi
        [ ! -e "$state_dir/stopped" ] && [ -e "$state_dir/public-a.m4a" ];;
esac
''')

    def test_late_playlist_adopts_confirmed_progress_and_reclaims_old_slot(self):
        self.run_fixture(r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
printf 'a\n' >"$state_dir/public-slot"
printf 'b\n' >"$state_dir/pending-slot"
printf 'submission-b\n' >"$state_dir/pending-id"
printf '%s\n' "$(( $(uptime_seconds) + 30 ))" >"$state_dir/pending-until"
printf 'bilibili:id\t273000\t哔哩哔哩\t题目\t歌手\tfull\tdigest\nmore\n' >"$state_dir/pending-queue"
printf audio >"$state_dir/public-a.m4a"
printf audio >"$state_dir/public-b.m4a"
sleep() { :; }
exec 8<"$state_dir/public-b.m4a"
pidof() { [ "$1" = mediaplayer ] && printf '%s\n' "$$"; }
play_position=0
status() { echo '{}'; }
player_fields() {
    play_status=1 play_type=3 play_id=
    play_position=$((play_position + 700))
    play_duration=269760
}
music_stock_light() { :; }
public_refill() {
    [ "$1:$2" = '269760:1400' ]
    [ "$(cat "$state_dir/public-slot")" = b ]
    [ "$#" = 8 ] && [ "$(wc -l <"$state_dir/public-queue")" -eq 1 ]
    [ ! -e "$state_dir/public-a.m4a" ] && [ -e "$state_dir/public-b.m4a" ]
    [ ! -e "$state_dir/pending-slot" ] && [ ! -e "$state_dir/pending-queue" ] && [ ! -e "$state_dir/pending-id" ]
}
public_recover_playlist b submission-b
''')

    def test_late_confirmation_keeps_empty_tsv_field_for_real_catalog_merge(self):
        runtime = SCRIPT.parents[1]
        shared = runtime / 'doubao/src'
        with tempfile.TemporaryDirectory() as temp:
            parser = Path(temp) / 'bilibili-catalog'
            subprocess.run([os.environ.get('CC', 'cc'), '-O2', '-DXZ_JSON_ENABLE_EVENTS',
                            '-DXZ_JSON_EVENT_MAX_TOKENS=131072', '-DXZ_JSON_MAX_TOKENS=16',
                            '-I', shared, '-o', parser,
                            runtime / 'music-provider/bili-lite/bilibili-catalog.c', shared / 'json.c'], check=True)
            self.run_fixture(r'''
state_dir=$1
parser=$2
exec 9>"$state_dir/control.lock"
printf 'bilibili:BV0000000001\t200000\t哔哩哔哩\t十年\t陈奕迅\tfull\t\n' >"$state_dir/pending-queue"
cp "$state_dir/pending-queue" "$state_dir/expected-first"
printf '%s\n' artist '陈奕迅的歌' 陈奕迅 '播放陈奕迅的歌' >"$state_dir/pending-scope"
public_complete_pending() { flock -n 9; public_submission=$3; }
public_commit_slot() { public_clear_pending; }
music_stock_light() { :; }
play_duration=200000 play_position=700 public_started_at=1
bili_catalog() {
    if [ "$1" = 1 ]; then
        printf 'bilibili:BV0000000002\t210000\t哔哩哔哩\t浮夸\t陈奕迅\tfull\t\t100\t0\n'
    fi
}
bili_parser() { "$parser" "$@"; }
public_refill() { public_build_queue "$4" "$(sed -n '1p' "$state_dir/public-queue")" "$5" "$6" "$7" "$8"; }
public_recover_playlist b submission-b
sed -n '1p' "$state_dir/public-queue" | cmp "$state_dir/expected-first" -
[ "$(sed -n '2p' "$state_dir/public-queue" | cut -f4,5)" = "$(printf '浮夸\t陈奕迅')" ]
''', parser)

    def test_stale_recovery_cannot_adopt_a_reused_slot(self):
        self.run_fixture(r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
printf 'b\n' >"$state_dir/pending-slot"
printf 'new-submission\n' >"$state_dir/pending-id"
printf '30\n' >"$state_dir/pending-until"
printf 'replacement queue\n' >"$state_dir/pending-queue"
printf audio >"$state_dir/public-b.m4a"
uptime_seconds() { echo 31; }
sleep() { :; }
public_confirm_progress() { exit 20; }
status() { exit 22; }
if public_recover_playlist b cancelled-submission; then exit 21; fi
[ "$(cat "$state_dir/pending-queue")" = 'replacement queue' ]
[ -s "$state_dir/public-b.m4a" ] && [ ! -e "$state_dir/refill-exit" ]
[ ! -e "$state_dir/public-queue" ]
''')

    def test_repeated_slot_handoffs_keep_only_the_confirmed_track(self):
        self.run_fixture(r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
flock -n 9
music_trace() { printf '%s\n' "$1" >>"$state_dir/traces"; }
printf audio >"$state_dir/public-a.m4a"
public_submission=id-a
public_commit_slot a 1
round=0
for slot in b a b b a; do
    round=$((round + 1))
    printf 'audio-%s' "$round" >"$state_dir/public-$slot.m4a"
    public_submission=id-$round
    printf '%s\n' "$slot" >"$state_dir/pending-slot"
    public_commit_slot "$slot" "$round"
    read -r id current index _ <"$state_dir/current"
    [ "$id:$current:$index" = "id-$round:$slot:$round" ]
    [ "$(cat "$state_dir/public-slot")" = "$slot" ]
    [ ! -e "$state_dir/pending-slot" ]
    set -- "$state_dir"/public-*.m4a
    [ "$#:$1" = "1:$state_dir/public-$slot.m4a" ]
done
[ "$(grep -c '^slot-released$' "$state_dir/traces")" = 4 ]
''')

    def test_timed_out_recovery_releases_files_only_when_idle(self):
        for condition in ('idle', 'paused', 'playing', 'unknown', 'dialogue'):
            with self.subTest(condition=condition):
                self.run_fixture('condition='+condition+'\n'+r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
printf 'a\n' >"$state_dir/public-slot"
printf 'b\n' >"$state_dir/pending-slot"
printf 'submission-b\n' >"$state_dir/pending-id"
printf '30\n' >"$state_dir/pending-until"
printf 'bilibili:id\t200000\t哔哩哔哩\t题目\t歌手\tfull\tdigest\n' >"$state_dir/pending-queue"
touch "$state_dir/public-a.m4a" "$state_dir/public-b.m4a" "$state_dir/read-count"
uptime_seconds() { echo 31; }
sleep() { :; }
status() {
    printf 'read\n' >>"$state_dir/read-count"
    case "$condition" in
        idle) echo 3;;
        paused) echo 2;;
        playing) echo 1;;
        unknown) return 1;;
        *) return 22;;
    esac
}
player_fields() { play_status=$1; play_type=; }
music_trace() { printf '%s\n' "$1" >"$state_dir/trace"; }
music_stock_light() { printf '%s\n' "$1" >"$state_dir/light"; }
if [ "$condition" = dialogue ]; then
    mkdir "$state_dir/duck"
    touch "$state_dir/duck/stock-levels"
fi
if public_recover_playlist b submission-b; then exit 21; fi
if [ "$condition" = idle ]; then
    [ "$(wc -l <"$state_dir/read-count")" = 2 ]
    [ ! -e "$state_dir/public-a.m4a" ] && [ ! -e "$state_dir/public-b.m4a" ]
    [ ! -e "$state_dir/pending-slot" ] && [ ! -e "$state_dir/pending-queue" ]
    [ "$(cat "$state_dir/trace")" = pending-released ]
    [ "$(cat "$state_dir/light")" = off ]
else
    [ -e "$state_dir/public-a.m4a" ] && [ -e "$state_dir/public-b.m4a" ]
    [ -e "$state_dir/pending-slot" ] && [ ! -e "$state_dir/light" ]
fi
''')

    def test_status_loss_exits_without_unlinking_audio(self):
        self.run_fixture(r'''
state_dir=$1
echo music >"$state_dir/owner"
exec 9>"$state_dir/control.lock"
printf 'first\n' >"$state_dir/public-queue"
printf 'a\n' >"$state_dir/public-slot"
printf 'id-first a 1 123:100\n' >"$state_dir/current"
touch "$state_dir/public-a.m4a"
sleep() { :; }
status() { return 7; }
result=0
public_refill 200000 2000 10 id-first || result=$?
[ "$result" = 1 ]
[ -f "$state_dir/public-a.m4a" ] && [ -f "$state_dir/public-queue" ]
[ "$(cut -d ' ' -f2 "$state_dir/refill-exit")" = status-unavailable ]
''')

    def test_zero_duration_does_not_invalidate_owned_skip(self):
        for scenario in ('recover', 'recover-paused', 'timeout', 'foreign'):
            with self.subTest(scenario=scenario):
                self.run_fixture('scenario='+scenario+'\n'+r'''
state_dir=$1
echo music >"$state_dir/owner"
bili_track_cache_dir=$state_dir
exec 9>"$state_dir/control.lock"
printf 'a\n' >"$state_dir/public-slot"
printf 'id-first a 1 123:100\n' >"$state_dir/current"
printf 'id-first skip-1 999999999\n' >"$state_dir/skip"
touch "$state_dir/public-a.m4a"
printf 'bilibili:first\t200000\t哔哩哔哩\t晴天\t-\tfull\n' >"$state_dir/public-queue"
printf 'bilibili:next\t200000\t哔哩哔哩\t下一首\t-\tfull\n' >>"$state_dir/public-queue"
tick=0
sleep() { tick=$((tick+1)); [ "$tick" -le 8 ] || exit 91; }
uptime_millis() {
    case "$scenario" in timeout) echo $((tick*50000));; *) echo $((10000 + tick*500));; esac
}
uptime_seconds() { echo 12; }
public_dialog_busy() { return 1; }
music_stock_light() { :; }
public_snapshot() {
    play_status=1 play_type=3 play_id= play_duration=200000 play_position=3000
    if [ "$tick" -le 2 ] || [ "$scenario" = timeout ]; then
        play_duration=0 play_position=0
        [ "$scenario" != recover-paused ] || play_status=2
    elif [ "$scenario" = foreign ]; then play_id=42
    fi
    return 0
}
public_start_next() {
    [ "$scenario" = recover ] || [ "$scenario" = recover-paused ] || exit 92
    [ "$*" = '1 2 a ordered next' ] && [ "$refill_receipt:$refill_skip" = id-first:skip-1 ] || exit 93
    public_refill_can_commit || exit 94
    next_row=next next_index=2 next_slot=b
    public_submission=id-next public_started_at=11500
    return 0
}
public_commit_slot() {
    [ "$*:$public_submission" = 'b 2:id-next' ] || exit 95
    touch "$state_dir/advanced"
}
if [ "$scenario" = recover ] || [ "$scenario" = recover-paused ]; then
    (sleep() { tick=$((tick+1)); [ "$tick" -le 3 ] || exit 0; }
     public_refill 200000 2000 10000 id-first)
    [ -f "$state_dir/advanced" ] && [ ! -f "$state_dir/skip" ]
else
    result=0
    public_refill 200000 2000 10000 id-first || result=$?
    reason=$(cut -d ' ' -f2 "$state_dir/refill-exit")
    case "$scenario" in
        timeout) [ "$result:$reason" = 1:unidentified-player ];;
        foreign) [ "$result:$reason" = 0:foreign-track ];;
    esac
    [ ! -f "$state_dir/advanced" ]
fi
case "$scenario" in
    foreign) [ ! -e "$state_dir/public-a.m4a" ] && [ ! -e "$state_dir/public-queue" ] && [ ! -e "$state_dir/skip" ];;
    timeout) [ -f "$state_dir/public-a.m4a" ] && [ -f "$state_dir/public-queue" ] && [ -f "$state_dir/skip" ];;
    *) [ -f "$state_dir/public-a.m4a" ] && [ -f "$state_dir/public-queue" ];;
esac
''')

    def test_refill_cannot_submit_after_control_during_download(self):
        for change in ('stop', 'new-song', 'mode', 'skip', 'pending', 'dialog'):
            with self.subTest(change=change):
                self.run_fixture('change=' + change + r'''
state_dir=$1
exec 9>"$state_dir/control.lock"
flock -n 9
refill_receipt=id-first
refill_mode=ordered:ordered
printf 'id-first a 1 123:100\n' >"$state_dir/current"
printf 'playing audio' >"$state_dir/public-a.m4a"
printf 'retained audio' >"$state_dir/public-b.m4a"
public_download_limit() { echo 1000; }
public_dialog_busy() { [ -f "$state_dir/dialog" ]; }
public_read_mode() { queue_mode=ordered queue_resume=ordered; [ ! -f "$state_dir/changed-mode" ] || queue_mode=single; }
bili_fetch_audio() {
    (
        exec 9>&-
        exec 8>"$state_dir/control.lock"
        flock -n 8 || exit 20
        case "$change" in
            stop) rm "$state_dir/current";;
            new-song) printf 'id-new b 1 234:100\n' >"$state_dir/current";;
            mode) touch "$state_dir/changed-mode";;
            skip) touch "$state_dir/skip";;
            pending) touch "$state_dir/pending-slot";;
            dialog) touch "$state_dir/dialog";;
        esac
        touch "$state_dir/control-accepted"
    ) || exit 21
    printf 'downloaded audio' >"$3"
}
row=$(printf 'bilibili:id\t200000\t哔哩哔哩\t题目\t歌手\tfull\tdigest')
result=0
public_start "$row" b || result=$?
[ "$result" = 5 ]
[ -f "$state_dir/control-accepted" ]
[ "$(cat "$state_dir/public-a.m4a")" = 'playing audio' ]
[ "$(cat "$state_dir/public-b.m4a")" = 'retained audio' ]
set -- "$state_dir"/refill.*
[ ! -e "$1" ]
''')

    def test_playlist_selects_next_at_play_time_and_ignores_old_prefetch(self):
        self.run_fixture(r'''
state_dir=$1
current=current index=1
music_local_choices() { printf 'correct\n'; }
printf 'first a 1 inode\n' >"$state_dir/current"
printf 'current\ncorrect\nold-prefetch\n' >"$state_dir/public-queue"
printf 'first ordered:ordered 3 old-prefetch 200000\n' >"$state_dir/prepared"
printf 'old audio' >"$state_dir/prepared.m4a"
! command -v public_prepare_next
public_start() { [ "$1:$2" = correct:b ]; }
public_start_next 1 3 a ordered
[ "$next_index:$next_row" = 2:correct ]
public_clear_prepared
[ ! -e "$state_dir/prepared" ] && [ ! -e "$state_dir/prepared.m4a" ]
''')

    def test_audio_source_cache_reuses_exact_tracks_and_refreshes_stale_urls(self):
        self.run_fixture(r'''
state_dir=$1
now=100
uptime_seconds() { printf '%s\n' "$now"; }
public_network_allowed() { :; }
bili_resolve_audio() {
    printf '%s\n' "$1" >>"$state_dir/resolved"
    printf 'https://audio.bilivideo.com/%s-%s.m4s\n' "$1" "$2"
}
bili_download_audio() {
    printf '%s\n' "$4" >>"$state_dir/downloaded"
    if [ -f "$state_dir/fail-once" ]; then rm "$state_dir/fail-once"; return 1; fi
}
bili_fetch_audio BV0000000001 200000 "$state_dir/one" 1000000
bili_fetch_audio BV0000000002 210000 "$state_dir/two" 1000000
bili_fetch_audio BV0000000001 200000 "$state_dir/one" 1000000
[ "$(wc -l <"$state_dir/resolved")" = 2 ]
touch "$state_dir/fail-once"
bili_fetch_audio BV0000000001 200000 "$state_dir/one" 1000000
[ "$(wc -l <"$state_dir/resolved")" = 3 ]
now=701
bili_fetch_audio BV0000000001 200000 "$state_dir/one" 1000000
[ "$(wc -l <"$state_dir/resolved")" = 4 ]
''')

    def test_reselect_retries_live_search_after_empty_and_never_reuses_old_queue(self):
        self.run_fixture(r'''
state_dir=$1
scope=song
artist=林俊杰
selection=林俊杰的江南
public_request=request
public_request_current() { [ "$1" = request ]; }
public_network() { "$@"; }
old=$(catalog_line bilibili:BV0000000001 240000 哔哩哔哩 江南 林俊杰)
fresh=$(catalog_line bilibili:BV0000000002 264000 哔哩哔哩 江南 林俊杰)
printf '%s\n' "$old" >"$state_dir/public-queue"
printf 'BV0000000001 240000 110\nhttps://audio.bilivideo.com/track.m4s\n' >"$state_dir/bili-source.1"
uptime_seconds() { printf '100\n'; }
bili_catalog() {
    printf 'live\n' >>"$state_dir/searches"
    if [ "${empty_only:-0}" != 1 ] && [ "$(wc -l <"$state_dir/searches")" = 2 ]; then
        printf '%s\n' "$fresh"
    fi
}
[ "$(public_search_pick)" = "$fresh" ]
[ "$(wc -l <"$state_dir/searches")" = 2 ]
[ -s "$state_dir/trace-catalog-search-retry" ]
rm -f "$state_dir/trace-catalog-found"
[ -z "$(empty_only=1 public_search_pick)" ]
[ "$(wc -l <"$state_dir/searches")" = 4 ]
[ ! -e "$state_dir/trace-catalog-found" ]
[ "$(cat "$state_dir/public-queue")" = "$old" ]
''')

    def test_manual_replacement_detects_tight_budget_before_download(self):
        self.run_fixture(r'''
refill_skip=request
public_download_limit() { printf '1048576\n'; }
public_replacement_needs_room 240000
if public_replacement_needs_room 90000; then exit 3; fi
refill_skip=
if public_replacement_needs_room 240000; then exit 4; fi
deferred_receipt=old-receipt
public_replacement_needs_room 240000
''')

    def test_staged_switch_keeps_old_file_until_commit_and_budget_fallback_checks_tts(self):
        self.run_fixture(r'''
state_dir=$1
public_request=new-pick
deferred_receipt=old-receipt
printf 'a\n' >"$state_dir/public-slot"
printf 'old-queue\n' >"$state_dir/public-queue"
printf 'old-audio' >"$state_dir/public-a.m4a"
printf 'old-receipt\n' >"$state_dir/current"
public_request_current() { [ "$1" = new-pick ]; }
public_snapshot() {
    play_status=1 play_type=3 play_id= play_position=10000 play_duration=200000
    if [ -e "$state_dir/speech" ]; then play_type=1; fi
    if [ -e "$state_dir/stopped" ]; then play_status=0; fi
}
public_player_holds_slot() {
    [ "$1" = a ] && [ ! -e "$state_dir/stopped" ]
}
stop_player() { touch "$state_dir/stopped"; return 1; }
stopped_status() { [ -e "$state_dir/stopped" ]; }
uptime_millis() { echo 1000; }
touch "$state_dir/speech"
! public_make_room_for_pick
[ ! -f "$state_dir/stopped" ] && [ -s "$state_dir/public-queue" ]
rm -f "$state_dir/speech"
public_wait_idle_guard && public_prepare_player
[ -f "$state_dir/stopped" ] && [ -s "$state_dir/public-a.m4a" ]
rm "$state_dir/stopped"
public_make_room_for_pick
[ -f "$state_dir/stopped" ] && [ ! -e "$state_dir/public-a.m4a" ] &&
    [ -s "$state_dir/public-queue" ] && [ -s "$state_dir/current" ]
printf 'old audio' >"$state_dir/public-a.m4a"
rm "$state_dir/stopped"
refill_receipt=old-receipt
public_refill_can_commit() { :; }
if public_make_room_for_pick; then exit 5; fi
[ -s "$state_dir/public-a.m4a" ]
refill_skip=manual-request
public_wait_idle_guard && public_make_room_for_pick
[ -f "$state_dir/stopped" ] && [ ! -e "$state_dir/public-a.m4a" ] &&
    [ -s "$state_dir/public-queue" ] && [ -s "$state_dir/current" ]
''')

    def test_new_pick_stops_only_the_owned_music_and_frees_it(self):
        self.run_fixture(r'''
state_dir=$1
deferred_receipt=first public_request=next
printf 'first\n' >"$state_dir/current"
printf 'a\n' >"$state_dir/public-slot"
printf 'old audio\n' >"$state_dir/public-a.m4a"
touch "$state_dir/skip" "$state_dir/ended"
public_request_current() { [ "$1" = next ]; }
public_snapshot() {
    play_status=1 play_type=1 play_id= play_position=10000 play_duration=200000
    [ ! -e "$state_dir/music" ] || play_type=3
    [ ! -e "$state_dir/released" ] || play_status=0
}
public_player_holds_slot() { [ "$1" = a ] && [ ! -e "$state_dir/released" ]; }
stop_player() { touch "$state_dir/released"; }
stopped_status() { [ -f "$state_dir/released" ]; }
uptime_millis() { echo 1000; }
if public_stop_owned_for_new_pick; then exit 91; fi
[ ! -e "$state_dir/released" ] && [ -s "$state_dir/public-a.m4a" ]
touch "$state_dir/music"
mkdir "$state_dir/public-a.pcm"
if public_stop_owned_for_new_pick; then exit 92; fi
[ ! -e "$state_dir/released" ] && [ -d "$state_dir/public-a.pcm" ]
rmdir "$state_dir/public-a.pcm"
public_stop_owned_for_new_pick
[ -f "$state_dir/released" ] && [ ! -e "$state_dir/public-a.m4a" ]
[ ! -e "$state_dir/skip" ] && [ ! -e "$state_dir/ended" ]
''')

    def test_refill_rebases_after_dialogue_only_for_the_same_open_file(self):
        for same_file in ('same', 'other'):
            with self.subTest(same_file=same_file):
                self.run_fixture(r'''
state_dir=$1
same_file=$2
exec 9>"$state_dir/control.lock"
printf 'a\n' >"$state_dir/public-slot"
printf 'old-receipt a 1 file\n' >"$state_dir/current"
printf 'bilibili:id\t200000\t哔哩哔哩\tTitle\tArtist\tfull\n' >"$state_dir/public-queue"
tick=0
sleep() {
    tick=$((tick+1))
    [ "$tick" -lt 2 ] || rm -f "$state_dir/public-slot"
}
public_refill_still_owns() { [ -f "$state_dir/public-slot" ]; }
public_request_current() { return 1; }
public_dialog_busy() { return 1; }
music_ring_start() { :; }
music_stock_light() { printf '%s\n' "$1" >>"$state_dir/light"; }
public_snapshot() { play_status=1 play_type=3 play_id= play_position=1000 play_duration=201000; }
public_player_holds_slot() { [ "$1:$same_file" = a:same ]; }
uptime_millis() { echo 2000; }
public_refill 200000 15400 1500 old-receipt
if [ "$same_file" = same ]; then
    [ -f "$state_dir/trace-refill-rebased" ] &&
        [ "$(cat "$state_dir/light")" = 1000 ] &&
        [ ! -e "$state_dir/refill-exit" ]
else
    [ ! -e "$state_dir/trace-refill-rebased" ] &&
        grep -q 'track-changed' "$state_dir/refill-exit"
fi
''', same_file)

    def test_pending_expiry_requires_two_idle_reads_and_removes_pending_queue(self):
        self.run_fixture(r'''
state_dir=$1
printf 'b\n' >"$state_dir/pending-slot"
printf '30\n' >"$state_dir/pending-until"
touch "$state_dir/pending-queue" "$state_dir/public-b.m4a"
sleep() { :; }
uptime_seconds() { echo "$clock"; }
status() { printf '%s\n' "${observed:-3}"; }
player_fields() { play_status=$1; play_type=; }
clock=29
if public_expire_pending; then exit 21; fi
[ -e "$state_dir/public-b.m4a" ]
clock=31 observed=2
if public_expire_pending; then exit 22; fi
[ -e "$state_dir/public-b.m4a" ]
observed=3
public_expire_pending
[ ! -e "$state_dir/pending-slot" ] && [ ! -e "$state_dir/pending-queue" ]
[ ! -e "$state_dir/public-b.m4a" ]
''')


    def test_stock_gain_release_does_not_touch_dialogue_mixer_or_led(self):
        self.run_fixture(r'''
mkdir "$1/duck"
touch "$1/duck/stock-levels"
echo 1 >"$1/silent.flag"
ubus() {
    printf '%s\n' "$*" >>"$test_root/led-calls"
    [ "$*" = '-t 1 call led status' ] && echo status
}
jsonfilter() { cat; }
get() { echo "$effect"; }
wake_mock() { printf '%s\n' "$*" >>"$test_root/wake-calls"; }
effect=1
music_stock_light gain-only
[ ! -e "$1/wake-calls" ]
effect=14
music_stock_light gain-only
[ "$(cat "$1/wake-calls")" = '--lx06-music-stock idle' ]
touch "$1/duck/levels"
music_stock_light gain-only
[ "$(cat "$1/wake-calls")" = '--lx06-music-stock idle' ]
printf '%s\n' '-t 1 call led status' '-t 1 call led status' | cmp - "$1/led-calls"
''')

    def test_cache_survives_a_player_or_dialogue_transition_between_reads(self):
        for transition in ('playing', 'paused', 'unreadable', 'ducked', 'stopped'):
            with self.subTest(transition=transition):
                self.run_fixture('transition='+transition+'\n'+r'''
state_dir=$1
mkdir "$1/duck"
printf 'a\n' >"$1/public-slot"
touch "$1/public-a.m4a" "$1/public-queue"
status() {
    printf '.\n' >>"$state_dir/reads"
    [ ! -f "$state_dir/second" ] && { echo 0; return; }
    case "$transition" in
        playing) echo 1;;
        paused) echo 2;;
        unreadable) return 1;;
        *) echo 3;;
    esac
}
player_fields() { play_status=$1; play_type=3; }
sleep() {
    [ "$1" = 0.25 ] || exit 24
    touch "$state_dir/second"
    if [ "$transition" = ducked ]; then touch "$state_dir/duck/stock-levels"; fi
}
public_reclaim_stopped_cache a
if [ "$transition" = stopped ]; then
    [ ! -e "$1/public-a.m4a" ] && [ ! -e "$1/public-queue" ]
else
    [ -e "$1/public-a.m4a" ] && [ -e "$1/public-queue" ]
fi
if [ "$transition" = ducked ]; then [ "$(wc -l <"$1/reads")" -eq 1 ];
else [ "$(wc -l <"$1/reads")" -eq 2 ]; fi
''')


if __name__ == '__main__':
    unittest.main()
