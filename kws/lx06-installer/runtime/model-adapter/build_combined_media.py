"""Build one Web88 extension from the two media engines and their shared runtime."""
import argparse
import base64
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
MUSIC = 'online_music_mcp.sh'  # also the destination used by the Douyin login tool
STORY = 'kids_story_mcp.sh'
PAYLOAD = '# LX06-MUSIC-PAYLOAD-BEGIN\n'
START = '# LX06-EXTENSION-BEGIN\n'
END = '# LX06-EXTENSION-END\n'
STORY_KEYS = {
    'music_source_priority': 'story_source_priority',
    'preflight_seconds': 'story_preflight_seconds',
    'mcp_channel_words': 'story_channel_words',
}
HELP = '''音乐 · 播放春天的故事／来点轻音乐
上一首、下一首、单曲循环、取消单曲循环
热门歌曲、流行歌曲、经典老歌、影视歌曲、儿歌
摇滚乐、民谣、古风歌曲、说唱、爵士乐、DJ舞曲
戏曲、红歌民歌、粤语歌曲、闽南语歌曲、英文歌曲、日韩歌曲
轻音乐、伤感情歌、治愈或励志、欢快或轻松、车载音乐、运动健身、广场舞

故事 · 讲小猪佩奇第3集／讲个睡前故事
下一集、再讲一遍、故事循环、取消故事循环
睡前故事、绘本故事、习惯养成、科普故事、动物故事、恐龙故事
童话故事、寓言故事、侦探冒险、成语故事、神话故事、民间故事
历史故事、诗词国学、西游记、三国故事、经典名著

搜索 · 抖音搜索新闻／B站播放航拍
视频搜索按优先级，指定平台不切换
首页倒序，播完停。
上一条、下一条、重播、单条循环、整页循环、取消循环

停播 · 不听了'''

VIDEO_WORDS = {
    'video_channel_words': ('搜索通道词（MCP / 小爱）', '抖音搜索{搜索内容},哔哩哔哩搜索{搜索内容},B站搜索{搜索内容},抖音播放{搜索内容},哔哩哔哩播放{搜索内容},B站播放{搜索内容},视频搜索{搜索内容}', 640),
}

SHARED_WORDS = {
    'next_words': ('下一条切换词', '下一首,下一集,下一个,下一条,下一首歌,播放下一首,播放下一首歌,切到下一首,换一首,换首歌,切歌,下一个故事,换个故事,换一个故事,下一期,播放下一集,换一集,换一条,下一条视频'),
    'previous_words': ('上一条切换词', '上一首,上一集,上一个,上一条,上一首歌,播放上一首,播放上一首歌,切到上一首,上一个故事,上一期,播放上一集,讲上一集,听上一集,上一条视频,上一个视频,上个视频'),
    'stop_words': ('结束播放词', '停止播放,退出播放,闭嘴,关闭音乐,关闭故事,关闭播放,停止,停止音乐,停止播放音乐,停止播放故事,停止播放视频,停止讲故事,停止视频,结束播放,结束讲故事,别放了,别播了,不听了'),
    'single_words': ('单条循环词', '单条循环,单曲循环,单集循环,单个循环,循环这一首,循环这一集,循环这一个,循环这一条,循环当前,重复播放,开启单曲循环,打开单曲循环,这首歌单曲循环,故事循环,循环讲故事,单曲循环故事'),
    'cancel_single_words': ('取消单条循环词', '取消单条循环,取消单曲循环,取消单集循环,取消单个循环,取消循环,关闭循环,退出循环,停止循环,结束循环,取消循环播放,关闭单曲循环,退出单曲循环,不要单曲循环,取消故事循环,关闭故事循环'),
}

