"""Offline regression. Set LX06_TEST_ARM_ROOT and LX06_TEST_BUSYBOX for target ABI tests."""
import base64, hashlib, io, json, os, re, subprocess, tarfile, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = Path(os.getenv("LX06_MEDIA_SCRIPTS", ROOT/"runtime/model-adapter")).resolve()
ARM = os.getenv("LX06_TEST_ARM_ROOT")
BOX = os.getenv("LX06_TEST_BUSYBOX")
story = (BASE/"kids_story_mcp.sh").read_text()
music = (BASE/"online_music_mcp.sh").read_text()

def row(i,name,stamp=100,uid="987654321012345678",author="示例"):
    return f"bilibili:BV{i:010}\t180000\t哔哩哔哩\t{name}\t{author}\tfull\t0\t{stamp}\t{uid}"

def bundle(script):
    data=base64.b64decode("".join(re.findall("^# data (.*)$",script,re.M)),validate=True)
    assert hashlib.sha256(data).hexdigest()==re.search("^bundled_music_sha=(.*)$",script,re.M)[1]
    return data

SETUP=r"""
state_dir=$PWD
bili_track_cache_dir=$PWD
bili_track_cache=$PWD/cache
story_played_log=$PWD/played
music_source_priority_mode(){ echo "$mode_test"; }
mode_test=bili_first
music_random_seed(){ echo 77; }
music_log(){ echo "$*" >> events; }
music_trace(){ :; }
bili_in_cooldown(){ return 1; }
douyin_in_cooldown(){ return 1; }
douyin_account_ready(){ :; }
bili_account_ready(){ :; }
story_skip_played_enabled(){ :; }
public_dialog_busy(){ return 1; }
get(){ return 1; }
scope=story selection=小猪佩奇 from_cache=0 public_submission=first
page_extra=
refill_receipt=first
echo 'first a 1 pcm:11' >current
echo a > public-slot
exec 9>control.lock
"""
class Continuation(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d=Path(temp.name)

    def shell(self,script,code,**env):
        marker='if [ "$'+'{1:-}" = '+('--mcp-tool' if script==story else '--official-music')
        funcs=script[:script.index(marker)]
        prefix=""
        if BOX:
            prefix='awk(){ qemu-arm-static -L "'+str(Path(ARM).resolve())+'" "'+str(Path(BOX).resolve())+'" awk "$@"; }\n'
        (self.d/'run.sh').write_text(funcs+prefix+SETUP+code)
        r=subprocess.run(['sh','run.sh'],cwd=self.d,capture_output=True,text=True,timeout=90 if BOX else 20,env={**os.environ,**env})
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertNotIn('syntax error',r.stderr)
        return r.stdout.rstrip('\n')

    def test_media_requests_release_keeper_for_immediate_controls(self):
        for src in (music, story):
            # Both paths use chrome-fetch. A surviving worker makes Keeper
            # reject the next official music control with EBUSY.
            self.assertIn('get --site bilibili --url', src)
            self.assertIn('get --site douyin --url', src)
            self.assertNotIn('--keepalive', src)

    def test_stop_cannot_skip_active_lane_or_revive_refill(self):
        for src in (music,story):
            out=self.shell(src,r"""
mkdir public-a.pcm public-b.pcm
echo b >public-slot
echo first >playlist-id
echo skip >skip
public_request_begin(){ echo fence >play-request; }
public_clear_slot(){ echo "clear $1"; test "$1" = b; }
public_reclaim_old_tasks(){ echo reclaim; }
public_teardown_music(){ echo teardown; }
public_stop_media || echo unconfirmed
test ! -e current && test ! -e playlist-id && test ! -e skip && test ! -e play-request
rmdir public-a.pcm public-b.pcm
""")
            self.assertEqual(out.splitlines(),['clear b','clear a','reclaim','clear b','clear a','unconfirmed'])

    def test_stop_during_preflight_or_native_pending(self):
        for src in (music,story):
            out=self.shell(src,r"""
rm -f public-slot
public_request_begin(){ :; }
public_reclaim_old_tasks(){ rm -f pending-slot; }
public_teardown_music(){ echo teardown; }
stock_aux_active(){ test "$aux" = 1; }
stop_player(){ echo stopped >>calls; echo ok; }
stopped_status(){ :; }
get(){ echo 0; }
aux=0
public_stop_media
test ! -e calls
echo a >pending-slot
public_stop_media
aux=1; echo b >public-slot
public_stop_media
cat calls; rm calls
""")
            self.assertEqual(out.splitlines(),['teardown']*3+['stopped'])

    def test_busy_stop_follows_only_the_same_request(self):
        for src in (music,story):
            out=self.shell(src,r"""
echo 'first 1' >request-owner
official_token=test:1:2:3~first
flock(){ n=$((n+1)); [ "$n" -gt 46 ]; }
sleep(){ :; }
n=0
public_control_lock && echo "acquired $n"
echo 'second 2' >request-owner
public_control_lock || echo "stale $?"
flock(){ echo 'third 3' >request-owner; }
rm -f current skip
public_wait_skip_result old || echo "cancelled $?"
""")
            self.assertEqual(out.splitlines(),['acquired 47','stale 2','cancelled 4'])

    def test_arm_bundle_integrity(self):
        self.assertEqual(bundle(story),bundle(music))
        for s in (story,music):
            subprocess.run(['sh','-n'],input=s,text=True,check=True)
            spec=json.loads(s.splitlines()[17][2:])
            for f in spec['fields']:
                if isinstance(f.get('default'),str) and 'maxBytes' in f:
                    self.assertLessEqual(len(f['default'].encode()),f['maxBytes'],f['name'])

    def parse(self,dy,titles,mode='story-cat',query='儿童故事'):
        name='douyin-helper' if dy else 'bilibili-catalog'
        binary=self.d/name
        with tarfile.open(fileobj=io.BytesIO(bundle(story))) as tar:
            binary.write_bytes(tar.extractfile(next(n for n in tar if Path(n.name).name==name)).read())
        binary.chmod(0o700)
        uid='987654321012345678'
        if dy:
            data=dict(status_code=0,aweme_list=[dict(aweme_id=str(1234567890123456000+i),desc=t,
                 author=dict(nickname='示例',uid=uid),create_time=1790000000+i,music=dict(author='配乐作者'),
                 video=dict(duration=192000,bit_rate_audio=[dict(audio_meta=dict(bitrate=128000,
                 url_list=['https://v1.douyinvod.com/test.m4a']))])) for i,(t,kind) in enumerate(titles)])
            args=['parse-search',mode,query,'-',str(self.d)]
        else:
            data=dict(code=0,data=dict(result=[dict(bvid='BV%010d'%i,typename=kind,title=t,tag='睡前',
                 duration='03:12',author='示例',mid=int(uid),pubdate=1790000000+i,play=10) for i,(t,kind) in enumerate(titles)]))
            args=[mode,query,'']
        r=subprocess.run(['qemu-arm-static','-L',str(Path(ARM).resolve()),str(binary),*args],
          input=json.dumps(data,ensure_ascii=False),text=True,capture_output=True,cwd=self.d,
          env={**os.environ,'LX06_STORY_ROWS':'1'},timeout=10)
        self.assertEqual(r.returncode,1 if dy and mode=="song" else 0,r.stderr)
        return r.stdout.splitlines()

    @unittest.skipUnless(ARM,"requires speaker armhf sysroot")
    def test_real_parsers(self):
        cases=[('儿童故事《小马过河》','儿童'),('周杰伦《晴天》官方MV','MV'),('《小星星》儿童歌曲MV','MV'),
          ('《童话》光良原唱','音乐综合'),('《小幸运》原唱','音乐综合'),('宝宝巴士儿歌《两只老虎》','MV'),
          ('睡前故事《小猪佩奇》第十七集','少儿'),('睡前故事《小星星》主题曲','儿童'),('小猪佩奇十八集','儿童')]
        for dy in (False,True):
            with self.subTest(dy=dy):
                got=self.parse(dy,cases)
                self.assertEqual(len(got),3,got)
                for s in got:
                    cells=s.split('\t')
                    self.assertEqual(cells[4],'示例')
                    self.assertEqual(cells[8],'987654321012345678')
                    self.assertIn(int(cells[7]),[1790000000,1790000006,1790000008])
                self.assertIn('十七集',''.join(got))
                self.assertEqual(self.shell(story,'printf "%s\\n" "$ROWS" | story_plan adjacent "$BASE" 1 | cut -f4',
                 ROWS='\n'.join(got),BASE=row(21,'小猪佩奇16集').replace('哔哩哔哩','抖音' if dy else '哔哩哔哩')),
                 '睡前故事《小猪佩奇》第十七集')
                self.assertFalse(self.parse(dy,[('儿童故事《小马过河》','音乐综合')],'song','小马过河'))

    def test_sequence_and_fallback(self):
        r=self.shell(story,r"""
story_plan query "$BASE" 1 </dev/null
printf '%s\n' "$ROWS" | story_plan adjacent "$BASE" 1
printf '%s\n' "$ROWS" | story_plan fresh "$BASE" 1
printf '%s\n' "$ROWS" | story_plan start "" 1
printf '%s\n' "$ROWS" | story_plan start "小猪佩奇第十七集" 1
""",BASE=row(1,"小猪佩奇16集"),ROWS='\n'.join([row(2,"小猪佩奇18集"),row(3,'小猪佩奇第17集',uid="987654321012345679"),
         row(4,"小猪佩奇第十七集"),row(5,"儿歌小猪佩奇17集"),row(6,"新故事第1集"),row(7,"其他故事第17集")]))
        self.assertEqual(r.splitlines(),['小猪佩奇第17集',row(4,'小猪佩奇第十七集'),row(6,'新故事第1集'),
            row(6,'新故事第1集'),row(3,'小猪佩奇第17集',uid="987654321012345679"),row(4,"小猪佩奇第十七集")])

    def test_author_time(self):
        rows=[row(2,'旧故事',99),row(3,'远故事',120),row(4,'近故事',105),row(5,'冒名故事',101,'3'),row(6,'异系列第5集',102)]
        self.assertEqual(self.shell(story,'printf "%s\\n" "$ROWS" | story_plan adjacent "$BASE" 1',
          ROWS='\n'.join(rows),BASE=row(1,'今天的故事')),rows[2])

    def test_numbered_request_and_page_reuse(self):
        r=self.shell(story,r"""
story_scope "播放小猪佩奇第十六集"
[ "$scope" = story ]
music_numeral_variants_clean(){ echo "$1"; }
story_bili_search(){ echo x >>calls; printf '%s\n' "$ROWS"; }
public_start(){ :; }
public_finish_started_track(){ story_initial_queue "$1" "$2"; }
found=$(story_bili_catalog)
begin_public_playlist "$found"
[ "$(wc -l <calls)" = 1 ]
""",ROWS='\n'.join([row(3,'小猪佩奇18集'),row(2,'小猪佩奇17集'),row(1,'小猪佩奇16集')]))
        self.assertEqual(r.splitlines(),[row(1,'小猪佩奇16集'),row(2,'小猪佩奇17集')])

    def test_douyin_numbered_story_single_parse_and_lock_scope(self):
        # Exercise a large streaming response with a real pipe and an isolated
        # provider. A numbered request already has the entire category page.
        parser = self.d/'douyin-helper'
        parser.write_text('''#!/bin/sh
case "$1" in
sign|urlencode) echo test;;
parse-search)
    wc -c >> calls
    printf '%s\\n' "$ROWS";;
*) exit 1;;
esac
''')
        parser.chmod(0o700)
        fetch = self.d/'chrome-fetch'
        fetch.write_text('#!/bin/sh\nhead -c 600000 /dev/zero\n')
        fetch.chmod(0o700)
        r=self.shell(story,r"""
public_network_allowed(){ :; }
music_provider_release(){ echo "$PWD"; }
music_numeral_variants_clean(){ echo "$1"; }
music_search_pace(){ :; }
douyin_auth_expired(){ return 1; }
douyin_account="$PWD/fake"
echo dummy > "$douyin_account"
scope=story selection=小猪佩奇第16集
found=$(public_network story_douyin_catalog) || exit 5
[ "$(wc -l <calls)" = 1 ] && [ "$(cat calls)" -eq 600000 ] || exit 6
flock -n 9 && flock -n network.lock true && flock -n douyin-request.lock true || exit 7
[ ! -e page.XXXXXXXX ] || exit 8
printf '%s\n' "$found"
""", ROWS='\n'.join([row(2,'小猪佩奇17集'),row(1,'小猪佩奇16集')]))
        self.assertEqual(r.splitlines(),[row(1,'小猪佩奇16集'),'#story-page',
                                        row(2,'小猪佩奇17集'),row(1,'小猪佩奇16集')])
        self.assertFalse(list(self.d.glob('page.*')))

    def test_merged_header_registers_both_tools(self):
        import sys
        adapter=ROOT/'runtime/model-adapter'
        subprocess.run([sys.executable, str(adapter/'build_combined_media.py'), str(self.d),
                        '--version', 'V20261217-rc160'], check=True, capture_output=True)
        head=(self.d/'online_music_mcp.sh').read_bytes()[:1024]
        # The fielded account readers require the two lines to be adjacent.
        pair=b'# LX06-COMBINED-MEDIA: 1\n# LX06-MCP-TOOL: self.story.playback\n'
        self.assertIn(pair,head)
        self.assertIn(b'# LX06-MEDIA-SEARCH: 1\n',head)
        src=(adapter/'account-mcp.sh').read_text()
        reader=src[src.index('account_mcp_list()'):src.index('account_mcp_find_kind()')]
        reader=reader.replace('/data/lx06/apps/',str(self.d)+'/')
        for data, expected in ((head,['music','story']),
                               (head.replace(pair,pair.replace(b'\n#',b'\n# Other: 1\n#')),['music','story']),
                               (head.replace(pair,b''),['music'])):
            (self.d/'online_music_mcp.sh').write_bytes(data)
            result=subprocess.run(['sh','-c',reader+'\naccount_mcp_enabled_scripts(){ echo online_music_mcp.sh; }\naccount_mcp_list'],
                                    text=True,check=True,capture_output=True)
            self.assertEqual([line.split('=',1)[0] for line in result.stdout.splitlines()],expected)

    def test_previous_and_repeat_modes(self):
        got=self.shell(music,r"""
scope=song
public_begin_queue "$BASE"
music_commit_choice 2 "$NEXT"
echo 1 >history
public_start(){ printf '%s\n' "$1"|cut -f4; }
public_pcm_binary(){ :; }
public_start_next 2 2 b ordered previous
public_start_next 2 2 b single next
public_start_next 2 2 b shuffle replay
[ ! -e music-skips-v1.tsv ]
""",BASE=row(1,'晴天'),NEXT=row(2,'下雨天'))
        self.assertEqual(got.splitlines(),['晴天','下雨天','下雨天'])

    def test_same_title_start_commands(self):
        selections = self.shell(music, '''
for q in '播放春天的故事' '@lx06:春天|故事|' '请给我播放春天的故事' '我要听春天的故事' '播放晴天' '播放小猪佩奇第16集'; do
    music_scope "$q"
    echo "$selection"
done
''')
        self.assertEqual(selections.splitlines(), ['春天的故事']*4 + ['晴天', '小猪佩奇第16集'])
        selections = self.shell(story, '''
for q in '请给我讲晴天' '讲小猪佩奇第16集'; do
    story_scope "$q"
    echo "$scope $selection"
done
''')
        self.assertEqual(selections.splitlines(), ['story 晴天', 'story 小猪佩奇第16集'])

    def test_story_commands(self):
        words='下一集 下一级 讲下一集 下一期 换一个故事 下一个故事 播放下一集 听下一集 换一集'
        self.assertEqual(self.shell(story,'for w in '+words+'; do story_classify_dispatch "$w。"; done').splitlines(),['next']*len(words.split()))

    def test_story_list(self):
        output=self.shell(story,r"""
echo music >owner
echo previous >playlist-id
echo oldsong >public-queue
tracks=$(story_initial_queue "$BASE" "$IGNORED")
public_begin_queue "$tracks"
! public_playlist_owns previous || exit 9
[ "$(cat owner)" = story ]
[ "$(wc -l <public-queue)" = 1 ]
story_bili_search(){ echo "$2" >> searches; printf '%s\n' "$NEXT"; }
public_build_queue first "$BASE" 1 first
cat searches
public_start(){ printf '%s\n' "$1"; }
public_start_next 1 2 a shuffle
! public_start_next 2 2 b shuffle || exit 7
echo music >owner
! public_refill_still_owns || exit 8
! public_playlist_owns first || exit 9
""",BASE=row(1,"小猪佩奇16集"),IGNORED=row(2,"小猪佩奇第18集"),NEXT=row(4,"小猪佩奇第十七集"))
        self.assertEqual(output.splitlines(),['示例 小猪佩奇第17集 儿童故事',row(4,"小猪佩奇第十七集")])

    def test_late_results_and_unheard(self):
        self.assertEqual(self.shell(story,r"""
public_begin_queue "$BASE"
story_mark_played "$OLD" 儿童故事
story_bili_search(){ echo "$2" >> calls; printf '%s\n' "$OLD" "$FRESH" "$LATE"; }
story_followup "$BASE"
[ "$(wc -l <calls)" = 2 ]
story_bili_search(){ echo music >owner; echo replaced >playlist-id; printf '%s\n' "$EXACT"; }
public_build_queue first "$BASE" 1 first
cat public-queue
""",BASE=row(1,'小猪佩奇16集'),OLD=row(2,'小熊过河'),FRESH=row(3,'小马过河'),LATE=row(4,'其他故事第4集'),
           EXACT=row(5,'小猪佩奇17集')).splitlines(),[row(3,'小马过河'),row(1,'小猪佩奇16集')])

    def test_story_fallback_reuses_only_unheard_openers(self):
        got=self.shell(story,r"""
story_mark_played "$OLD" 儿童故事
story_bili_search(){
    echo "$2" >> calls
    if [ "$(wc -l <calls)" = 1 ]; then printf '%s\n' "$OLD" "$FRESH" "$LATE"; fi
}
story_followup "$BASE"
wc -l <calls
""",BASE=row(1,'小猪佩奇16集'),OLD=row(2,'小马过河'),FRESH=row(3,'小熊第一集'),LATE=row(4,'小熊第5集'))
        self.assertEqual(got.splitlines(),[row(3,'小熊第一集'),'2'])

    def test_numbered_followup_tries_exact_episode_before_new_series(self):
        base = row(1, '小猪佩奇 第3集')
        author = row(2, '小猪佩奇 第4集', 112)
        alternate = row(3, '小猪佩奇 第四集', 103, '123', '其他作者')
        wrong = [row(4, '小猪佩奇第二季第4集'), row(5, '小猪佩奇第5集'),
                 row(6, '小猪佩奇第4集主题曲'), row(7, '小猪佩奇第4章'), row(8, '小熊第4集')]
        opener = row(9, '另一部故事第1集')
        result = self.shell(story, r"""
story_bili_search(){
    echo "$2" >> calls
    case "$2" in
        小猪佩奇第4集) printf '%s\n' "$ALTERNATE";;
        *) printf '%s\n' "$WRONG" "$OPENER";;
    esac
}
story_followup "$BASE"
cat calls
printf '%s\n' "$ALTERNATE" "$AUTHOR" | story_plan follow "$BASE" 0
printf '%s\n' "$ALTERNATE" | story_plan adjacent "$BASE" 0
story_mark_played "$ALTERNATE" 儿童故事
story_followup "$BASE"
""", BASE=base, ALTERNATE=alternate, AUTHOR=author, WRONG='\n'.join(wrong), OPENER=opener)
        self.assertEqual(result.splitlines(), [alternate, '示例 小猪佩奇第4集 儿童故事',
                                               '小猪佩奇第4集', author, opener])

    def test_real_series_titles_and_season_isolation(self):
        first=row(10,'动画片《小猪佩奇》第一季16集：乐器')
        nxt=row(11,'动画片《小猪佩奇》第1季17集：青蛙,虫子和蝴蝶')
        prefix=row(12,'第16集   小猪佩奇——跟爸爸妈妈去海边')
        rows=[row(13,'小猪佩奇第九季第16集救生艇'),row(14,'小猪佩奇第九季第17集'),
              row(15,'小猪佩奇第一季16-20集'),first,nxt,prefix]
        result=self.shell(story,r"""
printf '%s\n' "$ROWS" | story_plan start 小猪佩奇第16集 0
printf '%s\n' "$ROWS" | story_plan adjacent "$BASE" 0
story_plan query "$BASE" 0 </dev/null
printf '%s\n' "$ROWS" | story_plan start 小猪佩奇第9季第16集 0
""",ROWS='\n'.join(rows),BASE=first)
        self.assertEqual(result.splitlines(),[first,prefix,nxt,'小猪佩奇第17集',rows[0]])

    def test_story_miss_retires_music(self):
        result=self.shell(story,r"""
echo music > owner
music_account_ready(){ :; }
public_clear_idle_scratch(){ :; }
public_request_begin(){ echo ticket >play-request; public_request=ticket; }
public_request_current(){ test "$(cat play-request)" = "$1"; }
public_reclaim_old_tasks(){ :; }
public_clear_slot(){ echo "clear $1"; }
public_teardown_music(){ echo teardown; rm -f public-slot play-request; }
public_network(){ return 1; }
music_auth_check_prompt(){ return 1; }
public_lock_refill(){ :; }
story_play_from_sources || echo "failed $?"
test ! -e public-slot
public_request_current ticket
""")
        self.assertEqual(result.splitlines(),['clear a','clear b','teardown','failed 1'])

    @unittest.skipUnless(ARM, "requires speaker armhf sysroot")
    def test_video_parsers_and_page_order(self):
        for dy in (False, True):
            rows = self.parse(dy, [("闪电新闻"+str(i), "新闻") for i in range(3)], "video", "闪电新闻")
            self.assertEqual(len(rows),3)
            self.assertEqual([int(r.split('\t')[7]) for r in rows], [1790000000+i for i in range(3)])
            page=self.shell(music, 'printf "%s\\n" "$ROWS" | video_page_rows | cut -f4',
                            ROWS='\n'.join(rows+[rows[1]]))
            self.assertEqual(page.splitlines(),['闪电新闻2','闪电新闻1','闪电新闻0'])

    def test_video_access_denied_does_not_walk_the_page(self):
        for script in (music,story):
            self.shell(script,r"""
set -e
jsonfilter(){ cat "$2"; }
bili_account="$PWD/dummy"
bili_in_cooldown(){ test -s bili-cooldown; }
echo 0 >sample
bili_response_guard sample
echo -101 >sample
rc=0
bili_response_guard sample || rc=$?
test "$rc" = 12 && test -e bili-expired || exit 89
rm -f bili-expired
for error in -352 -412 -509 '{"data":{"v_voucher":"blocked"}}'; do
    echo "$error" >sample
    rc=0
    bili_response_guard sample || rc=$?
    test "$rc" = 13 && test -s bili-cooldown || exit 90
    rm -f bili-cooldown
done
public_network_allowed(){ :; }
bili_resolve_audio(){ echo resolve >>calls; echo 9999999999 >bili-cooldown; return 2; }
rc=0
bili_lookup_sources BV1234567890 45000 999999999 || rc=$?
test "$rc" = 13 && test "$(wc -l <calls)" = 1 || exit 91
rm -f calls bili-cooldown
""")
        self.shell(music,r"""
set -e
scope=video
printf '%s\n' a b c >public-queue
public_start(){ echo item >>calls; return 13; }
rc=0
public_start_next 1 3 a ordered next || rc=$?
test "$rc" = 13 && test "$(wc -l <calls)" = 1 || exit 92
uptime_millis(){ echo 1000; }
refill_skip=ticket
public_skip_complete bili-limit
rc=0
public_wait_skip_result ticket || rc=$?
test "$rc" = 13
public_skip_complete bili-auth
rc=0
public_wait_skip_result ticket || rc=$?
test "$rc" = 12
""")

    def test_refresh_artist_cache_exact_full_only(self):
        self.shell(music,r"""
set -e
scope=artist artist=周杰伦 duration=240000
refresh_target=$PWD/replacement
printf '周杰伦\t晴天\tstudio\tdouyin-aac\t111\t240000\t0\n' >cache
douyin_search(){ printf '%s\n' "$RESPONSE"; }
douyin_helper(){ return 1; }
for key in '别的歌手' '周杰伦'; do
 for title in 晴天 其他歌曲; do
  for d in 100000 241000; do
   for kind in full preview; do
    RESPONSE=$(printf 'douyin-aac:222\t%s\t抖音\t%s\t%s\t%s\t0' "$d" "$title" "$key" "$kind")
    rm -f replacement
    rc=0
    douyin_lookup_aac_url 111 || rc=$?
    if [ "$key:$title:$d:$kind" = '周杰伦:晴天:241000:full' ]; then
      test "$rc" = 14 && test "$(cat replacement)" = "$RESPONSE" || exit 81
    else
      test "$rc" = 1 && test ! -e replacement || exit 82
    fi
   done
  done
 done
done
firstrow=$(printf 'douyin-aac:111\t240000\t抖音\t晴天\t周杰伦\tfull\t0')
newrow=$(printf 'douyin-aac:222\t241000\t抖音\t晴天\t周杰伦\tfull\t0')
public_start(){
 if [ "$1" = "$firstrow" ]; then
   test "$refresh_artist" = 1 || exit 83
   refreshed_row=$newrow
   return 14
 fi
 test "$refresh_artist" = 0 && test "$1" = "$newrow" || exit 84
}
public_finish_started_track(){ test "$1" = "$newrow"; }
artist_cache=1 begin_public_playlist "$firstrow"
""")

    def test_search_takeover(self):
        for owner in ('music','story'):
            for action in ('succeeded','failed','expired','stale','timeout','cancelled'):
                with self.subTest(owner=owner,action=action):
                    result=self.shell(music,r"""
set -e
flock 9
echo "$OWNER" > owner
echo old >public-queue
echo old >playlist-id
echo b >pending-slot
echo old >pending-id
echo old >pending-queue
echo old >memory-retry
echo old >prepared
echo old >skip
music_scope "嗯，帮我抖音 搜索 闪电新闻"
test "$scope:$artist:$selection" = video:douyin:闪电新闻
public_clear_idle_scratch(){ :; }
public_player_holds_slot(){ return 1; }
refill_running(){ return 1; }
stop_refill(){ :; }
music_stock_light(){ :; }
ubus(){ :; }
public_clear_slot(){ :; }
music_account_ready(){ [ "$ACTION" != expired ]; }
public_network(){
    [ ! -e owner ] && [ ! -e public-slot ] && [ ! -e public-queue ] &&
      [ ! -e pending-slot ] && [ ! -e memory-retry ] && [ ! -e playlist-id ] || return 88
    [ "$1:$2:$3" = douyin_search:video:闪电新闻 ] || return 89
    case "$ACTION" in
        failed) return 1;;
        stale) echo "later $$ 999999999" >play-request;;
    esac
    printf '%s\n' "$ROWS"
}
public_prepare_play_context(){
    case "$ACTION" in timeout) return 4;; cancelled) return 5;; esac
}
public_begin_pick(){ public_begin_queue "$1"; }
result=0
play_from_sources || result=$?
echo "$result"
public_request_exit
if [ "$ACTION" = succeeded ]; then
    test "$(cat owner)" = video
    cut -f4 public-queue
else
    test ! -e owner && test ! -e public-queue && test ! -e pending-id && test ! -e public-slot
fi
if [ "$ACTION" = stale ]; then grep -q '^later ' play-request; else test ! -e play-request; fi
""",OWNER=owner,ACTION=action,ROWS=row(1,'旧闻',50)+'\n'+row(2,'新闻',100))
                    self.assertEqual(result,dict(succeeded="0\n新闻\n旧闻",failed="1",expired="7",
                                                stale="9",timeout="4",cancelled="9")[action])

    def test_stale_cleanup_retry_and_aux(self):
        for script in (music,story):
            self.shell(script,r"""
set -e
flock 9
public_kill_stray_preflight(){ touch cleaned; }
public_request=ticket
rm -f cleaned
echo "next $$ 999999999" >play-request
public_request_exit
test ! -e cleaned
echo "ticket 999999 999999999" >play-request
public_request_exit
test ! -e cleaned
echo "ticket $$ 999999999" >play-request
echo ticket >memory-retry
public_request_exit
test ! -e cleaned && test -s play-request
rm memory-retry
public_request_exit
test -e cleaned && test ! -e play-request
player(){ echo aux; }
jsonfilter(){ cat; }
ubus(){ exit 82; }
if stop_player; then exit 83; fi
echo b >pending-slot
echo new >pending-id
if public_recover_playlist b old; then exit 84; fi
test "$(cat pending-id)" = new
""")

    def test_foreground_identity(self):
        helper=self.d/'worker.sh'
        helper.write_text('sleep 8\n')
        for via_fd in (False,True):
            with self.subTest(via_fd=via_fd), helper.open() as src:
                arg=f'/proc/self/fd/{src.fileno()}' if via_fd else helper
                proc=subprocess.Popen(['sh',arg,'--mcp-tool','query'],pass_fds=(src.fileno(),),start_new_session=True)
                try:
                    self.shell(music,r"""
set -e
installed_script=$PWD/worker.sh
tick=$(public_process_tick "$PID")
echo "ticket $tick" >request-owner
public_foreground_pid "$PID" ticket
if public_foreground_pid "$PID" stale; then exit 84; fi
echo "ticket 1" >request-owner
if public_foreground_pid "$PID" ticket; then exit 85; fi
echo "ticket $tick" >request-owner
installed_script=$PWD/run.sh
if public_foreground_pid "$PID" ticket; then exit 86; fi
""",PID=str(proc.pid))
                finally:
                    os.killpg(proc.pid,15)
                    proc.wait()

    def test_video_worker_exits_after_last_item(self):
        result=self.shell(music,r"""
scope=video
music_ring_start(){ :; }
music_stock_light(){ :; }
public_music_switch_waits(){ return 1; }
public_clear_slot(){ :; }
public_start(){ exit 82; }
music_local_next(){ exit 83; }
public_pcm_state(){ pcm_phase=done; }
public_player_holds_slot(){ return 1; }
uptime_millis(){ echo $((10000+tick*1000)); }
tick=0
sleep(){ tick=$((tick+1)); [ "$tick" -lt 40 ] || exit 84; }
public_snapshot(){ play_type=3 play_status=0 play_duration=180000 play_position=180000 play_id=; }
public_begin_queue "$BASE"
public_refill 180000 178000 10000 first video 关键词 douyin test || exit 85
for f in owner public-queue current public-slot playlist-id; do test ! -e "$f" || exit 86; done
cat refill-exit
""",BASE=row(1,'视频'))
        self.assertIn("page-finished",result)

    def test_video_commands(self):
        from runpy import run_path
        dispatch=run_path(str(ROOT/'runtime/model-adapter/build_combined_media.py'))['DISPATCH']
        dispatch=dispatch.replace('/tmp/lx06-online-music',str(self.d))
        (self.d/'owner').write_text('video\n')
        for query,action in [('嗯，帮我抖音搜索闪电新闻。','play'),('B站 搜索闹钟','play'),
                ('哔哩哔哩搜索讲故事','play'),('上一条','previous'),('换一条','next'),
                ('再播一遍','replay'),('整页循环','mode'),('单条循环','mode'),('取消循环','mode'),
                ('别再播了','stop'),('不听了','stop'),('停止播放视频','stop')]:
            r=subprocess.check_output(['sh','-c',dispatch+'\necho "$media_engine $1 $2"','sh','--mcp-tool',query],text=True)
            self.assertEqual(r.strip(),'music --music-mcp '+action,query)

    @unittest.skipUnless(ARM and BOX, "requires speaker armhf sysroot and busybox")
    def test_video_templates_round_trip_with_target_tools(self):
        from runpy import run_path
        mod=run_path(str(ROOT/'runtime/model-adapter/build_combined_media.py'))
        dispatch=mod['DISPATCH'].replace('/tmp/lx06-online-music',str(self.d))
        helpers='''awk(){ qemu-arm-static -L "$ARM" "$BOX" awk "$@"; }
jsonfilter(){ qemu-arm-static -L "$ARM" "$ARM/usr/bin/jsonfilter" "$@"; }
'''
        def form(raw,mode):
            r=subprocess.run(['sh','-c',helpers+dispatch+'\nmedia_form "$RAW" "$MODE"','sh','--check'],
                text=True,capture_output=True,env=dict(os.environ,ARM=ARM,BOX=BOX,RAW=json.dumps(raw,ensure_ascii=False),MODE=mode))
            self.assertEqual(r.returncode,0,r.stderr)
            return json.loads(r.stdout)
        k='video_channel_words'
        legacy='抖音搜索,,哔哩哔哩搜索,,B站搜索,抖音播放,哔哩哔哩播放,B站播放,视频搜索'
        raw={'values':{k:legacy,'official_command':'给孩子讲{story},给小朋友讲{story}',
                       'mcp_channel_words':'^播放(.+)$','other':'"video_channel_words":"abc"'}}
        display=form(raw,'display')
        self.assertEqual(display['values']['official_command'],'给孩子讲{故事名},给小朋友讲{故事名}')
        self.assertEqual(display['values']['mcp_channel_words'],raw['values']['mcp_channel_words'])
        self.assertEqual(display['values'][k],mod['VIDEO_WORDS'][k][1])
        raw['values'][k]=legacy.replace(',,',',')
        self.assertEqual(form(display,'store'),raw)
        display['values'][k]='B站帮找{query}，，b站帮找,抖音放一下{query},\n视频查查,'
        saved=form(display,'store')
        self.assertEqual(saved['values'][k],'B站帮找,抖音放一下,视频查查')
        self.assertEqual(form(saved,'display')['values'][k],'B站帮找{搜索内容},抖音放一下{搜索内容},视频查查{搜索内容}')

    def test_video_settings(self):
        from runpy import run_path
        mod=run_path(str(ROOT/'runtime/model-adapter/build_combined_media.py'))
        built=mod['build'](self.d,'V20261217-rc160').read_text()
        schema=json.loads(built.split('# LX06-EXTENSION-BEGIN\n# ')[1].splitlines()[0])
        self.assertNotIn('flow',schema)
        story_rules=next(f['default'] for f in schema['fields'] if f['name']=='official_command')
        self.assertIn('给孩子讲{故事名}',story_rules)
        self.assertNotIn('{story}',story_rules)
        self.assertLessEqual(len(story_rules.encode()),1024)
        self.assertEqual(list(dict.fromkeys(f['group'] for f in schema['fields'])),
                         ['全局设置','音乐功能配置','故事功能配置','搜索功能配置'])
        fields={f['name']:f for f in schema['fields'] if f.get('group')=='搜索功能配置' and f['name'].endswith('_words')}
        self.assertNotIn('douyin_cookie',next(a for a in schema['actions'] if a['id']=='save')['fields'])
        self.assertEqual(set(fields),set(mod['VIDEO_WORDS']))
        defaults=fields['video_channel_words']['default'].split(',')
        self.assertEqual(defaults,[w+'{搜索内容}' for w in
            ('抖音搜索','哔哩哔哩搜索','B站搜索','抖音播放','哔哩哔哩播放','B站播放','视频搜索')])
        self.assertTrue(set(fields)<=set(next(a for a in schema['actions'] if a['id']=='save')['fields']))
        self.assertLessEqual(len(schema['fields']),28)
        self.assertLessEqual(len(schema['description'].encode()),1024)
        src=mod['DISPATCH'].replace('/tmp/lx06-online-music',str(self.d))
        def route(q,s=src):
            return subprocess.check_output(['sh','-c',s+'\nprintf "%s|%s|%s" "$media_engine" "$2" "$3"',
                      'sh','--mcp-tool',q],text=True).strip()
        for site in ('抖音','B站','b站','哔哩哔哩'):
            for verb in ('播放','搜索'):
                expected='抖音' if site=='抖音' else 'B站'
                self.assertEqual(route('请帮我'+site+' '+verb+' 闪电新闻 2026。'),
                                 'music|play|'+expected+'搜索闪电新闻 2026')
        for q in ('讲小猪佩奇第8集','播放抖音热歌','想知道B站播放量是多少','B站的新闻'):
            self.assertTrue(route(q).startswith('story|'),q)
        for q in ('B站播放','抖音搜索'):
            self.assertNotEqual(json.loads(route(q))['code'],0)
        inject="""video_setting() {
            case "$1" in
                video_channel_words) echo 'B站放，B站放一下，';;
                *) echo "$2";;
            esac
        }
        """
        custom=src.replace('media_control() {',inject+'media_control() {').replace('下一首,下一集,下一个,下一条','换下条,跳到后面')
        self.assertEqual(route('b站放一下A B',custom),'music|play|B站搜索A B')
        templated=custom.replace('B站放，B站放一下，','B站放{query}，，B站放一下{搜索内容},,')
        self.assertEqual(route('b站放一下A B',templated),'music|play|B站搜索A B')
        self.assertNotEqual(json.loads(route('B站播放原词',custom))['code'],0)
        self.assertTrue(route('换下条',custom).startswith('story|'))
        (self.d/'owner').write_text('video\n')
        self.assertEqual(route('换下条',custom),'music|next|')
        self.assertEqual(route('单调循环'),'music|mode|single')
        self.assertEqual(route('退出循环'),'music|mode|cancel')
        self.assertEqual(route('重播这一条'),'music|replay|')
        self.assertEqual(route('视频搜索闪电新闻'),'music|play|视频搜索闪电新闻')
        self.assertEqual(route('抖音播放视频搜索新闻'),'music|play|抖音搜索视频搜索新闻')
        for words in ['打开门','B站','搜索天气','抖音搜索{story}','B站{query}',
                      'B站播放{query}后缀','抖音找{query}{query}','{query}视频搜索']:
            r=subprocess.run(['sh','-c',src+'\nvideo_words "" "$2"','sh','--check',words])
            self.assertEqual(r.returncode,2)
        for owner in ('music','video','story'):
            (self.d/'owner').write_text(owner+'\n')
            engine='story' if owner=='story' else 'music'
            for word,mode in [('单集循环','single'),('取消单集循环','cancel')]:
                out=subprocess.check_output(['sh','-c',src+'\nprintf "%s|%s|%s|%s" "$media_engine" "$1" "$2" "$3"',
                        'sh','--official-music',word,'permit-token'],text=True)
                self.assertEqual(out,engine+'|--official-music|'+mode+'|permit-token')
            for phrases,action in [('下一首 下一集 下一个 下一条','next|'),('上一首 上一集 上一个 上一条','previous|'),
                                   ('停止播放 退出播放 闭嘴 关闭音乐 关闭故事 关闭播放','stop|'),
                                   ('单条循环 单集循环 单曲循环','mode|single'),('取消循环 取消单集循环 取消单条循环','mode|cancel')]:
                for phrase in phrases.split():
                    self.assertEqual(route(phrase),engine+'|'+action,(owner,phrase))

    def test_video_selection(self):
        for mode,expected in [('douyin_only','douyin'),('bili_only','bili'),
                              ('douyin_first','douyin bili'),('bili_first','bili douyin')]:
            for text,order in [('抖音搜索天气','douyin'),('B站搜索天气','bili'),('视频搜索天气',expected)]:
                result=self.shell(music,r"""
set -e
flock 9
rm -f called
music_scope "$QUERY"
video_priority(){ echo "$PREF"; }
public_clear_idle_scratch(){ :; }
public_reclaim_old_tasks(){ :; }
public_retire_player(){ :; }
public_teardown_music(){ :; }
music_account_ready(){ :; }
public_network(){ echo "${1%_search}" >>called; return 1; }
play_from_sources || test "$?" = 1
tr '\n' ' ' <called
""",QUERY=text,PREF=mode)
                self.assertEqual(result.strip(),order)

    def test_video_loop_and_page_end(self):
        result=self.shell(music,r"""
set -e
scope=video media_owner=video
public_begin_queue "$ROWS"
public_start(){ printf '%s\n' "$1" | cut -f4; }
public_pcm_binary(){ :; }
music_local_next(){ exit 81; }
echo 1 >history
public_start_next 1 2 a ordered next
public_start_next 2 2 b ordered previous
public_start_next 2 2 b ordered replay
public_start_next 2 2 b "$(public_mode_word 单条循环)" next
public_start_next 2 2 b "$(public_mode_word 整页循环)" next
public_start_next 2 2 b "$(public_mode_word 取消循环)" next || echo "$?"
""",ROWS=row(1,'甲')+'\n'+row(2,'乙'))
        self.assertEqual(result.splitlines(),['乙','甲','乙','乙','甲','11'])

    def test_rate_log_helper_available(self):
        self.assertEqual(self.shell(music,r"""
uptime_seconds(){ echo 20; }
bili_note_audio_rate BV1234567890 180000 129900
cut -f3 bili-rates.tsv
"""),'129900')

    def test_all_music_categories_and_explicit_song(self):
        categories="热门歌曲 流行歌曲 经典老歌 影视歌曲 儿歌 摇滚乐 民谣 古风歌曲 说唱 爵士乐 DJ舞曲 戏曲 红歌民歌 粤语歌曲 闽南语歌曲 英文歌曲 日韩歌曲 轻音乐 伤感情歌 治愈励志 欢快轻松 车载音乐 运动健身 广场舞".split()
        labels=' '.join(categories).replace("治愈励志","治愈或励志").replace("欢快轻松","欢快或轻松")
        result=self.shell(music,r"""
printf '儿歌多多\t娃哈哈\tcat:儿歌\tdouyin-aac\t12345678\t63829\t1\n' >cache
for name in $LABELS;do
    music_scope "播放$name"
    echo "$scope $selection"
done
music_scope "播放儿歌多多的娃哈哈"
echo "$scope $artist $music_title"
""",LABELS=labels)
        self.assertEqual(result.splitlines(),["theme "+n.replace("闽南语歌曲","闽南语") for n in categories]+['song 儿歌多多 娃哈哈'])

    def test_category_routing(self):
        for path in ("local","online","secondary","fallback","replaced","recent"):
            with self.subTest(path=path):
                result=self.shell(music,r"""
scope=theme selection=儿歌 current="$BASE" playlist_gen=first
echo first >playlist-id
echo music >owner
printf '示例\t别类曲目\tcat:摇滚乐\tbili\tBV0000000003\t180000\t1\n' >cache
rm -f recent-music pool
if [ "$TEST" = local ] || [ "$TEST" = recent ];then
    printf '示例\t小毛驴\tcat:儿歌\tbili\tBV0000000002\t180000\t1\n' >>cache
    if [ "$TEST" = recent ];then music_remember_played "$OLD"; fi
fi
public_start(){ printf '%s\n' "$1" |cut -f4; }
public_snapshot(){ :; }
public_can_replace(){ :; }
public_refill_can_commit(){ :; }
public_network(){ "$@"; }
bili_search(){
    echo bili
    [ "$2" != "" ] && [ "$3" = 儿歌 ] || return 1
    case "$TEST" in
       replaced) echo story >owner;echo "$NEXT";;
       online) echo "$BASE";echo "$NEXT";;
    esac
}
douyin_search(){ [ "$TEST" = secondary ] && echo "$DY"; }
flock 9
theme_online=0
public_start_next 1 1 a shuffle next || echo "failure $?"
echo "online=$theme_online"
""",TEST=path,BASE=row(1,"娃哈哈"),NEXT=row(7,"两只老虎"),OLD=row(2,"小毛驴"),
DY="douyin-aac:123456789\t100000\t抖音\t找朋友\t示例\tfull\t0")
                expected=dict(local='小毛驴',online='两只老虎',secondary='找朋友',fallback='failure 1',replaced='failure 5',recent='小毛驴')
                self.assertEqual(result.splitlines(),[expected[path],"online="+str(int(path in ("online","secondary")))])


    def test_single_inflight_lookup_and_cancellation(self):
        out=self.shell(music,r"""
public_request=test
public_network_allowed(){ [ ! -e cancel ]; }
fetch_bili_search(){ echo called >>calls; sleep .25; echo result; }
bili_search video first first '' >a &
pid=$!
bili_search video first first '' >b
wait "$pid"
cmp a b
touch cancel
! bili_search video second second '' || exit 8
wc -l <calls
""")
        self.assertEqual(out,'1')

    def test_artist_album_and_video_are_independent(self):
        out=self.shell(music,r"""
public_start(){ echo "$1"|cut -f4; }
scope=artist artist=示例
current=$BASE playlist_gen=first
echo "$current" >public-queue
media_pool_store first "$WRONG$newline$NEXT"
music_local_next a 1
scope=album
media_pool_store first "$BASE$newline$NEXT$newline$LAST"
music_local_next a 1
echo "$NEXT" >>public-queue
music_local_next b 2
echo "$LAST" >>public-queue
! music_local_next a 3 || exit 3
scope=video
printf '%s\n' "$BASE" "$LAST" "$NEXT" "$BASE" |video_page_rows|cut -f4
""",BASE=row(1,'专辑一',1),NEXT=row(2,'专辑二',2),LAST=row(3,'专辑三',3),WRONG=row(4,'别的歌手',4,author='别的歌手'))
        self.assertEqual(out.splitlines(),['专辑二','专辑二','专辑三','专辑三','专辑二','专辑一'])

    def test_expired_urls_are_last_without_search(self):
        out=self.shell(music,r"""
douyin_lookup_aac_url(){ [ "$check_local_url" = 1 ] && [ "$1" = 22 ]; }
printf 'douyin-aac:11\told\ndouyin-aac:22\tlive\nbilibili:BV0101010101\tid\n' | music_ready_first |cut -f2
public_network_allowed(){ :; }
public_request=one
fetch_douyin_search(){ echo called >>calls;printf 'douyin-aac:11\told\n'; }
douyin_search video 新闻 新闻 - >/dev/null
douyin_search video 新闻 新闻 - >/dev/null
wc -l <calls
""")
        self.assertEqual(out.splitlines(),['live','id','old','2'])

    def test_catalog_budget_and_reuse(self):
        out=self.shell(music,r"""
public_request=one
public_network_allowed(){ :; }
fetch_douyin_search(){ echo "$2" >>calls;echo "$2"; }
fetch_bili_search(){ echo "$2" >>calls;echo "$2"; }
artist=douyin
douyin_search video 新闻 新闻 -
douyin_search video 新闻 新闻 -
! douyin_search video 其他 其他 - || exit 6
public_request=two artist=auto
bili_search video 视频 视频 ''
douyin_search video 另一条 另一条 -
! bili_search video 第三条 第三条 '' || exit 7
wc -l <calls
""")
        self.assertEqual(out.splitlines(),['新闻','新闻','视频','另一条','3'])

    def test_all_locked_playlists(self):
        music_names='热门歌曲 流行歌曲 经典老歌 影视歌曲 儿歌 摇滚乐 民谣 古风歌曲 说唱 爵士乐 DJ舞曲 戏曲 红歌民歌 粤语歌曲 闽南语 英文歌曲 日韩歌曲 轻音乐 伤感情歌 治愈励志 欢快轻松 车载音乐 运动健身 广场舞'.split()
        story_names='睡前故事 绘本故事 习惯养成 科普故事 动物故事 恐龙故事 童话故事 寓言故事 侦探冒险 成语故事 神话故事 民间故事 历史故事 诗词国学 西游记 三国故事 经典名著'.split()
        for script,names in [(music,music_names),(story,story_names)]:
            result=self.shell(script,r"""
set -e
scope=theme playlist_gen=first
echo first >playlist-id
echo "$KIND" >owner
public_snapshot(){ :; }
public_can_replace(){ :; }
public_refill_can_commit(){ :; }
public_network(){ "$@"; }
public_start(){ echo "$1" | cut -f4; }
bili_search(){ echo "$3" >>calls;return 1; }
story_bili_search(){ echo "$3" >>calls;return 1; }
douyin_search(){ echo "$3" >>calls;return 1; }
stop_refill(){ :; }
music_stock_light(){ :; }
public_clear_slot(){ :; }
public_clear_idle_scratch(){ :; }
for selection in $NAMES; do
    name=$selection
    if [ "$KIND" = music ]; then
        music_scope "播放$name"
    else
        story_scope "讲个$name"
    fi
    [ "$scope" = theme ] && [ "$selection" = "$name" ] || { echo "route: $name $scope $selection";exit 1; }
    echo "$KIND" >owner
    echo first >playlist-id
    rm -f pool calls recent-music played
    printf '%s\n' "$BASE" >public-queue
    current=$BASE
    media_pool_store first "$TAIL"
    if [ "$KIND" = music ]; then
        printf '示例\t错误类别\tcat:其他\tbili\tBV0000000009\t180000\t1\n' >cache
        public_start_next 1 1 a shuffle next
        current=$next_row; music_remember_played "$BASE";music_remember_played "$current"
        public_start_next 2 2 b shuffle next
        public_start_next 1 1 b single next
        public_start_next 1 1 b shuffle replay
        echo 1 >history
        public_start_next 2 2 b shuffle previous
        [ ! -e calls ]
        media_pool_store stale "$TAIL"
        ! public_start_next 2 2 b shuffle next || exit 1
    else
        story_followup "$BASE" | cut -f4
        story_followup "$NEXT" | cut -f4
        public_start_next 1 1 a single next
        public_start_next 1 1 a ordered replay
        echo "$NEXT" >>public-queue
        public_start_next 2 2 b ordered previous
        [ ! -e calls ]
        media_pool_store stale "$TAIL"
        [ -z "$(story_followup "$NEXT")" ]
    fi
    [ -s calls ] && [ "$(sort -u calls)" = "$selection" ]
    [ "$(wc -l <calls)" -le 2 ]
    public_start(){ return 1; }
    if [ "$KIND" = music ]; then
        ! music_try_next b 1 "$NEXT" || exit 4
    else
        ! public_start_next 1 2 a ordered next || exit 4
    fi
    public_start(){ echo "$1" | cut -f4; }
    echo 'first pending 12345 next' >skip
    echo 'first a 1 pcm:1' >current
    echo 'pending 876 100000' >play-request
    public_teardown_music
    for artifact in owner public-queue play-request current skip playlist-id; do [ ! -e "$artifact" ]; done
    echo "$selection"
done
""",
                KIND='music' if script==music else 'story',NAMES=' '.join(names),
                BASE=row(1,'示例甲' if script==music else '示例第1集'),
                NEXT=row(2,'示例乙' if script==music else '示例第2集'),
                TAIL=row(2,'示例乙' if script==music else '示例第2集')+'\n'+row(3,'示例丙' if script==music else '示例第3集'))
            lines=result.splitlines()
            self.assertEqual(len(lines),len(names)*6)
            for i,name in enumerate(names):
                part=lines[i*6:i*6+6]
                if script==music:
                    self.assertEqual(set(part[:2]),{'示例乙','示例丙'})
                    self.assertEqual(part[2:],['示例甲']*3+[name])
                else:self.assertEqual(part,['示例第2集','示例第3集']+['示例第1集']*3+[name])

    def test_requested_episode_keeps_previously_heard_successor(self):
        first=row(1,'动画片《小猪佩奇》第一季16集：乐器')
        nxt=row(2,'动画片《小猪佩奇》第一季17集：青蛙,虫子和蝴蝶')
        out=self.shell(story,r"""
scope=story selection=小猪佩奇第16集
story_mark_played "$NEXT" story
story_bili_search(){ printf '%s\n' "$OTHER" "$NEXT"; }
story_followup "$BASE"
story_initial_queue "$BASE" "$NEXT"
story_bili_search(){ echo "$OTHER"; }
! story_followup "$BASE" || exit 1
scope=theme selection=睡前故事
printf '%s\n' "$NEXT" |story_filter_played
""",BASE=first,NEXT=nxt,OTHER=row(3,'白雪公主与七个小矮人'))
        self.assertEqual(out.splitlines(),[nxt,first,nxt])

    def test_parts(self):
        out=self.shell(story,r"""
printf '%s\n' "$LOW" "$MID" |story_plan follow "$HIGH" 0
printf '%s\n' "$LOW" |story_plan follow "$MID" 0
printf '%s\n' "$LOW" |story_plan follow "$HIGH" 0
""",LOW=row(3,'青蛙下集'),MID=row(2,'青蛙中集'),HIGH=row(1,'青蛙上集'))
        self.assertEqual(out.splitlines(),[row(2,'青蛙中集'),row(3,'青蛙下集'),row(3,'青蛙下集')])

    def test_music(self):
        r=self.shell(music,r"""
scope=song
page_extra="$TAIL"
public_begin_queue "$(public_initial_queue "$BASE" "$TAIL")"
[ "$(cat public-queue)" = "$BASE" ]
music_note_skip "$BASE" ticket
music_note_skip "$BASE" ticket
music_note_skip "$BASE" another
cut -f1-3 music-skips-v1.tsv
printf '%s\n' "$CACHE" >cache
music_local_choices "$BASE" | cut -f4 | sort
mode_test=douyin_only
music_local_choices "$BASE" | cut -f4 | sort
echo story >owner
! public_refill_still_owns || exit 6
! music_note_skip "$BASE" x || exit 7
""",BASE=row(1,'晴天'),TAIL=row(3,'搜索推荐'),CACHE='示例\t晴天\tstudio\tbili\tBV0000000001\t180000\t1\n示例\t后海\tstudio\tbili\tBV0000000002\t180000\t1\n示例\t后海\tstudio\tdouyin-aac\t101\t180000\t1\n示例\t儿童故事红帽\tstudio\tbili\tBV0000000003\t180000\t1\n示例\t明日\tstudio\tdouyin-aac\t102\t180000\t1')
        self.assertEqual(r.splitlines(),['示例\t晴天\t2','后海','明日','后海','明日'])

    def test_worker_transitions(self):
        for script, action in [(music,'next'),(music,'end'),(music,'replay'),(music,'retry'),(music,'pending'),(music,'theme-end'),(music,'theme-next'),(story,'pending'),
                               (story,'next'),(story,'end'),(story,'prefetch'),(story,'replay'),(story,'retry-next')]:
            with self.subTest(script='story' if script==story else 'music', action=action):
                for f in self.d.iterdir():
                    if f.is_file(): f.unlink()
                is_story=script==story
                first=row(1,'小猪佩奇第16集' if is_story else '晴天')
                nxt=row(2,'小猪佩奇第17集' if is_story else '下雨天')
                r=self.shell(script,r"""
music_ring_start(){ :; }
music_stock_light(){ :; }
public_music_switch_waits(){ return 1; }
public_clear_slot(){ :; }
public_pcm_binary(){ return 0; }
public_pcm_state(){ pcm_phase=done; }
public_complete_pending(){ flock 9; [ "$3" = second ]; }
bili_cache_save(){ :; }
music_search_pace(){ :; }
story_bili_search(){
    echo "$2" >>calls
    if [ "$ACTION" = retry-next ] && [ ! -e retried ]; then return 0; fi
    echo "$NEXT"
}
public_start(){
    if [ "$ACTION" = retry ] && [ ! -e retry ]; then touch retry; return 3; fi
    printf '%s\n' "$1" | cut -f4 >played-title
    public_submission=second public_started_at=41000 play_position=1 play_duration=180000
    if [ "$ACTION" = pending ]; then return 2; fi
}
public_commit_slot(){ echo "second $1 $2 pcm:2" >current; echo "$1" >public-slot; }
uptime_millis(){ echo $((10000+tick*1000)); }
tick=0
sleep(){
    tick=$((tick+1))
    if [ -e played-title ];then rm -f public-slot; echo newer >current;return; fi
    if [ "$ACTION" = retry-next ] && [ -s skip-result ] && [ ! -e retried ]; then
        [ "$(cat skip-result)" = 'req unavailable' ] && [ "$(wc -l <calls)" = 2 ] || exit 86
        touch retried
        echo 'first user2 999999999 next mcp' >skip
    fi
    [ "$tick" -lt 110 ] || exit 85
    /bin/sleep .02
}
public_snapshot(){
    play_type=3 play_status=1 play_duration=180000 play_position=160000 play_id=
    case "$ACTION" in end|theme-end) play_status=0;; prefetch) if [ "$(wc -l <public-queue)" = 2 ]; then play_status=0;fi;; esac
}
echo "$CACHE" >cache
public_begin_queue "$BASE"
scope_arg=story
case "$ACTION" in theme-*) scope_arg=theme; printf '示例\t儿歌样本\tcat:儿歌\tbili\tBV0000000003\t180000\t1\n' >>cache;; esac
case "$ACTION" in end|prefetch|theme-end) :;; retry|pending|theme-next|retry-next) echo 'first req 999999999 next mcp' >skip;; *) echo "first req 999999999 $ACTION official" >skip;; esac
public_refill 180000 160000 10000 first "$scope_arg" 儿歌 x test
cat played-title
if [ -s music-skips-v1.tsv ]; then cut -f3 music-skips-v1.tsv; fi
if [ -s calls ]; then wc -l <calls; fi
""",ACTION=action,BASE=first,NEXT=nxt,CACHE='示例\t下雨天\tstudio\tbili\tBV0000000002\t180000\t1')
                if is_story:
                    self.assertEqual((self.d/'played').exists(),action in ('end','prefetch'))
                self.assertEqual(r.splitlines(),['儿歌样本' if action.startswith('theme-') else (first if action=='replay' else nxt).split('\t')[3]]+
                   (['3' if action=='retry-next' else '1'] if ((is_story and action!='replay') or (not is_story and action in ('next','retry','pending','theme-next'))) else []))

    def test_small_and_empty_library(self):
        self.assertEqual(self.shell(music,r"""
scope=song
public_begin_queue "$BASE"
music_remember_played "$BASE"
printf '示例\t晴天\tstudio\tbili\tBV0000000001\t180000\t1\n' >cache
[ -z "$(music_local_choices "$BASE")" ]
printf '示例\t新歌\tstudio\tbili\tBV0000000002\t180000\t1\n' >>cache
music_remember_played "$NEXT"
music_local_choices "$BASE" | cut -f4
""",BASE=row(1,'晴天'),NEXT=row(2,'新歌')),'新歌')

    def test_probability(self):
        # Use the production sampler and three equally recent tracks.
        counts=self.shell(music,r"""
printf 'a\tx\t0\tx1\na\ty\t1\ty1\na\tz\t3\tz1\n' >music-skips-v1.tsv
printf 'a\tx\tstudio\tbili\tBV0000000001\t180000\t1\na\ty\tstudio\tbili\tBV0000000002\t180000\t1\na\tz\tstudio\tbili\tBV0000000003\t180000\t1\n' >cache
music_random_seed(){ echo "$i"; }
for i in $(seq 1 120); do music_local_choices "" | head -1 | cut -f4; done
""")
        hits=[counts.splitlines().count(k) for k in 'xyz']
        print("First picks for skips 0/1/3",hits)
        self.assertEqual(sum(hits),120)
        self.assertTrue(hits[0]>hits[1]>hits[2],hits)


if __name__=="__main__":
    unittest.main(verbosity=2)
