#!/bin/sh
# LX06-LOG-NAME: 音乐
# LX06-SCRIPT-VERSION: V20261216-rc157
# LX06-MUSIC-MCP: 1
# LX06-MUSIC-MCP-ASYNC: 1
# LX06-MUSIC-MCP-FINAL: 1
# LX06-MUSIC-MCP-LOCAL-VOICE: 1
# LX06-MUSIC-MCP-SKIP-TITLE: 1
# LX06-MUSIC-MCP-CHANNEL: 1
# LX06-OFFICIAL-MUSIC: 1
# LX06-OFFICIAL-MUSIC-READY: public
# LX06-MCP-XIAOAI-REPLY: silent
# LX06-RUN: root
# LX06-RESIDENT: on
# WEBD-UNINSTALL-TIMEOUT: 12

# LX06-EXTENSION-BEGIN
# {"version":1,"title":"哔哩哔哩 & 抖音音乐","description":"按歌名　「播放春天的故事」「我要听晴天」\n按歌手　「播放邓紫棋的歌」「播放南拳妈妈的下雨天」\n按分类　「播放经典老歌」「来点轻音乐」\n\n流行与经典　热门歌曲、流行歌曲、经典老歌、影视歌曲、儿歌\n曲风　摇滚乐、民谣、古风歌曲、说唱、爵士乐、DJ舞曲、戏曲、红歌民歌\n语种　粤语歌曲、闽南语歌曲、英文歌曲、日韩歌曲\n心情与场景　轻音乐、伤感情歌、治愈或励志、欢快或轻松、车载音乐、运动健身、广场舞\n\n切换与停止　「上一首」「下一首」「停止播放」\n循环播放　「单曲循环」「取消单曲循环」\n\n用小爱同学点歌，请打开「小爱点歌」。\n歌名含天气、新闻或日期也能点播。查天气请说「查询北京天气预报」。","load":"load","fields":[{"name":"mcp_route","label":"调用方式","type":"select","options":["local","ai"],"optionLabels":["本地直连","云端 AI 判断"],"default":"local"},{"name":"mcp_channel_words","label":"MCP 通道词 / 小爱通道词","type":"textarea","maxBytes":1536,"default":"播放音乐,放音乐,放首歌,放点音乐,随机播放,随便播放,随便听听,随机听歌,抖音热歌,热门歌曲,^(播放一首|播放|我要听|我想听|放首|来一首|来首|听) *(?<歌手>.+)的(专辑)?(?<专辑>.+)(专辑)?(里面|当中|里|中)的(?<歌名>.+)$,^(播放|(我)?(要|想)听|放首|来首|听) *《(?<专辑>.+)》专辑$,^((随机)?播放(歌曲|一首|点)?|随便(播放|放)点|(我)?(要|想)听|(放|来)((一)?首|点)|开点|听) *(?<歌名>.*(热门|最火|好听|儿歌|老歌|粤语|影视|助眠|开车|运动|嗨歌|主题曲|插曲|热歌|榜单|排行).*)$,^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|来点|开点|听) *(?<歌手>.+)的专辑(?<专辑>.+)$,^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|来点|开点|听) *(?<歌手>.+)的(?<专辑>.+)专辑$,^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|来点|开点|听) *专辑(?<专辑>.+)$,^(播放|(我)?(要|想)听|(放|来)(一)?首|听) *(?<专辑>.+)专辑$,^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|放|来点|开点|听) *(?<歌手>.+)的(歌|歌曲|热门歌曲|代表作)$,^(播放(歌曲|一首)?|随便(播放|放)点|我(要|想)听|(放|来)(一)?首|来点|开点|听) *(?<歌手>.+)的(?<歌名>.+)$,^((随机)?播放(歌曲|一首|点)?|随便(播放|放)点|(我)?(要|想)听|(放|来)((一)?首|点)|开点|听) *(?<歌名>.+)$"},{"name":"music_source_priority","label":"音乐源优先级","type":"select","options":["bili_first","douyin_first","bili_only","douyin_only"],"optionLabels":["哔哩哔哩优先（抖音兜底）","抖音优先（哔哩哔哩兜底）","仅使用哔哩哔哩","仅使用抖音"],"default":"bili_first"},{"name":"preflight_seconds","label":"音源预检时长（秒）","type":"number","format":"integer","min":1,"max":5,"default":"2","env":"LX06_MUSIC_PREFLIGHT_SECONDS"},{"name":"official_music","label":"小爱点歌（打开小爱也会用该插件）","type":"checkbox","widget":"switch","default":"true"},{"name":"next_words","label":"下一首歌切换词","type":"text","maxBytes":256,"default":"^((播放)?下一首(歌)?|切到下一首|换一首|换首歌|切歌)$"},{"name":"end_dialog_next","label":"命令后结束对话（小智/豆包/超级小爱）","type":"checkbox","widget":"switch","default":"true"},{"name":"previous_words","label":"上一首歌切换词","type":"text","maxBytes":256,"default":"^((播放)?上一首(歌)?|切到上一首)$"},{"name":"end_dialog_previous","label":"命令后结束对话（小智/豆包/超级小爱）","type":"checkbox","widget":"switch","default":"true"},{"name":"stop_words","label":"结束播放音乐词","type":"text","maxBytes":256,"default":"^((停止|结束)播放(音乐)?|停止音乐|闭嘴|音乐停止|关掉音乐|退出音乐播放|(不要|别)放(音乐)?了)$"},{"name":"end_dialog_stop","label":"命令后结束对话（小智/豆包/超级小爱）","type":"checkbox","widget":"switch","default":"true"},{"name":"single_words","label":"单曲循环词","type":"text","maxBytes":256,"default":"^(开启|打开|这首歌)?单曲循环$"},{"name":"end_dialog_single","label":"命令后结束对话（小智/豆包/超级小爱）","type":"checkbox","widget":"switch","default":"true"},{"name":"cancel_single_words","label":"结束单曲循环词","type":"text","maxBytes":256,"default":"^(取消|关闭|退出|不要)单曲循环$"},{"name":"end_dialog_cancel_single","label":"命令后结束对话（小智/豆包/超级小爱）","type":"checkbox","widget":"switch","default":"true"},{"name":"douyin_cookie","label":"抖音登录凭据（请用小爱-抖音登录工具）","type":"password","maxBytes":2048}],"actions":[{"id":"load","label":"读取配置","fields":[]},{"id":"save","label":"保存","fields":["mcp_route","mcp_channel_words","music_source_priority","preflight_seconds","official_music","next_words","end_dialog_next","previous_words","end_dialog_previous","stop_words","end_dialog_stop","single_words","end_dialog_single","cancel_single_words","end_dialog_cancel_single"]},{"id":"bilibili-login","label":"哔哩哔哩 App 扫码登录","fields":[]},{"id":"bilibili-logout","label":"退出哔哩哔哩登录","fields":[]},{"id":"douyin-check","label":"检测抖音登录","fields":[]},{"id":"douyin-save-cookie","label":"保存抖音凭据","fields":["douyin_cookie"]},{"id":"douyin-logout","label":"退出抖音登录","fields":[]}]}
# LX06-EXTENSION-END

# 音源账号共享。续播只读取音乐曲库，播放历史与偏好不写入故事单。

set -e
music_entry=mcp
official_play_wake=
if [ "${media_official:-0}" = 1 ]; then
    music_entry=official
    { IFS= read -r official_play_wake </tmp/lx06-native-wake; } 2>/dev/null || official_play_wake=
fi
service_name=lx06-online-music
state_dir=/tmp/lx06-online-music
newline='
'
tab=$(printf '\t')
# Reserve working RAM for the stock audio pipeline and concurrent dialogue.
public_audio_reserve_kb=14336
music_log() {
    local _ts _tag _msg="$*" _lf=/tmp/lx06-keeper-logs/online_music_mcp.sh.log _sz
    _ts=$(date '+%Y-%m-%d %H:%M:%S' 2>/dev/null || :)
    case "$_msg" in
        '['*) _tag=;;
        缓存命中\ *|缓存未命中\ *|缓存更新\ *|缓存回退\ *) _tag='[信息] ';;
        已起播*|歌单就绪*|按需补歌单*|队列续播*) _tag='[成功] ';;
        *触发风控*|*冷却*|*回退*|*未通过*|*警告*|*跳过*) _tag='[警告] ';;
        *失败*|*错误*|*异常*|*无可用*) _tag='[错误] ';;
        *) _tag='[信息] ';;
    esac
    if ( umask 077; mkdir -p /tmp/lx06-keeper-logs 2>/dev/null || :
         if [ -f "$_lf" ] && [ ! -L "$_lf" ]; then
             _sz=$(wc -c <"$_lf" 2>/dev/null || echo 0)
             case "$_sz" in ''|*[!0-9]*) _sz=0;; esac
             [ "$_sz" -le 60000 ] || mv -f "$_lf" "$_lf.1" 2>/dev/null || :
         fi
         [ ! -L "$_lf" ] && printf '%s %s%s\n' "$_ts" "$_tag" "$_msg" >>"$_lf" ) 2>/dev/null; then
        :
    else
        printf '%s %s%s\n' "$_ts" "$_tag" "$_msg" >&2
    fi
}
# The MCP launcher may open this script by file descriptor. Resolve it before
# acquiring fd 9 below so the configured priorities and refill path stay tied
# to the installed script, even when that descriptor was 9.
installed_script=$(readlink -f "$0" 2>/dev/null) || installed_script=$0

player() { ubus -t 1 call mediaplayer "$@"; }
get() { printf '%s' "$1" | jsonfilter -e "$2"; }
status() {
    local reply code
    reply=$(ubus -S -t 2 call mediaplayer player_get_play_status) || return "$?"
    code=$(get "$reply" '@.code') || return 1
    [ "$code" = 0 ] || return 1
    get "$reply" '@.info'
}
stopped_status() {
    local attempt=1 info
    while [ "$attempt" -le 3 ]; do
        if info=$(status) && player_fields "$info"; then
            case "$play_status" in 0|3) return 0;; esac
        fi
        attempt=$((attempt + 1))
        [ "$attempt" -le 3 ] || break
        sleep 0.2
    done
    return 1
}
queue() { get "$1" '@.track_list[*]' || :; }

# Read the player fields from one snapshot. jsonfilter emits labelled
# values, so an absent field cannot shift the other fields into its position.
# jsonfilter can return status 1 after emitting the fields that do exist.
player_fields() {
    local fields item key value
    play_status= play_id= play_position= play_duration= play_type=
    fields=$(printf '%s' "$1" | jsonfilter \
        -e 'state=@.status' -e 'kind=@.media_type' -e 'id=@.play_song_detail.audio_id' \
        -e 'pos=@.play_song_detail.position' -e 'length=@.play_song_detail.duration') || :
    while [ -n "$fields" ]; do
        fields=${fields# }
        [ -n "$fields" ] || break
        case "$fields" in *';'*) ;; *) return 1;; esac
        item=${fields%%;*}
        fields=${fields#*;}
        case "$item" in 'export '*=*) ;; *) return 1;; esac
        key=${item%%=*}
        value=${item#*=}
        value=${value#\'}
        value=${value%\'}
        case "$value" in ''|*[!0-9]*) continue;; esac
        case "$key" in
            'export state') play_status=$value;;
            'export kind') play_type=$value;;
            'export id') play_id=$value;;
            'export pos') play_position=$value;;
            'export length') play_duration=$value;;
        esac
    done
    [ -n "$play_status" ]
}
# The stock player's common mode releases URL playback; "common" only pauses it.
stock_aux_active() {
    [ "$(player get_mdc_active_status 2>/dev/null | jsonfilter -e '@.player' 2>/dev/null)" = aux ]
}

stop_player() {
    stock_aux_active && return 1
    ubus -t 4 call mediaplayer player_play_operation '{"action":"stop","media":"common_mode"}'
}
next_track() {
    response=$(player player_play_operation '{"action":"next","media":"common"}') &&
        [ "$(get "$response" '@.code')" = 0 ]
}
stop_refill() { ubus -t 1 call service delete '{"name":"lx06-online-music"}' >/dev/null 2>&1 || :; }
error() { music_log "[警告] $1"; printf '{"code":1,"message":"%s"}\n' "$1"; exit 0; }

uptime_seconds() {
    local elapsed idle
    read -r elapsed idle < /proc/uptime || return 1
    printf '%s' "${elapsed%%.*}"
}

uptime_millis() {
    local elapsed whole fraction
    read -r elapsed _ </proc/uptime || return 1
    whole=${elapsed%.*}
    fraction=${elapsed#*.}
    case "$whole:$fraction" in *[!0-9:]*|:*|*:) return 1;; esac
    [ "${#fraction}" = 2 ] || return 1
    printf '%s\n' "$((whole * 1000 + (1$fraction - 100) * 10))"
}

# Only the worker observing a committed playlist may authorize custom frames.
music_ring_start() {
    local helper release dir=/tmp/lx06-dialog-led
    music_ring_pid=
    helper=/usr/lib/lx06/music-ring
    if [ ! -x "$helper" ]; then
        release=$(installed_music_release) || release="$portable_music_runtime"
        helper="$release/music-ring"
    fi
    [ -f "$helper" ] && [ ! -L "$helper" ] && [ -O "$helper" ] && [ -x "$helper" ] || return 0
    [ -d "$dir" ] || mkdir "$dir" 2>/dev/null || :
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] && [ ! -L "$dir/lease" ] || return 0
    : >>"$dir/lease" || return 0
    rm -f "$state_dir/ring-ready.$$" "$state_dir/ring-yield.$$"
    "$helper" 9>&- </dev/null >/dev/null 2>&1 &
    music_ring_pid=$!
}

music_refill_cleanup() {
    if [ -n "${announce_pid:-}" ]; then
        kill_pid_tree "$announce_pid"
        wait "$announce_pid" 2>/dev/null || :
    fi
    if [ -n "${build_pid:-}" ]; then
        kill_pid_tree "$build_pid"
        wait "$build_pid" 2>/dev/null || :
    fi
    if [ -n "${music_ring_pid:-}" ]; then
        kill "$music_ring_pid" 2>/dev/null || :
        wait "$music_ring_pid" 2>/dev/null || :
        rm -f "$state_dir/ring-ready.$$" "$state_dir/ring-yield.$$"
    fi
    public_drop_stage
}

# Preserve the original gain and stock LED behavior without the optional helper.
music_pcm_led_focus() {
    local tick action event finished kind number owner=- now
    if ! { read -r tick action event finished <"$state_dir/pcm-stock-focus-order"; } 2>/dev/null; then
        return 0
    fi
    [ "$action" = stop ] || return 0
    case "$tick" in ''|*[!0-9]*|??????????*) return 0;; esac
    if { read -r kind number _ </tmp/lx06-native-wake; } 2>/dev/null; then
        case "$kind:$number" in
            local:[0-9]*|official:[0-9]*)
                case "$number" in *[!0-9]*) ;; *) owner="$kind-$number";; esac;;
        esac
    fi
    [ "$owner" = "$finished" ] || return 0
    [ "$event" != idle-observed ] || return 1
    now=$(uptime_seconds) || return 0
    # A short tail allows stock TTS to drain. An LED left behind by a
    # finished dialogue cannot renew focus for the entire playlist.
    [ "$((now * 100 - tick))" -lt 350 ]
}

music_pcm_reconcile_idle() {
    local tick action uptime
    { read -r tick action _ <"$state_dir/pcm-stock-focus-order"; } 2>/dev/null || return 0
    [ "$action" = start ] || return 0
    case "$tick" in ''|*[!0-9]*|??????????*) return 0;; esac
    IFS=' .' read -r uptime _ </proc/uptime || return 0
    [ "$((uptime * 100 - tick))" -ge 2000 ] || return 0
    /bin/wakeup.sh --lx06-music-focus-idle "$tick" >/dev/null 2>&1 || :
}

music_stock_light() (
    local position="$1" flags label silent= dialog=0 speaking=0 rhythm=0 playing=0 labels idle_effect=0 custom=0
    local lease=/tmp/lx06-dialog-led had_gain=0
    local stock_levels=/tmp/lx06-music-duck/stock-levels
    local ready="$state_dir/ring-ready.$$" yield="$state_dir/ring-yield.$$" mixed=0 slot stamp
    if { read -r slot <"$state_dir/public-slot"; } 2>/dev/null && [ -d "$state_dir/public-$slot.pcm" ]; then mixed=1; fi
    if [ -n "${music_ring_pid:-}" ] && kill -0 "$music_ring_pid" 2>/dev/null; then
        custom=1
    elif [ -e "$state_dir/ring-phase" ]; then
        # A command process can race the worker. The worker owns the lamps.
        return 0
    fi
    [ ! -f /tmp/lx06-music-duck/levels ] || return 0
    case "$position" in
        gain-only) [ -f "$stock_levels" ] || return 0;;
        off) ;;
        ''|*[!0-9]*) return 0;;
        *)
            playing=1
            # The native switch controls stock effect 14. A deployed music
            # renderer owns confirmed playback independently of that effect.
            if [ "$custom" = 0 ]; then
                flags=$(player get_playled_status 2>/dev/null | jsonfilter -e '@.info') || return 0
                [ "$flags" = 1 ] || position=off
            fi;;
    esac
    [ -d "$lease" ] || { (umask 077; mkdir "$lease") 2>/dev/null || :; }
    [ -d "$lease" ] && [ ! -L "$lease" ] && [ -O "$lease" ] && [ ! -L "$lease/lease" ] || return 1
    exec 8>>"$lease/lease"
    flock -n -x 8 || return 0
    [ ! -f /tmp/lx06-music-duck/levels ] || return 0
    if [ -r /tmp/silent.flag ]; then read -r silent </tmp/silent.flag || :; fi
    if [ "$silent" = 1 ] && [ "$position" != gain-only ]; then position=off; fi
    flags=$(ubus -t 1 call led status 2>/dev/null | jsonfilter -e '@.info') || return 0
    labels=$(get "$flags" '@.effect[*].type' 2>/dev/null || :)
    for label in $labels; do
        case "$label" in
            1|2|9|11) dialog=1;;
            3) dialog=1 speaking=1;;
            5) [ "$custom" = 1 ] || return 0; idle_effect=1;;
            14) rhythm=1;;
            *) [ "$custom" = 0 ] || : >"$yield"; return 0;;
        esac
    done
    # The ready callback can close the voice hook before the stock effects
    # finish. Refresh focus from the live dialogue effects as well.
    if [ "$mixed" = 1 ]; then
        if [ "$dialog" = 0 ] && [ -f "$state_dir/pcm-stock-focus" ] &&
           [ -f /tmp/lx06-openwakeword/ready ]; then
            music_pcm_reconcile_idle
        fi
        if [ "$dialog" = 1 ] && music_pcm_led_focus && read -r stamp _ </proc/uptime; then
            printf '%s\n' "${stamp%%.*}" >"$state_dir/pcm-stock-effects"
        elif [ -e "$state_dir/pcm-stock-effects" ]; then
            rm -f "$state_dir/pcm-stock-effects"
        fi
    fi
    if [ "$speaking" = 1 ] && [ -f "$stock_levels" ]; then
        /bin/wakeup.sh --lx06-music-stock try-release >/dev/null 2>&1 || :
    fi
    if [ "$position" = gain-only ]; then
        if [ "$custom" = 1 ]; then
            if [ "$dialog" = 1 ]; then : >"$yield"; else rm -f "$ready" "$yield"; fi
        fi
        # A stock TTS handoff can hide the track. Mixer ownership and
        # the dialogue LED lease still suffice to release our gain.
        [ "$dialog" = 1 ] || /bin/wakeup.sh --lx06-music-stock idle >/dev/null 2>&1 || :
        if [ ! -f "$stock_levels" ]; then music_trace stock-gain-released; fi
        return 0
    fi
    if [ "$dialog" = 1 ]; then
        [ "$custom" = 0 ] || : >"$yield"
        if [ "$playing" = 1 ] && [ "$speaking" = 0 ] && [ "$mixed" = 0 ]; then
            if [ -f "$stock_levels" ]; then had_gain=1; fi
            /bin/wakeup.sh --lx06-music-stock active >/dev/null 2>&1 || :
            if [ "$had_gain" = 0 ] && [ -f "$stock_levels" ]; then music_trace stock-gain-held; fi
        fi
        # The wrappers acquire this same lease. Call the LED service while
        # holding it so a wrapper cannot silently skip our transition.
        [ "$rhythm" = 0 ] || ubus -t 1 call led shut '{"L":14}' >/dev/null 2>&1 || :
        return 0
    fi
    if [ -f "$stock_levels" ]; then
        if [ "$rhythm" = 1 ] && [ "$custom" = 0 ]; then
            /bin/wakeup.sh --lx06-music-stock try-release >/dev/null 2>&1 || :
        else
            /bin/wakeup.sh --lx06-music-stock idle >/dev/null 2>&1 || :
        fi
        [ ! -f "$stock_levels" ] || return 0
        music_trace stock-gain-released
    fi
    if [ "$custom" = 1 ]; then
        if [ "$position" = off ]; then
            rm -f "$ready" "$yield"
            return 0
        fi
        # Yield until the targeted stock effects have been relinquished.
        if [ "$idle_effect$rhythm" != 00 ]; then
            rm -f "$ready"
            if [ "$idle_effect" = 1 ]; then ubus -t 1 call led shut '{"L":5}' >/dev/null || return 0; fi
            if [ "$rhythm" = 1 ]; then ubus -t 1 call led shut '{"L":14}' >/dev/null || return 0; fi
            flags=$(ubus -t 1 call led status 2>/dev/null | jsonfilter -e '@.info') || return 0
            case "$flags" in *'"effect"'*) ;; *) return 0;; esac
            labels=$(get "$flags" '@.effect[*].type' 2>/dev/null || :)
            [ -z "$labels" ] || return 0
        fi
        : >"$ready"
        rm -f "$yield"
        return 0
    fi
    # The stock player can lose effect 14 during a wake or a track switch.
    # Restore it only with confirmed playback and with the dialogue lease free.
    if [ "$position" != off ] && [ "$rhythm" = 0 ]; then
        ubus -t 1 call led show '{"L":14}' >/dev/null 2>&1 || return 0
    fi
    if [ "$position" = off ]; then
        if [ "$rhythm" = 1 ] && [ -f "$state_dir/ring-present" ]; then
            ubus -t 1 call led shut '{"L":14}' >/dev/null 2>&1 || return 0
        fi
        rm -f "$state_dir/ring-present"
    else
        : >"$state_dir/ring-present"
    fi
)

music_follow_player() {
    local info failures=0
    while [ -f "$state_dir/last-batch" ]; do
        sleep 0.5
        if ! info=$(status) || ! player_fields "$info"; then
            failures=$((failures + 1))
            [ "$failures" -lt 20 ] || return 1
            continue
        fi
        failures=0
        case "$play_status:$play_type" in
            1:3) music_stock_light "$play_position" || :;;
            0:*|2:3|3:*) music_stock_light off || :; return 0;;
        esac
    done
}


music_builtin_artists="|周杰伦|林俊杰|陈奕迅|邓紫棋|周深|薛之谦|毛不易|王菲|张学友|刘德华|郭富城|黎明|谭咏麟|张国荣|梅艳芳|\
李宗盛|罗大佑|周华健|任贤齐|齐秦|张信哲|李健|朴树|许巍|赵雷|陈粒|汪峰|伍佰|刀郎|许嵩|汪苏泷|徐良|\
张杰|张靓颖|田馥甄|张韶涵|蔡依林|孙燕姿|梁静茹|莫文蔚|刘若英|那英|韩红|李荣浩|华晨宇|陶喆|王力宏|\
潘玮柏|罗志祥|萧敬腾|林宥嘉|杨宗纬|李克勤|古巨基|陈慧娴|容祖儿|谢霆锋|郑中基|黄家驹|Beyond|beyond|\
陈百强|许冠杰|郑智化|张雨生|赵传|张宇|巫启贤|费玉清|邓丽君|卓依婷|凤凰传奇|降央卓玛|云朵|谭维维|\
郁可唯|张碧晨|单依纯|袁娅维|周笔畅|李宇春|胡彦斌|胡歌|周传雄|小刚|光良|品冠|曹格|苏打绿|吴青峰|\
魏如萱|徐佳莹|A-Lin|黄丽玲|戴佩妮|范玮琪|郭静|王心凌|杨丞琳|张悬|陈绮贞|蔡健雅|林忆莲|叶倩文|\
辛晓琪|万芳|孟庭苇|周慧敏|苏芮|甄妮|彭佳慧|顺子|张惠妹|萧亚轩|李玟|温岚|弦子|金莎|庄心妍|阿悄|\
本兮|程响|任然|阿悠悠|海来阿木|王琪|大欢|小阿七|半吨兄弟|蓝心羽|陈雪凝|买辣椒也用券|隔壁老樊|颜人中|\
焦迈奇|柳爽|郭顶|方大同|卢广仲|韦礼安|周兴哲|李圣杰|阿杜|迪克牛仔|动力火车|老狼|郑钧|崔健|窦唯|\
张楚|何勇|谢天笑|郝云|宋冬野|马頔|尧十三|李志|陈鸿宇|谢春花|花粥|阿肆|回春丹|棱镜|橘子海|康姆士|\
声音玩具|腰乐队|寸铁|海龟先生|刺猬|达达乐队|麻园诗人|夏日入侵企画|银河快递|队长|黄霄雲|黄霄云|\
刘宇宁|摩登兄弟|王赫野|姚晓棠|林志炫|齐豫|蔡琴|姜育恒|童安格|王杰|陈淑桦|潘越云|苏慧伦|许茹芸|\
许美静|江美琪|梁咏琪|郑秀文|杨千嬅|卢巧音|谢安琪|薛凯琪|卫兰|泳儿|侧田|张敬轩|林峯|陈柏宇|周柏豪|\
洪卓立|麦浚龙|方力申|邓丽欣|吴雨霏|Twins|S.H.E|SHE|五月天|逃跑计划|痛仰|痛仰乐队|新裤子|告五人|\
二手玫瑰|旅行团|落日飞车|万能青年旅店|草东没有派对|房东的猫|筷子兄弟|水木年华|羽泉|信乐团|飞儿乐团|\
南拳妈妈|纵贯线|好妹妹|黑豹乐队|唐朝乐队|零点乐队|花儿乐队|大张伟|时代少年团|TFBOYS|王源|王俊凯|\
易烊千玺|鹿晗|张艺兴|蔡徐坤|于文文|张含韵|尚雯婕|萨顶顶|霍尊|银临|河图|双笙|等什么君|司南|不才|\
李玉刚|屠洪刚|韩磊|孙楠|刘欢|沙宝亮|满文军|庞龙|郑源|欢子|冷漠|六哲|陈瑞|乌兰图雅|乌兰托娅|格格|\
玖月奇迹|小虎队|草蜢|陈小春|郑伊健|张远|陆虎|陈楚生|苏醒|王栎鑫|王铮亮|魏晨|胡夏|张栋梁|林宇中|\
Zyboy忠宇|忠宇|GAI|周延|马思唯|宝石Gem|董宝石|汪东城|范晓萱|阿桑|陈慧琳|黎瑞恩|关淑怡|徐小凤|\
张明敏|费翔|高胜美|韩宝仪|龙飘飘|李翊君|张清芳|陈明|杨钰莹|毛宁|林依轮|景岗山|零点|黑豹|唐朝|\
张震岳|伍思凯|游鸿明|陈升|周治平|黄品源|张洪量|熊天平|陈晓东|苏永康|许志安|梁汉文|刘惜君|黄绮珊|梁博|郑润泽|承桓|王贰浪|\
周迅|赵薇|范冰冰|杨幂|肖战|王一博|檀健次|周震南|小鬼|王琳凯|汪小敏|庄达菲|陈粒|房东的猫|"

# Check if $1 is a known singer/band (local TSV cache col 1 + fast built-in list). Zero network calls!
music_known_artist() {
    local name="${1:-}"
    [ -n "$name" ] && [ "$name" != - ] || return 1
    case "$music_builtin_artists" in *"|$name|"*) return 0;; esac
    if [ -s "${bili_track_cache:-/data/lx06/online-music/bili-track-ids-v1.tsv}" ]; then
        LX06_ART_CHK="$name" awk -F '\t' '
            NF == 7 && $1 == ENVIRON["LX06_ART_CHK"] { found=1; exit }
            END { exit !found }
        ' "${bili_track_cache:-/data/lx06/online-music/bili-track-ids-v1.tsv}" 2>/dev/null && return 0
    fi
    return 1
}

# Split spoken artist/title pairs using the longest matching local artist name.
music_split_artist_title() {
    local phrase="$1" prefix tail cache="${bili_track_cache:-/data/lx06/online-music/bili-track-ids-v1.tsv}"
    [ -r "$cache" ] || cache=/dev/null
    prefix=$(LX06_SONG_PHRASE="$phrase" LX06_SINGERS="$music_builtin_artists" awk -F '\t' '
        function consider(name,   n, rest) {
            n=length(name)
            if (n <= length(best) || name == "-" || index(phrase, name) != 1) return
            rest=substr(phrase, n+1)
            if (name ~ /[A-Za-z0-9]$/ && rest ~ /^[A-Za-z0-9]/) return
            sub(/^[[:space:]]*/, "", rest)
            sub(/^的/, "", rest)
            sub(/^[[:space:]]*/, "", rest)
            if (rest != "" && rest !~ /^(完整|中文|国语|普通话|粤语|英文|英语|日文|日语|韩文|韩语)版$/) best=name
        }
        BEGIN {
            phrase=ENVIRON["LX06_SONG_PHRASE"]
            count=split(ENVIRON["LX06_SINGERS"], names, /[|]/)
            for (i=1; i<=count; i++) consider(names[i])
        }
        NF==7 {consider($1)}
        END {if (best != "") print best}
    ' "$cache") || return 1
    [ -n "$prefix" ] || return 1
    tail=${phrase#"$prefix"}
    tail=$(printf '%s' "$tail" | sed 's/^[[:space:]]*//;s/^的//;s/^[[:space:]]*//')
    [ -n "$tail" ] || return 1
    artist=$prefix; music_title=$tail; scope=song; music_de_confident=artist
    selection="${artist}的${music_title}"; request_text="播放$selection"
}

# Check if "prefix + 的 + suffix" is overwhelmingly a song title containing "的" rather than "歌手的歌名".
music_de_title_like() {
    local pre="$1" suf="$2"
    [ -n "$pre" ] && [ -n "$suf" ] || return 1
    case "$pre" in
        # Locative / temporal / structural endings (e.g. 魔鬼中的天使, 夜空中最亮的星, 夏天的风, 雨后的彩虹)
        *中|*里|*上|*下|*前|*后|*外|*内|*边|*旁|*间|*底|*顶|*处|*时|*候|*年|*月|*天|*夜|*日)
            return 0;;
        # Pronouns / verbs / superlatives / negations / numbers (e.g. 你的答案, 我的歌声里, 最美的期待, 不能说的秘密, 听妈妈的话, 给我一首歌的时间)
        我*|你*|他*|她*|它*|咱*|谁*|什*|这*|那*|最*|不*|没*|别*|会*|能*|要*|想*|爱*|听*|看*|说*|写*|给*|等*|追*|唱*|忘*|留*|走*|来*|去*|飞*|飘*|落*|开*|关*|笑*|哭*|怕*|敢*|懂*|采*|数*|找*|卖*|拔*|一*|两*|三*|四*|五*|六*|七*|八*|九*|十*|百*|千*|万*)
            return 0;;
        # Common family / poetic / adjective / noun prefixes (e.g. 妈妈的话, 隐形的翅膀, 外婆的澎湖湾, 蒲公英的约定, 白色的风车, 月亮代表我的心)
        妈妈|爸爸|父亲|母亲|外婆|外公|爷爷|奶奶|哥哥|姐姐|弟弟|妹妹|宝贝|孩子|小孩|少年|姑娘|女孩|男孩|女人|男人|朋友|恋人|情人|爱人|\
        魔鬼|天使|隐形|月亮|太阳|星星|星空|天空|海洋|大海|海边|春风|秋风|微风|红*|白*|黑*|蓝*|绿*|黄*|紫*|灰*|金*|银*|粉*|\
        简单|温柔|孤独|孤单|寂寞|安静|沉默|熟悉|陌生|幸福|快乐|伤心|难过|痛苦|美丽|漂亮|可爱|亲爱|小小|大大|遥远|平凡|勇敢|自由|永恒|永远|\
        曾经|后来|以后|以前|今天|明天|昨天|今年|去年|青春|岁月|时光|时间|世界|人间|城市|故乡|远方|童话|故事|回忆|往事|梦想|希望|遗憾|错过|约定|承诺|秘密|\
        蜗牛|蝴蝶|玫瑰|蔷薇|蒲公英|向日葵|薰衣草|手写|手心|心动|心碎|失眠|无名|完美|完整|特别|唯一|真正|原来|如果|关于|所有|一切|每个|每次)
            return 0;;
    esac
    # Unknown prefix >= 12 UTF-8 bytes (4+ Chinese chars, e.g. 月亮代表我 / 夜空中最亮 / 父亲写的散文诗) is almost never a singer name
    [ "${#pre}" -ge 12 ] && return 0
    return 1
}

# Classify a "X的Y" phrase into scope=song (confident artist / ambiguous) vs scope=search (song title containing "的").
music_classify_de_phrase() {
    local full="$1" pre suf
    music_de_confident=
    # Handle known artists whose name itself contains "的" (e.g. 房东的猫的云烟成雨)
    case "$full" in
        房东的猫的?*)
            scope=song; artist=房东的猫; music_title=${full#房东的猫的}; selection=$full
            music_de_confident=artist
            return 0;;
    esac
    pre=${full%%的*}
    suf=${full#*的}
    if [ -n "$pre" ] && [ -n "$suf" ]; then
        if music_known_artist "$pre"; then
            scope=song; artist=$pre; music_title=$suf; selection=$full
            music_de_confident=artist
            return 0
        fi
        if music_de_title_like "$pre" "$suf"; then
            scope=search; artist=; music_title=$full; selection=$full
            music_de_confident=title
            return 0
        fi
        scope=song; artist=$pre; music_title=$suf; selection=$full
        music_de_confident=ambiguous
        return 0
    fi
    scope=search; artist=; music_title=$full; selection=$full
    return 0
}

video_scope() {
    local query
    query=$(printf '%s' "$1" | sed -E 's/^(小爱同学|麻烦|请|帮我|给我|嗯|哦|呃|，|。|、|！|？|[[:space:]?!.,])+//;s/[[:space:]]*搜索[[:space:]]*/搜索/')
    case "$query" in
        抖音搜索*) artist=douyin;;
        视频搜索*) artist=auto;;
        [Bb]站搜索*|哔哩哔哩搜索*) artist=bili;;
        *) return 1;;
    esac
    selection=${query#*搜索}
    scope=video
    request_text=$query
}

# Both providers return the publication time in column eight. Keep equal dates
# in source order, leaving entries without a timestamp at the end of this page.
video_page_rows() {
    LC_ALL=C awk -F '\t' '
        NF >= 8 && $6 == "full" && $2+0 > 0 && !seen[$1]++ && n < 20 {
            stamp = ($8 ~ /^[0-9]+$/ ? $8+0 : 0)
            row = $1 FS $2 FS $3 FS $4 FS $5 FS $6 FS
            for (i = ++n; i > 1 && times[i-1] < stamp; i--) {
                times[i] = times[i-1]; rows[i] = rows[i-1]
            }
            times[i] = stamp; rows[i] = row
        }
        END {
            for (i = 1; i <= n; i++) {
                if (bytes + length(rows[i]) + 1 > 8192) break
                print rows[i]; bytes += length(rows[i]) + 1
            }
        }'
}

music_scope() {
    local fields title album
    selection=$(printf '%s' "$1" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
    music_album=
    music_title=
    music_de_confident=
    if video_scope "$selection"; then return 0; fi
    case "$selection" in
        @lx06:*'|'*'|'*)
            fields=${selection#@lx06:}
            artist=${fields%%|*}
            fields=${fields#*|}
            title=${fields%%|*}
            album=${fields#*|}
            case "$album" in *'|'*) return 1;; esac
            [ -n "$artist$title$album" ] || return 1
            music_album=$album
            if [ -n "$title" ] && [ -n "$artist" ]; then
                if [ -z "$album" ]; then
                    music_classify_de_phrase "${artist}的${title}"
                else
                    scope=song; selection="${artist}的$title"; music_title=$title; music_de_confident=artist
                fi
            elif [ -n "$title" ]; then
                if [ -z "$album" ]; then music_scope "$title"; return "$?"; fi
                scope=search; selection=$title; music_title=$title
            elif [ -n "$album" ]; then
                scope=album; selection="专辑$album"
                [ -z "$artist" ] || selection="${artist}的$selection"
            else
                scope=artist; selection="${artist}的歌"
            fi
            request_text="播放$selection"
            return 0;;
    esac
    case "$selection" in
        请*) selection=${selection#请};;
        麻烦*) selection=${selection#麻烦};;
    esac
    case "$selection" in
        给宝宝*) selection=${selection#给宝宝};;
        给小朋友*) selection=${selection#给小朋友};;
        给孩子*) selection=${selection#给孩子};;
        帮我*) selection=${selection#帮我};;
        给我*) selection=${selection#给我};;
    esac
    case "$selection" in
        随机播放*) selection=${selection#随机播放};;
        随机放*) selection=${selection#随机放};;
        随便播放点*) selection=${selection#随便播放点};;
        随便播放*) selection=${selection#随便播放};;
        随便放点*) selection=${selection#随便放点};;
        随便放首*) selection=${selection#随便放首};;
        随便放*) selection=${selection#随便放};;
        播放歌曲*) selection=${selection#播放歌曲};;
        播放一首*) selection=${selection#播放一首};;
        播放点*) selection=${selection#播放点};;
        播放*) selection=${selection#播放};;
        点一首*|听一首*|播一首*|点首*|听首*|播首*|我要听一首*|我想听一首*|想听一首*|要听一首*) selection=${selection#*首};;
        放一下*) selection=${selection#放一下};;
        放一曲*|来一曲*) selection=${selection#*一曲};;
        放一首*) selection=${selection#放一首};;
        放首*) selection=${selection#放首};;
        放点*) selection=${selection#放点};;
        放些*) selection=${selection#放些};;
        放*的歌|放*的歌曲|放*的热门歌曲|放*的代表作) selection=${selection#放};;
        我要听*) selection=${selection#我要听};;
        我想听*) selection=${selection#我想听};;
        要听*) selection=${selection#要听};;
        想听*) selection=${selection#想听};;
        开点*) selection=${selection#开点};;
        来一首*) selection=${selection#来一首};;
        来首*) selection=${selection#来首};;
        来点*) selection=${selection#来点};;
        来些*) selection=${selection#来些};;
        听*) selection=${selection#听};;
    esac
    selection=$(printf '%s' "$selection" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
    artist=
    # Preserve real artist requests like '周杰伦的热门歌曲' / '房东的猫的歌' before generic category matching
    case "$selection" in
        *的歌|*的歌曲|*的热门歌曲|*的代表作)
            local maybe_art=
            case "$selection" in
                *的热门歌曲) maybe_art=${selection%的热门歌曲};;
                *的代表作) maybe_art=${selection%的代表作};;
                *的歌曲) maybe_art=${selection%的歌曲};;
                *的歌) maybe_art=${selection%的歌};;
            esac
            case "$maybe_art" in
                ''|*听|最火|很火|爆火|火|热门|流行|好听|最好听|最新|最近|今年|经典|怀旧|以前|伤感|欢快|开心|快乐|轻松|安静|舒缓|放松|治愈|励志|甜蜜|浪漫|温柔|运动|健身|跑步|开车|车载|睡觉|睡前|助眠|学习|工作|读书|跳舞|广场舞|抖音|网红|网络|华语|中文|国语|粤语|港乐|英文|英语|欧美|日文|日语|韩文|韩语|古风|国风|民谣|摇滚|说唱|爵士|儿童|儿歌|适合*|最近*|今年*|现在*|当下*|大家*|年轻人*|女生*|男生*)
                    ;;
                *)
                    scope=artist; artist=$maybe_art; request_text="播放${artist}的歌"
                    return 0;;
            esac;;
    esac
    case "$selection" in
        ?*的*版) if music_split_artist_title "$selection"; then return 0; fi;;
        ?*的?*)
            # An artist name may itself contain a genre, e.g. 儿歌多多.
            if music_known_artist "${selection%%的*}"; then
                music_classify_de_phrase "$selection"
                request_text="播放$selection"
                return 0
            fi;;
    esac
    case "$selection" in
        ''|歌|首歌|一首歌|歌曲|音乐|首音乐|一首音乐|免费音乐|听歌|听音乐|听首歌|听一首歌|播放音乐|播放歌曲|播放一首歌|播放一首音乐|播放点音乐|放音乐|放首歌|放一首歌|放首音乐|放一首音乐|放点音乐|放点歌|来首歌|来一首歌|来首音乐|来一首音乐|来点音乐|来点歌|播音乐|播首歌|播一首歌|点首歌|随机放歌|随机播放音乐|随机播放歌曲|随机歌曲|随机听歌|随便播放|随便播放音乐|随便听听|随便听|随便放首歌|随便放歌|随便放音乐|推荐歌曲|推荐几首歌)
            scope=random; request_text='随机播放歌曲';;
        *热门歌曲*|*热门音乐*|*热歌*|*最火*|*爆火*|*很火*|*火的歌*|*神曲*|*网红歌*|*网络歌曲*|*新歌*|*最新歌曲*|*排行榜*|*热榜*|*飙升榜*|*榜单*|*KTV*|*ktv*|*好听的歌*|*好听歌曲*|*来点好听*|*抖音热曲*|*抖音热门*|*抖音的歌*)
            selection=热门歌曲; scope=theme; request_text='播放热门歌曲';;
        *儿歌*|*儿童歌曲*|*儿童音乐*|*童谣*|*摇篮曲*|*胎教*|*宝宝巴士*|*贝瓦*)
            selection=儿歌; scope=theme; request_text='播放儿歌';;
        *流行歌曲*|*流行音乐*|*流行歌*|*华语流行*|*流行金曲*|流行|*华语歌曲*|*华语金曲*|*中文歌*|*国语歌*)
            selection=流行歌曲; scope=theme; request_text='播放流行歌曲';;
        *粤语*|*广东歌*|*港乐*|香港老歌)
            selection=粤语歌曲; scope=theme; request_text='播放粤语歌曲';;
        影视歌曲|影视金曲|影视音乐|影视原声|电影歌曲|电视剧歌曲|电影主题曲|电视剧主题曲|影视主题曲|影视插曲|国漫歌曲|OST|ost)
            selection=影视歌曲; scope=theme; request_text='播放影视歌曲';;
        *经典老歌*|*老歌*|*怀旧*|*年代金曲*|经典金曲|*60后*|*70后*|*80后*|*90后*|*八零后*|*九零后*)
            selection=经典老歌; scope=theme; request_text='播放经典老歌';;
        *摇滚*|*乐队歌曲*|重金属|朋克)
            selection=摇滚乐; scope=theme; request_text='播放摇滚乐';;
        *轻音乐*|*纯音乐*|*钢琴曲*|*古筝曲*|*小提琴曲*|*助眠*|*睡眠*|*睡前*|*睡觉*|*催眠*|*冥想*|*放松*|*舒缓*|*安静的歌*|*白噪音*|*班得瑞*|*久石让*)
            selection=轻音乐; scope=theme; request_text='播放轻音乐';;
        *民谣*|*音谣*)
            selection=民谣; scope=theme; request_text='播放民谣';;
        *古风*|*国风*|*中国风*|*戏腔*)
            selection=古风歌曲; scope=theme; request_text='播放古风歌曲';;
        *英文*|*英语歌*|*欧美流行*|*欧美歌曲*|*欧美金曲*|*外文歌*)
            selection=英文歌曲; scope=theme; request_text='播放英文歌曲';;
        *日文*|*日语*|*日本歌*|*韩文*|*韩语*|*韩国歌*|*日韩*|*二次元*|*动漫歌*|*动漫音乐*|*ACG*|*acg*|*KPOP*|*kpop*)
            selection=日韩歌曲; scope=theme; request_text='播放日韩歌曲';;
        *说唱*|*嘻哈*|*饶舌*|*rap*|*RAP*|*hiphop*)
            selection=说唱; scope=theme; request_text='播放说唱';;
        *车载*|*开车*|*自驾*|*兜风*|*公路音乐*)
            selection=车载音乐; scope=theme; request_text='播放车载音乐';;
        *运动*|*健身*|*跑步*|*撸铁*|*燃脂*|*高燃*|*热血*|*提神*)
            selection=运动健身; scope=theme; request_text='播放运动健身歌曲';;
        *嗨歌*|*DJ*|*dj*|*舞曲*|*蹦迪*|*电音*|*电子音乐*|*动感音乐*)
            selection=DJ舞曲; scope=theme; request_text='播放DJ舞曲';;
        *爵士*|*蓝调*|*布鲁斯*|*咖啡厅*|*R\&B*)
            selection=爵士乐; scope=theme; request_text='播放爵士乐';;
        *伤感*|*张感情歌*|情歌|*情歌大全|*经典情歌|*流行情歌|*苦情歌|*抒情歌|*抒情*|*苦情*|*失恋歌*|*失恋音乐*|*难过的歌*|emo|EMO|*emo歌*|*EMO歌*)
            selection=伤感情歌; scope=theme; request_text='播放伤感情歌';;
        治愈励志|治愈或励志|治愈|励志|*治愈歌*|*治愈音乐*|*治愈系*|*励志歌*|*励志音乐*|*正能量歌*|*正能量音乐*|*温暖的歌*)
            selection=治愈励志; scope=theme; request_text='播放治愈励志';;
        欢快轻松|欢快或轻松|欢快|轻松|*欢快歌*|*欢快音乐*|*欢快的歌*|*开心歌*|*开心的歌*|*开心音乐*|*快乐歌*|*快乐的歌*|*快乐音乐*|*轻松歌*|*轻松音乐*|*甜歌*|*甜蜜歌*|*甜蜜的歌*|*浪漫歌*|*浪漫音乐*|*告白歌*|*告白的歌*|*恋爱歌*|*恋爱的歌*|*夏日歌*|*夏日音乐*|*下午茶*|*学习音乐*|*学习歌*|*读书音乐*|*工作音乐*|*专注音乐*|*背景音乐*|BGM|bgm)
            selection=欢快轻松; scope=theme; request_text='播放欢快轻松歌曲';;
        *广场舞*|*草原歌*|*跳舞的歌*)
            selection=广场舞; scope=theme; request_text='播放广场舞';;
        *红歌*|*民歌*|*民族歌曲*|*军歌*|*爱国歌曲*)
            selection=红歌民歌; scope=theme; request_text='播放红歌民歌';;
        *闽南语*|*闽南歌*|*台语*)
            selection=闽南语; scope=theme; request_text='播放闽南语歌曲';;
        *戏曲*|*京剧*|*黄梅戏*|*越剧*|*豫剧*|*评剧*|*秦腔*|*昆曲*|*粤剧*)
            selection=戏曲; scope=theme; request_text='播放戏曲';;
        *专辑*)
            scope=album; request_text="播放$selection";;
        *主题曲|*插曲)
            scope=theme; request_text="播放$selection";;
        *的热门歌曲)
            scope=artist; artist=${selection%的热门歌曲}; request_text="播放${artist}的歌";;
        *的代表作)
            scope=artist; artist=${selection%的代表作}; request_text="播放${artist}的歌";;
        *的歌曲)
            scope=artist; artist=${selection%的歌曲}; request_text="播放${artist}的歌";;
        *的歌)
            scope=artist; artist=${selection%的歌}; request_text="播放${artist}的歌";;
        *的?*)
            music_classify_de_phrase "$selection"; request_text="播放$selection";;
        *)
            scope=search; request_text="播放$selection";;
    esac
    [ "$scope" != song ] || [ -n "$artist" ]
}

title_matches() {
    [ "$(printf %s "$1" | tr '[:upper:]' '[:lower:]')" = "$(printf %s "$2" | tr '[:upper:]' '[:lower:]')" ]
}

catalog_line() {
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" \
        "$(printf %s "$4" | tr -d '\r\n\t')" "$(printf %s "$5" | tr -d '\r\n\t')" "${7:-full}" "${6:-}"
}

portable_music_runtime=/data/lx06/music-provider-runtime
bundled_music_sha=73ccd053741189f6780595d3022e24d2173de1732601d350e6b83d42ccb6ad7a
bili_track_cache_dir=/data/lx06/online-music
bili_track_cache=/data/lx06/online-music/bili-track-ids-v1.tsv
dy_url_store=/data/lx06/online-music/dy-aac-urls.tsv
legacy_douyin_track_cache=/data/lx06/online-music/douyin-track-ids-v1.tsv
douyin_account=/data/lx06/music-accounts/douyin
douyin_ua='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
case "${installed_script##*/}" in
    ''|.*|*[!a-zA-Z0-9_.-]*) bundle_cache=;;
    *) bundle_cache=/tmp/lx06-music-bundle;;
esac

# Legacy installs may still have a complete release on DATA.
installed_music_release() (
    local base="$portable_music_runtime/releases" selected dir item
    for dir in "$portable_music_runtime" "$base"; do
        [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
        case "$(LC_ALL=C ls -ld "$dir")" in drwx------\ *) ;; *) return 1;; esac
    done
    [ -f "$base/current" ] && [ ! -L "$base/current" ] && [ -O "$base/current" ] || return 1
    IFS= read -r selected < "$base/current" || return 1
    case "$selected" in ''|.*|*[!a-zA-Z0-9_.-]*) return 1;; esac
    dir="$base/$selected"
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    case "$(LC_ALL=C ls -ld "$dir")" in drwx------\ *) ;; *) return 1;; esac
    for item in bilibili-catalog bilibili-pcm music-ring login.sh qr-png; do
        [ -f "$dir/$item" ] && [ ! -L "$dir/$item" ] && [ -O "$dir/$item" ] &&
            [ -x "$dir/$item" ] || return 1
    done
    printf '%s\n' "$dir"
)

bundled_music_release() (
    [ -n "$bundle_cache" ] && [ -d "$bundle_cache" ] && [ ! -L "$bundle_cache" ] &&
        [ -O "$bundle_cache" ] || return 1
    local dir="$bundle_cache/$bundled_music_sha" item
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    for item in bilibili-catalog login.sh qr-png douyin-helper music-pcm chrome-fetch; do
        [ -f "$dir/$item" ] && [ ! -L "$dir/$item" ] && [ -O "$dir/$item" ] &&
            [ -x "$dir/$item" ] || return 1
    done
    printf '%s\n' "$dir"
)

lock_music_bundle() {
    [ -d "$bundle_cache" ] && [ ! -L "$bundle_cache" ] && [ -O "$bundle_cache" ] || return 1
    [ ! -e "$bundle_cache/lock" ] || { [ -f "$bundle_cache/lock" ] && [ -O "$bundle_cache/lock" ]; } || return 1
    [ ! -L "$bundle_cache/lock" ] || return 1
    exec 8>"$bundle_cache/lock"
    flock -x 8
}

clear_music_bundle_stage() {
    [ ! -e "$1" ] && [ ! -L "$1" ] && return 0
    [ -d "$1" ] && [ ! -L "$1" ] && [ -O "$1" ] &&
        rm -f "$1/payload.gz" "$1/bilibili-catalog" "$1/login.sh" "$1/qr-png" "$1/bili-track-ids.tsv" "$1/douyin-helper" "$1/music-pcm" "$1/chrome-fetch" && rmdir "$1"
}

prune_music_bundle_dir() {
    local root="$1" keep="${2:-}" version digest
    [ -d "$root" ] && [ ! -L "$root" ] && [ -O "$root" ] || return 0
    for version in "$root"/*; do
        [ -e "$version" ] || continue
        [ "$version" != "$root/lock" ] || continue
        digest=${version##*/}
        [ "$digest" != "$keep" ] || continue
        [ "${#digest}" -eq 64 ] || continue
        case "$digest" in *[!a-f0-9]*) continue;; esac
        if [ -d "$version" ] && [ ! -L "$version" ] && [ -O "$version" ]; then
            clear_music_bundle_stage "$version/stage" 2>/dev/null || :
            rm -f "$version/bilibili-catalog" "$version/login.sh" "$version/qr-png" \
                "$version/bili-track-ids.tsv" "$version/douyin-helper" "$version/music-pcm" "$version/chrome-fetch" 2>/dev/null || :
            rmdir "$version" 2>/dev/null || :
        fi
    done
    if [ -z "$keep" ]; then
        rm -f "$root/lock" 2>/dev/null || :
        rmdir "$root" 2>/dev/null || :
    fi
}

prune_music_runtime_tmp() {
    local legacy f pid
    prune_music_bundle_dir "$bundle_cache" "$bundled_music_sha"
    for legacy in /tmp/lx06-music-bundle-online_music_mcp.sh /tmp/lx06-music-bundle-kids_story_mcp.sh; do
        [ "$legacy" != "$bundle_cache" ] && [ -d "$legacy" ] && prune_music_bundle_dir "$legacy" ''
    done
    if [ -d "$state_dir" ] && [ ! -L "$state_dir" ] && [ -O "$state_dir" ]; then
        for f in "$state_dir"/ring-ready.* "$state_dir"/ring-yield.*; do
            [ -e "$f" ] || continue
            pid=${f##*.}
            case "$pid" in ''|*[!0-9]*) continue;; esac
            kill -0 "$pid" 2>/dev/null || rm -f "$f" 2>/dev/null || :
        done
        find "$state_dir" -maxdepth 1 -name 'dy-aac-*' -type f -mtime +0 -delete 2>/dev/null || :
    fi
}

# Pre-create cache directory, lock file, and seeded TSV track cache on install/load/play
# so runtime cache lookups and inserts never fail on missing directories or permissions.
ensure_bili_track_cache() (
    local seed="${1:-}" tmp
    umask 077
    mkdir -p "$bili_track_cache_dir" /data/lx06/music-accounts 2>/dev/null || return 1
    [ -d "$bili_track_cache_dir" ] && [ ! -L "$bili_track_cache_dir" ] && [ -O "$bili_track_cache_dir" ] || return 1
    chmod 700 "$bili_track_cache_dir" /data/lx06/music-accounts 2>/dev/null || :
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 1
    chmod 600 "$bili_track_cache_dir/.cache.lock" 2>/dev/null || :
    flock -x 6 || return 1
    if [ ! -s "$bili_track_cache" ]; then
        if [ -n "$seed" ] && [ -s "$seed" ] && [ ! -L "$seed" ]; then
            tmp=$(mktemp "$bili_track_cache_dir/.bili-seed.XXXXXX") || return 1
            if cp "$seed" "$tmp" && chmod 600 "$tmp" && mv -f "$tmp" "$bili_track_cache"; then
                :
            else
                rm -f "$tmp"
                return 1
            fi
        else
            : >"$bili_track_cache" || return 1
            chmod 600 "$bili_track_cache" 2>/dev/null || :
        fi
    else
        chmod 600 "$bili_track_cache" 2>/dev/null || :
    fi
    if [ -s "$legacy_douyin_track_cache" ] && [ ! -L "$legacy_douyin_track_cache" ] && [ -f "$bili_track_cache" ]; then
        local mtmp
        if mtmp=$(mktemp "$bili_track_cache_dir/.merge-dy.XXXXXX"); then
            awk -F '\t' 'NR==FNR { seen[$4 "|" $5]=1; print; next }
                NF==7 && ($3=="studio" || $3 ~ /^cat:/) && $4=="douyin-aac" && $5 ~ /^[0-9]+$/ && ($6+0)>=45000 && !seen[$4 "|" $5]++ {
                    if ($3=="studio" && $2 ~ /(盘点|天花板|哪一首|推荐一部|十首|串烧|合集|解说|创作的原声)/) next
                    if ($3 ~ /^cat:/ && $2 ~ /(盘点|天花板|哪一首|推荐一部|十首|解说|创作的原声)/) next
                    if (index($2, "\357\277\275") > 0 || length($2) > 48) next
                    print
                }' "$bili_track_cache" "$legacy_douyin_track_cache" >"$mtmp" &&
                chmod 600 "$mtmp" && mv -f "$mtmp" "$bili_track_cache" && rm -f "$legacy_douyin_track_cache" || rm -f "$mtmp"
        fi
    elif [ -e "$legacy_douyin_track_cache" ]; then
        rm -f "$legacy_douyin_track_cache" 2>/dev/null || :
    fi
    [ -f "$bili_track_cache" ] && [ ! -L "$bili_track_cache" ] && [ -w "$bili_track_cache" ]
)

prepare_music_bundle() (
    [ -n "$bundled_music_sha" ] || { ensure_bili_track_cache '' || :; return 0; }
    [ -n "$bundle_cache" ] || return 1
    dir="$bundle_cache/$bundled_music_sha"
    if bundled_music_release >/dev/null; then
        ensure_bili_track_cache "$dir/bili-track-ids.tsv" || return 1
        if [ -d /tmp/lx06-music-bundle-online_music_mcp.sh ] || [ -d /tmp/lx06-music-bundle-kids_story_mcp.sh ]; then
            prune_music_runtime_tmp
        fi
        return 0
    fi
    stage="$dir/stage"
    umask 077
    mkdir "$bundle_cache" 2>/dev/null || :
    lock_music_bundle || return 1
    if bundled_music_release >/dev/null; then
        ensure_bili_track_cache "$dir/bili-track-ids.tsv" || return 1
        return 0
    fi
    mkdir "$dir" 2>/dev/null || :
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    clear_music_bundle_stage "$stage" || return 1
    mkdir "$stage" 2>/dev/null || :
    [ -d "$stage" ] && [ ! -L "$stage" ] && [ -O "$stage" ] || return 1
    trap 'clear_music_bundle_stage "$stage" || :' EXIT
    # BusyBox awk cannot print a NUL byte. Emit octal escapes for shell printf.
    LC_ALL=C awk 'BEGIN { alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/" }
        $0=="# LX06-MUSIC-PAYLOAD-BEGIN" { payload=1; next }
        $0=="# LX06-MUSIC-PAYLOAD-END" { exit }
        payload && /^# data / {
            row=substr($0,8)
            if (length(row)>76 || length(row)%4) exit 1
            for (i=1; i<=length(row); i+=4) {
                a=index(alphabet,substr(row,i,1))-1; b=index(alphabet,substr(row,i+1,1))-1
                c=index(alphabet,substr(row,i+2,1))-1; d=index(alphabet,substr(row,i+3,1))-1
                if (a<0 || b<0) exit 1
                printf "\\0%03o", a*4+int(b/16)
                if (c<0) break
                printf "\\0%03o", (b%16)*16+int(c/4)
                if (d<0) break
                printf "\\0%03o", (c%4)*64+d
            }
            print ""
        }
    ' "$installed_script" |
        while IFS= read -r escaped; do printf '%b' "$escaped" || exit 1; done >"$stage/payload.gz" || return 1
    digest=$(sha256sum "$stage/payload.gz") || return 1
    [ "${digest%% *}" = "$bundled_music_sha" ] || return 1
    tar -xzf "$stage/payload.gz" -C "$stage" || return 1
    for item in bilibili-catalog login.sh qr-png douyin-helper music-pcm chrome-fetch; do
        [ -f "$stage/$item" ] && [ ! -L "$stage/$item" ] && [ -O "$stage/$item" ] &&
            chmod 700 "$stage/$item" && mv -f "$stage/$item" "$dir/$item" || return 1
    done
    if [ -f "$stage/bili-track-ids.tsv" ] && [ ! -L "$stage/bili-track-ids.tsv" ] && [ -O "$stage/bili-track-ids.tsv" ]; then
        chmod 600 "$stage/bili-track-ids.tsv" && mv -f "$stage/bili-track-ids.tsv" "$dir/bili-track-ids.tsv" || return 1
    fi
    ensure_bili_track_cache "$dir/bili-track-ids.tsv" || return 1
    prune_music_runtime_tmp
    bundled_music_release >/dev/null
)

uninstall_music_bundle() (
    [ -n "$bundled_music_sha" ] && [ -n "$bundle_cache" ] || return 0
    if [ -d "$state_dir" ] && [ ! -L "$state_dir" ] && [ -O "$state_dir" ] &&
       { [ -e "$state_dir/public-slot" ] || [ -e "$state_dir/pending-slot" ] ||
         [ -d "$state_dir/public-a.pcm" ] || [ -d "$state_dir/public-b.pcm" ] ||
         [ -e "$state_dir/play-request" ] || [ -e "$state_dir/memory-retry" ]; }; then
        stopped=$(sh "$installed_script" --music-mcp stop '') || return 1
        [ "$(get "$stopped" '@.code')" = 0 ] || return 1
    fi
    for other in /data/lx06/apps/*.sh; do
        [ -f "$other" ] && [ "$other" != "$installed_script" ] || continue
        if grep -q "^bundled_music_sha=$bundled_music_sha\$" "$other" 2>/dev/null; then
            return 0
        fi
    done
    [ ! -e "$bundle_cache" ] && [ ! -L "$bundle_cache" ] && return 0
    lock_music_bundle || return 1
    for version in "$bundle_cache"/*; do
        [ "$version" != "$bundle_cache/lock" ] || continue
        digest=${version##*/}
        [ "${#digest}" -eq 64 ] || return 1
        case "$digest" in *[!a-f0-9]*) return 1;; esac
        [ -d "$version" ] && [ ! -L "$version" ] && [ -O "$version" ] &&
            clear_music_bundle_stage "$version/stage" &&
            rm -f "$version/bilibili-catalog" "$version/login.sh" "$version/qr-png" "$version/bili-track-ids.tsv" "$version/douyin-helper" "$version/music-pcm" "$version/chrome-fetch" &&
            rmdir "$version" || return 1
    done
    rm -f "$bundle_cache/lock" && rmdir "$bundle_cache"
)

music_provider_release() {
    if [ -n "$bundled_music_sha" ]; then
        bundled_music_release
    else
        installed_music_release
    fi
}

bili_parser() (
    local helper release
    if release=$(music_provider_release); then
        exec "$release/bilibili-catalog" "$@"
    fi
    [ -z "$bundled_music_sha" ] || exit 1
    for helper in "$portable_music_runtime/bilibili-catalog" /usr/lib/lx06/bilibili-catalog; do
        [ -x "$helper" ] && [ -f "$helper" ] && [ ! -L "$helper" ] && [ -O "$helper" ] || continue
        exec "$helper" "$@"
    done
    exit 1
)


douyin_helper() (
    local release
    if release=$(music_provider_release) && [ -x "$release/douyin-helper" ]; then
        exec "$release/douyin-helper" "$@"
    fi
    return 1
)

chrome_fetch() (
    local release
    if [ -x /usr/lib/lx06/chrome-fetch ] && [ -f /usr/lib/lx06/chrome-fetch ] && [ ! -L /usr/lib/lx06/chrome-fetch ] && [ -O /usr/lib/lx06/chrome-fetch ]; then
        exec /usr/lib/lx06/chrome-fetch "$@"
    fi
    if release=$(music_provider_release) && [ -x "$release/chrome-fetch" ]; then
        exec "$release/chrome-fetch" "$@"
    fi
    return 1
)

music_source_priority_mode() {
    local saved mode
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    mode=$(get "$saved" '@.values.music_source_priority') || mode=
    case "$mode" in
        bili_first|douyin_first|bili_only|douyin_only) printf '%s\n' "$mode";;
        *) printf '%s\n' bili_first;;
    esac
}

music_end_dialog_flag() {
    local key="$1" saved val
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    val=$(get "$saved" "@.values.$key" 2>/dev/null) || val=
    case "$val" in
        false|0) printf '0\n';;
        *) printf '1\n';;
    esac
}

douyin_account_ready() {
    local cookie
    [ -s "$douyin_account" ] && [ ! -L "$douyin_account" ] && [ -O "$douyin_account" ] || return 1
    IFS= read -r cookie <"$douyin_account" 2>/dev/null || return 1
    case "$cookie" in
        *sessionid=*|*sessionid_ss=*|*sid_guard=*) return 0;;
        *) return 1;;
    esac
}

# Music and stories use the same account and rate limit. FD 5 is local
# to each search/save/logout subshell and is released on exit.
douyin_request_lock() {
    local lock="$state_dir/douyin-request.lock"
    mkdir -m 700 -p "$state_dir" 2>/dev/null || return 1
    [ -d "$state_dir" ] && [ -O "$state_dir" ] && [ ! -L "$state_dir" ] || return 1
    [ ! -L "$lock" ] && { [ ! -e "$lock" ] || { [ -f "$lock" ] && [ -O "$lock" ]; }; } || return 1
    exec 5>>"$lock"
    if [ "$1" = update ]; then flock -x 5; else flock -n -x 5; fi
}

douyin_in_cooldown() {
    local until now
    [ -s "$state_dir/douyin-cooldown" ] && [ ! -L "$state_dir/douyin-cooldown" ] || return 1
    IFS= read -r until <"$state_dir/douyin-cooldown" 2>/dev/null || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(date +%s 2>/dev/null || printf 0)
    [ "$now" -gt 0 ] && [ "$now" -lt "$until" ]
}


bili_in_cooldown() {
    local until now
    [ -s "$state_dir/bili-cooldown" ] && [ ! -L "$state_dir/bili-cooldown" ] || return 1
    IFS= read -r until <"$state_dir/bili-cooldown" 2>/dev/null || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(date +%s 2>/dev/null || printf 0)
    [ "$now" -gt 0 ] && [ "$now" -lt "$until" ]
}

# Gentle per-platform search pacing (0ms on first pick; spaces consecutive requests to avoid WAF burst triggers).
music_search_pace() {
    local site="$1" min_ms="$2" pf="$state_dir/last-search-$1" prev now diff wait_ms
    mkdir -m 700 -p "$state_dir" 2>/dev/null || :
    now=$(uptime_millis 2>/dev/null) || return 0
    if [ -r "$pf" ] && [ ! -L "$pf" ]; then
        IFS= read -r prev <"$pf" 2>/dev/null || prev=0
        case "$prev" in ''|*[!0-9]*) prev=0;; esac
        diff=$((now - prev))
        if [ "$diff" -ge 0 ] && [ "$diff" -lt "$min_ms" ]; then
            wait_ms=$((min_ms - diff))
            if [ "$wait_ms" -ge 1000 ]; then
                sleep "$((wait_ms / 1000)).$(( (wait_ms % 1000) / 100 ))" 2>/dev/null || sleep 1
            elif [ "$wait_ms" -ge 100 ]; then
                sleep "0.$((wait_ms / 100))" 2>/dev/null || :
            fi
            now=$(uptime_millis 2>/dev/null) || now=$((now + wait_ms))
        fi
    fi
    printf '%s\n' "$now" >"$pf" 2>/dev/null || :
}

bili_auth_expired() {
    [ -f "$state_dir/bili-expired" ] && [ ! -L "$state_dir/bili-expired" ] || return 1
    if [ -f "$bili_account" ] && [ "$bili_account" -nt "$state_dir/bili-expired" ]; then
        rm -f "$state_dir/bili-expired" 2>/dev/null || :
        return 1
    fi
    return 0
}

douyin_auth_expired() {
    [ -f "$state_dir/douyin-expired" ] && [ ! -L "$state_dir/douyin-expired" ] || return 1
    if [ -f "$douyin_account" ] && [ "$douyin_account" -nt "$state_dir/douyin-expired" ]; then
        rm -f "$state_dir/douyin-expired" 2>/dev/null || :
        return 1
    fi
    return 0
}

video_priority() {
    local mode
    mode=$(video_setting video_source_priority bili_first 2>/dev/null) || mode=bili_first
    case "$mode" in bili_first|douyin_first|bili_only|douyin_only) printf '%s\n' "$mode";; *) echo bili_first;; esac
}
music_auth_check_prompt() {
    local mode
    mode=$(music_source_priority_mode)
    if [ "${scope:-}" = video ]; then
        if [ "$artist" = auto ]; then mode=$(video_priority); else mode="${artist}_only"; fi
    fi
    case "$mode" in
        bili_only|douyin_only) ;;
        *)
            if bili_account_ready && ! bili_auth_expired && ! bili_in_cooldown; then return 1; fi
            if douyin_account_ready && ! douyin_auth_expired && ! douyin_in_cooldown; then return 1; fi;;
    esac
    case "$mode" in
        douyin_only|douyin_first)
            if douyin_auth_expired; then
                printf '%s\n' '请到管理页面重新登录抖音账号。'
            elif ! douyin_account_ready; then
                printf '%s\n' '请到管理页面登录抖音账号。'
            elif douyin_in_cooldown; then
                printf '%s\n' '抖音暂时限制了访问，请稍后重试。'
            else return 1; fi;;
        *)
            if bili_auth_expired; then
                printf '%s\n' '请到管理页面重新登录哔哩哔哩账号。'
            elif ! bili_account_ready; then
                printf '%s\n' '请到管理页面登录哔哩哔哩账号。'
            elif bili_in_cooldown; then
                printf '%s\n' '哔哩哔哩暂时限制了访问，请稍后重试。'
            else return 1; fi;;
    esac
}

music_auth_error() {
    # Only fixed prompts from music_auth_check_prompt are passed here.
    music_log "[警告] $1"
    if [ "$music_entry" = official ]; then official_speak_prompt "$1"; fi
    printf '{"code":1,"message":"%s","speech":"%s","speech_message":"%s"}\n' "$1" "$1" "$1"
    exit 0
}

official_speak_prompt() {
    local msg="$1"
    [ -n "$msg" ] || return 0
    /bin/wakeup.sh --lx06-music-stock release >/dev/null 2>&1 || :
    (
        . /usr/share/libubox/jshn.sh
        json_init
        json_add_string text "$msg"
        json_add_int play 1
        json_add_int save 0
        ubus -t 3 call mibrain text_to_speech "$(json_dump)" >/dev/null 2>&1
    ) || :
}

music_account_ready() {
    ! music_auth_check_prompt >/dev/null
}

douyin_cdn_url() {
    local rest host
    case "$1" in
        https://*) rest=${1#https://};;
        *) return 1;;
    esac
    case "$1" in *[[:cntrl:]\"\'\ \\]*) return 1;; esac
    host=${rest%%/*}
    [ -n "$host" ] && [ "$host" != "$rest" ] || return 1
    case "$host" in
        *.douyinvod.com|*.douyinstatic.com|*.bytecdn.cn|*.snssdk.com|*.zjcdn.com|*.bytegecko.com|*.pstatp.com|*.amemv.com) return 0;;
        *) return 1;;
    esac
}

# Called only as the final pipeline stage. Use its existing child and exec
# the verified parser directly for a single view, without another ash copy.
music_parse_douyin_page() {
    export LX06_MUSIC_REPORT_RATE=1
    if [ -z "${page_tail:-}" ]; then
        export DOUYIN_ALT_TITLES="$douyin_alt_titles"
        exec "$dy_parser" parse-search "$1" "$2" "$3" "$state_dir"
    fi
    local mode="$1" title="$2" singer="$3" dir reader rc=0
    if [ -z "${page_tail:-}" ] || ! dir=$(mktemp -d "$state_dir/page.XXXXXXXX"); then
        DOUYIN_ALT_TITLES="$douyin_alt_titles" douyin_helper parse-search "$mode" "$title" "$singer" "$state_dir"
        return $?
    fi
    trap 'rm -f "$dir/pipe"; rmdir "$dir" 2>/dev/null || :' EXIT
    if ! mkfifo "$dir/pipe"; then
        rmdir "$dir" 2>/dev/null || :
        DOUYIN_ALT_TITLES="$douyin_alt_titles" douyin_helper parse-search "$mode" "$title" "$singer" "$state_dir"
        return $?
    fi
    # The provider response can exceed the file limit. Stream it to both views.
    ( unset LX06_MUSIC_REPORT_RATE; DOUYIN_ALT_TITLES= douyin_helper parse-search category 热门歌曲 - "$dir" || : ) <"$dir/pipe" >"$page_tail" 2>/dev/null &
    reader=$!
    tee "$dir/pipe" | DOUYIN_ALT_TITLES="$douyin_alt_titles" douyin_helper parse-search "$mode" "$title" "$singer" "$state_dir" || rc=$?
    wait "$reader" || :
    local file
    for file in "$dir"/dy-aac-*; do
        [ -f "$file" ] || continue
        if [ "$rc" = 0 ]; then mv -f "$file" "$state_dir/" || :; else rm -f "$file"; fi
    done
    rm -f "$dir/pipe"
    rmdir "$dir" 2>/dev/null || :
    trap - EXIT
    return "$rc"
}

# All callers capture the result in $(...). That child owns fd 5.
# Cache parsed rows only. Fixed hash slots bound TMP usage even under churn.
# A request/receipt may issue at most two catalog lookups across both sites.
media_catalog() (
    local fn="$1" group="$2" ttl=600 key slot file now then saved status rows rc=0 tmp
    local token="${public_request:-${refill_receipt:-}}" tries=0 last count=0 limit=2 firstid=
    shift
    case "$group:${2:-}" in
        video:*新闻*|video:*最新*|video:*热点*) ttl=120;;
        video:*) ttl=600;;
        story*:*|page-story*:*) ttl=604800;;
        *:*) case "${scope:-}" in
            theme) ttl=43200; [ "${selection:-}" != 热门歌曲 ] || ttl=7200;;
            artist|album) ttl=86400;;
            *) ttl=86400;;
        esac;;
    esac
    umask 077
    key=$(printf '%s\0' "$fn" "$@" "${bili_alt_titles:-}" "${dy_alt_titles:-}" "${douyin_alt_titles:-}" | sha256sum) || return 1
    key=${key%% *}
    slot=${key%"${key#?}"}
    file="$state_dir/catalog-$slot"
    [ ! -L "$file.lock" ] || return 1
    exec 8>"$file.lock"
    until flock -n 8; do
        tries=$((tries+1)); [ "$tries" -lt 120 ] && public_network_allowed || return 5
        sleep 0.1
    done
    now=$(uptime_seconds) || return 1
    if [ -f "$file" ] && [ ! -L "$file" ] &&
       read -r saved then status <"$file" && [ "$saved" = "$key" ]; then
        [ "$status" != miss ] || ttl=300
        if [ "$now" -ge "$then" ] && [ $((now-then)) -lt "$ttl" ]; then
            [ "$status" = hit ] || return 1
            firstid=$(sed -n '2p' "$file" | cut -f1)
            case "$firstid" in
                douyin-aac:*)
                    if [ "${force_fresh:-0}" = 1 ] || ! check_local_url=1 douyin_lookup_aac_url "${firstid#douyin-aac:}" >/dev/null 2>&1; then
                        music_log "目录缓存音源已过期，重新获取"
                        status=stale
                    fi;;
            esac
            if [ "$status" = hit ]; then
                music_log "搜索复用 类型=$group 新增搜索=0"
                tail -n +2 "$file"; return
            fi
        fi
    fi
    public_network_allowed || return 5
    if [ -n "$token" ]; then
        local kind=front
        [ -n "${public_request:-}" ] || kind=follow
        case "$group:${artist:-}" in video:douyin|video:bili) limit=1;; esac
        local budget="$state_dir/catalog-$kind-count"
        [ ! -L "$budget.lock" ] || return 1
        exec 6>"$budget.lock"
        flock -x 6 || return 1
        if [ -f "$budget" ] && [ ! -L "$budget" ] && read -r last count <"$budget" && [ "$last" = "$token" ]; then
            [ "$count" -lt "$limit" ] || { music_log "搜索达到本轮上限 次数=$count"; return 1; }
        else count=0; fi
        count=$((count+1))
        [ ! -L "$budget.new" ] && printf '%s %s\n' "$token" "$count" >"$budget.new" &&
            mv -f "$budget.new" "$budget" || return 1
        exec 6>&-
    fi
    music_log "目录搜索 来源=$fn 类型=$group 本轮次数=$count"
    rows=$("$fn" "$@") || rc=$?
    # Transient errors, cooldowns and expired credentials never become hits.
    case "$rc:$rows" in 0:) status=miss;; 0:*) status=hit;; *) return "$rc";; esac
    if [ "${#rows}" -le 16384 ] && tmp=$(mktemp "$state_dir/.catalog.XXXXXX"); then
        { printf '%s %s %s\n' "$key" "$now" "$status"; printf '%s\n' "$rows"; } >"$tmp" &&
            mv -f "$tmp" "$file" || rm -f "$tmp"
    fi
    [ "$status" = hit ] || return 1
    printf '%s\n' "$rows"
)

douyin_search() {
    # Give the expanded first page a separate key from older truncated results.
    if [ "$1" = video ]; then media_catalog fetch_douyin_video "$@"
    else media_catalog fetch_douyin_search "$@"; fi
}
fetch_douyin_video() { fetch_douyin_search "$@"; }
fetch_douyin_search() {
    local mode="$1" query="$2" req_title="${3:--}" req_singer="${4:--}" page="${5:-1}"
    local cookie enc qs ab ab_enc url rc=0 offset=0 now out=
    douyin_account_ready || return 7
    if douyin_in_cooldown; then return 13; fi
    douyin_request_lock search || return 1
    douyin_in_cooldown && return 13
    douyin_auth_expired && return 12
    music_search_pace douyin 2500
    douyin_in_cooldown && return 13
    # Never send offset>0 (is_load_more without search_id triggers Douyin verify_check).
    offset=0
    IFS= read -r cookie <"$douyin_account" || return 7
    enc=$(douyin_helper urlencode "$query") || return 1
    qs="device_platform=webapp&aid=6383&channel=channel_pc_web&search_channel=aweme_general&enable_history=1&keyword=${enc}&search_source=normal_search&query_correct_type=1&is_filter_search=0&from_group_id=&offset=${offset}&count=10&pc_client_type=1&version_code=190600&version_name=19.6.0&cookie_enabled=true&browser_language=zh-CN&browser_platform=Win32&browser_name=Chrome&browser_version=131.0.0.0&browser_online=true"
    ab=$(douyin_helper sign --ua "$douyin_ua" "$qs") || return 1
    ab_enc=$(douyin_helper urlencode "$ab") || return 1
    url="https://www.douyin.com/aweme/v1/web/general/search/single/?${qs}&a_bogus=${ab_enc}"
    mkdir -m 700 -p "$state_dir" 2>/dev/null || :
    # Pure zero-file streaming pipe (bypasses keeper RLIMIT_FSIZE=256KB for 600KB-1.5MB Douyin JSON!).
    # Multi-variant / multi-'的' / ambiguous / ASR-alias alternates run in-memory inside douyin-helper via DOUYIN_ALT_TITLES.
    local dy_release dy_parser dy_fetch
    dy_release=$(music_provider_release) || return 1
    dy_parser="$dy_release/douyin-helper"
    local response_cap=1572864
    dy_fetch=/usr/lib/lx06/chrome-fetch
    # Stock chrome-fetch silently clamps requests above 2 MiB to 512 KiB.
    # Use the verified bundle for general video searches on existing firmware.
    if [ "$mode" = video ] && [ -n "${bundled_music_sha:-}" ]; then
        dy_fetch="$dy_release/chrome-fetch"
        response_cap=4194304
        music_log "抖音综合搜索 范围=首页 上限=4MiB"
    fi
    if ! { [ -x "$dy_fetch" ] && [ -f "$dy_fetch" ] && [ ! -L "$dy_fetch" ] && [ -O "$dy_fetch" ]; }; then
        dy_fetch="$dy_release/chrome-fetch"
    fi
    [ -x "$dy_parser" ] && [ -x "$dy_fetch" ] && [ -f "$dy_fetch" ] && [ ! -L "$dy_fetch" ] && [ -O "$dy_fetch" ] || return 1
    out=$("$dy_fetch" get --site douyin --url "$url" --account "$douyin_account" \
        --state-dir "$state_dir" --referer "https://www.douyin.com/search/${enc}" \
        --sec-site same-origin --json-only --max-bytes "$response_cap" \
        --connect-timeout 3 --max-time 8 2>/dev/null |
        music_parse_douyin_page "$mode" "$req_title" "$req_singer") || rc=$?
    if [ "$rc" = 12 ]; then
        : >"$state_dir/douyin-expired" 2>/dev/null || :
        music_log "抖音搜歌=登录已过期(2483)，需要重新登录抖音"
        return 12
    fi
    if [ "$rc" = 13 ]; then
        now=$(date +%s 2>/dev/null || printf 0)
        if [ "$now" -gt 0 ]; then
            local pending
            pending=$(mktemp "$state_dir/.dy-wait.XXXXXX") || return 13
            if ! { printf '%s\n' "$((now + 180))" >"$pending" && mv -f "$pending" "$state_dir/douyin-cooldown"; }; then
                rm -f "$pending"
                music_log "[警告] 抖音要求验证，保存冷却状态失败"
                return 13
            fi
        fi
        music_log "[警告] 抖音搜索返回验证要求，暂停请求 3 分钟，按音源设置回退"
        return 13
    fi
    case "$out" in
        *"$newline#preferred-bps="*)
            local best_rate=${out##*"$newline#preferred-bps="}
            out=${out%"$newline#preferred-bps="*}
            case "$best_rate" in
                ''|0|*[!0-9]*) ;;
                *) music_log "抖音搜索 首选音轨=$best_rate bps" ;;
            esac;;
    esac
    if [ "$rc" = 0 ] && [ -n "$out" ]; then
        rm -f "$state_dir/douyin-expired" 2>/dev/null || :
        printf '%s\n' "$out"
        return 0
    fi
    [ "$rc" -ne 0 ] || rc=1
    return "$rc"
}

# The same recording may be reuploaded under a new video id. Only allow an
# exact, full, similar-length row from this response. Never relabel an old URL.
music_refresh_match() {
    ART="$1" TIT="$2" DUR="$3" OLD="$4" awk -F '\t' '
        $1 ~ /^douyin-aac:[0-9]+$/ && $1!="douyin-aac:" ENVIRON["OLD"] &&
        $2 ~ /^[0-9]+$/ && $2>=55000 && $3=="抖音" && $6=="full" &&
        ENVIRON["ART"]!="" && ENVIRON["ART"]!="-" && ("a" $5)==("a" ENVIRON["ART"]) &&
        ("t" $4)==("t" ENVIRON["TIT"]) && $2+0>=ENVIRON["DUR"]-3000 &&
        $2+0<=ENVIRON["DUR"]+3000 {print;exit}'
}

douyin_lookup_aac_url() (
    local aweme_id="$1" force_fresh="${2:-0}" cache_file="$state_dir/dy-aac-$1" out= row_meta= m_art= m_tit= m_q=
    case "$aweme_id" in ''|*[!0-9]*) return 1;; esac
    # 1. Fast path: live /tmp/dy-aac-<id> (checked by pure-C stat + exact hex expiry in URL)
    if [ "$force_fresh" != 1 ] && [ -s "$cache_file" ] && [ ! -L "$cache_file" ] && [ -O "$cache_file" ]; then
        if out=$(douyin_helper url-fresh "$cache_file" 43200 2>/dev/null) && [ -n "$out" ]; then
            printf '%s\n' "$out"
            return 0
        fi
    fi
    [ "${scope:-}" != video ] || return 1
    # 2. Persistent URL companion cache (survives reboots for up to 20h, verified for exact hex expiry!)
    if [ "$force_fresh" != 1 ] && [ -s "$dy_url_store" ] && [ ! -L "$dy_url_store" ]; then
        local u_saved tmp_u
        u_saved=$(awk -F '\t' -v id="$aweme_id" '("id:" $1)==("id:" id) { print $2; if ($3!="") print $3; if ($4!="") print $4; exit }' "$dy_url_store" 2>/dev/null)
        if [ -n "$u_saved" ]; then
            mkdir -m 700 -p "$state_dir" 2>/dev/null || :
            printf '%s\n' "$u_saved" >"$cache_file" 2>/dev/null || :
            if out=$(douyin_helper url-fresh "$cache_file" 0 2>/dev/null) && [ -n "$out" ]; then
                printf '%s\n' "$out"
                return 0
            fi
            rm -f "$cache_file" 2>/dev/null || :
        fi
    fi
    [ "${check_local_url:-0}" != 1 ] || return 1
    # 3. Refresh via general/search/single (HTTP 200; aweme/detail is 403 Argus-blocked) using shared cache artist/title
    douyin_account_ready || return 1
    if [ -r "$bili_track_cache" ]; then
        row_meta=$(awk -F '\t' -v id="$aweme_id" 'NF==7 && $4=="douyin-aac" && ("id:" $5)==("id:" id) { print $1 "\t" $2; exit }' "$bili_track_cache" 2>/dev/null) || row_meta=
    fi
    if [ -n "$row_meta" ]; then
        IFS="$tab" read -r m_art m_tit <<META_EOF
$row_meta
META_EOF
        [ "$m_art" = - ] && m_art=
        m_q="${m_art:+$m_art }${m_tit} 完整版"
        local alt_row refreshed rc=0
        refreshed=$(douyin_search search "$m_q" "${m_tit:--}" "${m_art:--}" 1 2>/dev/null) || rc=$?
        case "$rc" in 7|12|13) return 7;; esac
        if [ -s "$cache_file" ] && out=$(douyin_helper url-fresh "$cache_file" 43200 2>/dev/null) && [ -n "$out" ]; then
            printf '%s\n' "$out"
            return 0
        fi
        if [ -n "${refresh_target:-}" ] && [ "${scope:-}" = artist ] && [ "${artist:-}" = "$m_art" ]; then
            alt_row=$(printf '%s\n' "$refreshed" | music_refresh_match "$m_art" "$m_tit" "$duration" "$aweme_id")
            if [ -n "$alt_row" ] && printf '%s\n' "$alt_row" >"$refresh_target"; then return 14; fi
        fi
        if [ -n "$refreshed" ]; then
            music_log "缓存地址过期，搜索命中其他视频，未匹配原曲或时长"
        else
            music_log "缓存地址过期，没有可用的刷新结果"
        fi
    fi
    return 1
)

douyin_shuffle_rows() {
    local seed="${1:-1}" recent_urls= index cur_row
    if [ -n "${state_dir:-}" ]; then
        if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
            recent_urls=$(head -n 16 "$state_dir/last-mixed-pick" | cut -f1 | tr '\n' ' ')
        fi
        if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
            case "$index" in [1-9]|[1-9][0-9]|100)
                cur_row=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || cur_row=
                [ -z "$cur_row" ] || recent_urls="$recent_urls $(printf '%s\n' "$cur_row" | cut -f1)"
            ;; esac
        fi
    fi
    SEED="$seed" LX06_RECENT_URLS=" $recent_urls " awk -F '\t' '
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 1103515245 + 12345) % 2147483648
                j = (st % i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF >= 6 && !seen[$1]++ {
            if (index(ENVIRON["LX06_RECENT_URLS"], " " $1 " ") > 0) dep[++dn] = $0
            else rows[++n] = $0
        }
        END {
            st = (ENVIRON["SEED"] + 0) + 13
            st = shuf(rows, n, st)
            st = shuf(dep, dn, st)
            for (i = 1; i <= n; i++) print rows[i]
            for (i = 1; i <= dn; i++) print dep[i]
        }
    '
}

douyin_catalog() {
    local page="${1:-}" query= de_q= req_title= req_singer= rows= seed bcount bucket step part= dy_page
    if douyin_in_cooldown; then return 13; fi
    case "$page" in ''|*[!0-9]*) dy_page=1;; *) dy_page=$page;; esac
    case "$scope" in
        song)
            [ "$dy_page" -le 1 ] || return 1
            req_title=${music_title:-${selection#*的}}
            req_singer=${artist:-}
            local dy_num_vars dy_num_q dy_alts
            dy_num_vars=$(music_numeral_variants_clean "$req_title")
            dy_num_q=$(music_title_terms "$dy_num_vars")
            query="${req_singer:+$req_singer }${dy_num_q:-$req_title}"
            dy_alts=$dy_num_vars
            case "$req_title" in
                *的*)
                    de_q=$(music_de_to_space "$req_title")
                    if [ -n "$de_q" ]; then
                        dy_alts="${dy_alts}${newline}song|${de_q}|${req_singer:--}"
                    fi;;
            esac
            query=$(music_with_full_suffix "$query")
            rows=$(douyin_alt_titles="$dy_alts" douyin_search song "$query" "$req_title" "$req_singer" 1) || rows=;;
        search)
            [ "$dy_page" -le 1 ] || return 1
            req_title=${music_title:-$selection}
            local dy_num_vars dy_num_q dy_alts
            dy_num_vars=$(music_numeral_variants_clean "$req_title")
            dy_num_q=$(music_title_terms "$dy_num_vars")
            query="${dy_num_q:-$req_title}"
            dy_alts=$dy_num_vars
            case "$req_title" in
                *的*)
                    de_q=$(music_de_to_space "$req_title")
                    if [ -n "$de_q" ]; then
                        dy_alts="${dy_alts}${newline}search|${de_q}|-"
                    fi;;
            esac
            query=$(music_with_full_suffix "$query")
            rows=$(douyin_alt_titles="$dy_alts" douyin_search search "$query" "$req_title" "-" 1) || rows=;;
        artist)
            case "$dy_page" in
                1) query="${artist} 歌曲 完整版";;
                2) query="${artist} 经典歌曲 完整版";;
                3) query="${artist} 热门歌曲 完整版";;
                *) query="${artist} 代表作 完整版";;
            esac
            rows=$(douyin_search artist "$query" "-" "$artist" 1) || rows=;;
        album)
            req_title=${music_album:-$selection}
            local album_terms
            album_terms=$(music_title_terms "$(music_numeral_variants_clean "$req_title")")
            case "$dy_page" in
                1) query="${artist:+$artist }${album_terms}";;
                2) query="${artist:+$artist }${album_terms} 专辑";;
                *) query="${artist:+$artist }${album_terms} 歌曲";;
            esac
            query=$(music_with_full_suffix "$query")
            rows=$(douyin_search search "$query" "$req_title" "${artist:--}" 1) || rows=;;
        theme)
            req_title=${selection:-${request_text#播放}}
            bcount=$(music_category_bucket_count "$req_title")
            seed=$(music_random_seed 2>/dev/null || printf 1)
            if [ -n "$page" ]; then
                bucket=$(( (seed + page - 1) % bcount ))
                query=$(music_category_query "$req_title" "$bucket" douyin)
                rows=$(douyin_search category "$query" "$req_title" "-" 1) || rows=
            else
                for step in 0; do
                    ! douyin_in_cooldown || break
                    bucket=$(( (seed + step) % bcount ))
                    query=$(music_category_query "$req_title" "$bucket" douyin)
                    part=$(douyin_search category "$query" "$req_title" "-" 1) || part=
                    [ -z "$part" ] || rows=${rows:+$rows$newline}$part
                    [ -n "$rows" ] && break
                done
                [ -z "$rows" ] || rows=$(printf '%s\n' "$rows" | { IFS= read -r best; printf '%s\n' "$best"; douyin_shuffle_rows "$seed"; })
            fi
            if [ -z "$rows" ]; then
                rows=$(music_cache_category_rows "$req_title" douyin_only) || rows=
            fi;;
        chart|random)
            seed=$(music_random_seed 2>/dev/null || printf 1)
            bcount=$(music_category_bucket_count 热门歌曲)
            if [ -n "$page" ]; then
                bucket=$(( (seed + page - 1) % bcount ))
                query=$(music_category_query 热门歌曲 "$bucket" douyin)
                rows=$(douyin_search category "$query" 热门歌曲 "-" 1) || rows=
            else
                for step in 0; do
                    ! douyin_in_cooldown || break
                    bucket=$(( (seed + step) % bcount ))
                    query=$(music_category_query 热门歌曲 "$bucket" douyin)
                    part=$(douyin_search category "$query" 热门歌曲 "-" 1) || part=
                    [ -z "$part" ] || rows=${rows:+$rows$newline}$part
                    [ -n "$rows" ] && break
                done
                [ -z "$rows" ] || rows=$(printf '%s\n' "$rows" | { IFS= read -r best; printf '%s\n' "$best"; douyin_shuffle_rows "$seed"; })
            fi;;
        *) return 1;;
    esac
    [ -n "$rows" ] || return 1
    printf '%s\n' "$rows"
}

douyin_cache_lookup() (
    local want_artist="${1:-}" want_title="${2:-}"
    [ -s "$bili_track_cache" ] && [ -n "$want_title" ] || return 1
    bili_parser --cache-lookup "$bili_track_cache" "$want_artist" "$want_title" douyin-aac
)

douyin_cache_save() (
    local row="$1" url duration source title credit quality extra kind id tmp cache_kind=studio min_ms=55000
    IFS="$tab" read -r url duration source title credit quality extra <<EOF
$row
EOF
    case "$(cat "$state_dir/owner" 2>/dev/null || :)" in story|video) return 0;; esac
    [ "$quality" = full ] && [ "$source" = 抖音 ] || return 0
    case "$url" in
        douyin-aac:*) kind=douyin-aac; id=${url#douyin-aac:};;
        *) return 0;;
    esac
    case "$id" in ''|*[!0-9]*) return 0;; esac
    [ -n "$title" ] || return 0
    [ -n "$credit" ] || credit=-
    case "$title:$credit" in *"$tab"*|*"$newline"*) return 0;; esac
    case "$title" in *盘点*|*天花板*|*哪一首*|*哪首*|*推荐一部*|*十首*|*前十*|*回顾*|*解说*|*分解动作*|*慢动作*|*简单的版本*|*简单版本*|*教大家*|*跟跳*|*创作的原声*) return 0;; esac
    if [ "${scope:-}" != theme ]; then
        case "$title" in *串烧*|*合集*|*合辑*|*专场*|*歌单*) return 0;; esac
    fi
    case "$extra" in ''|*[!0-9]*) extra=1;; esac
    case "$duration" in ''|*[!0-9]*|????????*) return 0;; esac
    local max_ms=900000
    if [ "${scope:-}" = theme ] && [ -n "${selection:-}" ]; then
        cache_kind="cat:${selection}"
        max_ms=7200000
        [ "${selection}" != 儿歌 ] || min_ms=45000
    elif [ "${scope:-}" = album ] && [ -n "${music_album:-${selection:-}}" ]; then
        cache_kind=album
        title=${music_album:-$selection}
        [ -z "${artist:-}" ] || credit=$artist
    fi
    [ "$duration" -ge "$min_ms" ] && [ "$duration" -le "$max_ms" ] || return 0
    umask 077
    mkdir -p "$bili_track_cache_dir" 2>/dev/null || return 0
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 0
    flock -x 6 || return 0
    if [ -r "$bili_track_cache" ] &&
       TRACK_ART="$credit" TRACK_TIT="$title" TRACK_TAG="$cache_kind" TRACK_KIND="$kind" TRACK_ID="$id" awk -F '\t' '
           NF==7 && $1==ENVIRON["TRACK_ART"] && $2==ENVIRON["TRACK_TIT"] && $3==ENVIRON["TRACK_TAG"] && $4==ENVIRON["TRACK_KIND"] && $5==ENVIRON["TRACK_ID"] { found=1; exit }
           END { exit !found }
       ' "$bili_track_cache"; then
        return 0
    fi
    tmp=$(mktemp "$bili_track_cache_dir/.dy-cache.XXXXXX") || return 0
    trap 'rm -f "$tmp"' EXIT
    if [ -r "$bili_track_cache" ]; then
        cat "$bili_track_cache" >"$tmp" || return 0
    fi
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$credit" "$title" "$cache_kind" "$kind" "$id" "$duration" "$extra" >>"$tmp" || return 0
    if [ "$(wc -c <"$tmp")" -le 2097152 ]; then
        mv -f "$tmp" "$bili_track_cache" && chmod 600 "$bili_track_cache" 2>/dev/null || return 0
        trap - EXIT
        music_log "缓存更新 类型=音乐 来源=抖音 分类=$cache_kind 歌手=$credit 歌名=$title ID=$kind:$id"
    fi
    # Also persist fresh 24h CDN mirror URLs so shared cache hits survive speaker reboots!
    if [ -s "$state_dir/dy-aac-$id" ]; then
        local u1= u2= u3= utmp
        { IFS= read -r u1; IFS= read -r u2 || u2=; IFS= read -r u3 || u3=; } <"$state_dir/dy-aac-$id" 2>/dev/null || :
        if douyin_cdn_url "$u1"; then
            if utmp=$(mktemp "$bili_track_cache_dir/.dy-urls.XXXXXX"); then
                if [ -r "$dy_url_store" ]; then
                    awk -F '\t' -v id="$id" '$1 != id { print }' "$dy_url_store" | tail -n 199 >"$utmp" 2>/dev/null || :
                fi
                printf '%s\t%s\t%s\t%s\n' "$id" "$u1" "$u2" "$u3" >>"$utmp" 2>/dev/null &&
                    chmod 600 "$utmp" && mv -f "$utmp" "$dy_url_store" || rm -f "$utmp"
            fi
        fi
    fi
)

douyin_extract_cookie_input() {
    local raw="$1" extracted
    # Also accept pasted "Copy as cURL" (-H 'cookie: ...' or -b '...')
    case "$raw" in
        *"curl "*)
            extracted=$(printf '%s' "$raw" | sed -n "s/.*-[Hb][[:space:]]*['\"]\([Cc]ookie:[[:space:]]*\)\{0,1\}\([^'\"]*sessionid=[^'\"]*\)['\"].*/\2/p" | head -n 1)
            [ -z "$extracted" ] || raw=$extracted;;
    esac
    raw=$(printf '%s' "$raw" | tr -d '\r\n' | sed 's/^[Cc]ookie:[[:space:]]*//; s/^[[:space:]]*//; s/[[:space:]]*$//')
    printf '%s' "$raw"
}

douyin_check_action() (
    local rc=0 rows=
    if ! douyin_account_ready; then
        printf '%s\n' '{"message":"音箱未登录抖音"}'
        return 1
    fi
    if douyin_in_cooldown; then
        printf '%s\n' '{"message":"抖音要求验证，等待期内不发起自检。"}'
        return 1
    fi
    prepare_music_bundle || { printf '%s\n' '{"message":"音乐组件尚未就绪，请稍后再试。"}'; return 1; }
    rows=$(douyin_search song "周杰伦 枫 完整版" "枫" "周杰伦") || rc=$?
    if [ "$rc" = 12 ]; then
        printf '%s\n' '{"message":"音箱抖音登录已失效"}'
    elif [ "$rc" = 0 ] && [ -n "$rows" ]; then
        printf '%s\n' '{"message":"音箱抖音搜歌自检通过"}'
        return 0
    else
        printf '%s\n' '{"message":"音箱抖音自检暂未通过"}'
    fi
    return 1
)

douyin_save_cookie_action() (
    local payload raw cookie tmp
    payload=$(head -c 8193)
    [ "${#payload}" -le 8192 ] || { printf '%s\n' '{"message":"请求体过大。"}'; return 1; }
    raw=$(get "$payload" '@.values.douyin_cookie') || raw=
    cookie=$(douyin_extract_cookie_input "$raw")
    case "$cookie" in
        *sessionid=*|*sessionid_ss=*|*sid_guard=*) ;;
        *)
            printf '%s\n' '{"message":"未检测到有效的抖音登录 Cookie（缺少 sessionid），请先使用小爱-抖音登录工具。"}'
            return 1;;
    esac
    case "$cookie" in
        *[[:cntrl:]\"\']*)
            printf '%s\n' '{"message":"抖音 Cookie 包含非法字符，请重新同步。"}'
            return 1;;
    esac
    douyin_request_lock update || { printf '%s\n' '{"message":"暂时无法保存抖音登录，请稍后重试。"}'; return 1; }
    umask 077
    mkdir -p /data/lx06/music-accounts 2>/dev/null || { printf '%s\n' '{"message":"无法创建账号目录。"}'; return 1; }
    chmod 700 /data/lx06/music-accounts 2>/dev/null || :
    tmp=$(mktemp /data/lx06/music-accounts/.douyin.XXXXXX) || { printf '%s\n' '{"message":"无法创建临时凭据文件。"}'; return 1; }
    printf '%s\n' "$cookie" >"$tmp" && chmod 600 "$tmp" && mv -f "$tmp" "$douyin_account" || {
        rm -f "$tmp"
        printf '%s\n' '{"message":"保存抖音登录凭据失败。"}'
        return 1
    }
    # Saving a login never sends a test search or cancels a server cooldown.
    rm -f "$state_dir/douyin-expired" "$state_dir/douyin-jar.txt" 2>/dev/null || :
    if douyin_in_cooldown; then
        printf '%s\n' '{"message":"抖音登录已保存。平台验证等待期尚未结束，期间不会发起搜索。"}'
    else
        printf '%s\n' '{"message":"抖音登录已保存。首次点播时再连接抖音。"}'
    fi
)

douyin_logout_action() (
    douyin_request_lock update || { printf '%s\n' '{"message":"暂时无法退出抖音，请稍后重试。"}'; return 1; }
    rm -f "$douyin_account" "$state_dir/douyin-expired" "$state_dir/douyin-jar.txt" 2>/dev/null || :
    printf '%s\n' '{"message":"已退出抖音登录，当前仅使用哔哩哔哩音源。"}'
)

bili_logout_action() {
    rm -f "$bili_account" "$state_dir/bili-expired" "$state_dir/bilibili-jar.txt" "$state_dir/bilibili-jar.lock" 2>/dev/null || :
    printf '%s\n' '{"message":"已退出哔哩哔哩登录。"}'
}

bili_account=/data/lx06/music-accounts/bilibili

bili_account_ready() {
    [ -f "$bili_account" ] && [ ! -L "$bili_account" ] && [ -O "$bili_account" ] && [ -s "$bili_account" ] || return 1
    case "$(ls -ld "$bili_account")" in -rw-------\ *) return 0;; *) return 1;; esac
}

# A failed media lookup must not cascade through the rest of the page.
bili_response_guard() {
    local code now
    code=$(jsonfilter -i "$1" -e '@.code' 2>/dev/null) || code=
    case "$code" in
        -101)
            : >"$state_dir/bili-expired" || :
            return 12;;
        -352|-412|-509) ;;
        *) grep -q '"v_voucher"[[:space:]]*:[[:space:]]*"[^"]' "$1" || return 0;;
    esac
    now=$(date +%s) || return 13
    printf '%s\n' "$((now + 180))" >"$state_dir/bili-cooldown" || :
    return 13
}

bili_api() (
    local path="$1" cookie curl_pid= rc=0 parser_mode= requested= singer=
    shift
    case "$path" in x/web-interface/wbi/search/type|x/player/pagelist|x/player/playurl) ;; *) exit 1;; esac
    if [ "$path" = x/web-interface/wbi/search/type ] && [ "${1:-}" = --parse-catalog ]; then
        parser_mode="$2" requested="$3" singer="$4"
        shift 4
    fi
    bili_account_ready || exit 2
    bili_in_cooldown && exit 13
    bili_auth_expired && exit 12
    if [ "$path" = x/web-interface/wbi/search/type ]; then
        music_search_pace bilibili 800
    fi
    cookie=$(head -c 2049 "$bili_account") || exit 1
    [ "${#cookie}" -le 2048 ] || exit 1
    case "$cookie" in *[!A-Za-z0-9%_,=.+/\;\ -]*) exit 1;; DedeUserID=*'; SESSDATA='?*) ;; *) exit 1;; esac
    local temp
    temp=$(mktemp "$state_dir/api.XXXXXX") || exit 1
    trap 'rm -f "$temp"' EXIT
    trap '[ -z "$curl_pid" ] || { kill "$curl_pid" 2>/dev/null || :; wait "$curl_pid" 2>/dev/null || :; }; rm -f "$temp"; exit 1' TERM INT HUP
    exec 6<"$temp" 7>"$temp"
    # A detached keepalive child keeps this Keeper job occupied for 25s.
    # Use the same authenticated HTTPS client in one-shot mode so the
    # next official stop/skip can enter as soon as playback is handed off.
    set -- get --site bilibili --url "https://api.bilibili.com/$path" \
            --account "$bili_account" --state-dir "$state_dir" \
            --referer 'https://www.bilibili.com/' --origin 'https://www.bilibili.com' \
            --sec-site same-site --json-only --max-bytes 130048 \
            --connect-timeout 2 --max-time 4 "$@"
    # A chunked response can exceed old curl's limit. Keep the kernel cap
    # and let chrome-fetch enforce --max-bytes cleanly.
    trap '' XFSZ
    ulimit -f 256 || exit 1
    if [ "${public_background:-0}" = 1 ]; then
        # A superseded playlist must yield the network lock without waiting
        # for its background catalog response to time out.
        exec 8>&7
        chrome_fetch "$@" >&8 2>/dev/null &
        curl_pid=$!
        while kill -0 "$curl_pid" 2>/dev/null; do
            if ! public_network_allowed; then
                kill "$curl_pid" 2>/dev/null || :
                wait "$curl_pid" 2>/dev/null || :
                exit 5
            fi
            sleep .12
        done
        wait "$curl_pid" || rc=$?
        curl_pid=
    else
        chrome_fetch "$@" >&7 2>/dev/null || rc=$?
    fi
    if [ "$rc" != 0 ]; then
        [ -z "$parser_mode" ] || music_trace catalog-transport-failed
        exit 1
    fi
    if ! [ "$(wc -c </proc/self/fd/6)" -le 131072 ]; then
        [ -z "$parser_mode" ] || music_trace catalog-response-rejected
        exit 1
    fi
    bili_response_guard "$temp" || exit "$?"
    if [ -n "$parser_mode" ]; then
        local prc=0 pout= now=
        pout=$(bili_parser "$parser_mode" "$requested" "$singer" <"$temp") || prc=$?
        if [ "$prc" = 12 ]; then
            : >"$state_dir/bili-expired" 2>/dev/null || :
            music_log "[警告] 哔哩哔哩登录已失效(-101)，需要重新扫码登录"
            music_trace catalog-response-rejected
            exit 12
        elif [ "$prc" = 13 ]; then
            now=$(date +%s 2>/dev/null || printf 0)
            if [ "$now" -gt 0 ]; then
                printf '%s\n' "$((now + 180))" >"$state_dir/bili-cooldown" 2>/dev/null || :
            fi
            music_log "[警告] B站接口触发风控冷却(v_voucher, 3分钟) 自动回退抖音"
            music_trace catalog-response-rejected
            exit 13
        elif [ "$prc" != 0 ]; then
            music_trace catalog-response-rejected
            exit 1
        fi
        # 1-HTTP multi-variant in-memory parse: if primary mode missed, re-parse the SAME JSON across
        # newline-separated "mode|title|singer" (or plain whole-title) alternates with 0 extra HTTP!
        if [ -z "$pout" ] && [ -n "${bili_alt_search_title:-}" ]; then
            local alt_spec alt_m alt_t alt_s
            while IFS= read -r alt_spec; do
                [ -n "$alt_spec" ] || continue
                case "$alt_spec" in
                    *'|'*'|'*)
                        alt_m=${alt_spec%%|*}; alt_t=${alt_spec#*|}; alt_s=${alt_t#*|}; alt_t=${alt_t%%|*};;
                    *)
                        alt_m=search; alt_t=$alt_spec; alt_s=;;
                esac
                [ -n "$alt_t" ] || continue
                pout=$(bili_parser "$alt_m" "$alt_t" "$alt_s" <"$temp" 2>/dev/null) || pout=
                [ -z "$pout" ] || break
            done <<BILI_ALT_EOF
$bili_alt_search_title
BILI_ALT_EOF
        fi
        if [ -n "$page_tail" ] && [ -n "$pout" ]; then
            bili_parser random - - <"$temp" >"$page_tail" 2>/dev/null || :
        fi
        rm -f "$state_dir/bili-expired" "$state_dir/bili-cooldown" 2>/dev/null || :
        [ -z "$pout" ] || printf '%s\n' "$pout"
        exit 0
    fi
    cat <&6
)

bili_id() {
    [ "${#1}" = 12 ] || return 1
    case "$1" in *[!A-Za-z0-9]*) return 1;; BV*) return 0;; *) return 1;; esac
}

bili_search() { media_catalog fetch_bili_search "$@"; }
fetch_bili_search() {
    local mode="$1" query="$2" requested="$3" singer="$4" page="${5:-}"
    set -- --data-urlencode 'search_type=video' --data-urlencode "keyword=$query"
    [ -z "$page" ] || set -- "$@" --data-urlencode "page=$page" --data-urlencode order=click
    bili_api x/web-interface/wbi/search/type --parse-catalog "$mode" "$requested" "$singer" "$@"
}

bili_numeric_title() {
    case "$1" in
        *岁|*歲|*夜|*天|*年|*日|*月|*秒|*号|*號|*万字|*萬字) bili_parser --title-hanzi "$1";;
        *) return 1;;
    esac
}

# Kill a worker PID and its children + grandchildren (e.g. subshell -> bili_api -> curl)
# without spawning ps. Bounded single pass over /proc/[0-9]*/stat.
kill_pid_tree() {
    local root="$1" descendants
    case "$root" in ''|*[!0-9]*) return 0;; esac
    [ "$root" -gt 1 ] || return 0
    descendants=$(awk -v root="$root" '
        {
            p = FILENAME; sub(/^\/proc\//, "", p); sub(/\/stat$/, "", p)
            s = $0; sub(/^.*\) /, "", s)
            split(s, f, " ")
            pp[p] = f[2]
        }
        END {
            for (p in pp) if (pp[p] == root) { c1[p] = 1; print p }
            for (p in pp) if (pp[p] in c1 && !(p in c1) && p != root) print p
        }
    ' /proc/[0-9]*/stat 2>/dev/null) || descendants=
    if [ -n "$descendants" ]; then kill $descendants 2>/dev/null || :; fi
    kill "$root" 2>/dev/null || :
    sleep 0.05
    if [ -n "$descendants" ]; then kill -9 $descendants 2>/dev/null || :; fi
    kill -9 "$root" 2>/dev/null || :
}

public_kill_stray_preflight() {
    local scratch killed=0
    for scratch in "$state_dir"/pcm.????????; do
        [ -d "$scratch" ] || continue
        public_pcm_remove_path "$scratch" >/dev/null 2>&1 || :
        killed=1
    done
    [ "$killed" = 1 ]
}

# PID reuse is possible long before a stale request file is collected.
# Check the process start tick and the script opened by the MCP launcher.
public_process_tick() {
    local stat
    IFS= read -r stat <"/proc/$1/stat" || return 1
    set -- ${stat##*) }
    [ "$#" -ge 20 ] && printf '%s\n' "${20}"
}

public_foreground_pid() {
    local pid="$1" ticket="$2" saved start arg fd command
    case "$pid" in ''|*[!0-9]*|0|1|"$$") return 1;; esac
    { read -r saved start <"$state_dir/request-owner"; } 2>/dev/null || return 1
    [ -n "$ticket" ] && [ "$ticket" = "$saved" ] && [ -n "$start" ] || return 1
    command=$(tr '\000' '\n' <"/proc/$pid/cmdline" 2>/dev/null | sed -n '2,3p') || return 1
    arg=${command%%"
"*}
    case "${command#*"
"}" in
        --music-mcp|--mcp-tool|--official-music|--official-command|--music-memory-retry|--story-memory-retry) ;;
        *) return 1;;
    esac
    case "$arg" in
        /proc/self/fd/*)
            fd=${arg##*/}
            case "$fd" in ''|*[!0-9]*) return 1;; esac
            arg="/proc/$pid/fd/$fd";;
    esac
    [ "$arg" -ef "$installed_script" ] && [ "$(public_process_tick "$pid")" = "$start" ]
}

# A control can arrive while a worker is publishing the next item. Bind it
# to the original request across track changes, never a later explicit pick.
public_control_lock() {
    local target= current= tries=0 limit=40
    case "${official_token:-}" in
        *~*) target=${official_token##*~};;
        *) { read -r target _ <"$state_dir/request-owner"; } 2>/dev/null || target=;;
    esac
    [ -z "$target" ] || limit=100
    until flock -n 9; do
        tries=$((tries+1))
        [ "$tries" -lt "$limit" ] || return 1
        sleep 0.05
    done
    if [ -n "$target" ]; then
        { read -r current _ <"$state_dir/request-owner"; } 2>/dev/null || current=
        [ "$current" = "$target" ] || return 2
    fi
    return 0
}

# One stop for the whole player. No title, history or queue lookup.
# Both decoder services belong to this player, even during a cross-over.
public_stop_media() {
    local old_req_pid= slot= pending= retry=0 lanes='a b' failed=0 reply lane
    { read -r _ old_req_pid _ <"$state_dir/play-request"; } 2>/dev/null || old_req_pid=
    { read -r slot <"$state_dir/public-slot"; } 2>/dev/null || slot=
    { read -r pending <"$state_dir/pending-slot"; } 2>/dev/null || pending=
    public_request_begin || return 1
    if [ -d "$state_dir/public-a.pcm" ] || [ -d "$state_dir/public-b.pcm" ]; then
        [ "$slot" != b ] || lanes='b a'
        for lane in $lanes; do public_clear_slot "$lane" || retry=1; done
    elif { [ "$slot" = a ] || [ "$slot" = b ] || [ "$pending" = a ] || [ "$pending" = b ]; } && ! stock_aux_active; then
        # Native URL fallback only. A search alone never owns stock audio.
        reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] && stopped_status || failed=1
    fi
    public_reclaim_old_tasks "$old_req_pid"
    if [ "$retry" = 1 ]; then
        # Retry only after revoking preflight and refill ownership.
        for lane in $lanes; do public_clear_slot "$lane" || failed=1; done
    fi
    if [ "$failed" = 1 ]; then
        # Revoke continuations even when a service refused to stop. Keep
        # the slot and service metadata available for another stop request.
        rm -f "$state_dir/current" "$state_dir/playlist-id" "$state_dir/skip" "$state_dir/play-request"
        return 1
    fi
    public_teardown_music
}

public_request_save() {
    local tick
    tick=$(public_process_tick "$$") || return 1
    printf '%s %s\n' "$public_request" "$tick" >"$state_dir/request-owner.new" &&
        mv -f "$state_dir/request-owner.new" "$state_dir/request-owner" &&
        printf '%s %s %s\n' "$public_request" "$$" "$1" >"$state_dir/play-request.new" &&
        mv -f "$state_dir/play-request.new" "$state_dir/play-request"
}

# Cleanup may run after a newer foreground request, or after the memory
# retry worker inherited the same UUID. Only its current PID owns scratch.
public_request_exit() {
    local id pid until retry=
    public_drop_stage
    [ -n "${public_request:-}" ] && flock -n 9 || return 0
    { read -r id pid until <"$state_dir/play-request"; } 2>/dev/null || return 0
    [ "$id" = "$public_request" ] && [ "$pid" = "$$" ] || return 0
    { read -r retry <"$state_dir/memory-retry"; } 2>/dev/null || :
    [ "$retry" != "$id" ] || return 0
    public_kill_stray_preflight || :
    rm -f "$state_dir/play-request" "$state_dir/request-owner"
}

# Caller already holds control.lock and has replaced play-request. Refill and
# retry are procd services. Search jobs are children of the verified request.
public_reclaim_old_tasks() {
    local old_req_pid="${1:-}" reclaimed=0
    if [ -n "$old_req_pid" ] && [ "$old_req_pid" = "${verified_old_pid:-}" ]; then
        kill_pid_tree "$old_req_pid"
        reclaimed=1
    fi
    if public_kill_stray_preflight; then reclaimed=1; fi
    if [ -f "$state_dir/memory-retry" ]; then
        rm -f "$state_dir/memory-retry" "$state_dir/memory-retry.new"
        ubus -t 1 call service delete '{"name":"lx06-bili-memory-retry"}' >/dev/null 2>&1 || :
        reclaimed=1
    fi
    if refill_running; then
        stop_refill
        reclaimed=1
    fi
    rm -f "$state_dir"/catalog.???????? "$state_dir"/catalog.????????.out \
        "$state_dir/skip" "$state_dir/skip.new" "$state_dir/skip-result" "$state_dir/skip-title"
    public_clear_prepared || :
    if [ -e "$state_dir/pending-slot" ]; then
        local pslot=
        { read -r pslot <"$state_dir/pending-slot"; } 2>/dev/null || pslot=
        case "$pslot" in
            a|b)
                local cur_slot=
                { read -r cur_slot <"$state_dir/public-slot"; } 2>/dev/null || cur_slot=
                if [ "$pslot" != "$cur_slot" ]; then public_clear_slot "$pslot" || :; fi;;
        esac
        public_clear_pending || :
        reclaimed=1
    fi
    [ "$reclaimed" = 0 ] || music_log "资源回收 已停止旧搜索/预检/歌单与下一首准备任务"
}

bili_sanitize_queue_row() {
    local url duration source title credit quality
    IFS="$tab" read -r url duration source title credit quality _ <<EOF
$1
EOF
    printf '%s\t%s\t%s\t%s\t%s\t%s\t\n' "$url" "$duration" "$source" "$title" "$credit" "$quality"
}

bili_sanitize_queue_rows() {
    awk -F '\t' 'NF >= 6 { print $1 "\t" $2 "\t" $3 "\t" $4 "\t" $5 "\t" $6 "\t" }'
}

bili_sanitize_page_rows() {
    local max_ms=480000
    [ "${scope:-}" != theme ] || max_ms=7200000
    awk -F '\t' -v max_ms="$max_ms" 'NF >= 6 && ($2 + 0) >= 100000 && ($2 + 0) <= max_ms { print $1 "\t" $2 "\t" $3 "\t" $4 "\t" $5 "\t" $6 "\t\t500000\t1" }'
}

bili_cache_cid_for_bv() {
    local bv="$1"
    [ -s "$bili_track_cache" ] && bili_id "$bv" || return 1
    awk -F '\t' -v bv="$bv" '
        NF == 7 && $4 == "bili" && index($5, bv ":") == 1 {
            c = substr($5, length(bv) + 2)
            if (c ~ /^[0-9]+$/) { print c; found = 1; exit }
        }
        END { exit !found }
    ' "$bili_track_cache"
}

bili_cache_lookup() {
    local singer="${1:-}" title="${2:-}"
    [ -s "$bili_track_cache" ] && [ -n "$title" ] || return 1
    bili_parser --cache-lookup "$bili_track_cache" "$singer" "$title"
}

bili_cache_artist_rows() (
    local singer="${1:-}" exclude_url="${2:-}" seed mode
    [ -s "$bili_track_cache" ] && [ -n "$singer" ] && [ "$singer" != - ] || return 1
    seed=$(music_random_seed) || seed=29
    mode=$(music_source_priority_mode 2>/dev/null || printf bili_first)
    LX06_CACHE_ART="$singer" LX06_CACHE_EX="$exclude_url" LX06_MODE="$mode" awk -F '\t' -v seed="$seed" '
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 1103515245 + 12345) % 2147483648
                j = (st % i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF == 7 && $3 == "studio" && $1 == ENVIRON["LX06_CACHE_ART"] && ($6 + 0) >= 100000 && ($6 + 0) <= 480000 {
            m = ENVIRON["LX06_MODE"]
            if ($4 == "bili" && $5 ~ /^BV[A-Za-z0-9]{10}(:[0-9]+)?$/) {
                if (m == "douyin_only") next
                bv = $5; sub(/:.*/, "", bv)
                url = "bilibili:" bv
                if (url == ENVIRON["LX06_CACHE_EX"]) next
                r = url "\t" $6 "\t哔哩哔哩\t" $2 "\t" $1 "\tfull\t\t500000\t1"
                if (m == "douyin_first") sec[++sn] = r; else pri[++pn] = r
            } else if ($4 == "douyin-aac" && $5 ~ /^[0-9]+$/) {
                if (m == "bili_only") next
                url = "douyin-aac:" $5
                if (url == ENVIRON["LX06_CACHE_EX"]) next
                r = url "\t" $6 "\t抖音\t" $2 "\t" $1 "\tfull\t\t500000\t1"
                if (m == "douyin_first" || m == "douyin_only") pri[++pn] = r; else sec[++sn] = r
            }
        }
        END {
            if (pn + sn < 1) exit 1
            st = seed + 1
            st = shuf(pri, pn, st)
            st = shuf(sec, sn, st)
            out = 0
            for (i = 1; i <= pn && out < 16; i++) { print pri[i]; out++ }
            for (i = 1; i <= sn && out < 16; i++) { print sec[i]; out++ }
        }
    ' "$bili_track_cache"
)

bili_cache_random_rows() (
    [ -s "$bili_track_cache" ] || return 1
    local seed recent_urls= index cur_row
    seed=$(music_random_seed) || seed=17
    if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
        recent_urls=$(head -n 16 "$state_dir/last-mixed-pick" | cut -f1 | tr '\n' ' ')
    fi
    if [ -s "$state_dir/recent-music" ]; then
        recent_urls="$recent_urls $(cut -f1 "$state_dir/recent-music" | tr '\n' ' ')"
    fi
    if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
        case "$index" in [1-9]|[1-9][0-9]|100)
            cur_row=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || cur_row=
            [ -z "$cur_row" ] || recent_urls="$recent_urls $(printf '%s\n' "$cur_row" | cut -f1)"
        ;; esac
    fi
    local mode
    mode=$(music_source_priority_mode 2>/dev/null || printf bili_first)
    LX06_MODE="$mode" LX06_RECENT_URLS=" $recent_urls " awk -F '\t' -v seed="$seed" '
        function push_row(prov, row, url) {
            if (index(ENVIRON["LX06_RECENT_URLS"], " " url " ") > 0) {
                if (prov == "pri") pdep[++pdn] = row; else sdep[++sdn] = row
            } else {
                if (prov == "pri") pri[++pn] = row; else sec[++sn] = row
            }
        }
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 48271) % 2147483647
                j = int(st / 2147483647 * i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF == 7 && $3 == "studio" && ($6 + 0) >= 100000 {
            m = ENVIRON["LX06_MODE"]
            if ($4 == "bili" && $5 ~ /^BV[A-Za-z0-9]{10}(:[0-9]+)?$/) {
                if (m == "douyin_only") next
                bv = $5; sub(/:.*/, "", bv)
                cid = ""; if (index($5, ":") > 0) { cid = $5; sub(/^[^:]*:/, "", cid) }
                url = "bilibili:" bv
                row = url "\t" $6 "\t哔哩哔哩\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t" cid
                push_row((m == "douyin_first") ? "sec" : "pri", row, url)
            } else if ($4 == "douyin-aac" && $5 ~ /^[0-9]+$/) {
                if (m == "bili_only") next
                url = "douyin-aac:" $5
                row = url "\t" $6 "\t抖音\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t0"
                push_row((m == "douyin_first" || m == "douyin_only") ? "pri" : "sec", row, url)
            }
        }
        END {
            if (pn + sn + pdn + sdn < 1) exit 1
            st = seed + 1
            st = shuf(pri, pn, st)
            st = shuf(sec, sn, st)
            limit = ENVIRON["MUSIC_REFILL_POOL"] == "1" ? 48 : 16
            out = 0
            for (i = 1; i <= pn && out < limit; i++) { print pri[i]; out++ }
            for (i = 1; i <= sn && out < limit; i++) { print sec[i]; out++ }
            for (i = 1; i <= pdn && out < limit; i++) { print pdep[i]; out++ }
            for (i = 1; i <= sdn && out < limit; i++) { print sdep[i]; out++ }
        }
    ' "$bili_track_cache"
)

bili_cache_save() (
    local row="$1" cid="${2:-}" url duration source title credit quality bv saved_bv saved_cid tmp existing=0
    IFS="$tab" read -r url duration source title credit quality _ <<EOF
$row
EOF
    if [ "$quality" = full ] && [ "$source" = 抖音 ]; then douyin_cache_save "$row"; return 0; fi
    case "$(cat "$state_dir/owner" 2>/dev/null || :)" in story|video) return 0;; esac
    [ "$quality" = full ] && [ "$source" = 哔哩哔哩 ] || return 0
    bv=${url#bilibili:}
    bili_id "$bv" || return 0
    [ -n "$title" ] || return 0
    [ -n "$credit" ] || credit=-
    case "$title:$credit" in *"$tab"*|*"$newline"*) return 0;; esac
    case "$title" in *盘点*|*天花板*|*哪一首*|*哪首*|*推荐一部*|*十首*|*前十*|*回顾*|*解说*|*分解动作*|*慢动作*|*简单的版本*|*简单版本*|*教大家*|*跟跳*) return 0;; esac
    if [ "${scope:-}" != theme ]; then
        case "$title" in *串烧*|*合集*|*合辑*|*专场*|*歌单*) return 0;; esac
    fi
    case "$duration" in ''|*[!0-9]*|????????*) return 0;; esac
    local cache_kind=studio min_ms=55000 max_ms=900000
    if [ "${scope:-}" = theme ] && [ -n "${selection:-}" ]; then
        cache_kind="cat:${selection}"
        max_ms=7200000
        [ "${selection}" != 儿歌 ] || min_ms=45000
    elif [ "${scope:-}" = album ] && [ -n "${music_album:-${selection:-}}" ]; then
        cache_kind=album
        title=${music_album:-$selection}
        [ -z "${artist:-}" ] || credit=$artist
    fi
    [ "$duration" -ge "$min_ms" ] && [ "$duration" -le "$max_ms" ] || return 0
    if [ -z "$cid" ] && [ -r "$state_dir/last-resolved-cid" ]; then
        { read -r saved_bv saved_cid <"$state_dir/last-resolved-cid"; } 2>/dev/null || :
        if [ "$saved_bv" = "$bv" ]; then cid=$saved_cid; fi
    fi
    case "$cid" in ''|*[!0-9]*) cid=;; esac
    umask 077
    mkdir -p "$bili_track_cache_dir" 2>/dev/null || return 0
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 0
    flock -x 6 || return 0
    local entry_id="$bv${cid:+:$cid}"
    if [ -r "$bili_track_cache" ] &&
       TRACK_ART="$credit" TRACK_TIT="$title" TRACK_KIND="$cache_kind" TRACK_BV="$bv" TRACK_EID="$entry_id" awk -F '\t' '
           NF==7 && $1==ENVIRON["TRACK_ART"] && $2==ENVIRON["TRACK_TIT"] && $3==ENVIRON["TRACK_KIND"] && $4=="bili" &&
           ($5==ENVIRON["TRACK_EID"] || (ENVIRON["TRACK_EID"]==ENVIRON["TRACK_BV"] && index($5, ENVIRON["TRACK_BV"])==1)) { found=1; exit }
           END { exit !found }
       ' "$bili_track_cache"; then
        return 0
    fi
    tmp=$(mktemp "$bili_track_cache_dir/.bili-cache.XXXXXX") || return 0
    trap 'rm -f "$tmp"' EXIT
    if [ -r "$bili_track_cache" ]; then
        TRACK_ART="$credit" TRACK_TIT="$title" TRACK_KIND="$cache_kind" TRACK_BV="$bv" awk -F '\t' '
            NF==7 && $1==ENVIRON["TRACK_ART"] && $2==ENVIRON["TRACK_TIT"] && $3==ENVIRON["TRACK_KIND"] && $4=="bili" && index($5, ENVIRON["TRACK_BV"])==1 { next }
            { print }
        ' "$bili_track_cache" >"$tmp" || return 0
    fi
    printf '%s\t%s\t%s\tbili\t%s\t%s\t1\n' "$credit" "$title" "$cache_kind" "$entry_id" "$duration" >>"$tmp" || return 0
    if [ "$(wc -c <"$tmp")" -le 2097152 ]; then
        mv -f "$tmp" "$bili_track_cache" || return 0
        trap - EXIT
        music_log "缓存更新 类型=音乐 来源=哔哩哔哩 分类=$cache_kind 歌手=$credit 歌名=$title ID=$entry_id"
    fi
)

bili_number_variants() {
    bili_parser --number-variants "$1" 2>/dev/null || printf '%s\n' "$1"
}

# Print filtered numeral variants one per line (up to 3) for single-query space joining
# and 1-HTTP multi-title in-memory parsing:
#   - Keeps original + natural Arabic/lowercase Chinese forms (e.g. 1000年以后 + 一千年以后)
#   - For *岁/*歲 titles also keeps full uppercase form (e.g. 17岁 + 十七岁 + 拾柒岁)
#   - Skips bare uppercase (拾柒) and unrelated financial uppercase (壹仟年以后)
music_numeral_variants_clean() {
    local title="$1" variants v seen='|' allow_upper=0 cnt=0
    case "$title" in *岁|*歲) allow_upper=1;; esac
    variants=$(bili_number_variants "$title")
    [ -n "$variants" ] || { printf '%s\n' "$title"; return 0; }
    while IFS= read -r v; do
        [ -n "$v" ] || continue
        case "$v" in
            *壹*|*贰*|*貳*|*叁*|*參*|*肆*|*伍*|*陆*|*陸*|*柒*|*捌*|*玖*|*拾*|*佰*|*仟*)
                [ "$allow_upper" = 1 ] || continue
                case "$v" in *岁|*歲) ;; *) continue;; esac;;
        esac
        case "$seen" in *"|$v|"*) continue;; esac
        seen="${seen}${v}|"
        printf '%s\n' "$v"
        cnt=$((cnt + 1))
        [ "$cnt" -lt 3 ] || break
    done <<EOF
$variants
EOF
    [ "$cnt" -gt 0 ] || printf '%s\n' "$title"
}



music_de_to_space() {
    printf '%s' "$1" | sed -e 's/的/ /g' -e 's/  */ /g' -e 's/^ //' -e 's/ $//'
}

# Group numeral spellings at their original word position, then emit each
# search term once. Full, unsplit titles remain available to the parsers.
music_title_terms() {
    printf '%s\n' "$1" | awk '
        {
            gsub(/的/, " ")
            for (i=1; i<=NF; i++) word[i, NR]=$i
            if (NF>width) width=NF
        }
        END {
            for (i=1; i<=width; i++) {
                for (j=1; j<=NR; j++) {
                    term=word[i,j]
                    if (term!="" && !seen[term]++ && count<12) {
                        printf "%s%s", count ? " " : "", term
                        count++
                    }
                }
            }
            print ""
        }'
}

music_with_full_suffix() {
    case "$1" in
        *完整版*) printf '%s\n' "$1";;
        *) printf '%s 完整版\n' "$1";;
    esac
}

# Append unique space-separated tokens from $2 onto $1 (max 12 tokens) for single-HTTP combined queries.
music_append_unique_tokens() {
    local base="$1" extra="$2" out="$1" tok cnt=0
    for tok in $out; do cnt=$((cnt + 1)); done
    for tok in $extra; do
        [ -n "$tok" ] || continue
        case " $out " in
            *" $tok "*) continue;;
        esac
        [ "$cnt" -lt 12 ] || break
        out=${out:+$out }$tok
        cnt=$((cnt + 1))
    done
    printf '%s\n' "$out"
}

# Return 0 only if playing $1 requires ZERO online search requests:
#   - bilibili:BV* plays directly by bvid/cid (0 searches)
#   - douyin-aac:<id> requires a live non-expired CDN URL in $state_dir/dy-aac-<id> or $dy_url_store
music_category_bucket_count() {
    case "$1" in
        儿歌) printf '%s\n' 12;;
        热门歌曲) printf '%s\n' 8;;
        *) printf '%s\n' 4;;
    esac
}

music_category_query() {
    local label="$1" bucket="$2" src="${3:-bili}"
    if [ "$src" = douyin ]; then
        case "$label:$bucket" in
            儿歌:0) printf '%s\n' '#儿歌'; return 0;;
            儿歌:1) printf '%s\n' '#经典儿歌'; return 0;;
            儿歌:2) printf '%s\n' '#宝宝儿歌'; return 0;;
            儿歌:3) printf '%s\n' '#儿童歌曲'; return 0;;
            儿歌:4) printf '%s\n' '#童谣'; return 0;;
            儿歌:5) printf '%s\n' '#宝宝巴士儿歌'; return 0;;
            儿歌:6) printf '%s\n' '#贝瓦儿歌'; return 0;;
            儿歌:7) printf '%s\n' '#儿歌 虫儿飞'; return 0;;
            儿歌:8) printf '%s\n' '#儿歌 小星星'; return 0;;
            儿歌:9) printf '%s\n' '#儿歌 听我说谢谢你'; return 0;;
            儿歌:10) printf '%s\n' '#儿歌 两只老虎'; return 0;;
            儿歌:11) printf '%s\n' '#儿歌 葫芦娃'; return 0;;
            流行歌曲:0) printf '%s\n' '#流行歌曲'; return 0;;
            流行歌曲:1) printf '%s\n' '#华语流行'; return 0;;
            流行歌曲:2) printf '%s\n' '#流行金曲'; return 0;;
            流行歌曲:3) printf '%s\n' '#好听的流行歌'; return 0;;
            粤语歌曲:0) printf '%s\n' '#粤语歌'; return 0;;
            粤语歌曲:1) printf '%s\n' '#粤语经典'; return 0;;
            粤语歌曲:2) printf '%s\n' '#港乐'; return 0;;
            粤语歌曲:3) printf '%s\n' '#粤语金曲'; return 0;;
            影视歌曲:0) printf '%s\n' '#影视金曲'; return 0;;
            影视歌曲:1) printf '%s\n' '#电视剧主题曲'; return 0;;
            影视歌曲:2) printf '%s\n' '#电影主题曲'; return 0;;
            影视歌曲:3) printf '%s\n' '#影视原声'; return 0;;
            经典老歌:0) printf '%s\n' '#经典老歌'; return 0;;
            经典老歌:1) printf '%s\n' '#怀旧老歌'; return 0;;
            经典老歌:2) printf '%s\n' '#8090经典老歌'; return 0;;
            经典老歌:3) printf '%s\n' '#港台老歌'; return 0;;
            摇滚乐:0) printf '%s\n' '#摇滚乐'; return 0;;
            摇滚乐:1) printf '%s\n' '#华语摇滚'; return 0;;
            摇滚乐:2) printf '%s\n' '#经典摇滚'; return 0;;
            摇滚乐:3) printf '%s\n' '#摇滚歌曲'; return 0;;
            轻音乐:0) printf '%s\n' '#轻音乐'; return 0;;
            轻音乐:1) printf '%s\n' '#纯音乐'; return 0;;
            轻音乐:2) printf '%s\n' '#钢琴曲'; return 0;;
            轻音乐:3) printf '%s\n' '#助眠音乐'; return 0;;
            民谣:0) printf '%s\n' '#民谣'; return 0;;
            民谣:1) printf '%s\n' '#华语民谣'; return 0;;
            民谣:2) printf '%s\n' '#校园民谣'; return 0;;
            民谣:3) printf '%s\n' '#吉他民谣'; return 0;;
            古风歌曲:0) printf '%s\n' '#古风歌曲'; return 0;;
            古风歌曲:1) printf '%s\n' '#国风音乐'; return 0;;
            古风歌曲:2) printf '%s\n' '#中国风歌曲'; return 0;;
            古风歌曲:3) printf '%s\n' '#古风戏腔'; return 0;;
            英文歌曲:0) printf '%s\n' '#英文歌'; return 0;;
            英文歌曲:1) printf '%s\n' '#欧美金曲'; return 0;;
            英文歌曲:2) printf '%s\n' '#经典英文歌'; return 0;;
            英文歌曲:3) printf '%s\n' '#欧美流行'; return 0;;
            说唱:0) printf '%s\n' '#中文说唱'; return 0;;
            说唱:1) printf '%s\n' '#说唱歌曲'; return 0;;
            说唱:2) printf '%s\n' '#华语嘻哈'; return 0;;
            说唱:3) printf '%s\n' '#中文Rap'; return 0;;
            DJ舞曲:0) printf '%s\n' '#DJ舞曲'; return 0;;
            DJ舞曲:1) printf '%s\n' '#劲爆DJ'; return 0;;
            DJ舞曲:2) printf '%s\n' '#电音舞曲'; return 0;;
            DJ舞曲:3) printf '%s\n' '#高燃嗨歌'; return 0;;
            爵士乐:0) printf '%s\n' '#爵士乐'; return 0;;
            爵士乐:1) printf '%s\n' '#爵士音乐'; return 0;;
            爵士乐:2) printf '%s\n' '#咖啡厅音乐'; return 0;;
            爵士乐:3) printf '%s\n' '#蓝调爵士'; return 0;;
            伤感情歌:0) printf '%s\n' '#伤感情歌'; return 0;;
            伤感情歌:1) printf '%s\n' '#伤感歌曲'; return 0;;
            伤感情歌:2) printf '%s\n' '#抒情情歌'; return 0;;
            伤感情歌:3) printf '%s\n' '#催泪情歌'; return 0;;
            治愈励志:0) printf '%s\n' '#治愈系音乐'; return 0;;
            治愈励志:1) printf '%s\n' '#励志歌曲'; return 0;;
            治愈励志:2) printf '%s\n' '#温暖歌曲'; return 0;;
            治愈励志:3) printf '%s\n' '#正能量歌曲'; return 0;;
            广场舞:0) printf '%s\n' '#广场舞歌曲'; return 0;;
            广场舞:1) printf '%s\n' '#草原歌曲'; return 0;;
            广场舞:2) printf '%s\n' '#凤凰传奇'; return 0;;
            广场舞:3) printf '%s\n' '#热门广场舞'; return 0;;
            红歌民歌:0) printf '%s\n' '#红歌'; return 0;;
            红歌民歌:1) printf '%s\n' '#经典民歌'; return 0;;
            红歌民歌:2) printf '%s\n' '#爱国歌曲'; return 0;;
            红歌民歌:3) printf '%s\n' '#红色经典'; return 0;;
            热门歌曲:0) printf '%s\n' '#抖音热歌'; return 0;;
            热门歌曲:1) printf '%s\n' '#热门歌曲'; return 0;;
            热门歌曲:2) printf '%s\n' '#热歌榜'; return 0;;
            热门歌曲:3) printf '%s\n' '#华语热歌'; return 0;;
            热门歌曲:4) printf '%s\n' '#KTV必点金曲'; return 0;;
            热门歌曲:5) printf '%s\n' '#新歌推荐'; return 0;;
            热门歌曲:6) printf '%s\n' '#爆火神曲'; return 0;;
            热门歌曲:7) printf '%s\n' '#流行热歌'; return 0;;
            车载音乐:0) printf '%s\n' '#车载音乐'; return 0;;
            车载音乐:1) printf '%s\n' '#开车听的歌'; return 0;;
            车载音乐:2) printf '%s\n' '#车载金曲'; return 0;;
            车载音乐:3) printf '%s\n' '#动感车载'; return 0;;
            运动健身:0) printf '%s\n' '#运动歌曲'; return 0;;
            运动健身:1) printf '%s\n' '#运动音乐'; return 0;;
            运动健身:2) printf '%s\n' '#健身音乐'; return 0;;
            运动健身:3) printf '%s\n' '#跑步音乐'; return 0;;
            欢快轻松:0) printf '%s\n' '#欢快音乐'; return 0;;
            欢快轻松:1) printf '%s\n' '#甜歌'; return 0;;
            欢快轻松:2) printf '%s\n' '#轻松音乐'; return 0;;
            欢快轻松:3) printf '%s\n' '#学习背景音乐'; return 0;;
            日韩歌曲:0) printf '%s\n' '#日语歌'; return 0;;
            日韩歌曲:1) printf '%s\n' '#动漫歌曲'; return 0;;
            日韩歌曲:2) printf '%s\n' '#韩语歌'; return 0;;
            日韩歌曲:3) printf '%s\n' '#日韩金曲'; return 0;;
            闽南语:0) printf '%s\n' '#闽南语歌曲'; return 0;;
            闽南语:1) printf '%s\n' '#台语金曲'; return 0;;
            闽南语:2) printf '%s\n' '#闽南语老歌'; return 0;;
            闽南语:3) printf '%s\n' '#经典闽南语'; return 0;;
            戏曲:0) printf '%s\n' '#黄梅戏'; return 0;;
            戏曲:1) printf '%s\n' '#京剧'; return 0;;
            戏曲:2) printf '%s\n' '#越剧'; return 0;;
            戏曲:3) printf '%s\n' '#经典戏曲'; return 0;;
        esac
    fi
    if [ "$label" = 儿歌 ] && [ "$src" = bili ]; then
        case "$bucket" in
            0) printf '%s\n' '儿歌 两只老虎 单曲 MV'; return 0;;
            1) printf '%s\n' '儿歌 小星星 单曲 MV'; return 0;;
            2) printf '%s\n' '儿歌 虫儿飞 单曲 原版'; return 0;;
            3) printf '%s\n' '儿歌 蜗牛与黄鹂鸟 单曲'; return 0;;
            4) printf '%s\n' '儿歌 听我说谢谢你 单曲'; return 0;;
            5) printf '%s\n' '儿歌 采蘑菇的小姑娘 单曲'; return 0;;
            6) printf '%s\n' '儿歌 娃哈哈 单曲'; return 0;;
            7) printf '%s\n' '儿歌 拔萝卜 单曲'; return 0;;
            8) printf '%s\n' '儿歌 小兔子乖乖 单曲'; return 0;;
            9) printf '%s\n' '葫芦娃 主题曲 儿歌 单曲'; return 0;;
            10) printf '%s\n' '黑猫警长 主题曲 儿歌 单曲'; return 0;;
            11) printf '%s\n' '宝宝巴士 儿歌 单曲'; return 0;;
        esac
    fi
    case "$label:$bucket" in
        儿歌:0) printf '%s\n' '儿歌 两只老虎 小星星 完整版';;
        儿歌:1) printf '%s\n' '儿歌 数鸭子 拔萝卜 完整版';;
        儿歌:2) printf '%s\n' '儿歌 小兔子乖乖 虫儿飞 完整版';;
        儿歌:3) printf '%s\n' '儿歌 找朋友 粉刷匠 完整版';;
        儿歌:4) printf '%s\n' '儿歌 葫芦娃 黑猫警长 完整版';;
        儿歌:5) printf '%s\n' '儿歌 小燕子 小红帽 完整版';;
        儿歌:6) printf '%s\n' '儿歌 卖报歌 小毛驴 完整版';;
        儿歌:7) printf '%s\n' '儿歌 蓝精灵 蜗牛与黄鹂鸟 完整版';;
        儿歌:8) printf '%s\n' '儿歌 听我说谢谢你 花园种花 完整版';;
        儿歌:9) printf '%s\n' '儿歌 采蘑菇的小姑娘 捉泥鳅 完整版';;
        儿歌:10) printf '%s\n' '儿歌 娃哈哈 上学歌 完整版';;
        儿歌:11) printf '%s\n' '宝宝巴士 贝瓦儿歌 经典儿歌';;
        流行歌曲:0) printf '%s\n' '华语流行歌曲 官方MV 周杰伦 林俊杰';;
        流行歌曲:1) printf '%s\n' '华语流行金曲 原版单曲 邓紫棋 薛之谦';;
        流行歌曲:2) printf '%s\n' '华语热门歌曲 官方MV 毛不易 周深';;
        流行歌曲:3) printf '%s\n' '华语流行歌曲 官方MV 陈奕迅 李荣浩';;
        粤语歌曲:0) printf '%s\n' '#粤语歌 官方MV';;
        粤语歌曲:1) printf '%s\n' '#粤语经典 原版歌曲';;
        粤语歌曲:2) printf '%s\n' '经典港乐 粤语歌曲';;
        粤语歌曲:3) printf '%s\n' '#粤语金曲 完整版';;
        影视歌曲:0) printf '%s\n' '经典影视金曲 主题曲';;
        影视歌曲:1) printf '%s\n' '电视剧主题曲 经典原声';;
        影视歌曲:2) printf '%s\n' '电影主题曲 影视插曲';;
        影视歌曲:3) printf '%s\n' '国漫经典歌曲 影视原声OST';;
        经典老歌:0) printf '%s\n' '华语经典老歌 官方MV';;
        经典老歌:1) printf '%s\n' '怀旧经典金曲 原版';;
        经典老歌:2) printf '%s\n' '80后90后经典老歌 完整版';;
        经典老歌:3) printf '%s\n' '港台经典老歌 官方MV';;
        摇滚乐:0) printf '%s\n' '华语摇滚 官方MV Beyond 许巍';;
        摇滚乐:1) printf '%s\n' '经典摇滚歌曲 原版 伍佰 汪峰';;
        摇滚乐:2) printf '%s\n' '中国摇滚乐队 官方MV 五月天 逃跑计划';;
        摇滚乐:3) printf '%s\n' '华语摇滚金曲 完整版 痛仰 新裤子';;
        轻音乐:0) printf '%s\n' '治愈轻音乐 纯音乐 班得瑞';;
        轻音乐:1) printf '%s\n' '经典钢琴曲 舒缓纯音乐 久石让';;
        轻音乐:2) printf '%s\n' '助眠轻音乐 放松纯音乐 神秘园';;
        轻音乐:3) printf '%s\n' '古筝纯音乐 经典轻音乐 单曲';;
        民谣:0) printf '%s\n' '华语民谣歌曲 官方MV 赵雷 陈粒';;
        民谣:1) printf '%s\n' '校园民谣 经典单曲 朴树 老狼';;
        民谣:2) printf '%s\n' '好听的民谣歌曲 原版 房东的猫 毛不易';;
        民谣:3) printf '%s\n' '华语吉他民谣 完整版 鹿先森 宋冬野';;
        古风歌曲:0) printf '%s\n' '经典古风歌曲 国风音乐';;
        古风歌曲:1) printf '%s\n' '中国风歌曲 古风金曲';;
        古风歌曲:2) printf '%s\n' '古风戏腔歌曲 完整版';;
        古风歌曲:3) printf '%s\n' '国风热门歌曲 原版';;
        英文歌曲:0) printf '%s\n' '经典英文歌曲 欧美金曲';;
        英文歌曲:1) printf '%s\n' '欧美流行歌曲 Official';;
        英文歌曲:2) printf '%s\n' '好听的英文歌 完整版';;
        英文歌曲:3) printf '%s\n' '欧美热门金曲 英文歌';;
        说唱:0) printf '%s\n' '中文说唱 经典说唱歌曲';;
        说唱:1) printf '%s\n' '华语嘻哈 说唱金曲';;
        说唱:2) printf '%s\n' '好听的说唱歌曲 完整版';;
        说唱:3) printf '%s\n' '中文Rap 热门说唱';;
        DJ舞曲:0) printf '%s\n' '劲爆嗨歌 高燃热血歌曲';;
        DJ舞曲:1) printf '%s\n' '车载动感音乐 DJ舞曲';;
        DJ舞曲:2) printf '%s\n' '电音舞曲 动感嗨歌';;
        DJ舞曲:3) printf '%s\n' '高燃电音 劲爆舞曲';;
        爵士乐:0) printf '%s\n' '经典爵士乐 爵士音乐';;
        爵士乐:1) printf '%s\n' '咖啡厅爵士 轻松爵士乐';;
        爵士乐:2) printf '%s\n' '萨克斯爵士 蓝调布鲁斯';;
        爵士乐:3) printf '%s\n' 'R&B爵士 舒缓音乐';;
        伤感情歌:0) printf '%s\n' '经典伤感情歌 完整版';;
        伤感情歌:1) printf '%s\n' '华语抒情情歌 伤感歌曲';;
        伤感情歌:2) printf '%s\n' '催泪伤感歌曲 原版';;
        伤感情歌:3) printf '%s\n' '温柔情歌 经典抒情';;
        治愈励志:0) printf '%s\n' '治愈系歌曲 温暖歌曲';;
        治愈励志:1) printf '%s\n' '经典励志歌曲 正能量';;
        治愈励志:2) printf '%s\n' '阳光青春 励志金曲';;
        治愈励志:3) printf '%s\n' '温暖治愈 华语歌曲';;
        广场舞:0) printf '%s\n' '经典广场舞歌曲 完整版';;
        广场舞:1) printf '%s\n' '草原经典歌曲 广场舞';;
        广场舞:2) printf '%s\n' '凤凰传奇 广场舞金曲';;
        广场舞:3) printf '%s\n' '热门广场舞 民族舞曲';;
        红歌民歌:0) printf '%s\n' '经典红歌 爱国歌曲';;
        红歌民歌:1) printf '%s\n' '经典民歌 民族歌曲';;
        红歌民歌:2) printf '%s\n' '红色经典歌曲 完整版';;
        红歌民歌:3) printf '%s\n' '经典军歌 民歌金曲';;
        热门歌曲:0) printf '%s\n' '华语热门歌曲 官方MV 完整版';;
        热门歌曲:1) printf '%s\n' '抖音热门歌曲 爆火神曲 原版';;
        热门歌曲:2) printf '%s\n' '最新华语热门金曲 官方MV';;
        热门歌曲:3) printf '%s\n' '全网爆火网络热歌 完整版';;
        热门歌曲:4) printf '%s\n' 'KTV必点华语金曲 官方MV';;
        热门歌曲:5) printf '%s\n' '华语热歌榜 流行金曲 原版';;
        热门歌曲:6) printf '%s\n' '热门华语单曲 周杰伦 林俊杰 邓紫棋';;
        热门歌曲:7) printf '%s\n' '热门华语单曲 陈奕迅 薛之谦 毛不易 周深';;
        车载音乐:0) printf '%s\n' '车载音乐 华语动感歌曲 完整版';;
        车载音乐:1) printf '%s\n' '开车听的歌 经典车载金曲';;
        车载音乐:2) printf '%s\n' '自驾游公路音乐 动感流行';;
        车载音乐:3) printf '%s\n' '车载劲爆金曲 高品质单曲';;
        运动健身:0) printf '%s\n' '#运动歌曲 完整版';;
        运动健身:1) printf '%s\n' '#健身音乐 单曲';;
        运动健身:2) printf '%s\n' '#跑步音乐 高燃单曲';;
        运动健身:3) printf '%s\n' '运动健身歌曲 燃脂战歌';;
        欢快轻松:0) printf '%s\n' '欢快轻松歌曲 甜蜜情歌 完整版';;
        欢快轻松:1) printf '%s\n' '开心快乐的歌 轻快华语流行';;
        欢快轻松:2) printf '%s\n' '浪漫告白甜歌 温柔轻快单曲';;
        欢快轻松:3) printf '%s\n' '学习工作背景音乐 轻松惬意歌曲';;
        日韩歌曲:0) printf '%s\n' '经典日文歌曲 日语金曲 官方MV';;
        日韩歌曲:1) printf '%s\n' '动漫经典主题曲 日语歌曲 完整版';;
        日韩歌曲:2) printf '%s\n' '热门韩语歌曲 KPOP 官方MV';;
        日韩歌曲:3) printf '%s\n' '经典韩剧OST 韩国热门歌曲';;
        闽南语:0) printf '%s\n' '经典闽南语歌曲 爱拼才会赢 完整版';;
        闽南语:1) printf '%s\n' '热门台语金曲 浪子回头 茄子蛋';;
        闽南语:2) printf '%s\n' '闽南语老歌 世界第一等 伍佰';;
        闽南语:3) printf '%s\n' '经典台湾闽南语歌曲 完整版';;
        戏曲:0) printf '%s\n' '#黄梅戏 完整版';;
        戏曲:1) printf '%s\n' '#京剧 名段唱段';;
        戏曲:2) printf '%s\n' '#越剧 名段戏曲';;
        戏曲:3) printf '%s\n' '#豫剧 经典戏曲';;
        *)
            case "$label" in
                *主题曲|*插曲)
                    printf '%s\n' "$(printf '%s' "$label" | sed -e 's/^电视剧//' -e 's/^电影//' -e 's/的主题曲$/ 主题曲/' -e 's/的插曲$/ 插曲/')";;
                *)
                    printf '%s\n' "$label 完整版";;
            esac;;
    esac
}

music_cache_category_rows() (
    local category="$1" mode="${2:-bili_only}" seed recent_urls= index cur_row
    [ -s "$bili_track_cache" ] && [ -n "$category" ] || return 1
    seed=$(music_random_seed 2>/dev/null) || seed=23
    if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
        recent_urls=$(head -n 16 "$state_dir/last-mixed-pick" | cut -f1 | tr '\n' ' ')
    fi
    if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
        case "$index" in [1-9]|[1-9][0-9]|100)
            cur_row=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || cur_row=
            [ -z "$cur_row" ] || recent_urls="$recent_urls $(printf '%s\n' "$cur_row" | cut -f1)"
        ;; esac
    fi
    LX06_CAT="cat:$category" LX06_MODE="$mode" LX06_RECENT_URLS=" $recent_urls " awk -F '\t' -v seed="$seed" '
        function push_row(prov, row, url) {
            if (index(ENVIRON["LX06_RECENT_URLS"], " " url " ") > 0) {
                if (prov == "pri") pdep[++pdn] = row; else sdep[++sdn] = row
            } else {
                if (prov == "pri") pri[++pn] = row; else sec[++sn] = row
            }
        }
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 1103515245 + 12345) % 2147483648
                j = (st % i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF == 7 && $3 == ENVIRON["LX06_CAT"] && ($6 + 0) >= 45000 {
            m = ENVIRON["LX06_MODE"]
            if ($4 == "bili" && $5 ~ /^BV[A-Za-z0-9]{10}(:[0-9]+)?$/) {
                if (m == "douyin_only") next
                bv = $5; sub(/:.*/, "", bv)
                cid = ""; if (index($5, ":") > 0) { cid = $5; sub(/^[^:]*:/, "", cid) }
                url = "bilibili:" bv
                row = url "\t" $6 "\t哔哩哔哩\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t" cid
                push_row((m == "douyin_first") ? "sec" : "pri", row, url)
            } else if ($4 == "douyin-aac" && $5 ~ /^[0-9]+$/) {
                if (m == "bili_only") next
                url = "douyin-aac:" $5
                row = url "\t" $6 "\t抖音\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t0"
                push_row((m == "douyin_first" || m == "douyin_only") ? "pri" : "sec", row, url)
            }
        }
        END {
            if (pn + sn + pdn + sdn < 1) exit 1
            st = seed + 7
            st = shuf(pri, pn, st)
            st = shuf(sec, sn, st)
            st = shuf(pdep, pdn, st)
            st = shuf(sdep, sdn, st)
            out = 0
            for (i = 1; i <= pn && out < 16; i++) { print pri[i]; out++ }
            for (i = 1; i <= sn && out < 16; i++) { print sec[i]; out++ }
            for (i = 1; i <= pdn && out < 16; i++) { print pdep[i]; out++ }
            for (i = 1; i <= sdn && out < 16; i++) { print sdep[i]; out++ }
        }
    ' "$bili_track_cache"
)

bili_catalog() {
    local page="${1:-}" mode="$scope" title="$selection" singer="$artist" query rows b_num_q b_num_vars b_alts= b_page_num de_q
    case "$page" in ''|*[!0-9]*) b_page_num=1;; *) b_page_num=$page;; esac
    case "$mode" in
      song)
        title=${music_title:-${selection#*的}}
        b_num_vars=$(music_numeral_variants_clean "$title")
        b_num_q=$(music_title_terms "$b_num_vars")
        query="${singer:+$singer }${b_num_q:-$title}${music_album:+ $music_album}"
        case "$title" in
            *的*)
                de_q=$(music_de_to_space "$title")
                if [ -n "$de_q" ]; then
                    b_alts="song|${de_q}|$singer"
                fi;;
        esac
        case "$singer:$title" in
            周杰伦:风|周杰伦:風|周杰倫:风|周杰倫:風)
                query=$(music_append_unique_tokens "$query" 枫)
                b_alts="${b_alts:+$b_alts$newline}song|枫|${singer}";;
            孙燕姿:意见|孫燕姿:意見|孫燕姿:意见|孙燕姿:意見)
                query=$(music_append_unique_tokens "$query" 遇见)
                b_alts="${b_alts:+$b_alts$newline}song|遇见|${singer}";;
            张学友:一路上牛你|張學友:一路上牛你)
                query=$(music_append_unique_tokens "$query" 一路上有你)
                b_alts="${b_alts:+$b_alts$newline}song|一路上有你|${singer}";;
        esac
        query=$(music_with_full_suffix "$query");;
      search)
        b_num_vars=$(music_numeral_variants_clean "$title")
        b_num_q=$(music_title_terms "$b_num_vars")
        query="${b_num_q:-$title}${music_album:+ $music_album}"
        case "$title" in
            *的*)
                de_q=$(music_de_to_space "$title")
                if [ -n "$de_q" ]; then
                    b_alts="search|${de_q}|"
                fi;;
        esac
        query=$(music_with_full_suffix "$query");;
      artist)
        case "$b_page_num" in
            1) query="${singer} 歌曲 完整版";;
            2) query="${singer} 经典歌曲 完整版";;
            3) query="${singer} 热门歌曲 完整版";;
            *) query="${singer} 代表作 完整版";;
        esac;;
      album)
        local alb_q=${music_album:-$selection}
        alb_q=$(printf '%s' "$alb_q" | sed -e 's/^专辑//' -e 's/专辑$//')
        mode=search
        title=$alb_q
        local album_terms
        album_terms=$(music_title_terms "$(music_numeral_variants_clean "$alb_q")")
        if [ -n "$singer" ]; then
            case "$b_page_num" in
                1) query="$singer $album_terms";;
                2) query="$singer $album_terms 专辑";;
                *) query="$singer $album_terms 歌曲";;
            esac
        else
            query="$album_terms 专辑"
        fi
        query=$(music_with_full_suffix "$query");;
      random) query='官方MV 流行歌曲 完整版';;
      chart)
        case "$selection" in *抖音*) query='抖音热门歌曲 完整版';; *) query=$(music_with_full_suffix "$selection");; esac;;
      theme)
        title=${selection:-${request_text#播放}}
        local cat_bcount cat_bidx
        cat_bcount=$(music_category_bucket_count "$title")
        if [ -n "$page" ]; then
            cat_bidx=$(( (page - 1) % cat_bcount ))
            query=$(music_category_query "$title" "$cat_bidx" bili)
            page=$(( ((page - 1) / cat_bcount) + 1 ))
        else
            cat_bidx=$(music_random_seed 2>/dev/null || printf 0)
            cat_bidx=$((cat_bidx % cat_bcount))
            query=$(music_category_query "$title" "$cat_bidx" bili)
        fi;;
      *) return 0;;
    esac
    # Strictly ONE HTTP search request per bili_catalog call (0 secondary retries, 0 pagelist probing!).
    if [ -n "$page" ]; then
        bili_alt_search_title="$b_alts" bili_search "page-$mode" "$query" "$title" "$singer" "$page"
        return $?
    fi
    bili_alt_search_title="$b_alts" bili_search "$mode" "$query" "$title" "$singer"
}

music_random_seed() {
    local uuid hex
    IFS= read -r uuid </proc/sys/kernel/random/uuid || return 1
    hex=${uuid%%-*}
    case "$hex" in ????????) ;; *) return 1;; esac
    case "$hex" in *[!0-9a-f]*) return 1;; esac
    printf '%s\n' "$((0x$hex & 65535))"
}

# Discover only metadata here. Each selected track is probed on playback.
bili_mixed_catalog() {
    local seed recent= index current= count=0 query page rows= mixed= result step bucket protect=0
    seed=$(music_random_seed) || return 1
    if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
        recent=$(head -n 15 "$state_dir/last-mixed-pick")
    fi
    if [ -n "$recent" ]; then
        protect=$(printf '%s\n' "$recent" | wc -l)
    fi
    if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
        case "$index" in [1-9]|[1-9][0-9]|100) current=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || current=;; esac
    fi
    if [ -n "$current" ]; then
        recent=$current${recent:+$newline$recent}
        protect=$((protect+1))
    fi
    [ "$protect" -le 16 ] || protect=16
    local bcount=4
    [ "$scope" != theme ] || bcount=$(music_category_bucket_count "$selection")
    for step in 0; do
        public_network_allowed || return 5
        ! bili_in_cooldown || break
        bucket=$(((seed + step) % bcount))
        page=1
        case "$scope:$selection:$bucket" in
            theme:*)
                query=$(music_category_query "$selection" "$bucket" bili);;
            random:*:0) query='华语流行歌曲 官方MV';;
            random:*:1) query='经典流行歌曲 官方MV';;
            random:*:2) query='港台经典歌曲 官方MV';;
            random:*:3) query='华语热门歌曲 原版MV';;
            chart:*抖音*:0) query='抖音热门歌曲 原版 MV';;
            chart:*抖音*:1) query='抖音热歌 官方MV';;
            chart:*抖音*:2) query='抖音神曲 原版单曲';;
            chart:*抖音*:3) query='抖音热门音乐 高音质 单曲';;
            chart:*) query="$selection 官方MV"; page=$((step + 1));;
        esac
        result=0
        if [ "$scope" = theme ] && [ "$selection" = 儿歌 ]; then
            page=$(bili_search page-theme "$query" "$selection" '') || result=$?
        else
            page=$(bili_search "page-$scope" "$query" "$selection" '' "$page") || result=$?
        fi
        [ "$result" != 5 ] || return 5
        [ "$result" = 0 ] && [ -n "$page" ] || continue
        rows=${rows:+$rows$newline}$page
        mixed=$(printf '%s\n' "$rows" | bili_parser --mix "$seed" "$recent" "$protect") || continue
        [ -n "$mixed" ] || continue
        count=$(printf '%s\n' "$mixed" | wc -l)
        [ "$count" -ge 1 ] && break
    done
    if [ "$count" -ge 1 ]; then
        printf '%s\n' "$mixed"
        return 0
    fi
    if [ "$scope" != theme ]; then
        local fallback
        if fallback=$(music_local_choices "") && [ -n "$fallback" ]; then
            printf '%s\n' "$fallback" | bili_sanitize_queue_rows
            return 0
        fi
    else
        local cat_fb
        if cat_fb=$(music_cache_category_rows "$selection" "$(music_source_priority_mode 2>/dev/null || printf bili_only)"); then
            printf '%s\n' "$cat_fb" | bili_sanitize_queue_rows
            return 0
        fi
    fi
    [ "$count" -lt 1 ] || printf '%s\n' "$mixed"
}

bili_cdn_url() {
    local path host
    case "$1" in https://*/*) ;; *) return 1;; esac
    case "$1" in *[[:space:]]*|*'"'*|*'\'*) return 1;; esac
    path=${1#https://}; host=${path%%/*}
    case "$host" in *[!A-Za-z0-9.-]*) return 1;; *.bilivideo.com) return 0;; *) return 1;; esac
}

bili_resolve_audio() {
    local bv="$1" expected="$2" mode="${3:-}" hint_cid="${4:-}" reply cid= used_hint=0 duration wanted candidates audio item rc bitrate out
    bili_id "$bv" || return 1
    if [ -z "$hint_cid" ]; then
        hint_cid=$(bili_cache_cid_for_bv "$bv" 2>/dev/null) || hint_cid=
    fi
    case "$hint_cid" in
        ''|*[!0-9]*) hint_cid=;;
        *) cid=$hint_cid; used_hint=1;;
    esac
    if [ -z "$cid" ]; then
        # Only the single audio part is needed. Video detail can contain a large
        # related-video collection and exceed the bounded API response budget.
        reply=$(bili_api x/player/pagelist --data-urlencode "bvid=$bv") || {
            rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
        [ "${#reply}" -le 131072 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" = 0 ] || return 1
        [ "$(get "$reply" '@.data[0].page' 2>/dev/null)" = 1 ] || return 1
        if get "$reply" '@.data[1]' >/dev/null 2>&1; then return 1; fi
        cid=$(get "$reply" '@.data[0].cid' 2>/dev/null) || return 1
        case "$cid" in ''|*[!0-9]*) return 1;; esac
    fi
    [ "${public_live_lane:-0}" != 1 ] || music_trace pcm-video-ready
    reply=$(bili_api x/player/playurl --data-urlencode "bvid=$bv" --data-urlencode "cid=$cid" \
        --data-urlencode fnval=16 --data-urlencode qn=16 --data-urlencode fourk=0) || {
        rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
    if [ "$used_hint" = 1 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" != 0 ]; then
        # Cached CID may have changed; fall back to pagelist once.
        reply=$(bili_api x/player/pagelist --data-urlencode "bvid=$bv") || {
            rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
        [ "${#reply}" -le 131072 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" = 0 ] || return 1
        [ "$(get "$reply" '@.data[0].page' 2>/dev/null)" = 1 ] || return 1
        if get "$reply" '@.data[1]' >/dev/null 2>&1; then return 1; fi
        cid=$(get "$reply" '@.data[0].cid' 2>/dev/null) || return 1
        case "$cid" in ''|*[!0-9]*) return 1;; esac
        reply=$(bili_api x/player/playurl --data-urlencode "bvid=$bv" --data-urlencode "cid=$cid" \
            --data-urlencode fnval=16 --data-urlencode qn=16 --data-urlencode fourk=0) || {
            rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
    fi
    printf '%s %s\n' "$bv" "$cid" >"$state_dir/last-resolved-cid" 2>/dev/null || :
    [ "${public_live_lane:-0}" != 1 ] || music_trace pcm-playurl-ready
    if [ "$mode" = rate ]; then
        printf '%s' "$reply" | bili_parser --audio-rate "$expected"
        return "$?"
    fi
    # Local second parse of the same reply. The catalog validates duration,
    # preview flags, AAC codec and media hosts before reporting a bitrate.
    bitrate=$(printf '%s' "$reply" | bili_parser --audio-rate "$expected" 2>/dev/null) || bitrate=
    [ -z "$bitrate" ] || bili_note_audio_rate "$bv" "$expected" "$bitrate" || :
    rc=0
    printf '%s' "$reply" | bili_parser --audio "$expected" ${public_preferred_bitrate:+"$public_preferred_bitrate"} || rc=$?
    # Exit 2 indicates a catalog binary from before the native metadata mode.
    if [ "$rc" != 2 ]; then return "$rc"; fi
    # Older catalog binaries do not implement the optional quality preference.
    [ -z "${public_preferred_bitrate:-}" ] || return 10
    [ "${#reply}" -le 131072 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" = 0 ] || return 1
    case "$(get "$reply" '@.data.is_preview' 2>/dev/null || :)" in 0|false|'') ;; *) return 1;; esac
    duration=$(get "$reply" '@.data.timelength' 2>/dev/null) || return 1
    case "$duration" in ''|*[!0-9]*) return 1;; esac
    [ "${#duration}" -le 7 ] && public_duration_matches "$duration" "$expected" '' || return 1
    candidates=$(get "$reply" '@.data.dash.audio[*]' 2>/dev/null) || return 1
    # Compatibility path for older helpers. The bundled catalog sorts by rate.
    for wanted in 30280 30232 30216; do
        printf '%s\n' "$candidates" | while IFS= read -r audio; do
            [ "$(get "$audio" '@.id' 2>/dev/null)" = "$wanted" ] &&
                [ "$(get "$audio" '@.codecs' 2>/dev/null)" = mp4a.40.2 ] || continue
            bitrate=$(get "$audio" '@.bandwidth' 2>/dev/null || :)
            case "$bitrate" in ''|*[!0-9]*) continue;; esac
            [ "$bitrate" -gt 0 ] || continue
            { get "$audio" '@.baseUrl' 2>/dev/null || get "$audio" '@.base_url' 2>/dev/null || :;
              get "$audio" '@.backupUrl[*]' 2>/dev/null || get "$audio" '@.backup_url[*]' 2>/dev/null || :;
            } | head -n 2 | while IFS= read -r item; do
                bili_cdn_url "$item" || continue
                [ "${#item}" -gt 4096 ] || printf '%s\n' "$item"
            done
            break
        done
    done
}

bili_download_audio() (
    local bv="$1" file="$2" limit="$3" addresses="$4" deadline="$5" address bytes kind budget result limited=0
    ulimit -f "$((limit / 512))" || exit 1
    while IFS= read -r address; do
            bili_cdn_url "$address" || continue
            budget=$(uptime_seconds) || exit 1
            budget=$((deadline - budget))
            [ "$budget" -gt 0 ] || break
            [ "$budget" -le 8 ] || budget=8
            public_network_allowed || exit 5
            # The CDN receives the page Referer, never the account cookie.
            result=0
            printf 'url = "%s"\n' "$address" | curl -qfsS --config - --proto '=https' --connect-timeout 3 --max-time "$budget" \
                -A 'Mozilla/5.0' -e "https://www.bilibili.com/video/$bv/" --max-filesize "$limit" -o "$file" 2>/dev/null || result=$?
            if [ "$result" = 0 ] &&
                bytes=$(wc -c <"$file") && [ "$bytes" -ge 50000 ] && [ "$bytes" -le "$limit" ] &&
                kind=$(dd if="$file" bs=1 skip=4 count=4 2>/dev/null) && [ "$kind" = ftyp ]; then
                exit 0
            fi
            if [ "$result" = 63 ] ||
               { [ "$result" = 23 ] && bytes=$(wc -c <"$file") && [ "$bytes" -ge "$((limit - 512))" ]; }; then
                limited=1
            fi
            # Drop partial bytes before opening another connection. Keep the
            # mktemp pathname allocated and let the owner unlink it on exit.
            : >"$file" || exit 1
    done <<EOF
$addresses
EOF
    [ "$limited" = 0 ] || exit 3
    exit 1
)

# The four small records are private to /tmp and serialized by network.lock.
# Reuse a resolved address for an adjacent track, then resolve again on expiry.
bili_cached_sources() (
    local path id duration expires now
    [ "${public_live_lane:-0}" != 1 ] && [ -z "${public_preferred_bitrate:-}" ] || return 1
    now=$(uptime_seconds) || return 1
    for path in "$state_dir"/bili-source.[1-4]; do
        [ -f "$path" ] && [ ! -L "$path" ] && [ -O "$path" ] || continue
        exec 6<"$path" || continue
        read -r id duration expires <&6 || continue
        [ "$id:$duration" = "$1:$2" ] || continue
        case "$expires" in ''|*[!0-9]*) continue;; esac
        [ "$now" -lt "$expires" ] || continue
        head -c 24600 <&6
        return
    done
    return 1
)

bili_lookup_sources() {
    local bv="$1" duration="$2" deadline="$3" hint_cid="${4:-}" attempt addresses result now slot
    for attempt in 1 2; do
        public_network_allowed || return 5
        result=0
        addresses=$(bili_resolve_audio "$bv" "$duration" '' "$hint_cid") || result=$?
        if [ "$result" != 0 ]; then
            bili_in_cooldown && return 13
            bili_auth_expired && return 12
        fi
        case "$result" in 5|10) return "$result";; esac
        if [ "$result" = 0 ] && [ -n "$addresses" ]; then
            if [ "${public_fresh_source:-0}" != 1 ] && [ "${public_live_lane:-0}" != 1 ] &&
               [ -z "${public_preferred_bitrate:-}" ] &&
               now=$(uptime_seconds) && public_network_allowed; then
                if { printf '%s %s %s\n' "$bv" "$duration" "$((now + 600))"; printf '%s\n' "$addresses"; } \
                     >"$state_dir/bili-source.new"; then
                    for slot in 4 3 2; do
                        [ ! -f "$state_dir/bili-source.$((slot-1))" ] ||
                            mv -f "$state_dir/bili-source.$((slot-1))" "$state_dir/bili-source.$slot" || :
                    done
                    mv -f "$state_dir/bili-source.new" "$state_dir/bili-source.1" || :
                fi
            fi
            printf '%s\n' "$addresses"
            return
        fi
        [ "$result" = 2 ] && [ "$attempt" = 1 ] && [ "$(uptime_seconds)" -lt "$deadline" ] || return 1
        music_trace resolve-retry
    done
}

bili_fetch_audio() (
    local bv="$1" expected="$2" file="$3" limit="$4" cached="${5:-}" deadline addresses result
    deadline=$(uptime_seconds) || return 1
    deadline=$((deadline + 15))
    if [ -z "$cached" ]; then
        cached=$(bili_cached_sources "$bv" "$expected") || cached=
    fi
    if [ -n "$cached" ]; then
        music_trace source-reused
        result=0
        bili_download_audio "$bv" "$file" "$limit" "$cached" "$deadline" || result=$?
        case "$result" in 0|3|5) return "$result";; esac
    fi
    addresses=$(bili_lookup_sources "$bv" "$expected" "$deadline") || return "$?"
    bili_download_audio "$bv" "$file" "$limit" "$addresses" "$deadline"
)

bili_login_status() {
    local message dy_msg saved values
    if bili_account_ready; then
        if bili_auth_expired; then
            message='哔哩哔哩：登录已过期，请重新扫码登录'
        elif bili_in_cooldown; then
            message='哔哩哔哩：已扫码登录（风控冷却中，自动用抖音兜底）'
        else
            message='哔哩哔哩：已扫码登录'
        fi
    else
        message='哔哩哔哩：未登录（请点下方扫码）'
    fi
    if douyin_account_ready; then
        if douyin_auth_expired; then
            dy_msg='抖音：登录已过期，请用小爱-抖音登录工具重新登录'
        elif douyin_in_cooldown; then
            dy_msg='抖音：已保存登录（风控冷却中，自动用B站兜底）'
        else
            dy_msg='抖音：已保存登录'
        fi
    else
        dy_msg='抖音：未登录（请用小爱-抖音登录工具）'
    fi
    message="$message ｜ $dy_msg"
    saved=$(/usr/lib/lx06/script-settings show "$installed_script") || return 1
    if command -v media_form >/dev/null; then
        saved=$(media_form "$saved" display) || return 1
    fi
    values=$(get "$saved" '@.values') || return 1
    case "$values" in '{'*'}') printf '{"message":"%s","values":%s}\n' "$message" "$values";; *) return 1;; esac
}

music_channel_rules_valid() {
    local binary
    binary=$(public_pcm_binary) || return 1
    printf '%s' "$1" | "$binary" --validate-channels
}

public_duration_matches() {
    local actual="$1" expected="$2" tolerance=2500
    # The stock decoder can estimate VBR durations imprecisely. Allow a modest
    # difference when the complete file matches the HTTPS Archive manifest.
    if [ -n "$3" ] && [ "$((expected / 10))" -gt "$tolerance" ]; then tolerance=$((expected / 10)); fi
    [ "$actual" -gt 0 ] && [ "$actual" -ge "$((expected - tolerance))" ] &&
        [ "$actual" -le "$((expected + tolerance))" ]
}

# One bounded timestamp per observation. Never pass speech, media IDs,
# URLs, account data, or other caller-controlled fields to this function.
music_trace() {
    local tick
    case "$1" in
        official-play|mcp-play|official-next|mcp-next|request|replacement-ready|replacement-budget-release|replacement-early-release|replacement-stopped|skip|catalog-start|catalog-found|catalog-empty|catalog-ready|catalog-failed|guard-wait|guard-refused|guard-ready|refill-dialog|refill-owned|download-low-ram|download-low-tmp|download-ready|download-done|download-failed|prepared-ready|prepared-used|prepare-refused|submitted|progress|queue-published|slot-released|pending-released|stock-gain-held|stock-gain-released) ;;
        worker-request|worker-running|worker-launch-timeout|worker-entry|worker-admitted|worker-rejected|worker-return|worker-error|worker-signal) ;;
        catalog-published|catalog-merge-failed|catalog-single-track|catalog-search-failed|catalog-publication-deferred|catalog-transport-failed|catalog-response-rejected|catalog-search-retry|refill-eof-single-track|refill-stream-failed) ;;
        resolve-retry|download-budget-exceeded|mode-applied|refill-rebased|source-reused|source-prepared|pcm-low-memory|refill-memory-retry|skip-title-ready|skip-speech-start|skip-speech-end|pcm-prepare-start|pcm-prepare-ready) ;;
        pcm-memory-wait|pcm-memory-ready|pcm-memory-deferred|pcm-memory-resumed|pcm-memory-expired) ;;
        catalog-speech-correction|catalog-source-alternatives|queue-source-replaced|catalog-numeric-variants) ;;
        *) return 0;;
    esac
    read -r tick _ </proc/uptime || return 0
    printf '%s\n' "$tick" >"$state_dir/trace-$1" || :
}

public_download_limit() {
    local memory available swap_free reserve="$public_audio_reserve_kb" limit tmp_free
    memory=$(awk '$1 == "MemAvailable:" {available=$2} $1 == "SwapFree:" {swap=$2} END {print available, swap}' /proc/meminfo) || return 1
    read -r available swap_free <<EOF
$memory
EOF
    case "$available:$swap_free" in *[!0-9:]*|:*|*:) return 1;; esac
    # With little swap left, leave additional physical RAM for allocations
    # that can arrive while curl and the stock player are both active.
    [ "$swap_free" -ge 1024 ] || reserve=$((reserve + 8192))
    limit=$(((available - reserve) * 1024))
    [ "$limit" -ge 262144 ] || { music_trace download-low-ram; return 1; }
    tmp_free=$(df -Pk "$state_dir" | awk 'NR == 2 {print $4}') || return 1
    case "$tmp_free" in ''|*[!0-9]*) return 1;; esac
    # Keep room for dialogue scratch files on the same filesystem.
    if [ "$((tmp_free - 2048))" -lt "$((limit / 1024))" ]; then limit=$(((tmp_free - 2048) * 1024)); fi
    [ "$limit" -ge 262144 ] || { music_trace download-low-tmp; return 1; }
    printf '%s\n' "$limit"
}

public_clear_slot() {
    local file="$state_dir/public-$1.mp3"
    if [ -d "$state_dir/public-$1.pcm" ]; then public_pcm_remove "$1" || return 1; fi
    rm -f "$file" "$file.ready" "$file.headers" "$state_dir/public-$1.m4a"
}

public_pcm_binary() (
    local root path
    if root=$(music_provider_release 2>/dev/null) && [ -x "$root/music-pcm" ] && [ -f "$root/music-pcm" ] && [ ! -L "$root/music-pcm" ] && [ -O "$root/music-pcm" ]; then
        printf '%s\n' "$root/music-pcm"
        return 0
    fi
    path=/usr/lib/lx06/music-pcm
    if [ -x "$path" ] && [ -f "$path" ] && [ ! -L "$path" ] && [ -O "$path" ]; then
        printf '%s\n' "$path"
        return 0
    fi
    root=$(installed_music_release) || root="$portable_music_runtime"
    for path in "$root/music-pcm" "$root/bilibili-pcm" "$portable_music_runtime/bilibili-pcm"; do
        [ -x "$path" ] && [ -f "$path" ] && [ ! -L "$path" ] && [ -O "$path" ] || continue
        printf '%s\n' "$path"
        return 0
    done
    return 1
)

# Progress belongs to the decoder for this slot, independent of the native
# media status (which can describe a simultaneous voice reply).
public_pcm_state() {
    case "$1" in a|b) ;; *) return 1;; esac
    public_pcm_state_path "$state_dir/public-$1.pcm"
}

public_pcm_state_path() {
    local dir="$1" extra
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    { read -r pcm_phase pcm_position pcm_tick pcm_pid pcm_duck extra <"$dir/status" &&
      read -r pcm_duration <"$dir/duration"; } 2>/dev/null || return 1
    [ -z "$extra" ] || return 1
    case "$pcm_position:$pcm_tick:$pcm_pid:$pcm_duration" in *[!0-9:]*|:*|*:|*::* ) return 1;; esac
    case "$pcm_phase" in loading|ready|live|done|error) ;; *) return 1;; esac
    case "$pcm_duck" in 0|1) ;; *) return 1;; esac
    [ "$pcm_duration" -gt 0 ] && [ "$pcm_pid" -gt 1 ]
}

public_pcm_reader() {
    public_pcm_reader_path "$state_dir/public-$1.pcm"
}

public_pcm_reader_path() {
    local fd dir="$1"
    public_pcm_state_path "$dir" || return 1
    for fd in /proc/"$pcm_pid"/fd/*; do
        [ "$fd" -ef "$dir" ] && return 0
    done
    return 1
}

public_pcm_remove() {
    case "$1" in a|b) ;; *) return 1;; esac
    public_pcm_remove_path "$state_dir/public-$1.pcm"
}

public_pcm_remove_path() {
    local dir="$1" attempt=0 service services tick underruns queued buffered extra
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    if { read -r service <"$dir/service"; } 2>/dev/null; then
        case "$service" in lx06-bili-pcm-????????) ;; *) return 1;; esac
        case "$service" in *[!a-zA-Z0-9-]*) return 1;; esac
        if ! ubus -t 1 call service delete "{\"name\":\"$service\"}" >/dev/null 2>&1; then
            services=$(ubus -S -t 1 call service list "{\"name\":\"$service\"}") || return 1
            [ "$services" = '{}' ] || return 1
        fi
    fi
    while public_pcm_reader_path "$dir"; do
        attempt=$((attempt + 1))
        if [ "$attempt" -eq 8 ]; then
            kill "$pcm_pid" 2>/dev/null || :
        elif [ "$attempt" -eq 14 ]; then
            kill -9 "$pcm_pid" 2>/dev/null || :
        elif [ "$attempt" -ge 18 ]; then
            return 1
        fi
        sleep 0.05
    done
    if { read -r tick underruns queued buffered extra <"$dir/underruns"; } 2>/dev/null && [ -z "$extra" ]; then
        case "$tick:$underruns:${queued:-0}:${buffered:-0}" in *[!0-9:]*|:*|*::*|*:) ;; *)
            printf '%s %s %s %s\n' "$tick" "$underruns" "${queued:-0}" "${buffered:-0}" >"$state_dir/last-pcm-underrun" || :;;
        esac
    fi
    if { read -r tick queued buffered extra <"$dir/underrun-timing"; } 2>/dev/null && [ -z "$extra" ]; then
        case "$tick:$queued:$buffered" in *[!0-9:]*|:*|*::*|*:) ;; *)
            printf '%s %s %s\n' "$tick" "$queued" "$buffered" >"$state_dir/last-pcm-underrun-timing" || :;;
        esac
    fi
    # Persist learned full-track EBU-R128 integrated RMS for constant ReplayGain on future plays
    local tid lrms ldb=/data/lx06/music-accounts/loudness.tsv
    if { read -r tid <"$dir/track-id"; } 2>/dev/null && { read -r lrms <"$dir/loudness"; } 2>/dev/null; then
        case "$tid" in
            ''|*[!a-zA-Z0-9_.:-]*) ;;
            *) case "$lrms" in ''|*[!0-9]*) ;; *)
                if [ "$lrms" -ge 500 ] && [ "$lrms" -le 32768 ]; then
                    mkdir -p /data/lx06/music-accounts 2>/dev/null || :
                    [ -f "$ldb" ] || : >"$ldb" 2>/dev/null || :
                    awk -F '\t' -v k="$tid" -v v="$lrms" '
                        $1 != k && NF == 2 { a[++n] = $0 }
                        END {
                            a[++n] = k "\t" v
                            start = n > 1000 ? n - 999 : 1
                            for (i = start; i <= n; i++) print a[i]
                        }
                    ' "$ldb" 2>/dev/null >"$ldb.new.$$" && mv -f "$ldb.new.$$" "$ldb" 2>/dev/null || rm -f "$ldb.new.$$" 2>/dev/null || :
                fi;;
            esac;;
        esac
    fi
    rm -f "$dir/status" "$dir/status.new" "$dir/origin" "$dir/origin.1" "$dir/origin.2" "$dir/service" "$dir/duration" "$dir/probe-window" "$dir/activate" "$dir/finish" \
        "$dir/audible" "$dir/audible.new" "$dir/lane-stream" "$dir/lane-prefill" \
        "$dir/track-id" "$dir/loudness-in" "$dir/loudness" "$dir/loudness.new" \
        "$dir/underruns" "$dir/underruns.new" "$dir/underrun-timing" "$dir/resume" && rmdir "$dir"
}

public_pcm_launch() {
    local dir="$1" path="$2" service="$3" request
    . /usr/share/libubox/jshn.sh
    json_init
    json_add_string name "$service"
    json_add_object instances
    json_add_object audio
    json_add_array command
    json_add_string '' "$path"
    json_add_string '' "$dir"
    json_add_string '' "$state_dir"
    json_close_array
    json_close_object
    json_close_object
    request=$(json_dump) || return 1
    ubus -t 1 call service set "$request" >/dev/null
}

public_pcm_memory_available() {
    awk '
        /^MemAvailable:/ { available=$2 }
        /^MemFree:/ { free=$2 }
        /^CmaFree:/ { cma=$2 }
        /^SwapFree:/ { swap=$2 }
        END {
            # Keep physical non-CMA headroom for kernel stacks while allowing
            # smooth concurrent streaming + voice dialogue backed by zram.
            if (free-cma<2560) exit 1
            if (available>=14336 && swap>=2048) exit 0
            if (available>=18432) exit 0
            exit 1
        }
    ' /proc/meminfo
}

public_pcm_wait_memory() {
    local now
    public_pcm_memory_available && return 0
    [ "${public_background:-0}" != 1 ] &&
        [ -n "${public_request:-}${refill_skip:-}" ] || return 3
    now=$(uptime_millis) || return 3
    if [ -z "$memory_deadline" ]; then
        if [ "${LX06_MCP_SESSION:-0}" = 1 ]; then
            memory_deadline=$((now + 500))
        else
            memory_deadline=$((now + 7000))
        fi
    fi
    music_trace pcm-memory-wait
    while [ "$now" -lt "$memory_deadline" ]; do
        public_network_allowed || return 5
        sleep 0.25
        if public_pcm_memory_available; then
            public_network_allowed || return 5
            music_trace pcm-memory-ready
            return 0
        fi
        now=$(uptime_millis) || break
    done
    return 3
}

public_pcm_prepare() {
    local id="$1" duration="$2" dir="$3" binary="$4" hint_cid="${5:-}" addresses address deadline now attempt=0 service waited
    local memory_deadline= memory_result probe_seconds saved
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    probe_seconds=$(get "$saved" '@.values.preflight_seconds') || probe_seconds=2
    case "$probe_seconds" in [1-5]) ;; *) probe_seconds=2;; esac
    local is_douyin=0
    case "$id" in
        douyin-aac:*) is_douyin=1;;
        *) bili_id "$id" || return 1;;
    esac
    public_pcm_wait_memory || { memory_result=$?; if [ "$memory_result" = 3 ]; then music_trace pcm-low-memory; music_log "预检暂缓 原因=可用内存不足"; fi; return "$memory_result"; }
    chmod 700 "$state_dir" 2>/dev/null || :
    service="lx06-bili-pcm-${dir##*.}"
    deadline=$(uptime_seconds) || return 1
    if [ "$is_douyin" = 1 ]; then
        addresses=$(douyin_lookup_aac_url "${id#douyin-aac:}") || return "$?"
    else
        addresses=$(public_fresh_source=1 bili_lookup_sources "$id" "$duration" "$((deadline+8))" "$hint_cid") || return "$?"
    fi
    while IFS= read -r address; do
        if [ "$is_douyin" = 1 ]; then
            douyin_cdn_url "$address" || continue
        else
            bili_cdn_url "$address" || continue
        fi
        public_network_allowed || return 5
        [ "$attempt" -lt 6 ] || break
        attempt=$((attempt + 1))
        if [ -f "$dir/service" ]; then public_pcm_remove_path "$dir" && mkdir -m 700 "$dir" || return 1; fi
        if [ "${public_live_lane:-0}" = 1 ]; then
            : >"$dir/lane-stream"
            if [ -S "$state_dir/pcm-output.sock" ]; then : >"$dir/lane-prefill"; fi
        fi
        printf '%s\n' "$service" >"$dir/service" && printf '%s\n' "$duration" >"$dir/duration" &&
            printf '%s\n' "$probe_seconds" >"$dir/probe-window" &&
            printf '%s\n' "$id" >"$dir/track-id" &&
            (
                cached_rms=
                if [ -s /data/lx06/music-accounts/loudness.tsv ]; then
                    cached_rms=$(awk -F '\t' -v k="$id" '$1==k {v=$2} END{if(v+0>=500 && v+0<=32768) print v}' /data/lx06/music-accounts/loudness.tsv 2>/dev/null || :)
                fi
                if [ -n "$cached_rms" ]; then
                    printf '%s\n' "$cached_rms" >"$dir/loudness-in" || :
                else
                    rm -f "$dir/loudness-in" 2>/dev/null || :
                fi
            ) &&
            if [ "$is_douyin" = 1 ]; then
                printf 'url = "%s"\nreferer = "https://www.douyin.com/"\nuser-agent = "%s"\n' "$address" "$douyin_ua" >"$dir/origin" || return 1
                local dy_alt dy_idx=0
                rm -f "$dir/origin.1" "$dir/origin.2" 2>/dev/null || :
                while IFS= read -r dy_alt; do
                    [ -n "$dy_alt" ] && [ "$dy_alt" != "$address" ] || continue
                    douyin_cdn_url "$dy_alt" || continue
                    dy_idx=$((dy_idx + 1))
                    printf 'url = "%s"\nreferer = "https://www.douyin.com/"\nuser-agent = "%s"\n' "$dy_alt" "$douyin_ua" >"$dir/origin.$dy_idx" || :
                    [ "$dy_idx" -lt 2 ] || break
                done <<DY_ALT_EOF
$addresses
DY_ALT_EOF
            else
                printf 'url = "%s"\nreferer = "https://www.bilibili.com/video/%s/"\nuser-agent = "Mozilla/5.0"\n' "$address" "$id" >"$dir/origin" || return 1
                # Also write up to 2 backup CDN mirrors of the exact same .m4s file for seamless Range failover.
                local base_path alt_addr alt_path alt_idx=0
                base_path=${address%%\?*}; base_path=${base_path##*/}
                rm -f "$dir/origin.1" "$dir/origin.2" 2>/dev/null || :
                while IFS= read -r alt_addr; do
                    [ -n "$alt_addr" ] && [ "$alt_addr" != "$address" ] || continue
                    bili_cdn_url "$alt_addr" || continue
                    alt_path=${alt_addr%%\?*}; alt_path=${alt_path##*/}
                    [ "$alt_path" = "$base_path" ] || continue
                    alt_idx=$((alt_idx + 1))
                    printf 'url = "%s"\nreferer = "https://www.bilibili.com/video/%s/"\nuser-agent = "Mozilla/5.0"\n' "$alt_addr" "$id" >"$dir/origin.$alt_idx" || :
                    [ "$alt_idx" -lt 2 ] || break
                done <<ALT_EOF
$addresses
ALT_EOF
            fi
        public_pcm_wait_memory || { memory_result=$?; if [ "$memory_result" = 3 ]; then music_trace pcm-low-memory; music_log "预检暂缓 原因=可用内存不足"; fi; return "$memory_result"; }
        public_network_allowed || return 5
        [ "${public_live_lane:-0}" != 1 ] || music_trace pcm-stream-launch
        public_pcm_launch "$dir" "$binary" "$service" || :
        if [ "${public_background:-0}" != 1 ]; then
            waited=0
            "$binary" --wait-ready "$dir" "$state_dir" "${public_request:-}" || waited=$?
            case "$waited" in 0) return 0;; 5) return 5;; 2) ;; *) continue;; esac
        fi
        # A previous binary can still play. Fall back to its status file.
        deadline=$(uptime_millis) || return 1
        deadline=$((deadline+probe_seconds*1000))
        while now=$(uptime_millis) && [ "$now" -lt "$deadline" ]; do
            public_network_allowed || return 5
            if public_pcm_state_path "$dir"; then
                [ "$pcm_phase" != error ] || break
                [ "$pcm_phase" != ready ] || return 0
            fi
            sleep 0.05
        done
    done <<EOF
$addresses
EOF
    music_log "音源预检未通过 候选地址数=${attempt:-0} 预检秒数=$probe_seconds 播放器状态=${pcm_phase:-未就绪}"
    if [ "$is_douyin" = 1 ] && [ "${dy_refreshed:-0}" != 1 ]; then
        rm -f "$state_dir/dy-aac-${id#douyin-aac:}" 2>/dev/null || :
        local fresh_addrs
        if fresh_addrs=$(douyin_lookup_aac_url "${id#douyin-aac:}" 1) && [ -n "$fresh_addrs" ]; then
            dy_refreshed=1 public_pcm_prepare "$id" "$duration" "$dir" "$binary" "$hint_cid"
            return "$?"
        fi
    fi
    return 1
}

public_pcm_prepare_job() (
    local attempts=0
    exec 9>&-
    exec 8>"$state_dir/pcm-candidate.lock"
    until flock -n 8; do
        public_network_allowed || return 5
        attempts=$((attempts + 1))
        [ "$attempts" -lt 20 ] || return 5
        sleep 0.1
    done
    public_network_allowed || return 5
    ( public_network public_pcm_prepare "$@" )
)

public_clear_pending() {
    rm -f "$state_dir/pending-slot" "$state_dir/pending-id" "$state_dir/pending-until" "$state_dir/pending-queue" "$state_dir/pending-scope"
}

# Caller owns control.lock. Stop a native player only when it holds one of
# our files. The independent AUX route must not be stopped on a queue change.
public_retire_player() {
    local slot reply
    for slot in a b; do
        if [ ! -d "$state_dir/public-$slot.pcm" ] && public_player_holds_slot "$slot"; then
            reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] && stopped_status || return 1
            public_player_holds_slot "$slot" && return 1
        fi
        public_clear_slot "$slot" || return 1
    done
}

public_teardown_music() {
    stop_refill
    if command -v public_lane_stop >/dev/null 2>&1; then public_lane_stop; fi
    /bin/wakeup.sh --lx06-music-stock release >/dev/null 2>&1 || :
    music_stock_light off || :
    public_clear_pending
    rm -f "$state_dir/owner" "$state_dir/last-batch" "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/public-queue.new" \
        "$state_dir/skip" "$state_dir/mode" "$state_dir/mode.new" "$state_dir/current" "$state_dir/current.new" \
        "$state_dir/ended" "$state_dir/play-request" "$state_dir/skip-result" "$state_dir/skip-result.new" \
        "$state_dir/skip-title" "$state_dir/skip-title.new" "$state_dir/playlist-id" "$state_dir/visited" "$state_dir/history"
    public_clear_prepared
    public_clear_slot a
    public_clear_slot b
    public_clear_idle_scratch
}

public_missing_title() {
    local slot= reply message='没找到这首歌的完整版。'
    if [ -d "$state_dir/public-a.pcm" ] || [ -d "$state_dir/public-b.pcm" ]; then
        public_clear_slot a && public_clear_slot b || error '没找到这首歌的完整版，暂未确认播放器已停止。'
    elif { read -r slot <"$state_dir/public-slot"; } 2>/dev/null; then
        case "$slot" in
            a|b)
                if public_snapshot && public_player_holds_slot "$slot"; then
                    reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] && stopped_status ||
                        error '没找到这首歌的完整版，暂未确认播放器已停止。'
                fi;;
        esac
    fi
    public_teardown_music
    flock -u 9
    if [ "$music_entry" = official ]; then
        (
            . /usr/share/libubox/jshn.sh
            json_init
            json_add_string text "$message"
            json_add_int play 1
            json_add_int save 0
            ubus -t 3 call mibrain text_to_speech "$(json_dump)" >/dev/null
        ) || :
    fi
    error "$message"
}

# A downloader owns this temporary file until it reacquires control.lock.
public_drop_stage() {
    [ -z "${public_stage:-}" ] || rm -f "$public_stage"
    public_stage=
}

# Retire scratch from an interrupted job when no playlist or request owns it.
# Take the network lock as well so a remaining curl cannot be using these paths.
public_clear_idle_scratch() (
    [ ! -e "$state_dir/public-slot" ] && [ ! -e "$state_dir/pending-slot" ] &&
        ! public_request_current && ! refill_running || return 0
    exec 7>"$state_dir/network.lock"
    flock -n 7 || return 0
    for scratch in "$state_dir"/pcm.????????; do
        [ ! -d "$scratch" ] || public_pcm_remove_path "$scratch" || :
    done
    rm -f "$state_dir"/tail.???????? "$state_dir"/api.?????? "$state_dir"/catalog.???????? \
        "$state_dir"/catalog.????????.out "$state_dir"/refill.???????? "$state_dir"/bili-source.[1-4] \
        "$state_dir"/bili-source.new
    douyin_helper prune-cache "$state_dir" 7200 >/dev/null 2>&1 || :
)

public_read_receipt() {
    { read -r public_receipt _ <"$state_dir/current"; } 2>/dev/null && [ -n "$public_receipt" ]
}

public_lock_refill() {
    local attempts=0
    until flock -n 9; do
        attempts=$((attempts + 1))
        [ "$attempts" -lt 20 ] || return 1
        sleep 0.1
    done
}

public_request_current() {
    local id pid until now ignored
    { read -r id pid until <"$state_dir/play-request"; } 2>/dev/null || return 1
    case "$pid:$until" in *[!0-9:]*|:*|*:) return 1;; esac
    read -r now ignored </proc/uptime || return 1
    [ -n "$id" ] && [ "${now%%.*}" -lt "$until" ] && kill -0 "$pid" 2>/dev/null || return 1
    [ -z "${1:-}" ] || [ "$id" = "$1" ]
}

public_request_begin() {
    local now previous pid until
    verified_old_pid=
    if { read -r previous pid until <"$state_dir/play-request"; } 2>/dev/null &&
        public_foreground_pid "$pid" "$previous"; then
        verified_old_pid=$pid
    fi
    read -r public_request </proc/sys/kernel/random/uuid || return 1
    [ -n "$public_request" ] && now=$(uptime_seconds) || return 1
    public_request_save "$((now + 120))"
}

public_network_allowed() {
    if [ -n "${public_request:-}" ]; then
        public_request_current "$public_request"
    else
        ! public_request_current && { [ "${public_background:-0}" != 1 ] ||
            { [ "${public_catalog_job:-0}" = 1 ] && [ -s "$state_dir/skip" ]; } ||
            ! public_dialog_busy "${public_catalog_job:-0}"; }
    fi
}

# Serialize network allocations. No curl or parser can inherit the control lock.
# Use the command substitution's process for fd isolation. Non-capturing
# calls explicitly provide their own subshell so fd 9 survives in the parent.
public_network() {
    local attempts=0
    exec 9>&-
    exec 7>"$state_dir/network.lock"
    until flock -n 7; do
        public_network_allowed || return 5
        attempts=$((attempts + 1))
        [ "$attempts" -lt 200 ] || return 5
        sleep 0.1
    done
    public_network_allowed || return 5
    "$@"
}

public_download_stage() {
    local limit
    limit=$(public_download_limit) || return 3
    music_trace download-ready
    local result=0
    bili_fetch_audio "$1" "$2" "$3" "$limit" "${4:-}" || result=$?
    case "$result" in
        0) music_trace download-done;;
        3) music_trace download-budget-exceeded;;
        *) music_trace download-failed;;
    esac
    return "$result"
}

# Only the owning queue may use the spare rows. A new request replaces
# this one bounded list under control.lock; a late worker cannot publish it.
media_pool_store() (
    local id="$1" tmp
    [ -n "$id" ] || return 0
    umask 077
    tmp=$(mktemp "$state_dir/.pool.XXXXXX") || return 1
    { printf '%s\n' "$id"; printf '%s\n' "$2" | LC_ALL=C awk -F '\t' '
        NF>=6 && $6=="full" && !seen[$1]++ && n<32 && bytes+length($0)<24576 {
            print; bytes+=length($0)+1; n++
        }'; } >"$tmp" && mv -f "$tmp" "$state_dir/pool" || rm -f "$tmp"
)
media_pool() {
    local id
    [ -n "${playlist_gen:-}" ] && [ -f "$state_dir/pool" ] && [ ! -L "$state_dir/pool" ] || return 1
    ID="$playlist_gen" awk 'NR==1{if($0!=ENVIRON["ID"])exit 1; next} {print}' "$state_dir/pool"
}

public_queue_owner() {
    if [ "${scope:-}" = video ]; then printf 'video\n'; else printf 'music\n'; fi
}

public_refill_still_owns() {
    local queue_owner
    { read -r queue_owner <"$state_dir/owner"; } 2>/dev/null && [ "$queue_owner" = "$(public_queue_owner)" ] &&
        public_read_receipt && [ "$public_receipt" = "$refill_receipt" ]
}

public_read_skip() {
    local receipt request until now action entry ignored
    { read -r receipt request until action entry <"$state_dir/skip"; } 2>/dev/null || return 1
    [ "$receipt" = "$refill_receipt" ] && [ -n "$request" ] || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    read -r now ignored </proc/uptime && [ "${now%%.*}" -lt "$until" ] || return 1
    case "$action" in ''|next) skip_action=next;; previous|replay) skip_action=$action;; *) return 1;; esac
    skip_entry=$entry
    skip_id=$request
}

public_skip_unchanged() {
    local skip_id= skip_action= skip_entry=
    if [ -n "${refill_skip:-}" ]; then
        public_read_skip && [ "$skip_id" = "$refill_skip" ]
    else
        [ ! -e "$state_dir/skip" ]
    fi
}

public_skip_complete() {
    [ -n "${refill_skip:-}" ] || return 0
    printf '%s %s\n' "$refill_skip" "$1" >"$state_dir/skip-result.new" &&
        mv -f "$state_dir/skip-result.new" "$state_dir/skip-result" || :
}

public_wait_skip_result() {
    local wanted="$1" now deadline id outcome title reported=0 generation= active=
    { read -r generation _ <"$state_dir/request-owner"; } 2>/dev/null || generation=
    now=$(uptime_millis) || return 1
    deadline=$((now+8000))
    flock -u 9 || return 1
    while now=$(uptime_millis) && [ "$now" -lt "$deadline" ]; do
        if [ "${LX06_MCP_SKIP_TITLE:-0}" = 1 ] && [ "$reported" = 0 ] &&
           { IFS="$tab" read -r id title <"$state_dir/skip-title"; } 2>/dev/null &&
           [ "$id" = "$wanted" ] && [ -n "$title" ]; then
            printf 'title\t%s\n' "$title"
            reported=1
        fi
        if { read -r id outcome <"$state_dir/skip-result"; } 2>/dev/null && [ "$id" = "$wanted" ]; then
            case "$outcome" in ended) return 3;; bili-auth) return 12;; bili-limit) return 13;; esac
            [ "$outcome" = played ]
            return "$?"
        fi
        # Stop and explicit replacement invalidate the waiting skip.
        # Do not hold a dialogue for the full 8/22 second timeout.
        if [ -n "$generation" ]; then
            { read -r active _ <"$state_dir/request-owner"; } 2>/dev/null || active=
            [ "$active" = "$generation" ] || return 4
        fi
        sleep 0.08
    done
    return 2
}

public_refill_can_commit() {
    public_refill_still_owns || return 1
    ! public_request_current || return 1
    [ ! -e "$state_dir/pending-slot" ] && public_skip_unchanged && ! public_music_switch_waits || return 1
    public_read_mode
    [ "$queue_mode:$queue_resume" = "$refill_mode" ]
}

public_note_exit() {
    # A single bounded record: no song titles, track identifiers or URLs.
    printf '%s %s\n' "$(uptime_seconds)" "$1" >"$state_dir/refill-exit" || :
}

public_pcm_note_finish() {
    local stage code position extra
    { read -r stage code position extra <"$state_dir/public-$1.pcm/finish"; } 2>/dev/null || return 0
    case "$stage" in launch|stream|wait|download|audio|drain) ;; *) return 0;; esac
    case "${code#-}:$position" in *[!0-9:]*|:*|*:) return 0;; esac
    [ -z "$extra" ] || return 0
    printf '%s %s %s %s\n' "$(uptime_millis)" "$stage" "$code" "$position" >"$state_dir/last-pcm-finish" || :
}

public_record_current() {
    local slot="$1" index="$2" file_id
    if [ -d "$state_dir/public-$slot.pcm" ]; then
        public_pcm_state "$slot" && [ "$pcm_phase" = live ] || return 1
        file_id="pcm:$pcm_pid"
    else
    # The stock BusyBox image has ls but does not ship the stat applet.
        file_id=$(LC_ALL=C ls -Lidn "$state_dir/public-$slot.m4a" | awk 'NR==1 && $1 ~ /^[0-9]+$/ && $6 ~ /^[0-9]+$/ && $6+0>0 {print $1 ":" $6}')
    fi
    [ -n "$file_id" ] || return 1
    printf '%s %s %s %s\n' "$public_submission" "$slot" "$index" "$file_id" >"$state_dir/current.new" &&
        mv -f "$state_dir/current.new" "$state_dir/current"
}

# Call after the new track has confirmed progress, with control.lock held.
# Publish ownership before unlinking the old audio; repeat keeps its own slot.
public_commit_slot() {
    local slot="$1" index="$2" retired had_audio=0
    case "$slot" in a) retired=b;; b) retired=a;; *) return 1;; esac
    public_record_current "$slot" "$index" || return 1
    printf '%s\n' "$slot" >"$state_dir/public-slot" || return 1
    public_clear_pending || return 1
    if [ -e "$state_dir/public-$retired.m4a" ] || [ -d "$state_dir/public-$retired.pcm" ]; then had_audio=1; fi
    public_clear_slot "$retired" || return 1
    if [ "$had_audio" = 1 ]; then music_trace slot-released; fi
}

# Call with control.lock held. A TTS handoff, pause, failed query, or
# playing URL may still need the file. Require two stopped snapshots.
public_reclaim_stopped_cache() {
    local info attempt slot="$1" current duck_dir=/tmp/lx06-music-duck active now
    if [ -n "$slot" ]; then
        read -r current <"$state_dir/public-slot" || return 0
        [ "$slot" = "$current" ] || return 0
    fi
    if { read -r active <"$state_dir/public-slot"; } 2>/dev/null && public_pcm_state "$active"; then
        case "$pcm_phase" in
            done|error) ;;
            live)
                now=$(uptime_millis) || return 0
                [ "$((now-pcm_tick))" -ge 8000 ] || return 0
                public_clear_slot "$active" || return 1;;
            *) return 0;;
        esac
    else
      for attempt in 1 2; do
        [ ! -e "$duck_dir/levels" ] && [ ! -e "$duck_dir/stock-levels" ] || return 0
        info=$(status) && player_fields "$info" || return 0
        case "$play_status:$play_type" in 0:|0:3|3:|3:3) ;; *) return 0;; esac
        [ "$attempt" = 2 ] || sleep 0.25
      done
    fi
    [ ! -e "$duck_dir/levels" ] && [ ! -e "$duck_dir/stock-levels" ] || return 0
    public_player_holds_slot a && return 0
    public_player_holds_slot b && return 0
    public_clear_slot a && public_clear_slot b || return 1
    public_clear_pending && public_clear_prepared &&
        rm -f "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/skip" "$state_dir/last-batch" "$state_dir/current" "$state_dir/ended" "$state_dir/playlist-id" "$state_dir/visited" "$state_dir/history"
}

# A timed-out URL submission can outlive its caller. Allow a replacement
# after the recovery window only if the player positively reports idle.
public_expire_pending() {
    local until now pending
    [ -f "$state_dir/pending-slot" ] || return 0
    read -r until <"$state_dir/pending-until" || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(uptime_seconds) || return 1
    [ "$now" -ge "$until" ] || return 1
    if read -r pending <"$state_dir/pending-slot" && [ -d "$state_dir/public-$pending.pcm" ]; then
        public_clear_slot "$pending" && public_clear_pending
        return "$?"
    fi
    public_reclaim_stopped_cache '' || return 1
    [ ! -f "$state_dir/pending-slot" ]
}

# Wait without monopolizing the lock needed by the confirmation worker.
# A newer command invalidates this wait before we touch the player.
public_wait_pending() {
    local deadline now
    [ -f "$state_dir/pending-slot" ] || return 0
    now=$(uptime_seconds) || return 1
    deadline=$((now + $1))
    while public_request_current "$public_request"; do
        public_expire_pending && return 0
        now=$(uptime_seconds) || break
        [ "$now" -lt "$deadline" ] || break
        flock -u 9 || return 1
        sleep 0.25
        public_lock_refill || return 1
    done
    return 1
}

# Called with control.lock held. A stock catalog track has a numeric audio
# ID; our local and direct-URL tracks do not. Reclaim only when the player
# positively identifies a stock track, never on an incomplete status read.
public_reclaim_native_cache() {
    public_snapshot || return 1
    case "$play_status:$play_type" in 1:3|2:3) ;; *) return 1;; esac
    [ -n "$play_id" ] || return 1
    public_player_holds_slot a && return 1
    public_player_holds_slot b && return 1
    public_clear_slot a && public_clear_slot b && public_clear_prepared &&
        rm -f "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/skip" "$state_dir/last-batch" \
            "$state_dir/current" "$state_dir/ended" "$state_dir/playlist-id" "$state_dir/visited" "$state_dir/history"
}

public_player_holds_slot() {
    local slot="$1" file pid fd pids
    case "$slot" in a|b) ;; *) return 1;; esac
    if [ -d "$state_dir/public-$slot.pcm" ]; then
        public_pcm_reader "$slot" && [ "$pcm_phase" = live ]
        return "$?"
    fi
    file="$state_dir/public-$slot.m4a"
    [ -s "$file" ] && [ ! -L "$file" ] || return 1
    pids=$(pidof mediaplayer) || return 1
    for pid in $pids; do
        case "$pid" in ''|*[!0-9]*) continue;; esac
        for fd in /proc/"$pid"/fd/*; do
            [ "$fd" -ef "$file" ] && [ "$(readlink "$fd")" = "$file" ] && return 0
        done
    done
    return 1
}

public_confirm_progress() {
    local info
    if [ -d "$state_dir/public-$1.pcm" ]; then
        public_pcm_reader "$1" && [ "$pcm_phase" = live ] && [ "$pcm_position" -gt 100 ] || return 1
        play_status=1 play_type=3 play_id= play_position=$pcm_position play_duration=$pcm_duration
        return 0
    fi
    info=$(status) && player_fields "$info" || return 1
    [ "$play_status" = 1 ] && [ "$play_type" = 3 ] && [ -z "$play_id" ] || return 1
    # The decoder's duration may differ from the upstream catalog. Require
    # the player to have opened this local file before claiming its progress.
    [ "${play_position:-0}" -gt 100 ] && [ "${play_duration:-0}" -ge "$play_position" ] &&
        public_player_holds_slot "$1"
}

public_pending_matches() {
    local pending id
    { read -r pending <"$state_dir/pending-slot" && [ "$pending" = "$1" ] &&
      read -r id <"$state_dir/pending-id" && [ "$id" = "$2" ]; } 2>/dev/null
}

# Success passes the lock to the caller, which publishes the queue before
# another control can run. Explicit stop remains available while we wait.
public_wait_late() {
    local slot="$1" submission="$3" deadline previous=0 previous_duration= poll_interval=0.5
    [ -z "${refill_skip:-}" ] || poll_interval=0.20
    [ ! -d "$state_dir/public-$slot.pcm" ] || poll_interval=0.10
    [ -n "$submission" ] || return 1
    if [ -n "${4:-}" ]; then
        deadline=$(( $(uptime_seconds) + $4 ))
    else
        { read -r deadline <"$state_dir/pending-until"; } 2>/dev/null || return 1
        case "$deadline" in ''|*[!0-9]*) return 1;; esac
    fi
    while [ "$(uptime_seconds)" -lt "$deadline" ]; do
        sleep "$poll_interval"
        flock -n 9 || continue
        if ! public_pending_matches "$slot" "$submission"; then
            flock -u 9
            return 1
        fi
        if public_confirm_progress "$slot"; then
            if [ "$previous" -gt 0 ] && [ "$previous_duration" = "$play_duration" ] && [ "$play_position" -gt "$previous" ]; then
                public_submission=$submission
                if ! public_started_at=$(uptime_millis); then
                    flock -u 9
                    return 1
                fi
                # Catch a late native media submission as PCM becomes live.
                if [ "$music_entry" != official ] && [ -z "${refill_receipt:-}" ] &&
                   [ -d "$state_dir/public-$slot.pcm" ]; then
                    if _mp_info=$(status) && player_fields "$_mp_info"; then
                        case "$play_status:$play_type" in
                            1:3|1:5|2:3|2:5) stop_player >/dev/null 2>&1 || :;;
                        esac
                    fi
                fi
                music_trace progress
                return 0
            fi
            previous=$play_position previous_duration=$play_duration
        else
            previous=0
        fi
        flock -u 9
    done
    return 1
}

# Only the worker for this exact submission may retire it. An old worker
# can wake after a stop or replacement has already reused the same slot.
public_complete_pending() {
    public_wait_late "$1" "$2" "$3" && return 0
    public_lock_refill || return 1
    if public_pending_matches "$1" "$3"; then
        public_note_exit unconfirmed-start
        if public_expire_pending; then
            music_trace pending-released
            music_stock_light off || :
        fi
    fi
    flock -u 9
    return 1
}

public_read_player_key() {
    # A snapshot without a usable identity is not permission to stop a player.
    case "$play_status:$play_type" in
        0:|0:3|3:|3:3) current_player_key=idle;;
        1:3|2:3)
            # The stock player can keep its active state while decoder metadata
            # is unavailable. A zero duration does not identify another song.
            [ -n "$play_position" ] && [ "${play_duration:-0}" -gt 0 ] || return 1
            current_player_key="$play_status:$play_id:$play_duration";;
        *) return 1;;
    esac
}

public_player_key() {
    local current_player_key
    public_read_player_key && printf '%s\n' "$current_player_key"
}

public_can_replace() {
    local key="$1" position="$2" stamp="$3" current now elapsed ended_receipt ended_at
    current=$(public_player_key) || return 1
    if [ "${public_proven_eof:-0}" = 1 ]; then
        # Only the owned refill worker can prove this terminal snapshot.
        # The decoder can change status at EOF without changing the track.
        case "$key" in
            idle) [ "$current" = idle ];;
            [12]::*)
                [ "$position" -ge "${key##*:}" ] &&
                    { [ "$current" = idle ] ||
                      { [ "${current#*:}" = "${key#*:}" ] && [ "$play_position" = "$position" ]; }; };;
            *) return 1;;
        esac
        return $?
    fi
    if [ "$current" = idle ]; then
        [ "$key" = idle ] && return 0
        [ "${key%%:*}" = 1 ] || return 1
        # The refill worker can attest natural EOF only for the same track.
        if [ "${public_automatic:-0}" != 1 ]; then
            [ "${public_guard_receipt:-}" ] && public_read_receipt &&
                [ "$public_receipt" = "$public_guard_receipt" ] || return 1
            if { read -r ended_receipt ended_at <"$state_dir/ended"; } 2>/dev/null &&
                [ "$ended_receipt" = "$public_guard_receipt" ] && [ "$ended_at" -ge "$stamp" ]; then
                return 0
            fi
        fi
        now=$(uptime_millis) || return 1
        public_track_ended "${key##*:}" "$position" "$((now - stamp))"
        return $?
    fi
    [ "$current" = "$key" ] && [ "$key" != idle ] || return 1
    if [ "$play_status" = 2 ]; then
        [ "$play_position" = "$position" ]
    else
        # A running URL can restart with the same duration. A backward jump
        # is not a continuation of the snapshot we authorized.
        now=$(uptime_millis) || return 1
        elapsed=$((now - stamp))
        [ "$elapsed" -ge 0 ] && [ "$play_position" -ge "$position" ] &&
            [ "$((play_position - position))" -le "$((elapsed + 1500))" ]
    fi
}

public_snapshot() {
    local info slot now
    if { read -r slot <"$state_dir/public-slot"; } 2>/dev/null && [ -d "$state_dir/public-$slot.pcm" ]; then
        play_status=3 play_type=3 play_id= play_duration=0 play_position=0
        if public_pcm_state "$slot" && [ "$pcm_phase" = live ] && now=$(uptime_millis) &&
           [ "$((now-pcm_tick))" -lt 5000 ]; then
            play_status=1 play_position=$pcm_position play_duration=$pcm_duration
        fi
        return 0
    fi
    info=$(status) && player_fields "$info"
}

public_guard_replacement() {
    public_guard_key=$(public_player_key) || return 1
    public_guard_position=$play_position
    public_guard_stamp=$(uptime_millis)
    public_guard_receipt=
    if [ "${public_automatic:-0}" != 1 ] && [ "${public_guard_key%%:*}" = 1 ] &&
        [ -z "$play_id" ] && public_read_receipt; then
        public_guard_receipt=$public_receipt
    fi
    [ -n "$public_guard_stamp" ]
}

# Official speech can report playing with neither a media type nor any
# track fields. Download while that speech plays. Afterward, replace only
# an idle player or the same owned file that resumed after the reply.
public_unidentified_speech() {
    [ "$music_entry" = official ] || return 1
    case "$play_status:$play_type:$play_id:$play_position:$play_duration" in
        1::::|1:1:*) return 0;;
    esac
    return 1
}

public_wait_idle_guard() {
    local deadline now slot
    now=$(uptime_millis) || return 1
    deadline=$((now + 8000))
    while public_request_current "$public_request"; do
        if public_snapshot; then
            if [ "$(public_player_key)" = idle ]; then public_guard_replacement; return $?; fi
            if [ -n "${deferred_receipt:-}" ] && public_read_receipt &&
               [ "$public_receipt" = "$deferred_receipt" ] &&
               read -r slot <"$state_dir/public-slot" && public_player_holds_slot "$slot"; then
                public_guard_replacement && return 0
            fi
            public_unidentified_speech || return 1
        fi
        now=$(uptime_millis) && [ "$now" -lt "$deadline" ] || return 1
        flock -u 9 || return 1
        sleep 0.4
        public_lock_refill || return 1
        [ ! -e "$state_dir/pending-slot" ] || return 1
    done
    return 1
}

public_dialog_busy() {
    local name stamp now= age limit
    [ ! -e /tmp/lx06-music-duck/levels ] && [ ! -e /tmp/lx06-music-duck/stock-levels ] || return 0
    for name in pcm-stock-focus pcm-stock-effects; do
        # A stale stock animation must not starve the catalog. The actual
        # wake/assistant gain lease still defers background network work.
        [ "${1:-0}" != 1 ] || [ "$name" != pcm-stock-effects ] || continue
        { read -r stamp <"$state_dir/$name"; } 2>/dev/null || continue
        case "$stamp" in ''|0*|*[!0-9]*) continue;; esac
        [ "${#stamp}" -le 10 ] || continue
        [ -n "$now" ] || now=$(uptime_seconds) || return 1
        age=$((now - stamp))
        case "$name" in pcm-stock-focus) limit=120;; *) limit=3;; esac
        [ "$age" -lt 0 ] || [ "$age" -ge "$limit" ] || return 0
    done
    return 1
}

public_music_switch_waits() {
    local slot
    if { read -r slot <"$state_dir/public-slot"; } 2>/dev/null && [ -d "$state_dir/public-$slot.pcm" ]; then return 1; fi
    public_dialog_busy
}

public_prepare_player() {
    public_snapshot || return 1
    public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 1
    [ "${public_automatic:-0}" != 1 ] || ! public_dialog_busy || return 1
    case "$play_status" in
        0|3)
            if [ -z "${refill_receipt:-}" ] && [ -n "${deferred_receipt:-}" ] && [ "${budget_release:-0}" = 0 ]; then
                music_trace replacement-stopped
            fi;;
        1|2)
            # The OEM player may apply a stop even when its reply times out.
            stop_player >/dev/null 2>&1 || :
            stopped_status || return 1
            [ -n "${refill_receipt:-}" ] || music_trace replacement-stopped;;
        *) return 1;;
    esac
}

# If both complete files cannot fit within the download budget, free the
# verified old file and try once more. Wrong tracks and TTS are never stopped.
public_make_room_for_pick() {
    local old_slot
    if [ -n "${refill_receipt:-}" ]; then
        [ -n "${refill_skip:-}" ] && public_refill_can_commit || return 1
    else
        [ -n "${deferred_receipt:-}" ] && public_wait_idle_guard &&
            public_read_receipt && [ "$public_receipt" = "$deferred_receipt" ] || return 1
    fi
    read -r old_slot <"$state_dir/public-slot" || return 1
    case "$old_slot" in a|b) ;; *) return 1;; esac
    public_prepare_player || return 1
    public_player_holds_slot "$old_slot" && return 1
    public_clear_slot "$old_slot" || return 1
    music_trace replacement-budget-release
    public_snapshot && [ "$(public_player_key)" = idle ] && public_guard_replacement
}

# Only the legacy file player needs early release for its download budget.
# A live PCM stream keeps playing until public_start_pcm has a ready candidate.
public_stop_owned_for_new_pick() {
    local old_slot
    [ -n "$deferred_receipt" ] && public_request_current "$public_request" &&
        public_read_receipt && [ "$public_receipt" = "$deferred_receipt" ] &&
        { read -r old_slot <"$state_dir/public-slot"; } 2>/dev/null || return 1
    case "$old_slot" in a|b) ;; *) return 1;; esac
    [ ! -d "$state_dir/public-$old_slot.pcm" ] || return 1
    public_snapshot || return 1
    case "$play_status:$play_type:$play_id" in 1:3:|2:3:) ;; *) return 1;; esac
    public_player_holds_slot "$old_slot" && public_guard_replacement && public_prepare_player || return 1
    public_player_holds_slot "$old_slot" && return 1
    public_clear_slot "$old_slot" && rm -f "$state_dir/skip" "$state_dir/ended" || return 1
    music_trace replacement-early-release
    public_snapshot && [ "$(public_player_key)" = idle ] && public_guard_replacement
}

public_replacement_needs_room() {
    local limit
    [ -n "${refill_skip:-}${deferred_receipt:-}" ] || return 1
    case "$1" in ''|0*|*[!0-9]*) return 1;; esac
    [ "${#1}" -le 6 ] || return 1
    if ! limit=$(public_download_limit); then return 0; fi
    # Use a conservative size estimate for the accepted AAC renditions.
    # If even 64 kbit/s would exceed the budget, avoid failing a full transfer.
    [ "$limit" -lt "$(($1 * 8))" ]
}

public_admit_deferred() {
    [ "${deferred_guard:-0}" = 1 ] || return 0
    if ! public_wait_idle_guard; then
        music_trace guard-refused
        return 1
    fi
    deferred_guard=0
    music_trace guard-ready
}

public_publish_pending() {
    read -r public_submission </proc/sys/kernel/random/uuid || return 1
    [ -n "$public_submission" ] &&
        printf '%s\n' "$public_submission" >"$state_dir/pending-id" &&
        printf '%s\n' "$(( $(uptime_seconds) + 30 ))" >"$state_dir/pending-until" &&
        printf '%s\n' "$1" >"$state_dir/pending-slot"
}

# Compare with the wake that handed off this request before touching stock audio.
public_official_wake_current() {
    local current
    [ -n "$official_play_wake" ] &&
        { IFS= read -r current </tmp/lx06-native-wake; } 2>/dev/null &&
        [ "$current" = "$official_play_wake" ]
}

public_start_pcm() {
    local row="$1" slot="$2" id="$3" duration="$4" binary="$5" hint_cid="${6:-}" directory old_slot result=0 admissible=0
    directory=$(mktemp -d "$state_dir/pcm.XXXXXXXX") || return 1
    flock -u 9
    music_trace pcm-prepare-start
    local refresh_target=
    if [ "${refresh_artist:-0}" = 1 ]; then refresh_target="$directory/replacement"; fi
    public_pcm_prepare_job "$id" "$duration" "$directory" "$binary" "$hint_cid" || result=$?
    [ "$result" != 0 ] || music_trace pcm-prepare-ready
    if ! public_lock_refill; then public_pcm_remove_path "$directory" || :; return 5; fi
    if [ -n "${refill_receipt:-}" ]; then
        public_refill_can_commit && admissible=1
    elif public_request_current "$public_request" && [ ! -e "$state_dir/pending-slot" ]; then
        admissible=1
    fi
    if [ "$admissible" != 1 ] || [ "$result" != 0 ]; then
        if [ "$admissible:$result" = 1:14 ] && [ -n "$refresh_target" ]; then
            IFS= read -r refreshed_row <"$refresh_target" || result=1
            rm -f "$refresh_target"
        fi
        if [ "$admissible:$result" = 1:1 ] && [ -s "$directory/status" ]; then
            local stage= code=
            read -r stage _ _ _ code <"$directory/status" || :
            case "$stage" in error|loading|ready) music_log "音频预检失败 阶段=$stage 状态码=$code";; esac
        fi
        public_pcm_remove_path "$directory" || :
        [ "$admissible" = 1 ] || return 5
        return "$result"
    fi
    if [ ! -s "$directory/audible" ] || ! public_pcm_reader_path "$directory" || [ "$pcm_phase" != ready ]; then
        public_pcm_remove_path "$directory" || :
        return 1
    fi
    old_slot=
    { read -r old_slot <"$state_dir/public-slot"; } 2>/dev/null || :
    case "$old_slot" in a|b|'') ;; *) public_pcm_remove_path "$directory" || :; return 4;; esac
    if [ -n "$old_slot" ] && [ -d "$state_dir/public-$old_slot.pcm" ]; then
        # Never send a stop to the native player while it may be speaking.
        public_clear_slot "$old_slot" || { public_pcm_remove_path "$directory" || :; return 4; }
    elif [ "$music_entry" != official ] || [ -n "${refill_receipt:-}" ]; then
        if ! public_snapshot; then
            public_pcm_remove_path "$directory" || :
            return 4
        fi
        if [ "$play_type" = 3 ] && [ "$play_status" = 1 ] &&
           { ! public_guard_replacement || ! public_prepare_player; }; then
            public_pcm_remove_path "$directory" || :
            return 4
        fi
    fi
    # Non-official requests retain the existing native-player handoff.
    if [ "$music_entry" != official ] && [ -z "${refill_receipt:-}" ]; then
        if _mp_info=$(status) && player_fields "$_mp_info"; then
            case "$play_status" in
                1|2)
                    stop_player >/dev/null 2>&1 || :
                    stopped_status >/dev/null 2>&1 || :
                    ;;
            esac
        fi
    fi
    if ! public_clear_slot "$slot" || ! mv "$directory" "$state_dir/public-$slot.pcm"; then
        public_pcm_remove_path "$directory" || :
        return 4
    fi
    if ! public_publish_pending "$slot"; then
        public_clear_pending || :
        public_clear_slot "$slot" || :
        return 4
    fi
    if [ -n "${refill_skip:-}" ] && [ "${skip_action:-}" != replay ]; then public_announce_skip "$row"; fi
    if { [ "$music_entry" = official ] && [ -z "${refill_receipt:-}" ] &&
         ! public_official_wake_current; } || ! : >"$state_dir/public-$slot.pcm/activate"; then
        public_clear_pending || :
        public_clear_slot "$slot" || :
        return 4
    fi
    music_trace submitted
    [ -z "${refill_receipt:-}" ] || return 2
    flock -u 9
    public_wait_late "$slot" "$row" "$public_submission" 5 && return 0
    public_lock_refill || return 5
    public_pending_matches "$slot" "$public_submission" || return 5
    return 2
}

public_start() {
    local row="$1" slot="$2" reuse="${3:-}" url duration source digest file playback_url request download id attempt binary hint_cid=
    local budget_release="${deferred_released:-0}"
    [ ! -f "$state_dir/pending-slot" ] || return 2
    IFS="$tab" read -r url duration source _ _ _ digest <<EOF
$row
EOF
    case "$source:$url" in
        哔哩哔哩:bilibili:*|抖音:douyin-aac:*) ;;
        *) return 1;;
    esac
    case "$digest" in ''|*[!0-9]*) ;; *) hint_cid=$digest;; esac
    if [ "$source" = 哔哩哔哩 ] && binary=$(public_pcm_binary); then
        public_start_pcm "$row" "$slot" "${url#bilibili:}" "$duration" "$binary" "$hint_cid"
        return "$?"
    fi
    if [ "$source" = 抖音 ] && [ "${url#douyin-aac:}" != "$url" ] && binary=$(public_pcm_binary); then
        public_start_pcm "$row" "$slot" "$url" "$duration" "$binary" ""
        return "$?"
    fi
    [ "$source" = 哔哩哔哩 ] || return 1
    [ "${public_live_lane:-0}" != 1 ] || return 1
    file="$state_dir/public-$slot.m4a"
    playback_url="file://$file"
    if [ "$reuse" = repeat ]; then
        [ -s "$file" ] && [ ! -L "$file" ] && [ -O "$file" ] || return 1
    fi
    if [ -z "$reuse" ]; then
        public_clear_prepared || return 1
        if [ "$budget_release" = 0 ] && public_replacement_needs_room "$duration"; then
            public_make_room_for_pick || return 3
            deferred_guard=0
            budget_release=1
        fi
        for attempt in 1 2; do
            public_stage=$(mktemp "$state_dir/refill.XXXXXXXX") || return 1
            flock -u 9
            download=0
            ( public_network public_download_stage "${url#bilibili:}" "$duration" "$public_stage" ) || download=$?
            if ! public_lock_refill; then public_drop_stage; return 5; fi
            if [ -n "${refill_receipt:-}" ]; then
                public_refill_can_commit || { public_drop_stage; return 5; }
            elif ! public_request_current "$public_request" || [ -e "$state_dir/pending-slot" ]; then
                public_drop_stage; return 5
            fi
            [ "$download" != 0 ] || break
            public_drop_stage
            [ "$download" = 3 ] && [ "$attempt" = 1 ] && [ "$budget_release" = 0 ] &&
                public_make_room_for_pick ||
                return "$download"
            deferred_guard=0
            budget_release=1
        done
        if [ -z "${refill_receipt:-}" ] && [ -n "${deferred_receipt:-}" ]; then
            music_trace replacement-ready
        fi
        public_admit_deferred || { public_drop_stage; return 4; }
        public_clear_slot "$slot" && mv -f "$public_stage" "$file" || { public_drop_stage; return 1; }
        public_stage=
    fi
    . /usr/share/libubox/jshn.sh
    json_init
    json_add_string url "$playback_url"
    json_add_int type 3
    json_add_string media common
    json_add_string src lx06
    request=$(json_dump)
    # A URL submission can wait behind an active stock playlist. Release the
    # old player before opening the next URL.
    public_prepare_player || { music_trace prepare-refused; return 4; }
    # A late ubus reply does not cancel the submitted URL. Keep the file
    # until the stock player either shows this stream or exhausts the check.
    public_publish_pending "$slot" || return 4
    music_trace submitted
    ubus -t 3 call mediaplayer player_play_url "$request" >/dev/null || :
    # The pending ID fences confirmation while control is unlocked.
    [ -z "${refill_receipt:-}" ] || return 2
    flock -u 9
    public_wait_late "$slot" "$row" "$public_submission" 6 && return 0
    public_lock_refill || return 5
    { read -r id <"$state_dir/pending-id"; } 2>/dev/null && [ "$id" = "$public_submission" ] || return 5
    # The caller arranges bounded late confirmation while retaining both files.
    return 2
}

refill_running() {
    services=$(ubus -t 1 call service list '{"name":"lx06-online-music"}') || return 1
    [ "$(get "$services" '@["lx06-online-music"].instances.refill.running')" = true ]
}

note_batch() {
    # A single bounded receipt in RAM, with no track IDs or song titles.
    count=$(printf '%s\n' "$2" | wc -l)
    printf '%s %s\n' "$1" "$count" >"$state_dir/last-batch"
}

start_music_worker() {
    local argument request attempt poll
    . /usr/share/libubox/jshn.sh
    case "$installed_script" in /data/lx06/apps/*.sh) ;; *) return 1;; esac
    json_init
    json_add_string name "$service_name"
    json_add_object instances
    json_add_object refill
    json_add_array command
    for argument in /bin/sh "$installed_script" "$@"; do json_add_string '' "$argument"; done
    json_close_array
    json_close_object
    json_close_object
    request=$(json_dump) || return 1
    music_trace worker-request
    for attempt in 1 2; do
        # procd may accept the service even if ubus loses its reply.
        ubus -t 1 call service set "$request" >/dev/null 2>&1 || :
        for poll in 1 2 3 4 5 6 7 8 9 10 11 12; do
            if refill_running; then music_trace worker-running; return 0; fi
            sleep 0.2
        done
    done
    music_trace worker-launch-timeout
    return 1
}

music_remember_played() {
    { printf '%s\n' "$1"; head -n 11 "$state_dir/recent-music" 2>/dev/null || :; } >"$state_dir/recent-music.new" &&
        mv -f "$state_dir/recent-music.new" "$state_dir/recent-music"
}

# Retain the seven-column ID cache. A preference belongs to a credited
# recording, not the provider URL. The last request id makes retries idempotent.
music_note_skip() (
    local row="$1" ticket="$2" file="$bili_track_cache_dir/music-skips-v1.tsv" tmp
    [ -n "$ticket" ] && [ "$(cat "$state_dir/owner")" = music ] || return 1
    umask 077
    [ -d "$bili_track_cache_dir" ] && [ ! -L "$bili_track_cache_dir" ] || return 1
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 1
    flock -x 6 || return 1
    [ ! -L "$file" ] || return 1
    [ -f "$file" ] || : >"$file" || return 1
    tmp=$(mktemp "$bili_track_cache_dir/.skips.XXXXXX") || return 1
    trap 'rm -f "$tmp"' EXIT
    ROW="$row" TICKET="$ticket" awk -F '\t' '
        function norm(s){gsub(/[[:space:]]|《|》|「|」/,"",s);return tolower(s)}
        BEGIN {
            split(ENVIRON["ROW"],r,"\t")
            if(r[6]!="full" || r[4]=="") {bad=1;exit 1}
            key=norm(r[5]) "\t" norm(r[4])
        }
        NF==4 && $3~/^[0-9]+$/ {
            if(($1 "\t" $2)==key) {
                if ($4==ENVIRON["TICKET"]) {bad=3; exit 3}
                count=$3;next
            }
            n++;rows[n%4095]=$0
        }
        END {
            if(bad) exit bad
            # Keep the newest preferences below the device file-size limit.
            for(i=n;i>0 && i>n-4095;i--){
                bytes+=length(rows[i%4095])+1
                if(bytes>180000)break
            }
            for(i=i+1;i<=n;i++)print rows[i%4095]
            print key "\t" (count+1) "\t" ENVIRON["TICKET"]
        }' "$file" >"$tmp" || { [ "$?" = 3 ] && return 0; return 1; }
    [ -s "$tmp" ] && mv -f "$tmp" "$file"
)

# Weighted sampling without replacement. Exclude current and recent titles
# across providers. In a small library relax the recent window oldest first.
music_local_choices() (
    local row="$1" mode seed b=0 d=0
    local input="$bili_track_cache" category="$2" source="$3"
    if [ "$source" = online ]; then input=-; else [ -s "$input" ] || return 1; fi
    mode=$(music_source_priority_mode)
    if [ "$mode" != douyin_only ] && bili_account_ready && ! bili_in_cooldown; then b=1; fi
    if [ "$mode" != bili_only ] && douyin_account_ready && ! douyin_in_cooldown; then d=1; fi
    seed=$(music_random_seed) || return 1
    ARTIST_ONLY="${artist_only:-}" CATEGORY="$category" SOURCE="$source" CURRENT="$row" MODE="$mode" B="$b" D="$d" SEED="$seed" HISTORY="$state_dir/recent-music" \
    SKIPS="$bili_track_cache_dir/music-skips-v1.tsv" awk -F '\t' '
        function norm(s){gsub(/[[:space:]]|《|》|「|」/,"",s);return tolower(s)}
        BEGIN {
            srand(1+ENVIRON["SEED"])
            split(ENVIRON["CURRENT"],c,"\t")
            current=norm(c[4])
            while((getline line < ENVIRON["SKIPS"])>0) {
                split(line,t,"\t"); dislikes[t[1] "\t" t[2]]=t[3]+0
            }
            close(ENVIRON["SKIPS"])
            while((getline line < ENVIRON["HISTORY"])>0) {
                split(line,t,"\t"); name=norm(t[4])
                played[t[1]]=1
                if(!(name in recent)) recent[name]=++age
            }
            close(ENVIRON["HISTORY"])
        }
        ENVIRON["SOURCE"]=="online" {
            if(NF<6 || $6!="full")next
            url=$1;dur=$2;label=$4;credit=$5;cid=$7
            if(url~/^douyin-aac:[0-9]+$/){provider="douyin-aac";sub(/^douyin-aac:/,"",url)}
            else if(url~/^bilibili:BV[A-Za-z0-9]+$/){provider="bili";sub(/^bilibili:/,"",url);if(cid~/^[0-9]+$/ && cid>0)url=url ":" cid}
            else next
            NF=7;$1=credit;$2=label;$3="cat:" ENVIRON["CATEGORY"];$4=provider;$5=url;$6=dur;$7=1
        }
        NF==7 && ($3=="studio" || $3~/^cat:/) && $6~/^[0-9]+$/ && $6>=45000 && $6<=7200000 {
            if(ENVIRON["CATEGORY"]!="" && $3!=("cat:" ENVIRON["CATEGORY"]))next
            if($2~/讲故事|儿童故事|睡前故事|童话故事|故事会|绘本|有声书|寓言故事|动画片|小猪佩奇|凯叔讲|米小圈|第([0-9]|零|一|二|三|四|五|六|七|八|九|十|百)+(集|期|话)/) next
            if(ENVIRON["ARTIST_ONLY"]!="" && norm($1)!=norm(ENVIRON["ARTIST_ONLY"])) next
            title=norm($2)
            if(title=="" || title==current) next
            cid=""
            if($4=="bili" && ENVIRON["B"]+0 && $5~/^BV[A-Za-z0-9]+(:[0-9]+)?$/) {
                split($5,parts,":"); if(length(parts[1])!=12) next
                url="bilibili:" parts[1];cid=parts[2];src="哔哩哔哩"
            } else if($4=="douyin-aac" && ENVIRON["D"]+0 && $5~/^[0-9]+$/) {
                url="douyin-aac:" $5;src="抖音"
            } else next
            if(url==c[1] || seen[url]++) next
            if(ENVIRON["CATEGORY"]!="" && ENVIRON["SOURCE"]!="all") {
                heard=(url in played || title in recent)
                if((ENVIRON["SOURCE"]=="recent")!=heard)next
            }
            k=norm($1==""?"-":$1) "\t" title
            pref=($4=="bili" ? ENVIRON["MODE"]=="bili_first" : ENVIRON["MODE"]=="douyin_first")
            if(k in ids) {if(!pref)next; i=ids[k]} else i=ids[k]=++n
            row[i]=url "\t" $6 "\t" src "\t" $2 "\t" ($1==""?"-":$1) "\tfull\t" cid
            names[i]=title
            weight[i]=1/((1+dislikes[k])*(1+dislikes[k]))
        }
        END {
            for(round=1;round<=3;round++) {
                sum=0; pick=0
                for(i=1;i<=n;i++) {
                    name=names[i]
                    if(used[name])continue
                    if(name in recent && recent[name]<=int((n+1)/2))continue
                    w=weight[i]
                    if(name in recent)w*=0.08*recent[name]/age
                    sum+=w
                    if(rand()*sum<w) pick=i
                }
                if(!pick) {
                    for(i=1;i<=n;i++) if(!used[names[i]] && (!pick || recent[names[i]]>recent[names[pick]])) pick=i
                }
                if(!pick)break
                print row[pick];used[names[pick]]=1
            }
        }' "$input"
)

public_initial_queue() {
    case "${scope:-}" in theme|artist|random|chart|album)
        media_pool_store "${public_submission:-}" "${2:-}" || :;;
    esac
    printf '%s\n' "$1"
    if [ "${scope:-}" = video ] && [ -n "${2:-}" ]; then printf '%s\n' "$2"; fi
}

# Keep the last 32 starts in a ring for previous/replay. Only replace the
# next ring slot after the player accepts an item from the local catalog.
public_next_index() {
    if [ "$1" = single ]; then printf '%s\n' "$2"; return; fi
    [ "$3" -gt 1 ] || return 1
    printf '%s\n' "$(($2 % $3 + 1))"
}

# Preserve ordering within each class. Move only expired Douyin URLs to
# the end. Bilibili ID resolution does not consume a catalog search.
music_ready_first() {
    local item id later=
    while IFS= read -r item; do
        [ -n "$item" ] || continue
        id=${item%%"$tab"*}
        case "$id" in
            douyin-aac:*)
                if ! check_local_url=1 douyin_lookup_aac_url "${id#douyin-aac:}" >/dev/null 2>&1; then
                    later=${later:+$later$newline}$item
                    continue
                fi;;
        esac
        printf '%s\n' "$item"
    done
    [ -z "$later" ] || printf '%s\n' "$later"
}

music_pool_next() {
    local rows result
    rows=$(media_pool | music_local_choices "$current" "${3:-}" online) || rows=
    [ -n "$rows" ] || return 1
    music_log "歌单命中 范围=${3:-$scope} 优先使用已有音源"
    if music_try_next "$1" "$2" "$rows"; then result=0; else result=$?; fi
    case "$result" in 0|2) theme_online=1;; esac
    return "$result"
}

music_local_next() {
    local rows artist_only= result
    case "$scope" in
        album)
            rows=$(media_pool | awk -F '\t' 'NR==FNR {used[$1]=1; next} !used[$1]++ && $6=="full" {print}' "$state_dir/public-queue" -)
            music_try_next "$1" "$2" "$rows"; return $?;;
        artist|song) artist_only="${artist:-}";;
    esac
    if music_pool_next "$1" "$2"; then return 0; else result=$?; fi
    [ "$result" = 1 ] || return "$result"
    rows=$(music_local_choices "$current") || rows=
    if [ -z "$rows" ] && [ "$scope" = song ]; then
        artist_only=
        rows=$(music_local_choices "$current") || rows=
    fi
    music_try_next "$1" "$2" "$rows"
}

music_theme_next() {
    local rows platform providers mode seed buckets query rc result feed
    local public_background=1 public_catalog_job=1 public_request=
    if music_pool_next "$1" "$2" "$selection"; then return 0; else result=$?; fi
    [ "$result" = 1 ] || return "$result"
    rows=$(music_local_choices "$current" "$selection" fresh) || rows=
    if [ -n "$rows" ]; then
        if music_try_next "$1" "$2" "$rows"; then return 0; else result=$?; fi
        [ "$result" = 1 ] || return "$result"
    fi
    mode=$(music_source_priority_mode)
    case "$mode" in
        douyin_only) providers=douyin;;
        bili_only) providers=bili;;
        douyin_first) providers="douyin bili";;
        *) providers="bili douyin";;
    esac
    buckets=$(music_category_bucket_count "$selection")
    seed=$(music_random_seed) || seed=0
    for platform in $providers; do
        case "$platform" in
            douyin) douyin_account_ready && ! douyin_in_cooldown || continue;;
            bili) bili_account_ready && ! bili_in_cooldown || continue;;
        esac
        # One category request per eligible source, outside the player lock.
        query=$(music_category_query "$selection" "$((seed % buckets))" "$platform")
        flock -u 9
        rc=0
        case "$platform" in
            douyin) feed=$(public_network douyin_search category "$query" "$selection" "-" 1) || rc=$?;;
            bili) feed=$(public_network bili_search page-theme "$query" "$selection" "" 1) || rc=$?;;
        esac
        public_lock_refill && public_playlist_owns "$playlist_gen" && public_refill_can_commit &&
            public_snapshot && public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 5
        [ "$rc" != 5 ] || return 5
        [ "$rc" = 0 ] && [ -n "$feed" ] || continue
        media_pool_store "$playlist_gen" "$feed" || :
        rows=$(printf '%s\n' "$feed" | music_local_choices "$current" "$selection" online) || rows=
        [ -n "$rows" ] || continue
        if music_try_next "$1" "$2" "$rows"; then result=0; else result=$?; fi
        case "$result" in 0|2) theme_online=1;return "$result";; 1) ;; *) return "$result";; esac
    done
    # A small local category may have only recently played tracks left.
    rows=$(music_local_choices "$current" "$selection" recent) || rows=
    if [ -n "$rows" ]; then
        if music_try_next "$1" "$2" "$rows"; then return 0; else result=$?; fi
        [ "$result" = 1 ] || return "$result"
    fi
    music_log "分类续播 分类=$selection 没有其他可播歌曲"
    return 1
}


music_try_next() {
    local slot="$1" current_index="$2" rows="$3" candidate result
    [ -n "$rows" ] || return 1
    case "$scope" in
        theme|artist|random|chart) rows=$(printf '%s\n' "$rows" | music_ready_first) || return 1;;
    esac
    next_index=$(public_next_index ordered "$current_index" 32) || return 1
    while IFS= read -r candidate; do
        [ -n "$candidate" ] || continue
        next_row=$candidate next_original_row=$candidate next_slot=$slot
        if public_start "$candidate" "$slot" ""; then return 0; else result=$?; fi
        [ "$result" = 1 ] || return "$result"
        public_clear_slot "$slot"
    done <<MUSIC_LOCAL_ROWS
$rows
MUSIC_LOCAL_ROWS
    return 1
}

music_commit_choice() {
    local idx="$1" row="$2"
    ROW="$row" awk -v i="$idx" 'NR==i {$0=ENVIRON["ROW"]} {print}
        END {if(NR+1==i)print ENVIRON["ROW"];else if(NR<i)exit 1}' \
        "$state_dir/public-queue" >"$state_dir/public-queue.new" &&
        mv -f "$state_dir/public-queue.new" "$state_dir/public-queue"
}

public_finish_started_track() {
    local first="$1" remaining="$2" slot="$3" first_clean first_cid tracks source title singer quality continuation='已安排续播。'
    IFS="$tab" read -r _ _ _ _ _ _ first_cid <<EOF
$first
EOF
    case "$first_cid" in ''|*[!0-9]*) first_cid=;; esac
    first_clean=$(bili_sanitize_queue_row "$first")
    tracks=$(public_initial_queue "$first_clean" "$remaining") || tracks=$first_clean
    [ -n "$tracks" ] || tracks=$first_clean
    stop_refill
    public_commit_slot "$slot" 1 || return 4
    [ "$scope" = video ] || music_remember_played "$first_clean" || :
    case "$scope" in
        random|chart|theme)
            { printf '%s\n' "$first_clean"; head -n 15 "$state_dir/last-mixed-pick" 2>/dev/null || :; } >"$state_dir/last-mixed-pick.new" &&
                mv -f "$state_dir/last-mixed-pick.new" "$state_dir/last-mixed-pick" || :;;
    esac
    # The request is complete; its still-live caller must not block the worker.
    rm -f "$state_dir/play-request"
    public_begin_queue "$tracks" || return 4
    [ "$scope" = video ] || [ "$from_cache" = 1 ] || bili_cache_save "$first_clean" "$first_cid" || :
    if ! start_music_worker --music-public-refill "$play_duration" "$play_position" "$public_started_at" "$public_submission" \
            "$scope" "${selection:-}" "${artist:-}" "${request_text:-}"; then
        continuation='续播暂未就绪。'
    else
        music_trace queue-published
    fi
    if [ "${LX06_MCP_SESSION:-0}" = 1 ]; then
        /bin/wakeup.sh --lx06-music-start >/dev/null 2>&1 || :
    else
        music_stock_light "$play_position" || :
    fi
    IFS="$tab" read -r _ _ source title singer quality _ <<EOF
$first_clean
EOF
    music_log "已起播 入口=$music_entry 源=$source 歌手=${singer:--} 歌名=$title 歌单曲目=$(printf '%s\n' "$tracks" | wc -l)"
    json_init
    json_add_int code 0
    json_add_int end_dialog 1
    json_add_string quality "$quality"
    if [ "$scope" = video ]; then
        json_add_string message "已播放《$title》。"
    else
        json_add_string message "已从 $source 播放《$title》的整曲。$continuation"
    fi
    json_dump
}

begin_public_playlist() {
    local refreshed_row= refresh_artist=0
    local tracks="$1" first first_clean previous slot result attempts=0 remaining next
    local attempt_limit=3
    case "${from_cache:-0}:$scope" in
        1:theme|1:artist|1:random|1:chart)
            tracks=$(printf '%s\n' "$tracks" | music_ready_first) || return 1;;
    esac
    [ "$scope" != video ] || attempt_limit=20
    previous=$(cat "$state_dir/public-slot" 2>/dev/null || :)
    case "$previous" in a) slot=b;; *) slot=a;; esac
    [ "${#tracks}" -le 8191 ] || return 1
    remaining=$tracks
    while [ -n "$remaining" ] && [ "$attempts" -lt "$attempt_limit" ]; do
        first=${remaining%%"$newline"*}
        next=${remaining#*"$newline"}
        [ "$next" != "$remaining" ] || next=
        [ "$(printf '%s\n' "$first" | cut -f6)" = full ] || { remaining=$next; continue; }
        refreshed_row= refresh_artist=0
        [ "${artist_cache:-0}" != 1 ] || refresh_artist=1
        if public_start "$first" "$slot"; then break; else result=$?; fi
        if [ "$result" = 14 ] && [ -n "$refreshed_row" ]; then
            refresh_artist=0
            first=$refreshed_row
            music_log "旧视频地址已失效，同歌手同曲名完整版重新预检"
            if public_start "$first" "$slot"; then break; else result=$?; fi
        fi
        if [ "$result" = 2 ]; then
            # The old worker must not mistake this slot for its own next track.
            stop_refill
            first_clean=$(bili_sanitize_queue_row "$first")
            if printf '%s\n' "$scope" "${selection:-}" "${artist:-}" "${request_text:-}" "${from_cache:-0}" >"$state_dir/pending-scope" &&
               public_initial_queue "$first_clean" "$next" >"$state_dir/pending-queue"; then
                start_music_worker --music-pending-refill "$slot" "$public_submission" || :
            fi
        fi
        case "$result" in 2|5) ;; *) public_clear_slot "$slot";; esac
        case "$result" in 1|10) ;; *) return "$result";; esac
        attempts=$((attempts + 1))
        remaining=$next
    done
    [ -n "$remaining" ] && [ "$attempts" -lt "$attempt_limit" ] || return 1
    public_finish_started_track "$first" "$next" "$slot"
}

public_write_queue() {
    local rows="$1"
    [ -n "$rows" ] && [ "${#rows}" -le 40000 ] || return 1
    printf '%s\n' "$rows" >"$state_dir/public-queue.new" &&
        mv -f "$state_dir/public-queue.new" "$state_dir/public-queue"
}

public_begin_queue() {
    public_clear_prepared
    rm -f "$state_dir/skip" "$state_dir/visited" "$state_dir/playlist-id" "$state_dir/history" "$state_dir/build-online-round"
    public_queue_owner >"$state_dir/owner" || return 1
    case "${scope:-}" in
        theme|random|chart)
            printf 'shuffle shuffle\n' >"$state_dir/mode.new" && mv -f "$state_dir/mode.new" "$state_dir/mode" || :;;
        video|album)
            printf 'ordered ordered\n' >"$state_dir/mode.new" && mv -f "$state_dir/mode.new" "$state_dir/mode" || :;;
    esac
    public_write_queue "$1" &&
        printf '%s\n' "$public_submission" >"$state_dir/playlist-id" || return 1
    note_batch public "$1"
}

public_playlist_owns() {
    local generation
    [ "$(cat "$state_dir/owner" 2>/dev/null)" = "$(public_queue_owner)" ] &&
        { read -r generation <"$state_dir/playlist-id"; } 2>/dev/null && [ "$generation" = "$1" ]
}

public_search_pick() {
    local attempt result rows
    music_trace catalog-start
    for attempt in 1 2; do
        result=0
        local sp_mode
        sp_mode=$(music_source_priority_mode)
        case "$sp_mode" in
            douyin_only)
                rows=$(public_network douyin_catalog) || result=$?
                if douyin_auth_expired; then return 7; fi;;
            douyin_first)
                if douyin_account_ready && ! douyin_in_cooldown; then
                    rows=$(public_network douyin_catalog) || result=$?
                fi
                if douyin_auth_expired; then return 7; fi
                if [ -z "$rows" ] && bili_account_ready; then
                    result=0
                    case "$scope" in
                        random|chart|theme) rows=$(public_network bili_mixed_catalog) || result=$?;;
                        *) rows=$(public_network bili_catalog) || result=$?;;
                    esac
                fi;;
            bili_only)
                case "$scope" in
                    random|chart|theme) rows=$(public_network bili_mixed_catalog) || result=$?;;
                    *) rows=$(public_network bili_catalog) || result=$?;;
                esac
                if bili_auth_expired; then return 7; fi;;
            *)
                if bili_account_ready; then
                    case "$scope" in
                        random|chart|theme) rows=$(public_network bili_mixed_catalog) || result=$?;;
                        *) rows=$(public_network bili_catalog) || result=$?;;
                    esac
                fi
                if bili_auth_expired; then return 7; fi
                if [ -z "$rows" ] && douyin_account_ready; then
                    result=0
                    rows=$(public_network douyin_catalog) || result=$?
                fi;;
        esac
        if [ "$result" = 0 ] && [ -n "$rows" ]; then
            music_trace catalog-found
            printf '%s\n' "$rows"
            return 0
        fi
        [ "$result" = 2 ] &&
            public_request_current "$public_request" && [ "$attempt" = 1 ] || break
        music_trace catalog-search-retry
        sleep 0.6
    done
    return "$result"
}

bili_note_audio_rate() (
    local bv="$1" duration="$2" rate="$3" tmp file="$state_dir/bili-rates.tsv" now
    bili_id "$bv" || return 0
    case "$rate" in ''|0|*[!0-9]*|????????*) return 0;; esac
    case "$duration" in ''|0|*[!0-9]*|????????*) return 0;; esac
    [ "$rate" -ge 8000 ] && [ "$rate" -le 1536000 ] || return 0
    now=$(uptime_seconds) || return 0
    music_log "哔哩哔哩 首选音轨=$rate bps"
    umask 077
    tmp=$(mktemp "$state_dir/rate.XXXXXXXX") || return 0
    trap 'rm -f "$tmp"' EXIT
    if [ -f "$file" ] && [ ! -L "$file" ]; then
        awk -v key="$bv" -v now="$now" 'NF==4 && $1!=key && $4>now' "$file" | tail -n 127 >"$tmp" || return 0
    fi
    printf '%s\t%s\t%s\t%s\n' "$bv" "$duration" "$rate" "$((now + 3600))" >>"$tmp" &&
        mv -f "$tmp" "$file"
)

public_rank_song_rows() (
    local rows="$1" file="$state_dir/bili-rates.tsv" now
    case "$rows" in bilibili:*"$newline"*) ;; *) printf '%s\n' "$rows"; return;; esac
    if [ ! -s "$file" ] || [ -L "$file" ] || ! now=$(uptime_seconds); then
        printf '%s\n' "$rows"; return
    fi
    # A verified high-rate track takes precedence over unknowns. For other
    # candidates keep the search engine's order unless both rates are known.
    printf '%s\n' "$rows" | awk -F '\t' -v now="$now" '
        FILENAME != "-" { if (NF==4 && $4>now) rates["bilibili:" $1 SUBSEP $2]=$3; next }
        {
            lines[++n]=$0
            key=$1 SUBSEP $2
            if ($6=="full" && key in rates) {
                slot[++count]=n; rate[count]=rates[key]+0; row[count]=$0
                if (rate[count]>=120000) rates_count++
            }
        }
        END {
            for (i=1;i<=count;i++) {
                best=0
                for(j=1;j<=count;j++)
                    if(rate[j]>0 && (!best || rate[j]>rate[best])) best=j
                if(best) {lines[slot[i]]=row[best];rate[best]=0}
            }
            if(count && rates_count>0) {
                # Emit high-rate full tracks first, including when the first row is unknown.
                for(i=1;i<=rates_count;i++) { print lines[slot[i]]; used[slot[i]]=1 }
            }
            for(i=1;i<=n;i++)if(!used[i])print lines[i]
        }' "$file" -
)

public_untried_rows() {
    { printf '%s\n' "$1" | head -n 5; shift; printf '%s\n' "$@"; } |
        awk -F '\t' -v tried="$(printf '%s\n' "$1" | head -n 5 | wc -l)" \
            'NR <= tried { seen[$1] = 1; next } NF && !seen[$1]++ { print; if (++count == 3) exit }'
}

public_defer_pcm_pick() {
    local now request argument
    case "$installed_script" in /data/lx06/apps/*.sh) ;; *) return 1;; esac
    public_request_current "$public_request" && now=$(uptime_seconds) || return 1
    [ "${#1}" -le 8191 ] || return 1
    printf '%s\n' "$public_request" "$((now + 18))" "$scope" "$selection" "${artist:-}" "$request_text" "$1" >"$state_dir/memory-retry.new" &&
        mv -f "$state_dir/memory-retry.new" "$state_dir/memory-retry" || return 1
    . /usr/share/libubox/jshn.sh
    json_init
    json_add_string name lx06-bili-memory-retry
    json_add_object instances
    json_add_object play
    json_add_array command
    for argument in /bin/sh "$installed_script" --music-memory-retry "$public_request"; do
        json_add_string '' "$argument"
    done
    json_close_array
    json_close_object
    json_close_object
    request=$(json_dump) || return 1
    if ! ubus -t 1 call service set "$request" >/dev/null 2>&1; then
        rm -f "$state_dir/memory-retry"
        return 1
    fi
    music_trace pcm-memory-deferred
    printf '%s\n' '{"code":0,"state":"preparing","message":"正在准备这首歌曲。"}'
}

public_begin_pick() {
    local ordered
    case "$scope:$1" in
        artist:*|theme:*|chart:*|random:*)
            ordered=$(printf '%s\n' "$1" | music_local_choices "" "$selection" online | head -n 1)
            if [ -n "$ordered" ]; then
                set -- "$ordered$newline$(printf '%s\n' "$1" | awk -F '\t' -v id="${ordered%%"$tab"*}" '$1!=id')"
            fi;;
    esac
    begin_public_playlist "$1"
}

public_resume_pcm_pick() {
    local ticket="$1" saved until current rows now deferred_guard=1 deferred_receipt=
    public_lock_refill || return 1
    [ -r "$state_dir/memory-retry" ] || return 1
    {
        IFS= read -r saved && IFS= read -r until && IFS= read -r scope &&
            IFS= read -r selection && IFS= read -r artist && IFS= read -r request_text &&
            rows=$(head -c 8192)
    } <"$state_dir/memory-retry" || return 1
    [ "$ticket" = "$saved" ] || return 1
    rm -f "$state_dir/memory-retry"
    { read -r current _ <"$state_dir/play-request"; } 2>/dev/null && [ "$current" = "$ticket" ] || return 0
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(uptime_seconds) && [ "$now" -lt "$until" ] && [ "${#rows}" -le 8191 ] && [ -n "$rows" ] || return 1
    public_request=$ticket
    public_request_save "$until" || return 1
    flock -u 9
    while public_request_current "$public_request"; do
        if public_pcm_memory_available; then
            public_lock_refill && public_request_current "$public_request" || return 0
            [ ! -f "$state_dir/pending-slot" ] || return 0
            public_read_receipt && deferred_receipt=$public_receipt
            music_trace pcm-memory-resumed
            public_begin_pick "$rows"
            return "$?"
        fi
        sleep .25
    done
    music_trace pcm-memory-expired
}

public_prepare_play_context() {
    public_wait_pending 6 || return 4
    public_request_current "$public_request" || return 5
    if public_read_receipt; then deferred_receipt=$public_receipt; fi
    if public_stop_owned_for_new_pick; then
        deferred_released=1
        deferred_guard=0
    fi
    if [ "$deferred_guard" = 1 ] && [ -z "$deferred_receipt" ] &&
       public_snapshot && public_guard_replacement; then
        deferred_guard=0
    fi
    if [ "$deferred_guard" = 1 ]; then music_trace guard-wait; else music_trace guard-ready; fi
    rm -f "$state_dir/skip"
    return 0
}

# Sequential single-shot priority search (anti-risk-control):
#   - Strictly AT MOST 1 HTTP search per platform (Douyin & Bilibili use the exact same unified keyword ending in 完整版).
#   - Numeral variants, multi-'的' / ambiguous 'X的Y' phrases, and ASR aliases are merged into ONE query
#     and parsed in-memory across all alternates on the SAME Page-1 JSON (0 extra HTTP!).
#   - Remaining Page-1 rows are passed directly to public_finish_started_track to build the deduplicated Page-1 playlist.
public_parallel_variant_play() {
    local target_title="$1" variants variant previous slot seen_ids=' '
    local attempts=0 attempt_limit=3 result rows= rc=0
    local speech_alt= src_mode primary_plat= secondary_plat= plat
    local tried_bili='|' tried_dy='|' search_count=0
    local de_conf="${music_de_confident:-}" full_phrase= q_main= q_num_terms= dy_alt_titles= bili_alt_titles= de_tokens=
    variants=$(music_numeral_variants_clean "$target_title")
    [ -n "$variants" ] || variants=$target_title
    # Combine natural numeral variants with spaces into ONE single HTTP query
    # and register alternates for 1-HTTP in-memory multi-title parsing on BOTH platforms!
    while IFS= read -r variant; do
        [ -n "$variant" ] || continue
        if [ "$variant" != "$target_title" ]; then
            if [ "$scope" = song ]; then
                bili_alt_titles="${bili_alt_titles:+$bili_alt_titles$newline}song|${variant}|${artist:-}"
                dy_alt_titles="${dy_alt_titles:+$dy_alt_titles$newline}song|${variant}|${artist:--}"
            else
                bili_alt_titles="${bili_alt_titles:+$bili_alt_titles$newline}search|${variant}|"
                dy_alt_titles="${dy_alt_titles:+$dy_alt_titles$newline}search|${variant}|-"
            fi
        fi
    done <<EOF
$variants
EOF
    q_num_terms=$(music_title_terms "$variants")
    [ -n "$q_num_terms" ] || q_num_terms=$target_title
    if [ "$scope" = song ]; then
        case "${artist:-}:$target_title" in
            周杰伦:风|周杰伦:風|周杰倫:风|周杰倫:風) speech_alt=枫;;
            孙燕姿:意见|孫燕姿:意見|孫燕姿:意见|孙燕姿:意見) speech_alt=遇见;;
            张学友:一路上牛你|張學友:一路上牛你) speech_alt=一路上有你;;
        esac
    fi
    if [ "$scope" = song ] && [ -n "${artist:-}" ] && [ -n "$target_title" ]; then
        full_phrase="${artist}的${target_title}"
    fi
    # Split title tokens for the query. Match both spellings on the same page.
    case "$target_title" in
        *的*)
            de_tokens=$(music_de_to_space "$target_title")
            if [ -n "$de_tokens" ]; then
                bili_alt_titles="${bili_alt_titles:+$bili_alt_titles$newline}${scope}|${de_tokens}|${artist:-}"
                dy_alt_titles="${dy_alt_titles:+$dy_alt_titles$newline}${scope}|${de_tokens}|${artist:--}"
            fi;;
    esac
    if [ "$scope" = song ]; then
        q_main="${artist} ${q_num_terms}"
        if [ -n "$full_phrase" ] && [ "$de_conf" != artist ]; then
            # Keep the uncertain whole-title interpretation as a local alternate.
            de_tokens=$(music_de_to_space "$full_phrase")
            bili_alt_titles="search|${full_phrase}|${newline}search|${de_tokens}|${bili_alt_titles:+$newline$bili_alt_titles}"
            dy_alt_titles="search|${full_phrase}|-${newline}search|${de_tokens}|-${dy_alt_titles:+$newline$dy_alt_titles}"
        fi
        if [ -n "$speech_alt" ]; then
            music_trace catalog-speech-correction
            q_main=$(music_append_unique_tokens "$q_main" "$speech_alt")
            bili_alt_titles="${bili_alt_titles:+$bili_alt_titles$newline}song|${speech_alt}|${artist:-}"
            dy_alt_titles="${dy_alt_titles:+$dy_alt_titles$newline}song|${speech_alt}|${artist:--}"
        fi
        [ -z "${music_album:-}" ] || q_main=$(music_append_unique_tokens "$q_main" "$music_album")
        q_main=$(music_with_full_suffix "$q_main")
    else
        q_main=$q_num_terms
        [ -z "${music_album:-}" ] || q_main=$(music_append_unique_tokens "$q_main" "$music_album")
        q_main=$(music_with_full_suffix "$q_main")
    fi
    previous=$(cat "$state_dir/public-slot" 2>/dev/null || :)
    case "$previous" in a) slot=b;; *) slot=a;; esac
    music_trace catalog-start
    src_mode=$(music_source_priority_mode)
    case "$src_mode" in
        bili_only)
            bili_account_ready && ! bili_in_cooldown && primary_plat=bili;;
        douyin_only)
            douyin_account_ready && ! douyin_in_cooldown && primary_plat=douyin;;
        douyin_first)
            if douyin_account_ready && ! douyin_in_cooldown; then primary_plat=douyin; fi
            if bili_account_ready && ! bili_in_cooldown; then
                if [ -z "$primary_plat" ]; then primary_plat=bili; else secondary_plat=bili; fi
            fi;;
        *)
            if bili_account_ready && ! bili_in_cooldown; then primary_plat=bili; fi
            if douyin_account_ready && ! douyin_in_cooldown; then
                if [ -z "$primary_plat" ]; then primary_plat=douyin; else secondary_plat=douyin; fi
            fi;;
    esac
    if [ -z "$primary_plat" ]; then
        if music_auth_check_prompt >/dev/null; then return 7; fi
        return 1
    fi
    music_log "[提示] 顺序搜索 策略=$src_mode 主源=$primary_plat 备源=${secondary_plat:--} 类别=$scope 歌手=${artist:--} 歌名=$target_title 的判定=${de_conf:-normal} 搜索词=[$q_main]"

    # Helper: try starting full-quality Page-1 candidates (capped at attempt_limit=3 clicks),
    # and pass ALL remaining Page-1 rows into public_finish_started_track to form the deduplicated playlist!
    _try_play_batch() {
        local batch="$1" rem="$1" row next_rem cid_url
        [ -n "$batch" ] || return 10
        music_trace catalog-found
        while [ -n "$rem" ]; do
            row=${rem%%"$newline"*}
            next_rem=${rem#*"$newline"}
            [ "$next_rem" != "$rem" ] || next_rem=
            rem=$next_rem
            [ -n "$row" ] || continue
            [ "$attempts" -lt "$attempt_limit" ] || return 10
            [ "$(printf '%s\n' "$row" | cut -f6)" = full ] || continue
            cid_url=${row%%"$tab"*}
            case "$seen_ids" in *" $cid_url "*) continue;; esac
            seen_ids="$seen_ids$cid_url "
            result=0
            if public_start "$row" "$slot"; then
                public_finish_started_track "$row" "$rem" "$slot"
                return "$?"
            else
                result=$?
            fi
            if [ "$result" = 2 ]; then
                stop_refill
                first_clean=$(bili_sanitize_queue_row "$row")
                if printf '%s\n' "$scope" "${selection:-}" "${artist:-}" "${request_text:-}" "${from_cache:-0}" >"$state_dir/pending-scope" &&
                   public_initial_queue "$first_clean" "$rem" >"$state_dir/pending-queue"; then
                    start_music_worker --music-pending-refill "$slot" "$public_submission" || :
                fi
                return 2
            fi
            case "$result" in 5) ;; *) public_clear_slot "$slot";; esac
            if [ "$result" != 1 ] && [ "$result" != 10 ]; then
                return "$result"
            fi
            attempts=$((attempts + 1))
        done
        return 10
    }

    # Helper: run ONE single deduplicated search on $1 (bili|douyin), release control.lock during I/O, then try playing.
    _run_one_search() {
        local p="$1" smode="$2" q="$3" req_t="$4" req_a="$5" alt_t="${6:-}" out= src=0 prc=10
        [ -n "$q" ] || return 10
        public_request_current "$public_request" || return 5
        local page_extra=
        if [ "$p" = bili ]; then
            ! bili_in_cooldown || return 13
            case "$tried_bili" in *"|$q|"*) return 10;; esac
            tried_bili="${tried_bili}${q}|"
            search_count=$((search_count + 1))
            flock -u 9
            out=$(public_background=1 bili_alt_search_title="$alt_t" bili_search "$smode" "$q" "$req_t" "$req_a") || src=$?
            public_lock_refill && public_request_current "$public_request" || return 5
            if [ "$src" = 12 ]; then return 7; fi
            if [ "$src" = 13 ]; then return 13; fi
        else
            ! douyin_in_cooldown || return 13
            case "$tried_dy" in *"|$q|"*) return 10;; esac
            tried_dy="${tried_dy}${q}|"
            search_count=$((search_count + 1))
            flock -u 9
            out=$(douyin_alt_titles="$dy_alt_titles" douyin_search "$smode" "$q" "$req_t" "${req_a:--}") || src=$?
            public_lock_refill && public_request_current "$public_request" || return 5
            if [ "$src" = 12 ]; then return 7; fi
            if [ "$src" = 13 ]; then return 13; fi
        fi
        if [ -z "$out" ]; then
            music_log "搜索未产生候选 平台=$p 返回码=$src"
            return 10
        fi
        if [ "$p" = bili ]; then
            local ordered
            if ordered=$(public_rank_song_rows "$out") && [ -n "$ordered" ]; then out=$ordered; fi
        fi
        if _try_play_batch "$out"; then return 0; else prc=$?; fi
        return "$prc"
    }

    # Strictly ONE HTTP search per platform (identical unified keyword on Douyin & Bilibili).
    for plat in $primary_plat $secondary_plat; do
        [ -n "$plat" ] || continue
        local pr=10
        if [ "$scope" = song ] && [ -n "$full_phrase" ] && [ "$de_conf" = ambiguous ]; then
            # Ambiguous 'X的Y' (unknown artist): try whole-phrase search parse first, song(artist,title) as 0-HTTP alt!
            local amb_bili_alts="song|${target_title}|${artist:-}${bili_alt_titles:+$newline$bili_alt_titles}"
            local amb_dy_alts="song|${target_title}|${artist:--}${dy_alt_titles:+$newline$dy_alt_titles}"
            local saved_dy_alts=$dy_alt_titles
            dy_alt_titles=$amb_dy_alts
            _run_one_search "$plat" search "$q_main" "$full_phrase" "" "$amb_bili_alts" && return 0 || pr=$?
            dy_alt_titles=$saved_dy_alts
        elif [ "$scope" = song ]; then
            _run_one_search "$plat" song "$q_main" "$target_title" "${artist:-}" "$bili_alt_titles" && return 0 || pr=$?
        else
            _run_one_search "$plat" search "$q_main" "$target_title" "" "$bili_alt_titles" && return 0 || pr=$?
        fi
        case "$pr" in 2|3|4|5) return "$pr";; 7) [ "$plat" != "$primary_plat" ] || [ -n "$secondary_plat" ] || return 7; continue;; 13) continue;; esac
    done

    music_log "搜索结束 总请求数=$search_count 尝试起播=$attempts"
    if music_auth_check_prompt >/dev/null; then return 7; fi
    if [ "$attempts" -gt 0 ]; then return 8; fi
    return 1
}

play_from_sources() {
    local page_tail= page_extra= from_cache=0 rows= cache_rows= failure=0 deferred_guard=1 deferred_receipt= deferred_released=0
    local old_req_pid= cache_title=
    public_clear_idle_scratch
    { read -r _ old_req_pid _ <"$state_dir/play-request"; } 2>/dev/null || old_req_pid=
    public_request_begin || return 4
    public_reclaim_old_tasks "$old_req_pid"
    # Only one PCM lane and one queue exist. Drop the previous generation before
    # releasing control.lock for search, even if the lookup later fails.
    local previous_owner=
    { read -r previous_owner <"$state_dir/owner"; } 2>/dev/null || :
    local auth_failed=0
    music_account_ready || auth_failed=1
    if [ "$auth_failed" = 1 ] || [ "$scope" = video ] || [ "$previous_owner" = video ] || [ "$previous_owner" = story ]; then
        public_retire_player || return 4
        public_teardown_music
        public_request_begin || return 4
    fi
    [ "$auth_failed" = 0 ] || return 7
    if [ "$scope" = video ]; then
        local platforms source
        case "$artist" in
            douyin|bili) platforms=$artist;;
            auto)
                case "$(video_priority)" in
                    douyin_only) platforms=douyin;;
                    bili_only) platforms=bili;;
                    douyin_first) platforms='douyin bili';;
                    *) platforms='bili douyin';;
                esac;;
            *) return 1;;
        esac
        for source in $platforms; do
            public_request_current "$public_request" || return 9
            failure=0; rows=
            if [ "$artist" = auto ] && ! (artist=$source; music_account_ready); then failure=7; continue; fi
            flock -u 9 || return 4
            case "$source" in
                douyin) rows=$(public_network douyin_search video "$selection" "$selection" -) || failure=$?;;
                bili) rows=$(public_network bili_search video "$selection" "$selection" '') || failure=$?;;
            esac
            public_lock_refill && public_request_current "$public_request" || return 9
            case "$failure" in 0) ;; 1|7|8|12|13) continue;; *) return "$failure";; esac
            rows=$(printf '%s\n' "$rows" | video_page_rows) && [ -n "$rows" ] || { failure=1; continue; }
            public_prepare_play_context || { failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"; }
            if public_begin_pick "$rows"; then return 0; else failure=$?; fi
            case "$failure" in 1|7|8|12|13) ;; *) return "$failure";; esac
        done
        return "$failure"
    fi
    music_trace request
    cache_title=${music_title:-${selection:-}}
    if [ "$scope" = song ] && [ -z "${music_title:-}" ]; then cache_title=${selection#*的}; fi
    case "$scope" in
        song|search|artist|album)
            local asr_norm n_scope n_art n_tit n_alb
            if asr_norm=$(bili_parser --asr-normalize "$bili_track_cache" "$scope" "${artist:--}" "${cache_title:--}" "${music_album:--}" 2>/dev/null) && [ -n "$asr_norm" ]; then
                IFS="$tab" read -r n_scope n_art n_tit n_alb <<ASR_EOF
$asr_norm
ASR_EOF
                [ "$n_art" = - ] && n_art=
                [ "$n_tit" = - ] && n_tit=
                [ "$n_alb" = - ] && n_alb=
                music_log "ASR纠偏 原=[$scope/${artist:--}/${cache_title:--}/${music_album:--}] -> 新=[$n_scope/${n_art:--}/${n_tit:--}/${n_alb:--}]"
                scope=$n_scope
                artist=$n_art
                music_album=$n_alb
                if [ "$scope" = song ] && [ -n "$artist" ] && [ -n "$n_tit" ]; then
                    music_title=$n_tit
                    cache_title=$n_tit
                    selection="${artist}的${n_tit}"
                elif [ "$scope" = album ]; then
                    [ -n "$n_alb" ] || music_album=$n_tit
                    cache_title=${music_album:-$n_tit}
                    selection="${artist:+${artist}的}${cache_title}专辑"
                elif [ "$scope" = artist ]; then
                    selection="${artist}的歌"
                    cache_title=$selection
                else
                    music_title=$n_tit
                    cache_title=$n_tit
                    selection=$n_tit
                fi
            fi;;
    esac
    music_log "[提示] 搜歌请求 入口=$music_entry 类别=$scope 歌手=${artist:--} 歌名=${cache_title:-随机播放歌曲} 专辑=${music_album:--}"
    # Step 1: Check persistent TSV ID caches (Bilibili & Douyin) according to priority.
    local cache_mode full_cache_title=
    cache_mode=$(music_source_priority_mode)
    if [ "$scope" = song ] && [ -n "${artist:-}" ] && [ -n "$cache_title" ]; then
        full_cache_title="${artist}的${cache_title}"
    fi
    case "$scope" in
        song|search)
            cache_rows=
            case "$cache_mode" in
                douyin_only)
                    cache_rows=$(douyin_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                    if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                        cache_rows=$(douyin_cache_lookup "" "$full_cache_title") || cache_rows=
                    fi;;
                douyin_first)
                    if douyin_account_ready; then
                        cache_rows=$(douyin_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                        if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                            cache_rows=$(douyin_cache_lookup "" "$full_cache_title") || cache_rows=
                        fi
                    fi
                    if [ -z "$cache_rows" ] && bili_account_ready && { ! douyin_account_ready || douyin_in_cooldown; }; then
                        cache_rows=$(bili_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                        if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                            cache_rows=$(bili_cache_lookup "" "$full_cache_title") || cache_rows=
                        fi
                    fi;;
                bili_only)
                    cache_rows=$(bili_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                    if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                        cache_rows=$(bili_cache_lookup "" "$full_cache_title") || cache_rows=
                    fi;;
                *)
                    if bili_account_ready; then
                        cache_rows=$(bili_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                        if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                            cache_rows=$(bili_cache_lookup "" "$full_cache_title") || cache_rows=
                        fi
                    elif douyin_account_ready; then
                        cache_rows=$(douyin_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                        if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                            cache_rows=$(douyin_cache_lookup "" "$full_cache_title") || cache_rows=
                        fi
                    fi;;
            esac
            if [ -n "$cache_rows" ]; then
                music_log "缓存命中 类型=音乐 阶段=候选 歌手=${artist:--} 歌名=$cache_title 候选=$(printf '%s\n' "$cache_rows" | wc -l)"
                public_prepare_play_context || {
                    failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
                }
                if from_cache=1 begin_public_playlist "$cache_rows"; then return 0; else failure=$?; fi
                case "$failure" in
                    2|4) return 4;;
                    3)
                        if [ "${LX06_MCP_SESSION:-0}" = 1 ] && public_defer_pcm_pick "$cache_rows"; then return 0; fi
                        return 3;;
                    5) return 9;;
                esac
                music_log "缓存回退 类型=音乐 目标=在线搜索 原因=预检未通过 歌手=${artist:--} 歌名=$cache_title"
            else
                music_log "缓存未命中 类型=音乐 歌手=${artist:--} 歌名=$cache_title"
            fi;;
        random)
            if cache_rows=$(music_local_choices "") && [ -n "$cache_rows" ]; then
                music_log "缓存命中 类型=音乐 阶段=候选 模式=随机 候选=$(printf '%s\n' "$cache_rows" | wc -l)"
                public_prepare_play_context || {
                    failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
                }
                if begin_public_playlist "$cache_rows"; then return 0; else failure=$?; fi
                case "$failure" in 7|12|13) return "$failure";; esac
                case "$failure" in
                    2|4) return 4;;
                    3)
                        if [ "${LX06_MCP_SESSION:-0}" = 1 ] && public_defer_pcm_pick "$cache_rows"; then return 0; fi
                        return 3;;
                    5) return 9;;
                esac
                music_log "缓存回退 类型=音乐 目标=在线搜索 原因=预检未通过 模式=随机"
            else
                music_log "缓存未命中 类型=音乐 模式=随机"
            fi;;
        theme)
            # Keep the first pick and every continuation on the same category.
            if cache_rows=$(music_local_choices "" "$selection" fresh) && [ -n "$cache_rows" ]; then
                music_log "缓存命中 类型=音乐 阶段=候选 分类=$selection"
                public_prepare_play_context || { failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"; }
                if from_cache=1 begin_public_playlist "$cache_rows"; then return 0; else failure=$?; fi
                case "$failure" in 1) ;; *) return "$failure";; esac
            fi;;
        artist)
            local art_pmode art_pri_cnt=0 art_cache_tried=0
            art_pmode=$(music_source_priority_mode 2>/dev/null || printf bili_only)
            if [ -n "${artist:-}" ] && cache_rows=$(bili_cache_artist_rows "$artist") && [ -n "$cache_rows" ]; then
                case "$art_pmode" in
                    douyin_first|douyin_only) art_pri_cnt=$(printf '%s\n' "$cache_rows" | grep -c '^douyin-aac:' || true);;
                    *) art_pri_cnt=$(printf '%s\n' "$cache_rows" | grep -c '^bilibili:' || true);;
                esac
            fi
            if [ "$art_pri_cnt" -ge 3 ]; then
                art_cache_tried=1
                music_log "缓存命中 类型=音乐 阶段=候选 歌手=$artist 候选=$(printf '%s\n' "$cache_rows" | wc -l)"
                public_prepare_play_context || {
                    failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
                }
                if artist_cache=1 begin_public_playlist "$cache_rows"; then return 0; else failure=$?; fi
                case "$failure" in
                    7|12|13) return "$failure";;
                    2|4) return 4;;
                    3)
                        if [ "${LX06_MCP_SESSION:-0}" = 1 ] && public_defer_pcm_pick "$cache_rows"; then return 0; fi
                        return 3;;
                    5) return 9;;
                esac
                music_log "缓存回退 类型=音乐 目标=在线搜索 原因=预检未通过 歌手=$artist"
            else
                music_log "缓存未命中 类型=音乐 歌手=$artist 主源候选=$art_pri_cnt"
            fi;;
    esac
    # Step 2: Parallel multi-variant search + pipelined preflight for song/search.
    if [ "$scope" = song ] || [ "$scope" = search ]; then
        public_prepare_play_context || {
            failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
        }
        if public_parallel_variant_play "$cache_title"; then return 0; else failure=$?; fi
        case "$failure" in 2|4) return 4;; 3) return 3;; 5) return 9;; 8) return 8;; esac
        music_log "点歌失败 入口=$music_entry 歌手=${artist:--} 歌名=$cache_title 专辑=${music_album:--} 错误码=$failure"
        return 1
    fi
    # Step 3: Live catalog lookup for artist / album / chart / theme / random fallback.
    failure=0
    flock -u 9
    rows=$(public_search_pick) || failure=$?
    public_lock_refill && public_request_current "$public_request" || return 9
    if [ "$failure" = 5 ]; then return 9; fi
    if [ -z "$rows" ] && [ "$scope" = artist ] && [ -n "${artist:-}" ]; then
        if rows=$(bili_cache_artist_rows "$artist") && [ -n "$rows" ]; then
            failure=0
            music_log "缓存回退 类型=音乐 目标=共享缓存 原因=在线未命中 歌手=$artist 候选=$(printf '%s\n' "$rows" | wc -l)"
        fi
    fi
    if [ "$scope" = theme ] && [ -z "$rows" ] && [ "$failure" != 7 ]; then
        rows=$(music_local_choices "" "$selection" all) || rows=
        if [ -z "$rows" ]; then
            music_log "分类点播 分类=$selection 无可播候选"
            return 1
        fi
        [ -z "$rows" ] || { failure=0; from_cache=1; }
    fi
    case "$failure" in 0) ;; 5) return 9;; *) music_trace catalog-failed; return 5;; esac
    [ -n "$rows" ] || { music_trace catalog-empty; music_log "点歌失败 入口=$music_entry 歌手=${artist:--} 歌名=${cache_title:-随机播放歌曲} 专辑=${music_album:--} 错误码=1"; return 1; }
    music_trace catalog-ready
    public_prepare_play_context || {
        failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
    }
    if public_begin_pick "$rows"; then return 0; else failure=$?; fi
    if [ "$failure" = 1 ]; then
        local fb_mode fb_rows= fb_rc=0
        fb_mode=$(music_source_priority_mode 2>/dev/null || printf bili_first)
        if [ "$fb_mode" = douyin_first ] && [ "${rows#douyin-aac:}" != "$rows" ] && bili_account_ready && ! bili_in_cooldown; then
            flock -u 9
            case "$scope" in
                random|chart|theme) fb_rows=$(public_network bili_mixed_catalog) || fb_rc=$?;;
                *) fb_rows=$(public_network bili_catalog) || fb_rc=$?;;
            esac
            public_lock_refill && public_request_current "$public_request" || return 9
            [ "$fb_rc" != 5 ] || return 9
        elif [ "$fb_mode" = bili_first ] && [ "${rows#bilibili:}" != "$rows" ] && douyin_account_ready && ! douyin_in_cooldown; then
            flock -u 9
            fb_rows=$(public_network douyin_catalog) || fb_rc=$?
            public_lock_refill && public_request_current "$public_request" || return 9
            [ "$fb_rc" != 5 ] || return 9
        fi
        if [ -n "$fb_rows" ]; then
            music_log "主源起播未通过 回退备源 类别=$scope 候选=$(printf '%s\n' "$fb_rows" | wc -l)"
            if public_begin_pick "$fb_rows"; then return 0; else failure=$?; fi
        fi
        if [ "$failure" = 1 ] && [ "$scope" = artist ] && [ -n "${artist:-}" ] && [ "${art_cache_tried:-0}" != 1 ]; then
            if fb_rows=$(bili_cache_artist_rows "$artist") && [ -n "$fb_rows" ]; then
                music_log "缓存回退 类型=音乐 目标=共享缓存 原因=在线候选预检未通过 歌手=$artist 候选=$(printf '%s\n' "$fb_rows" | wc -l)"
                if begin_public_playlist "$fb_rows"; then return 0; else failure=$?; fi
            fi
        fi
    fi
    if [ "$scope" = theme ] && [ "$failure" = 1 ]; then
        fb_rows=$(music_local_choices "" "$selection" recent) || fb_rows=
        if [ -n "$fb_rows" ]; then
            music_log "分类点播 分类=$selection 预检未通过，仅尝试同类缓存"
            if from_cache=1 begin_public_playlist "$fb_rows"; then return 0; else failure=$?; fi
        fi
    fi
    if [ "$failure" = 3 ] && [ "${LX06_MCP_SESSION:-0}" = 1 ] &&
        public_defer_pcm_pick "$rows"; then return 0; fi
    case "$failure" in 2|4) return 4;; 3) return 3;; 5) return 9;; esac
    music_log "点歌失败 入口=$music_entry 歌手=${artist:--} 歌名=${cache_title:-随机播放歌曲} 专辑=${music_album:--} 错误码=8"
    return 8
}

public_track_ended() {
    local duration="$1" position="$2" elapsed="$3" remaining
    [ "$duration" -gt 0 ] && [ "$elapsed" -ge 0 ] && [ "$elapsed" -le 6000 ] || return 1
    [ "$(public_player_key)" = idle ] || return 1
    remaining=$((duration - position))
    [ "$remaining" -ge 0 ] && [ "$remaining" -le "$((elapsed + 1500))" ]
}

# The local M4A decoder can pin position at EOF without changing status.
# Require an unchanged terminal position; ordinary buffering and pauses
# before the end must not advance the queue.
public_pinned_eof() {
    { [ "$1" = 哔哩哔哩 ] || [ "$1" = 抖音 ]; } && [ "$2" -gt 0 ] && [ "$3" -ge "$2" ] &&
        [ "$3" = "$4" ] && [ "$5" -ge 2000 ]
}

public_read_mode() {
    queue_mode=ordered
    queue_resume=ordered
    if [ -f "$state_dir/mode" ]; then
        read -r queue_mode queue_resume <"$state_dir/mode" || :
        case "$queue_mode" in ordered|single|shuffle|page) ;; *) queue_mode=ordered;; esac
        case "$queue_resume" in shuffle|page) ;; *) queue_resume=ordered;; esac
    fi
}

# Exact aliases only. A title that contains one of these words still goes to search.
public_mode_word() {
    if [ "${media_owner:-}" = video ]; then
        case "$1" in
            循环播放|列表循环|整页循环|开启循环播放) printf 'page\n'; return;;
            单条循环|单个循环) printf 'single\n'; return;;
            关闭循环|取消循环|取消循环播放|取消单曲循环) printf 'ordered\n'; return;;
        esac
    fi
    case "$1" in
        single|单曲循环|开启单曲循环|打开单曲循环|这首歌单曲循环) printf '%s\n' single;;
        ordered|顺序播放|按顺序播放|按歌单顺序播放|切换到顺序播放) printf '%s\n' ordered;;
        shuffle|随机播放|打乱播放|打乱歌单|切换到随机播放) printf '%s\n' shuffle;;
        cancel|取消单曲循环|关闭单曲循环|退出单曲循环|不要单曲循环) printf '%s\n' cancel;;
        *) return 1;;
    esac
}

public_set_mode() {
    local target="$1" message
    public_can_set_mode || error '请先播放一首歌，再切换播放方式。'
    public_read_mode
    case "$target" in
        page) queue_mode=page; queue_resume=page; message='已开启搜索结果循环播放。';;
        single) [ "$queue_mode" = single ] || queue_resume=$queue_mode; queue_mode=single; message='已开启单曲循环。'; [ "${media_owner:-}" != video ] || message='已开启单条循环。';;
        ordered) queue_mode=ordered; queue_resume=ordered; message='已切换到顺序播放。';;
        shuffle) queue_mode=shuffle; queue_resume=shuffle; message='已切换到随机播放。';;
        cancel) if [ "${media_owner:-}" = video ]; then
                    queue_mode=ordered; queue_resume=ordered; message='已取消视频循环。'
                else
                    [ "$queue_mode" != single ] || queue_mode=$queue_resume; message='已取消单曲循环。'
                fi;;
        *) return 1;;
    esac
    printf '%s %s\n' "$queue_mode" "$queue_resume" >"$state_dir/mode.new" &&
        mv -f "$state_dir/mode.new" "$state_dir/mode" || error '未能保存播放方式。'
    music_trace mode-applied
    public_clear_prepared
    local _ed=1
    case "$target" in
        single) _ed=$(music_end_dialog_flag end_dialog_single);;
        cancel) _ed=$(music_end_dialog_flag end_dialog_cancel_single);;
    esac
    printf '{"code":0,"end_dialog":%s,"mode":"%s","message":"%s"}\n' "$_ed" "$queue_mode" "$message"
}

public_can_set_mode() {
    local slot
    [ -s "$state_dir/public-queue" ] &&
        { read -r slot <"$state_dir/public-slot"; } 2>/dev/null &&
        public_read_receipt || return 1
    case "$slot" in a|b) ;; *) return 1;; esac
    [ -s "$state_dir/public-$slot.m4a" ] || [ -d "$state_dir/public-$slot.pcm" ]
}

public_clear_prepared() {
    rm -f "$state_dir/prepared" "$state_dir/prepared.new" "$state_dir/prepared.m4a"
}

# Resolve another complete copy before advancing past an unavailable song.
# The caller holds control.lock and still owns the current playlist.
public_start_next() {
    local current_index="$1" size="$2" current_slot="$3" mode="$4" verb="${5:-next}"
    local candidate_slot reuse
    previous_from_history=0
    case "$current_slot" in a) candidate_slot=b;; *) candidate_slot=a;; esac
    case "$verb" in
        next)
            if [ "$scope" = video ] && [ "$mode" != single ]; then
                local attempts=0 rc
                next_index=$current_index
                next_slot=$candidate_slot
                while [ "$attempts" -lt "$size" ]; do
                    next_index=$((next_index + 1))
                    if [ "$next_index" -gt "$size" ]; then
                        [ "$mode" = page ] || return 11
                        next_index=1
                    fi
                    attempts=$((attempts + 1))
                    next_row=$(sed -n "${next_index}p" "$state_dir/public-queue") || return 1
                    next_original_row=$next_row
                    if public_start "$next_row" "$candidate_slot"; then return 0; else rc=$?; fi
                    case "$rc" in 1|10) public_clear_slot "$candidate_slot" || return 4;; *) return "$rc";; esac
                done
                return 11
            fi
            if [ "$mode" != single ]; then
                if [ "$scope" = theme ] && [ -n "$selection" ]; then
                    music_theme_next "$candidate_slot" "$current_index"
                    return $?
                fi
                music_local_next "$candidate_slot" "$current_index"
                return $?
            fi
            next_index=$current_index;;
        replay) next_index=$current_index;;
        previous)
            next_index=$(tail -n 1 "$state_dir/history" 2>/dev/null) || return 1
            case "$next_index" in ""|*[!0-9]*) return 1;; esac
            [ "$next_index" -ge 1 ] && [ "$next_index" -le "$size" ] && [ "$next_index" != "$current_index" ] || return 1
            previous_from_history=1;;
        *) return 1;;
    esac
    reuse=
    if [ "$next_index" = "$current_index" ] && [ ! -d "$state_dir/public-$current_slot.pcm" ] && ! public_pcm_binary >/dev/null; then
        candidate_slot=$current_slot reuse=repeat
    fi
    next_slot=$candidate_slot
    next_row=$(sed -n "${next_index}p" "$state_dir/public-queue") || return 1
    [ -n "$next_row" ] || return 1
    next_original_row=$next_row
    public_start "$next_row" "$candidate_slot" "$reuse"
}

public_announce_skip() {
    [ "${scope:-}" != video ] || return 0
    local title
    [ "${announced_skip:-}" != "$refill_skip" ] || return 0
    IFS="$tab" read -r _ _ _ title _ <<EOF
$1
EOF
    [ -n "$title" ] && [ "${#title}" -le 112 ] || return 0
    announced_skip=$refill_skip
    printf '%s\t%s\n' "$refill_skip" "$title" >"$state_dir/skip-title.new" &&
        mv -f "$state_dir/skip-title.new" "$state_dir/skip-title" || return 0
    music_trace skip-title-ready
    [ "$skip_entry" = official ] || return 0
    if [ -n "${announce_pid:-}" ] && kill -0 "$announce_pid" 2>/dev/null; then return 0; fi
    (
        exec 9>&-
        music_trace skip-speech-start
        /bin/wakeup.sh --lx06-music-announce "播放歌曲$title"
        music_trace skip-speech-end
    ) </dev/null >/dev/null 2>&1 &
    announce_pid=$!
}

public_update_history() {
    local previous="$1" index="$2" pop="$3"
    [ "$previous" != "$index" ] || return 0
    if [ "$pop" = 1 ]; then
        sed '$d' "$state_dir/history" >"$state_dir/history.new" || return 1
    else
        { tail -n 30 "$state_dir/history" 2>/dev/null || :; printf '%s\n' "$previous"; } >"$state_dir/history.new" || return 1
    fi
    mv -f "$state_dir/history.new" "$state_dir/history"
}

# Only stop a still-owned terminal snapshot. After a failed continuation,
# a pause or an unidentifiable player must retain its cache.
public_finish_eof() {
    local slot="$1" reply
    [ "$public_proven_eof" = 1 ] && public_refill_can_commit && public_snapshot || return 1
    public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 1
    if [ "$(public_player_key)" != idle ]; then
        public_refill_can_commit && public_snapshot &&
            public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 1
        if [ "$(public_player_key)" != idle ]; then
            reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] || return 1
        fi
    fi
    public_refill_can_commit || return 1
    public_reclaim_stopped_cache "$slot" || return 1
    [ ! -f "$state_dir/public-slot" ] || return 1
    music_stock_light off || :
}

public_refill() {
    local scope="$5" selection="$6" artist="${7:-}" theme_online=0
    local current index=1 slot next_slot total origin
    local last_duration="$1" last_pos="$2" last_clock="$3" now manual next_index next_row next_original_row result
    local failures=0 unknown_since= advancing=1 transition key current_player_key position stamp busy ended=0
    local terminal_since= terminal_pos= last_busy=0 stream_failed
    local public_guard_key public_guard_position public_guard_stamp public_automatic public_proven_eof
    local refill_receipt="${4:-}" playlist_gen="${4:-}" refill_mode public_receipt skip_id refill_skip light_position same_track
    local counted_skip= next_mode skip_action skip_entry command old_index previous_from_history=0
    local announced_skip= next_tit= next_art=
    local memory_retry_at=0 memory_retry_skip= memory_retry_until=0
    local lamp_state= lamp_update_at=0 next_lamp
    local stock_guard_until=$((last_clock + 12000)) stock_guard_next=0 _sg_info
    total=$(wc -l <"$state_dir/public-queue") || return 1
    [ "$total" -gt 0 ] && [ "$total" -le 100 ] || return 1
    current=$(sed -n '1p' "$state_dir/public-queue") || return 1
    read -r slot <"$state_dir/public-slot" || return 1
    public_refill_still_owns || { music_trace worker-rejected; return 1; }
    renice 10 "$$" >/dev/null 2>&1 || :
    music_trace worker-admitted
    music_ring_start
    while [ -f "$state_dir/public-slot" ]; do
        sleep 0.2
        flock -n 9 || continue
        public_refill_still_owns || return 0
        if [ -d "$state_dir/public-$slot.pcm" ] && now=$(uptime_millis) &&
           [ "$now" -lt "$stock_guard_until" ] && [ "$now" -ge "$stock_guard_next" ]; then
            stock_guard_next=$((now + 1000))
            if _sg_info=$(status) && player_fields "$_sg_info"; then
                case "$play_status:$play_type" in
                    1:3|1:5|2:3|2:5) stop_player >/dev/null 2>&1 || : ;;
                esac
            fi
        fi
        if public_request_current; then
            flock -u 9
            continue
        fi
        if ! public_snapshot; then
            terminal_since= terminal_pos=
            music_stock_light gain-only || :
            flock -u 9
            failures=$((failures + 1))
            # Unknown player state is not permission to unlink its files.
            if [ "$failures" -ge 20 ]; then public_note_exit status-unavailable; return 1; fi
            continue
        fi
        failures=0
        IFS="$tab" read -r _ _ origin _ <<EOF
$current
EOF
        if ! now=$(uptime_millis) || ! public_read_player_key; then
            terminal_since= terminal_pos=
            music_stock_light gain-only || :
            flock -u 9
            # Speech may temporarily obscure player metadata. Persistent
            # unidentifiable playback is never a reason to take over or unlink.
            if [ -n "$now" ]; then
                unknown_since=${unknown_since:-$now}
                if [ "$((now - unknown_since))" -ge 90000 ]; then
                    public_note_exit unidentified-player
                    return 1
                fi
            fi
            continue
        fi
        key=$current_player_key
        unknown_since=
        position=$play_position stamp=$now
        light_position=
        same_track=1
        case "$key" in
            idle) light_position=off;;
            [12]::*)
                if [ "$play_duration" != "$last_duration" ] || [ "$position" -lt "$last_pos" ] ||
                   [ "$((position - last_pos))" -gt "$((now - last_clock + 1500))" ]; then
                    ended=0 advancing=0 terminal_since= terminal_pos=
                    # Stock wake/TTS can reopen the same file and reset the
                    # reported position. Only an exact file match re-anchors it.
                    if public_player_holds_slot "$slot"; then
                        last_duration=$play_duration last_pos=$position last_clock=$now
                        music_trace refill-rebased
                    else
                        same_track=0
                    fi
                fi
                if [ "$same_track" = 1 ]; then
                    light_position=$position
                    if [ "$play_status" = 2 ] || [ "$position" -ge "$play_duration" ]; then light_position=off; fi
                fi;;
        esac
        if [ -n "$light_position" ] && [ ! -e "$state_dir/pending-slot" ] && ! public_request_current; then
            if [ "$light_position" = off ]; then next_lamp=off; else next_lamp=play; fi
        else
            light_position=gain-only next_lamp=gain-only
        fi
        # PCM focus changes are published by the native wake hooks and
        # sampled by the renderer. Avoid spawning the LED status pipeline
        # twice a second during otherwise steady playback.
        if [ ! -d "$state_dir/public-$slot.pcm" ] || [ "$lamp_state" != "$next_lamp" ] ||
           [ "$now" -ge "$lamp_update_at" ]; then
            music_stock_light "$light_position" || :
            lamp_state=$next_lamp lamp_update_at=$((now + 1400))
        fi
        skip_id= skip_action=
        if [ -e "$state_dir/skip" ] && ! public_read_skip; then rm -f "$state_dir/skip"; fi
        flock -u 9
        busy=0
        if public_music_switch_waits; then busy=1; fi
        if [ "$busy" != "$last_busy" ]; then
            if [ "$busy" = 1 ]; then music_trace refill-dialog; else music_trace refill-owned; fi
            last_busy=$busy
        fi
        transition=
        case "$key" in
            idle)
                stream_failed=0
                if public_pcm_state "$slot"; then
                    ended=0
                    case "$pcm_phase" in done|error) public_pcm_note_finish "$slot";; esac
                    [ "$pcm_phase" != done ] || ended=1
                    [ "$pcm_phase" != error ] || stream_failed=1
                elif [ ! -s "$state_dir/public-$slot.m4a" ]; then
                    ended=0 terminal_since= terminal_pos=
                elif { [ -n "$terminal_since" ] && [ "$((now - terminal_since))" -ge 2000 ]; } ||
                     { [ "$advancing" = 1 ] && public_track_ended "$last_duration" "$last_pos" "$((now - last_clock))"; }; then
                    ended=1
                    if flock -n 9; then
                        if public_refill_still_owns && [ ! -f "$state_dir/pending-slot" ] &&
                            (public_snapshot && [ "$(public_player_key)" = idle ]); then
                            printf '%s %s\n' "$refill_receipt" "$now" >"$state_dir/ended"
                        fi
                        flock -u 9
                    fi
                fi
                [ "$busy" = 0 ] || continue
                if [ -n "$skip_id" ]; then
                    transition=next
                elif [ "$ended" = 1 ]; then
                    transition=end
                elif [ "$stream_failed" = 1 ]; then
                    transition=failed
                else
                    flock -n 9 || continue
                    public_refill_still_owns || return 0
                    if [ ! -f "$state_dir/pending-slot" ] && [ ! -e "$state_dir/skip" ] && ! public_request_current; then
                        public_reclaim_stopped_cache "$slot" || :
                    fi
                    flock -u 9
                    if [ ! -f "$state_dir/public-slot" ]; then
                        public_note_exit stopped
                        music_stock_light off || :
                        return 0
                    fi
                    continue
                fi;;
            1::*|2::*)
                if [ "$same_track" = 0 ]; then
                    [ "$busy" = 0 ] || continue
                    public_note_exit track-changed
                    return 0
                fi
                ended=0
                if [ ! -d "$state_dir/public-$slot.pcm" ] && [ "$origin" = 哔哩哔哩 ] && [ "$position" -ge "$play_duration" ] && [ "$advancing" = 1 ]; then
                    if [ "$position" != "$terminal_pos" ]; then terminal_since=$now terminal_pos=$position; fi
                else
                    terminal_since= terminal_pos=
                    [ "$play_status" != 2 ] || advancing=0
                fi
                if [ -n "$skip_id" ]; then
                    transition=next
                elif [ -n "$terminal_since" ] && public_pinned_eof "$origin" "$play_duration" "$position" "$terminal_pos" "$((now - terminal_since))"; then
                    transition=end
                else
                    if [ "$play_status" = 1 ] && [ "$play_position" -gt "$last_pos" ]; then
                        last_pos=$play_position last_clock=$now advancing=1
                    fi
                    continue
                fi;;
            *)
                ended=0 advancing=0 terminal_since= terminal_pos=
                [ "$busy" = 0 ] && flock -n 9 || continue
                public_refill_still_owns || return 0
                if [ ! -e "$state_dir/pending-slot" ] && ! public_request_current && ! public_dialog_busy &&
                   public_reclaim_native_cache; then
                    public_note_exit foreign-track
                    return 0
                fi
                flock -u 9;;
        esac
        flock -n 9 || continue
        public_refill_still_owns || return 0
        [ "$(cat "$state_dir/public-slot" 2>/dev/null)" = "$slot" ] || return 0
        manual=0 public_automatic=1 public_proven_eof=0
        refill_skip=$skip_id command=next
        if [ "$transition" = next ]; then manual=1 public_automatic=0 command=${skip_action:-next}; fi
        if [ "$now" -lt "$memory_retry_at" ] &&
           { [ "$manual" = 0 ] || [ "$memory_retry_skip" = "$refill_skip" ]; }; then
            flock -u 9
            continue
        fi
        case "$transition" in end|failed) public_proven_eof=1;; esac
        if [ -f "$state_dir/pending-slot" ] || public_request_current || public_music_switch_waits || ! public_snapshot ||
           ! public_skip_unchanged || ! public_can_replace "$key" "$position" "$stamp" || ! public_guard_replacement; then
            flock -u 9
            continue
        fi
        public_read_mode
        if [ "$transition" = failed ]; then
            # The current stream has exhausted its resume attempts. Keep
            # the verified playlist moving without retrying bad bytes forever.
            [ "$queue_mode" != single ] || queue_mode=$queue_resume
            music_trace refill-stream-failed
        fi
        refill_mode="$queue_mode:$queue_resume"
        total=$(wc -l <"$state_dir/public-queue") || return 1
        [ "$total" -gt 0 ] && [ "$total" -le 100 ] || return 1
        if [ "$manual" = 1 ]; then
            if [ "$scope" != video ] && [ "$command" = next ] && [ "$counted_skip" != "$refill_skip" ]; then
                if music_note_skip "$current" "$refill_skip"; then
                    counted_skip=$refill_skip
                else
                    music_log "[警告] 跳过次数保存失败"
                fi
            fi
            [ "$queue_mode" != single ] || queue_mode=$queue_resume
        fi
        next_mode=$queue_mode
        old_index=$index
        theme_online=0
        if public_start_next "$index" "$total" "$slot" "$next_mode" "$command"; then
            [ "$manual" != 1 ] || rm -f "$state_dir/skip"
            current=$next_row index=$next_index
        else
            result=$?
            if [ "$result" = 11 ] && [ "$scope" = video ]; then
                public_refill_can_commit && public_playlist_owns "$playlist_gen" || return 0
                public_retire_player || return 1
                public_clear_pending
                public_clear_prepared
                rm -f "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/current" "$state_dir/owner" \
                    "$state_dir/skip" "$state_dir/history" "$state_dir/mode" "$state_dir/playlist-id" "$state_dir/last-batch" "$state_dir/ended"
                public_skip_complete ended
                music_stock_light off || :
                public_note_exit page-finished
                return 0
            fi
            if [ "$result" = 5 ]; then flock -u 9; continue; fi
            if [ "$result" = 2 ]; then
                [ "$manual" != 1 ] || rm -f "$state_dir/skip"
                flock -u 9
                if ! public_complete_pending "$next_slot" "$next_row" "$public_submission"; then
                    public_skip_complete unavailable
                    return 1
                fi
                current=$next_row index=$next_index
            else
                if [ "$result" = 4 ] && public_music_switch_waits; then flock -u 9; continue; fi
                if [ "$result" = 3 ]; then
                    now=$(uptime_millis) || return 1
                    if [ "$manual" = 1 ] && [ "$memory_retry_skip" != "$refill_skip" ]; then
                        memory_retry_skip=$refill_skip
                        memory_retry_until=$((now + 12000))
                    fi
                    if [ "$manual" = 0 ] || [ "$now" -lt "$memory_retry_until" ]; then
                        memory_retry_at=$((now + 3000 - manual * 1000))
                        music_trace refill-memory-retry
                        flock -u 9
                        continue
                    fi
                fi
                if [ "$manual" = 1 ]; then
                    public_note_exit "next-failed-$result"
                    case "$result" in
                        12) public_skip_complete bili-auth;;
                        13) public_skip_complete bili-limit;;
                        *) public_skip_complete unavailable;;
                    esac
                    rm -f "$state_dir/skip"
                    flock -u 9
                    continue
                fi
                public_note_exit "next-failed-$result"
                if public_finish_eof "$slot"; then return 0; fi
                flock -u 9
                sleep 2
                continue
            fi
        fi
        if [ "$scope" != video ] && [ "$command" = next ] && [ "$next_mode" != single ]; then
            music_commit_choice "$next_index" "$next_row" || return 1
            total=$(wc -l <"$state_dir/public-queue")
            printf 'public %s\n' "$total" >"$state_dir/last-batch"
        fi
        public_commit_slot "$next_slot" "$next_index" || return 1
        if [ "$theme_online" = 1 ]; then
            bili_cache_save "$(bili_sanitize_queue_row "$next_row")" "$(printf '%s' "$next_row" | cut -f7)" || :
        fi
        [ "$scope" = video ] || music_remember_played "$next_row" || :
        IFS="$tab" read -r _ _ _ next_tit next_art _ <<EOF
$next_row
EOF
        music_log "队列续播 索引=$index/$total 歌手=${next_art:--} 歌名=${next_tit:--}"
        public_skip_complete played
        public_clear_prepared
        public_update_history "$old_index" "$index" "$previous_from_history" || :
        refill_receipt=$public_submission
        memory_retry_at=0 memory_retry_skip= memory_retry_until=0
        music_trace queue-published
        slot=$next_slot
        last_pos=$play_position last_duration=$play_duration last_clock=$public_started_at advancing=1 ended=0
        terminal_since= terminal_pos=
        music_stock_light "$play_position" || :
        flock -u 9
    done
}

public_recover_playlist() {
    local slot="$1" submission="$2" first first_clean saved_scope= saved_selection= saved_artist= saved_request=
    case "$slot" in a|b) ;; *) return 1;; esac
    public_pending_matches "$slot" "$submission" || return 1
    IFS= read -r first <"$state_dir/pending-queue" || return 1
    local recovered from_cache=0
    recovered=$(cat "$state_dir/pending-queue") || return 1
    public_complete_pending "$slot" "$first" "$submission" || return 1
    if [ -f "$state_dir/pending-scope" ]; then
        { IFS= read -r saved_scope; IFS= read -r saved_selection; IFS= read -r saved_artist; IFS= read -r saved_request; IFS= read -r from_cache; } \
            <"$state_dir/pending-scope" || :
    fi
    first_clean=$(bili_sanitize_queue_row "$first")
    public_commit_slot "$slot" 1 || return 1
    [ "$saved_scope" = video ] || music_remember_played "$first_clean" || :
    scope="$saved_scope" public_begin_queue "$recovered" || return 1
    [ "$saved_scope" = video ] || [ "$from_cache" = 1 ] || scope="$saved_scope" selection="$saved_selection" bili_cache_save "$first_clean" || :
    music_trace queue-published
    music_stock_light "$play_position" || :
    flock -u 9
    public_refill "$play_duration" "$play_position" "$public_started_at" "$submission" \
        "$saved_scope" "$saved_selection" "$saved_artist" "$saved_request"
}

if [ "${1:-}" = --official-music ]; then
    if [ "$#" != 3 ] || [ -z "$2" ] || [ -z "$3" ] || [ "${#3}" -gt 159 ]; then
        printf '%s\n' 'music-worker: invalid official launch arguments' >&2
        exit 2
    fi
    permit=/tmp/lx06-official-music-permit
    authorized=
    for attempt in 1 2 3 4 5 6 7 8 9 10; do
        if [ -f "$permit" ] && [ ! -L "$permit" ] && [ -O "$permit" ]; then
            read -r authorized <"$permit" || :
            [ "$authorized" != "$3" ] || break
        fi
        sleep 0.1
    done
    if [ "$authorized" != "$3" ]; then
        printf '%s\n' 'music-worker: official handoff canceled (no matching permit)' >&2
        exit 0
    fi
    rm -f "$permit"
    printf '%s\n' 'music-worker: official handoff accepted' >&2
    music_entry=official
    { IFS= read -r official_play_wake </tmp/lx06-native-wake; } 2>/dev/null || official_play_wake=
    official_token=$3
    case "$2" in
        next|previous|replay|resume|stop) set -- --music-mcp "$2" '';;
        *) if public_mode_word "$2" >/dev/null; then
               set -- --music-mcp mode "$2"
           else
               set -- --music-mcp play "$2"
           fi;;
    esac
fi

case "${1:-}" in
    --uninstall) [ "$#" -eq 1 ] || exit 2; uninstall_music_bundle; exit $?;;
    --web-action)
        case "${2:-}" in
            load)
                if ! prepare_music_bundle; then
                    printf '%s\n' '{"message":"音乐脚本组件初始化失败，请重新上传脚本。"}'
                    exit 1
                fi
                bili_login_status;;
            save)
                payload=$(head -c 8193)
                [ "${#payload}" -le 8192 ] || exit 1
                if command -v media_form >/dev/null; then
                    payload=$(media_form "$payload" store) || {
                        printf '%s\n' '{"message":"请以抖音、B站、哔哩哔哩或视频开头，末尾填写一次 {搜索内容}，例如抖音搜索{搜索内容}。"}'
                        exit 1
                    }
                fi
                rules=$(get "$payload" '@.values.mcp_channel_words') || rules=
                if ! music_channel_rules_valid "$rules"; then
                    printf '%s\n' '{"message":"请检查 MCP 通道词。最多 32 条，以逗号分隔。正则须以 ^ 开头、以 $ 结尾，并标记歌手、歌名或专辑。"}'
                    exit 1
                fi
                if command -v media_form >/dev/null; then
                    reply=$(printf '%s' "$payload" | /usr/lib/lx06/script-settings save "$installed_script") ||
                        { printf '%s\n' "$reply"; exit 1; }
                    media_form "$reply" display
                else
                    printf '%s' "$payload" | /usr/lib/lx06/script-settings save "$installed_script"
                fi;;
            bilibili-login)
                if ! prepare_music_bundle; then
                    printf '%s\n' '{"message":"音乐脚本组件初始化失败，请重新上传脚本。"}'
                    exit 1
                fi
                if release=$(music_provider_release); then
                    exec sh "$release/login.sh" "$release/qr-png"
                fi
                for helper in /usr/lib/lx06/bilibili-qr "$portable_music_runtime/bilibili-qr" /tmp/lx06-bili-qr-runtime; do
                    [ -d "$helper" ] && [ ! -L "$helper" ] && [ -O "$helper" ] &&
                    [ -f "$helper/login.sh" ] && [ ! -L "$helper/login.sh" ] && [ -O "$helper/login.sh" ] &&
                    [ -x "$helper/qr-png" ] && [ ! -L "$helper/qr-png" ] && [ -O "$helper/qr-png" ] || continue
                    exec sh "$helper/login.sh" "$helper/qr-png"
                done
                printf '%s\n' '{"message":"哔哩哔哩扫码组件未安装。"}'
                exit 1;;
            bilibili-logout)
                bili_logout_action;;
            douyin-check) douyin_check_action;;
            douyin-save-cookie)
                douyin_save_cookie_action;;
            douyin-logout)
                douyin_logout_action;;
            *) exit 2;;
        esac
        exit $?;;
    --music-mcp)
        [ "$#" -eq 3 ] || exit 2
        if [ "$2" = play ] && [ -n "$bundled_music_sha" ]; then
            public_pcm_binary >/dev/null || error '请先升级到带音乐播放器的固件。'
            prepare_music_bundle || error '音乐脚本组件初始化失败，请重新上传脚本。'
        fi;;
    --music-public-refill) [ "$#" -eq 9 ] || exit 2;;
    --music-pending-refill) [ "$#" -eq 3 ] || exit 2;;
    --music-memory-retry) [ "$#" -eq 2 ] || exit 2;;
    *)
        prepare_music_bundle || exit 1
        printf '%s\n' '请打开本脚本的配置页。小智可在「MCP 扩展」中选择本脚本。'
        exit 0;;
esac
umask 077
mkdir "$state_dir" 2>/dev/null || :
if [ ! -d "$state_dir" ] || [ -L "$state_dir" ] || [ ! -O "$state_dir" ]; then
    printf '%s\n' 'music-worker: invalid state directory' >&2
    exit 2
fi
chmod 700 "$state_dir" 2>/dev/null || :
# Keep focus through lookup, playback, refills and track changes. The kernel
# releases this shared lock when the last worker exits, including on SIGKILL.
[ ! -L "$state_dir/aux-focus.lock" ] || exit 2
exec 4>>"$state_dir/aux-focus.lock"
flock -s 4
exec 9>"$state_dir/control.lock"
if [ "$1" = --music-public-refill ]; then
    music_bg_log=1
    music_trace worker-entry
    trap 'case $? in 0) music_trace worker-return ;; *) music_trace worker-error ;; esac; music_refill_cleanup' EXIT
    trap 'music_trace worker-signal; exit 0' TERM INT
    shift
    public_refill "$@"
    exit 0
fi
if [ "$1" = --music-pending-refill ]; then
    music_bg_log=1
    music_trace worker-entry
    trap 'case $? in 0) music_trace worker-return ;; *) music_trace worker-error ;; esac; music_refill_cleanup' EXIT
    trap 'music_trace worker-signal; exit 0' TERM INT
    public_recover_playlist "$2" "$3"
    exit 0
fi
if [ "$1" = --music-memory-retry ]; then
    trap 'public_request_exit' EXIT
    public_resume_pcm_pick "$2"
    exit $?
fi
case "$2" in
stop|next|previous|replay|resume|mode)
    result=0
    public_control_lock || result=$?
    case "$result" in
        2) music_log '[信息] 播放请求已更新，忽略上一轮控制指令。'; exit 0;;
        1) error '播放器仍在切换，未能确认操作，请重试。';;
    esac;;
*) public_lock_refill || error '音箱正在切换歌单，请稍后再试。';;
esac
if [ "$music_entry" = official ]; then
    # A single bounded receipt proves which official dialog reached the
    # shared player. Keep only a digest and the action, never speech or ID.
    official_dialog=${official_token%:*}
    official_dialog=${official_dialog%:*}
    official_dialog=${official_dialog%:*}
    official_digest=$(printf '%s' "$official_dialog" | sha256sum) || official_digest=
    if [ -n "$official_digest" ]; then
        printf '%s %s\n' "${official_digest%% *}" "$2" >"$state_dir/official-receipt.new" &&
            mv -f "$state_dir/official-receipt.new" "$state_dir/official-receipt" || :
    fi
fi
case "$2" in
    resume)
        public_can_set_mode && read -r slot <"$state_dir/public-slot" || error '没有正在播放的哔哩哔哩歌曲。'
        if [ -d "$state_dir/public-$slot.pcm" ]; then
            public_pcm_state "$slot" && [ "$pcm_phase" = live ] || error '当前歌曲没有在播放。'
        else
            info=$(status) && player_fields "$info" && [ "$play_status" = 1 ] || error '当前歌曲没有在播放。'
        fi
        printf '%s\n' '{"code":0,"message":"正在继续播放当前歌曲。"}';;
    next|previous|replay)
        music_trace "$music_entry-next"
        if [ -f "$state_dir/public-slot" ] && [ -s "$state_dir/public-queue" ] &&
           [ ! -e "$state_dir/pending-slot" ] && public_read_receipt && refill_running; then
            read -r skip_request </proc/sys/kernel/random/uuid && skip_now=$(uptime_seconds) || error '无法创建切歌请求。'
            rm -f "$state_dir/play-request"
            printf '%s %s %s %s %s\n' "$public_receipt" "$skip_request" "$((skip_now + 90))" "$2" "$music_entry" >"$state_dir/skip.new" &&
                mv -f "$state_dir/skip.new" "$state_dir/skip" || error '无法通知播放器切歌。'
            music_trace skip
            if [ "$music_entry" = official ]; then
                # The refill worker owns playback and its matching title.
                # Release Keeper so another voice command can arrive at once.
                printf '%s\n' '{"code":0,"message":"已受理切歌。"}'
                exit 0
            fi
            skip_result=0
            public_wait_skip_result "$skip_request" || skip_result=$?
            case "$skip_result" in
                4) exit 0;;
                12) music_auth_error '请到管理页面重新登录哔哩哔哩账号。';;
                13) music_auth_error '哔哩哔哩暂时限制了访问，请稍后重试。';;
                3) printf '%s\n' '{"code":0,"end_dialog":1,"message":"搜索结果已播完。"}'; exit 0;;
                1) error '音箱没有切换到目标曲目，请重试。';;
                2) error '切歌尚未确认，音箱仍在处理。';;
            esac
            case "$2" in
                next) message='已播放下一首。'; _ed=$(music_end_dialog_flag end_dialog_next);;
                previous) message='已播放上一首。'; _ed=$(music_end_dialog_flag end_dialog_previous);;
                replay) message='已重新播放当前曲目。'; _ed=1;;
            esac
            if [ "${media_owner:-}" = video ]; then
                case "$2" in
                    next) message='已播放下一条。';;
                    previous) message='已播放上一条。';;
                    replay) message='已重新播放当前视频。';;
                esac
            fi
            music_log "[成功] $message"
            printf '{"code":0,"end_dialog":%s,"message":"%s"}\n' "$_ed" "$message"
        else
            error '没有正在播放的哔哩哔哩歌单。'
        fi;;
    stop)
        public_stop_media || error '无法确认播放器已停止，请重试。'
        message='音乐已停止。'
        [ "${media_owner:-}" != video ] || message='视频已停止。'
        music_log "[信息] $message"
        _ed=$(music_end_dialog_flag end_dialog_stop)
        printf '{"code":0,"end_dialog":%s,"message":"%s"}\n' "$_ed" "$message";;
    mode|play)
        music_trace "$music_entry-play"
        [ -n "$3" ] && [ "${#3}" -le 256 ] || exit 2
        text=$(printf '%s' "$3" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/[.!?]$//' -e 's/。$//' -e 's/！$//' -e 's/？$//')
        if mode=$(public_mode_word "$text"); then
            if [ "$mode" != shuffle ] || public_can_set_mode; then public_set_mode "$mode"; exit $?; fi
            text='随机播放歌曲'
            printf '%s\n' 'shuffle shuffle' >"$state_dir/mode.new" &&
                mv -f "$state_dir/mode.new" "$state_dir/mode" || error '未能保存播放方式。'
        elif [ "$2" = mode ]; then
            error '不支持的播放方式。'
        fi
        [ -n "$text" ] && music_scope "$text" || error '请说出要播放的歌曲或歌手。'
        [ "$scope" != video ] || [ -n "$selection" ] || error '请说出要搜索的视频关键词。'
        case "$scope:${music_de_confident:-}" in
            search:*|song:ambiguous) music_split_artist_title "$selection" || :;;
        esac
        if [ "$scope" = song ]; then
            case "$music_title" in
                ?*的完整版)
                    music_title=${music_title%的完整版}
                    selection="${artist}的${music_title}";;
            esac
        fi
        if [ "${LX06_MCP_SESSION:-0}" = 1 ]; then
            /bin/wakeup.sh --lx06-music-arm >/dev/null 2>&1 || :
        fi
        trap 'public_request_exit' EXIT
        trap 'exit 0' TERM INT
        if play_from_sources; then exit 0
        else
            failure=$?
            [ "$failure" != 9 ] || exit 0
            if [ "$failure" = 5 ] && ! public_request_current "$public_request"; then exit 0; fi
            if auth_msg=$(music_auth_check_prompt) && [ -n "$auth_msg" ]; then music_auth_error "$auth_msg"; fi
            case "$scope:$failure" in song:1|search:1|song:8|search:8) public_request_current "$public_request" && public_missing_title;; esac
            case "$scope:$failure" in video:1|video:8) error '首页没有找到可播放的视频。';; esac
            case "$failure" in
                4) error '播放器暂未确认起播，请稍后查看播放状态。';;
                3) error '音箱当前可用内存不足，请稍后重试。';;
                7) error '请到管理页面登录对应账号，才可以点播。';;
                8) error '找到了相关曲目，但暂时无法取得可播放的整曲。';;
                9) error '本次点歌已取消或有更新的播放请求。';;
                5) error '部分音源暂时未响应，请稍后再试。';;
                6) error '只找到试听版本，未播放。';;
                1) error '没找到这首歌的完整版。';;
                *) error '没有找到可播放的完整版。';;
            esac
        fi;;
    *) exit 2;;
esac

# LX06-MUSIC-PAYLOAD-BEGIN
# data H4sIAAAAAAAC/+TdcVgc1d3A+7PsAktCDCpWYra6JKibQHRjiGKlupLNCAYNVrREqVkN0Y1FpZHa
# data NaFxE7HFlvcVhVqS0BYrbVExAaV9wWBDK1relraLxb5EyRtei9lNIMmiJKwJJvd3lm9i3tz7PPf+
# data c+8/N33OfubMnJk5M+c355zZpe0D60rXPSBp0Zr7y+8vfewh9f/CP6f8u87pjOo816WZSzIzM0+v
# data m16/eLHzmmuV3an+P/j33cfL719vt6v/n/57anm+YTKZzuTNyqF07tALSmWKDX+MUcqiYjOVXc2Q
# data bV9VNr29bOgtkzqdrFJOJwspTk3vezq5TNPp9HazpHrTl2mOmk56m4l09r+KXaZoio3mTNHtVX82
# data SYqJptZjSg2GrdHz6u1SY5V90iQpJppOHzTurDqWm75MaWo6Wc5KIbmu06lO8nVnbbvjk/KS/6t7
# data qY+fJOkbsv3s+vmWqmg6fX3aZO7DLbffpU523fNs0hXPjqT+6K+XJX3Uvqbz2SsPXi2P5dWlJYtK
# data 1z36Xd+i+9c/4n3wqscfu2qJOusemf4ftO/wI6fbdcaZFp7+TFH3nlXuAkkXmv53fuqs7fN0O55T
# data /sWzyusH6IFzti8953izz9luOic/85zyt5yzPeOc7c+ds33jOfnsc8r/7Jztb5+VP58YPnt74Jz8
# data 787J/+ic/CXnnC90zvb8c+5X8znbbzsn/9E5+fRz6vvwOdt7zskvOac+956TLzyn/FfPyW8553wv
# data nrP9n+fkPz4nv/ic/BvnXP+z52y/6Jz85efkrz8nrx58sPS7j3vV4+Xr15Q9qR58rGztozrz6JpH
# data ylTZd8vXeO9fr+5/4LH15bK2ZF10W9kD67+tfbwsmi1/rFQ9+NDa8sd1plR2f2TtI4+vLY+WKF8f
# data PbIuuXr12vXrH31sdeljMkyueyxaTJ9EDvvYd8vVg3Kyx6PrdDXWlD72+Nrorvc/vlaXWr16TfmT
# data ZWtXP6D3V3K2tY8+oXeVY05Xl3IPrl97f4m6v/yxddG9vevVdx7XlT+9v1T2se+tXR89iqzz3b/6
# data wXWP3l+6bsNafe5HHnti+qzRM0r3sWa1HtrKVz9yv1z6g3Kyx+R0j5atX/do+YNS4v619z+wbvW6
# data knVPPPJYieQfeuSxR9lj9ZnN3z29XR9Pd0DX6qWH1sixdW6xumXZstVLrlqqbsnPy1m2+pqrMtXq
# data vMLbVsu1rX1o3ePla9cX3ras9LFH1xbe/0Dp2ult/5dbpv/F8B/TmaUv/2P+P60x/d+U+HL79Kjx
# data hGm6f9axd9cVT87UvWAlMam3l7Jd/0tet26Wrk8123U/frFYjTVYh/XYgI3YhM3Ygq3Yjh3Yhd3Y
# data g73YhwEcwEEcwmEcwRCOYRgnMIJTqP4yrQWtmIhJmIwpaEM7pqEDM9CJmZiF2ehCN+ZiPhZgIRZh
# data MXqwBL1YimVYjj6sQD9WYhVWYw3WYT02YCM2YTO2YCu2Ywd2YTf2YC/2YQAHcBCHcBhHMIRjGMYJ
# data jOAUqj7aH62YiEmYjCloQzumoQMz0ImZmIXZ6EI35mI+FmAhFmExerAEvViKZViOPqxAP1ZiFVZj
# data DdZhPTZgIzZhM7ZgK7ZjB3ZhN/ZgL/ZhAAdwEIdwGEcwhGMYxghOofor7Y5WTMQkTMYUtKEd09CB
# data GejETMzCbHShG3MxHwuwEIvRgyXoxVIsw3L0YQX6sRKrsBprsA7rsQEbsQmbsQVbsR07sAu7sRf7
# data MIADOIhDOIwjGMIxDOMERnAK1d9ob7RiIiZjCtrQjmnowAx0YiZmYTa60I35WICFWITF6MES9GIp
# data lmE5+rAC/ViJVViNNViH9diAjdiMLdiK7diBXdiNPdiLfRjAARzEIRzGEQzhGIZxAiM4hervtDNa
# data MRGTMAVtaMc0dGAGOjETszAbXejGXMzHAizEIixGD3qxFMuwHH1YgX6sxCqsxhqsw3pswEZswmZs
# data wVZsxw7swm7swT4M4AAO4hAO4wiGcAzDOIERnEIVoJ3RiomYhMmYgja0Yxo6MAMzMQuz0YVuzMV8
# data LMBCLMJi9GAJerEUy7AcfViBfqzEKqzBOqzHBmzEJmzGFmzFduzALuzGHuzDAA7gIA7hMI5gCMcw
# data jBMYwanT7dtP+2IiJmEypqAN7ZiGDnRiJmZhNrrQjbmYjwVYiEXowRL0YimWYTn6sAL9WInVWIN1
# data WI8N2IhN2Iwt2Irt2IHd2IO92IcBHMBBHMJhHMEQjmEYJzCCU6jep33RiomYhMmYgja0Yxo6MAOd
# data mIlZmI0udGMu5mMBFmIxerAEvViKZViOPqxAP1ZiFVZjDdZhPTZgEzZjC7ZiO3ZgF3ZjD/ZiHwZw
# data AAdxCIcxhGMYxgmM4BSqf9DOaMVETMJkTEEb2jENHZiBTszEbHShG3MxHwuwEIuwGD1Ygl4sxTIs
# data Rx9WoB8rsQqrsQbrsB4bsBGbsBlbsR07sAu7sQd7sQ8DOICDOITDOIIhHMMwRnAK1QDtjFZMxCRM
# data xhS0oR3T0IEZ6MRMzMJsdGMu5mMBFmIRFqMHS9CLpViG5ejDCvRjJVZhNdZgHdZjAzZiEzZjC7Zi
# data O3ZgF3ZjD/ZiHwZwAAdxCIdxBEM4hmGcwAhOofqAdkcrJmISJmMK2jENHZiBmZiF2ejCXMzHAizE
# data IixGD3qxFMuwHH1YgX6sxGqswTqsxwZsxCZsxhZsxQ7swm7swV7swwAO4BAO4wiGcAzDOIERnEL1
# data T9oPEzEJkzEFbWjHNHSgEzMxC7PRhW7MxXwswEIsRg+WoBdLsQzLsQL9WIlVWI01WIf12ICN2ITN
# data 2IKt2IFd2I092It9GMBBHMJhHMEQjmEYJzCCU6j+i/bEREzCZExBG9oxDR3oxEzMwmx0oRtzMR8L
# data sAiL0YMl6MVSLMNy9GEF+rEKq7EG67AeG7ARm7AZW7EdO7ALu7EHe7EPAziAgziEIxjCMQzjBEZw
# data CtUg/SxaMRGTMBlT0IZ2TEMHZqATMzELs9GFbszFfCzAQizCYvRgCXqxFMuwHH1YgX6sxGqswTqs
# data xwZsxCZsxhZsxXbswC7sxl7swwAO4CAO4TCOYAjHMIwTGMEpVHtob7RiIiZhMqagDe2Yhg7MQCdm
# data YhZmowvdmIv5WICFWITF6MES9GIplmE5+rAC/ViJVViNNViH9diAjdiEzdiCrdiOHdiF3diDvdiH
# data ARzAQRzCYRzBEI5hGCcwglOoPqT90YqJmITJmII2tGMaOjADnZiJWZiNLnRjLuZjARZiERajB0vQ
# data i6VYhuXowwr0YyVWYTXWYB3WYwM2YhM2Ywu2Yjt2YBd2Yw/2Yh8GcAAHcQiHcQRDOIZhnMAITqH6
# data iPZHKyZiEiZjCtrQjmnowAx0YiZmYTa60I25mI8FWIhFWIweLEEvlmIZlqMPK9CPlViF1ViDdViP
# data DdiITdiMLdiK7diBXdiNPdiLfRjAARzEIRzGEQzhGIZxAiM4hWqI9kcrJmISJmMK2tCOaejADHRi
# data JmZhNrrQjbmYjwVYiEVYjB4sQS+WYhmWow8r0I+VWIXVWIN1WI8N2IhN2Iwt2Irt2IFd2I092It9
# data GMABHMQhHMYRDOEYhnECIziFai/tj1ZMxCRMxhS0oR3T0IEZ6MRMzMJsdKEbczEfC7AQi7AYPViC
# data XizFMixHH1agHyuxCquxBuuwHhuwEZuwGVuwFduxA7uwG3uwF/swgAM4iEM4jCMYwjEM4wRGcArV
# data f9P+aMVETMJkTEEb2jENHZiBTszELMxGF7oxF/OxAAuxCIvRgyXoxVIsw3L0YQX6sRKrsBprsA7r
# data sQEbsQmbsQVbsR07sAu7sQd7sQ8DOICDOITDOIIhHMMwTmAEp1Dto/3RiomYhMmYgja0Yxo6MAOd
# data mIlZmI0udGMu5mMBFmIRFqMHS9CLpViG5ejDCvRjJVZhNdZgHdZjAzZiEzZjC7ZiO3ZgF3ZjD/Zi
# data HwZwAAdxCIdxBEM4hmGcwAhOoRqm/dGKiZiEyZiCNrRjGjowA52YiVmYjS50Yy7mYwEWYhEWowdL
# data 0IulWIbl6MMK9GMlVmE11mAd1mMDNmITNmMLtmI7dmAXdmMP9mIfBnAAB3EIh3EEQziGYZzACE6h
# data +h/aH62YiEmYjCloQzumoQMz0ImZmIXZ6EI35mI+FmAhFmExerAEvViKZViOPqxAP1ZiFVZjDdZh
# data PTZgIzZhM7ZgK7ZjB3ZhN/ZgL/ZhAAdwEIdwGEcwhGMYxgmM4BSqj2l/tGIiJmEypqAN7ZiGDsxA
# data J2ZiFmajC92Yi/lYgIVYhMXowRL0YimWYTn6sAL9WIk1WIf12ICN2ITN2IKt2I4d2IXd2IO92IcB
# data HMBBHMJhHMEQjmEYJzCCU6j+RXujFRMxCZPRjmnowAx0YiZmYTa60I25mI8FWIhFWIweLEEvlmIZ
# data lqMPK9CPlViF1ViDdViPDdiITdiMLdiK7diBXdiNPdiLfRjAARzEIRzGEQzhGIZxAiM4hWqE9kYr
# data JmISJmMK2tCOaejADHRiJmZhNrrQjbmYjwVYiEVYjB4sQS+WYhmWow8r0I+VWIXVWIN1WI8N2IhN
# data 2Iwt2Irt2IFd2I092It9GMABHMQhHMYRDOEYhnECIziF6hPaH62YiEmYjCloQzumoQMz0ImZmIXZ
# data 6EI35mI+FmAhFmExerAEvViKZViOPqxAP1ZiFVZjDdZhPTZgIzZhM7ZgK7ZjB3ZhN/ZgL/ZhAAdw
# data EIdwGEcwhGMYxgmM4BSq/bQ/WjERkzAZU9CGdkxDB2agEzMxC7PRhW7MxwIsxCIsRg+WoBdLsQzL
# data 0YcV6MdKrMJqrME6rMcGbMQmbMYWbMV27MAu7MYe7MU+DOAADuIQDuMIhnAMwxjBKVRB2hutmIhJ
# data mIwpaEM7pqEDM9CJmZiF2ehCN+ZiPhZgIRZhMXqwBL1YimVYjj6sQD9WYhVWYw3WYT02YCM2YTO2
# data YCu2Ywd2YTf2YC/2YQAHcBCHcBhHMIRhnMAITqEK0e5oxURMwmRMQRvaMQ0dmIFOzMQszEYXujEX
# data 87EAC7EIi9GDJejFUixDH1agHyuxCquxBuuwHhuwEZuwGVuwFTuwC7uxB3uxDwM4gIM4hMM4giEc
# data wzBOYASnUB2gvdGKiZiEyZiCNrRjGjowA52YhdnoQjfmYj4WYCEWYTF6sAS9WIplWI4+rEA/VmIV
# data VmMN1mE9NmAjNmEztmArtmMHdmE39mAv9mEAB3AQh3AYQziGYZzACE6hOkh7oxUTMQmTMQVtaMc0
# data dGAGOjETs9GFbszFfCzAQizCYvRgCXqxFMuwHH1YgX6sxCqsxhqsw3pswEZswmZswVZsxw7swm7s
# data wV7swwAO4CAO4TCOYAjHMIwTGMEpVKO0NyZiEiZjCjoxE7MwG4uwGD3ox0qswmZswVZsxwAO4CAO
# data 4TCOYAjHMIwTGMEpVGPEPVoxEZMwGW1oxzR0YAY6MROzMBtd6MZczMcCLMQiLEYPlqAXS7EMy7EC
# data /ViJVViNNViH9diAjdiEzdiCrdiOHdiF3diDvdiHARzAQRzCYRzBEI5hGCcwglOoDtHeaMVETMJk
# data TEEb2jENHZiBTszELMxGF7oxF/OxAAuxCIvRgyXoxVIsw3L0YQX6sRKrsBprsA7rsQEbsQmbsQVb
# data sR07sAu7sQd7sQ8DOICDOITDOIIhHMMwTmAEp1Adpv3RiomYhMmYgja0Yxo6MAOdmIlZmI0udGMu
# data 5mMBFmIRFqMHS9CLpViG5ejDCvRjJVZhNdZgHdZjAzZiEzZjC7ZiO3ZgF3ZjD/ZiHwZwAAdxCIdx
# data BEM4hmGcwAhOoTpC+6MVEzEJkzEFbWjHNHRgBjoxE7MwG13oxlzMxwIsxCIsRg+WoBdLsQzL0YcV
# data 6MdKrMJqrME6rMcGbMQmbMYWbMV27MAu7MYe7MU+DOAADuIQDuMIhnAMwziBEZxCFab90YqJmITJ
# data mII2tGMaOjADnZiJWZiNLnRjLuZjARZiERajB0vQi6VYhuXowwr0YyVWYTXWYB3WYwM2YhM2Ywu2
# data Yjt2YBd2Yw/2Yh8GcAAHcQiHcQRDOIZhnMAITqEap/3RiomYhMmYgja0Yxo6MAOdmIlZmI0udGMu
# data 5mMBFmIRFqMHS9CLpViG5ejDCvRjJVZhNdZgHdZjAzZiEzZjC7ZiO3ZgF3ZjD/ZiHwZwAAdxCIdx
# data BEM4hmGcwAhOofqU9kcrJmISJmMK2tCOaejADHRiJmZhNrrQjbmYjwVYiEVYjB4sQS+WYhmWow8r
# data 0I+VWIXVWIN1WI8N2IhN2Iwt2Irt2IFd2I092It9GMABHMQhHMYRDOEYhnECIziF6jPaH62YiEmY
# data jCloQzumoQMz0ImZmIXZ6EI35mI+FmAhFmExerAEvViKZViOPqxAP1ZiFVZjDdZhPTZgIzZhM7Zg
# data K7ZjB3ZhN/ZgL/ZhAAdwEIdwGEcwhGMYxgmM4BSqCdofrZiISZiMKWhDO6ahAzPQiZmYhdnoQjfm
# data Yj4WYCEWYTF6sAS9WIplWI4+rEA/VmIVVmMN1mE9NmAjNmEztmArtmMHdmE39mAv9mEAB3AQh3AY
# data RzCEYxjGCYzgFKqjtD9aMRGTMBlT0IZ2TEMHZqATMzELs9GFbszFfCzAQizCYvRgCXqxFMuwHH1Y
# data gX6sxCqsxhqsw3pswEZswmZswVZsxw7swm7swV7swwAO4CAO4TCOYAjHMIwTGMEpVMdof7RiIiZh
# data MqagDe2Yhg7MQCdmYhZmowvdmIv5WICFWITF6MES9GIplmE5+rAC/ViJVViNNViH9diAjdiEzdiC
# data rdiOHdiF3diDvdiHARzAQRzCYRzBEI5hGCcwglOoJml/tGIiJmEypqAN7ZiGDsxAJ2ZiFmajC92Y
# data i/lYgIVYhMXowRL0YimWYTn6sAL9WIlVWI01WIf12ICN2ITN2IKt2I4d2IXd2IO92IcBHMBBHMJh
# data HMEQjmEYJzCCU6gitD9aMRGTMBlT0IZ2TEMHZqATMzELs9GFbszFfCzAQizCYvRgCXqxFMuwHH1Y
# data gX6sxCqsxhqsw3pswEZswmZswVZsxw7swm7swV7swwAO4CAO4TCOYAjHMIwTGMEpVJ/T/mjFREzC
# data ZExBG9oxDR2YgU7MxCzMRhe6MRfzsQALsQiL0YMl6MVSLMNy9GEF+rESq7Aaa7AO67EBG7EJm7EF
# data W7EdO7ALu7EHe7EPAziAgziEwziCIRzDME5gBKdQHaf90YqJmITJmII2tGMaOjADnZiJWZiNLnRj
# data LuZjARZiERajB0vQi6VYhuXowwr0YyVWYTXWYB3WYwM2YhM2Ywu2Yjt2YBd2Yw/2Yh8GcAAHcQiH
# data cQRDOIZhnMAITqE6QfujFRMxCZMxBW1oxzR0YAY6MROzMBtd6MZczMcCLMQiLEYPlqAXS7EMy9GH
# data FejHSqzCaqzBOqzHBmzEJmzGFmzFduzALuzGHuzFPgzgAA7iEA7jCIZwDMM4gRGcQjVF+6MVEzEJ
# data kzEFbWjHNHRgBjoxE7MwG13oxlzMxwIsxCIsRg+WoBdLsQzL0YcV6MdKrMJqrME6rMcGbMQmbMYW
# data bMV27MAu7MYe7MU+DOAADuIQDuMIhnAMwziBEZxC9QXtj1ZMxCRMxhS0oR3T0IEZ6MRMzMJsdKEb
# data czEfC7AYPViCXizFMixHH1agHyuxCquxBuuwHhuwEZuwGVuwFduxA7uwG3uwF/swgAM4iEM4jCMY
# data wjEM4wRGcArVSdoZEzEJkzEFbWjHNHRgBjoxEyOniCtlnj4fJmISJmMK2tCOaejADHRiJmZhNrrQ
# data jbmYjwVYiEVYjB4sQS+W4rBc30Wx0g7aeGkH7YXSDtpLpB20l0o7aC+X+69dKPUQv2KWemgtUg+t
# data HKdQGyf10FqlHtoEqYd2htRDO1PqoU2UemhnSbxrz5N4186WeNcmSbxrL5B41yZLvGsvknjXfkXi
# data XSsXUqNNkXjXzpF410r9G7RzJd61Nol37Vcl3rWXSbxr7RLv2lSJd+08iXftfIl3bZrEu/YKiXft
# data lRLvWofEu3aBxLs2XeJdmyHxrl0k8a69SuLGtejAbQlq1Op/O2QZXvSJZfgXn5w3/NywNfz7T1zP
# data xyj13nMfL/hz9ceu8a5PfLd8ETydz5T86eWMs5bTzlq2nbWcfNZy4lnLlrOWp8JfLk+ctTx21vLI
# data WctDZy0PhP93/XrP2tZ91nLHWcutZy03n7XceNZy/VnLNWctV5217D9r2XfWctlZy96zlj3n1LXw
# data nHzuWWVdZy1nnbXsPGvZcday/azllLOWk85atsryogPhlWbHvohz6etHK75lMZ5t3eieZcTWzutf
# data 6d0XsV2UZTzpPjVpPRJnKIcr7N0y62iksNlry0w1YsNPHY81duTEf7QvEsmM3faPohTvqcmUIw9/
# data bDdM176UeWqy4MiR4LLLTOnq08wt+yKDyV6vPtbHh+NrlOPm8H8//cGBGLO5Nn1dXIal1txfus7R
# data abryxn/ti7S7K9yRoNmn0o8FLNtV+meBubIcDuyLNCTrIwwftsoRQgHppMKb/fNl2wbZVplsj9b1
# data jcPKsV7yPvKvHm497j++8uA9l+yLeFnXKGUelDLF5Oslf5/kC8jX6H0mShLMcvZCOfuytn2RrGRz
# data vd625bD50pTdpvlxtSvDyjrr6Po1CbUvH6tbNqN21qe2B63bVk6o7ziNU5M/l2Nm9VvrT01eeqRj
# data XM2uCZy8bdbRzwtP3r5yonv9Fyu+797kvtnY6LZfpu9aYcRis4z3q4FIeapl3B5vGXea/3pAxasF
# data KvzC5lRDH/G+w/HbLUe7y01L4mvrl3/SnxNcGTbNqI1+vhI0pf0maN7+ZnBGqi77u8PWNjXfXDYr
# data mttBLmHrNYZpvrK/dKxu+QUR01y1wBUO+ePTX+pP2P5hnlzF8ifdO71ZskfS4XBbnFx9XeCDPMu8
# data 6SgYlCuq7jdv1UdUsvyD/ke8lq0OyUUOKcdTE0/tdEhUfHhKLz+5c8b2P+XtlRbX20OHNkfj5/f+
# data t+RO3DTx8M647Xe26eMUHzZvW5ziNGLCuSeV46aJb8l+lq33emfWpsix/nxcr7tT1l22rlP2VOFX
# data /bp2rsNPXxZrzEm/6djynTvzpmtXd/iGYpX+1ET2zodt1xvSFi593ubbvu+edfS9jRt3qnnP5zXX
# data v/zaXyLKnjDva557jFm15vBrp/QZ5u38KKKctx770/rE2tqcWdufmpyzs37d14w1qebwtlPWzoT5
# data N3ik7b4pLT5TjnzzO8td4XZ/x7hVrsWyU9rze7K14N9vbRy3zLSnxp+wTm5wvzMny70sYmmQ8sv0
# data /YofT1NFbn0VpsAzUqtnbk03klI3uC+S6wkfih/PVDO3LzReSi1yf3CdrvnPIrZrZ47KkJfuCj/n
# data 37Bio3vDrS9J+VOTHx7SESRnvDPmhHVJ4jbruMn6jsTNxm3vRHypu/YnLHhqImlnfPpNE7/bsTwy
# data 325aEhMxJcYFv53niN6pedHWat6hMm6a+NWOl4ys4NdS9V1tOBQrrbQs0D03UbbX7/DkxdDyH0b3
# data eG7HqclNhwIR1b3BFj8+02SaLzE0OzuSpJLC1tnW3Wr+8zlH+5Wcd8MOfdVZ3ie9ap75nQ5viuff
# data Io40teimiet2ftunSyzZaVqqI6P40GzHTccydhrU7Y1D6dFWnL9zflDXKf9QR/CbEUv21uXx/VnG
# data rOdPTf5xbNZW3Wa5O2aOm2bGH+3+3nXBJUZZMNVwGKX7LY5HAvEOFV68OUb6GEvl4rzpXqd5TPc5
# data U0+bUmdJP5fQ+nYovDI2PLRrIdFTH93+3c1f9m/m8JFo9P32dbvU4+DYMtvqnNU3Hx5Wuxt3zVK3
# data Pxejav9NxmGZo6wSL5Hk+4lSH1fLnExSSNI+ST2SbvqRUj8XvyvpJRmzA1Wy/scyJ5GU+kOlfvUD
# data pZZL2v+MUl8V35F1h2R5/Fml/l28V9IfZfkmSbdLr9x4sTNa5xujdZ65WfrR794QvaurX9f37I2x
# data Rrmnq17X97clunzn6/sipbdkGRXuVP00junWzHtd3zHpTccshs7f/Hq6HMMlvWDulXIXCtINHW02
# data p/qp9Jdj+yKZD6nxU1nyBMzIMja5Y8K+zxOvlXJ3/sOwLTHXWGrTff+MWGrmty326qOGR0OdeUaW
# data 3MW6E+bo8c9/vWP8F7ML9yzwmbfHPq/Sl/TnylN/1+e+XbFbswy1IM9I3J04L2He7GFl/1Nwet8n
# data Tuh9zMbMPQt9H7YF5Nhx8xyGJdw71dhWvSvTOH9YzbPU5xl/PRB7jfR5o7q99rYs8MVtO78tVnqv
# data /f1q4Z/6dZy4Pr35Quu125e/1q97oJvDr1Xq6P9Ty76IJ27ggEr1yf3cMfqn2RJjp+PjOdO8QHCx
# data 1y6jWtWoo9PjzZMaLTqhHP/s1z3uP4L7Io6vTEeXb9QSHdP6tkhbyLhmeaJl3YWd+yKJ1250X/hq
# data 3Av7ItYr7Klx9frpPT6qrlbhCzbLqMnoeo/UW4Vnbc4y5r7mmTfHMEu/NH5CXaXC8VJq4KLp1jai
# data pWI2O6WGxzY2zlsltfnvE3oMnPLLmHnR9MiVGS016bcbL7/WKMeaIcf6ywk9/jwRqJc+TqXrsbHq
# data Ile09NdG9RO/LiCj2MOvHrNcGF8rLVq00LCO26x6HHMZuoxy3BWYkaqXfzR6elTRuUpyOdExRfa3
# data nR5TdsmYsqdfH3FfxH7Rk+5/RBJrcmWPkYNZMpImX5QbPft/H1SO9/rl3vxk5UTN45ZtntTP3eYT
# data MVvlzqQtM+SzcoNb7/XAaPz2iLsxNcdIGPeoe6U9imRNjmFPTTjqL9su+YJRy3bTEkvtm0f9j/2s
# data X8dfSfQuP63vTPL0Xf61nO37AXP99bK18aBc91VPRmcU03e3XraWBxYbRbL1hYOOZckywqv58bUq
# data o/SsuUSllHookGrMkFF908F9kZLk+O3K8aQ7rl7PCOQulsTXnppcL6W8/U3HMu/U85Y1AX3M0ME4
# data x3179CwiLqvIrY91n5S6S67ekbnRbT6WvOA2Y51XLbhB1tiaZhnH3Xcbl/+P3CuLz/3Z/n2RJPGI
# data mCieFK3icdEiJkgkKjE2qHv+r0d7/rk788/0/EuCn698yr05GJHPTcHI7ZvcPwpOyucPg5P5Fe6f
# data Bo/JZ12wyLAulf5YavVW/2d5cdG5TvHBpmPta9S8S8pMci8Oszbm4JboaP61p/VWfY0qnPn06etV
# data 4aue/uRW3TPYllhrN7jN21dObPmOtf6vEXmJmayQIxauKZ53h9F0dK3nnYi8+Ez6ZZ1lSUN0nZN1
# data Txz8IM8aPdsfD7y6Ynbt+yv+Gklr3Oj+a8TZeH6tPvtbm/8mo2jsseTL9X1zhX+6ZZahj32pTy1y
# data hXdv6V3ZbDzltmyvl7H6BZl/Jj+trpReYE7EbR1PtFpH/2S21q+S2Pn4gH5idm8xXbdy+Wf9idJr
# data 3Bweelpd5Qq/vEUf6ZktCdtNMga/s2V6ThFz0Oxwfbphi7nenqpz8Ybev32LeXt9juvT1i1Nx+ru
# data VKnF85qOrvLM8chM6uAG24W+rxima+zpxwP6/vxcyp66ZPXV6tOtW1a8/jVjjsR6xRYdtTUHmo5N
# data 3Blxq3nWo595P7yrKGLZqK52hW98WuaqW366MuLWV7RNrqj4actWNX/Nq7o3XPG5rsHjW67/14sR
# data j/OGtrhxj0nH3BMHdH84R0bauKM1T1i2/yzncP8Pb1eXy124eJM78dq40XfNRYa+B55oSYuUfDvn
# data s/6n8oqi0R53YJPMOqy135fPxCUJtdcMN47OtL5ns46fWnJf+hWD7/jmv6lnRWr+HKNYZgpyf9be
# data ImP1qckXD+QYq6Kji0OuyHKBmh8TsTqt281HP1tzZ8TyY90fnddv2brM+Npl+goORlo71+ZNP4l/
# data DinHn/t7998s+8+Up+mCAzPlGftX/323LjM8qVmX6T606ECvMRixJL3SeadRZVi21Sy/ul/PxhO2
# data Ow3zaG/MHXJNx0LeNj0z0j1//fLx/r8FndKvWa0ylssZ9vWvIJoPhi6WOpvfvOGyW271pJqjfbTj
# data gJ6bnndgsZFj03fyjdCm/bURjz2nzSz31hmt13shXa+PAvoc5qM1j+8Kpht7g+HBU6e2yvj+pKTb
# data JT36RIx6VsbzayRduUWpqyUdelqpP0l6SdJV/65Uvozv6yR9+keLypbtR/1K/VBcJ2mZpDYpl9ao
# data lP3xGBX6g0V98pRSeyV9IOmvkt6V9LakX0jaKqlW0r9J+qGkzZLe08fZrFRipVIlzUoVStr/nRj1
# data y26LekNM8cSo93dbosdoKYtRB3+tVPXqGLVJlstlebRC5i6blPqxKM+CRIJ1+zuXzKx9xzarduZ2
# data 0w33yRtev3+W9InloWWX/jz9vBr16X/6o8/B5cXzFhj6SVix46seiY+HZCwNzdxmjb5DXBKSucyP
# data Z26bjvlZW3XMZxk/Kzxv+z22U5MzQhL99/5MRlH/j1/RT8i9Eff3Jfq3Lr+yfzr2pa3Dfz0Va/g6
# data k2qShhfIO9LJyakjyvGx9KGF6enGBrcndU3zqcmcUMnlpvlJtfsirh/L038s2aFjZ48cOfPHzxoR
# data 96JhPTI+3rbAcMkRXjiS23Zz9Fj/PGKXMsnpy+RIe4IJ46YE69Ea39syL9VxdHLyPTnXnv7spZfL
# data /h7nEok2jylL9ntL1n8WOF1e1/iw1CiwTUfo5+6E8cSEhNFec5Y8eScnm6Ts3gBxekGNxOl5Ooa3
# data mtNnbq/f7fi6Ob1+d/LXT07mHnF0rjL00XOOqM7YpbO3v5bzlQ/1PZ7r29W25rV9kfKFntQlzRvc
# data X5EyvUduMK4xGlN1j3Vy8o9HkrYn1s7+yflbZ9WfnLzkyOpPlhj7g9Z669KTkyVH9NzsvtdNl3s+
# data +Wm097DWx8t1nJy8W7aYwndu1nWLP1rzvVWfPLFL7sYl+qk5Ke/2p0cGGYMWWrdvkPG5SM5cfUSP
# data FBnD0/1o1mZ11YiMnyNPzhrvS3jKbbtJ5vJz75e7OvhkrpQuPuKXPrrmuheGTZff/Inp8gNBvfZ9
# data ebc82K8W/alf97w9gava9PigxxZXuEFG9MY503X4/eHY6Dg0Z/PpccgVvnDzl+PQLJk9+ebovuzk
# data 5KNHpvtp8+ai5a5PlZSyXDgdm0me30iv9lXPycnsI9M9m/o07Jc7Z+g+TMfBe4f1+X02c8RaYDaS
# data IqZ0+8LjgUULIwG1UIU/lBolb5Xx7psySi+wXfe53ImEo5+t2+DWrWU5sor+zhXeKiUn6iVVfe6O
# data uHV/7ApnbdGxLGd7QEfzgydfHLYaM58/ORk47F8ev6d5VKmZW3Ol/rn624SAvntqwSG5N09NXL9T
# data 352nJsp2Khn1r9k53dbth82Op46l71RX3TSxo+X0fbtporllyQ795i6llp+ctB92dur++eSk7bBu
# data 5W9LzTyOJYaOHnO9J/XkZPPhdImg5KAptTd4fbTk7Yd1pPxOZszZjht4tk7KW/d0DOpzXLNziTyn
# data dockrx4LdEw45F1Bj/wnJzcdXvPaNcbfg9PP2vXRZ23okH7W9NHth/WzNnalftb6gzPGTTP0s1M1
# data Mv0kJkXPfc9OeYqiJTw6sqXFCnXLXKifgH2RjoslfVPPxb4v90sdlhJrFhq6Rz856Tp8g7HQmI7Q
# data rx3WETodMX9pk/HrLj1ayyj09QWe6a17D5hNC6U1fvFFrhzXe2V69J5scOu7Nb1v3bLpCHts8/T+
# data DWf2v+TwjHrZ/wLZJ/zslN4/Q/afUd8Y3X/qkN5fZngXT0dw8SGXng+Tu/uQjubnzorgZ6NxKhFz
# data tz7HrKM9nu+758hZ9h9aYOhryT6kY/qJzUWGKdx6XO9dpp+FkjRfZpu5foGUyDhk0d9Wpck8+Al1
# data hXz+QNKLT7m/Lv3e5xKDb0oMLpXnpOlBST/Y5I47lnxFxL3U+EDe5fR3FSnRb9lWbP5AZmU3GwVy
# data xJjoOXM2m7fqnDuau0G2J9ZYl+o9DkhfV3yt9HUJ0qNdpGcO1tp6Qx/FKfsMRpQ6OemI7uXYHO0j
# data pS99RXpI/Q2KulxlrAw3xCwwUnbPN1wRS7F1t3l+Qq08v4f021SzkfPp7CflmHIPlbxbzaq1bF8m
# data s6FEuYKJpbPGS2dsdFtqv+f9jzZ9vuWb/xlRfstWHWn6/V+Fv7H5jmjchaK5pZsnvdZr1dWjUuOu
# data pdPf5h3boI9g3b5aRiJTOO74YGdGm3X73FdSpK/+21hjZ8K2+cb1ch/M4dePx12auPf25f5PMzer
# data y9sM/c5s2XaDRJnNeXLSesi6XfecVrn66RnIgL7COy+MWDJ0r9Hg13NL3SO410qkljSmWm7Y5LbL
# data M7fxdV2/BYZd6pkfrecP/POjvbl+TobG5C3j/pfOzLvNm83bXjoTL6f89xovHau7OcGnvzc84Z8h
# data 71Ihi3re547benLyxrGTkwve3hp9/m42dE9rG8tty4s+YZ4x/fx1p62Qp2vlftPShKM1T77+iX57
# data mo5N65gp+hb/0o7T0XnTxPYdOvob5i2PWBJ1/J+c3DY2HftFcn9mnNBzymd3yMiUlh599ja4vy+z
# data ulh5Zzs5OTya0mm6NvZozXe79pdLHfS1/XM0t037jTHztgUpDrn/N04px2hglREr732WsLwZOEYC
# data 8sYlvV7FTrlLXavkKizh/5D1n/Vblzbtl3FdrZI1OyL63IEdoWDi1vjo+ZpHvW/KuDajQI469/Os
# data XRVtN+jZ61bdR28bjbRpvzI299XrU3S7x0y1ts03ErbdEb2Sjs/Nl86snbV3xfKkDw/qN5uCO43G
# data 6HcjJyeTx/ZGMmrU5adHyd/t/7xfl7jD0FtL5d15PGBaeiQ4HTf6aM9/3jqurIl7e5cnfjh4q7r8
# data D9HI0T3qdOQcHLVe+7P9U9GjXB89yq1ylAk5yqfBpyYGdny5/sbo9x1/2WFa2rv/vVs3yPvgezJT
# data P7n/3bwn3THBd6Pz6ZOTC0eLdn1wIMaUOM8czphqPe6ffCrh5OSPd/8++s2X9Fi6JVKbJb7X//4t
# data 1iWN6taeCPwHeeuoPzrSrt5iunJjjemK9z+OzXCF79rSGv127eRk5OD09twtEp0Pxmb8WsaElWFT
# data jJw3fuWxU9+5xLPi1cTdGevcRkz4U2nTGydmtOg7XjzaelStvvGYucW263p9HwrVlfI0rLNl6ui/
# data dHS+78I3Z6Tq5dtHY41Am5o/+2pz2cyh+b4VbSsnetcr2RZzIv6FmPDoVG/b2rZS2yfBNa8m6bXh
# data 38t5BvpPTn6wa/bVob26Rpd438pRey/zPL1CzuGO3fZBUcqw6bp/BTvGC2ZfFpg+zyWjZdHvNDau
# data 0Mc3ybqN7pgT1mtiwm9NWTt1Ky/06m9GdNkd8q483K/H9hsnfvmaQ+7gq/p7Bcemie2vla7YLHua
# data a7cZH0Y8588Yn6tiwpu/UJ3yZI2bLDOO9m5wL7+1P2ZR6t41tynpnatfajS+75Zzbpy79Lj7g8jy
# data 8x1yDd4vijpnnrA06rr8anyuaY3NIn3hpoOW7TaZg5rMsUd7v/uH5Y7+wmht78xNlXP6pD3CB/X1
# data zvVaavV3GJbtcbW3SWQk6F8sEvZGEv23GfnLVbjZn7RIhX/ll3FljVX6PP3t9pzLnh1+yWgK1htd
# data wbif7A+mfStGDXRZ1G6Z+/9hg1Ltj8h7geTbNyqVKct/fVLeGWRbtrwfOL8foy6R5JB8lZS9554Y
# data tcyn1Iy3LOqolHvue0qtlZQk228Qc2XbgSeUeln8T/FxSUskfS7biqT82+KP/sOiPpR135HlF70x
# data apXoFu2yrk3SzyT9uFyp8yX9So7TK7ZKWvy4UmvWK3WhpJdl+WeSfirpLSnfKqmF/X8sqV3/35tf
# data b1Z1kkokFUv6YKFSl4pxkvT3h3Hbty9/4EOXMeN5S/ipyIytpqO939HP9vQsv9f30nKZRe+M3z6/
# data U4/w+ptuz85fy3tNza3P50lbuOS58M71xpwwz5mOW5kZHmyWeYQue+PEfa/q5Ut96qrb+i3bf5Fz
# data 695MQ8eCnhd+bVh/g9K73iWRPmOxPv9Ncn7l+EO/1EbmSTHh3cefdr+6fPSjjv5d4+bZvx1KiJaX
# data nlbqfbp+MSdind/S/fwBU1C384fGJ9FZ1jclDu59euaJGalx9dYXLOHzI9Zt0T7r2h05cR+at++N
# data JDXOPBG3JK52LNjXqb/9lfhpLTSaj2XenTAcv32u7x+7jEhaoylTH23m0d6Ndy3/bCitc+Nrv8rJ
# data Hrr84Cfl31ihy668NdUwfd18ImHByoNz7BLDB+6OpEbjOv92uXbXJnnKZkz8anTGjLhRy8xVUtMZ
# data B15uVqkx4a3HdSmL3O8iY7Eu9an0kaE1wVXGy80x4ZuP6zuRnTdzvEvpnqhd3u1/198RXBaxrDBl
# data dgUtGV8NxGZcFoi58uTk+W8voT9rDE33g+pqb0DNs2RsfCGuf0HexldD3pjwL+WIwYCeDdxiPPvJ
# data ldEe7pPgFXnqyum+bouc4b/6M9bpHmAqlOjo77fnxcyzR49rHFCO/+z/al6jTefyD8xw/LH/g4jV
# data r+cc+0ONjl2DY16937As/3Yw+XaXzI4X655O9nu9f3F0zE85oH9r/bX+jtm6searw2p325PX/Xz1
# data Z49mz3pwjnLlzFbea83qpUeVOvwdpbokvSXpwVKlfi4Gy5SyZPywv8O40dj4010rTKmx22QO8MuB
# data ouPu395aYMyXXsonb+lPG28eVTf9fsJ4xS5rbg/pXsv1SotX4nSd/ub5N/5XjmWu2iNzBXOt/oX1
# data kYCuW2Uo1oh3PDT4m7zp6/0w9EyOp9+ue+67Tk62hn65wrbUIn3QvkjlC0VLPnfP/sszodnq5ysc
# data 8ia10a2/2YsLLzu+J1JRsCdS6fzqsthlN/fvifidNbeuuvT5nBvenzvXdazlGyq9Y/e9ObU5S4Zk
# data 7nfUVbTs04aZCUe7XYORBnsg0uJa9mmS+mVOwtGknJbdKs2U9n6ky65OWBqKIzO765Z37I5Jcy9L
# data GLWogshMu1p4Y+CnbU/lnm/43F9Mdsk7rfWjihXTv1Z/Mdl9JMd2d87dN1+n57Vd5q3P56jP/r7Z
# data cjSn8GtGWuZbRr7bFZlZZvfp2HZ2viVP10UBy1F/oSlzImg34motL5iWfjE5dCRuu94WH7Bsm95q
# data WmgKXGN8HDTd8Et5V/t74N2gzKcbY+etziuI3rdrQkmdM8ZjZ5iuiP6qOHH8Gyo167IvJo8feUXm
# data +955KjXF+GJy4sjK8KlrtngOersPXNIU85AeaZYEFq7TZaRnuD/7spebLbX3PPTKsbqchofO9+TK
# data uH9H9PN5zy3y2S+ft9z6pHuD2/zCDM8qIy78zOfx0fFpRbNlu3nbHu/542tnJ/bftCLxythtN+X+
# data o8jnniN35b+PnJzcuCvH+HPQtGDTxNLmOV614MaJxc2r1j3fee9jL3cuzUuSq/hi8tjhsjan3Mtr
# data zuzZfWSWPGff2nWvV6XfOJHSLDWd+1HEVqNrfk/go0iK05S+afK211Yuf/vYyM6rZHT9YtIjbXJL
# data wDw3Md3dL6NF+s0Bk9My3mU21aQaqtYyPtc8N3cg4knV7Td0+KNIqVP6gnI9A/3+xB93mq4bDJpU
# data jFJ7H4n24y8uSlCvf1upwe/EqKz1MerYNWa1omz6d7o/PabUTRal7rpJqf8qUmrTYrNqSE9QLbJt
# data sWy7SNL5kt6SZys6swjfG3kvuD7aZl9M/uBwvFHV+dhtMkpL7Z/ZGXf11ye27JSaxujf0UzX6Vp9
# data MVl9+EjwIfZ4VPYIda69be3t+rd+vdfDO+sipefra9JXJPuqVW2Wo7/7zl8PKJP+jf/0UbyHg8EF
# data xmfBTZ3f5Fi5h5+WlqsIFJJ3RfPlgTuiI3+eoecpEjGHe+Us1+20G4v1/MCqj2YKR059FvyvSEnq
# data izl5/fFybkttvNzfuNplK3R/vtEdX5sT/Z73H8sT+yWucszbZcSzSkQaOZF05zsyH/6vUxnDCduz
# data jDsjC5PkfI+bT5gillGr6Qt5ow21PeyN35pkzHhBzn+ovm3GNqvkvpg8fEh//zrXZKlPlZqFDjll
# data 9tRliovmhg8lteln6t3gP5a/u9e8Pf5o7/dMS8y15u0rlsd8uGs8fvav95qujbvq6xP9O9T8Kw1z
# data 7XhQ/6KcUDsZ1N99XLpjxhVp+2VcuePmSJrHlPmbEf19040TO3Z8+V3RpokfRL8h2TSxf4e8cXap
# data 3TvWKbX6EaX+LvEReUiphdLOf5d1GZL/aJ7MMWR58GGl9Pgo6byYrocNS7upfV8kpTH25W1uWWe2
# data tlty75F32C/kHfyLycLDaaUxqkv/fZ3zF58k23/xidn53HCMvTao1Df+dempq02Hj506mChlWqVM
# data XG78ivhbfe6N8kQ+nWMOxK74R5G5LeWWslvU7oOLzCok6eC3Y1Sz/ju+3IQVPnfCrRvdcy/Z4N4z
# data 2zT6sikv6X/v0y3lu3SSfbr1Pr+dsWLGrfroc33f7kyQkvPbrNKyuqe76tCpyd2n4laY5m10X1Jm
# data fftHsl+17Nck+xlSv4cl3xNUu01Svqi47JZHr0xQla3O35pbzK9XSh8++9ak/A3uCvf7karFpnTz
# data uMn0x0jV+RfvTkm9837TCfO8Oz0p82R24579V2vm7J6fhMyqUtLbIafL0qrrminHv0aS2WcOh2OG
# data F87pz/HFhLtN/gXJ/Zt9pnC38jtm96eYXzDFTFQ8YArfZPK/kbTMuqzxaMOyN482rXTsVnY5jqRb
# data PnUvc/62PscWyD32/gO5x9Y9XpNj3Z1iXJiv5t987NupFe6tOecP3nzs4Xm1ORcPnifvRddELrRv
# data yTm/P3F6WTnflr3K9gf/fIl59BsxmZELCp7Jydx9p+18439kbnTKeVjuQ29Y/2+IKPXPXfq/G1Sx
# data uD9SkVqbY+63LLY4v5jc1FV/Sdktiw5EVj5t5Nyes9Ji7ItYN2+Scc/6/FPuiETKFTM+d2+PqIKL
# data Oi8vezsUeS55nv5t8YvJaw8ldc4cT54ZDsbOuz66JiO6JnZmUNbcHF2TJmssEdNrnwXj5uVF11xy
# data yNF55fyZ43EzZf0N7wcX5MXOK4r2A+cdSpEteu1QMC0vjrUxh6yd8+bvD6bmWVhzfMzRmS1HsESP
# data 0Bace2bL2Ji188b548GUPDNrRsa8bRedyQ2NOdsuPJP755iurXlmTfCyReY9Ty1K2S3Hu1fPkH8Y
# data fEs62RyPxBNpdLU8V5ICknZJ2iGpSdI2SYsOTMpdy1qRtVJdvi8y7NdzhuGap+RzqDGiP1s/d6va
# data 4+6lK07I82KqvcJ3RedS6WfN0V/mfz3uNCekxwzKSHv5eNB+lanflHlIegZnQG01z9OjypYxPYsz
# data kdsgueGAWe64zpVLbo/kbo7mSiX3vuTyorkHJfcXyd0Rzd0nuR7JrYrmiiT3dmDfVecNqstN823u
# data 9qB53uLollvHstrM1y71qUVH+8eDCbdvckeCpsvN88eCj5Uodf0WeRfZodTmF5W6V679tc1K3SGW
# data 3yfvQr+1GPY3k/P0vb19VO26IDqzkv5+NNCZxHLOaGPneSxnj5Z1JrJ87aircwbLzlGVlbLbZE96
# data 22Sfkvi99d+VWifHL5G0WtK3JBVxvoI3L46e7yujzl0XsX+SnPtClmfIuc9n2SLnns3yyYNlnbNY
# data jhx0dc5k+dOD//vc6XKeBZKulDRP0lclpUi68Jzz//Pgl+cPHPzy/H8++OX5ew5+ef7fn3X+jrPO
# data /8Y55//4WzIdkDQg6S+S3pP0B0ldkrJ+G2skXlYYsVyW0Gk1st52SOu9IO/xRwMm+2Qw67ezDMs5
# data W7ec2Vom+8bfrtI2ue+OWObqbeUHUzpNmednHOsv49z+xTHKbDz+W6sxs83ms3Xq7xJiWsvebhpf
# data Y/rPNy5ecMvgFbf+2XVB2BSzOHCPz7vwpv6YJf8WUS7TPNMN64wLI6aViW3xC6/tjxm3mlXat90x
# data C80Ra/7FewovtYxbYx9xXxSxlj501ez+CyMzSh+9aqY4M9scPhF3/1WmwLp0c/88Q82PjVizTdd8
# data MfnwwT8ESzPi++/xqYV/Dzw6z6TPZP/P4IMZvdF17wa88yaCat4fgtWFpmu6ZR61WZ7L8C2XGV8x
# data zD65E8bL486Y/jcSFsQNmuxq/kLPEs8NHnn+fqi/a2z35/j0N5lv+P0+/XvXkfSZ/V0LE/rVeJn5
# data ozcS0i2DjeM1VmU3G18bviPPPG+6ra442Pvm7Wdylx6seXNfxPm8ftfRv4y5ZySMlybcI/d/+rk9
# data 7+Bg26ozOevBxugvuh3jM2aP9d905ihTB6rass/kJg6E5T3VbDXNfzei/E6P2X6DpynoN45J3x5j
# data /Uw+46xh+SyxmuytwZUTG3zHo58m+yfBnE+TfJ8FF5451t/kvWx/4Moz+fck/69A2pn87w/oX4BT
# data z+R/J/n+wKVn8jv0+2Bg7pn8ryX/biDlTP7nku8OXHQm/6LkuwIXnMn/u+TbA8ruDiYZOcGLi5Wa
# data JWmhM0b95V6JaUlPSnpE0v2SfnOPUk88qNRQo1KXS36OpFn36r42fLPFmHv73JWz5H3zKXdLzhXv
# data z9exlm5feFkgfW5M+qV7T/dkdx/o7rzeGLZ9MRl3oL7tmZzz9+yLZPt7bBG3Lvc/e0/3mjlSsw/7
# data zZmfBW3GP+VdqCXH/L7ZZ8q0p0cCEiGbd0ld3pb0w3ui518ZazzbOtt4Jce85/yI6eu61L5IwRb9
# data txitCdbxujiVdvqZ+nMoS84b+/4PpWzmm5U5jt0W4/blR/qTd1Wt0L8D23+px4Mfrjguo4TtjY3u
# data mNofRMcIc+0zK/R39/oztrZSPuOin/G1txsrl88cvNHYOWwx9gSvlLq+uyeZWnQHl/j0dyT29NH+
# data HTkH9qwwbMYvZG42z2daYl8YCfxm1CLxZpo9tNe0NSYahckHCjpftv0iR4Wr/C/77PIkVPrnxqnx
# data zf4OeQfs3Ruz1RItp+QOPRHoGLfM/n3AvDU2uu6YvGeXyrrY2e0By9a46LoxWfeArIufHb93VZ6V
# data lv9Y1n4zEEuZH0muIBBHrlJyeYF4chWSywnEMWI9IbkbJDc9Yj0aan5T/5Vq8t5leQkcuSRU9ObN
# data Z3L3hexv3ngmd3coJE9SHLmCUGvb9WdyuSFf23VncjkhV1vmmdzXQvq3gRU7M40dOZfs+Qr3do1E
# data zIV7kyMx0kPtM9+WPqtf7np0+e70+P6XL7UZr0kbSxwu0nd6zdz49KS99rz9l8XPc06PSaGatq/m
# data nc5Z5RzW3ZlGNNbOtN/0X+plyruS2n3tVTHqeZl3LJCY+2yVUmlieNV0Oi7phKQpSYslmSWdknfA
# data E5ImJYUlHZQ0IukZSU8V6biNrEyUiOuruVj/perJz91xRqqRIBF7avInJ/U3RBajcTRuhvRQu4qM
# data qcljR2KNLctT98REfzeemmw9Mtj5+JxLjZdzEt6fftoigV+OLzKZFkzsWb3w00DT3Cwp9eGRypxZ
# data 0m9fH93nxSNZnSb7guHpfi5pdqB/NHihRLF5PBxrPtq74RVD95Vyxui+2Ue8nXdFHK367L+T48TJ
# data cabPvV7eqj+UqDJZQ+9bl961/ON+Zdfz0Kr0GHWeJD3/ijdqjEuNREP/VvS8X/flR/0bpe950j01
# data +fGR5l1PRr8tm5qMkesqkycxY4/JuMaI2MxLT01+51RH275I70uvGMfdK+WemBNeWh43qOdNul7X
# data RP8CIsswG405d7w/12dyTj/xDc9/7r7aMC/9VY4umxctazuif2l4yeg6q1Xvy9fvYK+Mxs+ocOt3
# data WBmR55qet0pp95EYucdx/3hlVMWatjpkzdRhR5uef+6SOD/Yf5vUcIGh/wrWfkpaR945zdblRkrE
# data tNF+9fGA4+pZgVy5Qkf0usqO9HYuzzMvfdIdO9zab0o7b3hZnmmp/ov1qcmqwybD2XZN9G+YTpyc
# data /g3VzuxTXf15QJc5eVjOleKPljlwUv8V7VC/vvefynu/f3lQ4mCxocu1HNa/E4zNOfSt2PCk2Z7+
# data n4F7F/0p8KvxDLMp/Z09p0eXqUmH3IldZ0aXqUm75N88M7pMTaZI/rUzo8vUZJLkXw5ULHopcMmZ
# data dXGybmvg4jP5k3Lu5wPJMlOabtdj/Dcb6oPJxovyzPz0bqWek/SIpJskJS+MUUvFWv33yTKHfOUu
# data mbdJekbS9yU9Iul+SXfddbpfv9R4rnU6hn4YjaFKv/mai40L5C1D/72bI319QI/305H0u8O6T1xx
# data pgV2HHZ15uVNL//tUFJbZU7V7ndtVxu/ktHkBp9pqY6FnBWPGM2G/uVio7tJImL6O8Uinrnsw/qZ
# data K/iHfuZ0NB07JH1jv29OvERe9BjRyFt06+USX8um4+uGj964JN08mHPc/NlH8Z9+MDo3Lv36wUNz
# data v33p1emXD16ZvzD6JFZIjf58KClTXfm9uyyvz+6b/a5OdfJO+4wky+t3SUTqti4/5HxTzV9SZh2+
# data JO/7tunYefiQjoXt/bOj0XJR3hey/tPo3w91ymjwUv9/BP8l5zyyZ3Zey2VxtNO2Q7p3u9x4K2i6
# data bsbVf+8flrY5ue/UiXcKpb+StECS/1sxKlmnaln3rFKXrp0e2/VMrbFV/1LcuyXOp7+9/daW86Ku
# data 2nJq8m+fF/wfnL0JWFPX9ii+TwZIEASHWhxqAziggKI44FCFEI4Mtiraaq1tQUBDRaGgXrRWgyOK
# data AwpVMKiIQxEUiDgQEfG29l5vh9vE2l6cKm1JTsIkWDAHUPivtXPs9ff+3/ve+17rYu+19z57XHsN
# data ewrMVM1rG1RMR+2n3qwCaxXca9t4Dc+12zq9ITaOxg759An3mF/2mkBJzWr9Y36RgJFmf8DCBIxv
# data wq+C6FcBn96FrwKFmPamWjzzIGBNTQWAjRAwM9iVj3l3AfsV7MrHvJuA1YJ9+piX0Bzf+bQEcnw+
# data 0B7zVROW3C5g12nJloGYLubTI5CuTogppTG1NCbp0z0QYxBiCmnMLRqzLeZziLkuxOTQmEs05mBM
# data MsScF2IymrD1BQKmoXXIFbCN9Ku99CttzLvcy7tHz8GWxHSbBGwFTZeM6Z7OXBDMvbx/9BwsSUwX
# data LWBRNN0imu70Aj8Ox2VVpwOLoSpays0YT/h6ppB+Ov3aX8Am0q+97aXE9IV0CiFmFE03UMCG03TO
# data NN3aGHp2WIjpD33fE273OzcpdM/Dscy7MRZztxBKIEWn4O9qVOhsNMX9mP+YO4TQ1kZv/Z+CvwFS
# data tGGKp89j/mFuFUJ/bUyrahH8tY1hVU2C/06je1WD4P++0aK3CP5/NFbqzYL/ZmOGvl7wX2tcov9d
# data 8F+CUusEf2ljge5XgZcUNeJu9H3NAwEvoPgdTS2ttznmM/Mvwlc5kNtdwb8fcrsj+DOgDQbahu8/
# data jTP/KIRugtQ/CP71kPo7wZ8Mqf+FqZ8NZN42/1MIXQGpvxH80ZD6a8G/FFL/naZewkwx3xRC34G2
# data 3xD8YdD264JfCW2/JvhnQo6Vgn8K5HhF8PtDjpdojucZF/NFIXQUpCgX/ApIUUpb3z/muemCEDoQ
# data yikR/H2hnHOCXwblfCn4RZDLGcH/vEGhO0XLUfe7ZzophD5tCKo4IfR0UwP29E5NvoDXA77ZeFTA
# data HgL2N+MRAfsFsGTjF+F2rvnvBgeUsqP87RwqPUvI/asGRzZQv0/ArtPz1gsMewSd9bltL4ztW0b5
# data pBlDxT4hj3aEfwkSP0iQdi1QgntNJasK/elOEdXkt7j+++EqVgl6nDuUWdsga9OIXBpFMgYkNfGU
# data 8Rrf57Y9DSiHp1HZvb2B138q6EE7IbzMmCTUfn1Dln411L2ASwx/ycXxjsY1o8OkSq6SvcV5sIc4
# data B5CyzKgc7ttRInIewG0hIR4AQwDWA+4IrgOAFOClfwSEd0YRwgM8Hyki2lhCfgf3O8Bvg+u3nJBS
# data cI8DfhRgN0Aa4BvATQGYD/6PwV0C4A3+/gDj0Q/QMEJEXgP3082EfAX+9gWEPAE4Dv46cH8F2AT+
# data H8H9FmAp+MdDeZ/CN6cA14DrDPhO8KdjWoDq+QQUZkKGziPklpeIaMCdDOH+AIcB9wB3GMDrAGrA
# data ZeCKAXrgu+mAPwG3AcAEUAfwAOAXAIuniHwL7jcA/wD/FXB1AOcBigHOAGgg/DC4BwH2A+wD2Cu4
# data GoBNAJ8CeG8k5BnUSzzfDqJVdv3FkXVhd5SDbtUgflPD5vuI7xGFlMrtLGHUt1odKP3ZsU10d/Yd
# data 0GW9C/8chiuUN5Qmuls8g/0766Q4rlTXbjaCXLuIYdsifNlu1bz2jX9j2T7PBvrgfZZpLHMI9DLr
# data 9+z6SObobvZ6qKb1gOaMUmQgY5D+v+wWv27X/iWu8xr+42gyktz4ocAPrY7sfKDIr6wz3H3AEinw
# data OVcrYtHqAy3ESvI2DisYDJzIyiiOc5Vtw12P1j7msw5K2E6V/NmlIUv5SdRKOG3VhA6g50rfZ2e5
# data owYzxLpEL2+8JbnLV56z387cXLYYLA6SfZBjJjn7/mZcxw1OO9nmL7p7Ue7rUssELGkQMbPbV5XZ
# data aymFL+LLSLd8jIZ7OkQ0dsjD9qFiD6zVXuuCBhmzpf29MlVkJYtWe0gk2uu42yTOZkPj7jF45kQu
# data blP1mVn3ZMzvxqVp18c+Nh5NE7UlM/+6KB9zrzZrujjgHxyrmxIunrRB1Tdjd9oIXpwo4ZlhlW0i
# data V7HxvJIxMt5yg6hRQ8STghNlGRDvvDsNU3zAe7uhHjS7/d0yWYZ4EsaQUfa4SEEfc3J1MnwAupzY
# data Mwhq/AvYmE+NaDOUcaI8e9j3Flz/EwvYPwBrAX0aMaSHGxZcIao3o/3mzfqiHLKMAt3th++//378
# data O0B3ALGRhES9KSIswJ3hIpL0NiER4I6OIOSzcKB3AKcDhCTj6iN7p3wN2A29tvIe5F2T2DGl3hQv
# data Aty5Zgw7gY54EJ5gaA2SR5UnVyMdO7AD2X3lb7AZoIlPM8bO26JSTV0e2QK9ns8GBrh+tx90Zue2
# data MLFLm5sz7sYOrPmdfcq6frcXwn0r3o+QnQ+gt1Ex72ILaQwiPu6gLfuIJ4vaNEr/6Yt5T0W/jJG8
# data eNihNCnP+JYonxjpvSCwilzofAmHMhOn3uKCI1OGH1X+Wat86pp6XDn33qzIs91iL+VTt5QP+oi6
# data B6xYzHv5D8kYq2kYpk0rSca6yAwzgCIGZ2jT+mmyk0fpSz/9iZsKIR3c+TeudGzc4nBnhnpIRoNG
# data m3YqWdoml+DMmtcq7gPzaoM/Gw41fs8ykR0Z2Zc9GDroHtgOdCahnXyuWzymT1vvjKq23tnzGu7J
# data OSPx8kqOG4rWXCHny97jsHxHw3S1eFI/pBxoHVCHb1Ub8xdtyQyLeYXif8Yv5X0U/dLCdf3sVDUM
# data a2SP+YbLYL+G8T++kyHvv37ViHTwcJiIzI0SkbeBDtTgfzOMEDlA62Ux25etKH+dJSOHpcXpbvkx
# data RnndAPb9NE9fxjDa19u4dBhYVr4dRmnbbfEnrEujWIqru7dnDkgbKNwnkoN1o2C7bZVPiIeX+yml
# data 1DAAaqEYO9ogHzvSMDDCi1ozG1XdthtPAspbq//wlRs1Y9xgjq2feOeidGyf2odp94d9z/3u6wDh
# data Epx7rV2i3LF/GqBMERPwiYqZLOJvzy3lxDzzxr+5q+F0XSREyroCxTlVDEjr1rlB+WlPCryH1M5S
# data S8a9/tA+PiflbKjsYeowebfDfA8W1435kG7bhBp5twzwbtuvLW50NbeRg5htaMdIWWd2XNog/ahk
# data lP8THdzudtvYJ1MuitUB/CD/oY4OP3fbJj4Rqxfyo/xxF4uZzHEOra3iOp8A46q0zIqStM8qBs8j
# data o7aoXpsq9tQP9oZSWlrcK8RTQsc9Mw6EmKCnXu5bVB/+Fftri0InnsKGPjP6sLK6imEVHQe3dNY6
# data IX96mj4gQDXEPr6+WhzbmeLJZRwzGXyrSriJx8BWBmjNx3l73d8F5m0izFW8X5vXK227TnDO5vQq
# data 0vx1OGO7bSta/jtjUy9LIKS2RayWsp5pAXx//yFS0V2iwJ0CplTBOnlOgPilLRKWyRWnTfdpMyrT
# data fNSYbqi08edLvtaHmILx77aFtTBa3O2uM87w/vXhTC9xt4Q84KZeJm3XxWCFZruwpG2omGENfLTH
# data wLA0oIPpLQOou7Hlti6HT5ywjZ5AyOHTJqSC73qKC431bnFS4GqHf1C37fINOeg5zZwsYqPqCUf8
# data 2gyOYXet73ukqRq4lDmEHALYDjAFYDbQR9wcO22TtCBd37eXDCcjnEa78czsAXpGMTC6tfpUm7/D
# data x107n19vk7vKa78b4h9wqls681LjQ1dRrWO3JM7CEUWjwEOBLoDWBrKZ5SKWGUUUuK5AfP5mJGOc
# data axy95F7HleuMoeF96HpCt21nC/FebcSR9W95zVttDAqXtvUh9hgn72jjW+H4hkO3rQCs7feN0+kN
# data sG6wvalOaXSkPfm28RHvlpVH78rOMTziB2rs92aDDWGQr6SlwHtmbRD4epoLvKfWjgyXdJSniHJ7
# data bTt7NRV4qiPi2T9TjyrHPgJOxeC4X2sOZyVtQ0m37UpzMItnPrpt5c3ycUOMslxJx6WUpFYC1vjK
# data 3gyd/BjW/E4z493H6JPmP+M+zE+H2lt83ARJndzH1SgfJzEyowPZPshvtzmV4N1OceNOMTMlhB/h
# data +yn3ps+Te1t8trSvLoPee7SaPGIJ+RGAwHj0gvu12u1ypnKqcV5rb8DX0QY+w3/O07Dl2Up/w5yn
# data 7uCOA1cG7iijyMvAZyn6V4Q8dROFPM2XGPi9bqJusaj/+weVrz/K4nMUEXrSoYk6xH+h8AQfAd9h
# data RZQO05O2DAbSisUdyvnuQKGjmonCrZp4/cwxXj9xuP/mFJmndH1I0gJ18rmbVJJnI0bg+t7LHbdu
# data 27dNL3fcSA1Z6EgmDRLBHOvLSpGK+w3177U97P0FfBLWAfq11/Zz73YlY1AMSa7+mVd7/MKrJxwF
# data GeD2CPfy27mfof9+4eOYbZDGfUgTh2ty1ZZkoGvtdUZRzyVfdgC+I0sL08mg7IHNUuCXyJ92NgEF
# data 65Orlww+rpRQrhozffDYtnsffBgzY7BP8z1G0WrfL6T3iswaMT2B/4emD3Ufaz4NR9qKawrSJVG7
# data a0wMlhsY1GOr1idSa6bbtgis7U+oPXXa4wmnFkIjIHQFDa30qOfihdBZEBpLQ2s97nExQugkCP2Y
# data hj73+Df3kRDqDaHLaKj3hK+5pULocAhdQkPnTqjkFguh/SH0XRqaNuECt1AIlUHoAlrv6TGF3Hwh
# data 9DlYke/QtN9POMLNFUKfQmgEDW2asJcLF0LNEDrHXofgdC5UCH0IoSE0NCx4PacUQg0QGmSvQ/Aq
# data bpYQ+g+wQmcK/ptghU4X/NcgdSCtW0TMIm6qEFoKKSYL/iJIEUDzux0cwk0QQo9D6HgaygcHcrjX
# data dL03Wu9L7TmmIyqmx9bK23eSA6vBOuQYRRdXpCLknddE5CC4/uCOgXk0BNxEwCXgfghuy0AReQfc
# data WnBng/sVuA8g3XlwN30ENhC4EgjXgNsRQsgn4JrBXQTuf8CdBe5tcL3B1YN7CaAMoGuAiBSAqwWo
# data Bf9ecL8CtxRgaDju1Eqx5s8WLeixZfMSdn7V6/Me88s0APQkxbICvOPTpRrHMpMD0gboFSzu3Yo8
# data USMAHtSYpXPwDKb+4sZondQznPpPN/qDfwH1H2/Em7LMiN+49v4isjqUkGNKQgoBzipf7iveLK/V
# data idNWVXTb1jf2envX9CqSYKZKGolsFtjdbsb+c4lX6rs4z58vwnm+W99XuOmr7Amilj5I+Uaqa4Jk
# data 9/R3BA7/O4el/wPsbRPwgUbOnbUCL5gLdRgE5W4vb728q9z5vHPpahbPJvXPd/236zfOWrHPYWF9
# data VmogCkfMm54+8p63BiQh47lF5dgmk/6Tz/DA9J5s8FNG/PILPO0mbi16Qbx/M77xDu7CbVY5PD3j
# data 0W1b1ojnfWWTxnsgN3eiLyb8aBAP7evz/aO+ng5PSz36BgJNQl1vGd3e2azyYs8rpT8xb70GEi8S
# data JN41sJ78WWZSN10beWLUcQqfsnuePhcMy3xKDFt8GoxF0La1MjFpyiEkJBjs/suoXZFRvmnE928G
# data L4cRoAddaRCrmckL+RFBCt+nBrlvq2Gcb4vBz7fJ8LFvg+F0R9BCpxlSH9O90x1bQmQzGJ+6e6fb
# data vMWMz8N7ycPGj5vDjwpaaHBgf+YkrXXimz7OoC+JW2+KNGNDjacZcetssaSdjxNNHhbyI6RAjWrg
# data XykmGYuFk1rjjSPEWkbcvilW1DpbdPqiGNIPDLkCX/DiVp/hxk8wnVjjM9RYgt/CF4OMVuFsVz/j
# data aUl/KKVuoKh908SBIXjCS8s4h2BuEsgnGzSrPIDjMPI8tWj6gtRvLGeynUoGs6LsXtva3uklUnYw
# data 0KUYsNW9Z5QhD3Yog41kVEKkjp3KlrOTWJc2d3oDTFZCskVa0BOJGP+WLwn1MhR05CtLOvKDL3ac
# data nif/SQd/RXfwbNV/ng+chHpo/zrpwRc2w3NpHsa135FmYezt59Kj29ioBsI03t2qdDMyk5gpl5UG
# data 40zdkga5OM3I+CUZXXUgaSYp2FXUDpJoF7Dixq2iO3xg3xe2zh6JluSJGzPFP1G8recoT8qrwOr4
# data 2kDy5qOWZ3XTiycxU+9wjJb4VBoI1UIuGbSh0mydwaXNg3FpGww6A54tP2c8yjNuZMwZQ0nbckaq
# data /dfFvmPG1KqeMUTRxbT9y1F+t6otzrWvoaptpavCuNLHxbDKx6nuFKTFlE73MHaXUdz6RBzns83o
# data NAlt4MPc7aCvHHn6ZRv98nfDOq6qba1rA2CrXG2cyE9kZMbvf5TJicZ301ruNKDdJDfqwU7SGMn4
# data Le2byxi/2e2flX3G4W75lvb1ZSK/LbbUssUNcvmW9qSyiZPWcL+7iojdVs1gdeU/WMVe4rSheqKY
# data QPtt1Vx8nQb0HwvuB6LOFaDzYFHT+tZif3GLZMeiZt4RnSrKfoO+ljHZ+PE8Z/bjt7eooqd+rhJr
# data 85UzHpAR+Z4erLxIltNti7KKvMgJJhts0Y2L6YmAR7ysXFYizX7AS+YTv0nGx3zYwajIThWeGRBr
# data S5QLHh7jFclk/CYjgXaWG4BIYaYyXkz2b5QnfW8J0mPMKcMYNdbtFtT2mEE2+So3hnVsK4BxSrF4
# data 6+0c9grEHTAwk/BeWDk3XveAJ274TbElSz+DFXmOoa967e4pbyNy+SNjqNP9b1kywuGoDyvNLQDO
# data Y7b0aZP1Ocd1G8ewsiKgALoSwUz6k5Pm4csn3baZljr9aF047aXNlnK9vC2awZz9WceDuGMNOffp
# data 88gx76dQ5/tDIsiI+2wfes8Mc7tisd/y28Z1GREf9FfuxHdL+6Qy1whZSYGHJBdtxwKLJBctEonF
# data Lh9Hcr/NIuT5cBG5tllCnMCvm0nIRvB//xYhJTMI+WyGfX1Nwg5ij8EsBu3oII71G3Ss1SCFu2y/
# data PsESH/O56WQkr5J1/LZyMT8ZqHuqEV8CmMMu5iUfEL8w40cg1TYd3KK6xnaqiPaYMvyB/V0BaZHk
# data i25btGVJpEubWx/7zVBR9hJ6R3q+cVFkBt7dyl5IV5tAiIbGwti6gSZfZXhNp28Tu159+HaEpGSj
# data Sl6nYLE2GXpZ4zeycLByannnqdEeOIYjLHguu8uW8cTe8uPAo0o4vJ3ZRe//nzfOisCXBjgO5rV/
# data JozFfIhJfhKtW0DTXHoSqJ8SsZDF3DZCm58/2QQ5OHVkbQRup8UTJWIYqV0vYKScTj4S530bKrvf
# data hxUdjfZYwhpZMrLL9vuTL7gc4xLIi31C6WnyPm4GWN2ivEAIm/nEoBPTO45dtilPtrG5eswVzznC
# data +NNcnR59G+pyf1DEh5Cf/d62pKjLVvnk5Y3FT7lO4zQWwwbRXXtmchvIow4YzxFviMgvmySkBvw/
# data TifkALjPYVy14N8NsBhgDeAN0+lYzxnIbmV3Q51SnmjYAqXfT9HePrViD+w7F3ZCVRjrC3FxTzSh
# data bxhBihLgjZ2OrJz62jsd2DJdgW6X0tkQCFzXpcuRTdTjXQ1/wBy6dinFoIWIJxeF/lZr12LIiC7O
# data vv8sY0+Ff10+kEWKutSioS2/2B2tP/EO3ma+NQrPFZ3T5wvvi8m6CvTIuzYY8XxMUHel7gjaIB1T
# data 41A3WQDyWlrnjeMNluRvoEWEUHrFkM0Q0mTo4PC7Zd2OwxUs0MPoF7bD3fZ9i8e8+yFca1WHv08p
# data MJLeDGSMxHcucBmCcR3zEuxxuBeVpP+M1qnLFtWCt4Y2CFgEYF8Zp+jXC7iyBfcUiO9MYwqt6UJa
# data U8zja80a/RohlT+k+tKYKGDegBUYE4Q27++0rzzkcmT0LLaYw9a4Q4piw37BjuiiN+yVBjL+koGM
# data W2n8kO7JdIG1i+d6NpV5pW2rUIB0lfXpsm1tsWt5hWw6Kx78MbswNMUYFR7IEi9HXu6PeTU022/r
# data v03XzIGCKR5VFiHg9tfkIsrmCG+vzepEXFmG/eVryBSsAphfzf46Mh5Xmp/pZ0GNLguWAVCvEPNR
# data 2X6wCjaoirhpQsz5ZrwTO6cMY+eVDdJPgtg8Dm8wHTdOFNIcpeU7lY0X8EMUF5X5CvgeineVsrSn
# data ttIcvcp4M5PdZXvaPIRnhorUjDaK91D0Aa11M02VTFNNLGMUYdwbMB8MQ0SkcBohReB+BKAE2A34
# data DoCGQEJ6BovISvB/DFAIuBUgGcBnLiHV4F4CEAEsA/h1KiHh4N4Cdwq4Z8G9OZmQqwClk+18lozG
# data E3Z7wBqtZPXsLPYHK5lYxTqWOBQvCpX81Auc135SSnpOAXEOVT+AZHxhk3XjXT+JalFoS61jHjP1
# data EcrLMQ55A3H1VI4rqPY9iYecbPyjh3i7X0Ql/3+MZFwA7nrIHUvmsrfZ79ji0Am1GF+rktWQEQMb
# data ZZJvQHYOiyban3SM16C6SNahWHrOG19qUznmvLB918WGXroj1Tp5SlWibocpxaHNtYx2OKQfoCNe
# data 5OiA6P5ase7NaEZRyD3mszSo2w2TN3LEU3oO8vD0Zh0PORSLsl/YznY9sko9RNrB+oGsjpWq9HiK
# data 89M9yteNWB+QCp9ijVQqxvc0G4jtcs4Mnf3sb2V7lbOfrS0jI0TdzlUn2QL2N04ejl/IjBkQv7KM
# data GSHpFmWQESfZuxyGfFQm9+24txR444mdDNEczhX2j66x/ykXsfJSl7ZJfVzaLsnICOnBCSDBJ0X3
# data 2D558S69o4kv600FXW6tPISNoC8jfceToDdy/KAn2C684+7LutTZ45C/zOyar1OwdvyFbXKXROWV
# data 5phNfJqNziUubd5ylzZfGd7dcciOYPFWnQf7L/jrzd6GvyQ7BDhgR4+73l+9mI75PZ7QtxyeGWp5
# data omkeiiOYZDz3NDH1nz7yWrxP/4nBQTtULZnxUxuRhTWKZQER0BIn+wuA82HMmBxypMt2vKnAW/JQ
# data mhvF4p3F588/YJUs8cB3BG50a3SjIzD9fJAwkP4Spt/5P9LXP4f291GyH7AM/eY0fDP0//dN4v/4
# data 5tvnxE9r7P+SH4Bl6ib4b4JVtt/4AUs87bl9DpS80yDNXUq/K32u4QysFl9GleVyQ2GOPJ1EyA2A
# data d98jJG/Sf+fMvnJn1qGEaSuQ6dmXO1Pj0vrqRyVvqHNpG+iEmoVIG0XH7AerJO8H3j3rhS2xM7di
# data HEvqHFQBaTN09niUVNHAydqNwAmLcZWJZONrcP49WTq/CNkFRy3uryCv6GoE69hJxH4Vyt6xaxI5
# data jcxoWV3KUEmjyOmr0BlC6J7GyWxAHe48UY7dtEQvaRNDvM+dIVDPIRktw7RpnppTyXXc68KJqi6b
# data Q5O/kMr9Tn9I1cj1/yuOb3wZ53THBeIecRKgza9CxXeYyaOSF7FbQT4ECrs5b0EfNU8gJPRdQjqB
# data 3ziBXZoQQEhF1Eu7vy97pxz0GTwBr4iidnwS1HoazNPTsh7bgs7bersWEtEbzEqpphvaK2a9QywG
# data 4uNcM4ENZomfc42CRS2mtsEuoe5z9vdeJkI/PjYE07hvG/CVpe+55MvO7GtscfkL25FOD9YBevun
# data zu1DsWemN4pA35AYx1BNrb0hV1fgO6CWKfEEWnCHEHODpK0Id/klY4BeJPxp317bsd6xuNau6OaI
# data opPD05BS1uudTDYL0vdv9HXHO32bVS9sMZ0OHR+skOL5MyfQJGacg1HFPEkjk0XywlDbaXBkvfU4
# data y6+19XFtMr5Zt5TuBb6wPe5itI6NYnmyXklDsFQ8P76U9WDDIP5HmPkPDQ51SoqDnIZYq4FRCKcM
# data a7L6U3tpjpTNnpsdcb98k6ovzBT7zcRHz4m3+D5RLMW0u9y9xN0k5KhaMrbD+JNV3L+wkZHhW0bO
# data Ps21OyMlZUroyc9Ug4EGohtQTsv8Z6T5+zwG3RuED9ulWkD7bdoyMuZn4yaY+86yEBi7jSpRq98L
# data fAniWyNwDv+4GRUdN7bcql0LKRTyk14K6IuNqkioTd8XxLvSGMY+t617sYDFXvl3g7yRSOaGygyf
# data CDP2VgOukx7RSFQ/88kFqCV/1JDO5upi6Y3GLtsvVrUugrVrzYUNgfqPwiWNcoIxRQ1hKonqJDtQ
# data OFOI+QdhGBsWOgDP9M1kAhU+NsPpRrlY5OP0aH746TaRk8jTnu/MBjxZt4gtZOeGvl+L+3/4vaJB
# data An+dGiYU43u2cuiruSo3PBP/Zr5yGe/hJgIpbzPadwFmt0eWzYx4K3wjfbfxFn0VVlk2PTyM5p9i
# data RW1hetkmD8y3i2IBZdY1uA6sNJIjQz38I/zZVUlU+7eOSXJou066bOXWxjW4ej0kjYwdWDOYDYdv
# data z1qxl+e1b0xhFAtD/sFHT3Dl5rIrOfup2OMG4rUH4ouhlQ4++Y+Gwby218AZWphjHAx4cZuYvKxT
# data phFP5TrxYuedHFLXiB7ifdVoMpMa/I20MzC3D7fJyB/jCXkL/J4ADADnT8j3ACsnEvLBOJj/4J8O
# data 0B8gCuDYeCLQpDN7oWPE59BiiwI4gAv4kRKlbUMdcf86EPc8ZMAL5D22fl0uHac3htOXd/p04d7Y
# data AvrKjbQLd0PwlSLS5Z+Gc2EMtZ7uWNT6cDqXce/dQPkA9PsLuwX2Lw7fh0X+7cKuj7zQsfpzR9QN
# data nNDWI17f4oh5v2uIYvHdkR5bFYzWO0as32qs34GTvrwBX8juso2APnpqwPs5xG+a4bchkLcH3qX1
# data Z0XdkkM9tq+6NBXE9zeUmQr7m95d9HWBR6CL/4KhMIoXLXga5EfjWxVzqhaF0Tc4ImOG4w1PNxiF
# data cdZ5rXF95uMtW1koPf+Qx75NJQyTR7wi6saw/+CYSf/mwiNBCzmaWPqYVxyM4sWaTtUtjoyvM5xi
# data 62DkQOoMQN4pyZNq8dUJdQVabqpQsUHecXvDh6G1D67iWyhr70PLp0VI23qniSF+amRiyEaoh+TQ
# data 6Y7ba4epxkSii+s1wx9eVjKP4sbNNo6PFNF78DBHLCHDliiXBK/imIAS5a0HPxhXDZNk29+dCGfx
# data 7QiwQywS7RvsTc49Ihzfptgo6bj9GcybaaJuWeC8BncFSDGLrGTeMJSF7qwYdOWx8EUUu4R16nac
# data Og16z9MizouiPH2YRRp5hWNy8R2Mc52Mlpki7ridymTruJfvHByeKCL5KWIyj+vt3QnuZgC8370M
# data 3IEA/QHwTrfEO/nyAOPCITIft1r5XKJwGrlJdVBJfkqujl2G+4zycZJaaTfxZyb4Bz6ltzvbuNIm
# data GUm+LPZ2YYezbsZFQ5Cfu1u2K52MDmEoM9JU3qpOm+GJXSYlVxPFcy4RvkGaGw4admZ5BkiiR9aB
# data qcRnodHAK6h21Yfuq920ykbtWn7T2icgJJYo6E7dAYNVXhLGHolcCtztM+Agf++N1v2hXqiX+Pka
# data a4Yy44cYDwJVaD/09xlh5KIP0HRhNOX53jCdV8IMPePlFROb9LWe8WOMt0CHAy62/EdOMt7ZuD1s
# data LLs9PA04kz/Uef0Td31Sa5z4j+gH2NaALk7kZ4EvJJo/uOAkeZVITcYOf3RUOcyoWRWkxxS3rH3f
# data Gx13y9ov4I+4s1xq5F2ra38sOak3UBeb4AMli/xiY2Q1mAfxOhWbwy2HPLwgDw9jYcKAscMfMhMZ
# data v8KYDOPvCUAVn55KusXLNEy3KIB4buPTPLbxiR4fRXrG40sG+AJExoKvraL33oz5GnT4+zGruULI
# data bYvtk7Kjyi3tK8vu8vPp2qjMaK/bwPe+jL9lfT0gdsUSLnZ14WqY4WMCQWr5pou98CVHfsljfoRO
# data 1rjNqVu1hJdo71pf6x/JKlb32lxBliYbIkA/XQLyiQV9IuH+Xas7I2mbL95nERPX757bDnRiKT9Y
# data HQPk2U4lMM/eczgywComkpKXKTZ3Qk/HD+Eah4sPMT7BtTeUs+982eggq2x73XV67WP+fJZPeKdK
# data B70fxnbaFj0RH9WEjjP+hj2RfCqJdDPTR0SK8pbQsfxHT7SuEjQEea0iIoR19nDquJK8Ed/Gy+q0
# data tbYMi8S6f6bCuut6wnSDIY07pLn+V5pfW2KTiI/G+Jifr3GkrX+4ZAtnCN1qPA82SX9fQvhGGXnq
# data Q8g1cGvA/RygvVVEnjqJSC64sxpk5KQ3IRPHAr8HeB2gZwykkYvI6+G4M4u7SZKY57bEbgnrXoVv
# data cX3XZdHjOcjRXbV6V7qe0Gnrai7Suwj+9uY0fR/B39IcppcLfkvzyzsTgdXMiG7uOJSxAcraCJAG
# data sH6MXQdH3oiSZPuHwey28mx2/oVjnkNKR5dJsryLxNn/BFrvtCW3HPMMZhcUfUMxdUtUxMKws23D
# data xM6gfbh4gR6ZnaZy1opav+MDdWiThrEukJ9di3LO7bSNbXH2fmqcEy7ydM7Fuq2l70ueBfnkzjNJ
# data ZFycMTjcpW2ZTEJjDzUz9C2r7ZrHfGtWkNfMCLyJvFEVwuJ75Xk8xn5nnBpRWDqvPSg1jOpAARCz
# data l8dTBDeMQaDZufZK6C2cFp74XjaARE9dFjIiMl9Z9jAAtILzhjERJ72m0S99aK5reKIbn4z9/DPv
# data D5RkaC7wHgu6inNewCIxtCC3WaydwIpBX8D6ibVikJs+aQ90YyDtHsC/5qOD0WJP5zpt55vt52WG
# data OG7pSCvbxzGB9w0By8R0Z4Y33OUKFDbOKXyD6jd6RsALxuFoi4jcHEXIYKCHmeCfADRSCLAGYN1o
# data Qqojgryqwyaw9l5IA61wEJ9OX4MLK6sMt/ca3xSouyL4nzZh/83aWoErcB0rVrxH16vwzf8gqO/v
# data 9CW5duOFd4K8LkRsFvrWn2VaG3vtb8y9CelwLyaxB3vuWATott0lHeNDbs/IBpvdrawgwqXDcyP2
# data vjQPv15Iv/6+V0O/JmV4SnICPx/K8m12gL/uzVEsanlBQBe6WGk2vlLO+O+kep4Y/M/u7EOp/OyS
# data eomwsnZFAyWkob4SSdemfindER701+x41JlWhWcBj/FLqjQ0HGi0ybtqs+D/pInXbxL8cU239RsF
# data /0dNufo0wb+kSa1fL/ijmgL1a6kW3Elf/JvdfrzU5VlGGNoc89q3pCxgXZ7tDULbvtPW0LQqYhVo
# data GppYsASyF7A4HkzrO70yXQbEY42f8ljjz0tjhdEYCzkuMuJr96mlXvTdvqRSD7awqNM2iJalLn0/
# data 3N5aTO3chG97zzG8G05AewyjYSJIN8uQHjrzTkGjEykAC/JaW4Hr5NooFm9wddqmNKFN4eSPfTKA
# data t2v5rNC2nsaQ4Q7sCR/ydJ9GxAbT9MObAlhm1rUPFWM/NwxnN9dJgcIN9C272WUKc+E5XAGJAv59
# data 0Wi/azq3t5hjVUEgmZ/b8romhKfTnK80hulR5+60BTUp9F7UN71JoZO3OYhzlRk1DmwAqwPbdpBw
# data v/BUo9yhYJx3TcGocbrBvIO/fUY4GiYKrbjTSLyq3s3nmFn4/kNuwCDyDdD+uGYRqQT3IsA7jiJS
# data 1yQiP8NcGQH4aQcR0QBMf4uQ6xBWNoKQYHDnAkQA7AFIADjeKCLDwXUAmDeSkO8AtihAeRm3pX1j
# data GZY6Iy1Vjy9WHqW/ZoPuY97f24s96REIVlinra4R5Jz3SS/4KyMedr6B4x7Vgy/w+yTjqZnKHp80
# data H7xD427nwJsbnfOQd2xsFGunscDLVtr5RwrgY8C2RR7SaUtsRM4SxAIH0cHowyh8DBLm9uv20ZMA
# data vhhfx5wTRH87ohPsfdSnH/PlQop2wFnATws47nHPAjxXwOsbKqse83sF7GGDpgpXRjrB4l9S5UF9
# data d4Tb+2KtppUhj/m40WSEuONSqgcbwkucN6oe80sch0Vja7kX3nqx9idePeGUsubZrgvI99TBW02P
# data +cA5m1Tx3GN+ErgxHKOopav0Zb2Pee/XpVn2ss824LurLgJGfwEAKPVw+mPeWajdYVyF+PMDuSzb
# data RYujYML3egfZ4zKo9foQQuqFkM005CeNVIu/DnRXCF1LQ29DuluD7PPvk4YwPeo0DgYtaOhDdTIt
# data vlN8FVIUCSmWNuCMLTwPvSbkMp/mcgbS7BVCwmgIvn68SQiZRUOyISRZCJlCQ/bgW75CiC8NSYeQ
# data RULICAhJw9/4EPBheAfDQPzWQFigENa/AX8dCU87lPf4VwDNCeEOEL4U0rkLeA9YUFGAOwv4M8Aj
# data cE1BwFusuKcAffiaHTdbayE3C73x1Yn2PlBrnYAZrHhX6a6A3bbivbHvhe++tfKA3RSwr6w38bVf
# data AbtuzQDsvPDdefqO/YuSx3yBEH+e2uPtEJIVHwTzJ2sk8XhV5uieO1Kp8UdJEFt44YVtYjf050iU
# data LfIsku3P4t7eNEh37LkDTfdjCc410Quk3B6rK+hlFitKFUbtkOUP9sRrPOPD+C/gPRUgWXxcj25V
# data dtwpLOq1zevGX73a0l5WIsnzpGtcBXQd4csSRy3yeODw5Ac+I3Aw8PoMKfal41HHPOT7EOqLKWBu
# data WR/ztSMAJMj/HfNQAqQBJwD+/9xN56jdB9/j3TY7VY2zBtG7bXbM24oy+YkGuUwLvqEdp4AW5FtR
# data /9qscmQdOtJWnG2TyN/nJWXXqDWDVqb3FDzf/9T4A+9bMJJ9q47xSjajXNVYdymt994asoCNHgz6
# data oKVPFp6bEfk53QPKGngGJITYUwKygtKg1VsXO3gAz8xU+PxoLGYx91qDU1tvwO/LFGM/M5zwMdZu
# data uBDFIjdAOdRp62slXrgOKAWZ0m2b3JNOf6PkGLQO+sYBZ88hjfwo6gZ8eGEZ7iEtDel7qNNWaukI
# data d2Dt7S23aOj8LtK0CXLwrAV7IG4rjp/qhS4i4tntVFwZGsD2PXpU2fvs9+ILkeibbXtUbBK02O2W
# data QP0fgn+zBfObu7VOKBOsLYh9FG73J9PYt7beD0dMbZFm0ReGt0q1/wl/PGyDCiXMRxb7r6g93io/
# data vOr3o+wGDtrj6M9Ogxp99UJRpRVWm44Vf0fPOaTFHger6HDx7bnBwH3LZ+KMLH2BVLS3eBo9U/wl
# data xXYU+7KMV59sP454dXN9csZwMF5ZKzgpfSn3kzLUKIssDlooTTmBHcS+qZZq+/HMd0xArnIx73tT
# data BP5nd6B/Z2LpUWUX5m1Rxc1eLGhtEfR7Qk8HAB1fi6e9tMUWUYw3TC9pTtHTXLyt5Yn9JGSJhmHH
# data sq3DemyjXmCL7C/DHtUgRw1KH8vaX7FnX2Do7vRKeuNkRPEHrCddNXpuuwgaRLxxv3BnGGiUjtsu
# data TSbtaZ6+rr/FsFP5+T0x5L1TKbmHZ0Xwnq/NsARqOtFytlEGGkBNe+c5WSORLmXxXf/nNnf6JvCT
# data c6XwhY/w+sWHhiK2VCm/BzzPArko8IyV/ZT107vJwh2PTtsyi4zeI8d7XoLGZinQfUI1HN6W8kQd
# data LqX3zVC7ZelLCNfP4Qugeihry7Mr5+zjSlqHpqNE5m0Xn2CIOPe6f4D+GB/kMb8E700PSNeyiyM+
# data oHsuvM3ypNc26Bp+RdJxF2M59zKX4xoy4gMukNVwb7C5XMFOhpAToHgsdCTdHoRMAe9Zq4gc8SJk
# data EvjLwZWDKwHoBj8P8AnABj9CKi0i4gx+CUByACG7JhPyPvhVALMBpgC85knISsj3Bbh+wwkpAfcs
# data vpUG/hUAR8G/D+DnoYSkgJsAEA2wGGA6xAcA+CIAPhKg/Q3IA+Ah5JloFpEY0INuAawEKDCJyLE3
# data CXmuwN+/ZMhpFnQuwAl8zwBIhhEiAjBDWfUANyFMPhx/S5Uhz/uKyH6AMZC3izukB3BSQRsBPwfw
# data JYB8CCG/vxPI8jbFE7QTge81Ehmu74OFUhLILoCYvS0SNrliPvj6PhmLpxidPCi93uyWVY1l7S+g
# data X+u26K5B6sJQyZ0+9G1IpD3Q1pT97gwUtM1lQ2KHj/eR184v8WTdIbfTLcRT9G6PWcX+Ltw86uP6
# data tdE1byzkPk3VY8uir2UXFDWb7eO8pd1aap8bptL5JS/nBss/MoNcvNitspr7aksjTnV8HVBAraJt
# data RX110sP/NJ0Hqi0sQrokT3DePNKcC3d5mjnaPneGtYhZ5Eyz229cOMpWvfL6RsE8SDUGpUFxo1y+
# data RSWh89/hoAzqvqdFxIaFOt0pbiRihzx31iGbtylbHLQ424due3lXzWwkXtJsefYBym+BH9A33gs0
# data ewXc3GzXrnZTHPP4tXlXuFvWBpUE5kQtTZ2p2SakNgipNZTbOmVj2I3mzeEa1t6SyuatbCX9RUCn
# data 9A1gv+iiMfQ8fUF/Svp6gVecpvi4dJQ5HxlctMxo6N2siq5t/LyGJe4OVMsbk27/ZcGn6XkscqfC
# data oh6brQtHASU2/qIESpxR6Q5Ubzusee034iXPvqrcc+dsoyO0vMB1x8Np7Gi6x8LbypsD6VsFjrws
# data i7c1NTuqFLrXhR2KAYbRJbkscF3gNIqxnYbRZZWhs9tXgrWL7Q9mlcMwh03NH3KOPHMM6OSw9PBi
# data jvGKB9jIKYU2Tac9dUDzv7ZmBlpxG+fTNPi+/gHj1HA7hr/3l2GcLGBDAEs3TsQ+i3Vn+9GedaMn
# data Hv5WNi68H+19GcWTynwEnFB8ZZm3kAdPf0Hu47KRAt5K8cVl9h7do8EeXWv8O0h03vZJMxN4wnvW
# data s4lljjR2YPqLOlIT/b2UlHcx5Opg4B0DCfkGYL+TiLwB+EaYp1uG2N0kAL+BeDaakM/APxncmQMI
# data 6QfgBFDXnxAdwHmAUfDtT+D+ANAYbp8Fp5uSq6zYVrWdW+c3+Vc5nXCDmshq5rQyjid0fwh8fD9Y
# data 5L8J/gywyB8L/q1NjriSNdpF+2pvI0Vtaf+1NIRjRrdxf2d/MyN17NLg689WM7b/c3zBV+5G36W8
# data VKqss1NZpgapA0dKmvcBO5HFE6DTXkRXyWm6glJXrVOjmJFrj7J5IKeOAqXgO0Q2w1JI6Xiw23b5
# data ebl+CfTqzSbHvJONTiDnbrTvKB0C1OrUSBiFz+b2zaVLaa4F9J31v5XimEQZ3Wjf79cUC/NLQddo
# data /qNx0vropHnzSyYC3XfbBvUUnkP96G5PoB60BQb9/+7BfBaWvt/gKA4Ce+cYn++Pbb0D36Jr1hwW
# data 8nxGf3vuK02PbeYNbHsmh2X/3YBUoG6yU8H4UgVg0U0F4MfbUqOLeNvYprl12CtqDlNGCSmHlI4u
# data tf+mzz95/P2ngLShVYVCyA0eX5/y8/CH9EFNqGHMaheVot6BsQ08rtAhbwXeRCYAd/2NxzNVPbbW
# data 6ke8e1aFGb8b3jSWxV8e7bHd4fHVroucvWWz2h9dCGtwlC1pkMtmtf/nAnKCSB32uQOt9b8vvM/O
# data h1r/u3H+edyrfN7jlealf4/ucvK2W412GX8T7OrR59DiBo0F/B4s2tu87VIj2n+fG1/X/6tNJJZl
# data 99EOAItQHCDLFmvJiL5HPdjQMLR+Q3iZr+xoGv6CqG9wxLBo/FWqzZVBQk8HNTppQdvymWL479gF
# data vsA1njfLcJyGgracrxhdklKBdHXMMEzQd7oMZOxhA45AQWOB98FahYfdj7uFHtCqQM6F6oyDyux9
# data Mbu9H/iCJqDPuayWQ8nRQilhVnvEhe+hxzI8C8+RsbPaQy645hf4etcUjCC+s9pnXnD6UERPjzsY
# data 7PJvRCPKv6scM7OFE3lt5aRHh7Mol6RZ4onyQ4tNr8GcfQNkdn+AoQDDAf6EuX4CwAPgq3siqnMs
# data eI2QbWp8RTBT6Wb8iu45bEvC/QZlUpRuMIzmCv6PBLHqjxhc2z8VjXePDNah/TVrgI6et9F9w9dY
# data CZtdnss+sg5LkRwkYx3uq4fjfdFe/wF0zViclK3sZ2T8XI30PpNHhj9vG9co0eIexh/RxOtU/C3r
# data G15EwXGxkHK48VQS4zP0IRNwauUPVocl4kYYzSPithwHrMFgaP0PVnlA4eA+2Q4lokMvdxbwJMAj
# data Y8G7D+hr7It4H/9spdRgf8dI4vrM+COHe/p9/vzd3S3gN/dB9E1uabrRyhzFtQSFcXskrr75s58B
# data ded1eeums/bf0flbV93Kza/EZXa563DXSKKNjaY5RhKv73g3/xMc3nGdZVz7Stp1Xf5/5bOw6xav
# data IWteiV3RVflXrKorTSfxe8P4ZaNMJB072BgfFk/3oIKANicJ6zm3+O0k5pXv8ZxTtYHxq4K6nIqu
# data 5BhFM9RB5OpiXPJKqoAuPJco8iuCVF4rz3BRr8SNfKV+YqhfBpn7SuygV2LbO2/xe0noK7GOXQqd
# data 2E9lIFCvLBL0SkxXZ6D+rVfwp514LzLHv0Jv3x1yDeiXLWnLEYuy+5f8YHVe0pfuETn/tUdU2SPT
# data b+dziMhvS/s7ZT6v5PRDZ5je+xX8m06cPzPLYCxWBnJeYYyXczH+8qj00E0+Y4J991Aa8HWMu9dN
# data q2iJYwxpjQYefsYoPTqYvrjN21RW+55kPmeaj+m/skp3fWV1DFi4/KqZ1HzVD/R9ABbkYgDAFKOM
# data uIMrAdgJ86vUDXRhcL8A2AuwHSAE4C2AX38WkV/64dzqo7upTp4jVi+Bv1vpTNuoC0pw09epM5Ti
# data WpBHXrExbtV3rEScO6fX+1ntzYs2TqTur56/7E8uEFK7sG7sKfUqXXSCAu9F+GP6wOpHand10Ryw
# data IY1EYeM81PhasLSfLMbG2S47sBq17Nht3dqEHP2khEsdZHbf+yuHTY2R6HUxP1jJ5AGsE+vB7lAT
# data yAGo2Ss1xn7fQlzeWj1F/QufEezq2/Ewetg/+AzGXUH8SLdk5Qw6//9pFfX/J/Rpdwz3gHRLY5nJ
# data SxPIWF3NshjA/vxzibgbX3t2FxfVaAaLu6UdRTWq6LULjFzyZeKlGi72B21+/FCmsM1f2nJRPk5a
# data 6xOyXdkOLegTnVxd2BYjlfqJahdPHxDyJ1fYFgwYUzt1uk14Q1iUILus1Nn7qbxDs8WbchhZtb2v
# data 8PTyn3P6ssFqCdtrU/WmK5fdwdNSbK+n92JjvNp/HjM5PjpGjWGTIfZtGjsVYvsYY9X4vsLSYcuj
# data x7LkcK/to14RPQX0pvf0e8vVy7xFbQwTE11nxC9e781Qjr8nmqhgl0cjts5bQcP79MaqJQHblB61
# data vC3Hgnp/Ooul3cPfecLf+OwlF6cDn7gvcfv5pYbfYsRvYqMruLXe0toPvB1qPb0vGMZ7lxiwZde5
# data ZYE3L47uIq1fOz77+SRHaoIlKiYZKCKetuJOzw5lnzs8WNNjWAcaYughF6dAGVoJuZtcHatmIG8L
# data paHXWINVLA7RadzFd+5apf65c+ZTWgqsPqUeOiRbyd+LVburbDb+yR9qonhDZYpuE06DO7O7ygex
# data Lm1ix0tK6U+r1Kih/KYhioF19l87ngR81/nBzYv7eDFZ5u1sYDztJ7Nu9aLukqHBUhzt93ig1Wzo
# data s3vBNN69Vzy89cGDi54+fQzrfBprV/sMqF0OGlWZZkzteB/GsMznN6M9L8jZv9eWD/nV4hqa5Bq3
# data Zoajz51aUWEUvnygcpszAUz2Y729vS8BTGGK++E79AAuXve4FT56o7PXz5zc6ydO0iaVlYfq7uD5
# data a0mbSH6fdZgUTmv1A+hmZx6gPdmHZ/qcDP3TyJybD+EnIDzPODaB0YoqGhKe6ojPIcOpjiUhFR0k
# data ad9PjHaLz72Lw2qZEft4ZzcJWJfic+6szRb1xJNlaL5vCb/hrmIL2Hzu5Zcza+Y9e5HKZP/K4e2t
# data r//c1T+4VcNgjOOd5a2zRSLMT7GPd3G7y+ENsa//dPRXtmpEFR2a2fI70a1vEjGmIJACUvV1+zun
# data dSats0lsq6s4unULkWCsP8RCir6QwtWtnJN5LeScvBZwDWrikbdoCNd6+XV2OLu7XMrW6ciYIQ8M
# data wDkzlYMeFevO6lC+MZJTarFPX+NAT+IhLsI2qdm7VnF/4COLRTBXmnrkwDVwlOkMDH6TfcQrNCHq
# data QaATLB2mjCYHh4AM6bVdeiEdLr0P6SZ7s3R2pSPF5vbYZ2Tii3Rl4E/MFPTv78EbT+7GMfS040Do
# data +T8eoG+rkPY9SHv/TuQwBRsbjdh075/oDEzpwZcKFSxpHQX657/oN2rhm5nwzc2/vpn5YhfoOsvV
# data jnWUG7yoVP4dMGbi8mh7maoX+C5gEefrfcVwhrYqaCyezwQ95x621F7/Xts0IXcXyP0p5SeuLzy9
# data pfR3R2ia4Eumz7xlRrxp9bnXWPrSCLS191fuA2+xUQShH3r9yd3lJRp7Ptbn6UopzafxuZT19ZYD
# data fwgJ/cagZCXAn5Az9XtxkyOtj8Ur1R/6tBpsto9a/OhrDq/BnLfcZaaujL6H8zYY65pRLmEVesoj
# data aX3JGPx9xWcG++/l2GyJLbesJN59FKQInMgSD1ERUwZSPt1mi24hnrizyOT02jRAuRDK3H+AZ8Zu
# data vhBpS5R3jXf5vRMcusWqAjUTaNf08Dwp3t3OKHcXykyuDgFuwRu2wd8Ow9fw96mBjGk1MKXDgJb8
# data YX74QjmQdoI/aHTiUDzZSrzrHqCN88hIb3K9QP9/jPYyHXNflmXgFLqXrXC8Qd+ND3mdBakHFNwX
# data KTg9I9TpUQRwOHe5vJthMtWMj8j4dgLxEyEFTvKok3bLD01ULVIT32cPikIlDyXd8pxJqnh1Myfv
# data lsaXAMV3GAOhhpeaRezPwDmHDjmqbDIGqKexyCUTwXo3GfHeDH1nYw7SRkb56yxowHxY1iM+qABt
# data U4nxr77fRTz+xRM3XPENof2A1u4Tw2Flcy3SekPtatbN0xvKK2zup51OX7n8wSqJAO03sNc24wWe
# data 1xVrIQf//3CjzEvqky+/waKU29Yr0aKNpqD37webWy/j65HZ5b229b1v6O36d2s18e58QMbZDPRM
# data a1S2WuLTZrxjFU+qH7J8+KyxjbVj1KILnlDiYBUZDRKgSYKv2jSKJRI+aJPNFtQsYR2jnTwZsGOZ
# data IzZbZZOYVajxjB5zlIz93tA/jYz9lzEg+l8gn2RBflaZptqCvx/yFvDdIIA+gusmuKMEd7LgigXX
# data QXAHCm5fwXUR3JGC219wvQVXJLjugisXXCfBffnfzPHxq2eRUTGrk2eQUV5pE6eiEzAN/n66Lmkt
# data OIn4ZyX8+V2TCbCXPKmqIVbtlT80u+orNfXX9tZXnq6v3G3Sauuv5Zh2XKiv3GbaUVKvP2bal87l
# data 3SDm/BOEK9tFTNtruJIzBMBSfoqYD+7iykrN2ovEsm2/+Ys8Yio9Bv+IpbrKeqKiXp9FuGtlgs96
# data qJDLukRMB05zF44R055zXH4B4Y6dRMe084x5WwUxHSkyX9hLVBEk7hNiyTiOGXM5lyEDYtGftdQU
# data Q8ZnLdXVBGqNlSeWi/DRgW3EmldJoKLEnHmD1FedIPWVu4gl6zykywI4SFYkxsQSdUJKfCr89UMn
# data acWKhNiEmERiPlJg3ncCKp5rPqwnpv0nuN0Z6JhydNQ5VU5M1V9AFUylpyHVXvMXlzCFtSQXwiyX
# data igg45mtZxHzhFIZ/bNJWW8oukI+5i6fRfXI9A2oA3V2dD/690PU5AIeJSV9TX5lPzJVl2Demap3l
# data y53QdqHFgP8XgRjT7i8F3J7SuusgRfYUma+XvExZdcC0o9KiSccuNGs05iNf4viYq45in1tP7Yde
# data uQC1Q58lU2c+vIuYz3/J3QCs7BJtbW6VKTuDcBmXTadKiCX7mKV8G6m/ftq8/QQxX6wyb4d+2aMz
# data 1RzBypvyr8EAEcu+3dBJMMqFtNTyg9TJ13DpJcR0ptoEY2A+m2/a9wUx7z9kObmXmK5rYAyJZVex
# data 9dwNYqnJgjYQU/oZyzUo8ip8fgZqVWiqKUEaMh+7AR2QT/M8csZ64hw6tOJHzmDnQghi4CAGRGw+
# data f9K0A8jhSLVpH1TzQDmGmzMOYP/UXzsP3UisVdvNhTsgjFiu7MEAi64EHfOew0hndofbdoEW+hcC
# data 3/+FWI8UvUTOHH8lJmOn+TyQX2WVtTCXBh849D9GkHC7d5lOX6Jh4Cu/QWtVuct04QgSKzoj1xF/
# data sjwhMQFh+shU+cg4uSk7x5R9zv5XjkGp8hXrEhPlZO4S/ykfL1w0L+r9j6PmLV5I/O2xBD8aGfff
# data bJTvkWBliCqUnRMWHhE59+135s1fELVw0bvvLV7y/tKY5bFx8StWqhM+WZW4ek1S8qcpqWvXrf9b
# data 2oaN/hMmBkyaPGVq4DTyahUIFg59moVdayrLthRpcBabdu8j0B2WMpj8Z2rMlZWEcpNqYk7Pst7I
# data Q1Lldp8DIs01558n9foC87YypBfrkUtAGoXWvHPABA6hU3/jLAQAUR6xlO0jkIXpwlliytpnOXiE
# data JG5ISYhNJbFJ6+NTSEr86oQ0kpiwPp7871vxv2/5f9s3zo/EJC5ft5qMHDdtciqBT+MSkshadfzq
# data eGjFRW7bl1B+hlW7E+j1uPkQUNSFvUjSdo5GuUHmdcFnuq6nc6k6A524TzDMzsnQN3Lc2NSR62CM
# data qAf+h6yAd+adILEJcSRuXUrM2oSkNSQ5JmUtUYzz+5go/IB7ZJLUpDUrwZNORqaOG4ntj4snfhP8
# data J5C4mLUx0BGp6xLXkuR1ywGNp3mT1ZCfqfwAt7e4vvqc6Qyww9KLyLRhfEy7ykwHcgAnnK4C0pjy
# data MwS2bv5iR/21TLJ8PXy8NmFtInTsurXqpBSydkNy/JoY6I7UtUkpG+x//WJj1hJ7ln9o9tD8q/JM
# data F86ZLmSRtTEriZfcxUkoSxALpquXKGe5dIzLhiE9cMpSmCkUaaeglwgwwAPlxC43uKrr0PmUFWdo
# data X4oSe8z+cuBCxHw9x3TmAHayRZ8hRFk1u3G4TOUHoWEw8y9ipZAEc6ooRWVoOW2laUcFsLcCDuXF
# data tWvASEz7d5oOXCSp8TEpsWoYyYL6ymzLjYOEO3+ewIgkpK4lKTFr4pJWk1g1jtBLGaKIoQTzF7p6
# data XWpCrAI6Mf6VwP8FXb2exMYhSaxNWB2fGL9m5Vo1SUj9ODklfn1C/N/IipjE1HgY3VQ1WQ5F/i0h
# data DuJx2IH6VydPihk3yX/cRIhKjX83JZG6H6+jnthV65Lf/ctnDwQmQPz81qxbvTw+xW99TEpCzJq1
# data qRASGxOrjvdLTEqClCRmzQYSl7RuQ8IawfGLAZkJYzz9FVxgSXaG9yozGpnq9H/LtzCpnx8lLz91
# data zJqNWDfaY34xqSl+MYlr41PWIBlvQvoZmcod3T4SK4uRa5JSVsckJmxEGp8weRpMo1T5y3//zTQ1
# data ad2aOMw0PmVl/EvXL1W9bsWKRMQFn9/amIREjAYmAtnjEPqlYMECgi5yBT+cjankv+zi/4WZkpFx
# data TjCtoR4k+N1FYR+HLpkfHhWqciKe6z9en7QOxiHFk7z38Xvz3g0JC416tS/HTZj4f+zO/8ue96eJ
# data TfpL9VVnTDf2Eu7LQ8Ry6iSx3NAT69Y9xHo4G2YqyPzqgvoqYNJVh9HhMirhHzg67vxB+LrCtOsk
# data FfGgOYBjyrI7Z6oJV6qhkr7ynPkEzPkLp7nM88R0WocanjUnr756HzHvLTYVpQM73W8+dsaccRAL
# data MJ3O585dA+UEsqm/Vkqsxw6Zc88AQyk31cAc1h5Hx6y9AQoOMecWmU6DjKjag445dz86oNGYsvSW
# data GmByNfmoxaFGW1kMSstJc/5uwPaZc8son8jRmfNRp7mEHMN89SqV+Dl67vph6lwtItylHFToirYS
# data 6659powr6FhOVVM5sOsQyL2LL3WJPaB4VG2jusRFqktAAOoS6JRtp/L+y7OWHTlQy51UQ96js17P
# data RsUDVEOqiWh2m0svE6wUOln70LGrLlS5OXwOfcXHhTBUSFCjgQBwzPobOCTmzOvm3fvqrx+1XC4k
# data 5svFwOeww05fggof5r7YC6wLOoO7sJtqVYfzTeU6HCnL3u2Q0qLNhL7YV18NKu6BK6asMi6nnJh1
# data JyygyFvzQOBdRW2pXp/H7QdZUZPOlWSaDmRSHQxkuF35JMEhc0hM7EoSqkI9DCV+5Px588mq5KRk
# data EumH3gj88wniIG/Ml85w+7ebKjNAB9jBgQZdeo5EBasWh789fyF5f17wwnnKcKKcGxwSOT/8nUii
# data XLSQhL9LlOFzlMHvzCHzXmrtoEaaarahcmjJz8eGY1VMB/dweahxZELPAFkdgJpSajx6GLVJVCrr
# data KzNN+zIse6+AL9tcUQRi4xB3PZtwu7ZZtm9FrR58BJQ8y0kNtPAiKHUw5rm076G9oAkr57xNlq9c
# data TSyV57itehjVreZMUFN25KNebdpx3nK1DEyRL6iWl7GT6sH79uN4Ri56j6xau56Yjx+pr9ljPlaO
# data fWw684WlZgexHNbW6zMt5WeJuUxL6RVm4sEi81UdjEexJfOAueIqCiT8CloJJhpILJgFVdx2aMm1
# data LyygonD7M6FLTLugprtOm3aVg2izy/1K0+VzxHL5Mo4nYldBU7u0A5sE3YQDZtqppdi1Qsvui1S5
# data ydFxZw5T7S3joOnQXvgLbPhlUG6BSaeDxEBFuy37dwNdo6oPfY1CFiav5cgB6Ec0C0xVp0wFl9BO
# data 4PYfNudDa3dZamB66veadpSbtDes2h3QCftMp0tN+7K5/VpiytBYt4Ghcu2gOf8yNSeOHMDPwfzg
# data 8g4RU+ZlND+suRWmHbvR4rJsq7bugplceJaaj2dywISAgSowXwRTbutVarnsOWTeBj2ceRYd4EZA
# data HhB33lwBDOKqDgPtxg1XUUU+idm4kUTgH8uRfZbiGmKq3Ga9mG4+XEaUievAbFxO/5oOHTZ9cdK0
# data fweJGqUkKaOWE2VSamoMaPFFph2ZmNqqRQMYJsXbJD4OiKW4GNVB65krloy94BxCJyUmmUQhBM8H
# data qzRZDRMkLCE5DJw5weFIg1wmtPVkNdrb5oovwLIjlt03IJyYL92AcrjdwLbPnTdrjplyyqjieaoC
# data NS2YVXPiVyM9IJ8/Dc08cs5UuptwWq2pdBfaftQqupCFHNx0+jCaUKFrViYmgLIRL7iLYjYkgt4X
# data HAe6CYlYl7oW1ILQOMVCdXw8qEBEmbJuTZLi7ZiUVAJ/kkBlDUlKjEtOjNlAghNj1igWxySuAg09
# data BNSkxIR4xXzQIknw+hSQt4vjU9cmJqyIJ3MT1qxKWKOYH5OyirydAApVfKIiApQWUHXJ3Ji4DYo5
# data MStjSFQCqAhrYogyIREzCk2gtUN7trCI2rP5megDrko5bcZFdCDacmoHTI+8+hsgebKv1FfiugMw
# data wzwCrLC+SlOvzzBlaYn52H5u/25TBlrIlWgxwphZCw+aNcXUVgGjNveCGRRIy+XT9devgNV2ub7y
# data GHJwMFC44iPAW3aACKqv3GO+WAHkjARrOV9AzAUnTdoLiJSfAr4OBR7Guc5dRPmBZj9Opr3AGEoz
# data TTvPW3ftx2G0FuRQi/msHv4RGGwu8zoI1kvmgoPEUg41OYMTDYC7eIZw289aanA6ESuY4jsyzKdK
# data 0SSzboPJvO8ITE9sjDnrsLnqBklJil1FovAPSDXr0T1EGb8hCRSk5XaHKz5LyedSDljhwO8PWnQw
# data d3KyzPnHkPeYKsoJd0RbX1WOpirOt2OHQIMwH9lhugZFHC63nDqN876+5iTo3SZtIYi1bTALLaUn
# data TRmHUHpDzesr9dQ6353J7S/hDpbjsgGufoBste46aNLBBM/PBIoWWKX5cjouFdgdYXXDjrxc96DJ
# data /gci2OVCBofLkaFZ866YDu+kjHEPkP4BUEnyuF1fmL6sAY6Rbj2WZ9kLPZ1zsv7GMWDKhLuSbdpR
# data Scy7rloy9pBAf9RsptG/5soyNEio5nTqZYF0uUVYdfkfizPUOXsYeQD40AEM1QJcGjhpT7j/hCX9
# data Ipm3cBFJAqsC2CrKL+7iZSrd6dIQFTlVp8zHdHQlorKM6iRn88CHkgCMYpTFpoxc042rUCOgkQum
# data Qwes105gey1gxphK9cixgXyB9sw7vjQVXUKCh242ZZ4GX5Fp3zbT+R0oj2AAuTNnaLbaasu+U9A9
# data Oyy7Kyx7KqjA2EnljnXbQe5LDTILlEw7vjR/cYB+W7PTAuoB0nfeDdP1a8Ry/YuXGhS1iumKH3b+
# data /8fXmcBXVV37fx/rCArOFsc4B6nIoCKKAyAiAufmDmEQBFMSIAIJBgIEsN4k3MwjCSQhCYGQiYRM
# data JJA5qUPtUzvY915t+zq9V3PuYK32ladWq/b/XfvcQLXv/T/c3OHcc/Zee42/tdY+l45Cf2GRPlDX
# data GH4XOFGplac/L5h+VLyyQEV/6bAu/BS2WsNlgWIY0tZidReEmkFORRn+GrBrj9QaAo3lmNmY99Z1
# data RgLwfs04337xmlb7aR46SRWzLDuuS5R9g8IUIae8hgdiqbMKm7G4YAWiPtARwq1AlD+3NFhUbeVX
# data yamWr5Rjo30HeZCvtzBC6Bhqmz0smosgAifxIz1W3hEVLG4J5jRYTeliTJh5sLUhdEDPh0OxesVC
# data D/pz6jWZHEMfJTeFmvbK0PFuqbsFTg4HUk8JmwByzCQnBKvKAtlAgwIQWagvLdRLdC06QWAOtnfj
# data HniA2oHXB61iL8/iKGBOoDFfvEYoMzNYXhwszFT+/Gx/V32oC+/Ym4MOaSpS663+Hv2utczfnq/1
# data raueFcgi5KUkSwqD0Bjs6QpWwsLcTH9HKfSBcKzCYr2OiiF4BACvAI8K3A55x97ZxdSPBg+FIbi8
# data +4O3RO1Vr/aoiL0Rdul16bJz70mOPxqqOnv87HuOR8pZWgOrOyxvSxhNWWnFaGBXGE1ZrS1hM7cG
# data T1mtvSKfUFrJaO+QOP3QvsZQf1n4XaC7xX8sV+zC39DmBydZOdmoV7CwXV9blcthFWw9FDx+REzL
# data X58TthpmE5tqGVDBpk6BVMHTFQKwsKFQzWn/6VNyffiddjZV55xNoIiso7xdSuyFpVZxrbLf6WN4
# data yYp+ZChJGGHi3OeFUxdMXTo1Ivxqv4Q/qYUL5O2CpWrD1LipWzjJflUb4rZEqGeekT9QTQqvc1dG
# data qAUxxFhewNpmhLJtNVA4DFJTdklFyhL2AXlnC40UI1xvsXqOckhexLmPfQm66BYgHKpv1S/H2vWL
# data rsaAkcemaffqgl14qGBPk8SSikMyAHGCdzpbK9wfKD2lT9yYmLwtjvPaZcqY+MDIgK6uaQ+pa1na
# data QwaPd2pYg/OUyrCkTDUldmW4RB/s6Paf2q8Dev0gYFESROQYqjwtb+pIIKqarNTTxNNQaiZ5J159
# data hLAMgAiSRop2E0IE3AIFB5pC3hwNMdrLJE7Ki5Q6W8skP7UGaySxatyH4+wXmMXXAtUFaUhqUl0V
# data KJXKeKbVN6ACR7r9R7Gr9gHpmcAJyyfeIRWhB0prgmkHdXZRJt2WdrIWwTuBxlyloUCaArlaB4hu
# data dYPBk5huW7blI/5l9QSyKwCIZQRbbacHajmYMdqPqeQVh44RHnJPkMipQF+zzuLIq0sHRvukxNoe
# data 3F8RLhqGfZ7+lJFjH+y2X1r0C9A0kNumPdOhtOChVA38cQ2B3KJAbq9d9UX+Vb2wTuq/sCjYuF/e
# data BUYGdUE4u1gfHy4MDJUF+ps5o99GZuTNxVLzJZ7wjpVlWm2cX9ccON4vjQPJefynevzdLLC+nigA
# data lu2Rwh1C0fG5KF9nR705ZHvSzcJi+4h9VdXybeBQptULtzsySHu05KpykVJvsLhSig8SUOsIcb6u
# data wPCQtmZx85V9/pJ8QS3BrD7LWxNoa1UQY9UUAHOUP61GKANNwyOWy8UtfsE+pUWW5GUVQ6HmJny6
# data OPRQWZ9VBxpv0TN7a4I5rcED2f7sTF08R40DleUsg4V1WU2sqKTZKtov5ZLAMN6shbCCNpwctvKR
# data Ql1vIAtOVBwScG+V7AtUH9WhjlFEG4YxIjzWkUHBNiSmoA+y/ZxANwpRcpJIqov4gjfALwd8ohdi
# data W1IckZde29JKNfwg09VRoTVPavLEWq1PfJIeIPniMdDhUJWujAxV6bK97pxZvQ3hIrlOhzHeQcGW
# data nQHWK5cV5UvhWeYJtp0MF395N9rbPFYJ1uXl8Ae72RD+YDcgxj5UZTObKLH9Ltg+IADe/lZ8i82d
# data sbM1x8Y+6BcJtWI9ukKsqdOH/WWndX/CPqczN9yw+OalWuZ9I/79rbqRpEkYOye1yO8FCp4YHFtR
# data 6ilrUIw3x5+GzwPxHATfH/UGfcCVzNP+aq+cHDiAT0o97S9COkVF/kY8x0nCywFplAbbcW/l3Zqw
# data Q2VgDMEZloT89qMy9HTBEmWntY+z3804e6Qu/G7m2SPZ4XdWUZaUuqdPmyaVswf080z9PEM/wx6p
# data qAu29PqAiEGvlzQ4z+rrQh3xvcquEdhVJxWsJPcs1X3CYrxHb0Owu1FqNoE2TjyVG2zHPzYeA7rY
# data vU5YWRFoEo5W6GZPVoZ4r5Bvv1XUKOVBSTXCsrG7AVJs6O0NOwqe/RVt4ayLz6N9R/CK4jte7SFv
# data toZzX+2xRtJF4+0ulDQ8AjUwMgNkVICV+HO8/ipcbKEOZDWtaACXZudqjSo6LHVPe0C7TyBlHB0Z
# data T2cJ5gxV5Eun1MrP1C+F5SFvjRQheNEdoczC8Du/rxZsqxLiN2zcvi4xKU5t25y4My5WzYwNFLQH
# data Bg6oh8be2C8y+OhQgfQW09okWbI/hFNKPXZprVVcJO9sCK2PFR4L96L8eZna4DrqAP2hTLIncqLW
# data Un9pH6HUjtwSUzkzJh6uYlJhqeizvLB+uBlKVFJczDrdl/L39FjZzSjaAWns4qqkAuYv2K8Nue44
# data UNNfPSJOC90LkQFZmUd4Ec+BGw6/I76F35Gtgniset0wsz+wLNv5eFkFEFNZnT5x94GWGnnBq/ir
# data 65W/sFW8PrT6D5M8ADDQJ9ysv3tA4INV1CkOyX+gWw7goQNtZVZFU5hZ4Z64xjh6a4HmlDZTfYzE
# data tikz3JGW0pONc+QlONIdBjSiJjagkXLyusSEdXFJ26UDJVmiNKIy+6U2YC8lE6WBu9qb+pqAPV//
# data gOexP9vAh2xRJSds3Zy8YQOaEbMuUWov6/AQZVLU5SV0pFUjowgbGuHMhAYbSYkRwkXJRiX6I5FT
# data RRgl3NBqc6wDXZdpUtt1qcE+jEkFs/sxdswutB/Nzc8J+wQsO9xIwy2IPB/QzzP18wz9PF0/B1O1
# data LgVHDuuX4w3BVGJndrN4FHkZbFczSUWw13xpzpFz+QuagvlFoibpTepBPcgs/fyQfoZlYqcjZWpj
# data 4tb4dYnqaUfUovkOVtstBf9A0wCZsIYcOZ2Bkh7xETqt1gVg9CZQlA4/pSQLxsIiiq2GtFBls6RM
# data VkMWD7gi8BFmBNOHxA8d2ifpJB4BmoCbVhEuFYhTmBMoPgTYCPc2dF25MM+f1ew/li9RNlQN2CpK
# data 9Z/yScYlJ1q+jtH+Vqu/UOCm1VFutdX6j2TpUmtVU7B+xPKlS698dKCe6D3alyu2AxCy8nt0AXno
# data eLCiT+/IqB8SXS5pVUsTX4jfniiFeanqjI60BdIGpfSfLklcPrAp2JEa9OYReVmF3SVo96dX+U8e
# data ZdX+w+Sv9X3aqDOyg6fqrGOpKpieZ7X38ezPrfdL+bajEGcbaK4OA+Nwi6ioQAU7M/ynMvwn+/wC
# data LoYLEEyoc1CMWNTNaq0DYhIQiM2AgBarsxPIpWzigkMnAo0DwoVw0UdW1OcTljemEgXaADBqMfTC
# data BImg/p5yf2eHFklDqmS1Au8rj7C+scXqjEhoz/ORoB71nwQE+bKFWNhYh7s5WOU/ofNgy7ufRB5G
# data 1FuFPaDuemCj4K4jaYyAcyPEojOHgiNV+B2mQzQid8QnbrG4HCqKBcV5cXZtdYGqGrkM/QkM+KSD
# data bWUdkkf9kNiYVFCr6zXe2FcoZPgPNfrLGyU6+PelKiu9ULJ08uIjPTqhI4OS+KD7aDpienVHC7Os
# data KZHdSChE+DwhKb9O+jfdRzR4FM6DvYcL/ANII7U9kNqCT9eDtOpCvi9bMGxweNifm211H5fwGUTE
# data ZDysDf0a7c+QAiGptEXobCpX0pGqH9SbfQpOSqnA7rPJkFJOALP0HSV3PiZUin8p8+nKnO7iibYd
# data a9OVs+ZU3LMIJ7OZxUo/RiJlus8uJTT7j9ZrGNw7pJbEbNse8WQMHlP3GzqhJy+DB3NojWrr85eX
# data WIVlo4N14rnqu3T2hFvbNwJ7lWi0FG+KBqyslrCtSv21KlvotbUXuMLVEvEx6qKMgPjaehS43i6Y
# data CNlns9ZQ/Uggd3B08Ig2EJz+SJWelqiZ0RGqJGiMlMs6Orp1YkaefjIVLUjXGONEk2RJrcfDwpQO
# data Tk+75lZ/pdRfIBSHC8lWXaHwVnzT0QYNx8n1OoqF6l5W13RUl/L7B0KVXh3AyE06IDozmwyDVPpw
# data qLcGrBWszpasQxKPhrTRPjK5g8WyyjKfThAGGsUQwSoi9VBzqtgLqi1MwGv5vQUooAQQ0jDdzKkO
# data NOCjMnKs+gOSVYIU/MekmSPr79D0hspHrIyysN0FgASSrH69WSvMFHeu28HyoarGGvadBYPShg2l
# data lqBsY2WyLBl/dLjS8g2EW8oydtVgoLrya13hMNl221gGLjstSZY/vcsmR2fttjDrB/G54ZEFuHQd
# data EHpGycSB5qLIVVZJqvSUAuk1UiSvlM5BrphVS0Uw77RUy7PKxbmJg+rP1aX/rE6mkWZpeqEMjBSL
# data hxSIINRcLIp8/IQKHR2xDjTYJ6oxmhqDR5usknrZ7VMq2/OOYHDh74bbpEQ+hD/LlyomVhKu8PTm
# data yLxD4MjUTPGMeAMAveB6UXuv1xo5xWlSkpCmV8iboXtfmHN5KacKUzgQHM5GM/0CbLWzGqMLZcrI
# data D+T0BTvJ16qykBhaypRaYmktdodN7wgkry7tRNcCI9KHqCW+WnUttrcqlbKubePS6NMi0AD6dJey
# data VwToYF7ZAslKR1r0xs/uI6FaZHSwFev3t+WK+7T7JQhAKLCjgq1wweITgTqcW3+R1XNYVoFpgC0D
# data pVVi06LT3mGxBewmONQWrj/iaA9Ka9cOdzYV2vnr9CFMhtWWivVJWo8jlDzFVjJlh5VAWXcgN02S
# data SUn/zpZJbRMIu8hnYlIko7f6G+C1ZF1W4Wl/+hHdPBOXQOqg4URRYyitQUl5b9/pYF46Jk201w3U
# data 4SxrpEJj6uoOq79RwBrqLMUI0kCrsE9ilF328R/sQF1B0AVWcQMrQv0t2Sqly52jgw1CWH9OcLgv
# data nE0K9j2aZ9v9Ca63Y5wKDB5kzIdmz3pgluzGk4wsVIGnbZUxdT5MXMU7ePMIfNLEsao6NGQasxl/
# data bz8MgN29Vmu5DC+l7IqhQGqHxEOUWnyMcDy9S6r1gE2ptvSXYou2BgjyDnR2hcrAXJkZVl0mHkNF
# data PzQL9H1ciLTzMKneH+zQV6QHeySxaQ/U9VtDB8I1N6nV4/skj5HtnFnVrECo8fcexaE1W/sRfke5
# data VhZMKr1LBb1d0jgOnjolkEbKsUXZVmNGqK5ImrWy1bfrQOjACItUgaGT4DDB1R3FOvJUNRFSrLp9
# data nHYai9Iba8k12gslqmQNhLOV7labYg3o8Oz2xf7WOq7imRO1yAsGZkybNk2+CuQV+LN6cJIieSmn
# data kLcCfoL9WHphM6OEKqTapy2tI0N8niQYvQV+r6772Jth/NqopdRoy1nwcWmNGC2ha4zgqn7dFYGb
# data ehMeBAvi7OmSLMa+QKpmgmU1npKdpwQzQUZth0b7sqUOGaoctmWgZM/BkUFghL2Jxuo/oLvsvb26
# data 4gWg0ZEFBZEoIjhb9nT7cq38Kit3P04ol3NmzSAZ1mkRZoShB6u7g9WkFZkHrI5heWd1Z/pzq5Td
# data iQvDBZs4bYFDkvL4jxT7DyP4Oml5iMkebNcopqAm2OETVnd0Ipez+ArEoMte1QXSzpT6XXVJqJYU
# data paCFzD1Yekj6WFJSzzuICpBUNY4OFevT28oClZXKP1QeKGjz1xAaSztCDfWB0n1ifrA5VLlP7wkc
# data OWqVnFShoaJAI5bZWBVMO+lP3S+lfelohWqOy9YIq7XCX39Ed97qD2lRpR+1hhr8ByUBLvBXNEkn
# data ntECtY18gKZUvJjuw+YfEBfSbzf5OElabG31Vnm2btlBZP8JLZzsEiKCFDSsnEpwoGyqDg3ss9pO
# data h473hfurtuhks0B737nWGVIKFnTyxl85GN6LCVLReYN+ARfz0LtN0o/oXnRRo//AiaBvGH3slvZv
# data lyDrOouUs6Zf2CnoM/xuMMfuIhfg5znQKnlBjTQna0NVGaHSXOElDJCTRgcGgt118FGqfFKQOyLk
# data 9AUKsgkTWnKVTVqU0mMsI1iJWYu6y1dV6G6XHszXrcVR00AA0YXQ4SKCabAAumtTrSZfYKBbzguc
# data KA0c8NmCztTby4qaQkdP85DOKSfJeTAwMNBG0ifQx3+0WIkfL2gLFDXLWiTXkzbnQFuw+7DIm1XI
# data DhbkMtp7WJo6cGq0/1BwSLakHYab4Y64tB+qJD+XPm1geMjfBZBr7ZG9Wr591mCNhuS5XXZmqtt+
# data qBmHbbStRzheztliu/5jnaEDVcwkG26YRcu9IivUOxLWqGD2sCiL1S9O1Wog6W7KtUry9YrSjvDQ
# data tfPqevmM85eCXncHgF2FDpWSG8r9A005+KCO4PAxf91+cGagFM/Yq4jmeBHx4xKOagqDnc1jEKav
# data WmNdPGJGBRpkh0/ZTGb1NgD/BZeRuujSTDrvwtsf5HxdXrbPF42x8g+iy/6a7nAEru8SeC1lgtoy
# data cLrdrZU4L7AhtUX6YuLoy0dA5sK4QOeQrl/IPhybs1LOb/TnYilpJzkpkEVMIF3OK7MqG4OFeVK9
# data CjU3+Q9USHk8VF4jrVoYRKxlptqwYdlbySxf/egwGpiqdxGnDUhDuFfaOgEBBf09BBpJDv11Pt0q
# data tjdDDBRbnbljRQ8MuA+00V7qL08js/DJi3iAcvtg9onwd+Hz5y1Y6TCfFMmFBiotATxdHeJd7c05
# data Ee6d8eu3S2PTbmJuiNsiDb+zn8NNwHOf7a1B0ufOkv5llmRP0i3V4EJgFQFcbvUZ7T8gnZknn2Hi
# data 4Gk7767KtZ9tDCmxaF9vRKTs3xgsCWRnTVZPxu/enRIhz4kRkdiGbN/P6Z2sMOLgSKbkJyjBMTxf
# data e7iDeY4uHEEYt+AAIUo6mee+XbgxkYwxEj3FwqzM9snh3X6hyozAQMnoUIl6OiZh010J39229ZGl
# data id/dHJeiHpiREGsfcG9Piovbbr/36P38S+JitsSopXGbE2Pj18XY30Q+nbwlZntceIz4XZPV0vkR
# data 4n6lgKa7C5LJDOX7M9MEt5u7d8YnROArgj3pumaal81DuWJS7BH0rqe4bWpRmIbkpKS4hNi4JPvj
# data k3ExSZGuuC3kwXFJcWE6Z0yb/sDkMDFj301W7uRN8QJcs/ZbDXVqedy6jdviNttnLWSKmIRY9eTY
# data sMsSk3bKgW0xCXI3kr351s7IA7q4mCr2dDxbOvQCqQEDJ45I7O/ptOqaxeFzCq4iVNwiYCHYTayp
# data JjpIi0Dqxmch6L1YkdSSGyrsDlvO6tXJ06bNePBsgA1/xtMG849JS13K3r7as8WZ8DKXxO+Im3zv
# data /PmeZfdOfyC8a7+2mGRR2ltDx+0j/s7McKt4tLdFtqsCwYP5UjYJ+fb7q9s/Gsyyv0AHPxrMxm2V
# data 4vz9Za3oXTNJnp04Wt4KvaWwrEwnhkNdxEONWYfb/V1D/tP6diQimuDIwXIpwWRlhA4Nyy0CbVm6
# data TtvXj48TQ5DqKvlpb36wvZ7MCswpnspOFMTXVB7W5pJXpT+1nfaX5wmy1ClPqxwLFKYFao5pJ3Xs
# data dKC/U+9WrJKMtC6COZWd/UKJlBH6shBMuAlF4icwC4lm9Y35uMYiic+C5E91RET+40Ftk8J1b750
# data I+yahEZLh/xVzeRuwmjc8HDBqN6RUist9QFS1qwByJUTCR79B2RxRflyZxJJj+SLRGbx9mAD2QlQ
# data VGBpP5lrteWhV8hJl0yKTpDHBguP+wuLZA92IL3BnzoIfVIr0xl5f66tE8H27sloVgYPqdMGDjQH
# data 8/bpyoOu7Op7tcoLBbcLfq2p91cI0WKDEvlR26xqXVQpkxJXKGM/tHXKzTbl9bqi4a2xCo+dK8hO
# data IQfnQVwLq+CTz2g2nS0Phw+fvWVxsj1N4+jwmNI+GbclkaOVlaHqWoAdsSv8BQZ8v9ShSMtbJS3H
# data UM4WmeSCVpCznXh1WL4hcnD/wTLZe2kdzwgXr8MDbdk6c+qMyeHShqRlleUabhPvu5oFGA80hypP
# data B2oLwmXns0ux34jLzq23pa9r5eHvF3uWcdDe+D45vG1fs7LcGuojfanlnVAlgFO7V+xDRGwXZc8u
# data ctose5H/sLavnSH80ZMH0mukHl5eYmX0jLE1O9PfdmpyuE7+f9P9te/PXqS3PyltR1K6keZOxaH/
# data VWC2mwp7IclJq7KkwAqG1Hs1Qab1VlPmlG+0AqZYfSdxKFNsrk0JNAzIFnOdFgePNiHuKWfr/udE
# data Lm1UYDD+59wmGdlwn40l/DMtGKEuQIBHahusof3h4qBG3gJQBV0263qKVKIxaQjxnyYRKM/2+xp1
# data abheqPV7q9ECjRP35wX6G0WIWWXBrA41Y8ZUm7h3qt85FX438s7wOz3vnOR54GdhbX1n8J2hr33f
# data 9U7vO53vDP0s/WdpP8vTBJ4Ac2Z7Rwfqw5mmVZ+p+3BFpwJFp/V9nPWnQ77mxB2J4WKv/Q3+OFyU
# data 81ZbI2ClQcvXigDsKrXOyZvET9u3htrtCnTf7gYpqylVd40LUfQuubw3Hx+sa2KtpaMDdRAxFlyy
# data uuW2toY2BUKTmoZkhMirMZcYLR9sJ41DlbtCrLZcPIfeyapbMsH2dlJ1vay2Xv/hFqkych6+X3bK
# data 9NXYH+3SHSBn7JP9ffjj0BEE3D4YzGq2SmSjYV84ltYPBdL6dNsaRNt1QL4Me9P9ucF0aen4fXmy
# data 50sj5BrUINRXp/fkVOWK35Batmy1k6Q2XKnPbFeijlktssLMfr3fXjdaSGNH+3xhlpzVNr3FWbQo
# data N9g+fFZXZzyAGtkpiN2j/8b+LXtnaaClYrIMLjYz3BbKIKkra8MbSKHR7oDwZSizwN7jGI48dqtI
# data ipVyB5849XD1UTYH2A3HCtLuQ8NWfneEON2BjFDVQdv1kuj05wWL8mQeKXzyXNXBM6EOVQH2kRoe
# data 6zh3brEu6lRC+lFhmkTO4MiQkOvL1hlzfokA5WB6HiargqdT/WXHwzdO/BMuEUeTnRsYqP1HRKKT
# data 8oI2/dLdIjkOiblkLjwP6IICsHaUHNxKLdQF6swCEW7baUk8g9lYa/VY2iIH8GnF+9CAArHWRoiF
# data XQyW2W8biBhFxgkBK1Ie0erBs1WcE2zP1o0UbUzhXXQd6QAkDh0Kyh5c3dqTFGqkXBReEGpftf0I
# data r2fM2+smoddqO/TPx63Mo//siP1HijXD/6/vxxy1Xf/75qB6C5d01bLyreGy/zX8jI5U+3PqWNs3
# data rhXg0N79zYOVh+Gu3eb5xlf2zSl2DmojnHAPPDhSLuYznGUr4jcvkxpA1ujIUXfiZtwXgVlytdZv
# data nBUoY95aq7dNbgJtG7G/jYpJ2j7dfjt9+n08Zjyo7OpkaL/O3P2DR2xf5z9ZoeSW0roW2SRsd0IQ
# data VbCt41xXSoxb2v95KpDdh32H236yhbFoiAgq9hfsSLWGSnTZ3Wd/KYVju+woCabVNmIVD4UboOTH
# data nukzZp7bSmdX50F0oK/6LhsWVA4Hs6r8FYdxqsdAxlja9NmzZwlXpG4iqlXXaRUMCNjVzQdd7C89
# data OdpH3sAjNSJSvpLWRIHM0FsHKERMqZmopBTvqrIlbu0r1HwegOKqSu3SMvIl26/1iaZ3HBvrNPta
# data Zdt4ZaWuf5eGGxa4/HOO60Hphhw/8b96LbnZoS1Ve63RvjwGl7qnr1NSSrsKG+wp/ojT9uedNXu5
# data N2Gk0t6BKZ1g2RhRmCubKXX/5Ou+oDBfZFSkjXB/zb2E/Nn/2Lr732mqawyOHIYmG7uIVgSz+2V/
# data Udvpf0CLpBVgC2mkHcwMJzsNVeL+G6rslGdy2Mbt9PMclAuTpvcefO2QPzVXawioP6NHnWuj9aN4
# data p/7hzDFMZbe6hTf2fhFps+BMZM/TGLPGYsvJLnG9fchUh1cJT/rNP8Lir9PyjRFEFzKPso6zWKjW
# data X1EWKmnVNbdG2bD5/79+7C64sc8nGuUusKYqHmNQbzBfkBIJub0LRm8iag51Dn4NSooNIMcZ0+x+
# data XzhB9GWD2x6QKnt4A7SW3DeJkFTjwAmSiXCv9pyOnvUJU6dP95/sDfqGtUVW2ZPYNisbpPe3yk1Y
# data vt5/nOafF3uWOd9kHmcWk9JYRd1Br7SLlGCJA3LfnVUudzNVWW3HgsPD4pIC/X36gN6ZryREZUhm
# data R7TRN85WV/k7a8akS9gErBwsOpfJC0o4i1uZTnZGH8r4v3l/Do+NDmX4943INpEDI4CTrwlVCrrS
# data irZvPclPV7oLkS+bBgoaI+2N9chnc1gDmgLDOYH0HHKJNPvGQTyPNMcLWY0/vU/wWW+O1Vs9+dwZ
# data /9cJUvGoGpSOhwQI6CMN2Jc6FioAm/Vwq6YL2CvIN9hdY+8e0HsgjqZZVRnh2qyEvNZaASXifeXG
# data 5I8G80iopW1d2U0qL73IqhpczjmOiDuVG5hrS/yy77inR5LSb6hoeKeF7nxWNJHzBvpHlNRlc4eD
# data aRmy9YekYrTXvjt3uEONDh6WVriV1RG+h1rG05iZhDtLgEXDcLhXLsXT1HxBGEVDwobszIhIQJGU
# data ANKOSTlD54JyVnXtZLkaFKfvJ2qvtz281HQFipxs9B8ttmqb9O855JWBgez+ggbJ9rd2gOnO9Q9X
# data ibYGcJ/pVWBjIWNYItRYhOuuFKw7XK2CrSfEy2UVM8ThA1ZdtxQTCotDVdlimbUNUu3zWUOdwA59
# data g8DpRnFTwY4s6aEBLgXEB7KxDaTdClysIBRW22T0apgGKTpp7PZ3epUG2LnSE9HBlKCot97ZGav3
# data EBlW4HiP3neanx6o9EX4M4bDxwKpIwLlA83VVmWOoDZhUg6zM0ZGj9V9XECwfqNzX6usJJjVp2/7
# data IZnxNluD+0Z7a+2MYuz70z6dHIxtaLBvYkei4l/BhKS75Fj2nabhG91lS4LcZp/XLDv07Vu7OQzr
# data en3SldQoue64IOjhilDXYamwk66cuwHumxD4a4npmLX3D/uH91lASgYReQns/rpzlvFK2/1lB5UN
# data 8vSBpipJB6zCLHsLhxRkMvPsXEDUR+q31SPAc523dnaqYN5p2SMz6BX0Kl2IbA0+7MQ7vH9kuDp4
# data 6qAGweGEIr1QG0tOjm18/txB8eEDFZqtjHGqRe6mtA2cdE03E8vb5Wd6ygukoac7zmfrdzlNsq1M
# data 7lyyvaSd6+qbTVr0/eSF7aBxksZmudtkOFvpHzgJF1ZFjwPDddKSmJ+8eXty0lj9OHFH+F1kVPK2
# data jWP1Wbf8KMU/VJgDIzX+ocxQ2YCyso/biI/sXzglu24OFcodoLKZ1m532DTb9qTZTDLY1uX3HpAt
# data KsNeaWSfkvs0u/FbckVpnwqmHfRnldtNlyyJcW1VZC9p4iVQkUHvud1O4f0b0nke2zEEOPHnjsiY
# data hLJgW7i8IpWhoTYAyj97fY2Rz37G//3BWyVaYJd+yVuLpGsbrG0RpjcdtQYL/+CtVmcvCBzwBVNz
# data ZPdDbwke1b5hxZ4UzZVbvIM5rf720vDeOrk7o8tutI/tR4mIPNsUtatIuYWgrlBD0/yNcQnrUgQ3
# data Sx+iNj04kiptvWD3KattWP9WQGqLNr/DwcphaRNbhS1SQ20sUmLQGT32ZiP9voOHvVsh3E+WzeAS
# data 0etkxxxYzWo7LN+gy9IOFK3F46b1wesy+R2Msxsd5GaT3irpK/rTTvjRpOB+2SBj7RtxJyTunPqM
# data 9Pek4oBSBkuqQyfl15T6g+2plq8zXLmwb9YPtZQHe2pCh3N1O3K4yKquU65FTy6IcLginly0AKZk
# data dvlbB0TCEgYt32mh0OYbxiSAoKRZirW6oqGCNX2h+k4MKS5JN26KhoBT/r6D/q4cvfU4tcTKObzw
# data yfnKrqFhZHZVTe9ZGq6wfC2h9CZBPujCgTzy/wH9A2ASIw7YObTcTyoFr7lb4hLGcNnIAAnXw/an
# data sxoxWc4M5vWRbesdhKf0bxfIzTi2cMQp6DqH0CL3atnbmuxthMhDUE7w1Cl/1QlxNhLo2zrEVQWH
# data BsT/4oMKS3UOUlMg9Y6ObhUcadY31VdKDSqcyNi/VxBKKwEBB1qOhPcLC1PsbEz2Epxu8HeJ7yjQ
# data 9zpqyC71ncBh8vrUItmVEkpvlZn0z6ZIWq/LPyCy2grdVj56OgzWR0eOK7kfGp5KGqZvvUKE7T2S
# data cOV0BqrFL559M1nODcgPmOiqsP9kl/+UbHPL0p6ypFmaNPamenGOtQU8BB/gXlYmx/HQmCEVsFEg
# data TT28i69xzP2QIh5tCrcWhGQd589uLENZNCDQrRR/fo2+vbIiS7dw68/tMPRXHJKNZdIxLz6siRyy
# data byvLR0xV+fb2bCnS2z8+SAzTp1fv103UsjKrV9Khc5tbQ4ePWMcbA/VccyyVb4KNaWPsDtdmyqok
# data PAqDC5sRkx1KZHOK7NloLVKBxlzdjqzhoXTvvE3v2C5stjGKLHVfTbAxW+7Ht1JBG4DqIq8/+7QK
# data tRbKPg3ZGNleJjfdA9B1e8L2ARH3RqiI++6LUN+N4REvv9kkfxt4SlTf5RHHsbgE+eNYvNrKx3g5
# data J16+j4/jTz7w5VY+J6t1MTzi+UuQvw08Jap1cu26jTHyFy9PCfppg9qtn3nPORvj5C9BP8mxeLVt
# data o5ycqD8lMvJG/adHSNZDJNtXJ+sj+gDjxMtdDRyWK+QhZ8oZcgLfx8bwiOcvQf428MQxmTGWg7Kw
# data WFlYLAuLjddHk1WsjBfLeLHykFMYLzZZXhPV+hgeCfK3Qa2HV+tZwnoZb32yWs81W5PVBubbwDkb
# data 5JwNjL6B8zZw3gY5b0OifuI0ecTIX7w8JegnvkqWj/IpUW3kwhfkESN/CWoTf/JmgzwnqhcwjReg
# data /IVkXuQb/UWifuaQjPlCslzFI14u3sBTotoUxyNB/vicqJ+S1SZ5xMhfvDwl6Ce+SpaP8ilRbY7h
# data Ec9fgvxt4IljUCi/CaY2Q+NmoXGzpm+z0LcZ2jbHyyF9JFltltk2M9tmHjt4lvN3cBIzbGaGLQy/
# data hWNbZIgtjLCF4fG/8scB3ssMW2TsLYy9JV4+6G+S1RaOMfKWZJXAKAmclyCjJHBuQhwPjjFQggyU
# data wHsZKEGTmiDDJTBcQrwc0kcYREhN4HUHz3IuZCZA4tYYHphFjPz2nVgBF29l8K0MvlUG3yojb5Ux
# data tzLm1nj5oK0lWb0YzyNG/hL00wZ5TuQpjj85pI8k6mfOloeciZRfhEFJckES5ycxVZJMlRSvkuTs
# data JMZOkgdnJyGwJDkbWrdB6DaObZMrt3HlNq7cJlduwzi3iXFuE+Pcps1ym5glMFD+EvSTHGPobRv1
# data X4x+itfPCfaznJCsj+gDXM4HuUIecpJ8Kd/x1XYu3c6x7XLZdqbaLhNs56CwY7swYjuM2C5M2J6o
# data n5LVdnnI1wy0PVleE9XOGB7x/CXI3wa1E+7vhOKdMt5Ovk9Wu+J5xMhfgn7aIM+Jahec3BUvf3JY
# data H03Uz1whDzmbSVJieMgL36VwWUqcSonnIR/5lKhfk1WKPOQ8Rk3hst0xPOL5k7fi7Lh0N7Tthrbd
# data cbb3k7947Qblie9h925h9+6N9hnyZaJ+xwy7N+q/GP0Ur58T7Gc5IVkf0QcYSP70hXKdPORUOUX8
# data oCg+x61jfZKqE0ZS5de0lL9mv/Ln58lPHsnmCekWA7xaZQ+xsst9+i49/TOx+t6ziraQ91CwvVof
# data rsoNNh/+h8PHO/VdafrHZPUJY7e+24dPhc8+ex+8/r1J/euu4Xfh6+zb4/XA+idUw+/GaNB3zetf
# data stQ/qRp+F/7Wvpk+/C58npoTtyVi3eaYbdsevW1TXMrOxKTY2x6TX7h9z5v20WDqR4M173l5PvTR
# data YOV73pz3vLnveYve8xZ/NCj7NF7tec/r/Wgw/w/e0j94G0gVSAb+4C3/g7fiPS8D5IMKWqy0YvlF
# data h9YW+zcc7F9tkB9pqO4M1TaFWtoCFYPB1CH/vspgc7MsPPWYVVdrVe0PpRb4K9KCx44GjxWGvBWW
# data NzeUti90MDdUVhWqGArsO+rPOB060ONvSrPSekIHS4INucHUk8GyfPk1t/qSYHlraDg/WFETbMux
# data vMXBpvJgc0cgrT9wqiHQcdQ62BZqOBHMyrQ68v2tJwPdPjgfqjwpv+9QnO2HzpbS0f60wIGWQHZG
# data sKHZ6sgNHS0PpR7xdxwL9ACIKkM5Xv/BnsDw8WBDfyivPXS0MDRw2GpvCGblhFIr/Jk9/lZoK0ER
# data rKz6UGVtsK3E8h0PHRqwhvP8rUX+pr7gQE7ooFfJFoPqDgFerRX2D8LYv3FBam9jK9nXwKPohGA2
# data fT+Vv29YWs+VrQLhyk7bt4TqDUHNwZFySdN8XaHyLuk0j2ToAl7R6GBdqKybFEFuqyYVAfIcbrF8
# data UmGwCnuswnJwK9A62JEqO+oHKuz75HS9vgBUZZ1MlZ4rSttfHKqukJ+ZG9o/OlQy2tcZKB0AActv
# data c7YPkLHLT/d1lAb65XdVQiWn/QdbR/uywWKh0opQbZU0VdsO+8sayVqlLVGQIbd9yC95tgDzgm3H
# data 7R9xkT7kiUb/keLgUIP8HNDG7du3bnv4vvvUVPl5RP0TnFPXJW5Raq2xQJ1RC4zb1BXG9cZSw6uu
# data VXHGKnWPetn4q5qoItUX6mq1xpipFqpI4y71lGpRq4wrjc1qrXrW+ETtNpape1Wb2mssMOaohcZe
# data o0llqY/Uj1WemmcMM36KsdhIMnYpp2pQ/62C6lO1Ud3F8R9wxhlGXmI4jAjm7Ven1DjjY86KM3YZ
# data kSpKTeFdtdrItWfUYiNHfZcZXZz5qPGUUax8KoFRIlSyels5+PYRo0V9psYpl3EB/9YaN/HcoBao
# data BCNbrWQ9t6lslakuZCU96nr1AjNMY9XLlWnM4cyPWc8jqp0RJ3Lt2+r7arWx25jIvGkqVV1gRCs3
# data VBTz/WIoWM5qlvF9rPGyegkqrzAWGvdC3fXGrXp04cM4tV79XF3EmDcZM+Djs2qeEg7NhVf7uHKW
# data kQSHbjTimG+52mfEqV+rOcbP1TpjPtQUqvdVHTRcyOxRyqtmGz7mjlTpKsW4W1WoJkbcyyhvIZdY
# data vllqdMORncaN8PeQukX9Fsp3wo/L1QPKRIYFKsv4lKvWGVOYrQlJXALdZ5Sb+e9Bosc5lsaaliM9
# data v1qmzlMTVLwaryKMx1SGmslYa6E4U92qDqp8zvmYtaUbzxi9ahsS/pwRUqFyAnz4ExLYZzwC3zKM
# data UWR1UkVz1SYls14Mj2caVyHZP6hZ6nx1t7oO6S8xTqAL17LCNDgwxdiH3uWoFejTOKOe1S82Nhrr
# data jWhjsko2TOMFVaJeU4vVY0akscp4VD3NueOMr9QF8KFDLTFqeY1XHuNq5JUFz33Gami5BalFqFz1
# data r+o5ZcClF4whRnlVXYxGFcAtQhlz/BBdX8jqr1a71GTWXYV+NnLENFqZ5YxKMyajZfORaZq6H63/
# data NWt2cf5y+Fmk9qon4Eu08ZhxPitETxWgEf7NV49pDforPEznm6cNj5GiNjBmB9r5nJrKsUlGQIXg
# data 0JXMs4Hzy5HzrazqOnSnBO5tYvyljDnLcBpHmGUDFMwy/oLlerl2HCu9mVUuR4s/RA8+hfaJ6mXm
# data a1JfoYOxaNFio1+1spa9xu+wgy/VDXyXjY4loUnj0IvX1ErjFVWvlkPj22iOy7iEc+I09y9RM1nX
# data Sihcjl6koBeR2EM8kqpSS41NyqOqme9L5rscvYiEvonGzVjKS8ydwkjj0b505NmvfsJc49DKa9V2
# data o1B1qViji7U8g2YtRI+G1PNokFf9HV+Qz3XZ6nN0x8S2m+DNs8j7RmTXpHaq2Wo9mrPKyIBDU9Ce
# data SLThS+R0hTGJMW+GU7HGHYYLO43g+C3QtRwO32M8qcqwyywk+BjvUtC5ZOMCvESJmo5dRXLVNcj8
# data RcabgfeYzzjLOb5WPYe1evk8Bx3ZCQWPMXuStrpnjT6sq03NNZ43PHDnM7UCXVyC1idC9wF1F1aW
# data wneLjdvRzvuQ/k54+qzBqvCDa+Doj/i81nhEjTLueNa1RX3CkZ9BY6yxx1ivZsCbJPUOHuR9fMku
# data 9UPojzeWIo14juchu+VqD9xcj9foRMK/hvoXVBJjtqL9P0DLU4zn4OpatckowV+ZxjI4t9Yw1J8Z
# data bwd6Nd94Hovw40cNvGwVa3pYRRkTODcFbyJ691v1lvqusVa9h82K5vwIDY0ydsCDa/HA6xh7lXGf
# data MU0ZrHEm9r8YrtSp+4wtxh6uXoY93YJkb8U/NjHOdcY81pFslOJDrjfalMIb3I9+fAdNmohEj2AX
# data lrraeNn4FdqyQB1jrrvR9zxWuI5xfoLOH0GLd8LjJ/ElzxvvEYVeYu4kNHEF9CUZr6s/8j4O/1PO
# data +MvwKwb0lKiH1ZXGnWhCJDRnqkXozd3qRb5JQHK/whry0REDOZ/POffgrc+oG7CeD+H+enShDwtZ
# data pC5TMcarUPsB1nS7ymGME8y9Td2E7a0xniDeZDBaF9zK5noTLyC+O4MxLiemjEO/XmQ117Gql9V5
# data 6PBP+bfQ+AK5pbEKN9ryE/W4sQSurTcOY3sLjR60Yb3agt7FYodx+KqveP5c7eHIzcYL8GQtOrMJ
# data 7q2F5p1GFXZzBs6nGBehnW51qZqBXe8mzhxAoml8akJLF+OVUtH4w3yeZ6zGi83Dfifimd/GIu5W
# data d6j71BF0qpO1eIyFrH0V2vC84VRxUPakKlXXo8fz0JcK/NM7HFsH7/rR60no3kpeI/EqW9S70Hot
# data 4z5CXEmBF+9D2VVGObFgMRz6gDV8rMd9EoleouYS5VYZi1QjEfouNcWYhkZdzvoeYtURSGsAHxlh
# data rENz3sZSWtSLxnLjTSyO+IN2JMHb8+D2BYYXzpTAQ8EgU7Cs5fiqauT0JLqwFDnFMePL6MNDxnQs
# data 6DnixFbofRT6KpD4UuygGf6uwn5/jAZHo02ZvL+U8fahrZuJW/PUjejJ79XvOCMNal9Udxvj8AJP
# data Mfdy1QcNsg4vY2er19VvoC8OPrvhexyy+jlW+7AaQU5/hd8+aM5ExpFEh4XGJOPPXLWPdfqwo7VY
# data 781Q6+Ob+Wj0s8a3OH4KeTWhuQuNX2CP+djyXHTtNeaYT5z8UnvOa4gQVzDu95g7R9WitxGc9wj2
# data udwYYe710D8RnsTA1zhWfRUzmdozfIi0b2P8uXDgVvVv6k14vQSfMMn4JaP0qTugJhOdPghC8xkP
# data qamseDyriCKKXMKa18MVJ1Z1Cr2IwCv7+H4c9vwa/mkaq98GD24xzlOTQY478FGPghfi4cgCKF5L
# data xIkkAt+E/FYY4pX3QFUsPioBaqLAGncSuSsVSAJ6vXDmVbz5ctaTyOo/g9abiSqLscpt/O1RD4EX
# data Io2VxOJbwKs3wteFRi7j3GBEYZNpjHa98Sz8isW6TsD3Z/Gqq6HgebiyHzllc/4v8boTsfAs4pwg
# data ocXQ9d8S/43t2AA4iViwhL8srGYu8luLrsQZ9/L8LDR+jJQLiEtfgj9MeF4rmAAbi2M9y1hPO7ax
# data AZ/4BhayEE0bQuYrsbgUYoxP7TJOIcs4ENwyrLlOHYXrkxlxFmNn4BWi0LPJxmXE1PXqSbyBePub
# data ke/HcEk84GStObOh9jYi1ROMPU8JYr0Xfq/Eg8XiFz6F8lhWdTNo0StYk7jo4NtsNCeSeH0b0TSS
# data FS4ENc/Egi31sNEMfXtAHylo3iN4nSXGxSBt/Dz+ewtreJXIvhxcNIB+C9Z2gXXEy7wLwvJA5R7N
# data 8RfgqxdfNoFvwYkggsX4hhjGDOFbXie6LCdv8EDNMqxJsOUEuBRBDrAOa4qDimNI6HxVo06A8VzE
# data k+fhhyDQWGYqAm2ILH7L8wSNodEnzliuduDh5kLXq0hkF9qaw7sFxgTi0CdiqXBhE1rZhSd+SXut
# data SVjmHEb+troCzfuAK8Vqgox5B+c/RdbyAGM8gsfbLtmD6sabLUcvjqrHwdRL4EqcsZdvn4OHu4zH
# data iRXi692aqseY7QJsc4bxAP8eYr6njEE8025Q72J4NNk4xDpSiFzv4kfc0FuER9oNapmMLY+iu1PV
# data 7fBmK17sd+iLhcR24dua0ftHtP/4AI6vJ7/YCDf/CuLMwPeuNf4NeiI5ay8alQxPV7PWVOjCWo3f
# data q+3KgY4uhI5Y6P8f/L2phANF6kaseiM++DBYcwmZQSJjvYT9TyYuVWuK96DP/wGSW4FvfwPpjUdb
# data vdDwGJjuHvi0AN87i1Xu0pxZyNXz0MBJxIzx0DeJXCkeH+wwUuHZ+XD+U676GA7GGW8o4ZjYw2po
# data aNSeuRpPsB6s/DEruQmU+LZ6wBhgHUWMvA5NuZIo8SleYDIe4gyzT+F1IbpyPlr6fayxDRTxCqM+
# data p9bqnG85keZi9PkujU0/AUt/gnWdUZLlpPO3CivKxHN0qelIfBf/moiy94Ezc/GQu1jvLXi3b4ND
# data VmLnD5N3zoOKMuhLMWqY8So4/RvQ8R3qW0To5ViACR66i5Fvx6deIJmt8ZLxqPE0OecOdDWEFpaR
# data W37CTJcgy4lIXiLlm/iuZ8ng3mCMvWjuLVjau8Ts5YztZ1UbJQfCkuex0izQVoBZLsSjdUL7OnKl
# data X4OvEqBIYs8upPyVut2IN/bj/7+HXvwIC9kAxX/F3irIQecTSU/BkWlkTe9gG+KZvHDZgHuzsX/J
# data nR/Bny8mp5qDbqTjDy+A0zfg9/PRyDqiRJpgFlbQqi6EIjAZM/8Imk180lK4Nl/9BcvyEmH/hxWs
# data wb+dxiru4KyD6gl0bzZXPYROXQjvN0LbHHQlnjgmtYJLjExjBchvFl5sLbHlWTLU76ADeVz9JOes
# data Aa/WgswikPJJqP8OMh2HLsxGHmngvTXE7yuNP+DfLkJmH6MfjIMN3Ig0LiQuXAUlV+MJt5H3zoL3
# data KeCON5HPCTxBhvoI3Z2I30xUucT/O/BGn8Ld2epl411G6lIPwonVRNVJxg1KkNtnSPFCZk1Hu69T
# data AXRsk3Geka3xYAp6sxJuxBqr8FZu+LweL/8qEn+D1dyNt/NhtROw+9XqCpCiT2OiTzlvORnGNij1
# data oAG1ZMcn0BiXsRNOZHPdclZM3o5XwPNgQZH4r+3kXd3kFiuMHDQjy+jQ/lLqHBfB3Txo2UIcWE5U
# data PMJsiehKFd5uo/EtNOcwaOtWMpLvcc0SxpxhbGI1MWQCI3ijZMaPY/Sfc84eMMntWGc2sRYfSvRd
# data wxgvMd4C9P5aJdninaw5B3/wOc+bmLcFjqwwBLVFGP+JDv4QffGi4ZegLXORifjSlZz/U3zNl+jK
# data OvD7DUSbm9CAHGMD3BtvfMCav0SuO41jUH071v8KIyxEcpdinRHGXkaQDGcZWUk83ms12GESGtyE
# data r/o2yOEKtHERV0XgG2bjy1eDfV5XW/FSmWRvz4EsLSxvMhrjJWZMZA43FO0kCl1KBN7CKmZy7RZD
# data 6it3Yb/LkGM5MTBF45hUrllK9L8aTXiLuc8ow7iEvGoptG/CapOMXyPzm5FCGp74x8zUgY0Lrk7h
# data uyuQXYohOV8X/qdW/pNhJNeEzUYhr73YsdSQksjp1oKdTkFxMny9n4i7kAzhPP7lY6PYEFq/B7vK
# data 08hyp/EodHxK7rdJ7SMy34dOzUErW8hnR9TFIDsfnL4BnCdcug/v74KPLihsB92dUZs5J0NHnJnE
# data 8GvIeRuhPRl0Fw0/1iLVFI5lobOLsLFeVrkGjbwJPDINibiwxCnodqP6CTq0gnGmgLuLQCUxIJk/
# data 43lr0ak7lSAtFzK92MjC81yMvicZU7l6luog6kzTtnwfnNuNlNKJ13vhzC60IxsUMgXKbsNylxjJ
# data SCQGu8lFW1az5nmMdhce2AH3psBVYgp6/RkorR5b/hyPejP68zE5+R5dOxuFliUa61WSt7qZXyqJ
# data N8LTXUQj0eozILJHdGb3pnoAaTzEp+vRXMHEHxK/mrUPIx/SPn9UPQM2mYdPXa9rjW/Dg0XMMUHJ
# data v4n8DSHzt7G6Gaz0Cq5Iw7ZWQumX6IR4h0EkIPXXx7CRe+H4crTjc8ZMYG7xiCVE1m6ObDTu5N86
# data 7OgRqP0C7yS2eDM8OYP+JwouIJcBGeI1FpOBvQpFT5EpecEhTxvRnBWNB1uLX1lP3nQTElnCzG/j
# data N1+DE++j1yPoutQ07IroLtYfYUg0QquRViyzJuPVtuMNXMz/FbnKq6oBVLZaOVllJBr1azQqBN/P
# data 4EH2IoEVxK83iHyrofsysgvJS3vRgmvwRDlo90usczWZpxc/vAQJ7uPbhRq97yCi3w/aB63C+z34
# data 2vk6vnRggR+zRqmdphs3MoKXY99DU34LB3YQxy7GQpZwxUp4fgxuSu6WwJgjZK2/ws5uhBaTjDIf
# data fD+LOQSdNzPjM1wzV12GfG5TV2NB8UTWZ9H0RHxUuiF1ySV4gDNo1Eyk+A5WOROuTDYmIh9BNs8j
# data 393wdRrUrEJrXkdm64kiPjBwms7ybuLfXqj5Eg1JIo49YzwNJxfip1Yg5Viu8EPl48Zr6o9csQud
# data 3g6W8jHaAvxytRKUs4rZ13N2B76VjANpLWEtnxGVloF/vgffp8GxKUSJeTqDS+H5fuNB9HEzeiv1
# data uAHspxubPKUkOs5lng+RVxfxtYmZbkDqtdCzlvMGkUYEdrcHTYxh7cKlANzvIirUce3t+JS9oOwI
# data vM1dICMyMDjzAdeL9zyfqC120qzuxQtfhSW8SD65El6uRG9jWHk0USCeoxcg3SvUD0BoL6E/W4w8
# data znkBa1tt5DLXfVB1O56tGH1NgVufQF0Ws4dAbtOJ7nvxq/OUYOK7Wcvd4IVH0KjVaFAd363Cp7qg
# data cw3RaiYR9XykuAAalzFqIrqRyOq+j+2Nxzp8YLlVXGHg3VbA+TRkdh0edDl6Lx2CSxj/cjDNJMaI
# data RisvNqR+HQGvNoLWBvASS7j2BPOtQspbyCVdaNoleKcH8aYW2mDwfjlx7wLQzXPGHXDzTxr3LeJz
# data LNr2G/zlW9hkHfb0tsa168kLPwYbL8G3rGe2Jji6CE+axpX7sYOv+OfC156H339B9THKRiLFb9Dk
# data 8VjiUo1s4zj/1+QGPnzvLWjjUrTpEMgjDv8rniofyT9vfAff3IQP+jlIbwuWfSv69Yr6Nj7wRtDT
# data LmTvgQdDvJpo/05mGsH7pLCqHCzmfFbGykGaYq0r0LA4coUFUJsHVU+DbxZw/kJdF5DceR5rGYcH
# data KcGe38B/7SReOUG5sejcXuz+OXzURejDF0qo6sAPNhO5skAc+3R/6bDugs2E020al1nqb/BsKbbx
# data DrTGsK5LjavxgpsYycD6Z6mZjLPCkBxQ9Hcl+jgJH/w0+GcD3BcruEidB2JehE9vJ95LNNgJBy4j
# data E5mIbj+CbT9k3My/dcZtWJZ4tF9LpgUquAkN/AlrwjMTtwXlufgmE9mIxXSAXHZik6eh2QU374Er
# data 0gd4XHdORH9+phbgDU8QifLgxX9B6WrGvYBj0hGYirbuRd+FihLomsNoD8ILL7xbgfZfjSzXIYWv
# data OHs1Xno73Hoam5zIOCng78VocZ0Szs8wPFjJBLRqIRyapTOQnaDEONawlmh9Ffnx04IjlaCWW4yH
# data ycNmgFp6dT9um/F3vMPz+IK9SMrgrLXMMQ//uYL1f4mNPgEquhALfhzK9/J5DTpnYOEL0N9roH8P
# data /vkh5B1HnvxHJLGWyPItHVHSlFSCV2GJATT+Fbzv2/BkOTl1inScOLqE46+B5ObgI9PJzNYiiZ0c
# data WW/44MEKrO1V1laFNr8F7ltFLNgFEpoLdWnwI0fdyRmLoOFtfGQmer2I+daA+YYY8x74eg8Y7odY
# data 8YfgiVeIyJ/CnSfUXUY6nGzTlZov0fEpaFk23kZqlDcZgolmgwAMjniRzhJiYBV5Vh8R9WWknc7M
# data E9HRl8kulkjlCB3HW0HVNmhfDucvB3Vdg/7Eo6VNcHUO8p4C595BF6SCu8S4G7o+JW49g7eJgR9/
# data Zz0fwJv5+EYD3zqeLHkB/B/PfHeiyYtY3eXI+APOm4v0bkY676I1F6sriciz4eQO4sdmJPk5K3pC
# data esGsYgm+5BV1HbFb6i1NaGkksc7UvZDl5Bgpxj7i1i54Au4DKb1KdJptfMiqdxqPKVnr1fClC5+/
# data hPMlAp9nSO7fhHUmgdUjjceIkVdjz7uZ/XXoe5VR34TXnynR2Qik6OVTpq5LLDEkcnfz+QYwzwXk
# data cilcdY+aYoh2yoyS169BlldDzXmGk5jxN676GznnvSqNuf4Khy/H9j/lDxswfFhRLn74GbB8CZJ/
# data GrQQh/ziwCRN2OB2NET8mOTBk7HcZ1ipxOrVSurBF/CXjLfcpbssaWjiXHStCT2LZLWXgqF8HEkw
# data pCJ7Dd93IgETap6AJ18h8yqxNKzpRvR2gvo2mrmReBCppKK5Sv7DbvUccTVNW+bnyMCrvmMc5Ijk
# data yQmsZR4eeI7MjZ040BxoI0v9E7ZbTdxeo338g9AzAapqef2A9f0Az70JjnWxlnlQgj3ica/FBo8y
# data vmSm9dDoIwpfwBXXcPZ2+GTjCR/oeg/ftPBvEnyZhZZkwKEryHWkRraLsWYw70xw4A2MtcUoRn/+
# data wLslSGgKdpcNR6Q3mYIGneG4S2rqyC0SScURmyW7XEv8F09YpWtpC+HJNN1Nek79iNl6iMgpjOYm
# data mkVw9mqiy3KifBYauIRxd0OhVGKmoCNrZT8BGn4xkitX3yJ2vKRi0HvBkxlo9xzynygQ3zK05X5D
# data urLSJ2zn7wy8m07k3oxMF+JNbsGr34P3+woKtoMUulUq3CiB64LharnydSUVlEhjKXy9XGrwGjd2
# data 8/4NpJWtpGq+E0tfgy00oc1pYJ8P8Sv1WO99xlv4WBcYYZLxItR9jJfZA33Zxgo04O+c8TkxLB7c
# data /hTIpFfvW1jPNxfgO5LJkFMMyRnFr7/IClaDhUaYp535l/HeNBQzZCKVJfB+HfPLXoVF0g/ltV1J
# data 5/5Tzp3FmvcagiCSQGLn861LKmnEiP14tx2SAakodavxY2iWzPF2PPhGolEkPq2O0UfRuUKoD+JD
# data ovBEa9Dsycwyhzl/xXM7kawT2f2avLYZRJOFls5kHvEHU6SzxlouMRrg416ksgev/BySW41t3spq
# data xd94sAU3dvwjokMpmCAO6j7maA6I7yYkfxu6cBPy2kP8Gs8s040gXmEfWUwqckzRSO15MmrJtKVr
# data naN+BwcrWOULsguFoz4VTXb1J/XvzDdL9UPLIXKQzaz9HbT1t7K3Bc0U7x4CK8wzfok0mtHOh9C0
# data I6x4FVQKnZ9wVgY45368dYTxE2Wqy6FVkONyjaVeI2950HiCfLebecchravAujOl/wWdbVjqd9CF
# data GDDlXKNZ98PWGlcRa+5Um9G7X6GLKZy3U1vNc/BvMtfJ+xv5F4kuPETOeBfYcA+v0sO4SG2Fcxcx
# data 0m6ouB45J6Cp45RY271wYgke5xE49wqafg9ofzJe/7tYeRqeVNZ0AzySmP1jPPECIqpUcG/Ak0lF
# data ZRANmqgzqhTo/RhflsmIXjz4GbgrfuRSMmovmNCtz9lIXvIsiGMmtrEQz2JCxa2aJqn9GmjkdMaW
# data PKlE14jisKC1huxGmoCXnmRcij1k6f6DRJQhfEgq+jnEPDPQvLuRaqeS3tbfyIWeN76rPegMqLwZ
# data 6Up1dZ/OL29Gt8bBtzkg06+4xsOqLzBkN8Ze7CgVbzEBK3xJ7/+QDMqDr43RfZSpxvNGvxJfJbsJ
# data JmA5j+E/mpRkXddB2YjuzMVir7E6XplQla6zyUh02cRaYpGs1NYG4WWOStM7GQqwuuUgxMnGt1nJ
# data Y/jkRKSyktnXYzkeOJmFXM/oDvsEXf36b7g3Bz/xY/Wwpi1GZ2MTwTxxholeXqLxoUN2Uan/gbqF
# data oOFd6E+q7kRXg0qlRjAXf1CEJe7Dev2g6leIMRej9SvJmXbBD69yYOegEvKaRejWOHzJeFZdyzdN
# data aEEMOvuBkr0/y5HfD/BoO9CjB0BS70LvJ0ScZqJEGbozAUmtRIsuBTG8pHJA4hmsYyOjeuFmPfS+
# data CF1ridqcSSxwo4lSGxxnTDfWMNv14APTkErEg3imLfAxGc7+CrTiIka9qqv3Xeq/sKiPoYVMCy2W
# data Hlgko78kXQFQ0VLjFo3SJPe4lHVORBMmoY0v4k224COXoz9PM8sXyCgJGYonNIirgvJuNKR3P4f5
# data 7+LTW4y5mrxgr1GDXj0PzkgxZO2peArBSDdIPQEOLJO9GdKnVYLgpJ/1BJgtBf1/ldUfgS7px86G
# data Xun5f4XWb0ErYqA+Av13GdJruhy6YqFpiNdqVvkkWcVJNQ29PIa3XYLV3IN0PsN/CFKNxFqlsjwT
# data HNaLvd/Gaoc46zZtqR+A9PZC+ySp9mnv9QoyfRlc0MSI+Vj0l8pp/B7ue7B8E548ayTrPUFrjWvx
# data UVJVxQup2/DCu9Gtz8Ay68nhzsfmUom2IbDlMvgSYM7xGvWRQ6ANrWSij+K171J/Yaw4VqPIP5qZ
# data v1wjnKWMfT2eupf1z0LXN7DqJHTiEkaZgkwfhsoniCYfo3k70CsHWpLNMTIA7HAG86SBizbBVfwf
# data 52Qg+SWgL6IL532JjDJ0xfN6VhTLiFOktoc8dnCsCf2Jwx9HMobUrAWbeyXPkN0HeLMd2Nx5+LYz
# data 6K/0c71KfMgoVvssOdpy5NyD3UpH2s0sUuNPwjqzGC8Jm9gJFXvARV+CFYWLVeh6JOuL1IjhLo2d
# data U6RaBLrYpGfYZaxifTer7zF2pq5UfcrzGnTgJTDj3SDRPBDBXiPT+APySkeXSnTmdicjzWf1+G1B
# data 44z0lsb+UrNwYVdrsEzpt61A8j7i3Cooe5Vo9yZeZgr68BwWIbu+XoVjostp6l+Q5lZmr9V7YVbh
# data 3bcj/fUg+6fhQaSSCtRcfMwebDeObF5i7C3kIMuwqDfRgIk8jxfvAc+/DRI2wey3cXUKFjzD+LNG
# data SnvxlFFQeCnjPUxmXoUWDUkdGD1JREp2H7MN25bYtwravmDEo3B7uUbhEch0BhjjfXh4FNy1HAx8
# data OfFtFTn8i4ZE0dXYw41E4STWlEmcXI4kVuu8KAsUIz0Hn9GKvZCrGlkg8EvIe0SfUoxpIN5PiEdS
# data mZkHJSGNQ+ydek1ESJCyqkBqf8Muu8D9acSMCRyVToQXO2ohct+jphnT1W6ukL1P4+BDBquaJ3sC
# data sKDvME8Wo/9JXWLM4vrHwBZnuOJX2OkD6jIy7SfUTbrWvYTPGcjhQTyVVLXbsKkIMKJgnli0aykr
# data WEhG+Sw8XIFlvqz1cjwavh796EIHpfu9C941gbo/h9svGLJz7iu+8+nuZAs+ezzc3iwVYqkQwgXh
# data 7/tY+FKyxS7OasMzyF62iTpLlX93YoXTeT2he21x2kq2gJ1iiPTZstcX3U3gSvETCw2px82Gjlzt
# data LaKIP9ew+gQ8vfTtL5PqBXY+Gb26X9AbWfkKLO5aEOGjrPoLHW1n6TrGC6xA9hVtAd8uQxp7GK8L
# data OUgM6dV7dJbg8e/llawL/LwXvXlMfA84fhqa/JxxPpyUFeXibybw2YXVvM661pLhrwNpDyLXKlCL
# data B193MRYk/fBEtOELVn81Hn481GRiVbJvOo58LMUQ1H6MlUkdbaMh3m8NllEAL5qIdLJ3agt6fyea
# data +jTWZOJvJ+hdDrehU9cwVjsxOxbc+AVW/T4SW4ueoq+gqI1EwXnE1USkOQU/XwcGnIP8TPDMXfDE
# data B+4oJ3bXK+nK/QJrmEaMfUAdRud2MYKHCPkVKHcmeP5ayez1Du+VoI1YQzL73ayjRWVrvf8bOHcx
# data 1vMWnDqff+OROZKELzuhLRlKT+i9XoItXVj799XvsfpVjDsdTi7BpnbDsfHg94uU8PkzOIAXU8Xw
# data 8mX1qPEbEE4c1+/ibz0otAQduJbXDeSCb8OfVDLTWONhbKUdb/exdBHQgml4fNnVtlRJPyyKM+6C
# data 02t0B3sOGdl8OFmEx90rtVz1FHhT9t0+z/G1IMFdxtV673UEqGAmvu95cMVeeLESn/EAWnkADbvP
# data kAxqCjJag8YsM2ar08jDbXSAkPBP6N0xUG2WUsTsHYb0yofwWo9D/2GJwsSu+9DebOw/n3W+z0oW
# data aOt+BVv6K2N8AjIwiaCfwp9n1D1oi4EHGyGWe3h+E8tcq6TD/isy3Q5ouBh6U8OZwQCjSzVvLnFF
# data /LfUVaVftFj75gcZ+wnmrEdvmqUGxjUOtOr76nY84Co497QxVV0m/h9/kAaiLua7JHi3iW+mGW8Q
# data YZ3wKYmV5CGHY3L3AKhc8vbvaU2VmPqlqiEbTSLb+Tt6KJnOYuS7mOxiPJS5wUPPoyGZULgP/6bw
# data mOO1B+kCkd+JFZ1kjfvgzir0ZoJk8XiEKax2I1S9j/bfh3TbsXvTkPrLQqxxLxb8PFyp1jtSb+PT
# data EmIg+NyYCo9/AjVkGIbszJIMkSiA/k2BU/OxDskrndDfxJiCLmWvnBcpPwKN78Pvl9EODxrVpu7A
# data uz1vGFDWhWZOxHcJCpB/85DMfvzSa+jZWqzDacgukNV4ivN4/ZQoKfutLmHWy6UvgM4vxPMmKqla
# data 3E+keZ5X6TIsYMREJHIXNCw3FkjNHi9/EahhK3R2QeE1SjpfqXA3xihBgn9WTxiJ+v0suP+yYDE4
# data NQBFVxJbI/C5f0a/lyHnicx+D1jvCv55sJSpekf1JGLpOmgQlDGTLHIJdMWBn1zQlMZZl6CLa40o
# data 8hwHdnG15IJQ8q9gDpN4fDMcB30jrw7sQNDAFcSTn5IdVmMdDvyaG1QpuyBXMuaXXN1NdI5UkfrO
# data g0wsa57xO0F+Bj6eM31YYy/e508aPa8yCpTUf0qQ4ySOpZDbLsYbd6BNk3RdeSYr3IO0HHDqUTRq
# data Lr4tgWiwFn9ZQjZzUsmuwUXowxpWfRg7nA02MECeXqLrV+jwVcSDVulWKNmjWc26LoDHI3rfYQvx
# data bSF0v8l3snPdzXeym60Lbb2EWaZzhexklzs2fPBD9s+tg/JmZCx3bMw2NqM7siP6cySXiRYdVrfq
# data +0TeRfNyOEPqZ0+S88s9G7Jz7nJ1FeuTuB6PP2yAZqdxJVx9A43dxJolBjWBoPNkxyXefZS4CSWs
# data XvYEPGus1lxeD1cj8flRoMdl6OMpkOk4KMpnbpGeiYdajG2+rs5DEz8gAuziuETrEbT/OV1NjyHi
# data deA7fCpPa14M0SEeTyYZewFx7FXd9bsRivqZUXa/vgki2MtMEVD4rtqGjN4k0k7B/8r9Kl/CgyYk
# data MUnvCRaf8IamcwF56XpsWToZ0Zy7GA0UP/QFdpBkyJ7muzX+aofjIrtSqJnOjM8Y0u1Jxy9tEIM0
# data v2VeZF5sXmKOM8ebl5qXmRPMy80rzKvMq81rzGvNb5uTzOvNG8wbzZvMm83bzDvMO827zUjzHnOK
# data +R3zXnOaOcO833zQfMicbT5sPmI+aj5mPm7ONxeYC82nzUXmYnOJudQ0TYcZZbpMt+kxl5krzJXm
# data avM5c4251nzejDHXm/HmVvNFc5v5PTPDzDKzzVwzz8w3C8xCs9jcb5aYpeYBs9w8ZFaaNeYR86hZ
# data a9aZ9WaD2Wg2mcfNFvOE2Wq2mSfNLvOU2W8OmCPm981XzFfN18zXzR+Yb5g/NN803zLfNn9s/sT8
# data mflv5r+bPzffNX9h/tL8lflb83fm783/Mt8zR03LDJrvm380PzD/bP7FPGN+bH5ifmr+zfzS/DtK
# data eoljnOMyxwTHRMfljisc1zm+7ZjkuN5xg+Nmxy2OCMdtjjscdzructztuMcxxXGfY5pjhuN+x4OO
# data hxwPO+Y4HnXMdzzlWOowHQ5HlMPpcDuiHcsdKxwrHc86VjlWO55zrHGsdTzvWOeIdcQ5NjjiHZsd
# data iY6tjm2O7Y4djj2OvY7vOV52pDv2ObIc2Y5cR76j0FHsKHWUOSod1Y4jjmOOekeDo9HR5DjuaHac
# data cLQ52h2nHCOO1xyvO37geMvxE8dPHe84fub4heOXjv9w/MbxW8fvHL93/JfjPYffEXSEHO87/uT4
# data 0PGR478dZxx/dXzu+MpxadRlUROjroy6OurbUZOiro+6MeqWqFuj7oy6KyoyanLUPVHfibo3amrU
# data w1Fzoh6Lmh+1MOrpqCVRZpQjKjrq2ajVUXFRm6N2RO2M2hP1vaiXo7xRvqisqPyoY1H1UY1RTVHH
# data o05EnYzqjxqI+mnUu1H/EeWPCkR9EPWnqA+jzkR9HPW3qAudFznHO6903up83PmEc65zvvNJ5wLn
# data U86nnYuci51LnU6nxxntXOZ81rna+V1nnHOjc5Nzs3OLM8G51fmic5tzuzPZucO507nLmeLc49zr
# data fMnpdaY605w+Z5Yz25nnzHfudx5wHnSWOSuclc4q5xFnrbPOWe9scZ5wtjs7nJ3Ok84u5ynnaWeP
# data c8A56Bxyft/5uvMN5w+dbzrfdv7I+VPnz5y/dv7W+Z/O/3KOOv/o/JPzI+efnWecHzs/cf7V+Znz
# data c+ffnF84v3T+3QmodZ3n+pbrQtdFrotd41yXuSa4rnBd6brWdZ3r265JrutdN7huckW47nBFuia7
# data prjudU11TXPNdD3omuV6yDXb9bDrEdejrsddT7jmuua55ruecS1xLXVFuZwuj2uZa7VrjSvGFefa
# data 4Ip3veBKdCW5XnK97Ep1pbmyXEWuElelq9p12FXjOuI66qp1HXM1uY67ml0trhOuVlen66SryzXs
# data GnG95vqh603X2653XP/qetf1S9fvXaOuP7s+c33u+sr1d5dyX+C+0H2x+zL3RPfl7mvc17qvc09y
# data X+++yR3hvtV9u/su9z3uqe7Z7ofdj7gfcz/unuue717gXuh+2r3I/YzbdDvcTrfL7XZHu5e5l7uf
# data da92r3GvdT/vjnF/173OHete797gjndvcie4E91b3S+6t7m3u5PdO9273LvdL7vT3PvcPneGO9ud
# data 685z57sPuMvdh9zV7hp3rfuYu97d4G5yH3e3uU+7B9wj7lfcr7r/xf2m+y332+4fuX/s/pn7393v
# data un/h/qX7V+5fu3/v/k/3e+5Rt+X2u4PukPt99x/dH7j/5P7Q/ZH7z+7/dv/Ffcb9sfsT96fuv7o/
# data c//N/YX7S7fh+ZbnfM+Fnos9l3jGeS71XOaZ4JnoudxzhedKz1WeazzXeq7z3OC5yXOz5xZPhOdW
# data z+2euzx3eyI9kz1TPN/x3OuZ6rnPM90zw3O/5wHPQ57Znkc8czyPeZ7wzPc85Xna84xnsSfK4/K4
# data PR5PtGeZZ7lnhWelZ5Vntee7nljPes9Gz4ueJM82T7Jnh2enZ5dnj2ev5yWP15Pm2efJ8OR68jwF
# data nkJPkWe/p9RzwHPQU+E55Kn0VHuOeeo8DZ5GT5PnuKfZ0+I54Wn1tHs6PV2ebk+vZ8Az5BnxfN/z
# data iudVz+ueNzw/9PyL503Pjzw/9vzE81PPO56fef7V82+ef/f83PMLz688/+H5jee3nt95fu+xPH5P
# data wBP0hDzve/7k+dDzF88Zz+eeLzxfev7uMaIvjL4o+pLoidGXR18RfXX0DdER0bdF3x59R/Td0fdE
# data fyd6avR90dOip0fPjJ4VPSf6sejHo+dGz49+Mvqp6EXRz0RHRUdHL4teHR0THRsdF70+ekP0C9Gb
# data o7dEJ0QnR++I3hm96/+xdxfuaWQP3/CTurt7U3d3d7fdJoRAgOAECcElxQOkQIAWSEIoqbu7d9tt
# data u3XXrbt7d+vt++Vm+u7vfq73vp8/4N25rs/1nTMzDOOccya7TdYn5yQbkk3J5mRLsjXZluxIdibn
# data Jc9OdiV7k/3JgeTC5KLkSPK85JLkZckbkjclb0nelrwjeVfynuS9yQeTDyUfTT6RfDL5bPK55PPJ
# data F5IvJV9PvpF8K/lO8r3k+8kPkh8mP05+mvws+Xnyq+S3ye+S/0r+kPwt+XsyKgEpFVIqplRJqZZS
# data PaVBSuOUZinNU1qltE5pl9I5pUtKj5SeKb1T+qYMSBmUMixlcsqUlKkpM1NIKakp5BRqCjOFncJP
# data EaRkpghTRCnZKaoUfUpOSm6KPSU/xZsyN2VRyrqUbSm7U46lXEi5nPJnyrWUGyk3U26l3E65k3I3
# data 5X7Ks5QXKa9T3qS8T/kr5VPK55RvKd9TfqSUJpUhlSNVIFUkVSI1ITUntSK1J3UgdSR1JnUhdSV1
# data I3Un9SINIA0kDSINJQ0njSSNI00kTSZNIU0lTSNNJ80gkUhpJAqJSkon0Uh0EoOUQWKTuCQ+SUDK
# data JAlJYlIWSU5SkdQkPSmHZCFZSTZSLslOcpHcpDmkuaRi0nzSAtJC0iLSYtJS0jLSCtIq0hrSWtJG
# data 0mbSdtIB0u+k46RTpNOkc6QLpIukK6SrpD9JN0i3SLdJ90kvSK9I70kfSZ9In0nfSAmppVLLpZZP
# data rZxaNbVmat3UhqnNUluktkxtndoxtXtqn9TRqZNTp6TOSJ2ZmppKS+WkClNFqYZUU6o51Zqam5qX
# data Oid1bmpRajg1mlqSujx1Reru1P2ph1LPpl5MvZ/6LPV56svU16nvUv9O/ZRailyGXJ5clVydXIdc
# data l1yP3JDciNyE3JzcmtyG3I7cgdyR3InchdyV3I3cg9yb3I/cnzyAPJA8mDyCPJI8mjyOPJ48gTyJ
# data PJU8jTyDPJOcTE4hk8ip5DQyg8wkc8hysoKsImvIWvIssplsIVvJNrKd7CA7ybPJHvIc8lxyiFxA
# data LiJHyYvIi8lLyMvJK8gryavIa8nryBvJO8i7yHvJh8nHyMfJZ8hnyefI58kXyJfJV8h/kq+Tb5Dv
# data kR+QH5Ofkz+Rv5B/kBPTSqeVSSubVi6tfFqFtIppVdJqptVOa5DWJK15Wou0Vmlt0jqk9UjrmdY7
# data rW/a4LThaWPTJqRNTEtOS0tjpvHSMtMUaco0VZo6TZdmTJuTFk4rTluZtjFtU9qWtO1pe9P2px1I
# data O5p2Iu1c2oW0S2lX0q6n3U67k3Yv7WHak7RnaW/SKlLqUepTelJ6U/pRhlOmU2ZQfqXMpCRTSJRU
# data CpmSRqFQqJR0Cp3CpLAobAqHwqUIKJkUEUVKyabIKUqKjjKLYqKYKVaKjZJLcVCclDyKi+KmeClz
# data KUFKAaWQUkQJU4opEco8SpQyn7KAspCyiLKYsoSylLKSsoqynrKJspmyhbKVsp2yg7KHspeyj3KA
# data cpByiHKY8gflBOUM5RzlPOUG5SblFuUO5T7lAeUx5SXlNeUj5RPlM+UL5SvlByWRWoZajlqRWola
# data nVqTWodal1qP2oDaiNqE2pSaRG1NbUNtR+1M7UHtTe1PHUAdSB1EHUwdQh1KHUYdTh1BHUkdQx1P
# data nUCdSJ1EnUqdRp1OnUFNppKpNCqDmkFlUTlULlVCzaJmU7VUHdVINVMtVCfVTfVQfVQ/NUANUQuo
# data hdQiaphaTI1QF1IXUVdQV1FXU9dQN1A3UbdQt1G3U/dQ91H3Uw9Sj1PPUa9S71DvUx9QH1IfU59S
# data X1BfU79QS6WXTi+XXj69Wnqd9HrpjdObpbdOb5veLr1Depf0rum904ekD00flz4xfVL65PTUdEp6
# data erogXZguSs9KV6Rb0ovS56VvSz+UfjL9WvqN9Jvpd9Lvpj9If5j+KP1x+pP0Z+kv01+lv0l/m/4u
# data /X36h/Rv6d/TE2mlaKVpZWnlaBVoVWjVaTVoNWl1aHVp9WgNaA1pjWiNaU1oTWltae1oXWhdaT1o
# data /Wj9aYNog2lDaCNpo2ljaJNpM2nJNAqNRsugMWkympymoKloGpqOpqfl0GbRjDQTzUaz0xy02TQX
# data zUvz0fy0ubQALUgL0QpoRbQwLUKL0kpo82lLaEtpy2hraJtoW2hbadto22k7aHtpR2nHaGdp52jn
# data aZdo12iPaU9p72l/0z7QPtO+037QYq9VStFL08vQK9Ar0SvTq9Nr0mvT69Lr0xvQG9Ob01vQ29Db
# data 0tvRO9A70rvQu9F70AfQB9IH04fTp9N/of9KT6an0En0VHo6PYPOpLPpXLqAnkkX0cV0KT2bLqer
# data 6Vq6np5DN9HNdAvdRs+lO+hOeh59Nt1Fd9N99Dn0IL2AXkgvokfoC+jL6Svpa+hr6Vvo2+i76Xvo
# data v9MP0g/RD9OP0k/QT9JP08/Qz9LP0S/RL9Ov0K/Sb9Bv0+/Q79Mf0Z/Sn9Ff0F/S39D/on+kf6F/
# data o3+n/6AnMBIZpRilGWUYZRnlGJUYVRnVGNUZtRh1GHUZ9RgNGY0ZTRhNGS0YLRltGG0Z7RjtGR0Y
# data HRmdGN0YfRiDGIMZwxgjGCMZoxiTGFMY0xm/MJIZZEYaI53BZLAYbAaPwWcIGJkMIUPEEDOyGFKG
# data nKFiaBhaho6hZ+QwZjGMDCvDxshjuBkexhxGgBFihBnFjHmMEsZ8xiLGUsZyxirGasYaxjrGBsZG
# data xmbGdsYuxm7GIcZhxjHGccZZxkXGFcafjOuMG4xbjNuMh4xHjMeMJ4xnjOeMF4yXjFeM14x3jPeM
# data vxmfGJ8Zsdev5TIqZFTMqJpRLaN6Rt2MRhnNM1pktMpondE2o11Gp4xhGeMzJmZMzpiaMSMjOSM9
# data g5nBy+BnSDOUGeoMV0Z+RiBjXsayjOUZKzJWZ2zL2JtxIONIxrGM4xlnM85lXMh4mPFXxo+McswK
# data zErMyswqzKrMaszqzBrMmsxazLrMesz6zAbMRszGzObMlswkZmtmG2ZHZmdmV2YvZm9mP+YQ5lDm
# data MOZw5gjmKOY45njmBOYk5mTmFOZU5gzmL8xfmTOZqUwKk8XkMnlMATOTKWSKmGKmhJnFlDLlTBVT
# data y8xhGphGpolpY+YxZzP9zDnMucwgM8QsYBYyw8xiZglzPnMBcyFzMXMJczlzFXM1cwNzC3MHcxdz
# data N3MPcx/zAPMg8xDzMPMP5hHmUeYx5gnmSeYp5hnmOeZ55gXmJeZl5hXmVeafzGvM68xbzLvMe8wH
# data zIfMR8zHzCfM58wXzJfMV8w3zHfM98y/mR+YX5nfmN+ZP5iJrFKs8qwKrIqsaqyarHqsRqzGrKas
# data ZqzmrBaslqwkVitWa1YbVntWR1YnVjdWT9YA1kDWENZI1ijWGNZY1gTWJNZk1hTWVNY01nRWMovG
# data orMyWEwWi8VjCVhiloSVzVKx1CwdS88ysSwsB8vJymPNZrlZ+Swvy8eawwqxClnzWQtZi1hLWMtY
# data y1krWCtZq1lrWGtZ61mbWJtZ21jbWTtZu1l7WQdZh1lHWSdZp1inWWdY51iXWDdZt1l3WPdYT1hP
# data WS9Yb1nvWX+zPrK+sX6wYv8xZSl2WXZldhV2dXYNdm12HXZjdhN2M3YLdkt2W3ZHdmd2F3Zv9kD2
# data EPYw9gj2aPYY9lj2OPZ49kT2L+yZ7FQ2jc1jC9hitoatZevYFraNnct2sP3sOewgO8QuYkfZi9kr
# data 2KvZa9hr2evZW9jb2NvZO9m72b+xD7APsU+yT7HPsM+xL7OvsG+y77Lvsx+yEzgVObU4DThtOJ04
# data XTndOL05fTh9Of05AziDOEM5wzhjOOM5EziTOdM4MzjJnBQOmUPhpHNoHCaHxeFyhBwRR8qRcRQc
# data NcfBcXHcHB/Hz5nLKeAUcYo5EU4JZwFnMWcJZxlnBWcVZw1nHWc9ZwdnN2cPZz/nd85BziHOYc5x
# data zgnOKc5pzjnOJc5lzm3OXc4DzkPOI85jzhPOc84LzkvOK85rzhvO35wPnM+cBG4pbmluOW4lbhVu
# data NW51bm1uHW5dbkNuU25zbgtuG247bntuF243bg9ub24fbl/uYO5Q7gjuKO4k7mTuNO4v3F+5M7nJ
# data 3BQuiZvGpXMzuGwul8vnSrhZXClXwVVx1Vwd18C1cG1cB9fN9XND3ALuPO4y7nLuWu5m7g7uXu5V
# data 7jXude4N7kPuE+5r7lvuO+577gfuJ+5X7nfuD24CrwKvIq8SrzKvKq8Grw6vLq8+rzGvKa85ry2v
# data Pa8jrxOvM68LrxuvB683rw9vIG8IbzhvJG8UbyxvPG8CbzJvKm8abzpvBu9XXgqPyqPx6DwGL4PH
# data 4fF5Al4mT8zL4kl5Mp6cp+SpeTk8A8/IM/NsPAcvj+fi+XhBXgGvkBfmRXjzeFHeQt4i3hLeMt5y
# data 3kreKt4a3jreet4m3hbeVt423nbeft7vvIO807wzvLO8c7zzvAu8K7yrvD9513k3eDd5t3l3eQ94
# data T3jPea94r3lveO9473nfeD94Cfyy/PL8CvyK/Er8yvwq/Gr86vya/Nr8evz6/Kb8lvwO/I78nvxe
# data /H78/vwB/MH8Ifyh/OH8EfyR/FH80fwx/LH88fwJ/In8yfyp/On8Gfxf+TP5yXwGP4PP5LP4bD6H
# data z+Xz+Hy+gC/kK/gqvppv5lv5uXw738ufyy/gL+Qv5S/jL+ev4a/jr+dv4m/h/8Y/wD/KP84/yT/H
# data v8i/wv+Tf5t/j/+S/5r/hv8X/xP/M/8rP1FQVlBZUFVQTVBDUEvQXNBC0FrQRdBd0FswQDBEMEww
# data UjBTQBKkCdIFNAFDwBJwBUKBRJAtUAs0Aq0gR2ASWAQ2gV3gEDgFeQKPICAICgoFxYKIYJlguWCV
# data YI1gg2CzYJtgl2C/4JjghOCU4IzgguCa4JbgtuCF4K3gm+CHoFJm/cwGmc0zW2a2z+yY2S2zR2af
# data zCGZQzNHZ47LnJ6ZmknOpGRmZHIyszO1mTmZpkxbZn6mL9OfWZA5P3NF5qrM1ZkthC2FScJWwtbC
# data dsKewn7CAcKBwqHCUcKxwnHCCcLJQrKQKWQJ2UKOkCvkCTOFWqFemCM0Cy1Cq9AmtAsdwjzhbKFL
# data 6BHOEc4VhoRhYbFwgXClcJNws3CLcJtwn3C/8IDwkPC48KTwtPCc8LzwgvCi8JLwsvCq8JrwjvCp
# data 8JnwlfCd8C/hJ+E3YVlROVF5UVVRdVENUU1RbVEdUV1RPVEDUUNRI1FjUXNRS1GSqLWoraidqL2o
# data g6ijqKuom6i7qKeot6iPqL9oiGi4aIRopGisaJxogmiiaLpopihZRBJRRFRRuogmoosYogwRW8QX
# data CUSZIqlIJlKIVCKtaJbIIDKLLCKrKFdkFzlFeSK3yCvyieaKAqIiUbGoRLRAtEi0WLREtFS0TLRC
# data tFK0SrRGtFa0QbRRtEm0XbRDtEu0W7RHtFe0T3RQdEh0VHRMdEJ0RnRedEF0UXRJdFl0TXRTdFt0
# data R3RXdE/0QPRY9FT0TPRS9Er0WvRG9E70l+hv0QfRR9Fn0RfRV9E30XdRoriMuLy4sriKuJq4lri+
# data uKG4kbixuJm4jbiduKO4k7iruIe4p7iXuI94gHiQeLB4iHioeIR4lHiMeKx4nHi8eKJ4kniKeKp4
# data mniG+Bfxr+KZYrI4TUwV08QMMUvMFQvEmWKJOEusEKvFGnGO2CLOFTvFeWK3OF/sF88VB8RBcbF4
# data njgqLhHPFy8QLxIvFi8VLxMvF68QrxSvEq8VrxNvFG8RbxfvE/8mPig+JD4s/kN8XHxCfFZ8SXxF
# data fFV8Q3xTfFt8R3xf/FD8TPxc/FL8RvxO/EH8SfxF/FVcVlJJUkVSVVJNUkNSU1JHUk9SX9JI0lTS
# data QtJS0krSWtJG0kHSSdJF0k3SU9Jb0l8yUDJKMloyRTJV8qtkpiRFkiqhSOgSoUQiMUiMEqskV2KX
# data 5Em8Ep+kUBKRlEgWSpZIlklWStZJNkg2SjZLtkq2SXZKdkn2SPZLDkj+kByXnJaclZyXXJBclFyW
# data /Cm5KbkluS25I7kruS95IHkoeSx5Inkv+SQplVUuq2JW9azaWXWy6ma1yGqd1SGrY1anrC5Z3bJ6
# data ZPXK6ps1NGts1risSVlTslKzqFm0LGYWN0ucJcmSZSmyNFm6rJwsW5YzKy/LneXJys+KZC3IWpa1
# data KWtr1o6s37IOZB3NOpt1Lutm1u2sO1kvs15l1ZQ2kjaWtpL2kQ6QTpZOk9KkQqlIKpZmSaVSpVQl
# data 1UhzpAapUWqS5krzpLOl+dI50oA0KA1Ji6QR6TzpKulq6RrpWuk66QbpJuk26XbpDuku6W7pHulv
# data 0v3SA9LfpUekx6RXpFel16S3pPelD6WPpI+lT6TPpM+lL6SvpB+kn6TfpBWzK2XXyK6dXTe7XnaD
# data 7IbZjbLbZnfL7p7dI7tv9pjsidmTs6dmU7Np2exsbjYvm58tyZZly7M12brsWdm27NnZ3uxAdmF2
# data UXZJ9vzs5dmrszdlb8nekf179qnsC9kXs29nP8h+lP0y+1N2OVlTWXtZR1lnWXdZD1kfWV9ZP1l/
# data 2QDZINkQ2TDZONl42WTZFNkvshQZWUaRpcvosgwZU8aV8WQCmUSWJZPJlDKtTCczyIwyk8wss8lm
# data y1wyj8wrmyMrka2WrZGtk62XbZZtlW2TbZftkO2XHZD9LjsoOyI7KTslOyM7J7ssuyq7KbstuyN7
# data LHsiey57IXspeyV7LXsjeyt7J3sv+yD7KPss+yL7KkuUl5ZXkleT15bXldeT15c3ljeRN5U3k7eU
# data J8nbyDvIO8o7yTvLu8p7yHvL+8n7ywfIh8qHyafIp8t/kZPkDLlILpZnyQ1ym9whz5O75Plyvzwk
# data L5aXyBfKV8hXydfK18nXyzfKN8m3yXfKd8l/kx+QH5EflR+Tn5Sflp+Rn5Vfld+U35Y/kD+SP5G/
# data kL+Vl1aUVZRTVFRUUlRX1FA0UjRWJCnaKNoq2is6Kjoruiq6K3opeiv6KPoqBitGKJIVJAVZkaag
# data KKgKmoKuECukCpVCrTAoTAqzwqpwKFyKfIVPEVFEFcsUyxUrFDsV5xTXFTcVtxV3FfcU9xUPFS8V
# data rxTvFX8rPih+KMooqyqrK2sqaysbKBsqGymbKJsr2yjbKzsoOyk7K7souym7K3soeyp7Kfso+yn7
# data KwcqBymHKocrxyjHKycpJyunKqcpZyrJyjQlRUlVcpRcZaZSplQoNUqt0qi0Ku1Kl9Kr9CvnKAPK
# data kLJAWaQMK+cpS5TzlQuUi5SLlUuUq5SrlWuV65TrlRuUG5WblJuVW5TblTuUu5V7lHuVB5S/Kw8q
# data Dyn/UB5RHlUeU55UnlNeUF5UXlJeUV5T3lTeVd5T3lc+VD5SPlY+VT5Tvla+Ub5XflJ+Vf5QJqgS
# data VaVVZVWVVFVUNVR1VfVVDVQNVY1VzVUtVEmq1qo2qraqDqqOqk6qLqruql6q3qo+qv6qwaqhqmGq
# data 4apRqsmqKaqZqhQVVUVTsVRCVZZKo9KrZqkMKovKprKrHCqnyqXKV/lVc1UhVZFqsWqtaoNqo2qz
# data ap/qgOqQ6rDqiOqY6qTqlOq06ozqrOqc6oLqkuqy6orqmuqW6oHqpeqV6o3qreq96qPqk+qr6rsq
# data UV1GXV5dQV1RXVldVd1Q3UjdXN1CnaRuq26v7qDuou6m7qPuq+6n7q8eqB6sHq4eoR6lHqeerp6h
# data TlNT1Blqppql5qi5ar5aqBaptepZaoPaqDapbepctVvtUeer/eo56hL1fPVC9RL1MvUK9Ur1avV6
# data 9Sb1FvUu9R71PvVJ9WX1NfV19V31PfUD9SP1E/Uz9XP1C/VL9Tv13+qP6m/q7+of6gRNoqaUpqKm
# data iqaqpqamlqaOpp6mvqaBppGmiaapprmmlaaNpq2mnaaDprOmi6a7premn6a/ZoBmoGaQZrBmqGa4
# data ZoxmnGayZqpmuuYXTbImRUPSpGsyNUKNSCPWSDRqTY7GocnTuDUeTb7Gr5mrKdAUasKaYk1EU6JZ
# data oFmkWaJZplmv2aDZqNmk2azZodmr2a85pDmqOaY5rjmjuaC5qLmqeax5rnmrea/5oPmsSdSW1dbW
# data NtO21vbWDtQO0g7WDtUO147QjtWO107Q/qpN0ZK0aVqKlqpN19K0dC1Dy9RytDwtXyvWZmnVWo1W
# data pzVpzVqbNlc7W+vVhrXLtJu0O7Q7tbu0e7R7tb9p92t/1x7WHtUe157UntWe017UXtHe0t7T3tc+
# data 1D7SPtE+077QvtK+1n7UftF+0yboSulK68rpKuuq6qrp6ujq6xrpmula6Frpeun66QboBukG64bo
# data hunG6mboSDqpTqFT6dQ6jU6r0+mMOpPOrLPqbDq7zqnz6Py6ObqgLqQr0BXqIrp5uhLdfN0S3VLd
# data ct1q3RrdJt0+3XHdJd1V3U3dLd1t3T3dA91D3QvdK90n3WfdN90PXWl9GX05fQV9JX1lfXV9TX0d
# data fV19Q31jfTN9C31rfRt9W317fUd9J31nfVd9D30vfX/9QP1g/VD9GP04/QT9JP1k/TT9dP0M/S/6
# data mfoUfao+TU/Rp+sZeqZeos/Wy/RKvVqv1ev1Br1Jn6v36H36gD6oL9BH9PP0C/QL9Uv1y/TL9Sv0
# data K/Wr9Kv1a/Qb9Jv12/X79Yf1f+hP6M/qz+uv6v/U39Df0T/QP9Q/1b/Uv9F/0H/Vf9eXz6mcUyWn
# data ek69nOY5bXPa5XTM6Z8zLGd4zoicKTnyHEWOPicnZ1ZOXo4/Z05OMKcgpzAnkjMvJ5pTkrMwZ3HO
# data kpyVOWtzNuRszNmUsyNnd86enL05+3MO5fyRcyTnWM6JnJM5F3Mu5VzOuZpzPedWzu2cxzmvcj7m
# data fMmpNKvFrKRZ7WZ1mtVtlmSWetbSWWtnDTKMMIwzWAzFhhLDfMMCw0LDIsNiwxLDUsMyw3LDCsNK
# data wyrDasMawzrDesMGw0bDJsMWw1bDNsN2ww7DTsMew17DPsNvhv2GA4bfDQcNhwyHDX8YjhiOGo4Z
# data jhtOGE4aThlOG84YzhrOGc4bLhguGi4brhiuGv40XDNcN9ww3DTcMtw23DHcNdwzPDA8NDwyPDY8
# data MTw1PDO8MLw0vDK8NrwxvDW8M7w3/GX42/DB8NHw2fDF8NXwzfDd8MOQYEw0ljKWNpYxljWWM5Y3
# data VjBWNFY2VjFWNVYzVjfWNNYy1jbWMdY11jPWNzYwNjQ2MjY2NjE2NTY3tjC2NCYZWxlbG9sY2xrb
# data GdsbOxg7GjsZOxu7GLsauxm7G3sYexp7GXsb+xj7GvsbBxpHGkcbxxinG2cYZxqTjSRjqjHNSDdm
# data GJlGvlFgzDRKjNlGmVFh1BoNRrNxttFtzDcGjGHjPGPUWGJcYFxsXGZcZ1xv3Gjcbtxh3G3cY9xn
# data 3G88ZDxmPGE8ZbxgvGi8YrxlvG28Y3xgfGh8YnxpfG18Y3xn/GL8akwwJZpKm8qYyprKmSqbqpiq
# data mmqYapnqmOqa6pnqmxqYGpqamFqYkkxtTG1N7UztTR1MHU09TL1MfUx9Tf1M/U2DTENMw0wjTaNM
# data Y00TTZNMk01TTL+YZppSTWkmgSnTlG0ymkwmq8lmspscpjyTy+Q2zTWFTIWmsKnYFDHNM5WY5psW
# data mBaaFpuWmFaYVppWmdaY1prWmTaYNpo2m7aZdpp2m/aY9pr2mX4z7TcdMP1uOmg6bDphOmk6Zbpk
# data umy6avrTdM103XTDdNN0x3Tf9MD0yPTY9MT01PTM9Nz0wvTK9Nr0xvTW9M703vS36aPps+mr6Zup
# data lLmcuaK5krmquZq5urmGuaa5lrm2uY65nrmBuZG5mbmzuZu5h7mnua+5v3moeax5vHmieZJ5snm6
# data eYb5V/NMc7KZbE4zM8wcM88sMIvNErPUnG1WmLVmnVlvzjHPMhvMRrPJbDE7zbPNXrPfXGguNkfM
# data 88yLzEvNy80rzZvMO827zL+Z95sPmH83HzYfM58w3zM/Mj81Pze/ML8zvzd/MX81fzcnWBItpSxl
# data LGUt5SxVLFUtNSy1LHUsjS1NLM0szS0tLUmWVpb2lo6WTpbOli6Wbpbulh6WXpbelj6WvpZ+lv6W
# data AZZBlqGW0ZZxlgmWSZZpllRLmoVu4VskliyL1CKzyC0Ki9ais8yyGCxGi8Viszgtsy0ui8eSb/Fa
# data /JY5lgJLoaXIErHMs5RYFlgWW5ZYllqWW1ZYVlpWWVZb1ljWWtZZ1ls2WDZZNlu2WbZbdlj2WPZa
# data 9lsOWv6wHLEcsxy3nLCctJyynLactZyznLdcsFy0XLZcsVyzXLfctNyy3Lbcsdyz3Lc8sDy0PLO8
# data sryxvLd8sHyyfLEkWktZS1vLWMtay1nLWytYK1qrWKtZq1trWutY61rrWxtZG1ubWNtZ21s7WTtb
# data u1i7WXtYe1l7W/tY+1r7WwdYB1oHW4dbR1nHWsdZJ1inWadbZ1h/sc60plkpVqqVZqVbGdYMK8vK
# data tnKsXCvPyrcKrJlWoVVkFVsl1iyr2qqx6q051lnWXKvdmmfNt86xzrUWWoutEWvUOt+63LrCutK6
# data yrreusG60brJutm61brNut26w7rTutu6x/qbdb/1kPUP6zHrCetp6wXrJesV63XrDest623rHesD
# data 6xPrU+tr6xvrW+tH6yfrN2uirbStjK2crbKtiq2qrZqtuq2mrYGtia2prbWtja2trZ2tva2Hrb9t
# data sG2Ibaxtho1kI9vSbBQb1ZZhY9kENqFNZBPbsm1ym9KmsmlsOpvF5rA5bXk2l81ty7cV2IpsEdsC
# data 2zrbRttm23bbDttO2x7bPtt+20HbUdsx20nbGdtZ23nbJdsN2y3bbds92wPbQ9tz22vbV9sPW5Xc
# data mrm1c+vnNsptntsyt1Nu59x+uf1zB+QOzB2UOzh3SO6o3PG5E3In5qbkknNpuexcfq4sV5GrzdXl
# data 6nMNubbc3FxHrje3ODeSuzh3ee7K3LW563LX527L3ZG7P/do7uncM7nncy/mXs+9n/sk90vuj9yy
# data 9pr2evZ29g72/vbB9in2qfZp9un2GfaZ9jQ7zc60C+0iu8SebdfadXa9Pcc+y26wG+0mu9lusc+2
# data u+xuu8c+1x60R+zz7Ivsi+3L7MvtK+wr7avt6+zr7Rvsm+1b7FvtO+2/2Q/aD9v/sB+1H7Mft5+y
# data n7afsZ+1X7BfsV+1X7PftN+y37c/sb+wv7S/tr+xv7W/s7+3f7R/sn+3JzhKOUo7yjsqOCo6Kjmq
# data Omo5ajvqOuo7GjgaOZo4mjlaOpIcrRxtHB0cXR09HL0d/RyDHEMdwxzjHOMdExyTHVMdvzpIDrKD
# data 4WA52A6OQ+KQOhQOlUPvyHHMchgcFofVketwOlwOj2Ouo8BR4ljuWOVY7VjjWOfY5Nji2OnY4/jN
# data cdhxzHHccdZxznHecc1x2/HA8dTx0vHJ8d1R2lnJWdtZ11nP2djZ0pnk7Okc4BzsHO4c7RzjnOyc
# data 4pzpJDnJzgwn08lysp0cJ98pcAqdIqfEKXXKnGrnLKfBaXSanRanzZnrdDpdTo9zjjPkjDgXOhc7
# data VznXODc4tzl3O/c7DzgPOQ87jzpPOc85LzgvOq84rzpvOe867znvOx84HztfO9843znfOz86Pzm/
# data Or87S+VVyquRVyuvdl7DvEZ5jfNa5rXJ65jXKa97Xu+8vnkj8kbn0fLoedw8fZ4xz5xnzbPn7c87
# data kHcw71De4bw/8o7kHc07lnc870TeqbzTeWfyzuady7uU92fe9bybeffyHuQ9zHuW9yrvXV7C7PKz
# data h84eP1s7O2/27NlzZ5d3tXVxXSLXfNcC10LXItdi1xLXUtcy13LXCtdK1yrXGtda1zrXetdG1ybX
# data ZtcW11bXNtd21w7XTtdu1x7XXtc+12+u/a4Drt9dB12HXIddR1xHXcdcx10nXCddp1ynXWdd51zn
# data XRdcF12XXJddV1xXXX+6rrmuu264brpuuW677rjuuu657rseuB66Hrkeu564nrmeu164XrpeuV67
# data 3rjeut653rv+cv3t+uD66Prk+uz64vrq+ub67vrhSnAnuku5S7vLuMu6y7nLuyu4K7kru6u4q7qr
# data uau7a7hrumu5a7vruOu667nruxu4G7obuRu7m7ibupu7W7hbupPcrdyt3W3cbd3t3O3dHdwd3Z3c
# data nd1d3F3d3dzd3T3cPd293L3dfdx93f3cI9xj3ePcE9yT3cnuNHeGm+nOdAvdcrfGrXXr3BZ3rjvP
# data Pdvtdgfche6mnmae5p6WniRPK09rTxtPW087T3tPB09HTydPZ08XT1dPN093Tw9PT08vT29PH09f
# data Tz9Pf88Az0DPIM9gzxDPUM8wz3DPCM9IzyjPaM8Yz1jPOM94zwTPRM8kz2TPFM9UzzTPdM+vnpme
# data ZE+KJ9VD9qR5KB6qJ91D8zA8GR6mh+Vhe7genkfoEXukHrlH4VF6VB61x+yxeXI9sz0uj98T8JR4
# data Fnk2eDZ5Nnu2eLZ7dnp2e/Z69nl+9xz0HPYc95zwnPKc9pz1XPJc9vzpuea54bnpueW557nveex5
# data 6nnmee555Xnn+cvzwfPR88nz2fPF881TNr9ifqX8KvnV8+vkN81vlt88Pym/VX6H/I75nfO75nfL
# data 75HfJ39A/sD8IfnD80fkj8wfnT8uf3z+hPyJ+ZPyZ+T/kk/O5+YL8kX54vysfGm+LF+Rr8rPyTfm
# data m/Nz8x353nxffiA/kh/NX5W/On9d/sb8nfmn8rlenpfvFXiFXpFX7JV4s7xSb7ZX5pV7FV6lV+VV
# data ezVerVfn1XtzvLO8Bq/Ra/ZavFavzZvrtXsdXqc3zzvb6/J6vPler9fn9XvnegPeoDfkLfAWeou8
# data YW+xN+KNeku8i7zLvSu8q7zrvRu8W707vHu8e737vQe8B72HvH94j3hPec94z3rPey94L3qveK96
# data r3mve294b3pvee9673sfeB96H3ufeJ96n3lfeF96X3vfeT94P3o/eb95E3yJvlK+0r4yvrK+cr6K
# data vkq+yr6qvuq+Gr6avlq+Or56vvq+Rr7Gvqa+Zr7mvha+lr4kX1tfF19XXzdfH19fX3/fIN9g31Df
# data CN9I32jfON8U3zTfdN8M3y++X30kX6qP4mP6WD6Oj+8T+yQ+hU/pm+Uz+kw+i8/qc/pcPr9vri/o
# data K/AV+Yp983wLfAt9i3xLfSt9q31rfet8630bfJt8m31bfFt92307fDt9u3x7fft9B32HfH/4jvlO
# data +U77zvjO+s77Lvuu+a77bvju+O76Hvoe+R77nvle+F753vs++r75vvtK+cv4G/qb+ZP8rfzd/D38
# data A/yj/GP9E/wT/ZP8k/1T/FP90/zT/b/4Sf40f7qf5s/wM/0sP9vP8Qv8mX6RX+LP8kv92X6ZX+FX
# data +lV+tV/j1/pn+Q1+oz/X7/Dn+V1+t9/j9/n9/jn+sL/Yv9C/yL/Sv8a/1r/Ov9m/xb/T/4f/qP+Y
# data /4T/pP+U/7T/rP+6XzEnf87aOUfmDJ2bOdc799jcS3OHBoSB3IA94Ag4A3mB2QFXwB3wBPID3oAv
# data MCcwNxAIBAMFgaJAOFAciATmBaKBksD8wILAwsCiwOLAksDSwLLA8sCKwMrAqsDqwJrA2sC6wPrA
# data hsDGwKbA5sCWwNbAtsD2wI7AzsCuwO7AnsDewL7Ab4H9gQOB3wMHA4cChwNHAkcDxwLHAycCJwOn
# data AmcCZwPnAhcDlwKXA1cCVwPXAtcDNwI3A7cCtwN3AncD9wL3Aw8CjwKPA08CTwPPAs8DLwIvA68C
# data rwNvAm8D7wLvA38F/g58CHwMfAp8DnwNfAt8D/wIJAQTg6WCpYNlgmWD5YLlgxWCFYOVgpWDVYJV
# data g9WC1YM1gjWDtYK1g3WCdYP1gvWDDYINg42CjYNNg82CzYMtg0nBVsHWwTbBtsH2wQ7BjsFOwc7B
# data LsGuwW7B7sEewZ7B3sE+wb7BfsH+wQHBgcFBwcHBocFhweHBEcGRwdHBMcGxwXHBCcGJwcnBKcGp
# data wWnB6cEZwV+CvwZnBlOCpGBqkBykBKnB9CAtSA9mBJlBVpAd5AS5QV6QHxQEM4PCoCgoDmYFpcHs
# data oCwoD6qCxuDj4JPg0+Cz4Ivgy+Cr4Ovgm+Db4Lvg++Bfwb+DH4Ifg5+Cn4Nfgl+D34LfgwmhxFCp
# data UOlQmVDZULlQhVDFUKVQ5VCVUNVQtVD1UI1QzVCtUJ1Q3VC9UP1Qw1CjUJNQ01DzUMtQUqhjqGuo
# data R6hnqFeod6hPqG9oUGhwaEhoWGh4aGRodGhMaGxoXGh8aEJoUmhyaEpoemhmKDlECdFDGSFmiB3i
# data hfghQSgzJArJQoqQMqQKqUO5IXvIGXKFPCFvyBcKhApChaGiUCS0LLQ+tCm0NbQjtDu0J7Q39Fto
# data f+hg6FDocOiP0NHQidDJ0KnQ6dC50MXQ7dDj0JPQ09Cr0LvQ36EPoU+h76GEgsSCMgXlCsoXVCio
# data WFC1oFpB9YLaBfUKmhQ0K+hY0KWge0HPgv4FAwqGFvxS8GtBSgG5gFJAK2AUZBQwCzgFggJ5gaJA
# data VZBTkFvgKvAU+AvmFAQKCgvmFywqWFWwpmBdwcaCzQUPCx4VPCl4WvCs4HnBi4J3BX8V/F2gLFQV
# data qgs1hdpCXaG+MKdwVqGh0FhoKjQXWgqthbbC3EJ7oaPQWZhXOLvQXegp9Bb6Cv2FcwsDhaHCgsLC
# data wnBhcWGkcF5htLCkcH7hgsKFhYsLlxQuLVxWeKrwbOG5wvOFFwuvFF4t/LPwZuGtwkeFjwurFtUo
# data 6lo0syi5iFXEKeIV8YsERZlFwiJRkbhIUpRVJC3KLpIVKYqURaoidZGuKKdoVpGxyFRkLrIV5RbZ
# data ixxFzqLZRa4iT5G3yFfkL5pTNLcoUBQsChUVFBUWFRUtKVpeJAqLw5JwVlgazg7Lw4qwMqwKq8Oa
# data sDasC+vDOeFZYUPYGDaFzWFL2BbODdvDjrAzPDvsCrvD3rAv7A/PCc8Nh8IF4cJwOFwcjoTnhaPh
# data kvD88ILwwvCi8OLwkvCy8PLw+vCG8NbwtvD28M7w7vBv4f3hA+FD4ePhE+Gz4fPhK+Fb4Tvhh+Fn
# data 4RfhV+FP4S/h0sUViqsX1y5uXtyquFtxz+JBxYOLRxSPLB5VPLp4TPG44vHFE4qnFE8rnlE8szgn
# data YoyYI5ZIbsQecUScEVfEE8mP+CL+yJxIIBKMhCPFkUgkGimJzI8siCyMLIosjiyJLI0siyyPrIis
# data iqyJrI2sj2yIbIxsimyObIlsjWyLbI/sjOyK7I7sifweORg5FDkc+SNyLHI8ciJyMnIqcjpyJnI+
# data ciFyMXIpcjlyJXI1cj1yI3IzcityN9I82iLaMpoUbRVtE20bbR/tEO0Y7RTtHO0S7RbtEe0Z7RXt
# data E+0b7RftHx0QHRgdEh0aHRYdER0ZHRUdHR0THRsdFx0fnRCdGJ0UnRydGp0WnRFNjpKiqdG0KCVK
# data jdKirCg7yo3yovyoIJoZFUZFUXFUGs2OyqOGqDFqiTqizqgrOic6NzovWhJdGt0c3R7dFd0T3Rs9
# data GD0aPRk9FT0dPRu9EL0SvRa9Hr0RvRW9Hb0bfRB9FH0SfRp9Ff0U/RL9Gv0erVxStaRaSY2S2iX1
# data SxqWtChJKulc0q2kX8mAkkElQ0qGlowumV4yo8RYYiqxlthKckvsJY4SZ0leyewSV4m7pKgkXFJc
# data UlIyv2RIQkLCcKhMZA0i2xLZh8jSRJYjsg6R1YisSmQbImsR2Z7IUkQ2ILIikZWI/DnUuPLdmEiM
# data lyG2J1YeNzX5v6aVJtb1cz4bDI2+Hxs7elqCPkmhlXKSBiaxOcykzklZ8vioIEOCkiRDHJvFkmXJ
# data 5V0UWVmi2L/0KenCzJBzMFfFkckFWRIs0K8fihkyFl+g4LBi//I0pmWI2X17J81K+Hf4d/h3+Hf4
# data d/h3+Hf4d/h3+Hf4d/h3+Hf4d/j/4fBgbkLCEmheLTFhfdXEhGiTxIS5aK13rp+YQMK02P8naTGs
# data go1Q8e+EhB3I3+EYtP2WkHD0c0LCWYyzMC9xKHJQYkL5KYkJlaF3/8SE6khp+8SE2siznePLPZuc
# data mPAK3sHEIYkJH5D+lokJX5A/oDSWdWC5qh8SEioCuUpiAgVqYrw18hdsaxpkAB8kIAc1GMEeK3dI
# data THAhvTAHCiACi0DWKzGBjvU0Lp2YIEC2QcqRoQqJCbOQtIr4fqQfiiGpY2LCEmQpbP86JB/zdyC3
# data IH9HypAnkQuQl5Ee5B1kIdb7LLYe5FvkJyiN75+P76mKXImsj2wJXaEPjIQJXxISWmDZhtjfJsjj
# data OM4/970trG2TmKCplJhw9a+EBCPyI9KOvI30ID1fExICyEcov4FijDfBtOqwEOOrYQf8DifhRmxZ
# data eANfoGzlxIRa0ATaQncYCKNhBrBBDWbIh0JYCKthK/wGx+AC3ISXleM9Qj+wLV8q/nMd1UaWxfc1
# data QlZB1oam0A66QktMbw8vPyUk9EG5G8YHI0dBq1KJCVOQJMgAYaX4d5TCceqD7xgMY6E9ytORJIiU
# data x/kvHz/fsXMcO4+xc5cD1orx81ZQMX4eV1WMn999cBTOww14BG8qxr/rb5y/b9C+TmJCGUyrjO2s
# data jPz8MSGhLrIMys2hLhzGtjfHtLbQEe4lYh+Rga/xe/Eu1rMZtNheE+zCOB15AHkETkHs3wC4iLwO
# data TyrEt6EfcjTMABoIQVMhfo3Hru/Yvsau327IAaXj1/Ao5EyYCLMhF8u7K8Sv/9i1uZJYtwPfb8Px
# data coEPhuKeCpb/5ziuhA2wHfaVj1/vh5Hj4CRcgEewAvv6BvkFnN0TEypg/bWgObSF7sT3lcb8v8vh
# data mEKl8vH7piayQeycQTfoC8OJ74jtz1RkKtBBAHLQlY+vLx/bT8O6CpF8ZBDJQWaBCmaBDV6BC+ZA
# data ESwtFz9GsWOzHuPb4CCcgotwCx6Wi39HCdZZXBafQS5EroD1sB1+gz/gJFyAW/AU3sBnKId11IaG
# data kARdYSiMh+lAwjW+4O/49bEG66+Oz2xG1kM2hdbQHjpDd+gHQ2EkTIDpQAIa8EEGWrCCBwJl4/vQ
# data F9+xDd+1Fw7BEJSHw8TYd2OZUcgZkArnMb88plUmPrsL27OtTGLCbjiA8f3II3AOrsBNeAzP4TX8
# data XSb+uaNY1orxXq1xnJF+KIQS+PojIWEpcg2x7BksOw3jl5EpyHRgw2xsy2DcExKMKyGHWP4mlisX
# data +17kLJzDGhhvCh2hHwyFMcSyr7BMCZb5G7kUuQY2wy44AtfgAbyCT6Xjn8nG9boP93hZlB8iY/fp
# data EEzbiHEDsgqm14b60BnP6/5V/jmX2+E7xu/+L/foKOI+nUjcpxTggCj2O1U6fg/NIq7P2D0Su+9i
# data 91hsiJ2jhtiOFvAa3/OBOKex8xY7zz/PbWx77xLPmJ7Yvpbf/tm22NAOn+8KfWA9pv3n9XECYtdG
# data 7PkQW+9O+BNuxvYLnhDrGIzPMjD+pTn2CeMTgYeyBJSQA1aInd/YufRDIWjxPF2IXFEq/lsRey7E
# data rpP/2r/Y8YbrifFnqALjT5EvoSKWf4vkYpoY/sL4V0jE9HJQBWpCvVLx348usWMCQ2E8TIZppf45
# data V7HjEhsGYB2jYArkYr0kJA04oAQLzIGSxPh5WA87YT8cgXPEuXHjs1dwvc5F3kKGkQ9jdazYuYrV
# data s5AfkN+hLD5TBWpDU2gNsX+tvCexrr0NE/9L8Y/4+NUmcR1Qd4jlqmpxXRrHlWsVN7F6nKp53BJ8
# data PiavUeJ/6fIlPp40GM8t/F7LcRxY+P06g3rehtqJ/1XfuwwvUUf8Cw7BTZT1mGeFIHhgI6Zvhsdw
# data F67DJejSAOcSBsBplIchhfXwvEJObxDft9v4viU1UZ+AtFrxaY8wrYAoR2vGpwWxrRqMGyEPfHC6
# data 2j+fidUbMjEtm/hcg8/xz8TqS7G6U2z4C8v0xPwBMBzGwVRIBiqw/mMbvmLZ5zVQb4VvUAbzKkNd
# data SCK2qTS+YznmrYMd8Bv8AaegAOfpIvJujfiyW/DbL8G4EnLACnMhDAtq/PO9ItwPvVAeAqNhEvwS
# data +w7UmclIBvCIdVb6HHvphmc01ITGkAQdiPk1MX8nzv9+OAKn4RLcgPuwMVYXxPXyDONv4VP1f7Yj
# data dvwWoryCmBarY26qHq9/xobmmM9COROyQQNGsIMHAlD8H+trGztWOAa9MG0gjIOpkAzU/1iuC5br
# data DYOgWWy9zfDMrB7fzs7/sdxtnPtHMBLLTYhdoxj/CKWwTEWoAfX/Y/npWCYf84NQAutgH5yAS/9x
# data HcUydt3E9j92Hcauz9i1FbuGYvteAfuwFPN/1rFjQ6yO3gfPtX24f2JtqVibahOukYV18WxA7ocj
# data sGYAnjf4TOweitXfY3X2WP2xDFFvjNUfY7+/p7HsJfiE5W4g79eMP7uf1Yy3097G5kHs+R37DUqo
# data Fb9XK9WK/0bVqRWvvzVGJkEHYt/+z7bfNYyXx7SacAX35V0YiPFe2P7nGB+CHF0t/tlPY/F8hYRx
# data uBegInxE+Qv8gNIoV4AqUB1qQ31oAs0hCdpBZ+gOvWEADIZhMBLGwkSYBi2xjb8iU4EKGcAFEchA
# data DXowgR1mQz4EoAjmwSJYAethC+yEfXAA/oDjcArOw2W4BrfgLjyEp/AKGDjf72L7C18gYTye2VAR
# data qkEtqA+NoRm0gnbQCZKwH3XwmdKo43VDuSf0hUEwDEbBeJgE02AMlvsFmQJpQAfHd7SLsQ4Wxnkg
# data BCkoQQs5YIJcmA0+CEAhpONzTOCBHDQQiX0GaQYvBCEcOz+TcG0gF8NK2ABbYRfMx2cWwTJYDeth
# data K+yCffA7HIZjcBouwlW4CXfhATyBl/AW/oJP8B1KT8B1CJWgGtSGBtAMkqAtdIQu0AP6wEAYCsdi
# data dWBkPuo045CTYDqkAAXowAI+iCAblKABPZjABk6IoF7mRvogAEVwEed+HnIBLIGVsAY2wjbYBfvg
# data IByB43AapuA8nkNegj/hFtyDh/AUXsI7+Bu+QOJE/GZDJagGtaE+NIHmkATtoFNsGZyPI9AN4z2h
# data LwyEYTAKxsEkmA7JkAY0YAIPhCABGahhFljADrPBC0EogggsgCVwLdbmQa6FVni2bURuhV2wF36H
# data P+AYnIbzcBneof59DXkL7sHj2HbifD1Hvoa/4BN8h9K4BitCNagF9aEpJEFb6AQ9oB8MhVEwHqbA
# data NJyr6ciZQAIqMIANmZjHR4pACkrQYpoWaQAz2MEFXghAEcyD+bAEVsAa2ACbYTvshv1wCI7CKTgL
# data F+AyXIPb8BCewSt4Bx/gK5SajPMOFaEa1IK60BCaQRK0gR04Xu2RXaA79IEBMBhGwBiYAJNhOswE
# data MqTj2ZGOzAAOZIIE5KCBWWAGO7jBByEohhJYDCthPWyD3bAfDkNHrPsY8jSch0twDW5BDVyfiXAP
# data 448mx9s/x1vE8weRp4m8TuS1TvF8SJQ/EVmxZTxrE9mUyHZE9iByKJFTiTQ2i7e5eC3jmU2kgchY
# data PS2Ws4myn0hPw3gGiXIJkauJ3Erk4Zbx9twZIv8k8j6Rb4gskxTPykTWTYq3ARsS2YHIvkRmNIq3
# data DVs2jufwpHiOS4q3G/9qFM/LRM4kptOIZBIpIPJxo3gbs3PTeIqT4qkmslfTeNvSkBRPJ5FBIhcm
# data xdudG4k82Tieu4nyUSLvEvkqKd5n85XICk3jWalVvP8tVq+KZX2i3IzINkT2aRXvs6M3ieeCpvFc
# data 3iTej3eUyANE3m8S76diNI+nmEgdkYNbxdvRY4kkE8klUkykmkgfkfNaxdvegebxXNA83g5f2Sqe
# data m4ncT+SFVvF+tZtEviSS3Dyef7WK97f9ILJy63jWah3vi6O1iGcTotyWyC6t423N743jOZAoTySy
# data VpN43sR8ek+cs6bxJLWOZ0brxP/3PUCTDvFj0orIjkT2ILJ/h3/6/GI5hihP7hDv30pBpkNmh/i1
# data qibSRmSgQ7zfaUGH+LW+qkP8XtzSIb6NuzvE+zZ+Dv9bv8h/9nfErouf/bixayl23f7sJ4ntY4jo
# data y4wdr//sM4n1q5hax/tWHK3jfbr+1vH+XhnRB2wl+oFjfcKxPqNYv2YxllkC61r/937JWH/kzz7U
# data Ha3j/fy/t47325xEXoY78Bjeto6/V/DhvNbpgWVj5wFthfJQExpDG+gGA9rE+yVf/eyTRHkizAQa
# data 8Nv80696kuhr/dkXu4Hon1W2iZ8rY5t4f6yA6C+N9aXyif7An/3psX70OVgu1oZZjtwCy5vG+5wO
# data YPwEXILb8BTet4n3j8f6w79jvGzbeF95dWRDaAVdoB+MgEmQDFTgghR0YIN8KISFsBq2wm/wB5yF
# data K3AXnsPfkNAuMaEqNIKW0BUGtfunb3kMxqcBGRggbhfvK471H//s51W3i/cJNiX6BGP9hLFjbMZ0
# data F8yBCKyATfAbnIeNOCav8DtyA+Otm8ff2cTe3TxC+T2Ub49zC62hH0yBtPbx9zyZSAUcwjr0SCfM
# data gQisgK2wBw7CKbgDb+ALVOgQP06x66tuh/+5/XYM7bSz9f5pv/1sz8Xab28x/xMkoPwe5S9QCm26
# data DlAR6kGr+v+0+WLtvXEwFeXpsfeCRPuPhuyMFCCl0Cs2DdfNyth7OJRtEIAFsKo+0R9YG8cXKkB1
# data mAjbUWfsWwfXY514O3Y40dcc6x+O9QcPwfTRMAm4WF4MCpgB+/DZw3ASLsENKIP29H1kLbR5nyHf
# data wlcoh/2sAY2gNfSArnhGDK0X71sZj5wGKZAO7HrxfqlY30usXzMV3ydDWQv0WF8XcjYEoLhe/D3G
# data EuQ62AG/QawfOjbEtutr/fi2lW6A37wG8f2N7ff2/9j+2L7EjsH9/2G7f27Pz+2LbXtNrKteg/g+
# data xLY/th8tGsS3+efxjh3n/+pH/xx/X/uzry7WR7cLYv15sX6800Qf3XWizy7Wd/ezny82xPoxYv0P
# data Cagj38R2PIDn8A4+QyK2tzLUhSbQFrrEzi8MgwnwK6QDD7JBD7ngrvvPe+YijCfju+YjV8C6ukRf
# data /dj/+7vRd1hmLJbZA6ehDxyAH/AXnnVHkD2I6UOhey1c67A+No7rdxzRTzgTmQES0EAuzMEyXmQE
# data VsBW+A1OwmW4D2/gC9G3EusfsmOd//U+Fn7BMSpG0pHrkFykHEx14t8zBNMKML4AlsNElHchj8HZ
# data OvF1/rx3GkILaAddoU/t/36+Y/dH7JqNXav/ed/8PPceoq+2BJbBz/7d7bH7Cg7BcThbO359xK6b
# data n/fmPOJvAa5g3gN4Cz+gHLaxKtSBxpBU55/r/P+8l2ND/Sl4JkIn6A8jpyT+f/6dwjRMJwM39rcE
# data /8MysWFW7O8GwP+/LBMbijF/Caz7vyy3A/N/h5Nw+X9Z9uc7ZxquWX6sL5F4JyjD+M/3Fdpq8fcS
# data JmTs3YQD+fO9ws93CrHh5zP05/N8G8b3w/Gq8Wf73ar//Rn+89neuFr8Gd62WvxZHHt+x57Tsed2
# data 7L5NJvrsOuAe6QMjYEqsnoLfkRPwBiqirtUEOhPZl8hFjeIZa4MMIXIikgoimAVFUAL74ARch+fw
# data DsqgDTcGKmF/fkXyQQsm8EEYNsEeOAZn4QFUQX1uBqTG2iVgBj8UwpLY32LAcbjYOV6324vf4vcY
# data /wKluuDzXeJ1w/M4lvUw3qJLvN4Vho4Y79El/hs8gMhfkHQQEZnbJV4f8yLXwnY4C9fgATyHr1Cx
# data K65h6NM1Xt8bRuTYrvF6zhQkAzK7/vc2rZoo24h0EelpEM/VRPkPIm8QWa1bPBsQ2YbIzkTG3h3E
# data cjhRnkLkc2K9LKJMIspWohwlcmXPeK4lyruIPELkUyITuseTRqynMVEeROR0IklIDcyBMqjzchrE
# data 6/KqxvFs3COebZDdoC9Mhl+BBSrYDb/DGbgMd+AZNO8Zv176IAfDNBAQdf9BRBtLTpRNRI4hpvdG
# data ejCtAJbBWngAr6AUtrsKJEE3GAbTYn83BDmwG47C1VjfBJTtjToHtIMe8CukE8kmUghKMPaO16ft
# data SA8shp0gxv2xH3kcrsDd3vH2yRPkO/gMZfrgOKHuWQ3ZoE88u8K4PvHjkIbM6BNv/2QT6SZyMZEH
# data ibxP5Ccim/aNZx8iJxLJIVJPZITIlUQeQD6Dv6BsPxw3aAPdYDBMADIIQAUGCMNi2Ai7iTzdL94u
# data sxLtszcol+mPOkX/ePunVv94Gy+JyP5EDiT6MGRE2UjkGiIPE1l5QDzHEJlBZHPi8wqirCfSQuRi
# data Ijcj98IVSBiIZwgMh1lwCG5Bl0Hx6SQkDxRggFzwQgl8GhRvx9QdjOcqtIWRMJlIyeB4+9dLZITI
# data pUT+SvRFtSH6si6ivAnz9sAxuDz4v/cdVB4Sz9g79FoYbzgkni2I7E7kQCJHw9Qh8eOdiqQPiefa
# data FvG2M2tIPKVIHdhgOxyAc3ALvkDZoYkJzaA9TISZRFKACaKh8baOZWi8nRW77/MwHoKNsBvOwGX4
# data OjT+nI9lxWE4btABRsI0oAJrWLwNriXSjvTAQbgBj+Al/AU1h+PYDY9nEnSDAcPjfQqpTeI5eXi8
# data 7ZdCZDpSDrOIdEAAimEVbCEydhxi7cdDw+MZK5/A+CV4CC+g5Qj8ZoyI5yAYCROIpBKpBAvkERki
# data MvZ3KbFcNCLeZ7AVeRReEdl2JH43IXVkvJ+AgzSDH6KwHLbDIbgzMv67FOv/eIbxL1B2VLyNXR3Z
# data HDpAdxgOE2HGqHhbPAOZDfpR8T6a0Kh/+hZjOY8o7yDKx5BbMe0AnINbo+L9Ma+ILDs6nlWI/H/Y
# data eRfwpqp04X/vJG2TUKBAwYIF05ZLubTNrUlaYGzTJLRQ7qDlNiVtUhpJk5CkUKqO5SZFUEBQuSoq
# data KCpqEdCiYPGMejxzdIY6zgwojpyxaVqK2gLayi3fu/Z+06ZpHfX8vzPPef7fenXxW2vvtd51f9da
# data e+9UAONtKPhl4HLATQc3D9wi5HJkBbgNBn6+kedDW8G/G9wL4I6BO2Pgn5Gch3n+Cfj/Bs4Prg3Z
# data gRQYeUYC+4K7w8g/e0gAJoNLA5dh5N+bE+aAs4KzG/lz+2pkFXIbcA+4g+DeBvfvRv6Z1ldDebYi
# data v4brreCug5PC+WWACZ8vAe8CNxZcBrgscHPBLTHxz06WmfjnEV7k/UjyzcNm8D8B7jlwR8DVgfsP
# data cGfB/Q3c38n7WXA+E99uoet+cF8Q3KcE13cr0olcGdw/xHXftzyFfBH5NvLfkfVB/UhfXPf9yVXk
# data daRoKM8ByARkKlKHvBuZP7S7nVw4tPuz/WUYfnBo92f7O5FPI19D1iI/Gtplb0P7sTGsP28hpcN4
# data xiITkMlIFTITOQU5b1jXM3/CUmQ58iHkw8hHkc8jv0zuPu/OhMy/0HcEfx/Wfb4G3yHcxHcNQnzX
# data IEUOv7P7OwgFUoc04n5uDnIBsvjO7vu9B5GPILffyc9bD37zuRfDpB6ELnzncBjfMbyOPIn88M7u
# data 7yD+dmfXs2/Cb+/s/qx8LX6n1Se++7PyoWj3RyLHI8l+hFCH4RlI0l/B9SL03UQJcmXYu4qt8V3v
# data LAhPhL2zCL7D+DPyy5B3GeT59rfIG/Hd36EMHt59HxN8p0O+dwm+ywnuk8jzcQNyGrIAaUU6h/PP
# data 0FcjB97NswrfIawf3v2dwq7h/HPiPXH88xnCNzBMnnN+PLzL/pL73yEDyLgRXfsZEk5H5iILkFbk
# data RKQbSd7pkWfxjyOfQb6BrBvBl+cvSDJeCf8xgn+OG3EX/xyXjIPguSD0/BA8L8y5q+vdzT97t0Tm
# data KeHGu3q+KyI8elfXeZW8l/hPJPnulfBTDP8D2XxX13pIKEEOQSYhNbg/y0KSb/0Jp2L4Xln3faEV
# data aUc+gNwk6zonEz6LJPs/0t7k9wOEzyFPIn+P/AT5JdKPbEPeQJLfGRBakCdQ/2wMxyNHIwci5cg/
# data IJ/r0/Vs5kPY+54DG9gX2v9d6M+TAfI3LWCfCXwf3Fm4/5/AR6H/q6BdvwD3KYTPg7sIzg/uW3Df
# data gyP9IWT45xYDwMWBu4v8Pobhvzv2QNqOQWB/BoIdY/jv82eDKwBXCK6E4c90q8D9DtwGcFvAPTwU
# data v8UDu/YJrLEvQT4/wjUv7D2GA9+HPngWrr0K7ii4sdehbQJ8/UhKO8tzJfwTTb57K+P/fsdn1xhm
# data KLD6DwLmTob/+xrDyHenEI7H8Pe3A87jkC4C/KdE/N8D+Zjl/44HIfk7IuRvdgzG9iR/r2NSQMD9
# data zQ4YitzfDRlAnt2Bq7Hz/uQo/u+FVFsZZhB5RgluBPJGIOCEZOLbwCbILAAkulqB1RC+Dnw5+pf/
# data ZmnSbUGn/3LZ/073U3Le2eUXQct2wLgVRMN+F9yQaP77cfJt+VH8Tpx8P0i+DSTfaZN3FX+Da/+F
# data 3+OS73LJ97nkO10SXgXhI7CG3Q90ge7mHQzzH00M88ExPr9AiPxP/64sNJ9/RX5UqFChQoUKFSpU
# data qFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFCh
# data QoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUK
# data FSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpU
# data qFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoXKv1Km5ORkypIN1iKb2SFTKFPVqfKU9LHo
# data Y7KVEMVsNRfZGDYZvBHalGwmUhqVLWYlAqlooGgQG8sOZu8QxrFD2WGCeDaRZVI9pR6v22suYlId
# data Tq81dZmjPLWo3Ga3pNgsTKrN4bW6XQx3tdTsKWVSLasdntVlPL1u/s5Kq9tjczq6BQrhnttqJ/F4
# data j8vuJfps8K/XWgH/lkAAbjktZq+ZSc2eMz3VWmGzVDCp1tLCEre5zIolytbnpXjNyzDkMhcvNy+z
# data 8qoKzW63eTWvKugn6rgM3U6ulOYyWzGUzOnlbzGpRR4Pk1rsLCuzOrx8vmav120rKvdaPb+mL/qA
# data iwInAOdleTcy5L4IOQIci/F2sbwbGhKPRY4G90Mg4CTxjrO8iwvRI0Inx7xJvI9Z3rVCIALCQowT
# data A06HYRLvlIh3H7M9880CF8B8qyN599uQfAXopoO7jfGaInlH0kbg/WD8xeAkeC05infV1u71EIOz
# data Yjw9uBo77+Qsf/+OkHgOLCtkx1ws4110L+1sC4l3uQwd2z0ecd6QeOecvLu5vqe+ypB4n13jnbiX
# data fKtC+vfCNd4xH/aMV83Hc60l8d5mOUf0RYfF2xGirwHiECfqJd/9IeOvCeIQJ+sl3ish8cTvsJzz
# data 9hLvJLh+OGaq/yAA1zNf4j4A1x/jbYF4W34iXj3Wg8TbBvG2Qbwjqp75/h3bmMSbdFsAjuUSRoSN
# data F3+IvkkBiBdgmfd7yfdySLzgDNC91zPfK6iXxNC9JwQnYJKvR/WI14765Bgm8UaEzV8WPaDLFbx+
# data D8RT9TLPu8rGyyaIF9PLvPz/s9idy2wOWHr+J/OQg2jlco7yHlQoQYLX8LpWpVYwMvm/ogHKPV6z
# data Wyb7f3Ufk5SQVmRzpHlKpUmyubMMBSn5tmKrw2NNybPAqmwrsVndmbLsKbPyU1Sww3E67KulHqtX
# data lmItl5aXmT3LZXKtVlpk9lgnl3q9Lk9mWprL7PG4nG5vapHNbiOOLPFpFZ3XU7ghl7bKWpS2wl3s
# data tFil5uJiZ7nD65mcRvYFafYKuSatrNxjK04J3pEWu61cecz2ySODF9OCGUhLzDZ78ljZ/TKXG/ZJ
# data JbIx9yeWWT0e2J0kZiaO8iQ+uNgxRpY4UpE4UQY7G69MMVH2oBSqZrd0SzXKw8eSPSC7z+N0lNjs
# data sOeCqsJFZSJJInW5rS6z21qIRSj0eJ1uK9EhlYGUON0yctvhldkcMq4ykPT+YHlHpY17ENRYnFxk
# data IotkKRaIwadJlC2RjR4N1xJkKfk9r6bM7HbtgQdkbqu33A2bz051Lqu7zOYhez7P5JHJ+TmF2fn5
# data k3Nkdo8sxR6Sz9heExdDH5I4XToSSS3uJrJq3AN3o6waN7Yz7URoTo+5mFNhcTqsnMdWwleBKAvW
# data PLxqIdcnyrylVkdnKcqWW2zQ5GUysBfdIip/k2axrkxzlNvtpPjYcqEZhFeqxCYNaeNfUJSQdv5n
# data en+ulTvT9mznn2hji3tVRQoni2XQvNCs8G9xaZnT0qMZQjSGtj7X6FyTd00ULPsivp7droc1OkQp
# data 6ZE0tJF6ucM1U4/MeusAvCaX/tT8IQnJDJaNaTr+gm/rW75Xd/nWHm7cv65597aG2kcbX33e/+xr
# data X1etHSNd5XQvhzYvW+61lrlIv6Z5y1ycvUghdiBlhTu1gBOu6fmpLvWYV1otk6Vet9klG+Mu4+tK
# data NKWVWs0WOCPBnHSXkWHHX4Yg35wOuMAl7mwxWTA5f3kiVHGMzFiQNw+18zmOkeXOnyXLmzFPNs84
# data Z7rUbV1RbvV4wUokc+2RJJtjvc9a7JU5uQNapdUCTQSWEYyuR2ZdCbmsIllBfjKP1Q1xYG5ZPY4x
# data XpnZAiGvDcaQWUYSpnL6yu22MsgWyqVR8wMUzVm52y6bLCP2L2j+wLCllXvcnMUvJrdTVpR45spS
# data Ulxup9cpG8Pb8DFwweGESxWrZWPGjZEt7hwoKSnFTocDyp7itZVZneVemQqulZkruLBMiwEwnFZS
# data PplKqdXoQtNny8ZMd1ba7HZzWnqqfAwZsv982ZClGMJ7iy9FiW2ZLEU6VkqMLAwJbGSIS9aitGVW
# data h9Vt9lr5OcgPrsanDjQee6Kp7unGxw75duz07XiJ/7dx0yv+A2sa9z3qe+RZbpQtAi3J3OoAHqI/
# data UTYmK5WsVGOItsyxidCscn7A86q7qdv3clPdTt/epxve3uJ/5zio5pRCa0/uRSt3RoZ7qFm63Lr6
# data J6Pxq2UhRAnGRnsCVzg7MmbMA+MWJZhTKrNTFspTMgpTloAdwcpzlfRtfLXx0ddIQzxRTUoVNCGk
# data xvcngZoHoXXtVplCqQutXu+Jg7lD6UnuXCePCfYmTvDunVmaHryeQrzl3tI0T7HZkQJbgbvHjEvs
# data qt9krkqcKeTUhldjX41vf1VoNaQh1YDyYDXSFcpeqhGWOKwaMmjBRZnLYDqXZi5Z8rMZ8+3XfQPB
# data aXpA1rkyLAOjJ0sxrpCN+W1Y8yzubJ/FP9dAi+9eBL0KfQsdm5qWeffk0YWjxv8uZcn4kWN+YQ1H
# data j7wfSpY0bvHdD47ma5o4OqzJRyd2Lj+/pNpJMiOxPLDyy4qg0BawZDMMU+fOnAEGrdjptqTK8kpk
# data ZofM6iC5uGUlbmcZCTvtJGRzwM4bLIEX1kFQxS8THjBtZWY77KTKQBvsp7qMpK0M9nMTOLtIWsbp
# data tlVyaWV2m2O5zOMFqyIjhsKTKl3hhknU1Sm8+cNuIXaQswoQKdj3K9ydI9h2j37mnFXyaVOWOceN
# data 7TRcK9yFvKG5f4V71KjJ4x4M3zZhhOAI6uyq8WlkDEFWoat1t3R8kslkxecvQRZJXQof5Gf25DEP
# data jJk8eUywd7oUhuvl58AKN5kCy6wypTq4YHddhpmhlKt1XTeSk/l7slEy9ViwbinWFUH7xmUUnIN8
# data gMuO28MXwhpR5vJ27n+7lk1SrfBdxk/szSfAvA/6SE+G7dhRGd99nC6r3WP9eaW9q+pUAnuTB7tV
# data AjYfr7/l33k41JTLsl0uGT8Fvju1xXfyTd++w42bNjfue7uh9hHYkzS9dpCbXw7nKu4cUQwLYgqM
# data +pQShSwN1BanlbvIwkiODlaHZTJp6GSIPFY2XqbQpo8dK7WbPd7JOo1CrpCuKoVVk+8OEoX0E1nO
# data IB3XlHhq8NitYExU/Ja716XP5bTb7w43pdyAh1XTa3OUW6XBcfJLF7luCWHSeq0/uUaFKAjd8XKJ
# data OucYEa7SnQaevyLPkI/lCkaaheTfmZArRvcJ3a3LfW+90dlP0I+99lPig2O656bSBc1c51INeprq
# data Njbue4bX07zx0cYna/y73/GdfgIXmmB6eZdx4Dd1s8xuqCo5IENBnSttYOJSYJNfDpZrrtWbkuN0
# data LrfBboffxKTKZli5nZ3N47KbV5OJUpbaTWExF5+cMMyrlsvGdLsnk3mdducqqzt5JDTY72Rpv4Uj
# data eQqfInPRokyPy1xsJatXGk7MUPGUFyWn/XbRbzOXjOsed0Ji4tiJMiiPzQt6J7gmJE7kLpD4i90j
# data 0ybIEhMnyFyLFEvGTuyhFaY+JCJlWWSwLFk007lk0fSyJYuyzUsW5dmWLJrhWDI5jZib0IInQOyJ
# data oUWwOMvMNsfkxal3d1sWkxdNXOzuivbAyLFpY2UOa4W392KQEnKNMtc4d64he1725K6Vc1ThhMmp
# data 4xenkXUTlMCO2zOZxP8ZTQY45syHzXieYfIi0MInLrdZek37YFjYOMMAtoHoI9mRRoCUY4OjGSzU
# data RBmxWOTqBK5EYRrGhG+Au488tLg4XhK7b3jIHIAxzc8BGNMNpx/2nTzm21rT+Mazjfs28RtV39bX
# data G+r2w6nLv2c9P9b5rR5n20Kz+v94eus2CrlDWedRruuIm8ZtifhnRHiY67mJx+JyZfU/8mZj1Zpe
# data yhq6Jetsnd90HumgH8pWhp7mws6zvz5LPGiGXuLPi12nVDAPNoc1hXu4xT2+SrFWuGyQ6z+Lw8W7
# data z+xO9VZ4f1E8u7N4efgDk8yfaJ2epjRkAeSr21i9zffIM7wF7aaFO+7K0Sh27kK4NY033FLuqRDf
# data jP5XN/ne3cBb6aY3NzQ+9WbvNlZK3y3/K2WFO8XlWPY/mwf3/D89vffn/0q5UqNVhz//l6cr6fP/
# data f4U8ZMw3sWzXmy4hk8y99/omimHU5B0yy70IjlAzMkYK9+KZO7l3p7FKhgk6Mb6/C773I+8Q1SEu
# data i+Vd8L4w5P178B38ULzH9vLe7biSdxH4Vo7c33ebOJZzdrhQwfL5kvvk/erB28SxnOuAcAeWq/Pd
# data M9v9W4GRIfeIkym73E6Gd8F7s31eS29tGYnv++fA/dDyWSAPC9tVP8JYbIcpM+Yz9szR2i/+9JdN
# data KuNfV15Z1/CWY/4nGWlgz9PslhSw8eUVKWZ3WWlJqseZqgp9z/lL3k+OjAj2qzTkKwISvoMJedXO
# data DAS3KCScCO7pkDCZIL8Ji8+Ghe8LC48LC08PC7vDwm+H5ScPuz8vLDwkJDwAnDbsvjgsbAqL/x9h
# data +cWExY8PCzMlJfZyTynjKvcWl5rdjLnI6fYyHq/F5mAKC80e2CF6C8lqx5Qss3o9cMdttzqYMmsZ
# data 7M9JqNjjcpD4znIvuVrsWs1dLXVD8uIKc2GJzWG22yqt5GaZc6UVLsMwKC4kJspbSDbHjNts81gZ
# data cpUMBw0zJT9Pn1OoTFUzhXnzphfCBtG6zObxWt3zpufYYfWdZy6yEz3LypwO1FPIR+01YucYEXDz
# data qOu/3kJkJj4S0m6xNltfknYnhsnYJ9+PHEB2BFj8nkTAsQHCg2EyNBHCOL1MGM0wrYT9GeYaITT8
# data TcJBDHMYOAQmzRFCSFdDCJPuOCHYq1pC6PRThBKGOUMIw/59wj4M8xEh6P+YEEp6lrAfw3xGCJU4
# data RwgD4wIhTNCLhINhHGWlNJ9imBZx1ekm0cUUn+jiM75+F7deFLe+61t8HWbBh1v/cdcftvxj8fVT
# data vqB/Xog/P8RvCPFPCvGrQ/wTQvwjQ/zxIf7YEH90iF8U4r/5Y5f/Woj/MvhTmltnZl1hE77qeP/o
# data immv/vDA5BuG/q8mmxZ1COXDSgPtx7+TnWRlfeH66abWrfflJZtWGwLtT343frF0/JX6nBHHvmce
# data +vbTvlcu5ETsYEb2S5owb2ZrQLntpU+aWWWyiU2K2CPcyexgW4feYpI/Pxuxq2/bBAnT+tRNpq1/
# data BNMmlka//I14tqnKlGtaHv8fHUxW1I5PmqMNj3bospjWsT/GmGabmNZRP7JJl+I2dYjlghvS9qi2
# data PoLIx9/4vsr5xrm+339XMvPaKfcxVyDh/rf7XnnIpazKNK279lBOu+tYlfPSHUnHVgTaV36nMiWa
# data 5hl/82dhOpMIaSwzW6ukrzJ6Y2Z91KiZrYyYHZlmeF0/85zhkji7dSjTerlDnitOqDAwrRk/puX2
# data TcwzEX/ejym5kXsUnD/nx/G5TOIAzj/5x7HT7jcsKu1zlGn9a4dUFmjXfzdqGmnBOGjByO9y4gv0
# data BdmL/VG7WfXnK/oYTvqZhIhdnzSLB7Ktu65/CSw42md4RMufGWFrlHDcdeHV2A7mzIRLQmHSPFZR
# data bWyqj9rLKocbXvC7lsz8oW0Fmy4zsK2lt6NN4hYRw11pNd+uNu33M3WP/chy9vHDBIb5CozZBXB/
# data AfdHcB91sEwB3IMa9wHXT3DqPpPoOHv8q464AxHP7zHANaH4uCh3ISySgfZ/+zbQ3vDt+naW+34s
# data Vv6ML1b2jE8o33pRINvhh9Xt6xGBNHZBIHDJDnFmkXUvN2pa1NQKw/2GSsM6vfBsxLQ/FwiPxk1x
# data TWHq3oY4teCmgssnNjlXMq3CIJl6v+HOYZWG8/3ZlufZvJjuabZB3C3g4sEtJWlOSKdJpxLtd1Ys
# data PymBmElHxdDypJVzobR1gchpbOL9hmEu8emFkObyDyyTS+w9+DPBvQ/tIxwu7GCHS6Tr9NfrXVM6
# data ToyA9AtLh1ew4xTnF1cIxqWdfbpi2MxXxCnsQ4aIVnmE8VLs4I7FgfaF31YsCbTf820s19Ps+E11
# data B5nJMlHrJJHh0pOx1XW6JaQM/bi7gvH9zkdPi2y9O/J+wy64Pulb6TQGyrVwacdp2GCM/qN/suwq
# data lKUfqR9sOP4O5TxDygr+F4CuEyKTeIYx7neGQ3qm3nXaXRrbwd45N96zVDj+6Lxr9YH25wNtkN4L
# data cdtPRJr6mtjXB5h0plhToH1rQJQQaP87/CuH0OeB+KMJpmTw/SXwVYfhDJMIs1MlUosm79SLz53P
# data 0cGdlVyKDwLCmtbTwnE7644ufmnxtCxxQs5VWNkzmEvRTNWlucL2elbZAHnK1tV+44I8o0Yxst9L
# data sq9HXBO1siJ28u9bfi8QtqwVzryUJYi9EXntizc+fWPdJYFw3SWR8NwbzZ+6TnecYJNFpn6mEWej
# data EtjWO27JJjBtgiimjY3ofzaqxcDYmCyGlbOt0ltZzEFGqmZSIi5EJqlcOlPH6WGy7/3e+ezkkcOg
# data 3cZ87z/6PTNTfCL1UzY5ul6atCAnbppA8ewN4aACcQ3cOVwHtZSLTwt0kckDz33VxLSKBkgHDIiJ
# data ZvokCW+wraw8K+aS/yOmyd+XCzf4zTCOsq6YleI8ce79htWGCrBx9m+Ili/8cbLzUO9XXn755b/C
# data ZigAm4GnhpOxOG3EmPHS83dNm3ntQfddeXdBusEqPuWsb4ZOi1KwOlKiOyVRycP5MkjjY+LjRw8Z
# data MrXSIGhZJ9x1n/h0LPoLlnf4B6I/zn7FH4P+c/bL/n6Qw0Puvnn9OnP4xM/ILkKZ2lpbW5+GMn0A
# data ZXoG5rcX/KXgFoObBW4SuGK4dwNczFjXCcE5+XX2muRs/2lvJ/bPiwF9BVjiHy6zGfnxZKwNL5VB
# data HK5PM76N+SYnojUq4kjWE0sm5OycH1/KquOXXvJfBtsyCHQeBac7kTMiwkRaIh7K+bL7zrx40Lsc
# data 9f7hMth4EZvM3BBdE7WJRDMviWIH8P1/c2iSQB6ZwtwQXn2+TSrkqRUebBGKPqobOelg21nhse8b
# data Z0rOS0Dva25xnqRT76d+mUl3mqnbCeV4506G2Q/lmAT+YvCv5cokqjjYNjhiX4rw3BY9e36nXnqu
# data H/RvX2U/rhWrsHQPXBbcEA1gR30cw7ZGsaw64jrbJliSdFR/iRV+8YZwvu50Iviu+3+Ath0OupeA
# data blgvp0SZqk3bTSNMzMjj+ugvYF3cuHoomy7exSbNgfl0JjDd+MMXrLrVz4wC+yxt9+tL2ZZsNubE
# data dr308zgoxx8T4/LioBzbsRy6y8y4hC/Xle7Qj6h/r1TQohfu1g+tF9p26IfU58C/g+rZ0p1Mle1o
# data y9r+fb5Yq/+4jklik9brxRe264/XMTJWFmeIOc0kfe9nkhhZh98B5X1iGMMk8eWduZGJahsQsaEm
# data 2rTGBCvPjYgrMlNfWHujlJ/GsMpAe2PLeNMoF5vIJETKmJ2B9kcD42DljkxguNDDAUkSkzDMJDZF
# data tUkiyJUH4YoYYiebSGhlQJwkSRxr4mM7A7NhLQ+0i2/XtDHiMRdOtkX27/dlpDYySQgpdFyKJQFh
# data UmRiBqa4JxBRQ/YWwzoiYiKShnVEMsNMggxmp0AHFjXAph82Ss4yqd/VLzF+U9/uZ0aL2wIT001X
# data /KymxvinL5lRvzVe8etORJj6lEabhCcHG+ISE0yy4TALW0Yt1Z3WnRCOjTBFm6TnY6Dl8wby4/4I
# data tnxlS6D96dvReYIRM1vHMqsNtXVRShirA8Yatv94htn+o0URc0PYeqblHwwZb9dGMMydcEA9CW17
# data AfwxJ4QVz7cNFu2bIDy3GcbZDn2fc31gtGa7++T1gVyE3ws8fD6mFsEN4QCm5b8YMtKyKsTZTCvL
# data QJ/VPQZ6jsUxzFXQG3NcVLFFHwHjVXh+SYdoGpO0u5HQNUV8ouAkGcFtibwdEF4ZmsRrHtbCVBxo
# data GyzcBzOQ2LCribwNC8b4xi8+rYY8FkAeUVDugeDXgv/aUDI22mdGjas23WFit/U5n0ksYGJGXiaX
# data ejzqv3RJbPqq49yBQPvpANk3rDGxd/+nUfCFkOszZnS6id210DQWerwi0HoyMi0CbF1UqzRxXJom
# data ewoT0dJH1JBDrInwYh/4dz04EjsL4i8NrL/ECEnoizdIeORtNv23hpeMf63v08b2+dgvvRFx7Xjb
# data /Lu31DEj2ZFf+4kuKdiRa/5DN6SDZl5aLhK1zBX9yR9JtMNqx7Zqb3ysj65jRzIjP/bzV1JvbBn6
# data LpeSD4++EW140/8Z2O8f4eDRH9qD2HWYI9lRYweb+pw3QBtEJubkGbg2SMc2KL2UDeu6sKWKOdth
# data UGZd0c7KvvR7VpoUbSoayE5kbgiurL1kEHXUGy6tGbn+2mHTw60DIxsGSc+qic1JVOepQ7T9zW+6
# data LrqaaBK2skIxzCBWHWh/8VbkhKv1H16tGhSVSK7BmLwlGSlO/PDqmUEDuNX7yVsfXmVgzkVxd7fe
# data Ijreb+vHcloSeS3rb/WfcKUe/GMC7f7bItP9I/7rTnLPBPtJVktiBtrdtyRpV+qjxvx7W3/hP+4k
# data eZG7/D3LLfbuK/UH28QCsm8XJ0D/Zi/wnQUb8j0csPvAeDkTz9vXFyH89zjetuyBFf2pmijT/o5q
# data +Zcd22rYx0U7XCdtR7/qGJnxx0T4dyg4CZkLg3EunGl+u43pL/pStnePkb2QPD76y686RBl/grgi
# data iCsKidvkZ/cKxwvPJexlVeLxy89/1dGkOwvxmuLAibvifeb/quOCLuvKl0oYqXDvHLl3pZxr7w/9
# data 5zpEcsEOwZ5zHdHyN2B30PfPX3XUQux/QOzjEPt4SOzX/ccwxkGI8TXEOAAxDoTEeBr0McxsU8SO
# data QPutGxF7Y5L7QrmqILYPYj8AsR8Iib3RzyYKdq/N2q6/63ORXNwWI44ziAzHIY87Ppe0sZJ+F6Vt
# data rJTdPQt69eVbwm39TzKpu+phnkkmm2pN+aYZxmfqhXuPt/y+v5hrL389I9sM+d/BzT52jGjvtKMZ
# data JpJ68y0W4p3pf65uoondwWpFaa31My89ImASBigLTH1fn5MTtPbfNjFJu0x9d9QY+9f33fu8Xnv2
# data q46PtVegXT++A1xUV7sm+yeaFpqSS0UJpESB9i9vJJfOhrzW3IA84E4p7Lv/fKOldJpReEHcxopj
# data 0j/zv1w681KzkE04u9h5SSIk55mFJlLTuOyJJnFWoP2dG41+vr7KWx8wpMSk/wu0P0D+BZB/QUj+
# data TY1j75xoEo1daDpcJ4LVKNC+70bf3YxsoWmanthRor2gboF+oimPCwfat9zou7cgaizUKFZ7EzTG
# data gMaYEI11jTLT+tZbIlIvMex6vRD/Ff21L6RtAdWY8f3JCNPMvLbT/VVHwxBwkaQn13I9+Vzj5ZFN
# data MM4+KxmbyO6dZfqdASx60RzD47BGPP7jmVkCGA+rb7C7RVxvvH9z+Yjh4yO2CXdIQefBIZFXnkyC
# data cRSZdWXZQKLt/sZxsBL3O0zOnoH20U3CvezoAtVyg7BDZu/3OmltXYWCazdYA69PN0Z1sH2yrv7H
# data 2okVBVngj/7O/2VzJKzKMhMz5g39uTpWNc60G/Jlmvq9Itlx0ph5QWmC1cO44ELEXvPQK3FJpqRn
# data BoGO2nmb9YJdAkN7/UcGViPYe0z/+YUFXIlbbpB/426IRsAaqC4A/wc3mdENMVEm44ivGeEOJiXr
# data wpst7/evhLa9kJ515V5o3XODwUWQ1p3AtW5MY1xHlExmSqqQ7p6bJdwj3nG7/bHvhHuhPoJ/zGMS
# data i0eIdsBpd1Cfx3fBierCj6I9AzvYu0WPF2TFuPrsYZVP6L+7wGqfgXNy0q7delFd5O45w+I6hDGs
# data as08wW6p4Ul/ZMrMVlYirosYFdFCRpdAKNohaQvopoAlEUw+4hfteRGuM+PEdbtMn3SIq0j7HmoR
# data s4I9BaaI7dDSN6tPCvdG7D6m7/tl0p6rMQWmPy++kiNojRKwmkHZgj28Jfzqei1YKMFZ0v5/8kOO
# data 4gv+AjjxBNon3hSZPrzrhP7MlbeqnK3CCFFLhGTDJV+FePThFl+FpCVCKNjxYZtIGJvIjK+tW6TP
# data MdbW5ZgSwcaejxrwlw/boqIuxWeYCkzCx2GHdFO459k7SUsLbwr2kKuB9ts32N/8/VM2PSLlz/X9
# data XpllGmoi46rox6gRzNWaqrdhL5X85XxTdFL2D6NWXIK1h+XWHmNER73xkjT99dis1perwIKLD7b1
# data iYyAllKYppkyQXNZDIz160oIkXxYTaC97HoN7KdYbWRaU30SNx8vXSd2Nqv1kTVMorOVyfmkWZAk
# data 2LPAlLSLH6VNNxaavmxmYZYtu1lgMkCK4zf6tukkESajcfUFMmYhJJ5uZK6+U8WMiWgLZMw0nrly
# data C/y/MZ3WM1eHr4GdZ5uzVcLEJuXmCG9EMkxybV2WXmxgdUxr/9usTpKcdWXomn/Aqvn7xP/K+we3
# data av6Nm31fN8B8gR0paaOY62OJP7HAJEgPtEuua6GHIK/WgG7BJbFQsLfAtHDJ7iWwD0hikqYasg3E
# data MgXav/+xtk3Q/5t60qcnwddYz6a/rpfCzvIrsLCv6C/U/wB7y/tHpJuEO9pgb/mW/qH2Ka8L9zKj
# data nta3+s/Aru5Hd13eGa5M73Jl2t3AjI5P1JregJmca7rdrv9Wb+J78er1WcaEelYTkXpnvVDNak/r
# data 2+rJmhdxVm5iRo8z5UGcF65nAmuH8qV75noGt2u+9GMynEgZw3z/11+y6v/yk7jkHL/1OkkfWT+W
# data i/U3jMXnx44OtL99fa3pD/6u8mRBea5/Q3Ig5XnlZ8qTDXF+C+XJhvLwNudeKA/Zkz2HOQ3qLE82
# data V54pneUhsbZiLD4/Uh43licKVjcFNwJhF3Vd9CSrqYKQggsvvV5l7Fcv2j2HCy2AUFT9HLw3B0Li
# data OqF6hvGrL1jt541kBJLykXuG68xRVkPazWi8BiP4bKOUy33CtH36PucLYPR8kFiQVxAyesAevyPc
# data u8Ak2LNPn7Tr3TrhTsHeBJhXD10XwIgX7BCPf+jaI68l7I0a3+f8NOjpLe5pedNyQ/csB99J4GZC
# data oN16nd2VsHshlKPhOivLbJCbBAmkLLfbvQGjMdJ0d/tdr8pGCHaDFZUzo8+ZzsQwrS23BHsXDYvc
# data kXNn1I6IvX3ghFscL91xt69WOYZZC+fKFwczzLewH70H/PeD/wvwp4J/LviHwT5rIPi14P8dXG+A
# data PasE/LFw/d/A749lmKHg3wn+k7H89b/CXu3GIIZxE53gvx/8EvCLwD8W/J/C/u0PEO+7gQxzGPw1
# data 4H8W/GfA/wLE+88BDDMK/PmQz4r+DHMZ0tSC7i/7MUwu+PuBU/VlmDqI90dIdzUa9EO81hMik0i2
# data uaa/aTCcjiO33W4fH5BsY+VC2LUku/rUtJ7e35EvV4JNYxMG7o08zO4YsJfZ8Umz0Biz95PmKG+g
# data /a/XW/wxJx6uEe+Dq2o2CWa1+pNmNid5JDkp/vv1yJoYONEVnIyGXr6R2CcvmutlP9fLt9t3XhZW
# data 7NZHfrpDLzofaJf/SM5YcG6TXfczdclQ1ul9oF2iybOb5KOsLgbWnuUnWZn4NDk3jVcGz003UJv9
# data snyiZHzLeUb2DaT/PIZhAlKGebU/eb6gOxo93TDiQUNsB3uXDXTEXJSADo1Swj2lEF7pr+J1TL2c
# data DDNRfplJbq7Xnd4JaZ8EPe+AHlt/Uo7b7Xtu58THnCVPrfr8OQrG3mx3VF4UN/amengdyZej5GfE
# data YjgrzoG0qyDt0v7c3js7wjTEdJep2tR8cuFR8lyhTMk/VxB+PwfTSi+LZLfbS+E0oI+/o34gxFmh
# data HJg3MCTOZf8AE4lzD8TJif/m7OijSphnOij1qRZRUrLpg2ZG80GzwAv7zTXk3chEyD8H8r8C7g7w
# data 6/iy5JCykCcMC05mQi0K3XiO/P5eLMmHLWLQebClCrSzMgbGxvDbUZCjtF4BpVqjlOcpQuI3+pnk
# data TzpEVRFf/ttwBk5un8L8eryFSWAniU0zW6Xivm3REuF2aP20l08qjpKnK8JXlCZWcbt9823h3nf0
# data o8+OAK1PKkfkjQjR+o5fnvnnNyRwUh4Gdzcrh+YNC7l7xM8qxDcYmXDsp/XShGkmJZTXcpuRsWDJ
# data RK8InhzU3J/Z0NSfSTZxzyvWMXVboO5HJQzTDPNiMfjXgP8j8EeCfzz4d4K/CVxf8Jv7kXYKTImE
# data 03ZfaKWJUIKnlRPzJnLjxY3jRcm10sAWkSnBJOBa6ZFbVaaatsDd0nolpHheqchThqTwQTuxO/lW
# data 0nGtxLR81XHkAJyYJz9rum4Q7hwMI/TZkxOOCl/JNEVy69T1W8K9OcbxZxOhnxzuhLzEEH2n/bMg
# data xrlLs04Oh9xeVQ7PGx5y9zX/gRYpkwLWViLJP5prIjr7cGeD2+1/upVv+sjPjvyQtNVTpK0ehraS
# data m0SkrTYydSVQ/81ihskAu6EG/wLwHwD/NZiPDUAJhN3AD8G1RDGMsy9/viRPtzfX3GHaBeV6+NJa
# data 05cd87bt71hc4zo5ZK/e9Ekzs4M1xYL1EN4L+72aQPuJjj7c2WjmpU0iuWmA2pITpW6IIedj0e2a
# data o7Nh7AXac24f0CvPjYO1JvJwoP3A7U5NCbFglYK6zvnJSie5XQCpBJAqGVLd0ZlqaOBr/3PG/udU
# data i8fPY+VrjdfrRbLZnM07epPYPMFZsGiH6v2MTOc64W89ATsWmB9RslhT3xGQl1C4o8/no8lapRyd
# data N5pr40dxDMgvPZQifL3fhUEuccJEE7EfCbegTXd2tWkEWNIT31fNlHwuSBhUJTZNhDj9b000JZr6
# data JTT6Y/Ie1Q+8MKhKmLDDFSkj91juXp+EwwNvt9+4SfzShA+uSph6P7Faf1aK0Wo9imPgbn1/pgj6
# data ZSNs0e6CvrgIdjMC/PvBTR0hrnNNOdM6ck21PuvKkDUD9EzrHWtqrlddPXp9zZXnWoTC37fdJRQ9
# data J2gRDiL7/mdMTN3rV5mqmpb3HmLq9C0CQXLdgZb3XDUta0LCayCcHRLOhjAbEmYh/J4zJP1SSB8S
# data XgPh7JBwNoTZkDAL4fcKQ9LPgvQh4TUQzg4JZ0OYDQmzEH5vZkj6LEgfEl4D4eyQcDaE2ZAwC+H3
# data 7g5JL4f0IeE1EM4OCWdDmA0JsxB+Ly0kvQzSh4TXQDg7JJwNYTYkzEL4vbtC0sdA+pDwGghnh4Sz
# data IcyGhFkIv9c/JD0D6UPCayCcHRLOhjAbEmaZGJNrCuzJZYzMNYWMlH9ru0sguy5odU0RHyXvWZhW
# data y0lmbMdZ4YlA+ye3TzdFZgluMFefbRGyrincRwRjmdbfrKm6xEbn1uXpp45gWu9aI2Ry63L0m2Ec
# data juDGYdKaY9fXXQHtrQcgX5KD6ADTIhgI45B5CsfhMW4cZrXA4aPu+Zb3PMe4cRgMr4Fwdkg4G8Js
# data SJiFMBmHnemLj3HjsDM9hLNDwtkQZkPCLITJOOxMP/cYNw4700M4OyScDWE2JMxCmIzDzvQ5x7hx
# data 2Jkewtkh4WwIsyFhFsJkHHamVx3jxmFneghnh4SzIcyGhFkIk3HYmT7pGDcOO9NDODsknA1hNiTM
# data QpiMw870g45x47AzPYSzQ8LZEGZDwiyEyTjsTC88xo3DzvQQzg4JZ0OYDQmzwlNwbsmFU6dryr5L
# data QZ+ujpGJ6mZeuuzKgh1j1/gkcZNgjPKxmOSP6uBcnFVbB+Mpi2mNrmXGXuPG6/Gw8So4MbNVzNxq
# data 7/hWcJp8M0K+FyFfykzGv+3SBxmDHI1MRwqRkchYZD9kX+Qo5EBkMlKAjENKkFJkUPpKmU2zZkzp
# data Kx0mZfJyDXOYPEP2PCbPOMPApJU5vGnFaeRjd0/agvl5eWncTzoq0sgX6F631erhPz72uKzm5VZ3
# data CveZbwr/w/I0r1KnSsmW61Lc5Q7yu5cUT3GptcyctnwVpsKffFndaRgDf+Yf/MFE2gp3it3mtaat
# data tDosTjf+fYBlVkdqMVNitnusjFw2abLMUV6mt3m5T+mDXriq0JALyeUOj22Zw2qR2Z2OZWNXmu2y
# data 3/ymM9rkyTI506m18B7jnLl5M2cUTs+bQTSQX2SACgII9RItu4BRynXkptvqKbd7SWz0wTVlhkat
# data Y5QKPjH3A1i4jz5SQK2WXOCqUEF8FbJJIRG566uJb3XndcYRomycTMXXn4sOKmVqrIssYbJsxvz8
# data fCa597qNk6m5nxyN/amiJ/da2a50fL7JNod3LPdHH0hDdwbgjpYpIs0LLa1I5xvZY13mCRaLfH9u
# data tzp+pvXLbI57+L9YxX2b3xUi98wVofe6Qj/ZT10FthbbO8tL/HBdRS6kKH6uTsHBllNqdgdHG++H
# data 63kz5ik0XVlB/fOtjmXeUhKvK9AzYnFxEY5d9HFDl+GTkCYiv6OC+WchAzZ4eRJ/OcfsMhfbvKtD
# data b42S6fiG/Sc1hm7kRuJPj/tg0678uXblGg0ugykg8dHXLfoco9FQOHdm/szpkMZgnAJhLqktWDtS
# data 7HEyXdeYCa0B1xFcB2TwF3qdaukaHUg+Q/6AWefolyuUKnW6RqvLyNbnGIymKbl5U6flT58xc9bs
# data OXPnzb/n3oIFC2UjR40bn5Kalskr5359Qn6XRNits7i/3tHbAOZLkdrVxxApRcFYbMtIdYJlwd7h
# data 742Rj+G6nut14huTMaannsnBUcRwpQlq+um6mIuKLdaSZaW2+5bbyxxOF9gJb/nKVRWrK7taYnwa
# data wxSb7cVzrcvIn1nTB3NjcCznkF/dcOOJXyeicb2R4HrVF7+jjUEnDolndrnATpPE85z68pISq5tZ
# data ZvXOKC+bY15lgOab7rSU260esAVe3qvnfyXMlNgA7llWh9nuXc2VYJbZ67W6HR5UQFLnwHCCVcfi
# data YQJR0v6xwwbGxo0AN2zEkLj4EfEgI0YMAxcqAWnMsIFxMQOHDIFYQ+Li4uOHgcT3lEDfIQMh5sAh
# data sXHxw+JiR5CYIzhl4RoHxA+JGQJq4uLj4kEjZAyZxo3oIQGWiABERCQSJEoslkik0dHRffv1jxkw
# data cNCg2MFD4oYGuGgQJSIigtyX9unbL2bAgIGxg+8YOix++F0JSaNGJ49PSVME+HiRkWKxWBodEz0g
# data ZuDg2DvuGHrn8MTEJBJFrkrXTfxNtoFEJPogYp8+MTEDYwYNHjp0aOIIWdKo5HEQS5Mx6W69aer0
# data 2cvC+6FrzsKtuWS9gS61r54OFpCxuM2rTE53mZkfHWzn7wP4fUZXUv7X3Ti+PNmWlWZHMegGjfOc
# data sNpzqc0Wi7G4ONthySN/xtBuNa+0wvi3WuY67c4ypyPHWeYq91oNtpU2j9PNZd3V+ySUb1tW6jWV
# data O4rJD76DwwpywCE0t9jptnavDR8p5JrNA+PK6rYVd7uWbXeVmh09boTOGG5gc43Tdb8MNj/61eTP
# data FHa/1jMLcvUnMiG3jMU25n/d/vDcXwIPsSF/ey0Gv/Unv1UIHQPB++THEL8bdvsPJsNM5v5E72oX
# data +R2ZxVqUOCHR6eG9NrMDQg5zGblV7HZ6PClep9NeXGq2OVLI75bhLq49EEGrhaDZXVwKe8Fib7mb
# data JDKXWTTqxAfpL7aoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSo
# data UKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFC
# data hQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoV
# data KlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSoUKFChQoVKlSo
# data UKFChQoVKlSo/E+JT8wwh8Cx4H8EXDS4kREM0xdYMIZhhgL33WaZO4EicMPAHYBwPIa/vx1wHofE
# data kISZIGSYSODHEJYCvwbXB1wMuMGYn5DoC7CMAFgBLhbcAHB3gDsi4v2LgQOBs8ANAgfFY0YgbwQC
# data TlAvvg2cBPECfJhpBcZA+DpQ9Cvqf/A22+mXR/z3XW/yY8h1EdR4Sk5OpizZYC2ymR0yhTJVnSpP
# data SR+LPiZbCdHMVnORjWGTwRuhTclmIqVR2WJWIpCKBooGsbHsYPYOYRw7lB0miGcTWSbVU+rxur3m
# data IibV4fRaU5c5ylOLym12S4rNwqTaHF6r28VwV0vNnlIm1bLa4VldxtPr5u+stLo9NqejW6AQ7rmt
# data dhKP97jsXqLPBv96rRXwbwkE4JbTYvaamdTsOdNTrRU2SwWTai0tLHGby6xYomx9XorXvAxDLnPx
# data cvMyK6+q0Ox2m1fzqoJ+yNBcZiuGwjghE155kcfDpBY7y8qsDi+fldnrdduKyr1Wzy/uZzIOo8CR
# data cedleTeSCe0fXsg4YzHeLpZ3Q0PiBUfLaHA/wFgj8cj4Jy4uRI8InRzzFuC8IG4pzhchxiHzQ4dh
# data Ac4j4r7uJd8shh/zJB4Z78RNCMlXgG46uNsYj8wT4mQMny8bEn8xOAmmIfOOuFlh9SDzzorx9DhP
# data iavA+0NC4jlQfyTaEeKie2lnW0i84Bz6KCwecd6QeB0RvFua0BVPjKwMiUfsFnHiXvKtCunfpWN4
# data d1zaM141H8+1ltgoJe/ETFddgvF2hOiLV/JO1Eu++0PGn0yJrpd4r4TEy1LyzttLvJPg+gXtKdiw
# data fbd75kvcB+D6Yzxitw/8RLx6bDsh2sSDEK8Dx0voOPgc6xu04/sCDGPpRd9XIfH42rC99ocP9Qo5
# data CsCxvY6XS6hP3tnvLDdXQ+cHcVd5XS6mc56yjKqXedRVNl4WwBUh2zPe/w0pstltKV432D4wy55U
# data r2fl//11XA6iUas5goRRoVGotcFr/HWFQpmuZGTyf8Umo9zjNbtlsv9X91gzKlfZHM3vrG96a11j
# data 9TZJ05ZN8L/E4y232JwSMjgk+nsUuRr1dM0qY+n8TLVKqVMrNBnwn0ShVEBvSRTShrefaFr3osR/
# data ZLtv24vhae+bpl6tWKi1KjNVKkiRkaHTSZQaFaZ85x3/+jclvo2bfM88Fp5Snw4pC7QlzkxFhkqu
# data U+u0KolSFZZy22P+d15sqtoQnlinVisUy7WlRZkKRXqGMiNdDonVym6J/fs2+1+qC085IxtSrtAu
# data mEuy1cnVSnW6RJmegSlPP9F4fI3EV7O1saa2qW5feOK55TlGvcroMmaSJFqdSk5aSqnGlvJtPOjb
# data WNNw6oDv0EZJ474q/9pXGmu2Nz61tfn5HtXPtkI5lNqF5ZkKtUKtStfJdVAFnQY1Ve/yvfuW79HH
# data JL5H1zTUrvO9sSZcQalqtlavM07RZqq06YoMOXRdugLKoiYalL9Eg3dh+bTKZcYZszNVcuhylSZd
# data p1B0NaNv+2GoSvPe9RIYQI27toYnn59uUOinGVVeKIBaqVJDe6oyJCp1emdyyN235pDEV13l27Td
# data 98LaxudeCFdSXnrvSs0U49T0TKVGrlLrVFqVXCtRkP7orqR57+GGt98OT74if7WlUmFctgKGrk6r
# data UEJDykl/hiQ/+LKver/Ev/t041OHoADNDz8erkSRnTO90mM0zc5Uq5XQKWqFSge9qlD+GiWaHMWM
# data Sq3RtRJKkqHjhgYZWQoVdsf2w437YWi8IGl8+pXwtLMzcu/TWIyrlZkwHDVqKH66AtJqtZ0F+Om0
# data 1tlTSzQqo74C0uoyFEqdQqOGgaTVhefrP/xO8wu7w5NPs8EsXK3NzclMT5cr5CqdIkOiVKrCM+49
# data 8ZzpU6ZBwxlLMmEmaWA0Z8iVkKlS3ZX3W0cl/p3PkL5/dUuPJitVlFbmGqcsh3aH1oKqa3RasB7q
# data rtz/WfIcFyR3Gqe4+OQqrQaSBpND7q/u9m98wvdincR3qsr34ubGjWsb3n64R9NXQP3naHXLM1Xp
# data GpjSWi0MZGg+xa9R4qhYtqxyuXGOJVOlAHuklWuhNYJKFCFKGqu3N9Q+2rzn3aa6jT2q49HeWznD
# data 6IaSyJXKDI1GpVArJaqgFQabRFri9OPNJw9K/JuPgHXzHXypofaRxn3VPWxcznJPZblx4UJoGYVG
# data pdEo0zXQsPKgcTl1oHHdAd8LJyVNb65pfOql8OTT86eu0lQa59yTqcrgpoNcnRFakp9JPsdoclba
# data jBVWaNIMrTpDlQEpJSpuTpMmPXXA/9yLjbsPS3wbNvn3rG988qRv2/ZwJc57wDw6tAvBNinlajKa
# data VRKFTtlZgqZN7/p2bZL4XznkO3m8x5wgic1agwfMtE6rTFeR2aTICCZ+wffqNgk0nn/fM+EpS4yQ
# data Uq0tdWfCsqLVKuUq6EelDlO+uw16AYy8pPH1rQ21VY2vHgpPXzkXLIhFazVnKjRyhUoLExkUqLoU
# data NG0+5N++XuKvPgrrKdTev++Uf//ecDVlC0HNDK1qGqhRZIA9AjMC4wmr3/jUhqZnt/j2Ptdwclvz
# data rmck/FrVvO50w6k9vn2He6w0pDXStSuNmbBAp6szNKoMYiCwORr3P+Z77Sn/3r2SxidrfA/vJj3y
# data 1Iu9TLeFLlCzUJs/DUYFVEyrAVuvU4QrIRXbs77hnecb3nmrxz5jBcw1s9ZVmpmu0UHr6hTqkErt
# data f6zp0ecbT7wkgQ71waq5b1NDbQ97f+8sUOHSTlkGhdCArQdr12Unf5kKtxdUTNWm6zJhydXAyNIq
# data giqUISoa12zuZb0xWObn6mcYp+Vngpkgw1GjUpLGVIeXoPfkcwtW31M51Th7GlmuFDoNFF9DKqAJ
# data 5n64ofZp/7ZjZLWDlgxPvsxkWKFXGFeaYcVVKTRaJSk3WDxc7Rqffqqh7hGw2BIYnL5H10ErNLxz
# data CPZQ4XruKSidAnbbpgN7BesNbB0UnN3W/Uo9JfrlK8GA37OA2BkFGM90pUoT1KPsrgcGekPtxl4m
# data a+7q5eZKg9GST5ToVCqyeCu6tmS/TMn8WRVTNEajyQINq5Br0uVkKxpUElqSxvV1DbWPNa7vsRnS
# data utVFlauM1nTYyMphdGTA1AUNKuUv1jBtdrmissyYO5WsAkqFDqy4GjbDKk14RWAVaKrb1bjumO/Q
# data yR7FmAYzv0Jr9sK2UEPMp45sRdS/SkfZHMXsygrjCgtZGNUw9aF3iZKubmnc8GLTtkfJZIW1qPHo
# data 2nANC3JhjszV3jMfTIZWAYsHNCqMs65SoILmnvvr2XpIqtTOmJWZDvMjXaUh80MdHFnPrWnev7tp
# data y0lJ47oNvdiY+ZUZqgX3GnMsmbATBruvy8hQy4PnCeXPJr/HW6HVTDcuN5BRoCRrl5Kse5qglXpu
# data R2Ptfonvrbd8W58PT2uGvVPlbKNiBmk06EDYgak6+/9n0i4rgbRGY/4cPi3YVpgDIWPn6DMNtWCK
# data aiS+hx/17Tza+NyGpkeONtX00JO+fHlu5RRjPrduw3ZMo9KpYTMcPBT8Yj0LrApb5RzjNDcpD9ho
# data 2BdmqIN6uPI0vUuG0Dbfhh6rxfSpOeWVC4xFLm4znAEHJOhCmNPBNnyj2gcboIbTB2Cl8e14uXlj
# data j15YUTLfob/HOLec2Egt2DkNl3uGtpuG5v2PN+7qsX6qyypX623GnGzYO8AczICDnq7TQP5M2px0
# data MEIF2hxTplap02nlGbBp6dzI+dc943tqR9ObG3w7DsHoOQYVgHUKzmW+bSd91TWwqfM9fKRHTco9
# data Xs08o9MM40mrBOsGqxXoVGBp/I9tbtxdI2ne+CgUqnnjY/7HXvFvr+mx3twLxSrTlt+bma5N16Sn
# data K2FUqbVdGtDM7nu7sba2sXor+nuelPLzjQrNSuMyFyx9sN3VKfGsreymyvfaJt8Lr/VIq7ovQ+My
# data zifLJmzKdFrY7EOzpqu6pW3afBROe43HXu5x2rZ5HZr7jPfC3CBHVTl0qlYDO7pgO+w+TXanu09L
# data ml4/1Fj1WMPJathIgIXqsYXwKvIrpxtdRWRcKmH1JUdo2JeidSCbudc2NR44hcOLdNM7VaAtXE+F
# data ymu0VhjLzOQYroBDowbOjSH90qkHDBzYat+Oql7M9YoZ8+7TFBkXgrnOIOsE7HUzoD3Tg11z+qmm
# data w1Uw047ATtG3tbpx/6GG2p6LV5FieaXLOMNGZiy0ixz6I12i0Mpx1P0iJe4Mzyo4wnlWwTCDQyPs
# data JtLT1UElCilsdRufOCJp3PU6nB3g317GxvypMMZmaz2lmQqVEnYVqnRyEMIVtGnz1qZNbze/cDin
# data 1OooXi1pfOpNOH74nlvXVNejUWYv8+TCcVxPLCgcQLSwfSeLsUr761VVzHcoNCVGLdRKmaHWquF0
# data p4Yxp0rnm4aoeuQ1Uivfth71KZoB9anUGmbB+qMCO6BSkUcb8mCFHt3UtO85ie/RR/xrT/rq1vUw
# data 5TbNffpZRtd8MjxgBVJptHJl17Olpp3P+tYcat67QeJ/+7mmTW80v7Kr6a1nmp/e3KMxdIpV+kqj
# data B4510C+wHsh16WS4an+lnuJKWBLv095XBLVJ18FyqiBWRI5bTqJm72nOqNZu8u9+17fhVfLE5u2d
# data DbUv+w/t97/Q48FLvhX03UssClkfYQungHGrTO8q1a9TZymCxtbDdjwT1i0oXLqy6wjf9OTehpOb
# data m2pekDSe2unbvis8rdJ2732V04xTi+CYpgZ7RHaTGUGj9PPJFxYUmPUG43Iv6Sk4Eqi1sOZ12bSm
# data 12p9ZDd/8KXmd3f7NrzSvO4wqPO9Vtf4RI9VZ5ZiuaLSa7xXQWYiVEihA31dDxN+jarilctXVGYb
# data c5Zz21o1Gblkl64JjlxQVfcUWBho4bd5AwX2qmndFv/+KjB6YHN81a/0svl3Zcy/R281LphO1sV0
# data jTwdzg6gL0PTVcL/jtpVTu4J7NT7YM+UDgc8smVApVDW4yf9j21qrN3ArTGbXoYtQ495quTOmsU6
# data suOEHkiXZ4TsWptOnGjcd8R39KikccMW3xOH4Ojs29XjvKouuNcKG6988hguXaPUZYAV1cGGI+PX
# data KLHleKZoFhrTc4iSDCWMJa1OGXwUqJQ2V61remt702vP+qofJ7WBg0DjkWcb177RcOpguKoCDbSJ
# data WmsqhYMSLDQZCu6hIM6QbooaT7zVXNtjK7HKDB2v0jozMnVweFfDQkmONWiPm9fuaKg97du2lyxT
# data /HLX9HoPo26eDyrmaxfmwhGee7KlI7NUjjao+fFnmp/Y2PjmXknTay+Rrqne2Lynt8fEJj1sxxzG
# data GSZuO6ZTKTLS1equA8Ev1lOUu7ByQbpxam6mkqyYYNjTycZchQek5l11vr3vNj17mDzWIdXat6nx
# data jWfhX/++Z8hTiuqjYOd7W9FXTzdpDEZFAXceV6tUsNXsfAit+G+rLXbkzoaNV/48WDtgz0SsEXmo
# data GXy2TdS+tl/SVLXGX10L//pe6LFFMJKpu0C7OiMzQ56hJg82YSQpukr1M8lnE5uYq1XPzdQpuH18
# data yPa5eXe179ATTXUbyJP1Xs6ipnJ1mWK6tiQdJpROCVtgBXk5EXz49nOpzSVFqsocY3kunCLBFsMC
# data zL0YkffM/NDphpMbYEvQ9GKPtXflLG7FyZ7LnQDlygzy+EjdVYLGt7Y3PvsCeaUDS5evpodddt9X
# data agVjqltNnr6Rxz38UTY92IB734SVF58++ffWNtQ927TxZd9bPR5YzPJwT5fz78tUwCwAi5ehJfu0
# data oJqXjjScfKYwx20uKrJ5yVT0Ha2DUdLjTFxhml2pNlbOJauEhuyLMsihIGg4f6mayhLndNgWZMwA
# data o6CFGQ32QKfuMpVk+V63z//uYxLfu1UNb2/2bX25ad1p396nfduP9bAPxL6s0rpmkJc3cNCHMaLt
# data OiN1aSKvCl461byjxxYlfS4oKNaq4FAAdk4HZwvoY6UyPL3/VI+uUZdASg85msNOT6lWwRkNRnbQ
# data tL2zvvnd9eT9VfPeHie7ZZYZqypzjfNWZELdyaMRlZLMiuCpHtM279npe6O2x3wwuHQak3FqBkxI
# data WLnS1VrYc8OSiFsh+jHb/1KxOMtX2xwppVa7y+r+H8qDLIvaHu/9kUo5HN7VYe//5WqlnL7//1fI
# data Q8Z8E8t2fVEiZJK570vGqhhGDbSTeyImQs3IGCncG87Ec98eHdzNMEEnxu9kgt/XkG911CEui+Vd
# data 8L4w5Pu14DdsQ/Ee28v3LYY9vIvAr1/I/ZGtxLGca+jPMNf68/mS++SLnmu3iGM5F1QaGfrtFtv9
# data W7uRIfeIq9nd5XYyvAvem+3zWnpry0j8Xm4O3A8t3wUoG3GikO/bYrEdpsyYzxw/kPdv50fkPlc5
# data cYP5U+Gk82ffurk7zW4rSrNbUuw2R3lFitldVlqS6nGmqkK/J/ol3wFdSAr2qzTkKzwSjuO+IwsK
# data +aZ1Gts9rAkJJ5LvaUPCZMJsDUs/OCz9kLD7t8PCZWHxvWH3j4aFU8LCT4WF14bpmxh2f2pY2BgW
# data P/SbRvKt7w9h8X8bFmbDwrfCwh+GhS+EhY+EhevCwnPCypcYFn48rD/uCEv/x7BwSVjYHaavMrw8
# data Yff7hoVjwuKLw+7HhoULwtr3Ulh6S1j818LCa8Li68PHU1i4PSw8ICz8dFh5asPrExZ+Nqw8h8Lu
# data C8Pux4eFleHlEXTvv1fC7seHj4ew8Mmw8MiwMOPxuotdqxm31Wyx2NyMx212WJgSp8vqILccxWUu
# data ptju9FjJTa+tzMoUFtorYD30MuUOMDzLGVe5t7jU7CYa7HZnMWMucrq9kNZi4zR4nXY7s8zqddks
# data fBC0Q9BDAnbIpMxa5rGS+G7yRTcpjcfFXSU5gxZnuZcpIXlw/3q4O1DeEq5QTBmfJykuKWBhYbF3
# data tctaWFRIrkI2VsdKosTqdvO1MXusRG/JKrfNa2VKSK0Zs9dpI//YudxL3ZCR2+bwljArPKQmQZ0Q
# data wbnK6uY0w7UKc2GJzWG22yqtXGI+NeiG9rEVFReSLYO3sMxMWsGBCiE/0n7cR/KFdottZRm0RjBs
# data 6wwvK3M6MH1h522L0l7ZGSi3hSW2Ky0MyZbYfw3xLSuGIpCQgny2X6hKTWem5OfpcwqVqWqmMG/e
# data 9EJoFOsym8drdc+bnmN3OqzzzEV2K3+v1zudawP5j0WG/ifs5VrXf2xILOHPphT2SCfAr3BZ5i8s
# data b1fIfJg/enUfslJ9zTKdK/9/sl12J9Zm60vK3IL3yVpLbGAycgJSjlQjdchJyCykAZmLzEfOQs5D
# data FiAXI5ciLchSpB3pQnqRFcgHkFXI9chq5BbkNuRO5C7kPuQB5EHkYeQRZA3yOLIWeQp5Bvk+8iPk
# data x8izyM+Q55AXkBeRDcgm5GXkNWQH8iaSaeMpQoqR0cgYZCwyDhmPVCN1yEnILORi5FKkBbkeWY3c
# data gjyCrEEeR9YiP0OeQ15AXkQ2IJuQl5GtyGvIDuRNJHMF2wEpRsYgY5FxyHikDDkSmYycgJQj1Ugd
# data chIyC2lA5iLzkbOQ85AFyMXIpUgLshTpQnqRFcgHkFXI9chq5BbkNuRO5C7kPuQB5EHkYeQRZA3y
# data OLIWeQp5Bvk+8iPkx8izyM+Q55AXkBeRDcgm5GVkK/Ia8iaSuYr9jBQjo5ExyFhkHDIeKUOORCYj
# data JyDlSDVSh5yEzEIakLnIfOQs5DxkAXIxcinSgixF2pEupBdZgXwAWYVcj6xGbkFuQ+5E7kLuQx5A
# data HkQeRh5BHkfWIk8hzyDfR36E/Bh5FvkZ8hzyAvIisgHZhLyMbEVeQ3Ygbwb7+xr2NzIaGYOMRcYh
# data 45Ey5EhkMnICUo5UI3XIScgspAGZi8xHzkMWIBcjlyItyFKkHelCepEVyAeQ65HVyC3IbcidyF3I
# data fcgDyIPII8ga5HFkLfIU8gzyfeRHyI+RZ5GfIc8hLyAvIhuQTcjLyFbkNWQH8iZS9D32LzIaGYOM
# data RcYh45Ey5EhkMnICUo5UIychs5AGZC4yHzkLOQ9ZgFyMXIq0IEuRdqQL6UU+gKxCrkdWI7cgtyF3
# data Inch9yEPIA8iDyOPIGuQx5GnkGeQ7yM/Qn6MPIv8DHkOeQF5EdmAbEJeRl5DdiBvIpkfsH+RYmQ0
# data MgYZi4xDxiNHIpORE5BypBqpQ05CZiENyHzkLOQ8ZAFyMXIp0oK0I11IL7IC+QCyCrkeWY3chtyJ
# data 3IXchzyAPIg8jDyCPI6sRZ5CnkG+j/wI+THyLPIz5DnkRWQDsgl5GdmKvIbsQN5EMu3Yn0gxMhoZ
# data i4xDxiNlyJHIZOQEpBypRuqQk5BZyFxkPnIWch6yALkYuRRpQZYi7UgX0ousQD6ArEKuR25BbkPu
# data RO5C7kMeQB5EHkYeQdYgjyNrkaeQZ5DvIz9CnkV+hjyHvIC8iGxANiEvI1uR15AdyJvBfu3AfkVG
# data I2OQscg4ZDxShhyJTEZOQMqROuQkZBbSgMxF5iNnIechC5CLkUuRFmQp0o50Ib3ICuQDyCrkemQ1
# data cgtyJ3IXch/yAPIg8jDyCLIGeRxZizyFPIN8H/kR8mPkWeRnyHPIC8iLyAZkE/IyshV5DdmBvIlk
# data fsT+RoqR0cgYZCwyDhmPlCFHIpORE5BypBo5CZmFNCBzkfnIWch5yALkYuRSpAVZinQhvcgKZBVy
# data PbIauQW5E7kLuQ95AHkQeRhZgzyOrEWeQp5Bvo/8GHkW+RnyHPIC8iKyAdmEvIy8huxA3kQy17Ef
# data kWJkNDIWGYeMR8qQI5HJyAlIOVKNnITMQhqQuch85CzkPGQBcinSgixF2pEupBdZgXwAWYWsRm5B
# data bkPuRO5C7kMeRB5GHkHWII8ja5GnkGeQ7yM/Qn6MPIs8h7yAvIhsQDYhLyOvITuQN5HMDexHpBgZ
# data jYxBxiLjkTLkSGQycgJSjlQjdchJSAMyF5mPnIWchyxA/h/G3gWuybKNH7+fHdjGWUFFRB3Mw2SI
# data Q1DxUA4YTxwsTLQwMUHAsEwRtPCUw0OSmqKzAqZJnkJFYWq9TjSsrKz0bUMrPAWVMDZOmzL2yGm/
# data 6352a/T+fp/P//++Xfte1/Xch+u+7us+7mGmEkwjmE1wBcEcgmsI5hPcSFBFcBvBQoJFBA8QLCZ4
# data kGAZwWMEywlWELxA8CLBywSvErxG8DrBGwT1BG8TrCN4n2ADwYcEmwm2ErQQ7CTIEOwliHpJvxIU
# data EnQn6E3Ql6AfwQCCYoJjCEoJhhCUE4wgGElwFkEFQSXBOIJzCM4lOJ9gCsE0gpkEswmuIJhDcA3B
# data fIIbCaoIbiNYSHA3wSKCBwgWEzxIsIzgMYLlBCsIVhG8QPAiwcsErxK8RvA6wRsE9QRvE6wjeJ9g
# data A8Fmgq0ELQQ7CTIEewmiPtLfBIUE3Ql6E/Ql6EcwgKCY4BiCUoIhBOUEIwnOIqggqCQYR3AOwbkE
# data 5xNMIZhKMI1gJsFsgisI5hBcQ3AjQRXBbQQLCe4mWETwAMFiggcJlhE8RrCcYAXBKoIXCF4keJng
# data VYLXCd4gqCd4m2AdwfsEGwg+JNhMsJUg4yD9iDjO9CAP4UN6jC6QHqMvpMc4Gv8+FWAwxAXGcIgH
# data jPjLc8ChXCgHIw/iASP+zRyMAogHjEKIB4wiiAeMrhAPGN0gHjC6Qzxg9IB4wOgJ8YDRC+IBozeM
# data f4yDIC4wDoa4wOgDcYFxCMQFxqEQFxihQXMw+kFcYBwOcYHRH+IC4wiIC4wBEBcYR0JcYBwFcYER
# data 2rsCoxjiAmMgxAXGIJgHMEogPjCOgfjAOBbiA+M4iA+M4yE+MEohPjBOgPjAKIP4wBji/O2ZoaEQ
# data HxgnQXxglEN8YAyD+MA4GeIDYwTEB8YpEB8Yp0J8YJwG8YExEuYBjNMhTjDOgDjBOAviBONzECcY
# data n4c4wTgb4gSjAvpLMdH0gItahKorzbyGiY28hsONng17G4SWrxp771IIfb/3r5E/7f6rt/ty41O+
# data cwDfOoB/OIC/P4C/PYC/MYC/NoC/PIC/MICvGMAfG8AfHMAfGMDvHsBvG8BvHMCvGcCvGMBnDuBT
# data B/DzB/BzBvDKAfysAXzEAD5kAD9mAB8wgPcdwLsP4HkD+N4nA/w/gG8dwD8cwN8fwN8ewN8YwF8b
# data wF8ewF8YwFcM4I8N4A8O4A8M4HcP4LcN4DcO4NcM4FcM4DMH8KkD+PkD+DkDeCXm8Ts/JksSJZ2S
# data OLGNs+uMTbJ4R9UGpQvtQQvUrvfliYLSWymu2ZPi/bLXKR32nA6ORNYwJzskXkxj+eP27GpOaKfe
# data w/bV/KROFOUdIU4rz3bYx3XwR1F3KcmQBnjyMi/IO8xh/7TdhZbSDvulDk6o9YEkP14mNGTkK2Ut
# data hqP54TP9aigJVz3vb4fsb9ByLQ3chpmdRh9Sz9J2bhGSIsubW72JJqUdSRWWr7ZyQr/Qn8mmnhvC
# data UF5Ys3erq9hhj+hAkt+NqOb5Ogp14veWFsMcAPQKkOB1hBYw0pwkcyFXWCK0Uq6RNE/tsMvZEv23
# data vhKreDx+K+8wFeSimaT0T8uH9szqcNGkpOnpJBrSC3V0VeyDezor8prd+W4lEi8y87j+RXyDw65s
# data T+pcn6fq4V4YYXXMiKOVVkf4MCj7y3auVPFo3NZ6Jm0+LzJOuUk5ATzR1YbbNHor+gi8tKCeiRvj
# data PSWRjnokpNYrsaeutePP4vbAUxR4jm+Rd9czUt7USl7g59YITr6SbxkPmoAxHl11fH7xeuXxrjXc
# data 413ZIg/bmvxBhfvzh6tKc453reDy1EjCK/2RQXKfNOjD9hGnuDQ3cHg5tX/NKZf9aD+/lGMp7uOV
# data 3GRQUQz9OEGUvV7pUowsf/V52Loz7oDWj+arkaWiD7f5Rk2SOR5R4glm0zqH3a89gXaho8DOq20J
# data dBjNL65niiBtnkMOulNtT5SfW30pPpQ2zEFZZvULaIHllJCyTOuPs1BcZFngAtZZTnFd1JRlYj9l
# data kfXfYYRIYFkgSNE57AfbVFCKa3uhGZZK+5h2SvIjI5Q77K+0C9q9XS+1N2w43Hb5reOPOnN5JUnm
# data Ecu/ihvf7rLhGxMa5lJyZPw3Js7QvvYfNgxrL5rxtuxaDRUeA3WOaEGIazlFcS0LuFEWikpOH5Se
# data ZPHmZtqur/7G5JLnsD9sO9xWviGqdYjbku5dj1EIT729XfDW4bbjG35+LJAI1fAZI1JL6PfbBYvw
# data k/Ptwg2YP9fu/tb2dpddV9qv7+LehQgIV1oR9945FOKqfio7eNegDDf18a753J8eC8a9tt59f+nG
# data e/meoImA3vPle+wvXe+1/+7GEeu89w9SDyt9a9NgNQp+a52Pekn3zscd633VkC9miDrJ7J8xVJ1M
# data c++usmyO8W/hcpPMPtnDNEjGvetvdUyOYevekjBM7Wblcj2sG93WK++dEwam4Jhqw59vtk0/jYKG
# data 0y5qHu1Dv8zw3KhwoWyLGXEYwwOTexiOqwJxosKzJFHhBeQNNAhocMkGRaLCpyRBcfzR7dXJCl5p
# data skJY+t+0ZIUIONfSrWYRN1nhBrwv0JDSPIXLuGTFUOCHwTMhPPNr9w7G+TIUWy39rm4atzRPydcm
# data ahqCT76ECnJdyrO+JvAodUv/OT1hKTfoa5Mrx7NYmDFS/LXJg3MRuZd+bfKSCkt3ZnYE/ZQ5qDQh
# data SwSaoRIf+PSTDCnduWxo6U/L/CBfwNLBpV8zKrFXaWLm16ZR4QVtvju/NgVKXEFbJFYHfc0cEHtD
# data rnGSYfAplUwATYXYF57uln/NlMu/NsljvmauA4ZMGBck3Pe1KVQCc1mrsORGEK8IRnwrTxMcz7Ve
# data 5xTDvMS1VeUNYii3aIbnpY5+YlhIo6AD0ehxWAFPszDieFcmP4YZU0ZZLva60JTli14XiHwck7Kc
# data pE7fvLdUXokuMCJoC8dlZQ4ap6U/7+HKFUKOHFEOe2YrnxY3PH2FcaXC+YOQexXkV8YUKH+H/+lT
# data p06FpcJ+6xWE2hbBvikH9qqArr9TKOM1mPsWIiSycrj8lvddq6NVj1pUlCW3tw5mBmTZx+FaVsKo
# data 2Md1jaljeN6xzDgxskRzKMsVd8oSTUWb3Tk/MTxxHSMEfQhyi+FN5VhuuXMsIRyF2R35xPwEI/cn
# data xl0usnJFQqu7UBd7/Z6LVSRwsQrdIiHeOK08OnrUtyNdiucyvBEchhrtUqSOthtQ4AImUEyFaaO5
# data DDWJMXhY8139TidZkAhmZsat6FaQfw6MypZFdBAtoKnAn2BG8j9704Rc/co5lpk9dxlU5WblwwxR
# data 2zLy9Bb6NXo6PSJbwfBmOuxrWtysPKqemTvW//Rc2pWhitYrkZqvgRmqh1cM60gLnmNfaRHD57wW
# data bOXclrnwOaelnhFPEZRSgfzi2ymTsyWwCuS3BGbj1SW0lVvsASuloOpKK2fXlWbLXtcSnNOzZa7u
# data ldjN9rYK3uFJSrxuvNaylXan/3ooYp/3m5F0c+cfFTjNPTbNhmy++tbDeuZyRJKFI3zAuMPay1fX
# data M1URqfQdeoNSCHx5xAalCPAYoCtgGaCL+grkKp6/SdkAeADw/kMcd9TkGIi875o+i8V9Cj0or6yh
# data pnKmQn/Koe/kYUaxRcyNmjlc5nanzCrnimQCwIlcSsa9s0RK6d+TcmAVO9Dy6sOx4npGAevsnhZZ
# data /kYlr8XHpy7fYS8EiWvx4gYoG/LNxnpmjK9zNd5vztfxQzfbLad/NfEkv5o41L/8k8Sz8C73k5V7
# data oxmv5QpLjYoT6qc/nQ2zjAsaf8L2Z2ZSp8o7ENbi8WmUZX8vRLv2NvRsNaw5AgPupS1mh/3X6rbE
# data DcqHxhO2z97Euw6/iOn0MatQCKvm4J9MyE1BQxTmdFY67CHQm8jyffddWDE0scPvmFM3BA81UOHw
# data HKL9Ujde2/jqe4nYm1Da8jsm6pw6ln8H1rsyf4Yj3hQcBLV62L5f4DcFxrn5V6Z5E5q02X7gNM82
# data 4x05lH23F0lnd+4+rYCxzHRLtbzimfRkWAspy+peSLMGjTtu27Y2tuGEbVsuCjxh25IzKG1WkMP+
# data h5lfogjC1mX0IekNPeZyu2HdE78W+10t1O09Y8LXBmoyrHXiByY+jP2/TMW6KDoSSlb149SLusHi
# data pbUmymdXdEXtoOwfU0MmlEPb1GklRioQp1D0m41iwMJeby2O7efN1FSeTZX5K2N5/tNo671DTYdI
# data f1ww4d44D70xu9P7NDc0XN8MkbvGzKPPZoOPlnLFYZD/ezZ2h55+wDRM43bmxJy3oaTNnZ4g905D
# data ss120WnYr5hQiODBA8Y7sjia++Bb/4PRjq6+U9vi5Ww9xSY+jf3VeQqNq6LfTspqSOi6yrthxNaN
# data M0v85FofhgqhIl2DB+k9gr302PoJ4OH5+rVP93ymSJ2YpqY67HWmP4wwV3z40DgpkAv7gcFgnVU/
# data KZAC3t1MQT1mPcwfbndhFMG48CrWTpIO0ldbXb3+0COILSS9ey/JLBruZqXc4s3+6xRmV/94c8O6
# data ZmO1Veh1w0An+LcIqOWwgu6LzoPPb2vhqG2fb4pKLI6+8sDbmg9rbUNutBVxkmNzW0Sc87dwLHpH
# data BNNJnR+n4xZNBq/uY6PWxYxCb9QgCQXrxp5LMaQtTDP2Z8op7PUFp7iho1mvXzK50L8yQpUC8r1G
# data /FV6qp65X4RgPNaVQUtNT5QCupvdH/4B/sA4FMbFjktJnX++0mBEVjeeICiexjYwYIPZAJYtmke7
# data Wb3dkjqvro6hU2g4Tts/NuG+XUhzxdibSPqbYWDP/mLAvXg4+ucHPf6fRl+/i3cLzc3XjA7PilLH
# data 1GEfIGtyVuGrzhf0P1+AUDqsN1lAKUBfGihkAt2B+QjNeBOhraDLBDqRjNAD0LeD/kwaQqVzYF8O
# data usWAcwBxfwF5ci6/SfMuUBfqGb8y/tFSJei4wgu8uNcYvAdsaobZxlT2M4V4ULev/HCjr/hwI1e+
# data t4EjVhsRmvf3KMckamWvw1wIafBv2LrECRIFCfnKDcr1yq3RXD0/8VYKV+v3Qs4LqOa9GxTaCLQM
# data 0lrwfVycKDFfKUrYoBzhv155x4tqOUrFe/87z3xIPxcoEvLg9/GFX7gmuibg0kfkv6UTQUqJVgiz
# data ih/0pztYW+NwSaSCNij9c4RXRkE+IeRrhbpcge8H/hqcU7wTBiVeNSEJCvJO9I6/auL4eCdy07nW
# data OzFc2zYu91F7Xkz6UWtC8lGbh8/RrsWSremixG/TkYS7DEmumvwl2K5VQ1V5unO+8chl593fo8cM
# data uyxfdfIlz54qON9FBdBo3J5ol3sP/VGQ/wIXTUAazMoFLlbK05txUa2OdbFy3H+rQWOX0e/QPCuP
# data d73Gm/Gcuzu2vAaNTzLzx16s2bE41iyMvQiryaSY1bFJ5o/ivnvMnzIYYpXH8HYvWMxjuKk/1fzw
# data ePuQ58YuWLwbUgosswU8hpNaUfPc2F/hOZV6xej9hShemb0l+0i0qJabrUkVzbx3bpiMWxfVzX18
# data T4B+9b5CTd6S1m5sdWx2UJHiIG+Gms3V5bxw1CqiqAnUHQ+ZzcDJeWyM/IKHzwXNFG3QvjgqYzHX
# data cpWjCubpfSwqL66BChI1TKCtxg6Ze1090FVZRA0VxAmKCVjkXxpN3UGSjAWRV3hBXUZuUKcRn3/P
# data 2AZtcq8IoqkiyqpAifm8sEEML3UEL8bMz4D5I1UWMwhaUhgNsgT2djPbDEG0t3ge7GIouVKqXv5R
# data doGZS/m8VWDOi0p+c6t5bcZWM8Xdal4dAyS5lWEySGAnmIx32JMVwXcgNaK+ZdwH2QzUYd7ZKdA7
# data Xr94ffeACVB90uyFtgPxSmHm/46jpugHJlFDknnya1TL5IVeoUn3pyV9bxVz3wCPJSo/o5PMeW9w
# data P9kJn7cZ77CZyt1mjmCVYqaywOwpiFHCWqbaYUau3MPU1CTze9N5ES8o99AXac5hvVIRelGZZO59
# data jVN0AEphXt1hZqbtMAsF5bSfgVcBc/lkSnPNxDnuPzog/JrJpeiaibcaWjx6PrRCHY1bMCitC2aX
# data QZvwDiiOXgC7Ln/6pNEb9rCjBT9YxYI5Zr6bm5njltEtsCextr6bsdP87ptg6Wqu2t3M515SJpq5
# data 3GTlHjMCa70UJ2AsDI+9sW7noR3rOSuZLzzorX7UZFWg3uT/zlZG7P1yNMcyG3aksykenVKTEN2F
# data vrEquLT51XcEsiTzD4K6GsUMFMixikEfyRErZ1/qt0s7wj23MYvStjEp8nB3YxYPLNvGLJSHu6Jx
# data 25jX5AqJZJlk5flon/tBoyfQfMgLrZz9c85I1w9zRrqP8Hwxh4IeL4x+bBDTV5oZhbRJN1xMK2AV
# data +qv/L4geJoYHY0YsAhvlhfQQWuOnaPkr5xpI4pVXrQpBnPJStMvdfru8XbJSppQsgzK2KsbNoPvt
# data 49pnh45b1vXAOVtX91dGu91tHyGElUcRGkeX1yjGTYZUvu2KaWYjGtcDUc+n3bH/R4t0QjryihSe
# data /rcNSW16SmyHpx4073+eXn32dKLJnsSjIxOnJ6Gx9cxD1QZlPdNQtBl/ljHweb/qCeyLu5VTE3tg
# data pqTU4/LH6abQUppbhXv3BLtX5NRREdRYq1EcShmoiDYjmijXoxJukBhq+qYdSY16ikiXQWrQc4Om
# data 01i6ANIdkKJY6SxItSDFs9IJkH4G6WVWKgPpGkgLWakYpCv6+lDPOjSWkgQoL8B4DWOf7G6P1HKn
# data TslHE20Gq9H1pfeUjJEay5W0Qvzsm4vQhBcRCouFNeglhGSAk15HaCSgQum87+LTn1UhaYp+Urww
# data aJ2y354JNb1s4FuFvEmBuHwz+C1evy36BT1vxOYQZV3HyGbWm3rYjwpaeK40PQxmJq/urU9mMsPF
# data gwWc2xNnUjJ5Xb/9YBs3+9XYZGaCXMhQM1sMPKuKSz33lhIFcRlVyBDIpdH5JI2kNytfZXi7FFBq
# data edu2aP4dsX8ULQdLWlsLtdQU4cQOg6jhqDWQsziYXxck4+rHyyh9quwPAxIHsj1CibuhrTOhPYO/
# data pHCbolxobzhrDIFI2uMoxjtn1UUrx8vzPhp/MdbjvluCDPYmqnSXlkLxeqjn4zZJNhUuYdeBCbRL
# data yw4x9EwrknbpqWlNxk3gKy4tj/zmnCjY685RazqHH8ypO2p9FeG5OIpI00BKsjjkOS9gn3rRQ+nt
# data Vfi+xr1Pz+5MubeQmO+0FnaoQRPgpDeWCt+aVmeiPns51lILZxRxYsB12I/PTQ2S8g3DtJ5aJNmw
# data gBL/bUyFPenvquTYB7W7cQqFPnUtaL5R7RrJVSfH1tZ5L+bsd9jPODilVBGnhRKVMFzYHRx38OgS
# data hgdcmWMrcPhMqHFQmhgzz32O2c091YzcL9wew1GauRFcDS8G1600u/kes6Ukiulqm2rVW7XuYZzS
# data nbFDa9GktXoUmqdvCfg0OudOoFu6ZTS1bsFzymuPtw/iWWbz0i2bqUzLZt7ynIqclIZbqamyRkMJ
# data I5Cvlf0JKISaX3dUWZHr3XsljAikVx3cUZT6FkiuIM0FiaO+AZIbSPEOjgbSul+7R5V6w2naVa4w
# data c73xqbrMlqqoArv+Uwu2er9x/vXzCvMuMbKp5LKRn0aPuVPgnm7xYu26+pgfhm1annMVLESW2QhL
# data aZbN6GROc46g4V3tSu3mEH7dW9Ae4Z2NC0bSM4wXbGiVV+1p0FB1Mtpm/EzkbNlstkTcuhU5Zkil
# data mu3o3FB5wVY4uqX2G2OZdSX33jkXmUvdy0FBsA75WCgvvxqxGE26r38r4Hz0ndr8Bb/gdTUqagKP
# data 9qI5ELU4zhx2Rw9ERvLp6K5al+xHqUHBPAMKgidRg+gHTRuCIww4Ohz21p6t2YeiXe48St0UDKt5
# data +NE0SvyHkZqGYG4ZBPF1vR9Jf9XjOfP3nqOQ8hdIOSP4BqScTh+F/N84kPQ79vkP7PMaeB4SzGFL
# data um/cFPwfw23jomAxqe0LtjYOpFkcfB2ifzo7G5dBGUfZMo6zZRwaUEabcXHwfbDn87TPs69EV90Z
# data yghgrIV4ndYLLfXcxbLP9f32Uy3c7HDGT67hmX89jH3xAszO9J4qh30T9sEnSbF4dHji0bEDZhUV
# data zPoufhA9QbIRBk6FOCgQap4P7WzVH8LnVVmz3jWIOglnIgml7rfPaKE035lg9y27r/fLr+pWWRSi
# data OuNEGa9mQ8DWND0jLDPE/nKn357d4se4yqnsMMZH7s///tfhcUey98UOuePHcOSguxrQiVaJDLEy
# data 17pgmesdGezGxOxOjPcrNflIWrMxS9at/30E5/SkSX60tGbS+DAar1s/mQWwur6phJWWkQf027e0
# data vNzq7QZzXwu2iYJ9uAdCPDns0XZUUWe2N3siFDQ7HklumngSPNuuN+freCfxySXP4a1DYkGV/ApP
# data wy/NmukT415DiZHYZoxgz0kwM5tV5ycT/nXz3PNywqeYxedDCT/PbNGGEH6O+ao2mPC0uUgrJbzC
# data nKYdR/gZZrl2DOEj4OR4hT2nabsfmDgSdTR1ixJ/YaQO8oMC4gOU65R4PZjfgqSn9MPjeUGkFpCP
# data 6IfGc4isBLlU72yTCCLngf6BiTfZJ8aXbc0e42/PI/QFUBXQKaAThI4AlQEdBPoI6B2gN4GWPO9c
# data p3DMnLFtX1wAcZPeDXGTVx3NZcfOhmCBHsFa5QFPKRxFSXSTM55f7N6afThaxI4eFzbGn6XZ631S
# data elZY+ZnVW4jPGjSzbRaS/ADnjjho+QnrLC5H/UsitQ/fQSHJrKDhNKfYw5omohnFrH77NrOCnCuF
# data fUh6mx0bw7pvm6jzi2Jv1t5mb0244hnBP0Cd/JI4GIn99vdNUm11fBzrI5WpSOccW/n9+PPJE8gL
# data /q6sDcquhbGlsDxR4dH1tbGK5FgGuc8SPs3kp6M0R61+1APjKaJ7hb25uK/CpdU+OZqtiVU8+lWF
# data rdgQvJ4dqQ7796ze5Q7WbiLjt8Z4wrqCy1WXJOI7xg1KnjokCAVyi2km52C/3dssZ3cqDvsB9n4n
# data rRLzR544W1rTmVL5T1s3d75cSYXzShRsaz1NKdrt8QrWNiHYvpXwHFNKdVLn5lwUOKH8ewYV9cPJ
# data nfUDa9tIbBuM++EGWJ+X4ruWlN7J9PTRHrYDYP/gXpwyg/iqpnN4pdNbArYlR4xUIH4e39cC81qR
# data XgTzWrLBYU9kS+ayrV4E5yLEppraF210emUm+5zHPl8cPLtzTSX2hIf1mKvTzrm0086drJ1jSO0j
# data oadupQ60lDvA0is9OK3nM0s9/mVpLbG0s7cFZs/Nnf1np4PmPFi9ubPyLE7xO5w40Bh813He1p0c
# data bXVMLold08LheNSmmDhU9KgoqyP8nFWVhO9jwm6hIGfkvsJsC0HBm+0fnsU3W1DGB+HaX02XfKJi
# data 81pE3JqugrP1zO4yvm3WO98xllB+y5YgsPYNjm3Wmm7lTFpOz3PuimyqZf12d5PApnrjRPQjw3em
# data Sx9kNP1q+lJCBUN97j/cS+rsTi3rcfd076H+7Ldfb4a6qSpb99x0K6IKwE6K+uLWRWPRcwjRQEFA
# data g4AEQN/PQmgT0Eagq3OHoXdnsWM7Bo/tfTCu1zIDx/WiYD7bW4PweI1Jfegc0xkMHtN8do1yxnB6
# data A/bmq8xtNu/i2nHsnLCQRH0icxTSD2bnAC9Wh1MrGGffxJAR9wL75K6xnilSoXFUJaOcBeMgkjbR
# data 6GPYYzc/He/ePXPPYxST/BI2/4zg0ZA/isYjvc9e1FGom8CmPtqHP11JWo/agVHwXxIF1p5W6Plz
# data eraVW506Y08FRIbNsBf2tQ+mI5TzBexy5lE21fxapnfubaZXfiia0qeMyLmCbIVzKVvhy3oTmmsw
# data oYziaGHNF9F8/dnorVHCu3hH2mq8zXSiWqZTftW/yUiJH8LpaPCcjUpJdp52abZXfHK0/ty9cyk1
# data KdExj6ZzqR5OuMSCYjLSIq+UZcfp+uxpHXy6z/7fjmxFn93cQUnw6A5ovnquHWx7+6Xvo967RCF8
# data B4Hys7XULF+GWuKho8SChj772Q687g+R+3SitEeGyCv4fOgFPR2nFeZHaoV01iicRkXj76vLdPgs
# data SE2tih2kH8K4FOFvVx/p++zrO3SLudlwhhAnM4Hy0ug2vRHOfy3GimghPH2vA/KG4FoGy1/j373d
# data Z1/TcWqxU17Er71NiW+xp1IcXyla0XlhvgLqxakEdBlNRRQzsOaQmv8T7aP3IzVboOznO07+T82N
# data bM1C+qkXebRci/LFWo/RC56dNHHvfe94etIUxntDKnzHedmh0LmQ+84NDhTpB6uh9xVK3GsUKRAq
# data mobQiHi8M+JDCnGYw76X4dFzq4cl1TNpKiD2dJoKp9Mnym5lKE1NCc/30eEzuGUHB06WcmhTaEeR
# data 1gVma8xLO9K0fIhYzAd1yIF/meUDOpC03kCN+RP6jneSQi0zEEqBuucCLZqGxyI+wdczVSovGs+C
# data jFJovS6Es8lcMT0B8o9qd6EvaqXA1ba7KPE3Y7jUwe3Z2vej3Wq3j3h3ovB+MB1GR4L2+XZ8fsG+
# data FVkpkdAqFOqsXK86A5IE5Q/WLgx4VyYyyLSvjdKliicE6EUT/PUoqHt+k1ESTOkVMFID84OghwZZ
# data 6r0oeGo3+NKDGWqEeEI3SIz+vrF7PhXhRtcZfeh7xvxy9tz3ggBsX1GUZKG8C+knyj773HYeXaZF
# data 42BemwLzWsxpmAeuRI+qfRuB76KlNc/RywP67C7tcvBln72uDY1x+pRHuyYeb3FxLRs+j6YCF8Ka
# data NCK7z+4Nbd4Se/cOklxnUNrRBc3GbXDe7EVP57Bh9K2qURBpSDpLz82/dV4IsZDbX3UehUY8CEhM
# data 6ixbPSJhgxKpJTSnYj3spaiP+uwp7WKYda/mxj2KCsQ18EaNulfPzClCY58oBS3bpfj2O4RJ0yrA
# data Pr/2KJpDY0tfaafY+Qi3kJpyFuYC7kSjActF7cnsPIJqTk9BSAP08/QB+6dHG1/st3/T9//cPcEz
# data vHdy2Mt1eKaFM3Df05n26W5B86fnWeduyKOFg8JhrutvU7D3EA77Vga/wbGrAO8R9/XBjLc1JlZl
# data 2VowPrsb5keF5b2C7+KpcDnMkOugZ/pb5TppEN9WtxrnzWICG75ivxvpsz9qTan+iKkKi6keBbuN
# data 6TRe3W6aRkkc9r+e5GgfAMeuQ5Tw3k1Y86SB2gQoJWc95DzXhutO7nPOtipLbMHT3VR8Abb+M+Pn
# data pI6rrX66Mqi9dXWN8SjRfQm6NNCNWv2F8TDRVbSi/8uKw0+Q9Cf9P3Zcuxf9yHv1TvzdCFVTk9S5
# data fjXVw7Uc6aEkI/y+M12UXDB+SErb1or3aP0qbCXqO5pdDHs0u6obekBheczu9/phT4D1/Dvdz3x+
# data wOgBYwd/I8DuzMoh9qr67NFtcnKH9IMD+/0XttRfe6HtR5PB7z+oYGdWNJzdmSksV1Vvg+8VxPcK
# data sOMdA05/BWorhb3R8H/tjcqZhQ1Oa84MeL44eI6e39X55ih2f+TcG40u/wFq6bP3tuLSPu51ej6M
# data 7I0msnuj6fBkreMjpvP5al0k8N/1F2sT4iNZj3S1SHVxhLe0RGrphJkwGtDquTTuz5/YUt8ipXr9
# data a/X8iqye85hWWCkpsq7D6YSkpknq2c4dgjGM3X/22b9pKYPo6hz1AexC+3NH7RtdPqqyz36QrWkq
# data 29oxuLWwBxWD9SgXWz/Uge1eDifQm3oxsba4Ra4bRfj9cOK5qh9BbAcfpWHrV7R+CTa+Amv77M4R
# data lWR07aXYOzW742TTpuBOw/wmVFMZgdAdoKVAzwFNAgoCehCO0L3JCN0GqgVqBHk1oD+QH9D4cOe4
# data 5tEe9MkqFIi/9cUz81S2Lfqe22SMO3dDLmzfTmBPR/32/9Q4+/dKz9H/GeEVf4pOc9S/JW5Qcp+d
# data e4Rnheo+u2urgtw47unHEVfMjvSDPU9HetGzkb4LRhu3RM7uhVzB3zhdYQ+Oa8GdHogLnkEaNAF0
# data b/YPbfDD53h2bPlJ+u1WRzaMcD8ysgRkhF9IkLLx8E0LLimj5+n4fvXZ+E5ix/cJOA05R5reLNVB
# data 7OXyrSGUmP7ReJzor4Geb7u9GpdT7fjdWEb0F814ZO5hx1A4aynnDh6XzhHRbx/t+Nro9NiYnv8d
# data nxdgz6g45zwzZLr2sPvGubTf2ZuwavfZV7Y89dpjOCl+qscch/jsk1qnx9RQzkLa6a9ccxk7C33M
# data 2ninj72B7X56jthMzhERbM0/GnOJ/SlmOevlX7uxdS6sl7kGPyjn+9X3jLxnPuaBj2fDfHELn8mJ
# data l2+yXvYLTIN59Ht2HvVs+dbojNOj/V+xp5KYyg+MC0ldQWYx2d3e7p1qXEC0Q1kPFqh4Z3lF35so
# data xMYJa83mrsWV2JebOxdWOn24hdVzWR/O7lxcWc/4fgb+E4L/RN2s/+Jov0rwnwr2nXDSdt6cJ/fh
# data E2j/WcynP/NI11nn/ntzpxVOTi/DzgN7UW8qhn6eyvrwh378Gfcsx4OzTh8GsD78wTiOjOIvTTm6
# data Z6ccLu+es41VT+qNB5oF6H0gp0+G9//G+kTHntR4GiSb3Xn+7AQav+NX8uRM04FmTySHdHyHUEtJ
# data Ti+lAh804XbOPcuOvr3xYQhtkSNUDLQdKBxIBvTNJBjbQGOAlEAVoQgVhjrH+BB6NF1SVQgreNCn
# data /bAO6tm24Fuz4WyZHGjRR+cXwSjHNg4no/zaFbyOY5t/JCfRJnZWXExuEqV0vXEmREYUnHEc9p8h
# data Ln5j4/McTj25NPqX2sDs5IDC1MXSZv3RtF2pIbI6/XfGDcE3DJOzuftnB1+/f9HK81IahGcE17c/
# data 888H0E/n9UezpXREtkgNs5IPt4e3Bt/hlfc9MImgXLHh+Js2Hfbu30/02ttwVq3W8myzcmBe6inS
# data 3jZ9OTkznpqJT727onOtiCOs/Y1BKihpeHks777QSnHD0yhxgVHUw88JxPu2ZvaufkqHEbf3lUTe
# data R/jWZgH7Ngv+FKhR4KwgUblwX5/9hAnbGPXsBmPTsxsM5/0qNfZoWi6suGIRPvH12/3Ye483K3Gu
# data cexNweaujMrXAo6k4ZuKGbLNnamVF+HEMMYwk72JgdWgOb+aCppJDwKv4jaOduAYWWDA5dBsORzi
# data 35rO5yudHt4k/YZ4+KQ+3HjRSnl56PE3FuMN40mpy5o5dFz1TJobiD6+ZXQpiYN2pzaLtQKWS2kW
# data 63BPcuDpNTa/a91wkjMBcvrhpx/zAr808tn0imasoYLQx51GHK9xYNWZPiowUovtK+/lasDDEp76
# data mJH9Jqr3EJwXVD8fQ4KJCP0SglAdUBKQGKhT5ozRInoLfcbG3TSS5pz1sG1b9zM9mUbjI2i070kM
# data B3bukTQqofZT02Dv0uzPUN5U6X9sqs1u8KQdzgT+dFg+NXk4Q7mdAy3soMK5ynvnGlJdQPPnfAuk
# data 8KP96dPRwnu7S5EkecGHmpFpHlAbu6ZOrj33WapQefXcuNQT8wPnn0gNU/ox3LQfz6Wnrlbs/tQ6
# data nwr/k/1u2/le9wcT/64K3lfPiH1vmgZJ6pmAiHVKQZE3vUE5Xt1rP9dRz3j7VnWrHm8B/w0qXiQK
# data AO2JDkc81o0ocuokoDvY0cPqRhLdaNDt74jU2uMHFa9T9tp3d+A58aJqMPQ/slSpHr3oh9fnZjR+
# data k9KFbphy3MpzW8Tw9uL4cTFQ06RT+JM6DQ+YuKKpDXi/L25+P7r9zmDNiRYkiqK5LSLUa18KZT40
# data 6CA2RHfq409aubzBGm7QOqXf8F57EZz0BmsSlT4MNUssMxjm0CgkXz+4NGNUbao4+G19v2x1nYft
# data 2rogejBEQTnda1/RgYJEDE98k1gc0XGDbdEY0qKx0KLgDqyZULRIFKQOKh2r8YlxV18CixWWXhU+
# data K88xIJnCUlFQlXjT5DPdw/aBhGu7nzciG7f554IKfK/oNkSN9V/G4ydga3avvb/ds0ivxVot0VKw
# data LuP3RJIZ7LU/VPjZ6Wc5+u0NDu4o/Ga8pxrXmmC4aXItuclEFN1kUorW/xlAFxrBc6qv6WKMRXg9
# data URsPsmOgl/1GFsH67q7Bttap4IToltB1PW+Ieiu2eoaapLvQXqjdx/LYGofdg7WlVPUhuWX91IHl
# data /aqBrdxn+EfyVG8jJe1p9yhC0vf0BSTnZci50fAekb4Aaa1hI5HOgrTSsI5In4P0huFdImU5uDQu
# data 6XUD9jluA7Q7PIc83cfaM7XgbVLrS+x7+6EFbxKZZuVxBW8Q+XlWHlWQSeSp7U6fDlXfaUgjupB2
# data /DbWm5WLiTymHbwGmqWVt2gke8EwLTHDiP2YaMD9INBr6PDEIerwRB/1TWZu1UKjPLG7iZLIjJTk
# data XSO2OULvoTnGci8YKMlNRlrmpn6BlI3f+o82xBKpHaSZhmgiNbc5bfNQ74D6cI9By2fcZCLLnD03
# data jO25O/Dsqf6REbhTetC4sjGCLIdUzrTubBTeZEKqIF0V5JsJkVO1CGxEYsjDRZKfgf/RqHh3BCpa
# data QqGyag+U9vdQ9DAYoXmnKPQm4NdAF4A2w1ot1lBoOvBPJiBkBaqUIuRZSqEfxyMUBvIwkFUlFIoB
# data +SaQCPJ8KXWmKwfKBJ0GcA/QdqCNQHlA7kBcoG/h+WWgL4DcNT/TYON0Z0tyodUeJTjm8WhbTcZt
# data SptUu4rw89ryq3HrQ/UlDJLP1D6LBeJPsVrS8DRib8FZ8nXovUU09EvVM/+Ab2xNzvpeSYTamRAY
# data ZZFsjbHQt8YmJLlnvMmoigQHd0v84ZwgUIdEvAwrrUx95LRI7a8JLv3WuptbGv3K/REQKZRFtkWg
# data oWRRj8dviU/0sFnTBCX4tLIBrPJvF2titB5dhUOO21Der0zve2hSlGXeFhwvlOXyloBPR2tGxURZ
# data OqEEV1l5javESw2pfTzUR23mNUgiUrupPTRHbUVviTReperoKMsPW900aq1EM7bUJ8bTEKTJ0E2M
# data y8ex3xYJ8401IxikW6ZLkl77f1vdisETEzOevbt8m7n2PJLxHvBsYTl99hxHnA7b/5zBX8OzFc4X
# data RlAz/dV7jcesIS54h7cNdjrt+hElt02nJ6MJCkuHyv1f+5a/awUa3Frc1jB6cQCnhwsz+LlWwUe/
# data wXqK4wvHGl5XI8dBjMBaOnMsQlLgx7c4HGaIg8dAV0m/LmsVwjygY0fdl2zfItk5/SXSu6/Amf60
# data HixD/fZIsOu4ntd1PQufBz0c+NyhjZey6WZBuk/0t01nJp98UVhyKHpfVNFdsN/7w2jhoe1RO+8u
# data 8l/agjgomHN3UfTSlmiOoksX5mxNTddG2CtVTPZS32aqJnurvTRDSimZtwbvlmtqbjMX2CcX2Sfq
# data aKfe0bW00oftF1+Nd6k6ytH1WiXP9luen5pn88kbBZ+qvECymuwocI7ZrQXOtiHLewVPZ9PmFjx/
# data v1MQCP78LIujTuoUrx6lkdKbEii1n2Y9e6eGPbuebSVle7S63z6pD89aQZXvkDKutqTo1hD+UotU
# data l/t0zm8p1+a8JKXfU7rYBkE+HzafS6WLLWI1fm/IrQ/PmZEFvRD5QvUm4zKSrxjKezqP7ofylhJ+
# data d4tYmxaPrVi6+g/jEqJVgXYxq31n9S3jIqJ9B7QLWe329OvGFKJ9E7SvsNpd6VeM84k2DbTzWG1R
# data +jnjy0Q7H7RJrFaT/rnxRaJNAG0iqz2SftCY8HT2B20cqz2Vvs9IE20EaJWs9lz6+8YYopVCi6II
# data HwQpZrMpdOlrjc8RrR9oZ7LamvQ3jTOI1h20kaz2WvoS41Si5YA2gtVeT59vDH86+5vF2jCsfZSZ
# data Hm+cRLStcJJM1U9kUxvSnzPuhTEyfwxCiyUIrQDaHIRQFeA1NYUmAkqBJEC7QU4AjAOigZ4HeRp+
# data DojTDAYcDti7n0LegE2A3REI6QFboMxLgPcBjwHeBNwD+BVgJNAK4A8DvgJYBKgALAAMBswF9AVc
# data Bti7j0L1zNyhzpa8b1bo6pk4IqnMOIa/VNUzkUPZKH10Ib3ffr8Hnwt+OVPPSIeuU+J4+7wHx9/3
# data ZwI1OMo56lEaHOM4wmWlouJeu6LFld1PTmDvXx72DC/C6c9CCc1D8PcLVJc71Wdf1VtVje+DP+gt
# data qq5nbrNPIALMKSBdJ9JUsxikq0SSm5vB2gtEkpqrQKogUpA5H6QyIvmz7Somkq8Zt2DlmQns3uq9
# data /2uM1jM5Y4GyKPV6pZ/mPTJW75tdurIp3N5FbHtfOoNH/2B2XtugrWeUQ5xeM5sUIM0i0h8m7MO1
# data BbhlAb1zwYoxQ3CcDErHJU1lfTnhzBjWktiC6X/WM0KS86opG1IjIl0yyUHq9HVK50xSqKPVF5f0
# data IJ3XVM88JE9OsLnqiPQpm0tPpGJTDuS65uvsywCYObq6cf2mCvAilOVnrGeqIC32Btv/bFllJHc+
# data W1YxkXJZC3azFrSmf9tYz2wjTzLZdBuJ9DqbLgene3RsdSWkyyZP5rKlpxEpgc01n0jRbK45bOk9
# data 6Qcgl5K1ut++uhv7vggsjoCnNdByue8/MfQi2zMFFTjOqrrlbDyls7p3IYe7L+l/E9asrHDEO2V3
# data Vl5W0UtkHiu/XvGEyL3s2/6vVIiK++2ruj01w4t26R7Hi4pxrYVh/fZk1ia6ooPVQYQ/wfLzFR4a
# data t9IYM4e/wOzGRxZFwT+77hjtP/yIfLbvt/z5oqh4k5LfdTmq3x7MljiyAq8zg/SiYn6X+8v99tHd
# data KVrn3616V/xG9tOmJ7gHhRUjNYvO+x8qS3ipK02C/+ZGWONDe5WWklXt6qPFW0oTYY0rxe/jq6OO
# data 1fhruFZf/st/uWsStddIW7Kpfnsba3vD6ZFsRAq2jNQMV18ZYNkD9rn+9FObfmXl66ddNf6HkOwr
# data ffuf55/O/s3eWpcu5aCdTZVEk8Jq5g8qaKp4uvtnNdmD8pvKn+75msXaE3gm7do26O2m40Q7A7RH
# data 2fnVP31p02dEKwftYTbt9UGvNn36dPcP2oOstnnQnKZSovUHbTFbQmB6VNMnROsJ2o/YtBGBU5ue
# data nql4oN3HalMDZU1FrLbHznSItXtYbX6guGk30baDdierrQgc0vQB0f4F2h1OywJdm7YTbR1ot7I2
# data TEp3NG4h2hsdKToV4b/vkOreI/xVSL2RLcMvrLlxPdF+CSnyCV8FKd5hU8wK+71xLdEeA20eq80M
# data u9G4Ot45bn5lfmxcRfo5AvrxCYP7rfXUUE217k0St9+yur9OvUHkala+eyqTyOdZufbUwLOkwnJZ
# data NRxiBeb/U4eaUI0lnoNyHvPR0UCEDgKNgvVlhxih74soFDIRoddB9xpQMtA8oJeAEoCEkGYcpNk+
# data CiEb8Lf3Umgs4CigYUA7QeYB9o1GqAtoHsjVkPYm8N8D1QAJQVcBeByoYQ+F1sHzXKC3gE6BPBzQ
# data G2gL8BMgzQtA+PcuvIHcQffLCFhTP6SQHGQFoBhIiPOOhDUX6A7Qud0U+gnwIGA14PuAFYA5gIcA
# data XwPcA6gE3AwYCpgD6AeYDsgBnAfYugvOWoC/AUYATgIKBioHeQQg/l2O94EX4LIBH8K5KgXwdgBC
# data PwF9Mhyhf88hsztnVmKN5tkNBMRCO54dJrH6UcVYPzy7z/6LA/fjD2ewNvCZ9ppDGrO58/KZYUas
# data 3zmglC1sKZVn7hn9D3mVFiQWxN/y84aVfSnssUui8YyiildHrVOOIbNKn/1Th1/1RjZq+uzFjmbd
# data esLvd1yE6HXyux2FuncI/74D73SdvMqBd7pOfr0DaYdPCcA31gZ8gp8+4OZi17/m0GRWynoJy+8p
# data w2hs97j2QvZcGciu0Y+1r5MR4t9+VYsk+NvoYeo+e5xjmEZAK3RjShPO+xXHw4oxGzQudNH5yVMk
# data 2lG0vCEIar6rF7J7mGsFF9m9/08FNxmx6iaTqnq1wXmrgOuQaMPoOLrH3twm1FHjfBooOKUjWbxB
# data yN65TzmJ827uDDtJ009zb25Asg49tl1MP+0JR3+R7t891tUfp/t3b7X1C2hGK9RMnIJk8/UX2XNI
# data WQEKnd3JOelXooD9ym8OuS6QxpyB/b41r4BvU2UJPx72MTUOjY9pGPPpt8YR7Emtx17UNqwoTue0
# data 8q9yp5V/lEufkzc4dXVEd7sc2zy2AdXklPU7vFPdUc8wOPMDCfwR+ggoHGgnUCHQVqBtQI6hCMHR
# data EZ3C/+ANWKhlSztteIEe9rHw43Ziw0ttQu0YjY8OpygrF2ok2pGaYXAint1ZUu7KrkZXVAeYijCp
# data GvfDxII/4/3YfCHkluAPWK3HqXHULOlH0jmGe+zq3WdPASnWUEekl0F63vAbkRJAmma4RaSY/sJq
# data A+Gf60+p/oXw0/ql1TcJH9bP6H4mvKz/uu5Hwo/tL9b9QPjR/dm67wg/vD9S9y1raZ/dh/0WslY1
# data fIqUjaUHqnFsux6ohBrnjuCfHu/rQ1rfKbdNlZOPxDvHmDpquOZijesUH62bhqub+FwlW0Pgvj67
# data sU/B7gt4+kD2rry+D+kkz+G9g5dBnYjPst6a9S1cruDeUbICuL/cZ2eghteeO5woKt6g5HYdfBmX
# data 1N43ly3p+c76SmdZjXCWfL6zrlJQgm8i8L0Ap4cKh1M75Qdxfqw16lEnR6zZPjfqEcPZMRe36rgK
# data hSLLEWjTPe0wtp0Hod/mTD6qdY6uor58WAWdffdSa9z/RHoB1JehH67BrUSy1/VDNeHPZgx8S7DA
# data INCJxvMk8xvIHfS4pyPpBfpOExqnakKhz3eqKlckbVYKrA3c4tj3OtdVCmwL3vAriYSxkAh98F5n
# data TmUgjSUlKy2vnEbjcaFrEmqGqe8aXTV1TYtJ/03vi9QtInw4+31eYKXXlFHGcey4mFQp1Dhnnn9G
# data ppic4oc/N9po1M2kReMFxeC7peC7QTOVVA8KmhTvVVwY7V2y2oqoihoqEAVyW6K4UY96qeS5Ag0V
# data LlDDXq8GSf4yBsB4GA01Pda7AYfX2XzDUE2Ltpqdg2pVo0jvboDevfroumoysfSPXvzXp/ivtPG9
# data CSXLhZpUj95XcSWrG4KJN/f14r+acZZ0RuU2oCTBvSBSziW2nPt6aix+/6rmNgULtwDhNb4DaByM
# data 5zf8EMoCSgdKBUoBehVoHpAnUBTQLKApQJOAemGusAPFD4Gz6XYKKYFOQzlLfBFauQ3WOdCngxwK
# data OMgHzrygxzYuNpQPsHDhvRPEwuXQinjDP60Mu8unKck/HpexHnf6lmMrnAcjivrGhKgEo1fJz/7e
# data JektHI6i6z9hi/yiHq1ajf8mmNwdQVTsIVHaa8bfJywS+dFo4i+GkfSi/4+8V2qpsQ1GSqwzDj0U
# data a1xMxwAtoi8YqbFao5gdEZ+pBIDvdd4/g0fpe52NZwI+xff/+OYQjzMfdU6ix6MLa5x3wAFVG5S+
# data 6m9j8T05ju5bZ3Du5+EMnh2XD/YFt+Axev1MVuL40lspuOW1pkvUTWjl0nhBKf7tnx57bku//T9X
# data bpm+pFdZRJwkiyNcTIfBCI5u8W1BbnQLxXVTS/w91MtaKHcUyLfWcT1oQenOaK7+FjPGc0d0kD5W
# data m/Svm9Ae+8ctc9j6zWZc/+YzsVB/XLweW5Cxjr2xxN/TC0plNILVWA4WvA0W8PakmD2Rv54KeccK
# data +5x7/tnC/a9li/YLYUfxWqxbaQ541e2eR6mweEu0qHRjCwcdqfmWke6hpnzLhLRzbYXJVJgwvMro
# data 9Fwc64vZnUsqZUnYY8GJaOxm5VF6gzKUFqkFXe7JbupxDfdMp/PhVJshVOP3XahJwuJ86KdFtJvt
# data t9yLNfdMZ/LRflEpbolXwiU823JyW4Qc/j23EmFxnz2jB+moqW62wkXUFDer0E2gOR39q4ETuui+
# data 864X/+WnBMYHHhN4fCghZvlAnd6wb4QYxr9h1AU48jeHYy7gS0BrVBSaD89vg2XYJlEpNQls4uKb
# data Ynw3LFSn0Pje8WLNbWydWgJ9ddB8IrGaXQvyWoTcwWBdCsynvj3ZsHLjPuFbKSGemY/aUA6nh49i
# data Ic9tE74HpqYKIwSa89E/GAQf9dvPXv4oEY2bQuNfplDj92ZYL7UbebZv8oRq/I1fDpw/p+p9ofWw
# data +zMVnsfzd955vPouOl8Yz96HgndxXK00eVfjO1Y39o7VQ+2moWQe7Jlz6L3bzOXJnqC/OtlL/cDk
# data Odknxl2PT+Q3u/l0JMz7Q9/Ad6reauzPwQYB2wZBMW7B4gAfDacHyXvsa0yCj3AL8N/6CyM2NgmL
# data P7dKqR57pEleLSqeDi2cbBJWexcLrGWgDTHV6X43KQNdY4bpP7f9ltNn/6S7CDSKQEXXRbmbptTf
# data Q5PRQlGD/aJgroh6tDpnSzSeha9akrcIbIWvUlOE0/5jdN6pz2bv1Hvt3/cIiyK1+J66D072zr2G
# data UI3bfOQMtDmXkgnU70J7L7M3ygI19hL0GnMx11OdeP457K18hfP81zxCU6VFsiQ93s9sMqBQhaUJ
# data f7MnxGsuB+8gxYOrJydg/65XahuQ5CfYPUayqZexqY+rquhm4whN3nmsS2V136mct9Atqqe30E2Q
# data KvDpabAZ7znuqEaRXdZBONt6wuqKV88f9TybKnlw6S3mBuTzq0mgfeghCeuVaxok+WWBvglSGsnc
# data axJpCb0ecqaanLfe38NqjsLwvqVd5Q7R4w45/mjAcS/3QojeTCETxPUV4D/xgLneDaGr7hD7wN8F
# data nRrkFnd8dinMF9NR+A3dbg/N0a587oh8t/O1CTFQV1mgFPp1jEkMK/SWbnTeuffqsSc0x4xS0Z/K
# data htVx6EAap8lsjqGFVkfkEEYoFgfz9cW0S8O3Cdje+0bcwg4DkvAZoRxbPkr/z3lhq25Yw6UBdbU3
# data 4xS+A1Lk/c8NzTyDBDxewJ5CNne+V4lHREg5kq3Un0zAUbxemRa4uOGfVp1/8rRVG3S4fzzZ80Ge
# data 1nlL0W2v60jRJtIHwXdXjDF0t7EUPGlnPzuNJfBpNXqyNTFn/ynzgycHEoqhlPVKJPOtiYF+OWwc
# data eBY/bghj5V3Pzm7d9mMdSPqZvpDt/W77wQ5vLb7ZKWbPUVsTcLr1yhHZaYEh5T32Fc34u6NkPczX
# data gfIG/E2HtxH3tUS7PgFL65W7jfnxuJw/OkzGlPxvghUWtQpZOtBp9l00H4YzqVZLWSl3RTCllwS3
# data Gfzy/Wkq3Nv5RrTUbvDBb0S7iaXdIDF6/3x/NvXhCU2GMG3iKB/GDXpxpV4UvEKPJG4MJV9Iu+Ff
# data AJGJgyFHMKMP1i5MwD2G49G3WUp7WKuEPfbfHQo80zlwT37L8lcdQs0u3QHmOozj6fh7pXQ8lrvt
# data WzrwuKQk12CEO0cr+EEMY5uLbH/kCNXCEkiXy45/2Mm9/WSEJrGaZ6vKO9C2ZJcf7anutf/t8NQI
# data ddOhh6bH8dQzYY3MVwpLYJ1L+bCNs6vb3t8OM2C4m1r09Pu3cBHs5lwvQWvEVHg6vc04nC6EHaZM
# data i7/V67bPgf65acAzryfMvL3282z5Y6D8MXE3TdTWpzWgj7rt+na98em3c3h+9zykN13yORntVbIr
# data qqZrxRk8c3bb77Yva0Q1a2GsrQCaBhQG480I426JK0I7POG8Bnwl0EmgZJCfiBD6Bp5NxP+aHNBn
# data IK8DWSOEfJD3EBAHdF+4O9+bQePP2AonnnkU8KKHbeuyE7b8NTdN/MB6JmII/oUj+ZR1Sl7RBuX4
# data NKG6257ZfjE6kPatgTXOO6lTBXPoNoZbJNSOzR6r4xZ32/PbKfGRhhO2vDVcDexKJovpayY05YRt
# data TZ5AjXcpgpLP06Lw37fZ3s0bndZjv9KP/54z9w63tDZ1Q/BK9q2wHvu5fvwrTDAXqW+bKHVi7FL8
# data F20qP4Yr3yRL1Z+w5byL36c6YVuVMz0N95HzDT2YXZ7ASRHWpB77Pig3MZau9WPfP442uMNpAZfd
# data bee0F+lO2N5ZjdN3d+O0G/qd76ZNIm/sygzOv3yrZ2b5gkeyeOxYa2rDd9Nb6Eh2vDe0UTSeYyYb
# data 4rT1TICvU3u7De/SRxbwAo9D+6ggpBbT+FvlPvti2NdehzVRUJrMCGfNY3ghR7vODxoUo7C4FTCJ
# data wlIm7lZKvnI4jPA/2rEfb7e5i2GmmOgBvYK/F47UWuOddRxh62hRYctHsa1UWR5i34gXwfitVx23
# data 5b3r9KJX/+/su9jutb8738SWL5a56CMhH6f/d0ao0sd63oLUa38l7yWuqwxm383b3Lmmkgo/nZZj
# data HA5z7WJZq36DDJ8poE3r77K/ATXbCz0+rroZf9yWk4NtSmlD1dDOdRDJfpG0sMcNzp6PnkBaubCH
# data y0Ap4sFa/FtPSI6t/pa8H3+V+Psy6+9yYyT+PUduNe7/vuO2tDyR+kv2bwLBxvwNSjd1HfvGHB//
# data pTp+Xw5iwd0Az3Kdv7xkYH95adOEm+wvL/1kFGlwjBy3LckZDr3e2iYqUQTh25McBkn/1uNZZXNf
# data HbRvUez9WuffD9YZ3EpgfBfjv0Pvtre3zjWLXGVQw7sb7jHIe/aEsfdxX+K3ABW0h1rUQ4X12Tc/
# data gWdiD42oh/PEhxHJJVpY/12pyT+DFrf1RdLWU6StJ8A6A300rZh9v/UnsGfyEzPL99onPllFOOmT
# data c00+MZs7XznrddDrdIh2bbwzBo+1Funy4rksX9yapn0TIifnWeR804Yj58tWD/GfTa6aEza0nlIH
# data 0nzNXBqpeaUumj77V708Ol+Hxx5eX0QPlrJz1qNWFe2n5bLfW3yiQmNwKQdaUciNGiSmxNVNCrrb
# data HtBWQGc1lNAZDQk0/u2rbvueVgEjUmwMxLwfPEVSmOVhx7oxEKf3hijN1H/AIAUvh1c6Mx/vR2bQ
# data Mfn7YA+SitO5FbO7m3g9ryQO0ke2XtS5aPC6/DysSLiE0NYcHV+Dz4pJ+hR6hJavweu20jCNXbHE
# data rWnncRvfXQ1z9fkEOoaeS4tgjn8RWogmHtLjvbOzhk/0KOQjgytr1bVWfP79WF/WIhThVdxVL7I6
# data wvHY8Qgu0rsG79Gft9Vs/vAOmji7c0PlW/m4FCRrMKwxPjDxNBfpYzAnpFX1KMuMLiUVRn7JJeMJ
# data W9q7eFfXqPcBX1YYmwQIXdxBob9g3n3ogtAPfISGCJxnhn6Yg7WgGwlUAfo0HkJ/wZxcD3QeaD6k
# data 64AjxyqgVzns3Bylot3pY1XDaOEZvBqe6/E9n4a67WNag9jf+ey232gJgnMfflbQt4KWg+bLFude
# data alwf/izpwX+9DufFvumsdkTfGPxubgElvmfEv5eMfysZ/6ukz+GfLwRyI+hNcBzBKQS5BF0I+hL0
# data JOhBcCzBwQSlBDkE/QiKCLoSfPo/k+bLv1U7Hl5UPby0++HFYw8vftCo0Ty8dKBx+5mHF7c2bj/9
# data UHeo8cMCY8lXqOngYWQ8XYaMlTtQ9po1OXkzJk1C6e9mvZ21BP9jt2h53pL0zDwn4M8Vy9/JQrnp
# data 74K4JDN9TToCXL5y2SqEHzi53FWr3l6yPNOpwQJalr4iLwutXLtiBQoKQkuXr8lNX5OFcQnL4HKW
# data 5OF/P3dt7gqoIW8Nwv9c7hKQ0NL0jLfW5rAslLICi6yQvjZz+aolb2eBBRmr3snKRSvW5S7PyEO5
# data WW8vz0dj8yaNzRubhzLXTUxPz5iIlmcuwf+o8NgVKzLRmuVrVmRB/jXZq3JR5lqwYPmqlShnRfo6
# data tuDlWXkT316btzwDhb6dEw4WLSfugBZlZuVloIzcLDB6CftPIK9cnvHWynRg1sLTd5ZnZq161qol
# data rIUob+3SJRnpuZnOZmWsehv/k77pK/C/sbwSsQ9Yn6WvWZOekZ31VHJW+A/LZpZD+jVZb6zKXYfS
# data c9dgTd6qlW8gY+k2lLcGa9nPiZAINW6raTqzG4Px9HHo3+PNVUdR42Vd4wEtenj5QuPxvajpo5LG
# data MydQU+HeJs059PBSReMHnyNT9bamI9tBhzLfRM2Fn+JHjZ+U47KMB74wHT6PmnUnmmtOgYPFT/9D
# data zVeq4clDXREyXqokXOPOk8aDEFXnjjVXnkGNV7TNn7+PjNV7G7dfbFYV4PKa9u1oqi5FjXuPmY7u
# data Qc27tE0f70DNlRewicoEZCz8ovHoaTD2WNO2w6jpXHXTtkLUqKtpPHgJ7IKajuBCmq+caL5yBVqm
# data Ag411xQ17ixHjQXHmy+dRs3/2dd05jhqqjjSWHMaG9l06CtoxUG28k+Omw6fxIBrBZaFT640fvgJ
# data WFSFbcZOqzz0t2onaqxUN5erUGPVXuPuUw+vnGw8vgM17qhs3Hug+ew5ZNSehyeNBwsRSMZqcOrJ
# data xjNFrMCWQDqh6aPtDy/tAncXsYUf+qzxgw+R8finOEXz8ZqmixcRO0yhMXveb9wL5X6+r6nkLGoq
# data KDJ9VQL+LDd+cBI8WNx0sAI91JU1ba1ETVX7TJ9cQE17jphKTqLG9/djePjVCVCAJz9prvwQQYG4
# data lxuLPmze9wl0qvGDQtKvmHt48Zxx6+fEGmJh49ndTR9dwE+dbQTFIfzffy7g/mi+cMiohvIKNQ+v
# data HITIa9xzuPFoFXTwR9DxjWePQeripo91b79DGLYcloPnTZcgMPYcZnWQDzq66ZOypg8Po2Ur0mFc
# data ZeIHptPFkLL5QjnJhuakyKcuiVqgjE9aMi/qpcQl8+dFxcSykS/OSF+ZuRwmj6y858ZmimFs5aTn
# data 4n+gGkt5WSuyMtbAgFqaA09h3LuiZVlZmf+T5/+Ramxo2JTpeQCR8jxWAJCIPFydhiTPT5q3cMm8
# data pFeTUeaqteuWr8Tzy4yxeSKcWdS082MwXoTFPNEymO5EcueDsXmu///S44RsRS8uSI6PWTIvdm7S
# data vPnQ8PmxSJKTm7UsKzc3K3PiP9bif399bd6SjFWZWShqwfy4JbEpc+PnxSpdEcyJy5etWwKTSsZb
# data 6JXYefH0wiUxcbExia5ImbRgYfxLS6LmzF8yP37+nNhk9OKq9ctXrEifNCVULpa+unxl5qp388Qv
# data zReHyUPlM8WgmBoxU5w/NWKCOConZ0XWq1lLE5evmTQlfFpo+FSxNDFu/otzQsQrlr+VJX4Bqls1
# data QRyTnbvq7axJYeFhoXL8f3Fy+rL03OUkC8rMXp+P1ualv5E1A08iecvfWLlxLf5X4HFDNkI35mVN
# data zMtKz83IJkImTPTLV2xkWzMR5mVxaGioK3omIlwCmgh5sjIB1uTBx1pYGd7KzAnLjngtMW/B/2Hv
# data TcCavLa/0f1mgICoVK2lam0Y1ChoI6DicBQhvgrYYqsdjrUVBBQUgQIqoq1xxhnBAcQqTnUWULTg
# data hEdta8+xPUTtvzhV2xqSEMDglNQBvt96EzTm+P/u/e7z3Pvc5/vY9Ze19jystddeeyfnEBKkfOfd
# data yTNnBfT/JGzKB/79fD9+f3jiiIQB742elPzF38dFjpmROZ2fGp6UOjtj4KiPRqqix6aHxrFusX7M
# data XxkYNHdgf+Vc/379Auf2DQjqDw7RvgED/ecq8R+WJ8CfqdDXlHj/8dPT3rf19RH11feDwH69P/6Q
# data +sp4b/Ss5r4irH0NGDhq0sgYa1/P58/s58/s5287DWwRVOg9OTUuDWVSZyTFwfBjPaxHH/tTvYKd
# data 3c/OngC3EoCtOXxUv28LmdA7ZZsFu3RiR/XXJfq9JWR8ySgRQQkYRYoRQcywNddmIikRMSFRsJRC
# data woa9xFHDMJtETmUJG3t9vm7PCjYtfSZt6upjWXR2GPJX6YsXMu2qpQJZk2dQb4VlKwSx2ps1Nq56
# data 8fbqdadxuk6JT49JTo1jaYnJsyDZgFjd6iLdifUsqJmxEmr8zqnVILoFh5hh6SprBGZv2Z0TG4S2
# data 123Xrs0WbN7xlfqF24S0NTt02YKlq165FIcjLPxO7eIVhqUr8Y9VryvXndwgkG/3MMPBdeBYdIKu
# data 4gTNLzqh+uQ6K0MNRCdos7Ng25k19c7JTTauejMm+u02RIhoC7YQ0VeUMus5SQXJMO5ZQAWtafrl
# data C2xpuiI1PIakmLjUdKYrKK1esYoZdh0UyI4iIrDkWHYi+qXHWXXZYuF8L1t65/hxjIci2sV7cGK+
# data HNm52xa/U7aqek0ODnYbZyg4wWYkpSTOmDIFix0dkzwjLR1+kP7bIhq/fttG7c5SIobCg4JzF48C
# data cQInt7LV+ZuEqedvounov92jLcfxlLcLCbbJ6VYXYwjN81tzWluIAllrq/OKcCxXL8Pxs3Ov/mg2
# data nSw7igUR7ijWrdtK45tfxLS7TtmSdSdO6pcdp9OxWr2BGQ6ctJ1euvlHtScXsOqFy6sXYCALDug2
# data rMWQ1frFu6Bfx6q/VlNh3frNqHqsOhviyM6u3n0KDka+oWA9zlDoPvQ7r1Q4WDdtNJxYC6dorXbl
# data Bpyo26jpvjjtqzcew5KpbZz/85SdNg7rayhYQkR/ei3rq1TeKdvH+gmfAcKnv/AJeVAxfcWW6hz4
# data BKtX6NWL9at26NVwNnJWasuP6A6fxqakBcKC3CnboFsPl6dgxZ0T0Kayb/Slu8nz0R1CiaMr9EWL
# data sHgl1fOxhllLaCmri0urj+YIrtKuk9XbvxGGvGohLgfE7MQSbN6jnX8M7oxh/lL9oWIsaoVh6eo7
# data J/L1NDi4O6tXkCsDFw3eBLZQNhHyUg5uhCuHvrciW797EZyd44LJ+Hq1Lh8OzK6l2vITwpY5gh1a
# data WFq9DZut6AS8CPhzhboT2PTlpdrFKLlqPrYj5KtfgPVdvgA2B35XkXYVuSYHdbtXkPLQfqheuFi7
# data Hg7kzpP6w3BrDy3D0mGa3+qW5bPq0o2C4qxYWr1+O839Dpw/bcFp3boTd8rh4G7cC2MEWRTpc/Jt
# data zozNlyOiXbxOiC1Zbk0stZL9AlmxkelWHKI1qN5xqHoLxbJ1K8qYYXMZ1ob8MqyGfncOcbqKk4Kj
# data tmytkH56je7URt3xfShx/M4J9Z3yLPLoyBfDrQscRrJUewjld+7T7T3OtJuLddnYMkv36RYdgzi/
# data rS5dQQt/58QOct6woRnd31YtFHbU5q8pXbdpqbaM5rJEu6QA6lmmX4tL3iEsQZ52J1zUxUd0p8k3
# data LjTsgFUvKK/OhcU4ulO7Yz7Tr1qmzyrXwtoeguLtPa7dulp/aBv2y1YajO70aiwEZog29ldn5ZDo
# data teQn5p8y7NsDpcSodxs2lmOvag/th2nKw0gh9iPaPbgu5O7TZqNK9mrd6Qqm3f+Ndg+Eevi0dhXW
# data dGeZLusY2QeIECUXwfMUpHkaVghefuFJWmTt4gN3yk5AVZbrSiHQ3MO6bOylxWXY4uRW23Y6OOyh
# data 5m0vuNrNHqzgr7/kcDdHNi+D/RC0QuD0RSfIq7bmkuWyDqm5tDDM5ohAyHaS5sEbX4eqS23J2POC
# data vbCWKVlh88wdqworWl6BzU53LesQmsvA+uGupVtxoPmKJthn4ayhY4TuLAdXaletp3uTruiQcGcr
# data O2HYnkccbLdQe9lSWOhmrvi0wC0ot1Wm6wAuaLQ7KIYLoWHpWqE2GoYPD4deaPXUZuHisGq9kLeh
# data WLhICm4+bA4z5GzHoSm0vEu4HtKBiLMTtt2Qt5XGKiwLmsxeRVcfmoD+2HKasL5kv0CKFhHR7f5G
# data j71XnbeEWtEvLzGczKWLJ66Mwk1Uvaz60FFh7iBWh0O4hmaVVK84Wb1sFcSlP7odW2Uf9icOVjqb
# data rCZSdwD6o9YdXCbc/TZs1haX4OBg+pWLyFwVrMDywkHApWXNMVgF3bpiVl2yVQ8bYciH2f5WuBXi
# data kgUhV5/cT/5C9YFt2sULcSBOIT+I7mjTUpJT2FT6wPWvunSXbvUibVkWm50cnZY8KYFNwn1mWkpC
# data 0jQ2Ca5owgwy09oKeAIV+4Vr8rrN+s2baejUgXbtcrKaMNyYG7bIGrKC1WV7qzdtoFsrXV7vlK2A
# data TdSvxMly8Btc/pCQW31kD9MtXahftIDuTOCYbuFBnHQY92Fd1hIofp4gOcwCF2h92V5oAtkXw15s
# data 38Wb6dKNjYazHeOYr9+2knTWtsDCLXRJgRA7vl2/zKoikOyuDZSF4wjHk/VQak7KK9SWlKAwVnmZ
# data fvUyiJMOa8xEuAuvWgYFwvm7U7u0GCcAXaB1qzdUb84Cp68g5VmpXVwMm20oWExeonbnIe2qXN3q
# data AtgytWHhaghhbfVmaMPyEm3FRhzPR7SLId2DO/QLTxmWrmGGr3NwUDCccdUL4TLsWoe7P50ZguYv
# data zwEH5/YbItoFB6qP7GPV35ZQbGp0ZibT534tuKNlCw2H51dvKIL0ZsSl4QTeoF2/Tbt6MUvtPolN
# data Sk5Li2b67D1wEKlMXOx0ps07oc3FjXXXMX3WSpYancLiE1LioRNTohNIGHR8GLadohcYHIR6Nczu
# data stNIZ4a9B6rVX2vXFdFxpCNvZjXO9F04CqCxu2F9oQUbyOuOS5qSmAD/Pj16dmJyKouOxXWVTSWv
# data LAkjkKfFx8WlRiexSXD/k+XTcVGAu5gYS09ZLDoxOkk+KzpxWlwqmxWXlp6YMJlctaRpCUlyXCmm
# data sekJMfHRcYnyqVBV3KbpwIUkSS2wC2ln0rG/YzGDO3DndCEcpCOQDzPkwnnAGbkGuwxn3sFl1rNN
# data m10gnP6rl2mzNsE0l2mP7hUcj7yD1Ysq6NS5c/IYPVTo9m2EmYcjfBDqJjxKCS46ShylrYcdqDuc
# data gxHQJYXUiw7iQyu0Sw7AMaF1MxTCEVXP1604CftZWl0IMRcVkHeYl0s2RHd4FzOUV2gXZ+HAZqnJ
# data uPpOipudnBTLdPu+ERa8dJ12/i5y6fQl5XSu4SwVxvvtKliBfdoj8II2Ftw5UUxuNGnX1zk4cas3
# data LtYe30jGUL9jJ2n0nYpt2Mjagu2wUwuhbDg8tTgncUSTUu/cC/9jCzTyTlk5KT/mgtGugOrYnsBY
# data tVpdvXE3C1LimGQDhc/qsiLy5cmSVSwhB0k44tcd1Z4qIaLfvYTMYnJaOr3pCHZDuMkJKl5WRGbF
# data 8E0+OFpD7a71+orFdPTDXmjXrBBcgtPfaletZvrig9qcNYbjWwV/cw3O60PltIkhJVSsXrxbu6eU
# data RInBalfsBLeHnI4DixlOZsxct2uX0GzBKTiq2HCL9cuO6JcfEQSXf1p78rjtgCDt0R0UHK3qNdlC
# data ws7dNk53oEBYQ+EiRo9P9FKIjSmQJbtoC+P2J7zWrTmoPb1Rt3YLLMRibBT9Iazsof3a0tWGfTgp
# data spdUb92FedFRpNudB6WCScsRrN7iHNp22qJj+Cd4BwdgNI8fFqzRwtWCQ1h+kiZNA8zbin+C+75m
# data H5RLnw9prC82YEOQ57dinT77a+2qzTZvEWl3yjfgH9Pn70cLgnO17DTJFwutO4wd8K12ZSHTr92v
# data Xw7nZyEpG/RYf/Abw3qhP+wLbRk5vxuql+8SRou0pesFVxujKSow7C0lqwSnCdcZWjicbXSU0uA3
# data b9Qtg8KvNpxYZChfYCiDWc0+AFusLyrVF2/HvzunsFlXbtCuVVfTpQUWswCe9CqyyIalS/V5a/Vr
# data cD6vWlZ9ZJfhCLZ32XLoiDCK+bu0x78VuIMbq4tWCZp1ZBdmQJMgkptF9g5j1H97RF+QL7jcxevI
# data sclaol2zVphH/inyqA2Lc7TZuJ3s3Ez7hm4CasRO78N1nbzI6tITdOXUZpeQ41G9vpQSsId0hzZq
# data 8/fYLuu2d1zhtXfTopd8qWpcIeF10olG98XlJdVfV5DjiWPf8M0G4gSytBCEpoF9aeNw42jmlq1C
# data hPabYdtpmKY9+lXZVH/hHqbfvQPLSVcJcDhA4RLRk4SN0x3CLWo9GadlWeQn2OLWCL2qQ16HjuH2
# data uxXLRH4R3cwmTZlOThn5MrjPwLmBjdunXYNBLqObr/AsW7QeorS9gVafOiQ8USzbhxskcYIHvVrI
# data 3b6IXAZ4WbhY0jz7CZ8Bwqe/8NlX+NTPF14ocL20OpO5dPMOUGJahpytrI/1PXJmcmyfmOTpzVF6
# data T0yIsaZMmp0eFxOb1CcmifVJS0pLi51mTc+cKqQ2F5lCL37WaApVT7Hy0dPjps8UWJwsOMyE6cBs
# data FB0UXlzyDxnUm+CzC8mbV+j3bbFL3ltinfJOW+nnj1bW5KO20s9fsITlE75BsHG2etYXLaFh4aXf
# data xjWPQXjhEpZU+ALAxtlyrQ9fNs5WjnFtlH39AwL79R8QNHB4SKhqBP//u+/+FuU3zeNsvMQ2HoqP
# data fO9DIU1sa6s5Pxb4qlPjP3lVJJvjRd/5eQ3yio2b5OXnlZxmZROikxCj77kQj0mFK9Q7PTk5Ef5D
# data QlLvSdFpccidGZealpCchAIDBiBKT5cJUJ/0GalUKXp6bP9Ary9ZS2gJLaEltISW0BJaQktoCS2h
# data JbSEltASWkJLaAktoSW0hJbQElpCS2gJLaEltISW0BJaQktoCS2hJbSEltASWkJLaAktoSW0hJbQ
# data ElpCS2gJLaEltISW0BJaQktoCS2hJbSEltASWkJLaAktoSW0hJbQElpCS2gJLaEltISW0BJaQkto
# data CS2hJbSE/8fBM5Cx3wMYu7iRsetAHfAXIM1jzB14G/AF9s5jbPwqxsIXMCZeytgFIBpxN9B40GRg
# data JjAhizFvNWNfgv8WdRaBrgbygK3AXqAe6UdAjwOnwf8D9ALwb+C/gO+QdhP0DmAE7gF/AZXz0fdq
# data xloDHYDOgBfQE1Cuts7nHvret5ixQ0AJUAqUAf0xh2AgHPgYiM579XokIT0DWAysyfvv120z8r4B
# data ivP+5+t7HPnngZ//L8pVIf8PoBZ49D8pG4L1jQS8sO5+QH9gIpAARAAfAv8GrgJpwJ9Aqyxr3ZUb
# data GMsFvgZ2A4eAMuAscBG4DFwDdECvJUiDHOrBPwGk0InXAS/Ab6NVRgGgiZDJoI3W9r9DPxeBtUAe
# data cBkwopwYMkkFCpehX6An2lMCd5H/CHgGXAMGIG0o8Dv4EaCjAT34j0A/A6YASYAabf2KfvsBC1ZC
# data XkibDz4f/IIN1rGQvm5fB/mA7gU9uxz8OqtOfgt6GihdbtXP78BfBETQ7Ydo5zL4m0AN8ABoBNqs
# data Z8wD8AL8gP5AKPAu8DEQDUwDZgALgPXAHuAwUAH8CFwGbgI6oAF4Akgx3rbA27Zxd8Tc5IAP+vQF
# data /IEhAA+8C/RC3jjQMIzzU9BJQAKQAmQCi4DVQN46a3t9Uf4k9H9VLmMbgS1AaQ5ju0CLgHLgHPAT
# data cAX4DdAD94CngBPacQc62doLQntfID0j98W+3mvb2+2wfguQXoe9uCTXpq+gI1AnLNe6v8eAfgRM
# data AGKAqbZyo1GmKMe6p2l8J4CzwI9AJfAr8BuwCtACtUAT8APKu6CN9oAc6AUEAoOb20UZHhgLjAei
# data gXhgBjAPWGJrcx2whdYlx1pvLMZzay1jN4BqoA54ADwBRCjjArgDbwE9gD5AEDDMVn886SjWfRLK
# data JwApQAYwD1gMrAQ2AtuB/cC3wBng4lpr/WjUbwP+daALIAd6AL6APzAQCAZGAu8Dn9jqPYR+b1yD
# data uQC71lj339N5VptL+3AtcATprrby0xCvzGbsF+AGUA3UAo+AxwCzlaP9exDxUuBEtnUvnwX9Mdua
# data Pxv5avBLgdXAVPSRB7oV+MZWhvbtAPBDgQjgEyAOSAVm28osR5mbqHuHxg7cA/4CnJD/JuAN9LaV
# data pbnkAf9A/gXg37Y5H7HNm9biv9ZY9e7OfGudrSj/Dc0FyF7z8lodWGNdq9G2NTq+xlqnFPGB4IOB
# data E+DPAiPBvwd8CEwAYtZY14Dm/QWQASwAltnaqESeFvpQvdq6Px4AjcCvSH+MdBHKuQBtgPaAHFAA
# data /kB/Wxsy2OTZqKNFnYWguUAhUAycWm3dCz8DVcAt23l4GfO5BvwODEDaUGAEMBoYC4wHYoFpQKqt
# data DtnUlSut9vVXm10l+/oN6BHgDPBP4FfAF+m/g9YDTwAZ2QHgbaAn0B8IBd5dZZOZ7WzYDuwFioFv
# data gdNZL86Py7bzgM4Bsv/254QEeucGdAS6AgrgHaA/8DcgFAgDIoGPlll9huYziM6sz5A2FZgFLAJW
# data ADlA/rIX5xOFA5hLn/nWeT9C3ZD5VptL5wmdJfXgO8x/cWYItg50zkprXQpUbzr4dLs0avND8BOB
# data ycDdZS/yqP2R4N+zlae++9jaHgPaEWlvAT607oA/MBAItmv/Y5S7vQJnDNAAWIAmwMWW/znyNyP+
# data DXAQKAVOAGeBH4H/WmEtF4dyyeBnAl8CS4HVwPoVL/qisz8Q8aHACGA0MBYYD0QD8ba20lBOBr4d
# data 0AXwBnrZ8jKR9yPWsxL4FfgN0AK1wH3gT5w7j0E5u35pXfYtt8bpDD+x3CoTClnImw1eDSwFVgPr
# data gc3AjuUv2liDciGIhwFjgM+AWGAakGpXbgPKfQ3sBLojvTcQCAy2K/MIMnwG7EeZw4AEeW0AD+Bt
# data u3LlyDuEckeBCuDfwC2g1k4HXuXf/Q1Q2fl3zf4e+XdzgAXAMiAb2AhsAb4DdgGHgQo7n5D8wTrg
# data EfAMkGRZ/cPXATnQA+gD9AOGAGHkfwExQBqgBpbb/Eny3b2XWPcV+YrkM/YFgoBhAA+8C4wDPgfi
# data gWSyYYAaWAbkAJuBb4Bi4DhwHvgZqAJuAbXAfeAxwGHMrkB74M2l/+t+7X/nzzb7soJugN8AbAa2
# data A3uAQ8DRjVZ70mxzTm603nPIzjTbpXMbX/a7zgE/LX7hD/y2+MVZULvYav/vL7aeAdwSq41vt8Rq
# data 47sssbY1FG2OAEYDY4HPgCnAF8AcYLFtXBTob4f8i7PSX/DhBnrD2/r3Sty+xJqB+pg41plZ/55I
# data J0CBeBdb/GFjU3Ip6kmpntT6908ucta/W+Irsv7dFPobJa/b7iP090keNHLC3yg5w1n/TsprwBtA
# data Fy8rf1Fm/fsoY9B5ezrHgK42+qSpKRnVZI2gK5HQBEptmUBliD8G9Rb/37/PPnjGPef13v97478L
# data 27q/4CWQzMjQ0EFyhUr4yzDyvv59Avsoe/fraePYcH9yN+OiJyUwjv56jXRA7+HMydV5uIxzEblK
# data 2knacx2417k3xB7cm1wnURfOi2N90uLT0lPToyexPknJ6XF9piTN6DNpRkJibO+EWNYnISk9LjWF
# data Canx0WnxrE/s7KS02dOtND3VmmP7EzQvRSYiLzUukcpZmZTEdGovAZ/pcRn4nIwIspJjo9OjWZ/h
# data H7zbJy4jITaD9YmLnzg5NXp6nG1Ew0PCeqdHT7HFUqJjpkVPibM2NTE6NTV6trWpZp6aEzpMTRZG
# data GT09IQYjS063ZrE+k9LSGP15pOlxSenWfqPT01MTJs1Ij0v7X3lvof3jzKx/0yeds8KH2cvLGrra
# data 9jKVy+OseNOuXLOWk6gf2fYM7VuCh107EhuUtr5Ftv1McJdY97mYvfjbQ0Hsxd8cov1P8BX9Z7/B
# data 7MVepX1KWGDXr8iGd4FGWzna3wSqK7XlN5efwKx/I0lksxcEshf28yB7EWcrF2KzLwSyOxKbzWku
# data l2Qbq5PN/hHcXrHOCXblmvdVqejlcoR0u3KF3a1I/OhFOZmNZtqVI3tLkL2iX7WdfDt8aUV2l/8s
# data l2Utl0JruzPfCmrPzaFcrl17B/KtkLyi36/t9K843wr5K8rttytXmW9F+ivKlTPr38QS284VH9N/
# data 9kv4DmhrK0fnjeK/KaexzYPK+aGcH8pdaP2f/f5mW2OxzeY/eGatKHXQF51de3ROPWjE2nH/2W+t
# data XTnrrLlXyu2erV2xQEUAJ+wbx3JmW3vK5/rBCXvafh9xNgZtpbDn+5ljAa/Y5y/GZg1/p365/yxn
# data H6bPSEuI6Z0SM/3/xfdjJcIApVKgSkfqrwzsF/A8zZY+oJ+/P5Mr/7943J6Rlh6dKpf/n/q2P2/E
# data aJ7jXmiGmCkEPdHgwAmkfS0RDKc0EBbAFXlvwQskWyMrgb42w6bvzfuE9lygHYI5K5rzxXbnVfOZ
# data 9aYtj3uFnu4psUJq02LKv/iUwAkoRIfnR8mEfimfduadpwROgAedd5x1XM9tNffy2epjl0foUPIC
# data 9Ky5zi7vfW167KvW0sl2Pn6AfPvxBWLChOb5Ce3b1oH+ht/Xa9v57ylX6SX3Fs4vKNgz7oPLvVq9
# data k5gw6R34SokJSTMyekenTo+f3CctuU9Asz/9lc0CUZ/LmLwvU4VkURq5+AupUFGgPmTEL7Un/syZ
# data e/rax52vfvFJl5njhqz7+92Ns1819iFvNMvf1e50prgHK7Q768hHL5C8HD8vfTm+QPxy/CuH/I/s
# data 4jiaWbJDez87vYjTxjQ65P/hELfXl3a2s8Y+3s9hPN9yL8ffdmgv0WG8PRzaG+4Qz3VoL9yhv7YO
# data 8XSH9jc6xIc7xMc4jO8zh/YuOuRPcRjfPYfyTx3kuduhvsYh/w+H8cx0aF/pkB/nEH/k0H65Q3yZ
# data Q3s7HOIeDuNROLR/2qG9Eof6pQ7zP+RQvr1De70d8kc5xN90aM/Lof5Zx/E6xM85tCdxqL/FIT7X
# data Qb8WO+S/6RD/0WH+wxzl6ZDPObTflnt5/01xyI911EeHeIJDXOz0cvySw3ivOZRf6hCPdCjf1WE8
# data IXbl6S3hkoN83BzaW+2wHkaHeJBD+6Mc4vscxnPPIb7dob91jv07xOc6jPeIo710KH/ZIT7RYXyd
# data HO2ZQ77CIb+f43o7rMdRh/hCh/ZaOdoHh/a+cohPdZjvFoe41KF8nuP6O8RPOsTjHcZb43CeNDq0
# data /6ND/asO8XYO5T0dxjvEId/sUD/foXw7h/G5OuSLHOKuDuWrHPJnO+TPxnyzR1jPcXd4Vh8jnigW
# data 2eIebKVDfoZD/HPEU56Xf5NNdYgvcijP0pJiJ+IKMTE2NTnleSRt1sSU6NTo6WkTp0cnJibHCBkx
# data 6YkT4xLjpk+cGZ04I25iWlz6xITYV1ShDHLM0yemx6fGpcUnJ74oNSs1IT0u4Xl0Copaa72qB7u+
# data qXBMYnJa3KvKTU6Nc0hPiBVGQX8j+VUVqFt6xJoSl2o3/+iEJDZx4pTpyUm24U98xeRiZqSm0hNR
# data c05qXEzyTLtmXpR8aVTJKXFJ/zHEV60tkp9XfKm9l4ulxkW/WNTnjVMkJTUOFV69HsLD3eToGLvm
# data /1MA1mWOjo5RYWqxcakT+YTERPu4lfLCY5xdciSNwi4+Mi59bDrGOT0saXKyfUaoYwehyUmTE6Z8
# data ED2LpZDGRMdOpLe3icKzYHPK9BnpcRkTZyRhwaY9T5yaDJE1R2LwmR73chOYHkQZMy0tITMOso1L
# data TU1KnogmotPpZTJFWMWY5KSkuBhINC4pliVFJyWnJcbFpbBZ0QnpKdDv580nY33SEqYkRSe+3Eds
# data XFp6avJsh5G+NM60uMTJLzdErTNhM7xc78XEoVgz7RpIT4uJj4sVRPWKGshPSU1OT45JTmSTY5LS
# data E19R5tXjFPpKw2Dj0llcBvWJUkkx01NYSkJKHMOCJyRNi05nk5NTp2FMUwTlTExISydhT0pOReX0
# data WEiBnouToScT4zLQ4PS46THxqQz7jJZwGinQZGFFrMWEDMrBVoIWRVMjqYlxJBFoINXGhCiNHpMn
# data JUAu1CDGhHo01uSUdBY7I8WfpVCXQpvTJqYKhVJmYwGshoKSZ6BjJFt3yIvK0TExcSnpgWzG9Oi0
# data adRqXNJMml1MMjpJSKZBTJw4OQO6g5kLWkJlZmDEEycmoJGBAyfOnJwWE500mcXQvMiipCdMFzql
# data iU+cGJMRPXFyApSFNI+6jxZWZTqMBZtM3aelWadN05o4ETfGGJvVmU52aDJUNTmVCXJNSIaezMb+
# data BJuUPhmlhdf8iTMSYxNmTk+OfZGQgITnMcfchFeVdiwA0U6KTkuekRRLN1Z/ik6OndYbm/V53KY/
# data FFdSXMjpT9yUGMyBYn2hBsKz+sSJk9LSrPOy52FZrTFsOYG3UdqBI0NDJwb06cdGjg4LCZ3o36ev
# data 8jk74EXiC9bf/zkbyCaGjXsXig5JkoamjnsXtiYpblz0pMQ4a94rc5rvzGLh2xSx8B8HSIX3CpEt
# data jRPSmmNOAi9+ni9CXY45g5PZynK2Ws0tim3luOdx8fOSnF05Cf57MQaRrU9re5LnLUmel3jRD/c8
# data V/RSyy/G3jxea4siuzKc7W2GPsOcrG8h5G992H12K3r1WOvU/A4pZcNs+VFA9toNTvSClG9LeyMh
# data oTW9LO+0xTcK+U7skC2+QIhLWbkt3kEoL2bnn7fPsXdseex5vuh5Pr3J0HNHpY1esdEqG71ho7dt
# data 1NLE2b43EAm0g4162GgXG40XW6ke5V+XMVZL1JW+pwQNYewB0Xdx/yaaTF9ocqwjfDk3ovAh3YnC
# data l+5AFGP1IOqM9omiPTlRF8Z8iGJFFUTdGPMjihkqibZhLJBoW9xjiGIRhhDFxSiYKBxEFdH2uNcQ
# data 7cDYaKKvMzaGaEfGxhHFRD4h6sHYBKJw86KIdsL9j2hnzJdoF/iWRN+Cj0i0K2PpRN9mLIMoFGAu
# data UU/G1ES9GFtE1JuxLKI+jK0k2g16QLQ77ktEe8DvJ6pgbDPRnowVEu3F2E6ivoztIerH2AGivRkr
# data JtoH932i7zBWRlSJ+wHRvoydIerP2HmiAYxdIBoIfSDaD/pAtD/0gegA6APRIOgD0YHQB6KDGLtD
# data dDDkTHQI5Ez0b5Az0aHW7xA6DoPeEA2GvInSoxHk3hF6ICEaCvkTVUH+REdA/kR5yJ/oSMif6CjI
# data n2gY5E80HPInGgH5Ex0N+RN9D/InGgn5Ex0D+RN9H/In+gHkT3Qs5E90HORP9EPIn+hHkD/RjyF/
# data op9A/kT/DvkTHQ/5E/0U8ic6AfIn+hnkT/RzyJ/oRMifKDZ2BtFoyJ/oJMifaAzkTzQW8icK07mS
# data 6GTIn+gUyJ9oPORPNAHyJzoV8ic6DfInmgj5E50O+RNNgvyJpkD+RL+A/ImmQv5E0yB/oumQP9EZ
# data kD/RmZA/0VmQP9EMyJ/obMifaCbkT3QO5E90LuRPlL6zC+5tSBYzo0x9Si+53Vsrub1V2+b2mtsy
# data 02ntzmqOZYx8pmPfr/mj6z9X/lH46KS2mc+z47Pt+Cw7Xm3HZ4C3byvRLi/Wjp9gx4+z40fb8So7
# data fogdH2jH+9nxPnZ8Fzu+gx3vZsdL7PinD1/wD+z4Wjv+jh1/w46/YsdftOPP2/En7fhSO/6AHb/T
# data jt9sx6+z41fa8Yvs+Ll2fLodn2jHx9rxE+z4cXb8aDteZccPseMD7Xi/hy/LW26X52HHu9vxMjue
# data 2fGWBy94kx2vt+Nv2/FVdnylHX/Bjj9jx5fZ8cV2/B47vtCOz7Pjs+34LDtebcdnPHDQfbu8WDt+
# data gh0/zo4fbcer7PghdnygHe9nx/vY8V3s+A52vJsdL7Hjn9630307vtaOv2PH37Djr9jxF+3483b8
# data STu+1I4/YMfvtOM32/Hr7PiVdvwiO36uHZ9uxyfa8bF2/AQ7fpwdP9qOV9nxQ+z4QDvez473seO7
# data 2PEd7Hg3O15ixz+9Z7f+dnytHX/Hjr9BPL39G0yRIoUTv624Nd9aMzr+pzA5P1vVZA6sc+KZItiU
# data p1bynsWn9KY1YsXnyP/elu9TpyjfEy/kRIpMZ8r/YUv3qJMI9Zzm74nnTLefOHcdcv1E2LFwyjtT
# data dzxMzUc+8Go3WxXEN5nL6soaWFsp73OdKeTXOd51nxKpQfWK8jYF4gcpoUceBkdylQre/bb7libz
# data +bolIRaN1DMYZSbUM8W9a03mDfXieAXfyrd1ZZM5/W4wz91mCu56kznpLrWfeHeRiXPaouN8msyT
# data 797VSTGu79WbwuLjaTRna2mcp9W/GMQxklwa7bInEl7Jc6bFT5iflA++Juoe+SAzTfzE6Qlnet+y
# data JIJ5qfm2/LgaqetPBpl3cMNSNfMTXZejp/53ue6sd9OjhKKZtxfaViKnllZw2IOJRfNsKcttKR8V
# data zbWlqGvl5c1r+N6pWbbUmRjZFxpO3qBLD5N5u+6jVGbKbGKKo5VfWxRR3zT0FUt8i6q+tvRU+pa4
# data +u7TfG3ppWS+32iUQ3fpJPkKzOEdS/yR1g0KF2n+R97hvJxnpvFNUSVO+U5eozDeM/VOvKnE2RY7
# data Xm8pYZ6yPU3mdbXHIZHc68x0takVHzxCxKcZnbkV1w8bZSwG3Ccjvmhg3E/XF+ik3eVCTQXJsb62
# data muv+SMd6Nj2aWTQqYo5KmjsSn07Cp3PurzrXQyRZSW1wSego5pmhilc2mVfXXigRdf93NedJefpa
# data ZQnRffVDhBJ1usGj+vLWkpm1JJcm8+Z65ndX03/0MHn/yCbz6Pq5qvj4eSrOdPBxYdSe+B8sesaZ
# data dj/eFS+PUoRqrvQJY96deIWwon1qfcOKH6tNlDJbFezyg+UiRyP3qqXUyAfBAectygDmE+zi7vWD
# data ZQ/z5FvtcV0HidV1DYt8IPOythJV69w16FrnCFzyPOeozhk6cFt0LEvG1KbHopXwt74C0oE28MV6
# data 4r4zlNLgjy0CVgMrgQJgMHy3ByjzEDD9ybGfge+BoNsc2wmaifRZwLuAH+LtvfrS7I1SnrSa1XO9
# data T97k/iZtUIunqdpbPpnr+k6pxpP34itGK3l3CzdYOXji44VPTza4tGX3tGrnJ1zfbSHs3h9qzn99
# data SP0N5v3t6Lmq84YO7VnPYQ+GFh0dxXowL+adoWIbOdO/H5OGBhRxniJ5k/mr2vOWDiJK6VWUbGol
# data GiiM4KNaWgHO1OuJlC8LOW+hn+seU++YfsWSxZgvM11SN5ljjectWSlbIf/LlovQzWDT2vmb3/1S
# data xXw69rhlSVxgUVVZzvdNK5E1xLuQDn5glDWYGOd9wSLvix1QR2nXam5ZRi3g5Jxp1FNr+RUlVZYz
# data HPNsMjvVTShZEVFluRA8R1X6eNGDt+JjXbKE3gLTlgr0pOf4kor7n67hvM5Z9ngyT+IvW8o40jU1
# data SngkyEqghcavhNJ5HMW2GOcIsc1C7PO62UKsg4hibepmItY5sXPJjHdZD87nSxUnF5laPWWmU3+l
# data hvvyPxlEXKYq2JNtJF2dUOvMTx8V+eBM2vSwDNV42D91fJN5qFHa1eX6nK5DfcVVg3iS6uRa0sOO
# data dcwv2CSeH0MrZFr/Vys+Okwk6K7GEvQaW8uZxI/ztMxTrmOerfiuusgHakgnj9aYSU1NjWqe1p6s
# data aZJmx/RQjHZnDfLU79vW/4fbVywHvhDzH5fDZlJOSoPOmsLeGfZAUTQKGnHF4p46stwDo1kilGC9
# data 55nfLrqpY75/VV6xrcHK2qGjSTNYj7nYDylGzpts4nnLIuUVS57yvGWdknmTxpxHW+cNc713R02J
# data 1UWdt1R+cd6QiRzLF+ctFwAf4EqKspxG3WR+Txjr9zqpaZPdTO7BpgfX7JgujMVXhTFcVL53G7b2
# data edogIY35Rmk6Yd3eva3+1042fIGMJf3BsXTciySgHtiHtb9z7CSQA3T/jWOrQROBKOADQAX0B8Zi
# data XwahfPZNjvUCdUX8e+zJRcAEwA/4BvevN4XVOtD3RMkVyxXljhKxqfovGklWCev97Y3BJe0wGs6n
# data nbD2lSlLq92FOOuxoFoYL9Z11qH25W5InVXdStgTep0r6B3h06xzweeTalbR5xbHlLj3yUDloPeA
# data J7gP3gceAU1ApIm1AtqITk7lJaVc6S2LR6F0xyYV0sSyUsmo8RaUM2fVNJkvGemLvqf0e3TlVm0H
# data +VatWLnmtkieq2Psgz+7Nr3DRTxrqtFXcewB/XZolHOEc3iGao4qU7UwRFwpjbj8ibjEY2TKSFYx
# data CGsYBHyPsib6ofool4gMlUs4dkenTNXVtpxxBxfm/nIdd5R3A/JQh35qIzvqGuEaTq13zphW7oKS
# data 3iUy2pXYJU/1TeaKJqcIzmuOqlOK7NRvkEc86tWi6qRrHDuN+Hkdq7D5L8NvWcaoYR8MjBtTw4k7
# data V+LUnlllkaUw74hHav/CJ04SnODDm8zHalrzEj4ZNsRNPr5k9xMnjnnjxKkR8YUew41SDufw/EH8
# data a7wZbW9GH8qjzKvjuxJ+2wRZLzdN754+muhMF69uj0X322Par1f27tlZw/nf1b3R68HVbQ3RYqmv
# data 6KpyoEtP9yrO36fXn5p1Fh9G50uwi9Nta75OyL9zVXmKyZ/qmHwRMx1l3hI+0qQO2RzyhVHEpJeZ
# data XMqPrRE5STWmUwWy0JoFaTkyk+57j8iaMWyEUeRcGhJc813KF0Znt8iaD6VOl7/pHI2T2cMjkEeu
# data tLnGTZ3yaKWBjR3vERKljl8Q0u1GlbvY5CyRGv8Ue6rGd/Gd0CSXD2c+4mAZLwtiCvcb4V2TTc44
# data uCJrLonYE9G9qgrm9ZrqHw0yzvsxZ5KHKk8tDO4S2g7nSzVGbtaJM0R8k69ME5ohNpk4U09ppdjU
# data KP7D16mSyVNGnrs/nLU3ObX9qzI7Q+zS1vdB5Zn785k4yKOCQ27QUSkv491ga2405ZVMy5iUMTaY
# data 821btT+jMGNhDRO1M7m1lWnaKlZWMDknb+ubVaHGigcJqxaSMT+jt/zs/eHis/fPiLjB54zi9hhv
# data gDg8UyUyvtauckIwSxkpmcrYggyXMJHJTRSaMVv1mmqhSSZaaHIXal2Yfu4+a18ZXBVMulmTwBjN
# data wknk1EuGWbQRi3w7VEQ+yI6KfOCekjISVhyflqMSjNfYJIU31QbciSZnnnygi00c/6X8y9D40Ebz
# data yrsx1I7YyVdWITeJGVPIKpS85VTbMPejkLFqtipDIeL3VGR4qTvlujOF6rH4vnN99iCRSSy21Osy
# data OeNCcW5dp8wp9Usz5fU9XHU33E+xikn0g+yH7jHMOJ/LCmGalJGVdSwzF5hVv3TqrPofMm/XclP/
# data rOUy7+qy60Tjj9WzQdl1kqnZKFFZ5zS+sk6W2a/eKdxUP3Lqrbqh4SPqF04dUB+XeatuyPgZ9T0G
# data ba0b3OtW3eBOPvXdwm/VDRofU79r0Mz6KeNn1X+XGVe/c3z/+j/BL8lE/fD+9eenzqxfhLal4f3q
# data u40fWX8ufEB9D/TDZc6s106trHNGeW/003PQrPpFvdR1kszA+jiMR5w5qX4H+vEZ1KNelOld7438
# data XcD5TP/6H8Jj6reB12am1Y8cP6BejDox4TPq/xg/pX5B5oD6GGobY9o19UwdG5RevxvQZZ6pkyHO
# data IX3koP71zuCdkSYaNKNeMqhfvWq8us4JaeJB6jrpeJLzlcq+Qw+vSRn265HPhp1Y5TPsy86qYRO6
# data zB2meqtoKOzISAkP67k2p5j1+Eu1NUR0vR155kuvYBVdDkYlJvEu2YV8Q/2UzGP8AUhe0hDs+hPy
# data sOKZbRpkbWgF3JUHGmRukAiksjTTHSnvASStMSMu1rlObc6hVi7WuUz9GTm/aXDnaPBxbTJ7NpEv
# data 0LXpZp1rpqRhlJtLQ0Ybdz5W6PMnpN2sc8u08m7g29j4NuDdbbx75pY6l8yjtdz409CIR6CaOjY1
# data rt4pcwR67VEvzXwdctwGTXl/RDFKZEMzeiCnY333zD1IxYiFtCkoxSM9EaP/RcMNmKU7PgVnTj3L
# data VEIrn9WfyXyjPtu10FiZwu63ZexwykgxL3oYFZWD+YRxOXXBrjRn0cMxUe5HRQ/lsaSj2UJKcJSy
# data 3tl1a90o6Lez65H61pnO9UuF0jl1auQro6js1rrhQjrVuVR3BunqKFq3rXVDnqdfEdpzjxI9LIy1
# data 1unvkHcGeSzWWk/pkHfb1o/v83RoLPgekMOKJg+16JEs6lZdN+uoH8mCQV1B5bQrb9XJhZLWWl0p
# data n72Id0br/4h6EfdAfL5d/HWhbk7dAvDtbbwo8696ia330U2ffIBdzz4MZWptKCtsVDHZthEs5acR
# data 7It2I9manJHs9jkVY5Uh7OkbPGufOZLd6Pw9Y4FnGWsXyuLZ8ZSRofGmo63Kmdx0ShIf10Ua5ZOx
# data MsSs4QZLfEKjmPfweNbTVOkUzw2cgbz+GcOjnEzznJ2N59r3d2p1JT/kj8tncXKI4jupRFEh8Zc6
# data hURx8qs6bsgfml90pqMhXVuNZvJkExvh2h2nwTBxuemUcvDVwy49ZVWGTtueSN4oNv7aVnTD6QlT
# data 1uOkuKv76eLFi5ajS7ok9pDwrflBPMONr9F8o945nPMeyHurM1W+PKWcreeCptpsvgV2z2Oi9Xx/
# data g+8cvqG4K0psqZPAf57Ke/JieaPZp17NK0vkSJ95l8k70m6dL7G9HLDIexqnrxvN++oWh9RpuKED
# data eX+eSj6ulQr087us952bh0L+qJzzZnsLN8TV9yZu3M4WqfqacKcje5DP94rIKub4Oaocvnv4TUuw
# data 2iO+0TyhTtpVfI3JZYJ1SOLfxu2s0fwz7qgKUP+7O7q6+N6tiurKGuTC/UzexbWnTsN6lPJD+KG8
# data K9/Fwn2q/JvxsIvvjaqdT0Sh3AC/N7knTgGhRu3MspC7N8bVOIn/TT5MKvMew4ehzXt1hfANnETn
# data r4s7R9boU6ONTlzoiLXDS3GWMvlxYbyVGo45H3WWJ6D8+dqMci7PJUL9ROx/5g16wzhj3B7MNv3j
# data jbNPxJy4+DOL5EmkqUnJ8Rbdwt86h7Y/ygn19tSmlLPNzM/tOpfHvJ3C//FGo7lLPdU/j3qiYmil
# data nOMf64JD2grvRm5837CC4hxedBArxUd50x25R5O8XJ5h9XrCbveKbN0gaTUeKzNPNRA9+NWN5wfy
# data Up5Bet3BOyFGvLxOzbPef1SyPrcrmeK3yoH8eCG9Q50zzxT/paEb1dlGJ57efk43cn3U/Bs3I2tu
# data z7Ffpc/rgkd8YWzFuV4bKGjT0DrvDEX52HJOTr6D+LZ3Bm6tvpbKzsJrlqcgrTPGvfD1Yj5jbByQ
# data ctR/dFbxXFW3hH5HlKOZd+/34D/2m6v6ycD1Z+tF3mKvN3l5QqM5sJ4pWl3jvEUbfqJ98jxdgfQu
# data 171HO+2T7p2ropRBtWUlnLz97bfD3AN9sUazVaR7d+qY4udrncMohd52Gs3XkPKdoFMpp5wKmO+d
# data Suc9jbjfMcUtjXO+POGmQRrXaJbVxZdLjSNEzvmHQ+QJigp/tLXP6FFOJRrNB+qc8xrNneq+17Ev
# data ROyDyxwLAdyAjycwNnSCdS9J+S6R2cVNZkNj5/DWDe6yefDAxyZwAWOjPcIxG07pCS8qN1jYKe7h
# data TjzdYAcKa3XbSHvPnx8O3rWuOETOSzWN5uN1ihJ3Yec1mkvr/tI5R/TiqfwczGp0XYOO7mNXP4Xf
# data foljx0E3AVHe7keDHwWluqGldXWFDf1FwY9EaZtCXKv+jD/y0JTsVNU5oNgY2tZN0G93weujsTvx
# data HfiDD9OnU13RwSz0wjwbzWW1IsHP5/r0ifrOwHnXRrXTeI1y2pehYg0eYtYQ5PQG7xH/93hZwJEQ
# data 8Q+DeLPGIz4oqvPswV+Uoi/JVSZvjTZpBn4lk9hwvnXDUAYZG9u91zkQ9+zQnvxXqljmxadg74/C
# data TqzWtG5wlqTEM2/Oy5N2fB2nuKH52uKsFPmKNFJ4oe6x3OBPQj4Zfgm6tRz7svInjrUD7W2wRM7n
# data L8S34eOPeEWExc9RXYtfG9JD82liSXx+iDdWk69VwytuKL9lSSlsy/fv/1g1cgR3mZN3vH3NonLf
# data Y3Rudc3izsbzs0OdjMO5RnN1jbSrxzUuUOznrJH3E2no1cSticlP6S1rqCTn1ZOkVcsUd6/L+1UJ
# data +U8br+jqKvePMF5+BzfPnzFGfSXucpXC+EIl/DI+m58S7/wOV8XkXW53j6e9d+WplHdWPLq6NOTB
# data ZYlXGF/sAcnXZJTL+l+wsKhdDTLxBYtE6R3PyX1V3lEx8Z92jonCGBb2Uc3r3D1qStR/CfKDTYm/
# data ZVmndub78RaVX8adkgl+Es3UDNZrSKWo3yPdp359Kj/zc6ps7fdOpatf78rQE35+vSrFXsMF/Ztc
# data 636ig0lNWuEj9mHefirflCFRARmBPNdf7vu40gV7m3ZXvJF5yVWLQqSX3GHX5b6tkOOCHJIw5831
# data O6tj3k90nM9NHbNwvWt0zPeB5qJuzd+tb+Gt+aFhS4vV2JUK/kzfHN7Ji+ViZ9cODGOKSJNYJKtw
# data 6kd5GEUP1gP2sVbS1a0i0sS54Mbt0kGjDNN3oR29wMAUQZXfd+mNO+2ZAC53ZI2LWJQ7AGMdnNG5
# data vAvf63Yf3qTj8p28gjBmi9G9RIR9Xw/r5xWBuwfaijQ5uZTj/k03/LEWSWdproyXrEXZGkm+iBdn
# data j6Iz1CjeJC0ILn/TIgp2MYrEE8rlvLNg31o1cK1ONEja/q5hfuc093WnQlpfYpt2GWXS3UaZ8w6j
# data TPxPCxvD+fzTIklpH/WnTsL/riuDDfz1E8ZOAEng5RfoDhz5wM1zY3GjObtG0tX1+dk7uSYIJy9O
# data kUDsQKOcf6NYeYrO23uGxSH3NJKCAqe76DXlaF/vd0edLQ4Py1C1bsAFOKXRnIh2XK6NGsUjjdqR
# data dG0NyxcCy2fVVoWBpLja6Juh9DVqGnQd91GPzPsngzjgoKWDEiVqPIRTf67xD12n5+f9Q00X9H8Y
# data /Zs04kMuOJWpjMhgPe8nG116/0vjF9YLZwPJZwLkc07DHaAd7Af+lIYr6L4pN6T8ekEnZ99jN7yE
# data twim4K5x8mKdPKxTONX63CDp+ug68xzi5bzHCbLIrPHbZ12P3wzWMfkbq3VOh4bZej+rt/be3ch6
# data X7vZNszad7qeKS5XDtnUvWBTyPwbP2v+tqkHuH9en0NvGvQ/GsZ5vv9jxo7RbxOAaz9yTAFq+UjQ
# data 0dCO/Fv818V0G3V6msXPJ+/D8JNBlOdUdMuSof7QE3Y8rku4RdXlPZ+CTJxeEvFXKm+e9My9pkO4
# data VLDpVRYZI7/lkV7StdP1aV3H+r5eRZYbGl2zB7a9DazRxZr4cpST9+VbRbgLFn1SjfVkF91uNJ+s
# data YfK3SNcWko3vhDGuwfi2AHEf0Vnqhn7mRzvxJBNp17Y3d4W0rfTC6gffcx4OXwNrfqFCyh8IKRX8
# data vRTBynPyx7rVEVZbP0e1p7g1X5C4o3x5BPNaHjYHt+dNsfQaT++8ebDGeRh7x2vQwX4KXiGcQQvD
# data 2x7w8JTzmRjrJoM6wpOn8tbSapS+el2Mc/WfNllNqLmty8Ap6CPzENYsU0Xn3leG9DCrXzFbJS3S
# data GDrAzuYZ3BuGiJPDhzcw7sjDpcn0LUimKqgi8sHSGHdPWtlYQ0JEQni/0DmqhLBM1eu5nXNmq6ZE
# data xIfPUXXMzQTXJecnw1vt5qjiwt9APC7i7Zw45HmAj42Q58SCfxN8TMRPBs8ekxDrlEuS8/amd7yf
# data DN0CeuSKKz/DvMEHTYgQ581RFUxnvrA8D9R9Ix+wvk1mvimonGZlMojhB9QbJHmrdKSBJIEJ2AVM
# data EaJx8eTI80LMvWSe/Jm59G6jOdVQHGLRSPI4z2fmx3eZ4t71ntDZZ+YH4Guv9+JFnmR9K6Gz2usd
# data hHU7I/RwEj3gFDAMGsV50k6m9ZVeF6GVqrtU6oCBeSaTxQQ/RN931Ot7qdRh/Vkd5W4Ram8ysN6v
# data XxfnMdQ6if5eu9ZW6C1Kz7wU/GsYxVOkSq41mrfrxfES3/uV4jwvnThPVoLdb3jr+TcxHtyzalbx
# data z3/BxwBqPoS/A9v1A6g7aAHoKKRPBb0KzALU9DsgIBkYAaQDa7HHLgNB4JOAAGAaMB448E+c4+MY
# data KwW2/0hn5X3o6FuRzGeeyrkhXhaMsZrqf7WoxwTzP1jUwc/MmfW7Qnrc7Frighk9M1vucgfIo/Uy
# data MC/yPZ+ZV2NmTphZoJ7FSxT3K4NDpLe5gvameUyiOXffWS4SNDq0S+h9Xsx8795INknYA6zdPZ2X
# data 0L8pknW/ZfFYt7v4lqXDor9UFuiGzN0tR1awJURtuqa+almkvF9y1ZI15mbJVYN3uqyg55s7jE6u
# data gztvGqGo2MS7FIxTfcDnvfmRCmtfvzvkR0t28G0NjWxJPfP+0ZKlvKq7ZTmz47HqmqGb96aQYNNq
# data tVtBQGiHCs6bebfKvWZR0/c693epmRcH6/ya92sHrxk8/NuHulUMv5cVGPzowDgvnhNmXwvPuMO1
# data Z+bTd61S5ORN5s+brkZIeXojL1OKfdm9j+Zf8BE/kai4Hutv11deHj1XBb3+wBP3gGfmrvXOXVuh
# data /hah/j2h/tCmfwn1f9N9VvlP4UV+j/KKQbEroGR8jVQs1jSZZ/113uDHnY94w+jKRhh1M9CXwcPz
# data nEEhvfTmcKPuC+iNZ8F07/KDEXkhMxqYdNil40I7WSyv5IplUSF9F9pGc8Wycsx3D9XeW0N8qo6E
# data KVSD+L/BEj0ze9WfR04RbBNpYLcehyJlBfNUB8MKOs9W/WroNi62c0/V5hBFRRestBffTZX3ZnfU
# data ktX/YFk3xk/3zHyp7rwlq/A3XZP5amOrAikvDhXjntNDOL2Zgt1frxZVFmDHJ+k2RVhH7hpK3183
# data r9c5tXW9qgwK5dgaJmKmbeoqy0l5j17s3mZ1lUHZ7u+doowiUQnOxtQGJloe7lNxwaBUMu9MlaLi
# data Alq5BEjR0mL1YLS8X72oJDEClu8LOb/zidi7wKV97jPzlbr4iPZ7/h7aYS3t0UV1s7FCkoZ49syc
# data UXfFckHpW44155rMPs/oe8A0W+4VizoF1qSWvfPRzSvopX0RF3AetMl80HIFY9yRyPmfB3XKRe0R
# data opzJuHtIRtD9I1M1GvaUNFLKRwvfn0XDTxglfH/2TLj/Nz06e4hOqmfmC/VkpzLullcHKfre6KyQ
# data 3Fj4trtvz6uDeentIRGFDV1El4PFJk5c83aXXpsrBkb+GhwZnlfhbOKcM1WYu1zca0PFBR/MOF2E
# data dWS+8x78vWhkBOsNbw5+nrQb5Gq5KD9nqRzjr+sVcS64SjdBUa8JhjSG6KjW3moJP0zghujaFog9
# data 8xI/gYRj69vy5eWsxwCU2xo7TpedKPbklM/MnyCd9bxX6R+B9lvNUbXOVaJEG+GzbW7rTYN5d8/2
# data e1yzn5mH1rfB/ds1X+JFc66E915V2ezP/VPTTdC4TbE9dBzrwC6/O8md7uN0Bm9j7E1OzTqcYSq2
# data GXZvExAC3PmBY38YXNhO0M1ABjAO4JEmB+0IKMCf/55jp4EUwB/oAGwZw9iYsxzbCJr0HcdGAUpA
# data BnSLZGzmPzh2+zzHDp232iR6Q3WfX1DcBh5+o/lYk6wh3lXKj+HbQlJRtWP4KssVzLDWyOQu+0bc
# data 6zz8luVOsQtSHtRWWaqUT1Qum4I9uYBbliuFFxBv3aCQwe/LCeb7hj/GvZTORPbxM9x1STMU4fP5
# data 9/nr8GSemXNqxV2dcwdcD8f99Blupc4Fo0Z48P6aZ+b4+uwj3riVXTIE+Y+tEXGiyj87Tca+gMfk
# data 79f5rfApRienYJz/Et7aOlnyuXVS3kPQvjegfW1s2hcFX98JJyL1sLyOdG9QvfU14Zm5f/1FHUYi
# data f593E3ylZ+aLdefgz5FcXLE2k89wbNC7jOW9x9jccxwLB71UwbFg0N2jGVuYIeLbm0TMqXKs7RsE
# data 2Fm5RJ4y0vmo1JvDTrxj5PbR6XoAN246WV/DyfrMnF1rfc+xrv0w+cGHSz5bWAxLW0ffTcgfS7u2
# data v74ujGayOpysVqNR3NU11+m6E1o6Xhtf4pqH87qObPSVOhGsequ81mhBLMyq9cPsDE+efCJ5IxSk
# data 8pbFLYd+vaPg/1KFoUaVUdJVeT22yJMfBB/4mXlCrROvKB+c8OK3O3LsxIqEZ+Zq41L4lKLKZ+bt
# data dd/paB/782HCKRhkZIqTmvgwnCFoQVUn7irLLb2e5EVr/H1tUIks7w7Kb68Vx4t8jZW7dbI8WoPH
# data ta2ymcKkge8X5H9gJP3Wp2knbqFtc2XYhypLxpAOe4bfW9c+9FGel39ND5GiohNPdzSV4a08laHz
# data RpUldjNaRd/dcKqk19Kp8nsle0d0nWzPGOF3SaLrpAnhdSNtvxWApTHKsFrBdaFhTPhFCFaghtYv
# data SFi/wLoo3c3KQEvqkKvOUb8wr8AIWR55MOFGp66fXHfzbv3wQqbKIhvymlfbgjCe5Y5FXipGMFIz
# data DqluvqGam5Z1a9G7cf6Iv2loBOLrSpSR1fH8OEvKkCM4gY/ND/xr6hD6jUXJfLSXoRReYz5u8jgS
# data W8D5yjVxBW+E73j4eGxuSKeqyfkRXTnfjlVT8gox9k61y8o7hil4d0ELHtfQbpFd77TvTUFyXxnZ
# data EWfM5FIt8zbfpl5/rqUR/OMaz8/5fTjuI1Lb/6HRmY854X6yHLqcEMFYMPZ/XDhj68CPs4wZ0nwb
# data +xWzGrXymbmmRj1CoymDzfOXtW4Y5cq8VAa5t3OeFFLMNM4XfivWb/5h+mVFQpvc+P0efGvct0P+
# data YopjlQfDSKYuuQreZRO9LuLu+5Qp9kEPC7e3blC1Gs+75D1WvY/RMuN43i37fX4UT3NzK1DzzHcD
# data 7tLrKsfz1lRTDVOs0tw0uHHQK9w9lmrywoIFGZ42uJffsnyygOzV589EfCvoJa3q6mf0u5d03KmC
# data c7DWc65bJPK/VFct7vCsVMqrFrdCt1xao4GVwXzOCH8N7f7ckD6wOMcMVPZHi5scpRml/2hRYZUf
# data G8+EnmmrKIndSz6uBXtKqZn9XLs2GWZFuG2iM8etcHwstfymJl3IrSxPE2x+p2jyG5Y8bz0pHG0r
# data M1VjYxvN254x4bvVf8PnL8DIf6/siLJda36HD5e3lvb/J+HN+/apobiByUZeI4lfM3LenNcqS7yy
# data 01567VLyrRsuyGANjF8jTYR1nFnJKdI17J1W14fzIu8gnrPI/kYln5nPGmm3lBkH0DtA/3GW+CEn
# data QiZrAv+aBA2dVIk1mx0kvMw6N0IeCmZai5Vj8F0+0mD1lKTFhWrmLYH245YjW4g75ZangzHj8YmS
# data nEHh1+PFsPdtCsgrGOPJBrvkYX7eIugIbGBNaNcF/Hu+4qu0RzOM+ToR75JP/OmaBSOC+QeQQqKR
# data JN4zopdgacgiS4yLsSZza8TxrXxFlRKc94sPMc8xqOVhKGvgZPMeHDk0p1opzOaZebSRvbPuWjH/
# data i5Z5iXwxSr/9mjcEPWW+31SGCW9SHRuR7rYVdj44YrRwBt+ATTdgP2iBf4UxdnQUY/2R9sdpjl0B
# data zgPHge1EkX/pFMe8QGtQLhA8tUery3lB9zla3zZGTiHVdMAqtS8hrThaGUQjHAA51hTpaPVcBC0Z
# data Ax06DM12uebeIG/bQbhVC62ZONkvuFlbdFtOWs9oT29DMW69rcS5CyP+ZWGMfq8nvhfZ3jmXfhcl
# data y70OKXlkjDryCWbo3SjOkEALHlSKC7jB4twulc75z8w+evdyaYG44QeJ634JbG7rhkAZ6+YWcMHA
# data PrxgkY3J1TszScFCfNIpWWjgghoVkqv0nUOCcLJ4Z3zu61wZJ/ze8am59i7Z8nM67wk+vrWa6Ii9
# data vMchtoF+P7jOwgQvfEDlw3In+EPU2qQausuGalwaOJfyBve2l6tYwf1OTgFHHhbO++nSBxFO/XVd
# data sFfiC7J4i5Nfd4toyNwu13QBfA+ebTrcifM/jHLll7j+xxvmtF2I9o9UHm/4sm0xPie07aWZlHGp
# data nPXWaph3QEqVgeE2Qy8g7UMLK90PsHxOGMEVrHKehrgt+nhry90qddsblJxLz5VXWf7MTlz/Y+hl
# data yaUpXbZ0GZ9yWne84dO2Eejhs7bhlaz3Mc3xBkXbI89nMOxRalG3MLGXXLBH9wyy8t1dduq8nqfU
# data GBZgxgUaceBQT+q1Ue8s/I704yJxZy5XUiDKFRWMtUg+FeXSOaTXcwULQ9poevKdcI9/aq6+K+WD
# data yj+x9JKzXvMe/K1olKVX9gydawPnerxB3PZ3TYCO6zZdx7pN012Ezt4pg68yEj4f8CYQzzPGA0Mi
# data OM8h4XNU9DZD1uPgw++me9Drw6zNn8hAz0xxOZjZRcF7w09S6J14efxTc+Zd+i3wJ5pvQz66zPH+
# data wnn/WM8UkZoDH5Im85VJSOsXhbuwvvihet4Q0pBAeVeyY63RPt1/6Zuc35+KM6T85RJugPyduqrP
# data fV/H7p6pV6jofdfH947Gl++UsaC8dYNERi+IZAVEkFCVJhiz//luQHznDOZ7TXNJN6fXz5Vf9rpY
# data OaGXVDM+o1OJcpBLr++ucgFcwG+6HnyNjr59T25kQaexW05jTx8v5ZgFxx398sM1cvijppnzVG7l
# data 9N1kaUg3XlHRj6f+6BeRQZbFIZwmtvNd4fvO905w7MNw2mmZqlXFufHM98y9jepLFnlA8L0vh68I
# data Cb6XrVaWX7L4eBd0OvLwnXlnTFlq+INewT7t+a9U7rxTg4f0Nd7p4cqZ+/lD/EcW2Tx3o7NbFD8r
# data frjRmfvcIpl33CO0gYm5ISbNBzVip3j4VaP03XlXL+a9jS/kt/PwmXHODdX/ZOC4Ty2Sd86W/GII
# data SWO5LJ/BgktznpmV0JK8EFFB/nDXy6zgDaPMWbqpjA81uroe9ujIhzUwFy5Q1i/Y75bmoxoX8SCc
# data nNTinmeFDx9/MfKR2yQxvzbEr6rraKeiruEenvTuOFeVqQqC1//U/Nvd122vjIXxwyGD8/VOXTte
# data H8j3Al9/15lXWndO+amQVhr3iOH89vg5mDU8KL1H+RWs0nmLT0BrwU748xGQ5/uoV3W3QvguacNR
# data jsUC+yCbuSrG9oUyNh/oTa+GkXNUBx/5fdnpK9aLmf493/XQZYvenTTojEVZ4mPzMdvpJV29rtH7
# data LrTNf3yUp+3O+tTsXo/e+wZgDGr6P7G52dbzqbnL3U6jOW+UeFiYch73XdJua+nldZ/8ITso8pb1
# data 6ODFecpy2Ubm7ZLri7Huq3sdKb70q+uNT+HxJgmvwbTmWSVE5Xon9F6hkzLM51uOPT7CsSjQocBc
# data 8LcsiwLnqCZE0e/W2WPmdxAeT4aKRmlyQt9SBfo4jtv3FTXtIomGRk2n6Wfzb1nGBZY9NCXfsowZ
# data p8KZp8DONMV+qbplUa2j1VAe+Uv1i8Vnm5Lfb3R13h3iYgznFBU9+DlMlNsJrZbViQr+6BzGmzw+
# data wAwP10mMruzvSH9cv8coEX9nuaKU7P/FovziF4ti2y8Wv7Xsne8sPq+Jcs/Bjp6zSLKlN8haX6z4
# data GNJnIx9Yf4/7PustvVEupL9L6SNuWU4eeaJqhRW9bhnS91+WoL5PzV/dbSWs6m3B72Sm1fN1Qm2F
# data 93VLijC7+2rWK6qymC/l6dWPeQ/5S+TLBWwOOftkAWep8uKZN2naMn4BVnjc0+KHG+a9fTnYFZ7d
# data uWEKRcUw+VMVa/Dk3IxqEZO7Gf/BXU7gAi5HawxO/u2NruIQo4voH+BvQP+4gIv4bDK/1XiBXpoT
# data YJsmekMGHrkMmt7hz5H3lB+MfNQ0N+gv0eCFT9igzq1Ca1zhcwffP6je8bAmVDlYZNwhThvBNXBc
# data WUUaHzNiT0UMvzJEgbPoTtUw0e5w50eR3k572TsLn4hEkTV/pu38H8R9eVxTR9fwzN2yENlVBNSw
# data qCCiLG51S0jCFbciLq2lG7giUkHQimgLqG2tSwvEtkDcqrbFBXBpn8elLbi3T2sf4tK6Vq1WhJiY
# data KCEXwvKduUHfp32W9/ve948v85vMembOOXPmzJl7596bcMq0M8QtRWJ/opXupW2v09BuLSk5ZVLG
# data +qRQNzCU+qREUqUJLMDCGgJ2mp8camW5au0I0SdMSmEBnkCDPcU+LUtsnCEhrUxP+RXsp0kp01M+
# data AqpofbUmxbgZYi+L+qmuoGRKMB/NvwXysSqaXFnGSkrZ4dC2kJXmjSoccgbyL8OKeL2XxoaoMxB7
# data 1zVzRHnMftjueM55CcbydEMKDuNPC+uicchpYSOMbbOJnL2+JBTFkZCc1p4r09/vcIwXGHEdG1e1
# data /n44aIU2x0iL/n5iozzkB2FpdGKjDMJcaOUHIgH1k+JrmmdWG/wSauhYg6eLz5PrbzZQh61gDyEF
# data bT+2AnRdwEsC4yajCjWBN6cJg6L8dOs0FTVSHsYqgPaeIDCKl7S6GmzvjMuP/t4HRiTwa7LTqsPD
# data 3G2M+9J6sJYU1+vrryUDbK3/Os0RgL0NO3tyL5UqbnPMNVNlYLdfV0b3No7kyd2jtZ1+t1VNNyr3
# data aFTNVyuvA1/W6d7wf9lPY7qT/QOk2h2xnT80jATTS9U0v5rc2eNM6+SgRzoH8hJewZO2iYZDD3Gf
# data a9dcNgHtccaojM5vOljp6mNa577fbwkHDhA72am7Wj9w0sDJK3UDJxKd658yB0ZQfo20A3P2IQo7
# data LQyl5deUUdK6ot81sJch96deF9IOQv6aPjDis8h9rettjhtmpOwG+pJo2kwrQ0N57PLfUc0wbvKc
# data mYcNQa+ALjr2F4z8ICyAcOMVGnEQPgT9O+sQRnLwlw5iVLe+sxMVdHYuBp3cdACjGRD2B38IysvB
# data D6/GaOo4hKhql/259YDyqFGc3ZujnxytI9dcG+Z7tjmmmVEYe+0S5BqO9nZdBw26JJTiNof6IQ46
# data LezArtSoh0SyduPTULPdsbZDwrvDnN8Cu4xvE97nj07I1ZE6bJ+Ia8e77uKFXkehs2AdG1H31wlk
# data 3ihDpomWVV17xUHUbxofARIkV3jy3gI2VYEd93profO4TeYx6+q3NrmH2vpOwcxGmnrViAa9bUSh
# data Xre5veHiPUlW30bORfBXDqJQMgtizDu6ejx3jfSXZoQRk29JyA0ZBTv+XF0s4HmhneyFTheUQs2S
# data 2/Jn9y9vwv4/akcb7P9Xx/9i9DL0jbh0M4Rngtk9pOWORibsR+OaSWx5ueY7IxtE8q7BDudkXZvD
# data 9yGTttvmRr+ieSXueP0O0NkeYTU3PnMqpk7ppXDStNZ0J6eoviJ+hYmm+l48YmLxQogdtOdlkuvC
# data zMXdR4PBZvDlfW4HHsyZmKc72XBherZ4xewCDubLNNKaCo1vDQ5FoaZ6HEoodevelopersvh6+gSuUh0y
# data UORmOFC2rm7BBHYfs5dcH6GtEW1UWH5TfjWzlUj/yuqbgu+B47ZksHiXVbvusalhd9bmeGCq0CwB
# data XDqbFlZrA1JtCL8sPmlU05RaPUO8+p3mPX0Suc7+05vTEnJ1dcKM2DphqhZFqB/fmC6tmRri9Ktr
# data qFvG2xC3XfNVXO3j2gI0CFl/KCC7H55AClPXXGz4OaRzoPrJ+YLt5sErz9+Og3xjfVwC/Q+jQ7eT
# data e2NjoeQ07BWz2wv5dTw5VZ5b9xyRHLeokGSgLNM6B7U7DrahsIy6l8CuIdIj5b2ePnvT8S3ITsDV
# data yAl0CdnffNBArGC6fGYjRc+o2xOfa6LoqRePmliZuvlIbJqJkpbF54JNzV8gVsk6GEE3GEGVOIKv
# data wghSlMZ0N/un+uon4iuSyZsa1OQazORZ06MbYf7dBq8Zi5BvFUZDIdxZidGDMQg9gLn4236MroH/
# data GnzTaIQeg6+FeZgAaTV4d/DzIZ0M+ZMh1EA4HPwlaKvD0VdAMH6LqnWTkhsZqWscNOJ41E3NbxpV
# data jSOzbIhRXBs3CSsJj2fQY8RR+tlbV1/bUDd8TD0abL1erXnThNDDaxeFqbHkKvuwajIqDfXbzWEr
# data t5vDF3UOlNQNsHArcUxLPRr45MZ2c/+V7ZZzK3taipKJNeBh3MN3RsTcQBERUNb3adlEUiYxDuAl
# data t4lW7Yyw3ATrQge7sdDA59/WcbY0+VSQrdCGqfzZhombzzZMfvGsMKZQ1CyJbY6KI2KfsZ0RrcbL
# data gAsLuHCLHPXEchnD3wT7/x/5fXaHe8e78Y9UT987NhL4U7sX7FDwO8FvrOy6JxcaPeX9A0MmvUWs
# data y9E7+E/BFue0LOAyCDjD6MkKeFmoEJ9G8j+IlDJRzxE86x5M5S83pIScb6BCLgsbg9iSy8K6JW2O
# data Fx6AzdrGlnN83uHj8VLjAZOUSjXJ6EP27/JzYBcgvw5rYAj6hClli9sdjzrZsnUHD/Dv875W2oOx
# data Yc51iqrToWlHQVzFUP449LXjwbF62STX01Fk3IpEfO7Wv87fJWcQIqOxAugZ+hxCs0E+isxo1F8s
# data KLnOrMgrMssmHrBoybny9DozTc54J98yR0+0fkVOcg+37Ep/78Cblrvp3S1n8pZZTiUvsOzOGzip
# data vyU0fTHYo3TleTNOxjY/hrIpJG9aJMkjLHzeJjMF7Xrk0XZL1nkzSqbtTTkHLOPTR1j653GWM+kH
# data LeOhDpO33PJu8nDLgvTzZjp5k5kl/Ytnna1dZ51LzCi9H8Cwli/yFljeyZtp+Tzvt4c475gmx4zz
# data LgLUPMt76S9a3k0n5+vjLe/m3QHIuVB21Sg5YP2GnAufO8p1Duji5Egzs2HfAdeTPvThHWmgr1bc
# data Esas8a2+k3ZLGLlL0MmcyOp0lDz6YSLNewaR3U8rzPbXGk50nZsjZyzIyq57wPZhryFlxIFvHjIb
# data XPua5yA/reFdzVtGosl7NKIwi/HYpCSeXG0gu6E2cv887J6xepJMLy1qd3g5yf1Nju/GLzq82Txo
# data w2ZzhqHdwTnX8Ov5Sw0UduEy+dHeiTOCuCKCy/kG5hhw1rDJjDbAGtHw2QTDxMJneK3QOR3CI3I/
# data Y6KIS3ADuVZwoWFLAgpBwUQbopB2x3cdKGxnXWmirlk595aQsnpor1vCKyXxoGXzdQJo/LOtOzQH
# data 44qvkRZJO07Yb7N9Mq/77g/ng2GFhDX9AcfPOur3bJVjYZVLK3LCHrEwnq4jtJc2LIGdt7yyzbG5
# data gbQzIMR1d49qVR9/S7QSyH1mhsztaHIv+EJHbiLqlzsBB+frfD9aoZPYf8qCtfBBhaazeUo1oeK2
# data GB9fLbH/mOV0fPyoQhNxzbe0zfH4wZh60uOsB8hWQXcz0bC1L8wgOfIOYocOrp47aSDvXQVrW2x3
# data XhpLn9cKUoVWYAIH8l9p7MawNL+UgSv8lxyuJ0/LOh0dlrfqfUsp2CV6N7wwwbeU8PT2I9+yX8BK
# data cTp+tvwiWjX3gQOk90MP0ODO5rYqcu96lfOXrt2bru4XIRTsbY1x/JS3dOPFky0obOw11D8+AfYa
# data xbm6Fh2hIbGJz5bwKEhm8wMrb9yDEQdVE0bypMfXLKCj68ZMcs3ksJDEpoJp5amf21uzYZ8+p1yD
# data Hm8u6JsQDWMzznLAjl5Hj98vUD+eN1v9eP6cIs26GpofDGu9PjX1djz/bX0F/3V9xARlSLC4oqvB
# data +j9aB3ur/vIBXsQ6Gr3LFoVkYdKr8ohK43/18cWVL+plAZLwXTckTi4W6nD1Xfe+1LlvYYSWY90+
# data sCW/wOjFEQi9Db43+Lvk3TPg/wLxLRAe+9x1b+H0HowqwPeGvKkQfjwMIevfaDT3M7A7IT4NwmAI
# data wyC07MbowlCEgOrp3wt+UUqg891HZNUaX5XYpI4j6QwLzU89qk4M4tUTyXlXif0GyMU14NuMOlLe
# data aI66D9I1Pa+ejMjNOtT/EH+QH8FXmCQUaxqvOAQ7alhhkLibno2CLvZiTVp6S3yUEYU4HesftTkC
# data 28l+k7voCbYXBzp3tXgFRWK3LjgSf/0KGny4DoXE8OScstOR/SiuefJ0zJdqKq76J0DaTEaiVDOy
# data xo/vNQlGKHOl7gj0hFJKUz+ph12u6SfnB/gcrEu10Uoe9zsnfJ3kdFBAEwrbbuw2MYiX2G9n5YEk
# data ZFs4ntCz2owG5zedqwzjzwmnk76Zd/J38qzccryU8L+1szNlF0btls5Och5VwidNUcCuD1Yo5HR8
# data YN73xvTjUyZchp0+efY0KuSC/05N0IXLwv6g2Uf9ex2yq1XSK8DXmDPCd9EX/U9AjV0arwsa13oL
# data O0GYFQ9/Bo2JIrLrOh3JYBEuriO5s82jpox6/i3d26QnKXM7jmdh/+90qB9dFr6D+f2i8Wchahfp
# data d6+JpndpLBchv/g5/pZwpGCvScZ9rhF0YTX9ealpAkps5N2SxTZ3BkhMbljNTwPck80yEwP61unY
# data bSHtAIZegbp9b5wRLql9jgIF0S8fDRR3rFaozT9iRIorHmJln9uXhR+jXaeprNrEpo+1WzQNF72f
# data 1Y3qqlvysNNha3PdZ2Fuuzi27qHrtO1rILvXdmIUCGEzyOVaiF84R6OlEE8Ar59EziiTlcUD1sFI
# data M7Wh0l4wZc2BAv5qWrHGzfhyBhUhNa5A3SCXhnWCIutEYmT9LcHvEGhkJepH4J0wytMs281vr3fn
# data w3lc9I3G04jCkdVcMAFRFZ2OHp0u7P7QyofXBZ2SGsg6KetSmOmJjWpaWqPVjWzxrPWtSeEPt1Do
# data glAXbTq63Tx/JQ7ZKVw6sVP4Ge8UrkB4DcIbEP4K4W0If8Mnoe5qc97KW8K6YvCftuhadeW3DwlX
# data ogEy+pBwDcKfIbwB4RUIf4XwGoS3IbwB4W8QkjxXa9frAxRUhbaR0pLn4GT2xmxkKnQ/YqnPI3v6
# data by1oVLMFTXRYpAOtFsZ/gIU8myQZNcASMjCmhRpNYMhzc4daqCgO4odaODWKOGK5P3GAZU0y5Ew8
# data 1CJXcxbPiYLlfrrVEp+ss6Tm6SzByUcsZ9OHWz735yy7k3nLb8nEQtlfY7XMhVra9OWWQrA2zoIF
# data 8y5YMLvAVlgNXgJ5a8F/ntcOfYIFOoqsaOHXfMj/9YBDgwVqNLma0LsORx+0F7wuMcIsTup0TBJX
# data l2HVKOhaQ14MLg3w400U9TeIXwWPBqqa3qrGo/Cw74WHQd3FKxBF9eObO3N+rmcnXarHyp5dz7p2
# data fSVlBNlrW0Hv/QX8UvDB4JW7cdf5ZYZ/74DfUaR0nQNek4ZH4wjHFTqtuuvOsO2KFvIA88yHF/bD
# data vP0Z7IrRB39uyIjx0dLGNseNjrMNGfjzScFpK3VX01C42rqt4NO0aykvzd2ZsCstV8dnHNb83VjX
# data sCp6blpAL3IishbidYIQLT7lDzsuX/fCNJij0upAdyfVUWXCit3xYTW7+S3x0roRLZQi7CgevLzu
# data ry3k1cw5dR8k9NJt0eTqClOyjFBXkqvJjVs/YYXuhCDgO/6oGFk7Cm4JgSdztG06onex/oYwS3yj
# data wMMCX2XehBvC/sIyvpyfqt3hxJIjMroo7vG6KI2WLt3h5N5ObPouZacTB33hRPGJjcUBNxryg9jN
# data aDtyuk/dxt9oWB1PFd0QGGoL31PHfEL0/4t1R8UrQovEXeP+wm/FVJqYYqhjYmq+uMvJD3JdO5oj
# data plbHzxa56RlDrlZ+VIBDzkJ8VH2xJr9pZHVKPY4dr3sLRrOoHoWU1I9qoX740bkxnoz2i/EOI70d
# data R3+o8TGyZRs1VNkyE8ZeF3EUObNQ2McIe8MEE5ZCyh0FNcH+BvXDMZCSf16PlE/qme3HNCONLqw1
# data f8Ba/Qesx/4B69FdWI8Sbay2IH18fvO9qouCZ/CooxdBf6LyU3Z17GHTao8RF2JE6+KisA6dgnKX
# data jvnpvj6eu4q3S0xaeawO/iXl9S4cBvwBh35/wCH4H3A4UaeE1Nf1Pwtrs4Yc/RladzoSGs8K67Ju
# data NiBPUX4TZ/+OlWX3UQ05d0DOOs0FvZoAfij4G59i9CP4I+ATwI8CPwh8H/A9wJfsAD0M/k3waeBT
# data wI8C7w4egX+8HaN74LO+codZU2mvnbL2gPpgXLOQXawZKT4XUjuFOZD1zUGwmhwXmMrACTF8WK/+
# data uoDJxO4Kblyli+A/s0mpz2wKHC8oXiFvSQBr8Y14QZrhdMxvnCkwY2jtNWM3O5pJyjyHkRON4bBC
# data 7QR7/ycjyXM6yk3hfKcjqONc/afrdq2QhKI0pqhS8PXcJPSIOl3PAx1hgKPjq558cp9AnuPjmh05
# data 3fhyDQUY0rBr8Usgz6HkgrVmb12raTIOOUjOTIoneNTF9Xd7V0jVje+ixMed3pUCUl6Taxrf8VZb
# data 1WiTQCuD+GvSTQKFXsZpvNbal94kMMpNAhvVFrJJ4KI6Hdmd50H3fEn4ZS+YikIKBOnIrPHiWaOB
# data 7/Nkh1RpL5yy4UAP3k3fzV6opW0pNFUUkMbpQ28CxIzNUL8zoo8R2WunSqPaHHRL7cFLAuOXADb3
# data iy2MeDJjdTuj+1KDrLsL7gYe1kivwSqOSblZ8DxI3opRWkCVoqC4ZkUw6ud0nGyM7UvrKQNtL3iZ
# data NshMrGSrRn59GM8ZeqeQESuc4vZslzWS7KIEFJZQdx36JKneLQU8uXvOyNsdfLvUhBgy4wfWRfTa
# data phlynVzZyg6YzuOSVr843pNn9UwJwZkpxzy5PxXZzhqwzk2Hy64FrteMvU4k2rcODRpvrKmXmOT0
# data SL4Xj/VtjiJh3VHx/qrdM5Opow2saSKl15hvdDv6uSYaLMEfBGYkHra9fqR4vWmvCUlxabujo401
# data ySm1jtLRMR9rfr05VfeciPNCAdqipEdL+J/rZ/AAu66E31XfAmUM9JUM9F2oI70xhmM2ucenxr/U
# data o37AF5oFLr0ksErg1HS29JQgDYvoxZX7pLCGmSnXc2lrLV0b4VtDheAQfQrphTNcgTK29NVcznDm
# data SRx7xsawvVPbHOOhZFaqm2HSUbb0D/xNbHPMPcIamDFMLKMP06OQcP09xBoGbtYLuMDPij1oo2dQ
# data GOyTjnXSkflNUdXfPUE+3z2plZXpWENYpcw0QWbIPfWkkO5lomWuU8V7IMYaXNhJ9LUR4pM18kQr
# data JfezSqXIer9AFpTYOFFOLMoPO+U2CeZ4En+/U8KTkUy09qR8a5gQWYgc5HEb2CiTR5wXFAdW6mh7
# data aw7llMWGBSv0ED6RAb5YLzEogsL42ghpjQp2bPM7sUEWtE/wdPNpLXgSBmPpdLzSWXBon+DtdsBe
# data lA8Ko0AaRPpL6pSXbRB6uJH4pM41h6T6HsH7BN/ROEhhCOM3CL0iUPAPgmL0BsE/wukY1Umu+O4o
# data oETY2M7XWwtaNgg9DURbLqvDYm5YpySo9tAGoU/AURsFdHTiDYKf2wahb0APIwrLNkqDoSzillDQ
# data f0CQzJCno+wR2f66AVarBPqJgB7dVCz0FqDqJhfbQ500cErdi8RbO+igDUKQiG2TGA8W45aODUKI
# data W2JjWZDM2pfaIAQEfP9E57VB6A3tBQYQfr7Whd3VDoIzBshQoM/NFujmdPy9g6RlYkvfd5x7Qsds
# data EORuKsDbLeIYyGN+09Tq8K3YEKEz8IzpLG2IV9+kDCiYyOMakMYB9+U2KSbQezvG88pWeXNvsHZ3
# data 9yP9ygx+NVJlnk5awykp+8rsPkH+unX1HtBfTzfCF3H8O5igQnH014s09RFz13Z0Qrwv1FIGFNdL
# data DYftrflDu56nwrKt9Wjw19f3a45dpwzJ1Qf4uQEEm3ueFwVUShmej99j4jBtr51eUfMdr4jtpu9W
# data +oVNSWt4pQqFV9So/TDvx7c6+j8K78MYjtRIooN5tU6no013cKvD/xEKfj4+cV9i42nmEkizD5/4
# data ydSSpM1B+sCbUw1JWySx96RXpbtNF5kv7Si/8HFLIRqEn7QVirps+ikBJZAY0ZNOx5GOIINW68d/
# data /PstYfNQRQnI72PfOQP03ZqPwP6kaBoK8gNaxzzgyhVltKEkDZd0a07Q+JTQ9lXTcXlgrFeRHOTb
# data XT9RGxg0UetbcrPBJ0iuk5VQNncGG9zL9RpXr4x+0A294DYyea+kxMfq6YGsX66VGbrZ35kpHYZC
# data 9UK3AsNKFCE10W7QQgx55o0eMF2gdnzW/DCH3D0/1YCD/VNoaGvXC4HDd8Uj6/k1/gJTFMuj4E/u
# data Ju4dKsgD++XKt09L2wxtrffrXuIr4EG2CYdaVz8eKnAZK3TTZPjxoKkoEiyKmMB+sEehJCW/5eEY
# data aQlTXiLIwnwkatvIwmhdxL5ioaBfsZSy0lSvrJeyyrOuZZEn44ZURuzz+MgTZrKP4JbywUHQEzSy
# data vlQYIz6F2uqYaiEnp0fohsG+J0FKTlA3GFHw3qz0rIFZ/XJRJLJmFkoN91co807ZaDo1b5vaY3up
# data ukwNeI5pPlR76PtDo3V9c+kYOnavZoSOFuhVPgK1SgIxCmJ4lQfE8CrzdcbgKzCK7eav5ISftPU2
# data vcuWIlmpWRlXa9KSz2HDXretnYZaeJXVok6n7aYXhugCh6N+32jUVk3h1K2JZZ7FKNJzWzh/pKah
# data 9wzBfYxEz1ol7A+eHMgXE+1VOlSQDmp+xUugx9wyb8nz3kybuBAvgcrgTHR/L8CXKabLSF7589hu
# data enmf+m2ddCyZq9xj31S/YjQQPYkq3Pz8SVhNBqz0jHpbl2mVuHPNsxRccxqHhkhrvuT7eAQKXNY4
# data ieySxEpL++DvbEqpwvSLpH+rtLnmVYlVwnmWHVYP1jFb3/DvXkaP5Uxn2D2a2sf61XiUwnhTCCzw
# data E3DENNDU61e/yp+HtP0hztvHj+XcLqMIcmUksVFLf1lz0LIg7wB4ZGbyVvzbMjrvz62+/odWv/m3
# data kFRey78tw3k3Bc+CYTyKLHgcvZqzSSVMmWdUuxSbfsFMsbuTnbeynjHAKM7qbvVkJXXuht59Eq0K
# data GiS03+C4V7W3BN9PI/a26uT2Q+mJVproFSms3LSPIDsQx0fxniUe+laHt+UlkL6hZs9yN6dU8DBQ
# data gsxTZut87qitU9VgZIb9xSTlbl2WGDKtHtIInURfet+zPABmFrEp5MYYPkmU3okWEhsJMd5Sfp9o
# data xr92PWva+ZysVd5CWqRLk3hvWKkkbd6GhHhY0fnO4AczWmfg2G0a6438+7vyUISqqbrKb1I321k8
# data kFyFt381B+QlE8eABLvJB0bppFnNxq33PQwHLPPls17Fw6SGUrXTsbvt84dYXnUf9mnxZOfZGI6Q
# data P/ihYQgNHIDQtP4INYUi9DP40hCEfg1GyHt7T2jZ+5OW3DuJ0uJ82BfwinG6r1sOgSbLPdWmU5ie
# data xx8Lj894FH8tnvNYX3DLfDF5O3jJ9nd5J4wrwC+SfLJE2qO4WOPOV9T04JHpLPIo+9U90cpKo1t6
# data pKDBtY+vFCQ29g9bzrvDGtKzmG6VPqnQcVYP1iNSbQ0o/NGmdFeYpDKm7Ds+pNW9w93mwdKtiieE
# data gwWPvy9gymQ2qbwgMrHxGoz7NQwzQc4Uy53SUvTkFOw260padDLTBzKZ/cLCMjMCDnZaUPpfwZO3
# data pVTUWC08xPrnobE9y4hcfAF4V+iGe+1Tf6g5DhLrWfQtHy9K2F3oS2qTckc0iY0/s9j0M+mLY4o5
# data J/vOZmOPsmn+aGC+Y2iVtAw/Jy3G0flNK6vD70se+y6QlK0V+QEjtUFSnNg4S1oUz/+ZH7Kn/PiK
# data 8CNcYZMq6FbZkz0iL84+oXskNl7MY22e7mhslUlOTtb1k5g+cN+nngL68OKKbUAbB6VVJlkfNA5K
# data +xPcB1gG5JFaZKYP4xUwm0g9kquA2UOo2gRUwcxxT4E99a9A1a8wc4AujGH2HDTuNEkpQtX3lU+p
# data KjXW/E7GKB7wkkg9ykCvSEJaJY4vTPcl0S09U7rXA5X75K3S1gqbVKptlNPh9V/ZCzK/rElsPONe
# data xbtbVfLExudlR2pumSdMlFnVsgqIJUzca5LJJRbPvYOh/CedYDmXLjfJMOT4+5UlNlb1OWI5l4eB
# data knct75GrP2QE83hLv3TO8m7er2ZPcQwFyz0xVNQTjgwoY7v4QeBcdL+XJ6/vBVJZpZaOjdX61BMO
# data TyGUyDzKvgdJIxJWZbrvHt3SJ2UkqWlyb2U7pGO1je70gnrQXSurAXK09szv7obAod3Lcay73ssw
# data FVZrzzleerlhQKxcH3uPipkYH3DtIvRot6jzbBbPVonxIvBbGvs0ba6jg5SgC+QmstcKi6VNhfhT
# data e35SnDBoMmd6n8NDx9577oM54/bt3avy7PoAajbMSfcohI4EIfGtet3qYO1edrkBheg1R2p8+L1p
# data rvBMA46NSGEMQyrosrc1elh5Gftb0+nY3abxjLdVSu0ySWg3nW8N3Q/1Q0FTBcaETYwCR9+P31+z
# data n/cRuNoPNbAS/mAzgqUQjQbeEsYUw/os2W6evP61WTCbDLLmtTLO1jn8sBC6Q1GjDpGESPW0QQ72
# data PW1/a5bEILVRUto+bFEPAb/+xlGJgdhssm10c+mosZMCh6/UyfTk3rJcH3aHMdBBI3ngayJo6TDK
# data qqTkJa2Oii6uyMuf8iVJGBR4VKO9JjVs0agvMAY0EMZfTmjzhRmckE7WYR9J0GWZ6TRVIr5pCOfN
# data t3wB/r30ZN7N7pnqZnqHLemSffLWpEPgiax8pKGgrs0Yk4tHuJlWu+2uTwlUS1Gr3Op0yFqVlv5y
# data X9j/9IBe5udBL8SnX65HA+/XhfOzwHLza71TT2yElIj1RqC0yXMJUJ7idChaV8N++wnzlSq9D0Jh
# data 4IPBM4YegudkgjcaA3M09OSTWvrkE+Tto2PK5yLapKVLBHnYySeFlI9ua59FmkVxe20J7BZ1D7Ah
# data yLWo99ZADykJIS8IgasYW+dI5JRZUfOqKNrJINpwyk+i7yF4jJGU0bF9dcSWs04LjOkJVga5xpaw
# data hjZISiEvKTB6mj9wuWG6uNNCT15fQwHmRQt6CF4bJU7ZiIyD8vIQ0eqimtsop+OF1oQQ6GFmKPlf
# data ftqmhL025aG2zl3jN6yb7YF0yD6JXqr/zOZHS0p78QnB7rBq5ja4G47zEpufwp+/LiAE+3ZPN5vU
# data 7W48fdKHbzKG89LSZL7D8ReBtfnhZL7CFoY6HNUCeV9MhS0U4nuE0BEJw/CYC8bpvNzumeLP07YE
# data TEZWGkPekaWBWLGm2VgUu0ZjFU9gBw4v57FhUrzKMaka9icDbgnqu2RmBoJ0duhumc8k0/byqdvN
# data p5MDo26ZT0+E2MQh+26ZT43aDh7CgYweG45r0BM34FViU9bswLK4xzoWeDY9MJbsF9wbaB6X4vJe
# data +gJM2ZBGXoRHuZUmIQlocg0lK6HLfXjKPnRGhE4KLcFYzQ4cikdTTnombcDlJhifDYH++kwrpqdr
# data ++rHhUzXhuo18B+ifxv+g8HS99PvgrnRD/a870yXxir1u5rbcnropYbdzYrZuExWOl1IGHNasEZJ
# data DK5YU5TUsMteNicg7bQgQO7TeBvkTxd0pG60pCvWFA11H5/WinUh92m8LdrpYFpx2c0GWYiPDnqa
# data 5sf3ATuktQWX7banzh5JdpstcgNJJc0ereutJ3sWU0s/g7R0N4we3TwoWGroXoSURaN9wH4PKBpV
# data UTTaWx9scNeHGDz0oQZPvb/BC0p89f2LehmUpTuaH2b1LOoO0vj2Ylinamnbbbk3aHHanr8Ipd3h
# data TwgC8i2dZvZIRmknhDbUvVQNIcK+YshgHzEUsLcYtkEapUlTvOE/IaV/6ZiRBXwrzO+Ohzi9P8z3
# data eaAJWMvneU/iX4AZvwdKHoA3i6s7bV+8eJrZHSTDmudt7pZewNP2zEUAnQ7QeWAxJPcDSK6rFVcL
# data Iyys2Eqp6719Ymu/d7X22mJvswLoGJk3zeyWTFp7fdFTXEhr/4zPf2rtecBNDrjlAm4yEbfE/wVu
# data 4wA3KeC2JX2aWSLiplrkdfsJM0xVXT1pXPdHp8Y5CinVpQ1y1Te2Xqpf5s5XHQpAiAP/P6dgMFDA
# data AQVfp3ubWZGCIf8LCvoABQxQcAMooEUK+v6PuDvNTAFO7tAahtba0mi7x0KhC6stf8Lqp2ft7IfS
# data oq52bovt9ChVx3g+5zm6yIzlTscMQbbVa1vF9J6lrvRkwRNSPUrJG+ecjnjBa2uuWEZS44QjYgkN
# data 8ZEA59EFR9JRgnsXHAWpcMGjC46kggGue6n/1oSo7kW+pQlRvkU+pQkjfYq84d+7KKDUc2RAkVdp
# data mK7vVq8iTwj9t3oWeYhpj6IoPkznDnWsUflNcVV+BsaOlsrLqVg/fR9D7+0+sC73MvSEPQXK6QUa
# data RxorhRkrjZXo/QzeEflN31RiA4Z1ZEUhZehmj59GlfnFEO2K7bVJ0wSpmxZ8mabFyJG1ZLZbmSEN
# data 9J6Pm541vJzrL3nbPrtaYcCxCj2OGNdUUN3hSK7BpjXuVxBlUyikRe6mNW5ZvA24qoD0ZDOX90G8
# data FVKTzWyeUwyZvEdGaRlZI+kRlGkNtURXfC/R2ldquCcr7wVrg1JCNX+N/HmASl4CawM5Q1RnloBF
# data +HneAstnYC32z+th6Ze3E1r7RHMCxrHBKIU1NCF25b2PJlTYaFRnQ9JEawK1QpdAruQ2t+EQsgY6
# data pd7Pge6/2HHsHi2eT95uXjdwl71tPlMWw++ypy91b97YfZf9mzTOXrRwM7T7M3gmOmG4YhjIpD8D
# data uQljdsRDPH25BfuPsMTldTfT/sst76aTO5PdzRTgiMU3NQ63fJr+puVOOga57A5+PtQ5ATQstwwQ
# data 3w56wuyRTuqdMPfMO2ccsQeFbjfP9/cyM3I8NAl22cygJJASbFPiJLPMPwk0qpfZI8/L7L4+ydxt
# data /XBo+U3oYbklBbBQ5uVaFshHWgasz7XUQrxgfRZI+xLLDvlwywP5m5YKqCddP8KSkJdi+QzyKsrf
# data tDxIHwF293BLyvr5ls8AS8/yAcDRONB4b1qC0odblOm85UzeeMtuSL/rT+LDLfPTUy1r/ftbcHqc
# data 2cM/yyLxx6DLUi27/OPM7v6AA3BiXV6qZY3/AstOaKsb5LvlZVnG55E3hsaZ5XkfGJmyJIGZ5JtC
# data 2YuyjUB7MVBlNPulF4M+GwGzkZwvo8zDIV8CcQ7ioRD3FGcqucurMXvnlWtuGLean8/z4W+aeZAy
# data rBi+5Wubt4cWWib1xpWfEjYq15iH5Z0ye+XlN7lX4xEI7I5Oh/04yHtSYCmxCPyiWxxy88b7mU2d
# data OYG6IJ36cafvtH3dSoP5XroWR8fDDkfbN6hm2dgvVH/nQtXvdnedQUNB5K5U6RRy76P4QDf7bzO7
# data 2aNf+KxZoWxxjLPE8so0Ojg1jT6l5HMnrIB2Hj8k5+kzjTiYCoLdGXI6HrZTYQojF2J74fErKFxy
# data HcdqGk/7yiOajV/aC4b4iPe4Sqd4iXeKv7Sj1wfw5IwLehEHk3foOR0/th/RPDSG+pP37rOPm6bf
# data ElYVd7Pr0lC/iubQ8S26NYJ0Fop8y0hgh130C0Zgl7c4rOZu9uKp3fZJ9kbzqMQ3Kpin9R2Oe62/
# data dD3Nd+rmzvgTV1CY+sm6ggq7dnZL2skG5Hk0rThl1EJ64JdG2sBU9AIr7xMBhVXW7TbJGc4kx+Td
# data QS2O/g/P1ktDj9STe5nX0g4dvihYcWJT3qqLQpNXBL/DqXBXOPGdFketmeXd+GETyCmWtcrgw0Zh
# data nVJ+2NgQEjTN/7QdJUf1KokPqynh1c1HYir9Bk0kz1ORE8++3ps0Sbw+bmgNDkbBTsek9tXxjG5z
# data DeqH+71fH8Ffrg8mbTb0816vuXoFB1+pR4NWG/tMIc9NkHeR5zfNrG5MI/f0k6ovu3BbclloSg3h
# data yd1p7OSWtJATP81HYmv9Ljf4hpD750WasrhB4inNEfUo8l3j1YZVMT7a1cZj9oLX8x351RGwJ9B6
# data wX5gLUZ712C0Fvws8FHgA9e47vuHAu8vkucD5BMqLgKfBptvCRtHzOCN/ErdecF3x3ng/Xkhasf5
# data Bo+95wUlhN4QBkKeJ3gpeB14ZodMLzNcA/y1dV2cXQ6cTUIhO5wSLHGyXi0ObzMF9vK+w+TuxVAj
# data oeSC3y2wugkl5GSwL70a6HHxL6DSdb+kou3lRoYONkrDehtvCW09aPH5+RZHqSnh4FYhI6ozIsi4
# data VXgjirbep3+LCDAGVHQ63u6YLsqlF3+uHgdfrcflv9R7HiT3uxOO3hK+Hu56s/1LjTTdZMSlD+ql
# data YVaAa3W83U7eVdd49ZawpUdgVYBNSidaGdDOO2AfEcXL9ToYaTd9iyPZBNLc40BrQRMTvEJHnkqb
# data K2txTIXcDJIrkNwoPrFxll+LQ2ci1A6oQ2HfGtGgueLT+alGZJh03LtcBj3oNYeMXoa4ZkeupPxm
# data w8SPt/ih8iA+aTvY9aVFGrX1lbWG+E/JswBSyqCNV1sXrCW727G30aBxYlujjeQ5+MVrkQFFbKrD
# data 8L/eONGAg9z1k8D6TTJ014MdvTXARNOc3s0wmL8pRBURie1G3negJ28mvdkgj8HF0lK6TObvUbpO
# data gx6XrEHlH2vym+ZXE9zzm2ZXc+V1/m2OUic5jfJyNQ7B+nW/Hbcjlap5Bnlz2Dwc/BL/to7M+zrn
# data mvj8pgnVE7agIWrrL6vRoPwmTfX5ht6L+u6/JcyY17syGNa4t3XRsMLd63R9MSIIZju5Znmjk5y+
# data i4AWo7qHiN8uaXVcEOsEVYduJ98b6F0dsu1jARUcsWEPVXMPqCnt3q/S9S7MVsfXYl236vj9A/Z+
# data 9IBGa8Er+VvCA19SWimWtlWFGdwi8puFqlvCJV8meEDpCp00qsWR1Uj6Nlc9hQM58Q1/1vKHIuyv
# data AFPhG7E3jCen81sda8Xci1V0eckzqI2+kV2YLxNLT1cNNnTTS6DHmqpI2J/49W51TGzD0Ndfq8j4
# data +db4KhVKuvd2TWdTVVUUwI1um1BEIL+outkQgU83IHxLGOMb29XqRPGOYK/CoUCF+nH3wthyuoQC
# data jd3q6NvmelberdAT+vBrO2IvULFFquY1VcqjitFHTHrg2FtVEZXx+4dVxfBP6WyZ4Gq3TyeRo88K
# data n+Y3TYjpot1LpCOlKtEqlQ83SEVaXhLbGfGMyw1drTjF80oTq0ZukwzOb+afcfO3Cc914d8o1niu
# data atR2yZD85mFAYz9MalyfMLqrxlWxRljVGIMH9BRaNbpcUeKdiweqmvtUDSvzKJYCdXucI8pQkbS3
# data Z3GrY5fzuS1ckRJytznxQJZXW+MLewKkpMo3xEdP5oWqCVdJDUn8LuBTi+PKA2RYo1E1Oyo5sexJ
# data 5WcTpeM+d1KzD5suAI9MleSJkweVUtVXpl8gfbfSxyAdqij10zGmM3SrY5FTCvtmiu/D9+Z78eSq
# data 2mynhCf9v+Z8SzzVRGy2ivhVJqzobDpdiWydY762o8yapm8r651ouLRUOnSt5jcj0fRfVaJwaU08
# data zJgDlUTf73JiBoWAro9rcaxq/GQiebMMrCwxazTZJozIu7nu+qeaKErdfMZrg4Y8g1PTpK+kDVy5
# data ItZH7yHa0MgAGrtA7qSfeOg9IcdTrwhJ1ipK3A1D9q+ZEMxLYyP13QwrdJEV0tGD9a2OIJHfWZVR
# data 5QED85szKocYeuWh8PymBZUvieGcyuUToisDRyn5KJD6gXxg7BCA4kSomZVkhMfuk/N0+BqI5TdP
# data rsTAkautZDbxlUw0M2pssR8/roQOUu1tddSJ34gZVak2UDBCwytV5cW5fcNVzdGVcfvpGCZIVaKq
# data gDV/tBp6OCbWDa3UGBRQV1kZV+6VqwZ8Aiq7xbBBcSVKXru322gN1PxMrOlRqduKI/Ob3Sq1ZdGT
# data 5Ll10lNqHyumGSN5kghVUpHj6jwjVc3O/QP5yRUtjpQHOCRJHzdp6kdPv9TS4hjViIMQ2EjKhjGT
# data GJ6cPnJ9w+bO/vh9ALXHD9ZH3QP/vecberG99ightVTUG8b9U/g9vNwAetbNzQD6lcm9R86KzL+v
# data CPn6fkDAbBOmQusn5FJWCZWk/0HW3UkNO/HkFD3xI0XkJL3KcXA/OWunaq7cP0GS37R3/y+wbu/b
# data u3evEiHl6tUY9QBf7I7Q3kKMBkDoDr69G0KLdmL0mwKhE+DLwReCTwefCH4c+H7gL7lBPvgM8PHk
# data W6jg3cB3rMLocxlCy8CXr8RoNXg0SNW0aD+ZMzD+oK93rB4LunvsIlWVoCPv7yX3k2Ti201m7Y/b
# data 60rjdsKBqfu3TtDujRJnMHnXiqpp/H6dgegK7X7t9pEwO/7esgPWlDHQ6tTV8VBzKC/o4gD+jlg7
# data aj+/zQ10xiCxXTKrLreRdkP3j+TXTmx1HGiJ34J5uZqU7G05BGsPzec3dd8fLGoGr/2rJqof4yBK
# data vR76kO8ns/GTFqqIETVjSUuyxLso9LIHtN+2z3MAVU7mnmPfqSfF3tYACtZ4SYmk7NQTj2ASP/Xk
# data +RC5jrYyNBNz0Y/R9+IFx7cWStQZN/fd7eWll9UrBtwQT6y9aCS64sI+VPZ+wB7Q4Of30aVoQKvj
# data pZZjNqkHw2OeNdKlHjwT1epIbGH4LZrlMHs7m47u48p3arqVH4vrbDq877a/09EoatnKfTm9esAO
# data FkW8avQx0KZ3AfvYFprnyr0CupXPNkmoMnHWdzaV7rsJFmdPvXtpu8NdHJEP9/U04OF3/QL5Hobx
# data NiTZprlmxIZRPI7FetowXUfrQ3i3e2pyF6AFl63TeNQR3Jc+wz1zHylrE3BZocZwsdOx4LjUxkD/
# data TwSWl4p8tAhk3Xp5n9SmkO6xKWQEfoYIvwl4k7iPcETV9Hb1tXrW8Fm9lIyhQLTf6XhVs3ofs3Wf
# data iVakxIfrVM3P7aN1OKbTsem4kh8F9U4I0TwtnumqaGMMgTpCzwDoB0s7HWuOk+veyaJt8HxVpyPg
# data OKohX1N2Pu5EBRKEXgU/HLzgoL4VHAL4VTXuX9Jf0XunCUwALhEc5RaKvOnKRB/IGu/+5fKvGF6y
# data beRR8Y0RPDntlqUmJWiwvU5wzH8km4h58h5QwfHATN4X0lgnBfuEtPOmhbypXXAce/QbzM912PVd
# data U/JNU4LPWISQGrxbV+jZFfbvCod1hXRXyHWFvl2he1fYrSvs1xV6d4VhXSHVFfp1hbKuUN4VPv31
# data yxmSNeeNyMxlS7OWLR1MvsWOsjJSV0Rmz1uybF7OUqSUySFj2YJRc99YmDsvG/XLyJir7LdMGaWM
# data goL/gly2eO687Oxli3MGL563/F8WoEdfb0R3C9aD34CGkE+RD1meumje8szsuUMy589fOGdhasbr
# data uQtTM1MXoiFL38gakpEbNTxycerShW/OiyQ10dNaSrH9nKWAbOT8zDnLciKhDcBNCVlZSiBJCVgu
# data U7pQJX6uHJHPxi9zIeeKoszshQsWLu4KBvdbRkhbhiKXzM+ZPhlFRr6RmgtMmLswOwcSczIXz1+4
# data AEVCNCs7c2kmGpu2dGlWztOkq6Kr3uJ5c5ZGku/OA/1dzYhfoY/MdJUvXbh42bzI1KXAgnlvDlm8
# data LCMDDVmWkz1k9sLFQ+Ysy854xmEXDcvkKHtezjJo4Fl+3jKRoi7yuv7k6CmjSXcLFy/4xzHIIMNK
# data +s7OzHAl/qFw6cI5i+bBQP9hOFPnzJmXtXTeXJFhLoYSPor9L/uXNWEyjkH3jhSoUBj8h0OgGoUy
# data MpfNXTwvx8X3pwk0NzsVGP9fY5wDmQszFw/OXL4YRpG0TYY7cu6yLkSz52VlrHCNNFBNOLPszxLw
# data D+l58+fDEOT8swx1ifRgws+MpURaUrMBcTnKgFKUumzuwtkZ80RMu+J/YrFIuQi0LAulzoE2U5fO
# data Q2nLR0WhxZlLF85f8WZmxjMiI4HCybOihr8+OXGm7vn46dNffz5x2hQ0QReL3sjMfJP8zUdvwCxA
# data S7NTF6Gli9LmQnJhKkqbm5GNcjKXLUYwivOhv9kZ8Jczl/zlwd+cTBjJ4UNJcg78AaFvzCWwWUNT
# data 0bycuTmkvflo6XzIWwrSgOYCVzMyU+eijNRli+ekobTUxXNhIkH+4nkIBCYz2yXFC7LJKACboCXI
# data cY1uZEYq1PpDCtiYOnfFn/JylmVlZRJmQj5hXia0OG9+xsIFaUv/UPZmasZCoHle5BxAY/G8jJx/
# data zMtZvnDpnLTI7GUZ80j+8tSFS7s6A/Rmgw5YCJgvR2KW0oW6Eondk84WwkRy4bIUaryB5i7LhmHP
# data XIwI8WQ+ECkWBxJGcf7CxQtz0lDDexsbtu6sL1+Lfv9Gf+9IJYlBHgnuV268//4GEvxetAnkWv/g
# data 22JRLjLJh+ulCk9fv0BlWNRIdcLUPyc9n0VnpWQVoGdFUyG141mpmKpFnsooMVq040Bt3W2EdPsR
# data KjgOfbwlPosR1a57MeoJMyzKOsIvati3Y1RDe01SFT54URXqM0f12poM1Q/9l6ret6xQzfz7W6od
# data J/JVK58MUv3tlwBV7kaZamr6Q/H+SWBz2bhZO18dV1HBjhuzN2ZsFzWvhd0vqby/+dswQqvh0CqY
# data tg2ffxyuWtVQ/uG9b2u6SleBD69ffXRV2P11xeGqsAefF666v+Zw+O9F+yGLlG/9LNw15QGapEjl
# data 378uEIOi/eHKgaAZXOwcNzgiHJjrSgNfSTr0/wceL78GaLz6r5Ah/CV8JfwkfCT8I3zjxJ9UrnAX
# data x7P/4KFjdKOGI4X4ezbEk5Mp8kP/pvY/ZHv38Ifs4eP4yaH/rjYj/qAASkhB8MCY4ZO3PcsmANBM
# data YHDY4OHDa/+rtli5T//BI3Uz5vt3ZXcBQEtyOeDr7u7u7e3t5+fXp0+fsLAwiCPp0x8hx9PT19cX
# data igMDA0NDQ6mnP3//P7b3rElXe1CsVCoHDhxI2vvP/UK9QYMGQc7/NX7MP/z+uWqPHj2g6siRI/9c
# data D37P6rnIAiw1Gs2/aO8Z4VAjODgY6CD4cU9//wk5+EEBtPTf84/7h9+/ZR6x+/59v//FvP9c7w/4
# data PaX0v2Hfn+r9W/b9c3v/mn2IY1nW5SW0GxifEomE4ExLpSySyjgFJ5PJOJmC8wAsOQ/gt0LGcd4y
# data BLkKmfhTcIQC0hhkQBWwZDFFK1hOIpO7dXP38PZhWYYBjxkaY5bjMOAkxsmPomiaBmNYCVbvbODD
# data WvQluoZCcQbei/2pdVQjlM1nvmT/6GIkf3ToTz9AgIGZ1o0BLKQyt27Pnp2r6RkfVHts6fpa+5Af
# data ahN/lJ74cMngE0WqF05A2YmA0x+duJi8/8TFr06d6Pzu+olH7zedOO/gTjItPie74FUArwZ4NcCr
# data AT4O4OMAPg7K4gA+DuDjAD4O4OMAPg7gNQCv8YsP0ty6MlhTeHCMJuPHiRp+wEuaBzULNC9uflOT
# data alytgTY1b8SWaGoU5TB6OzXrFXs1p6IPaXpmHtN0nDqpgf40BYcuagZOuqFZ3XJPo/zGrNnyUbOm
# data dHWn5nocowVctG+ldNOO7fDSpn3WQ3tlZoB2oYdS22IM1c7bGq79YMlg7cznY7XlsSO1mqCx2qie
# data Gu2E7uO12QGTtSXhSVqgQTvj1Ze151anaI3V87Sv3UvXvqjM0lbMWaYdU5WnBfq0WftXa+e98o72
# data Z4912mNn12ulhZu0fx1XpK3tLNEC7dqaDaXaz14waM+EbtP2bN6h/fhvu7TP7fxc27pqjxb4oj0+
# data ulpb2feQdjf3lfYT61+1q28e0752/httv9paLfBMm1J1Vvvdnu+1XMWPWp89f9c27r+gXXf4svb3
# data r69ogZ/an375VTu14Y42v/2e9gXfB9oLkSateYJFuzPNpgVea/9e6dCOudSqHdrern1pM9K9FEHp
# data yk7Ruu6vsjoYB923eqnufpRcF/93N90vi7vptnh46IoOeuq+nOGtgzHSFWzrrusf31P35KGfrv4j
# data fx1SB+rGmHrryj/pq4Px07U9vPHj1/u3bFyV8crkMYMCFat3njAOCpy8Udb1+7bjV8vbr23d+sbY
# data yvNP5WXjvFnjtt6foKpacHxc+ORg8v4Q0ZM4ySNlpA6pSyAq1r6sunI0VXXTP0dVeGylKu7a26r2
# data 7/JV81ryVZs681UdX9Gqa+/axlE5O8YtHT9qXO8DJ8a++8OAsb6fpo2JWZk9mtgYZG0kNgexPcha
# data SWwRYpOQtZPYKMTGIGsmsTmI7UHWUGKLEJuErKnERnHh88+etE3aJG2hf/MjbZM2SVu8PCTunQFI
# data tWkbUml6JKs3zMeq3JOsqvoQrX65iVapQrxUAS3fqNIeS1S9P+6nGnbgI9XI0m6qgtMTVKNbc1Wj
# data RndXTTj9nmrbrRdUi1/pq+q/4obKUjZONbZ2kGrLmF1qMqcRqoP5J8AcngpymqxFBd9pUS0+jazk
# data 3HKrDu34KB6l7T+DrL/Go5HHwLuNRxW9zqHckvEu+FqAV8AcnwjwrwF8pRapvU7DLh3gm3QoYX08
# data OvLXM6jWEo/Un8WjTno8uqI8h4Y+ha8AeD+A1wF8Kng9wAedRlkAv+OhDlnfikcPTp5Bt9vi0boP
# data 4tHHLTzqGHAOnSrugi8F+FCAHwewc8AvBfyjT6OpAF97V4eKFgD8+TPoAMMjlAE4mHjUfci5gtCn
# data 8OviXN//GwGwc8HHA7zmNDqA41HKVR3KSgL8r5yBPSSPskbEI+omj3oNP4eSi7rgCwBeB/BRXfC9
# data wM84jYqAfwXndah2NPDs7hn0ozsvfo/w3k884saeK5jzIcCjWoRSAH4GwId34f+rBtXOA/5B3ds1
# data 0H9/4L/5DPrSm0fq93ToYS2PrmrPFcR90AU/FeDTAD4IYFPAFwH88tNICWNXewDGzyseRTmAf92B
# data /o0aFHyYR5smnito2tgFHwXwqwDeH2BfBe8JOvSd00ht1yG0A9qAdnToLJrlx6OCFafR+s941Cfp
# data HHp7Qxe8EuDXAbwPwL6oFS/BKD84jW4/0qGUTTpUcFGH9jNnUaA/0M+cQYNKebT+xXPo1vsArwZ4
# data T4AvAXg3rUsGH5xA6k9Oo9oGgM0GX6lDP0rPojEBQP/zZ5D7Bh797dVzBT3XdcEjgN8G8AzAJpAx
# data OIlSdgD9MPYFPPBwnQ6VKs6iIwBfsekMyljFo5tzzqGB75LxqxXfB4X2Anwr0D0W4D8/iQr2AP7X
# data QYf1hDYm6ZDC8yzaAvB1X51BU+fw6NuF5wp6rP0H+L8AfCPARwP8JYA/BPy7BPz7HmRZqkNKn7PI
# data CvQX3TqD6ibyaGEm0F8I8LBJQrUAf/KkOO4oBOA7TiL1cYD/EeCfI+OpRae7A/69QP7Ys6gthkc3
# data lp5D8vzx6H/586JdzrPLYeqPDuH/7HBnEOvNUuw/tdPl/jv4YKx81sZTGC/qj87zTw79yZE26M6T
# data HZ92FHf8T/GIpWPoECqE8sEuF01FUTQVTAVhb2gdGNF5pyOa9WGDWSUbxAQx3uAocE/7+TPOz/rt
# data crHQXgyOwSGQyXTO6Qjp+K3dmz3R7sV4Mf+vuBZ2LOmYzuiYaUw/JolOoruDm8poGZZm6aFMLDMT
# data z8DxeBjW0KF0HBVH+YIjyKoJjXQUHU1FUz7gXPQFifQxndM7fDqM7U9p+6cx+DOOfxqD1R3DmNQO
# data gtHUZzhpmaEMC/hoaA09k4qnZgBe07EOA1Y0wUlNMyJG0bQPYEXTwdjlCD50566O2R1xHdEi14M6
# data /sz3fzvOXe5Ex3R6GH2wQ0dPo/sBPi6eTMXdqe6UFtxQcCytpjVUKBULDcZhX3F0oqARtvN0e0j7
# data ybZP24rb/ifjgzts7Xfal7Lj2XnsC2wOO4Kdyxrbh7PZTDYzABzPZrESRsL0BzeDnc6mMCnMMFbH
# data LqFdbjl+Ey/Ay/CLeD6eCVj3pHvSc5jZTFx7EtOdiW5PpVPpHuA4cFOBw9NwP6zFQ/GdNmMbcLaL
# data q1G0BofiWKzG0c/G2iXLbOeT9l3t09vp9hNth9q8Rb4q/9Mc/tNYL2ffZBewL7LzWUIj7hCpZHKY
# data EeDmgpvBxgNVw9hs2uUGdDme4ZkscMuAqp5UT2oJLaHn0MOBioPtOjwNp7Yn0f2p/tRsOoVOpVKp
# data fjBePageFEgSSLZXO5HnoUARoVGUHSqGInM2GuarOFtBdpjOHJhbF9tL2nPao9uD2r3bXbP2qewQ
# data OhGD/q38FHYsYJYxLzLzmaXMeOYFZh49j84BN4KZyRBayNgMoOfSPIxTTzq6g+CfhSV4Bh1P6+g7
# data 7bOp2RShIaUL91SgjkiiKIWi7D2VOyJ5oRSZn7FdsscQnQNIcJ1nHMOah9p3Nc1uimuKbhJlENz/
# data tfy133NqnbTzUOuaVm0rbn3ccqHlUEtxy+qW2S2alqAW7xab8JtwUtgp9OYKhSVCqpAknOJOcoO4
# data r7g44QQXyEULCi5I8BIOc6M5LBzibI6J3B3HBM7oiGAj2IPgAsAd4Ny4hdxubhc3ivuIe4nbye5k
# data B4Jraotty27rZDqYdsbCtDFmxsnUMA+Z80xc20/0T/RNcEltt6hf8a/4Ef47bsXbsM1por+lW+jt
# data dBV9nf6GrsY3sMB8yPzIpDofMEnOfDqfrgR3jfmB+ZrJZJrpZroRN2AHrscf0Hb6Kr2Vfp1+m/4b
# data fZxuohPpE60q+gn1hLpCb6L348X4MTWEKm61Uvfx93gL/Tt9jDpG/UK/Rd+j7lEb6Tfou9RdygDu
# data KL2XtuG+2APcPuo16nnqO+pnahw1GA/Gv1G3qTu4D3anLlOvUueoVdQl6gi1gZpC7aHKqbNUBr6I
# data x1J/pS7gCzgSG/FKcGeoV6gy6gtqDB6D86gV1Jf4S1yHu+EKvB6fxpPxX/Ai/DIuxe/jWjwJf47T
# data 8Sd4Hf4MJ+OP8Xs4Fy8HTfAp68+eaJazB5ufYz9tLm4uYcPZwuY17Eh2SXNqc1JzMVPM9AJXxMrY
# data tWwCO4CNa17NrGbCwBWC24HfxWl4M9bjd/AskF+XZlmKx+N5+AU8As/FPM5hs9klzBKmJ7iZRD+x
# data c9jhLJnJs9n+MJv9aJcrYAoYKbhUcD3AEd3FgTvY9K90v4YJBf0fB/p+GOj9P+h8cQ364xrLdc5z
# data Xm65JAwVvnTEOu4265unN3s3P7Yb7Sftn9phDoOV8Ac9ReYEuKc6n2r/re1k2862wrYlbaltSW1x
# data bdFtQW1ebbjN5rzjvOD8msvkDjo/db7O1XNvc3/j9nPHuWJnE5fIPeFU3CZuMfeYG8IVOm1cX+57
# data bgv3O3eM28e9xv3CvcXd457nvuM2cne5n7k3uHHcUc7A/cbt5QZzd7g+3BLnZe5VrpPqoB5R7ZQF
# data W/Atqo36O2WmfqWcVA2uwQ+pn6ibIOnV2IS/Bdk+j1vwdlyFr+NvsIA/xD+CLG8Dac7H13Al/gE3
# data g2ukrNQD/AG246t4K76C74NM3sbuOLU1qXUKG9ca3RrUOpaNZL1ajexf2ZVsbxa3vsJWsOvZ0+xk
# data 9i/sItbWcoodw37B5rHp7J2WQcwg5iT7FXsOr8KX8BG8Ae/B5fgsJnJ7AaTyDMhlGcihAh/AL7Mn
# data 2FL2fTaQ/ZKdxH7OHmY/YUczo5kV7Dr2EPsZG8FEMMlEDzABjBv7MbuQ3c1OZN9jc9ld7ChmFPMR
# data 8xKzkxnIfMr4M0nCu0was5mZwOiZ55g44R1mFsikHGS7CJcwbzILmHCmF92LLmZkzFomQdS/a5iR
# data og5eTa+mw8AVgiPyN16Uv3mgmXPE1YasLkQXzwRtbGueI+ri4TTRxrPp/rBOfto8nU7BnKiLh4GG
# data nkZNo/qBS6KINu5OTYWVxWUPuCwBX9DFcZSaeqqPozFZXYhNsLat2XHa3tSUAxo56P9dJ4s2gbG9
# data FWy+g+0C62Dz2WY2k+2kXc7Ovs42MU1MIjgVOA9wT9jd7UNol+sATdmOb+E20JdOkKdqUX4+xMHt
# data j9ssjLHNxNxgTrQ1gr48CHbLfqa47XfmOmjShxRuN2Mz/gnfBPnahquoraB3vwX5+0aUtHr8N7wF
# data /4IfM1bGRtvovuDYNsY5o/ViS05LSMtdWCVyhFihgWlgfmC/Zh+wH7BX2bfZ4+wVdhN7n13MLGa+
# data B3eM3ce+xr7F3mPuMc+z37EbmY3MXXA/g3uDPcoWtvZhpjBLWv/KpLaOo8fRtxl35jLzKnOOWcVc
# data Yo4wBrwX5LEcNGY3vIc5y2QwF5kzzCtMHV1HVzDrmTLmNLOI+YI5RZ+ii1tO0Aq6sGUwNZj6jb5D
# data fyXqz0/wWPoCHUn3pg/T0S1GykitAE06mf4LPYbOo09SJ6lB9Mt0IF1Lf0lPoj+n0+nR1GiqUDhE
# data RVAHKaJxA6gA6gDtRn9ML6R30xPp9+hcehQ1itpFf0TvpHZSNrs/d8cOq6D9TY6sc5+C28HJOT33
# data HPcON4srYYlmDmcXcEVcMVvM9gIn49ZyCdyL3BpuJDefW82FsWHsUm48V8gWsn7gpOAKuHlcjmgn
# data /p/2vgWuqSvrd588IISnCIqANAS1UZ4KKmqpiPEAasX6mLEdOxBCMKkhSZNgUVsF25np9DFF0+kg
# data 6bS2tfP51lTbKVXHztR2+tB+0NqOr450qoYQnlZMBCF3rXMOGFP7++7c3+/e33fvPX9cWWvvtc7e
# data ++zH2msfzGGm+GdBFUFm8MX3wg8dtDLIBL4Y/TL+PMT48cfBk1dTY0Xz+qb2JfdNYvzwqL7pIqoP
# data PTD63gfBDwdTamoGE/OWUzj/Me4O9MkxGEeJRKJpjEdOGTkXMLG4n18W+j4cemqoYEg+JBzyiXyi
# data r29pBlb2T7j5kjfGa2E89bYblhtTb8hvoIemboysDfTN8DMk7BYOCi8Jbwn/UzggPCE8KDgo6Me9
# data XvCa4EX48Qo9ws2CzYIb8GOEnz5BqeC6oAR277kC3LfvgZ9eYaTwr4M2iFpHD/ZQbw92Mb4VvCrE
# data Ehg5XBSeFrZzscMpoUv4qvA8RAufC48J24S/Y6IDJxMdtAz8deDtAYN468Ar4ivMnK0beFLMzFjx
# data YwPfi78RV4nvh/lqF+8RZ4i/EyeJvxY/Iv67+AnxGfF74ufE+6ij4IlfoFoFEYJm8JkYT7wP6+cy
# data 9S/qAfFucaP4Y7Fe/JU4T/wleOZhv/yRmPXL20c8s6p/2DP/TZwGPhn9bTj43mGf++DNw+J5N18X
# data LxItEv0JvPcfxOvFU2+GMD74Gfi5wwej/xXpRAvhB313KIXetZ563VsjetPPF8eL0A8/PuKJd0KE
# data gb542AdjFHGn/93CRBAYCceJtnrQ6z4mqvPMFM4UWvAsA763lpJQ6HMxIkYfjPHwbe87BnwyRr9K
# data xgezJ7HXbzBnMGGOcCklplivy55Rfyqmxzn43+3/FX1i8W2mOFnEtQfThUtWMnlCrqxhfQXQpvih
# data z2hlCdkot643aeSz5RWacnma3GhhRZ3KACmDqgpVarPRYkm3Go16tValM6SXqywa0K7TmPG/koDB
# data zJmQVJnVWp1Vo7ZWm/EiVVXFjBz5k4QHDx48ePDgwYMHDx48ePDgwYMHDx48ePDgwYMHDx48ePDg
# data wYMHDx48ePDgwYMHDx48ePDgwYMHDx48ePDgwYMHDx48ePDgwYMHDx48ePDgwYMHj/+G+HQiIb8F
# data 2r+VkD8D/RXo/a3se7yiglh+D8czOT6X48XA8Q/U3DeWfadYzPOEjAN+6hZFEgj7zq94oGZIJ3Lp
# data viGf8QhcLAZZKWXfUXadYt8tJgpm322G7xGL5dqH7xC7NUgx7xH7QMi+y2wUEFRJnhjNytej2XeY
# data PQMEWUQClMTxAZ/PiH+ecQj4CjDyAccye4AXwcX9wMP+jf66fIsakYvG8vT/MgVi1PjbsghmpM8P
# data n8Ca+U+gb7ZyE5gHDx4MbntMAfrjEfxX130La6lw/vzZMoWSeTOkbOq0jJyMrPTpkzmJzJsGZiqN
# data qlxHKHx7pXhm+jwSJA2eJ6FCBFJRtGg0FUPFUmOFcdQ4Kl6QSMkpkmHRWqxmq6qcZBiMVk3GGkN1
# data Rnm1Tl+RrqsgGTqDVWM2ESZXq7JoSUbFeoNlfRXLrWZWw72C8o5EKejMGj3asYJJb8XydPBp1dTA
# data J/5FSlAZ8e/ikox5yx7I0NToKmpIhkZbWmlWVWm4Fs0rKE63qtZwKZNKvVa1RsMWVaoym1Xr2aKG
# data ZSyOqdBsZFqpqtKpoWVGK6siGeUWC8lQG6uqNAYrW6/KajXryqutGsu/M464NwcT9p2eVoqlCcTf
# data J7JI4sYc7RoolsbdZT7ge0tvwP6LdhgTIOX7lSPiKIurW8DFCkhLJWwMISS33z2aS26/cxRjCyRR
# data 8I/rxTp8XL0YAyBJqdv1Cjh6AGiIs8PYAWkHubNexGrCviNVwMUiSM8E3AfGIhrOroCLXZAwphFx
# data 8cywnYFraxAXWyGF3aWfdX52w3vWSfGddkhWP7uo8SyJjLftJBzf4GeHsRyS5C711vqNb+LzLHVM
# data +LHdM6ydaQvW4eCI3L6XYTubX3lRDpZEd6n3j37zL8bBkuwudnv97HIcLFnvYtdE2HfiCrmY9dSt
# data H9eL9BFQJGeHsWzzT9i1cPeBdmfA7sytO0OB4Wv+yfWxkIsnL4NdHBcT+88Xp195GAPfGgSd4Mf1
# data dvjZsXdNEb3wx+N7jZNRZRIKwIYisgLJj+w8XHlZXBrtkgLWL8UJUJZpOP9ZsMu+yzq/3TYWx8Eu
# data irrb/vB/B9Ras7FKk16psaq1/7vqyALMzMpieFYgn5Y1beaMnOE8Nn8q5GYRWdb/iQ6oxr+QLZP9
# data /xrPbF6wmKao27NWSBTMHN4Nfj8H1wvFbCbiHPBOUtCNh9Mv+sHFCwkZJgm33obXMPqDHD/Kp1ga
# data 1gv99tLh/XQcp6PusoY6FrIk5lYY6isGkSiGdoKb2Cdg60U9eo1XBpEohiR4aKZY/cg+Qt2570/w
# data 0yGtWnibXiIsDesevGKtuFtfBnF79zLQ+7fvFWgQ0vD9IY/h+gHfL/7E4a+3XSSPpJ893B/722cS
# data jp2I+X5Vpl5XnglxnF5nqK5JV5mrtJUZFmNGtr/P+p/xNcqI4XGV+kUEmI4jzX4F4DOHsYI709f8
# data 9HKgE+RO/X4/e1xAmQHlTQpIfxqQnhVQ3rYAvSSgPXkB6Y8Drs8K0DcE6KMCyl8RoC8LSL8aYD8m
# data QG8ISN8ISG8JSBcGlCcOSP8jIF0dkDb4pfFZUX1A+c8G2DcFpNMC7JMC0lsD7NcEpGcHpJMC+vuf
# data AXr/+Ynz48sA/R8C0kcC2vNQgH5/gL4pIL08oD1JAdefCrCnAuz/GtiegPQnAensgPJaA9KbAuxv
# data BeifCEj3BqTPBaS/CkjPDGh/QUD61cD5H6AfG9C+wgD7XwSkqwPSywKuHwjQHwzQvxWgnxiQ1gSk
# data Pw3wL/MCypMGpOcGroeAdFyAfVSAfnFAmpSWrqmCwzBGCNbSUlKhx8NzhV6tN1o0wI0mjYFYjOq1
# data GiuB47TatJ5oajTqdaSS1VjNBnWViZh0Jg1RGw0GjRrsdGsMKj1YmNcSqw6OyaWl+hqowEqqDeDr
# data 1xK9zmKFi6vWVujMxKxR6fVGNVGVG81MHVajXk9K4ahtJVWaKgjeMNNUDoWt0VhNcOhfqwODSrhm
# data LWdOKkFjwYQeijWZ1VY9XmqBNpeWasxmg7EUrFVWfARQrjNUkIpq0zSyzmIwmXUGayUxYY2Vpmoo
# data A2uEe6xk758pvhp0kM3eL9QD9RpN0Da22dVVKgvTDrXKosGuwDteUwUVq/EvZpSWY9XYco1hHZhV
# data QHPwliuYjmC6j7uu2qLXaEykEpVggX9TAwrRQXWzZpWuq7SoVYZKorIadfihJ4+rdExnYM3QRZXc
# data rVRWMO1UqdUak3WkEXCB8XGNmWkK5NWoSit1MES6DRrmjqAYuMEq4zoNc6GF6UpsEwycrlzNTY4q
# data lc5AKqH9RjN53KyzarCt2EbmgU5ptb5Ct67KWDGSMZyGIir0uLFPQ1GN0gyU1qihZExNxadGpdkZ
# data 00nh4uKC+aXTMnJGpJkj0rRppLR4xQOl0IOaNTiBzCsemK83GjQrVOV6Dau7q2YkJmB/MHb60Z+H
# data 5H4gCPwJjeAODXWHJugnr/mv9FRA+WzkVyNg1y36g5WT1odi1PVrARmJDNV++hidLhyjxt+N6IXE
# data ILi97scyehFp4PK2bH05CCOjN7g0e71g5HqM5fDZhpbjeo6bOG7leA3Hn+B4Lcef5vgzHH+e4/Uc
# data f4njDRz3+ijuWYqA4W2QjoUguAN5MP7eBzhs4teRT4b9BfkDhBwaosgYCC6PIIdg8z3kcN0x5HCH
# data HyCHgP0k8hDY15BDeHgKOfRoM/IwOPcjhx44ixziyIvII2GfQw4ddBk5BCJtyMFhdiAfDe1CDgHu
# data deSxcB/IIXi6hRxvBNo5Jg7uCzkE/hLk8YSEIU+AvkeeCP2PfDz4beT3EJKIHAZWhjwZYnbkEJgq
# data kKdAfIMcAvks5LC55CCfREgu8nsJuQ+5As4iyKG/lMinEFKEPBX8P3IIkpYiT4f4EHkGnAGQZxKy
# data GjkcSsuQT4X5gHwazAfkEAzokcOBx4R8OswH5DNgPiCfCfMBeS7MB+QQ/D6NfDbMB+RzYD4gvw/m
# data A/I8mA/I74f5gBw2t1eQzyNkB/ICQnYin0/ILuRKOAMhXwDjj5yG8UcOm/p7yItg/JEXw/gjh3PN
# data SeSLYPyRw+Z3CvkSGH/kJTD+yJfC+CN/EMYf+TIYf+TLYfyRQxAtyU93pVDELak93iZqTb8ian3t
# data SkTri62Snr9cUfbApvvxi/+657Pn/6XsOXZlWL7PT84BuaZw0DmcVvjpZH5ynJ8c5SdL/GTCyUkg
# data e323y8V0h++27rKffNFPPuMnn/KTT/rJx/zkI37yPj95p5/8ip/8kp/8vJ/8tJ/8hJ9sDbgHrZ+u
# data zE9e5Scv9ZOL/OR8PznXT87ykxV+ssxPjvOTo/xkiZ9M/GTv0G25x09u85Nbh+68tzN+ulN+8kk/
# data +ZiffMRP3ucn7/STX/GTX/KTn/eTn/aTn/CTrX6y3k+u8JNX+8kr/OTFfrLST77PT87xk9P85Al+
# data cqKfHOMnh/nJIj/51uBt+bqf3OEnX/aTL/rJZ/zkUyAnLqIUpndE9EZlOC25GL8wvqhGaV81Tuvz
# data fNEtkJmOL9GOLc6i1yt9npiurCZxr4TakXS8zZRP9aw7PorTSO7QkJ5fnAjjNP2dRHGhxf+q6e+T
# data E090UGQxuIw28JsK8Jm94Fe9IJf0kFCgCMGxR2nREerIJW/cDvGbjUrIE0qOiIoe9sK24nmly+d5
# data vrvZTZEVUEZM1mtXYmSvXRFmvdgqkNmccGL5PsmXSRX7fO3vgc1SfCZUFLwoeGGNcqNyg/KpAmGz
# data eNFXq4SOuEJTITkxBG25BfQy2BbhM6SikEU1ypCFG5UJ8RuU5yIp95tUcdSd15wB+2YgLVyzCq95
# data R7pIuhBLT6hZ2xQClikOyaKNyjjoxdpOn+eEL2gRJd+ojDdJjr8K1+XCdUq47lmQNwGddJIT85NG
# data e6lI0mQqvEchPrdZIWyWK6jm1YofWiiZqVDAXl9mKiwA+ygYL9iQPL/uJCkpZSddVHbUcdM7Ylqk
# data jWn6yEWUpuNnXLCBedZ17gArc2crfJo6ZTqfR98po32eRztzaJfT9E4QHU7H0GFNMtp0XE5PprNA
# data t6RTmBR83udZ1iXUilJ/aC7p8WV1Oweaxysvx7ucXqh5Us1E+l6ayvldk4Imk3yeuK60uGMFkmaf
# data 53pnjJdKE2qzvdFZdlHIGQXtPe7ztHVizpisRtF3Z644RV6qyumkFFHvhCzOPUHJnoBZcqCzqClo
# data UTDMvO+Zmbeti5L5PIrOqOPkhKidnSte2LuxxT5Pa6cyEe/iW5+cFtNTQYrvVMAdoLYoMQzSzT4x
# data LWc0YdBDqStRm+7qKcQeiqDH0g10Ha083KqdBxZ7OhRHz3hFO6bSSyE1obOnaYd2FkivdnzSlKJd
# data Sn/qhVDD09yBPflFB/bkZx3Yk590YBtOdqzVhjqoOWvLqJS9Zcfben7zOj1B2wz9FAlt83me7Qyi
# data c2kcKRH964IxX+1yzKIVkO7pMDn+VBBxbkbCrnFRXuq+jFRJC9Z6ueNQf21Pfoj3OCW75SSyfie0
# data e56Y3t/31COyJiILBw611AlrSKqnmaIfpYXQU11QC1F0t4jscfuE103zD/eRkraWUDs153Bfben3
# data X44uVjCr8eEOMdhdaB57UEhTySXXa5dh2/7VUQttUoL+pU5pcS5Yirwivc/zbidxBJnQQuTD+k7A
# data CN/vOw5zdSOs1xchpsK2GeQiesehCFp0kCSj7QpmhkV0rlWkn02mqYnhvdFkvzdqqc/zRkdsMZHj
# data 3dd3ipKSLpT0SCSCl8PdkiCSEiOfTAtt2fRpLwROnuvuWEhn0zIu3eE2yGfRWO4bnTIH8m2dMC9z
# data ZLTsEPYGRSSwJhRykiwCXXRnWhGVXAP3Y+qQlRHFA82Ti/HuN3UqisvK1itlMIY1nZOKd3CyuXNC
# data cSsn6zvlxTIVK1d2yorLOLmsM6l4Byc/3JlY3MrJKzrji2XlrLykU60tK7c43tSqHd9rlztSdPMd
# data al22401diuN73WhHyqNCR1ETWp53Y1vxPo51EFkUM9anIFb9HOhLoPNA3wJ9B+QE6gC6BuSdzK6B
# data 4VUb3jq8and2sKt2XcftVWs6jmu2HWaQtwT8heL+ZnlNCqxb2ZT+5pAp3ub0KSktKXRJDxVCJpQm
# data TaKNPWRhSY9UMtZLlWblud8OSQ07+3WvL0sqJyl73Fce83nGdOwoKGm/stExL+x8Uy+JHNUig1V2
# data vM37YuoUyQksi4Scde4ckMxPGycZCMpe5BYG/cNZUVDppoNcziDa6cSdpshBanIdZGLlIxlNVN49
# data 6c+fIDLwceApzrhZTzG6R0KELekZVHNpxrUWarrLOV9LTUUPF7Xkae045Sbl6wVx50ia5ATMYevr
# data BRFnFdpk6IV896omyaIQ8CM/MH7E0IF+ROSuIB1ORdm+MhP4k+YrrD85BGeFXGhNOKwEn+c/feAx
# data Ux5KVJV9vYIko9yyIpfxqRH0KOhtn+cv4G2+dhHhVDoO5lJr+1otkScqU7X6sviVpuMWGJUHkmK9
# data VElYk+AQ3ouBuZeYrITg4DM7e9OFVKrwXGka1bwpTdSSzIzZB76rzokpL3hFWZJF8hBRT6SI2r1R
# data mUU3rn7BK5YJ5QmPvOANAt9zzPclrLmBTGyvmA6jJXDtL93JtABW7fG23Py9ztx3YmjqPvQ3XT7w
# data wHNTm0KLWd165WVneOr1ZmnqtWZ5KuwnqcKW1cm4But8yTXIn/Rdccrh/BNxpOQ6eQy9ZDB4G+GT
# data z+0P7xVJBQey6JVekf0zL1maSi8E+x1uUVLwhSN9ZLP0PPpYXPNrfeFwBazEQuEhU6Gol5LkQ274
# data YCodBNfMo/Fqn2eLO5fzyst9eP+T2r9H71aCY/CrQzXF1EGYP9L1ylx6Kx3R2EB/680/dBo8899d
# data 1B6f56BP/uhSmtpeX2gslj+6XllfaOB4Fcf1HF/L8Uc5risOoiMbsdzTXskO8MlQu/xRLCmIPgqz
# data OLLZ7iWyckdZ8cM0a4Pe4nGwSgGrBrAaZbc4EmrUjlXgHUc1kpT1SoEN/IOfRTRn8SBYRI9YrPSz
# data wH5KufWmbiFdcC36MQXdUFi48E1dwTX5YxuUmHpTNw3Gs+DavY81FL4HrZI0N8DOkwreo4DJf/Ax
# data tKHk+cmstUD+4Ij0zoj0LicReQ4nUXL1iPTYiLR+RPqak0Y3LuGkmMZwRpJB+xT0BqXyhlGF+bGN
# data 2I50aEf8iCYVNLGNmCq4Ngo0VHI4rLhVru91WIL6UTHM9IZCBS1GP/3iB3BOfwvoY6BQWH9xQBl4
# data Zgcq5OR4ICHQv8CmKZKQNfjs5Z3x9AVdEJ3atFf3yRx1qugcleJWkQkYtwgGqOtrdVN0KUpbAXVO
# data mHLNmeZQPIrzTOHweZKG1oJmrcrlRE+gGiSKG82tMOs8Jb+l62ncNec3zymWyHHEV7e3HcV5OXvg
# data k6PmpGhYR/ajQb2S4ExmX3vbNTdZzIziPlfV4YbDuwoUJxT0yYTZyXImt91FHCcT1Em3UuPPliUG
# data z/B5XhgIxljLJdC+T383bgyUF9n/1MA0bwIhwbFn0udQqdHn8Mo32qhWWerHZ4lMyPQSUXzVgvl6
# data V67yC6eCPuU87SLgoya5hFpqO2lc7k3NknqpOQ8uONNCUuas/L1jLrOiy1xFjnkJKG0YgKjF9AlE
# data y5TsjBNzygf6nALwizedX0wkpHsCs3eXbKGfoaPo2cX7+yY+WXL9A7PPQ1yiJMEFAdQW74Kd1DV9
# data oejgfJrUb1CWXJc9hq1a5qJy869tSmkokIAHFlzAXeyUKxxKwLYrirEctLvYJk7qujAJdt4hz7Xu
# data IDqrCdvxrgt1ZW3fQWzj8yxsq6NL2ls3ji+aSuN+/bLrPHiKS179jn7lk004FrI2MeMraZd4/nct
# data 85iePtJGFH9tPu/82hWUQk2x9BJKeGHrgo1uIRV6frIuixZudWkFWx+koddSvnZRKeCt29K134AP
# data LaiVkHlbJOTPcP9PA/0SqIrpC0/JdvA3WYe+dUX8RkRH2cfQxPYsPQp6OSO1v/ldR3bNUQeRDXl6
# data ut/rpSIf7yXC6Asfjs1fcHRexIVF9DT6QYhOmNErgfjw/WlLNimdTvy87JyoTT+q1m5OXXhWBnf8
# data VL+YiTMb+0mvb7a2LB5mBUmd14L3WN+/q6wI+PP9bWWrgD/Tn6JNLVNrFSoq+yNX0G8mlqnLUlrb
# data tMX0kGdJt+KoVvsgSKe6ydFd2qkgKbvPNmXoHoL+GvLc361owv45WiA5UbAgrBnzDN1Y6iP9WJZC
# data RewQt6a8WcbOuXTtXidlG/Jc76bsAu0yb0rWs+B9DkKf/SqFkM0p7HzZ37flkbpDQfUSOocZ12nd
# data Yroe+iVq35Cnontnb2JIMI7nhik07MsPyqDO2d25zLhXtoXDtRRTV0qNdM6Ft8elis4mLyzoF/5w
# data Ifjq14kQDxUxp4mcts+hLw/RIcmLvKJQaga2adXh4AzipZ673rLCGxYG82SAUjwFO/NjMA7CC78p
# data 2OCmhCfPr/BKQHfgZnD9Cq8IpN03g+3xNWTKn5tJPZGfdgneFW0LaljhjUlb4U1MxKh2jzM4Y1fL
# data GecNn28wdTJ7j7W0e9H+G5fD25dsVLaDl8AzqdQ2bmLbok3KzXCCDLU54WQXZvtwgeQCzsaXB2qP
# data CmThcAXe20OwNkvanxNJt4f2UtI4OgT6tKYrt6l5QeS3i5VrtF/RkB/a6gzbHtIw5NF3yUDTB5pK
# data ba8zlMkr7yKKjpbmBe2QW6Yd8nRBH3/vdCeVXG99bF1qFq04MW7ikOel7o8Xhvd11GRDT4+BHSSf
# data Jn+YC6OwpfuvC4fzwvt+XUb+APV3H/fLa2HyDN1NkKdP3qCU0Ziu7KZyH1U0nt3DrN98GLlbXYd6
# data SWjQhaDkIU9Mt8yxCvLOdhPZb53TD+J9F/bLmjDvi25Kttm5USuU4S5HFNdbBrQNhUe14bY52ihb
# data SL2iKdzeUBgFd/bLrqtOW/E0moJ19LvujbpRNmGS1CY8H9IwCizczvC+dywQXdF6+ZAnqxvODvL9
# data Xi3U/usunEl018MH5sKVm7qlDQY5zve47jiHFMp9vvtbp7RBApZ0N1H0tTy9GHehJ2B+xnQl05Fw
# data TRRwAfCwrk3gA4c8pq7QeolDWLO8aeNiUfITSiw/qjvUThQYxYbaSq5vsKydn2izwkiPt8n3Rtty
# data WqPtVLK0MY6OL6PkD5clNmLpRJH2rbRhCsTgmApOSr4w4YBkgjiFvBQjp5JPuyZMzwbN853kpXv2
# data xUJONvivIc/TnSJ5MkgT4YSe55XBiWB+EpzTSmK/Qu2k7vH28VqS/nHz3F1Dns868Q4Tu9k+Gu7J
# data 9ztnOimIDFd75VqKDqvH8YjzBtFxjjDQbug870zRQjSXHNZ4yRuzFahuG928gkqJtAWlnHbFTxXC
# data Z5zwpnLuIq9y7gMblbG2uYueVJ52jSEblRH1Mbb3If4QNDeCBwg9GmGX7U7eQyacdk1ShpXFlCle
# data Iqn5PadqKXnaNpKStl8CJ7VcOt02aZ/P47ipaEpvjHcka7FFe25iv+72HXFKk5diD3eJaImDpAhN
# data InkxjTk7u7KapL0iYYRN5KBy3qD/5gyWz2M0L3fFgSZYGGPrdYZADZj3fFfZUWlviDDW5uR8OZ77
# data 1skJuZEM8QTwaiA10FVItwKdB/oH0Oc9Pt8PMkLWAn1xkSKee+AsBZQHdIPjeogCltLo1VYxdUuE
# data Y2yHndriYC53CdeisbZdTvVIbgGXG2f7o7O0OIrLze1SQG4UGfK80jmuvt75UHEIp5nCaEJAU98Z
# data X/+Uc0WxlNMkMRop8XnuvZlQv865ZEQTxWmGPG1wztc5i0daKoIZuPm66iC0FrRnOyPrH3ZGNPg8
# data Lw4QxdzrGQcj7ZN3PV32gYsoExzgDVQ+T+KgYEJ4b0MIeDVJ2n6ZfbQtvHen9FOvqHb6rrVlkfaP
# data XIIZCfApyo23f+QlO2CveOYjr6w+yDbOLrbF2UW2sXahbYxdYIu1U7YYO7FFNIbaQ7YH/97nGdfv
# data 1j3nSKQj7XOO4ni9OzQaZmNORzJ8ZnWkvUTSNl+/euBe++WrWU37dJ/cp0576QSZQE246qTSLjfn
# data KATNM3MpRfDZc3AiSmmaZacmhDQ0FMK+NOFrZyrcCUn9qhn8Vzl7J68NnHL2JxHSCXQJqAXoE6D3
# data gHYDNSax/lxMz1u0vy/5yUte8vpGZX5JBN2vFNo2K+9fhJ4dov1DG5Ui232w0sW2vQtmMT59n5co
# data KppzF0r3B+9bTmPsMwYidvSTX3ZMht2JpJx0kew3Yf1abwng7tJ9ouQgiNKHPB0dRDGvZcrCDUq1
# data lmTMbcEnD5OLyNZZNPqdl9y4D+9x47q4dwif5iQzUdPPvKm1uGsIcdcIQe/7S3du0+4FUedzYM/4
# data nNkzDjnF21GzzK0ATR9o8KlVj1PE5NJuonC37F7ggny1VmC77AyDNhxzhkH9f3EKZJ86dyZCfA2k
# data GU+IEehFkF8GCgNZDDQa6DlIP5vI9tvuQ+H1wVtjaIiD58ggBgpJ9TZ/WxwqlzEzr6gDfX1+z8E6
# data UW+oML4mkaayh58rzEnG+4tnnjXltaAs6RC5iWSXWyTIY3QrOoJBR3rq654uID0v1FEJmHvPkKS+
# data JnGXm1BDnnFDIfUS6Nm/D0rrcVf8cFBqD6vHE9bxYmkDtkDbkdV0tDiMkcs7RPRSB9rfag9pmMzE
# data YRA3vF9Ln3SKDxsT38axlq6kv6I3KkfZDi067Y3bsVEZbTsAoz7aNqfmuSb0eKSntxbLON+ONZ5t
# data xzadaVfQ3zjfKtmsvOick4z++YA7tL7m8F8TUP54MKp+yFM9OGp7sDwY0n9x5x71jod9fTCYjuJi
# data R5JKet6vDW6YBfrrg3jXh2ux5F3tWMLLgxBtQm072mH3Acv9tffQ1Mx3nKjTuyn6c2f0drEcU/Vu
# data U1MNlH3/oLAmmM5M/b4F59vTTCmWQTF9wTl6u4Sx3OCupXc1BTM+4d7BIY9vCKOlSCZaevxCPk1N
# data Al/aHuUODS10t1qCbH9xkoxjLVXFeDX25sMwl460sNcHD6Yl451NcxNHYWIuHUxTWXNqcD4k7I7Y
# data KtwavztyK0kRbB2755fF4b0VIaddY7PDe8skp13jstfDjpKQnUsn7oVTfD0+yTvtikmhen7f/y1w
# data gSLiYsT2XIjWI7efdlFbS4rRYr2S6vlVv0Cx2WM9GGdXpwZfXJCaf01vPnui5Hp/+WhlnO2SN24r
# data eq/EgzeVD3lFzDgsbKdgPs1qlvRSkvd6wyKvtZBJy50lPZR0qZOaBKNde5he5JwFoyhxBtuDGkla
# data HOzzwbbQXl/26PnSlrymbFgtUnvw9nAYi/ZbA1en0B7nk00ZkEuliGxB4PPCwNcFb5fawxvQZ/g8
# data V262gVW3M+61/GsOy2sFmz0JB7/1rq7H52KbPbEHm3rviZzrGXUwRp4C+/gn7ePs99jG74q3/8c1
# data /eNJtgT7eNtpl6xBDj6lp13W3mohipMn7BABl7R/bw6yf3JiNB1k673KzOUXTbAm++HYeB3oc6BP
# data OXpyLCF/i4f4HOiXQNu+pMifYwn5CvKPj2WfzyYyJ2fcs39bC2dlTx4dfnht0rXV4VNkzdIpSc2h
# data 6ePOzS0Wy7OYsV/d/l7TFFqWjH6qtr3MIRw/Xbm3QHKWysIZu6O3Qni4r38z+XKHKpfGJ6/j6X84
# data v9d+2PSmlqT2NWeAf2DLyW0nis6WycxZJPuWmBbQZ1yE8nm+HMRZO8V1yRmefvlcSnE4Zy8D+4st
# data Qb3hwsfGNdDPFYi/HO2lUmXgTUKm3GiOLw6S5zN2Ye1xh+NGUkHtrY7YkdSQa5djNNwJm/K6TI4o
# data 2HfZVI8r1xFRHMel4KyueKtFmPK9itzbCLFEXxwhS4GeAtIBlQP9AmgF0GKgojjWJ1IpZOL+vnGP
# data BNMvHHqG3k2n0XvoaIgWSYoEIqtImzBlFMzP+2bH/n6jMgak3NmnXaErIaYCOWt2yO/R21zyKmZv
# data VEYBnwBcClwGPBx4IvAxtuMFH1xLqGP9UegW9A0axmuIt4yyX/LeGkfNiWqITB1lV5zA2iLtsGLm
# data JKVGQhpbABFJG/rl83WxjD/5po6kxcDaIaPhRCaUNL7dV2v8oOeLusaCZzBXLtl2ybtvXATjRSe0
# data HXJc8u7kUkltNZBq4FJj2vIhVc+lopg6jtWF2jdC7hPjJPI4pl+PuTD/UF0otPoP/SjvqQtjbFaP
# data 2OxhbF6tw0j1V4xNQ10MyJv7xcyOsrVu0l48u08iSw8q6uPocLinpwbnMhFkTxucSSRxJ2BlS3Yv
# data yO8x1N2zl0yS7blnd1KZbG9S2aS9CdoxtjiwjPBhn2nr8NSEUcittkveiwrT3jhblJ3dz4ktrmHy
# data /tF2iKpAd1IR3veUehyjJTbUj7aPw72gLRqiIVJ5oCzBEbcdT7Ibvbg75Azcs0e2d2x9tDZBG7JN
# data asOW/60uiJ6+l8igRxqoez90EXJT2VA26Pmm+8OxCbbJe2vp8drpe+NhpMtyNyoTbSQ9v+dAXXjf
# data FxApkJ6wLeG9Z0JmNuXRl7zKuCKmr4IHz7rIfxRBTk4cNX0OvQxyJb0SyZBHMbiUHvT8ujsXPrd0
# data Hyi43DL9jz3frfJOPHSASLevgtz7u/Ob1iYeLRCfp5VmbdS28TQ1vflqOKPL6s5idELQfcNEEWOY
# data /Al++Wa4r8vOS94Pxq6CWgc9Y+7Qjd72Deh2cTrJHbrQbZ+Arp7T9Xf568K2vQ+6Gk7XcYcuYts+
# data 0JVxun/eoYvZ9iroijhdc9dS0I21HS0IAq1JO+hp6x5VP9b+PNgoOJu/dBVxNmLO5pvuyPoOsJBw
# data Fvu6nml6NPH9ggjQj62XbDPBaVs3QCkkjbBTUmPtmRdiaUm9Gq64OIa94qUuE9Om0PPo3eecpZVL
# data 94ynH9MWeCdHhUDk9gDYHuFsN3XVw7zfxaXWdZkgtYNLmbramqgJM5xQvi3bSaXE2rKc0fUZTlyn
# data aVdZfzLt6s+9E3fkJeM4W7uD4OS0ZUFIC+5P5KZggowOBz8UzuwO+LQ4vCHsxNzkSXAG/v3An9xS
# data aimM9pBn3U2KrqXxmoMD+VCOoSu8IS8ZV8+Qp24gvOGxxCHPGwMPXcVZNKObotNbH/LOIbMgldSF
# data 62fZrzHyPLzgh5YQ98ehuNPef7PYO4NADDEDfPzNz70iEt8wCKcgmMvNxsQ5NSR17vUnD+RnzL2+
# data 4QDGSzhvcF2fbmYjpvSb8RAxXfTmQVSB84Yo/tn8m4KLX9ZCTJ1LSyBmGvKc9gbTGNN+6q2lscTT
# data zZe82thcpuf0cMVHLeBPYvOZdAWkj7c8Bb3xhW6P8+f0cRgB5Vtk0tjX+pV/9ntCKLpQvyCh0ewW
# data Ch84r9PiCs64SRSFzV/DXo6/A1AyvwMgU5TNxTSuhFc7zzqk9gsOfH4kObGIbmRyd3Y9BDvZ+Hoc
# data E7o7/+j4xnivIEp1OHOyqPlhJUTK92Wmjm/ZQie1fkZfdbq0y72zyXjboKems94x3i7tpaRvQ19m
# data NoGXjYln/eoAuTdx+9cuYUo8tClvIF37w5XzeDdql3Mb3e98lvY6Sebc61EHpkMUIfSOhd5+thP6
# data Q1QDdx/WhfNCWLMISlxtFSVvVmKP7+nC5xj3g9dYzFh5O2sZz1q0haSRHlIH+xKcAc9Io+z6ZGLb
# data oBxtx/up7MInQORaT20kpIW9wtCH0I/eDE5KOQ9rRoQ9XEznX/NFY5lvdEKJP5yvDYGYbdDzdFdw
# data 0vrzJT1hkoJrUSbUPsSc2Lu970FEBrF+z99qiaLnQi/EiIckYxpx7EjKaVdadgZ497/1dxTn0zGN
# data zA7S314c0cju0u/2h9pTHc7ieJpNH+gPg/RlSKftwvSf+tMd/yqewqVe629lSh/FXI2thbXQf7E4
# data kknv7ju+dsjzQv+5YglX+m/6/1Ecy8l1/V8XR3Pyxv6z4BHxCdLncP4d9FzruOAlWcxv0ks+6Gmo
# data xXU014f9vLTrodb5LThXBj2CLjEd5cDcLzo+LBIkYx893ClKirwwGfK6Oig49wx62jsEDL/aIUgT
# data fItSRpcQ1jKVM+iZ0pWfdrPlnUVpu4vov3pJ/UblorK34XzyXFmU/fMyB0ihqtH2RaqDmMd8fq4i
# data KaHl4Fs6N8v+5oR7D/kURoPIi+lcpg6iOHFj+kFYM534O+FrzRlOzMk7CH1TEWLfee2Vn8PZXyKj
# data N5ZF24+WxdoHyiT2OVDm36GUv7vE2X93BWcPeZZ70RNMqVMzT/jOQMuIYn1zEdSwroOaEG3PdqTa
# data UxzfuuKicc2eGVCAZnZHOMzTfUP5dHarSL6rV0Hh2n/Di08rSg+e9ZKoZcyTsO3ep2jMW3lwd9+x
# data R7Fntw1RKRK4QgZXfOYic7AUtCg8eN5FnpXYly/I+lI4Ae9vWyfWJGJqenxo8i7wuEMhIN9yS+HT
# data 66668n4fKf2KVmCc84ti+mGmV37FlCY7iD4zpOVhuph5GrnSG8eMnbbzjHOPO1SK0delFsz5ZSdY
# data inw3NAf/DnEu3r9kx1O0pKm58Enn9L3BEH9REKfL6FH20y7R8jA4J4TaBbYI5tnImEZiw+d/L9ws
# data 10XVr6LrC5sLsd/Ou2/pSNqmliiI0DZff+TgMb9nIT9z9kH8/i3QEaAPgWLGEHIBYvkrwO1As7j4
# data /j+BpkP6+RhCtEAfA70LtHk0Ib+DfB3Qz4AskJ4I14yOZV9S0w02F4E+AzoM9AKQGcgEtBZoGdg7
# data w+GcAfSbaEJSowh5PZKQNJC/Bn51FCEngd4D+jPQEaBDQPuBdnF8L9ABLr8Frt8OdA3K6wbqBdoM
# data 6RM3vjuQtg/81hiSgs8U2Ccq0Fte8FtjxjSyzxm2QSp/DCvXgpzLyRtAzuJkK8gKTjaALONkLchx
# data Y0ZxJb0IqagxkVzqGW+lI7tmuSMLxqNgMAv8pzd2Gs3qVoFlx0QZ+M+O2A1KzCmBnMuxMdy1RZA6
# data G8vKM0Bu5uQskD/h5Ckgf8DJE0B+j5OTQD7EyXEg74qN4Eqd6w2FtXTJ+0psPNeOGG+YPW0f5j0/
# data kif1Tod0bewULi3w4irY0o6r4Pqtnb0KMuh5113jQN/SAekwSF+7hevC1C5toCaAN2j3eVqP7uyV
# data EfADmkHPDne+462+4xoFRlFuLXxedl+CXVQmRh92vj2I3gE7zGjooSjNJsj5nVuYFGGLOA/XVL7V
# data d0yTBVeccmN89Yn7IlzXU7FJ6XbOaQH9GtBXRCZTskHPEjec9cFG204llwGvaMfUIXcNfO5zy+Bz
# data jxvz/+SG/hFRjP98v12UJL4gSIar2/F+GkDXkINnyoyyjcq1ZRBj5mxU7gX+PHB3GUlJVT1+hWvX
# data mreuvbIS27aJqWODGz36oEfabtLCSTR60POLoVoaW21wY9k/u0VSIM7P3lv2HvM/ArB1Ze7pu7DH
# data im5FNERCKza139sKlm4F/YMTd+jT3rTacNubfcfUo2yj7OBlloVvj8P7cYmSgs7D3bWj3+1tpibQ
# data rTNbRtmn74/TYukXmwc909w4bgm3oJxKIv/TtY7l4+n4sogGIsf9QgKnYRGUUN/O/m+eFU1okaD9
# data 8IdgubBnszB+fswJagIB7zt5/3zHn66dWm7Xsj4YT9fRNxX041ewpvweVV24/c1rrzx8Hp+pKg/3
# data yUqCzwknTID5cK19OvjM8wP1zvDtchrlZ4ZamOdh4Gmr59B/7xVSn8X9viDyLMoUIz93LpHGc7l0
# data iqelvEY65XqLICWilc0Ln+Jk8i63PFwTPuW7lkaQ/9kiSomyfZ8wDnxvJMRBGdDLT9FBdJhN2ipN
# data xrUX1F5H9zieTghNSz4LEXTQy7C/4BOU7pZvXZGjc+lxyqr4Wcop2CeuMPtnXtHSijnBXnG9OnXy
# data WYzIRK7/cGI537hEdKhi/LnR2/FJBvh/144mOfMcY9CT2G5yCMZPHfdsgfQslTXoUbaH2Xf0Vgje
# data 7uvfnHtCCK3BGk+0TFKecEaDT17bEmv/0PHiotXgAe57Y6My0va7Rf1KPLO/wPQPfsbYnl+Ep3X8
# data HGtLgSh1ZQu251hbmB3/h8LcG6KDTzok9r0FPti7ptCzaFwFyYO4+3gOhNpn1KcqQ20YiX93VcrE
# data BFtcQXSWgyRIWqyJWN4PLUedmP+oq8dBen2zYrwhWeGpcSfq6Kbe0Mjoc6HyeTTqn3aVNRUz0uaB
# data kO11EJ9OhkgxaZDZodtIxj9aUEe7RMqvYHU+Xbea9iq/cLJ1FrlqaYUjKCE8Q3JW0kuJGpkas6Al
# data 4Yrcc5Hbw+WYXuaqOSrqDRe+Pm77j57MRG0PkmNN+a6ow6M5ebar1RHDyTmuQ44xMCYoZ7hqHWO3
# data hzCywrXUESd/kEZZ7pI5cLYeb8lRPuTEXoznenHzjd0HSq+G2iWNKdBbtoK5N14/gLMV+3LjLfwd
# data x/wDJVdD3J+HXoCTyC3PUDfGEB39eC7xed5uKogg5H6g2UD5HJ8JlA00lUtnANEhhNwLXAGUCbQK
# data yAH0MdBVoFtAkbD3JXJ0D1BPKOyrQD4pIVuBz+DKnAbUK4H9OpiQaOBu4B1AnUBdHB0KgjI9NSdg
# data /r4Hnvm9iCPCd4R7lnlFCdS2W56T3YJDj3hFbvy/VBFHHn9HRAe/mtvE/n9H/G29KR81JKMP/MjD
# data bSELKRj9Dcpbnl8yJ632ZsmeqTSWs6NbRKOX2dX2Lyc58ccQ9jsc+P0N/NZVHvdemVCOR3F8Esen
# data c1zI8SCOx3A8guPhHJ/I8WiOKzgu4Hgcx0M4LuX43d5RMVtmrLbKjJUy/Naheb2UhEuZb85Vm5mv
# data 0eUQlErX6I3lKn0p88Ii/wy1XqMyVJvYPI3Kst7PhEmaNfjFyNvpH18AevyG4+0Mk8ZcaTRXsTkW
# data /Ppmqcpk0hgq/HPw24ClKr2ezGO+fDhbNtHCiemLVYY11ao1mtmyDdr0+UvSNmjnPJaXlTErTWNg
# data hFxi0ajT1dr0atVsmbzQaFyj18jmM10in7MuTz41e6o8TSZncnTVVf55S4zW0nmyArPKUMFkT8uR
# data 3y4svcpYrtNDtXOz/DJNepUVbweq+rnOUGF83CIny0FLY+enKzUWaLumymRd75f7gLECilEbzRa/
# data zOU6q4a5zWWaSo1ZY2bkErNujc7AiPONxrU61uIB4wadXq/KnJ6RJVNwtcqWrJBNzcrImiODjBk5
# data c2Q1M3Imy+aZTHrNzzXli3TWzOnZMzOyZ8gUi4pWPLA4TabXrdXICjXqtcbJXO9kQi9kZOGPbLmq
# data UmXWcZcQrdVqsszOzCQTLRkT9RXkcQgzl2isFrXKpJEVrVixVMY2TkZD/0hJxkRLyIplKxeEjHC9
# data vgITEy1SkmmtMmXqa7JmpBvx+7ua9Kpqi05NKjSVqmq9lVhUMHGNzF0TmBV6HftN28xHLUZDmgxf
# data pZUJPa4DeUrmFJIJPZdpsegz1Rqz1ZKpVqWjoKvEqzSWDLXZStLTLfjtUmBWyEvHLwmnp+sq9Bq4
# data mUx1ZTrcEvPlX0hNtKQ/qjJnWGusfqlhJWuK39cly5cvLp2/YNmKUrp48QICczaP+4psHs6LUqwv
# data j5jZUcwj7M3kETXTRXnDX2wuxa/2wtLMI1WqGibBSuXroeV5BO+3FHpofR6ptmhKoSV5pMJYvR66
# data xbiWGIwGDdEbVRWaCrgbqNxYbcCvSkPFEy0yNAbGVmjJm7ihWsaZ5OEIwIJMZ3WzwRmEyObg5xwo
# data Hb+Tm0dMKquWaUo6rLE8oqkx6czYookV6ROzLekTK2QTK2Yz/wjK2RaZfxbOhky8R6vGYE3H7wvP
# data JroqKCmTrNNVaIyZRFVdoQNWCSaZhBlQrbVKf8dgG9VWaKPFataoqkhmtcWcWa4zZKJ3gLtlP7nu
# data BYmbLDDAsJS4sea+sZyeznV2OtfZkIM3xnyPnBWZ7gYZX5aGRWsMalickIEDgFN0PcgGI04FENZq
# data NCaVXrdOw85Tpja12WixsCL2Jpkjg+kCHU0Wr8qaUTp/5bLFpQXFS0imyWyEuarRV2ZqajQks0Kz
# data LtNQDQ7OojFDedOmMxMJx4ebS+xQcdMJE8MzCmVuUqHIzStWvHNqwVqV3p5eIyl2isG0kPpNs4mg
# data HJ5pKKfI/HcRKbZOlieTE7gNqxGlPMYryKVEZ1qXA58Gtb66Ala/BXyAwQpca3w8nfmC90jDhocB
# data Lh9uDJM1nFarcPky1UBTzDgBDWxSq4G5bkZxeD/4UdZ/vS9AW29f5LdHrL5zk1iNrn81bgmrYU9Y
# data PbJRBOb7bRacalrOavndK/HbO37C4PY+snp4Iwko7K67yk9Y3N5hfsJgeLe5Qz2y8/jlDe9AflnD
# data OxFJf4xdYpW6NSQdhozpfP9pI1ujscpYDyxbXrxigYxZvsyWsbwUVobsFxAawIq3PCJ7QoYOutri
# data by7FVx0QNp8sVBkIrSknD8BKnGcyA19PFlYbgCBIqF4DO6mJlKitZIlxHVFq1CRr6rTsnOkzZubO
# data mlcwX7mAxvfh/DeL01Z/4ttM+b3PLYp7Bwy+44j4vc9wWI8vUdoUP/QZrSwhG+XoXOWz5RWacnma
# data 3GhhRZ3KACl83wOkWddkNRr1ai349vRylUUDWu6dlWAwcyYkVWa1Fnpcba0240WqqooZOfIn+TeX
# data 8uDBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODB
# data gwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcP
# data Hjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx4
# data 8ODBgwcPHjx48ODBgwcPHjx48ODBgwcPHjx4/DReH02ICmh9MSFPAtUB/Qrot0AvAG0F+j3QdqA/
# data Ar0O9BYQBdeqBSw3cLwGeBhwZQQh4cAl+YSMA14xSJEE4CKgeCAtpBO5dN+Qz3gELhaDnBhMSBDw
# data U5CWAv8eygsFHgUUy7VXCLRziCKgIib4iAE+Cmgs0JlQVk4DHg18F9BobAdQEscHfD4jFC8ZAr4P
# data KvEBxzJ7gGOl/cCj/o3+e2WQGpGXRvD0v0KBGB99WxbBSBfOnz9bplBqynUqg2zqtIycjKz06ZM5
# data icybBmYqjapcRygFiOKZ6fNIkDR4noQKEUhF0aLRVAwVS40VxlHjqHhBIiWnSIZFa7GarapykmEw
# data WjUZawzVGeXVOn1Fuq6CZOgMVo3ZRJhcrcqiJRkV6w2W9VUst5pZzTqN2aIzGu5IlILOrNGjHSuY
# data 9FYsTwefVk0NfFZCAlTGCpVVRTLmLXsgQ1Ojq6ghGRptaaVZVaXhWjSvoDjdqlrDpUwq9VrVGg1b
# data VKnKbFatZ4salrE4pkKzkWmlqkqnhpYZrayKZJRbLCRDbayq0hisbL0qq9WsK6+2aiz/jr/A9QjL
# data lFl/VoqlCcR/vFjgeqM4uwaKpXF+dsOrZhLQDVhzaId+ACnOrxwRR1lc3QLOPyAtFbN+Q8jZ4LrN
# data 5dICzp8goR8JrBdcE7P2GZWUpT1+9Qo4egBoiLNDf4FUS+6sF7EaKIS7Bv0P0q6A+0D/o+HsCjh/
# data hYR+TMT5sGE7A9fWIM6fIoXdpZ91fnbD6+mU8E47JKufXWI0Sx3pPy5vg58d+m+G7lJvrd/4RuWz
# data dJ/0x3bPsHamLcAXL2QJywsLsLP5lbdiIUuiu9T7R7/5t2ohS7K72O31s6tZyJL1LnZNQBHcWOI+
# data VTH443qRPgKK5Oxw/9L+hF0Ldx9opwc7/SA7dwPr/SfXx0JuD3kF7CTcPug/X5x+5eG+t3MI5hr1
# data 43o7/OzYu6buOm7XuHKFDBcA3d3Ow5U33Ha0SwpYvxQnQFkmMrKeKZJ9l3V+u20sHoKcKOrHdjx4
# data 8ODBgwcPHjz+/8X/AKEjnPAAMAcA
# LX06-MUSIC-PAYLOAD-END