# Background workers must keep the engine that created their queue even if a
# newer request takes ownership of the player before the worker starts.
DISPATCH = r'''media_engine=music
media_owner=
{ read -r media_owner </tmp/lx06-online-music/owner; } 2>/dev/null || :
video_setting() {
    local key=$1 def=$2 config value
    config=$( /usr/lib/lx06/script-settings show "$(readlink -f "$0")" 2>/dev/null ) || config=
    if [ -n "$config" ] && value=$(printf '%s' "$config" | jsonfilter -e "@.values.$key" 2>/dev/null); then
        printf '%s' "$value"
    else
        printf '%s' "$def"
    fi
}
# Literal prefixes only. Do not compile administrator or ASR text as regex/shell.
video_words() {
    VW_INPUT="$1" VW_RULES="$2" VW_MODE="${3:-}" LC_ALL=C awk '
    function norm(s){gsub(/[ \t\r]/,"",s); sub(/^b站/,"B站",s);return s}
    BEGIN {
        raw=ENVIRON["VW_RULES"]; q=ENVIRON["VW_INPUT"]
        gsub(/，/,",",raw); gsub(/＝/,"=",raw)
        rows=split(raw,line,"\n")
        for(i=1;i<=rows;i++){
            row=norm(line[i]); if(!length(row))continue
            n=split(row,a,",")
            for(j=1;j<=n;j++){
                w=norm(a[j]);if(!length(w))continue
                sub(/[{](搜索内容|query)[}]$/,"",w)
                if(length(w)>96||w~/[{}="\\[:cntrl:]]/)exit 2
                if(w!~/^(抖音|B站|哔哩哔哩|视频).+/)exit 2
                if(ENVIRON["VW_MODE"]!=""){
                    if(!seen[w]++){
                        sep=(prefixes==""?"":",")
                        prefixes=prefixes sep w
                        templates=templates sep w "{搜索内容}"
                    }
                    continue
                }
                if(length(w)<=best)continue
                for(k=1;k<=length(q);k++){
                    s=norm(substr(q,1,k))
                    if(length(s)>length(w))break
                    if(s==w){best=length(w);result=substr(q,k+1);sub(/^[ \t]+/,"",result);break}
                }
            }
        }
        if(ENVIRON["VW_MODE"]!=""){
            print (ENVIRON["VW_MODE"]=="display" && length(templates)<=640 ? templates : prefixes)
            exit 0
        }
        if(q=="")exit 0
        if(!length(result))exit 1
        print result
    }'
}
# Web88 shows Chinese templates. Existing routers read bare video prefixes
# and {story} directly from DATA. Never transform the music regex or secrets.
media_form() {
    local raw="$1" mode="$2" words clean
    words=$(printf '%s' "$raw" | jsonfilter -e '@.values.video_channel_words' 2>/dev/null) ||
        { printf '%s\n' "$raw"; return 0; }
    clean=$(video_words '' "$words" "$mode") || {
        [ "$mode" = display ] || return 1
        printf '%s\n' "$raw"; return 0
    }
    printf '%s\n' "$raw" | VW_CLEAN="$clean" VW_MODE="$mode" LC_ALL=C awk '
      match($0,/[{,][[:space:]]*"official_command"[[:space:]]*:[[:space:]]*"([^"\\]|\\.)*"/){
          start=RSTART; stop=RSTART+RLENGTH
          field=substr($0,start,RLENGTH)
          match(field,/:[[:space:]]*"/)
          offset=start+RSTART+RLENGTH-1
          title=substr($0,offset,stop-offset-1)
          if(ENVIRON["VW_MODE"]=="display"){
              old=title
              gsub(/[{]story[}]/,"{故事名}",title)
              if(length(title)>1024)title=old
          } else gsub(/[{]故事名[}]/,"{story}",title)
          $0=substr($0,1,offset-1) title substr($0,stop-1)
      }
      match($0,/[{,][[:space:]]*"video_channel_words"[[:space:]]*:[[:space:]]*"([^"\\]|\\.)*"/){
          start=RSTART; stop=RSTART+RLENGTH
          field=substr($0,start,RLENGTH)
          match(field,/:[[:space:]]*"/)
          $0=substr($0,1,start+RSTART+RLENGTH-2) ENVIRON["VW_CLEAN"] "\"" substr($0,stop)
          found++
      }
      {print}
      END {if(found!=1)exit 1}'
}
# Convert only exact old factory presets. The load response does not write DATA.
media_upgrade_presets() {
    sed @@upgrade@@
}
shared_match() {
    local values settings
    settings=$(/usr/lib/lx06/script-settings show "$(readlink -f "$0")" 2>/dev/null) || settings=
    values=$(printf '%s' "$settings" | media_upgrade_presets | jsonfilter -e '@.values.next_words' -e '@.values.previous_words' -e '@.values.stop_words' -e '@.values.single_words' -e '@.values.cancel_single_words' 2>/dev/null) || values=
    [ -n "$values" ] || values='@@defaults@@'
    printf '%s\n' "$values" | LC_ALL=C VW_INPUT="$1" awk '
        BEGIN {q=ENVIRON["VW_INPUT"];split("next previous stop single cancel",actions," ")}
        NR<=5 {
            gsub(/，/,","); n=split($0,words,",")
            for(i=1;i<=n&&i<=32;i++){
                w=words[i];sub(/^[ \t]+/,"",w);sub(/[ \t]+$/,"",w)
                if(!length(w))continue
                if(w==q||(substr(w,1,1)=="^"&&substr(w,length(w))=="$"&&q~w)){
                    print actions[NR]; exit
                }
            }
        }'
}
media_control() {
    local raw="$1" cmd rules query choice
    cmd=$(printf '%s' "$raw" | sed -E 's/^(小爱同学|麻烦|请|帮我|给我|嗯|哦|呃|，|。|、|！|？|[[:space:]?!.,])+//; s/(。|！|？|，|、|[[:space:]?!.,])+$//')
    case "$cmd" in
        抖音*|[Bb]站*|哔哩哔哩*|视频*)
            rules=$(video_setting video_channel_words '@@video_channel_words@@')
            if query=$(video_words "$cmd" "$rules"); then
                case "$cmd" in
                    抖音*) media_value="抖音搜索$query";;
                    视频*) media_value="视频搜索$query";;
                    *) media_value="B站搜索$query";;
                esac
                media_action=play; return 0
            fi;;
    esac
    cmd=$(printf '%s' "$cmd" | tr -d '[:space:]')
    if [ -n "$media_owner" ] || [ -s /tmp/lx06-online-music/play-request ]; then
        case "$cmd" in
            single|cancel|ordered|shuffle|page|next|previous|stop|replay|resume) return 1;;
            *) choice=$(shared_match "$cmd") || choice=;;
        esac
        case "$choice" in
            next|previous|stop) media_action=$choice; return 0;;
            single|cancel) media_action=mode media_value=$choice; return 0;;
        esac
    fi
    if [ -z "$media_owner" ] && [ ! -s /tmp/lx06-online-music/play-request ]; then
        case "$cmd" in
            *音乐*|*歌*|*故事*|*视频*|*音频*|*播*|*放*|停止*) ;;
            *) return 1;;
        esac
    fi
    local target='(音乐|歌曲|歌|故事|视频|音频|这首歌|讲故事|这个故事|这个视频|播放)'
    local halt='(停|停止|停下|停下来|停一下|停掉|停了|停播|停止播放|停止播|不要听了|不想听|不要再放了|停止一下|结束播放|关掉|关闭|结束|别(再)?播(放)?(了)?|不要(再)?播(放)?(了)?|别(再)?讲(了)?|不要(再)?讲(了)?|不听了|不想听了|别(再)?放(了)?|不要(再)?放(了)?|不播了|不放了|别唱了|别说了)'
    if printf '%s' "$cmd" | grep -Eq "^(先|快|赶紧)?($halt$target?|(把)?$target$halt|别(再)?(放|播|讲)${target}了)(吧|啊|啦|了)?$"; then
        media_action=stop
        return 0
    fi
    [ "$media_owner" = video ] || return 1
    case "$cmd" in
        换一个视频|下一个视频|下个视频) media_action=next;;
        重播|重播这一条|重新播放|再放一遍|再播一遍) media_action=replay;;
        循环播放|列表循环|整页循环|开启循环播放) media_action=mode media_value=整页循环;;
        单调循环) media_action=mode media_value=single;;
        顺序播放) media_action=mode media_value=ordered;;
        *) return 1;;
    esac
}
case "${1:-}" in
    --mcp-match|--mcp-tool|--official-command|--official-music|--music-mcp)
        media_raw=${2:-} media_value= media_action=
        if [ "$1" = --music-mcp ]; then
            media_raw=
            case "${2:-}" in play|mode) media_raw=${3:-};; esac
        fi
        if [ "$media_raw" = self.story.playback ]; then media_raw=${3:-}; fi
        case "$media_raw" in
            '{'*'}') media_raw=$(printf '%s' "$media_raw" | jsonfilter -e '@.query' 2>/dev/null || :);;
        esac
        if [ -n "$media_raw" ] && media_control "$media_raw"; then
            case "$1" in
                --mcp-match) printf 'match\n'; exit 0;;
                --official-music) [ "$#" = 3 ] || exit 2; set -- --official-music "${media_value:-$media_action}" "${3:-}";;
                --official-command) media_official=1; set -- --music-mcp "$media_action" "$media_value";;
                *) set -- --music-mcp "$media_action" "$media_value";;
            esac
        elif [ "$1" = --music-mcp ] || [ "$1" = --official-music ] || [ "$1" = --mcp-tool ] || [ "$1" = --official-command ]; then
            case "$media_raw" in
                视频搜索*|抖音搜索*|抖音播放*|[Bb]站搜索*|[Bb]站播放*|哔哩哔哩搜索*|哔哩哔哩播放*)
                    printf '%s\n' '{"code":1,"message":"请在已配置的平台点播词后说出搜索内容。"}'
                    exit 0;;
            esac
        fi;;
esac
case "${1:-}" in
    --mcp-tool|--mcp-match|--official-command|--story-public-refill|--story-pending-refill|--story-memory-retry)
        media_engine=story;;
    --web-action)
        if [ "${2:-}" = story-clear-played ]; then media_engine=story; fi;;
    --music-mcp|--official-music)
        case "${2:-}" in
            next|previous|replay|resume|stop|mode|single|cancel|ordered|shuffle)
                if [ "$media_owner" = story ]; then
                    media_engine=story
                fi;;
        esac;;
esac
'''


def upgrade_rules():
    # jsonfilter and script-settings can differ in whitespace around ":".
    presets = {f['name']: f.get('default', '') for f in load(MUSIC)[1]['fields']}
    commands = []
    for key, (_, default) in SHARED_WORDS.items():
        old = presets[key]
        if len(default.encode()) > 256 or not re.fullmatch(r'[\u4e00-\u9fff,]+', default):
            raise ValueError(key)
        old = re.sub(r'([\\.*^$[\]])', r'\\\1', old)
        commands.append('s/\\("' + key + '"[[:space:]]*:[[:space:]]*\\)"' + old + '"/\\1"' + default + '"/g')
    return "'" + ';'.join(commands) + "'"


for key, (_, default, _) in VIDEO_WORDS.items():
    DISPATCH = DISPATCH.replace('@@' + key + '@@', default)


def load(name):
    header, extension = (ROOT / name).read_text(encoding='utf-8').split(START, 1)
    schema, script = extension.split(END, 1)
    body, payload = script.split(PAYLOAD, 1)
    return header.splitlines(), json.loads(schema.removeprefix('# ')), body.strip(), payload


DISPATCH = DISPATCH.replace('@@upgrade@@', upgrade_rules()).replace(
    '@@defaults@@', '\n'.join(default for _, default in SHARED_WORDS.values()))


def settings(music, story):
    music.update(title='抖音/B站', description=HELP)
    cookie = music['fields'].pop()
    assert cookie['name'] == 'douyin_cookie'
    fields = {f['name']: f for f in music['fields']}
    fields['mcp_channel_words'].update(label='音乐通道词（MCP / 小爱）')
    fields['preflight_seconds']['label'] = '音乐预检时长（秒）'
    for name, (label, default) in SHARED_WORDS.items():
        fields[name].update(label=label, default=default)
    for f in story['fields']:
        key = f['name']
        if key in ('douyin_cookie', 'mcp_route', 'mcp_channel_words', 'story_next_words', 'story_loop_words', 'story_stop_words'):
            continue
        f['name'] = STORY_KEYS.get(key, key)
        if key == 'preflight_seconds':
            f['label'] = '故事预检时长（秒）'
        if key == 'official_command':
            f.update(label='故事通道词（MCP / 小爱）',
                     default=f['default'].replace('{story}', '{故事名}'),
                     placeholder='例如给孩子讲{故事名}，多个说法用逗号分隔。')
        music['fields'].append(f)
    for name, (label, default, limit) in VIDEO_WORDS.items():
        music['fields'].append(dict(name=name, label=label,
                                    type='textarea', default=default, maxBytes=limit,
                                    placeholder='例如抖音搜索{搜索内容}，多个说法用逗号分隔。'))
    music['fields'].append(dict(fields['music_source_priority'], name='video_source_priority',
                                label='搜索源优先级（仅视频搜索）'))
    fields = {f['name']: f for f in [*music['fields'], cookie]}
    sections = {
        '全局设置': ['mcp_route', 'douyin_cookie', *[k for k in fields if k in SHARED_WORDS or k.startswith('end_dialog_')]],
        '音乐功能配置': ['mcp_channel_words', 'music_source_priority', 'preflight_seconds', 'official_music'],
        '故事功能配置': ['official_command', 'story_source_priority', 'story_preflight_seconds', 'official_story', 'skip_played'],
        '搜索功能配置': ['video_channel_words', 'video_source_priority'],
    }
    music['fields'] = [dict(fields[k], group=g) for g, keys in sections.items() for k in keys]
    assert len(music['fields']) == len(fields) == len({f['name'] for f in music['fields']})
    save = next(a for a in music['actions'] if a['id'] == 'save')
    save['fields'] = [f['name'] for f in music['fields'] if f['name'] != 'douyin_cookie']
    music['actions'].append(next(a for a in story['actions'] if a['id'] == 'story-clear-played'))
    data = json.dumps(music, ensure_ascii=False, separators=(',', ':'))
    if len(data.encode()) >= 16384 or len(HELP.encode()) > 1024 or len(music['fields']) > 28:
        raise ValueError(f'Web88 extension too large: {len(data.encode())}, description {len(HELP.encode())}')
    return START + '# ' + data + '\n' + END


# Presentation stays with the script. Older firmware ignores this comment and
# can still validate the unchanged settings schema and saved values.
PANEL_EN = {
    "全局设置": "General settings",
    "音乐功能配置": "Music",
    "故事功能配置": "Stories",
    "搜索功能配置": "Video search",
    "操作提示": "How to use",
    "音乐 · 播放春天的故事／来点轻音乐": "Music · 播放春天的故事 / 来点轻音乐",
    "故事 · 讲小猪佩奇第3集／讲个睡前故事": "Stories · 讲小猪佩奇第3集 / 讲个睡前故事",
    "搜索 · 抖音搜索新闻／B站播放航拍": "Search · 抖音搜索新闻 / B站播放航拍",
    "停播 · 不听了": "Stop · 不听了",
    "上一首、下一首、单曲循环、取消单曲循环": "Previous, next, repeat one, cancel repeat",
    "下一集、再讲一遍、故事循环、取消故事循环": "Next episode, replay, repeat one, cancel repeat",
    "视频搜索按优先级，指定平台不切换\n首页倒序，播完停。\n上一条、下一条、重播、单条循环、整页循环、取消循环": "Video search uses your source preference. Naming a platform locks it. Newest first, first page only. Previous, next, replay, repeat one, repeat page, cancel repeat.",
    "热门歌曲、流行歌曲、经典老歌、影视歌曲、儿歌、摇滚乐、民谣、古风歌曲、说唱、爵士乐、DJ舞曲、戏曲、红歌民歌、粤语歌曲、闽南语歌曲、英文歌曲、日韩歌曲、轻音乐、伤感情歌、治愈或励志、欢快或轻松、车载音乐、运动健身、广场舞": "Hits, pop, classics, soundtracks, children’s songs, rock, folk, Chinese style, rap, jazz, dance, opera, patriotic and folk songs, Cantonese, Hokkien, English, Japanese and Korean, easy listening, ballads, uplifting, cheerful, driving, workouts and square dance.",
    "睡前故事、绘本故事、习惯养成、科普故事、动物故事、恐龙故事、童话故事、寓言故事、侦探冒险、成语故事、神话故事、民间故事、历史故事、诗词国学、西游记、三国故事、经典名著": "Bedtime, picture books, habits, science, animals, dinosaurs, fairy tales, fables, detective adventures, idioms, myths, folklore, history, poetry, Journey to the West, Three Kingdoms and classics.",
    "搜索通道词（MCP / 小爱）": "Video search triggers (MCP / XiaoAI)",
    "故事通道词（MCP / 小爱）": "Story triggers (MCP / XiaoAI)",
    "搜索源优先级（仅视频搜索）": "Source preference (generic video searches only)",
    "例如给孩子讲{故事名}，多个说法用逗号分隔。": "Example: 给孩子讲{故事名}. Separate phrases with commas.",
    "例如抖音搜索{搜索内容}，多个说法用逗号分隔。": "Example: 抖音搜索{搜索内容}. Separate phrases with commas.",
    "下一条切换词": "Next item phrases",
    "上一条切换词": "Previous item phrases",
    "结束播放词": "Stop playback phrases",
    "单条循环词": "Repeat one item phrases",
    "取消单条循环词": "Cancel repeat phrases"
}


def panel_header():
    # The same file remains installable on RC162, which only reads pairs/rows.
    pairs = [[k, 'end_dialog_' + k.removesuffix('_words')] for k in SHARED_WORDS]
    account_buttons = [['douyin-check', 'douyin-save-cookie', 'douyin-logout'],
                       ['bilibili-login', 'bilibili-logout']]
    layout = {
        'version': 1,
        'pairs': pairs,
        'rows': [[0, *ids] for ids in account_buttons] + [[2, 'story-clear-played']],
        'guide': {'title': '操作提示', 'columns': [[0, 1], [1, 1], [2, 3, 3]]},
        'form': {
            'sections': [
                ['全局设置', 'blue', ['mcp_route', 'douyin_cookie',
                                  *[['@' + a for a in ids] for ids in account_buttons],
                                  *pairs, '#guide']],
                ['音乐功能配置', 'teal', ['mcp_channel_words', 'music_source_priority',
                                       'preflight_seconds', 'official_music']],
                ['故事功能配置', 'violet', ['official_command', 'story_source_priority',
                                         'story_preflight_seconds', 'official_story',
                                         'skip_played', ['@story-clear-played']]],
                ['搜索功能配置', 'amber', ['video_channel_words', 'video_source_priority']],
            ],
            'lines': {'mcp_channel_words': 6, 'official_command': 6, 'video_channel_words': 4},
            'footer': ['load', 'save'],
            'weights': [1, 2],
            'primary': 'save',
        },
        'en': PANEL_EN,
    }
    raw = json.dumps(layout, ensure_ascii=False, separators=(',', ':')).encode()
    encoded = base64.b64encode(raw).decode('ascii')
    if len(encoded) > 6144:
        raise ValueError('Panel declaration exceeds Web88 limit')
    return '# LX06-PANELS: ' + encoded


def build(directory, version):
    headers, music, audio, payload = load(MUSIC)
    story_headers, story, spoken, story_payload = load(STORY)
    if payload != story_payload:
        raise ValueError('Media engine payloads differ')
    headers[1:3] = ['# LX06-LOG-NAME: 抖音/B站', '# LX06-SCRIPT-VERSION: ' + version]
    headers[4:4] = [
        # Legacy account adapters match the following two lines as a pair.
        '# LX06-COMBINED-MEDIA: 1',
        '# LX06-MCP-TOOL: self.story.playback',
        '# LX06-MEDIA-SEARCH: 1',
        '# LX06-MCP-DESCRIPTION: 讲故事、视频搜索、抖音/B站/哔哩哔哩搜索或播放及控制。query 传原话。',
        next(h for h in story_headers if h.startswith('# LX06-MCP-CHANNEL-WORDS:')),
    ]
    headers.extend(h for h in story_headers if h.startswith(('# LX06-SETTINGS:', '# 小爱通道')))
    headers.append(panel_header())
    comma = [['，', ','], 'trimEndComma']
    rules = {k: comma for k in [*SHARED_WORDS, 'mcp_channel_words']}
    for k in ['official_command', 'video_channel_words']:
        rules[k] = [*comma, 'collapseCommas']
    # Keep rule metadata out of legacy column-one voice template scans.
    headers.append('  # LX06-NORMALIZE: ' + json.dumps(rules, ensure_ascii=False, separators=(',', ':')))
    head = '\n'.join(headers) + '\n'
    if len(head.split('# LX06-OFFICIAL-MUSIC:')[0].encode()) > 1024:
        raise ValueError('MCP markers must fit in the first KiB')
    spoken = spoken.replace('kids_story_mcp.sh.log', MUSIC + '.log')
    for old, new in STORY_KEYS.items():
        spoken = spoken.replace('@.values.' + old, '@.values.' + new)
    for work in ('public-refill', 'pending-refill', 'memory-retry'):
        spoken = spoken.replace('--music-' + work, '--story-' + work)
    audio = audio.replace("values=$(get \"$saved\" '@.values') || return 1", "values=$(get \"$saved\" '@.values' | media_upgrade_presets) || return 1")
    spoken = spoken.replace("@.values.story_channel_words", "@.values.official_command")
    data = (head + settings(music, story) + '\n' + DISPATCH + '\nif [ "$media_engine" = story ]; then\n'
            + spoken + '\nelse\n' + audio + '\nfi\n\n' + PAYLOAD + payload)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / MUSIC
    if target.resolve() in ((ROOT / MUSIC).resolve(), (ROOT / STORY).resolve()):
        raise ValueError('Choose an output directory separate from the source')
    target.write_bytes(data.encode())
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination', type=Path)
    parser.add_argument('--version', required=True, type=lambda v: v if re.fullmatch(r'V\d{8}-rc\d+', v) else parser.error('Invalid version'))
    options = parser.parse_args()
    print(build(options.destination, options.version))
