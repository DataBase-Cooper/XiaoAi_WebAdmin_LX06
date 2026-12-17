#!/bin/sh
# LX06-LOG-NAME: 网络搜索
# LX06-SCRIPT-VERSION: @VERSION@
# LX06-RUN: root
# LX06-MCP-TOOL: self.news.search
# LX06-MCP-DESCRIPTION: 查天气、时间、农历、新闻或资料。播放、我要听、来一首等点歌指令只交音乐，禁止用歌名查询。query 填原话。
# LX06-OFFICIAL-MCP: news
# LX06-MCP-CHANNEL-WORDS: @CHANNEL_WORDS@
# LX06-EXTENSION-BEGIN
# @SCHEMA@
# LX06-EXTENSION-END
set -eu
umask 077

SETTINGS=/usr/lib/lx06/script-settings
TOOL=/usr/bin/lx06-model-tool
APP=/data/lx06/apps/news_mcp.sh

@WEB_EMIT@

@CALENDAR_EMIT@

helper_path() (
    local name=$1 expected=$2 emit=$3 root=/tmp/lx06-network-search dir tmp
    mkdir -m 700 "$root" 2>/dev/null || :
    [ -d "$root" ] && [ -O "$root" ] && [ ! -L "$root" ] || exit 1
    dir=$root/$expected
    mkdir -m 700 "$dir" 2>/dev/null || :
    [ -d "$dir" ] && [ -O "$dir" ] && [ ! -L "$dir" ] || exit 1
    if [ ! -x "$dir/$name" ]; then
        tmp=$(mktemp "$dir/.helper.XXXXXX") || exit 1
        trap "rm -f '$tmp'" EXIT
        "$emit" | gzip -dc >"$tmp" || exit 1
        printf '%s  %s\n' "$expected" "$tmp" | sha256sum -c - >/dev/null || exit 1
        chmod 700 "$tmp" && mv -f "$tmp" "$dir/$name" || exit 1
    fi
    [ -f "$dir/$name" ] && [ -O "$dir/$name" ] && [ ! -L "$dir/$name" ] || exit 1
    printf '%s\n' "$dir/$name"
)

# Keep in sync with lx06_music_request in runtime/common/music-weather.h.
# Reject the original playback command before reading cache or starting a lookup.
music_request() {
    local text=$1
    case "$text" in
        小爱同学*|麻烦*|请*|帮我*|给我*|嗯*|哦*|呃*|，*|。*|、*|！*|？*|[[:space:],!?]*)
            text=$(printf '%s' "$text" | sed -E 's/^(小爱同学|麻烦|请|帮我|给我|嗯|哦|呃|，|。|、|！|？|[[:space:],!?])+//');;
    esac
    case "$text" in
        抖音*|[Bb]站*|哔哩哔哩*|视频*)
            printf '%s' "$text" | grep -Eq '^((抖音|[Bb]站|哔哩哔哩)[[:space:]]*(搜索|播放)|视频[[:space:]]*搜索)'
            return $?;;
        听说*) return 1;;
        播放*|放一首*|放首*|来一首*|来首*|点一首*|点首*|我要听*|我想听*|想听*|要听*|听*|放一下*|放一曲*|来一曲*|播一首*|播首*|随便播放*|随便放*|随机播放*|放点*|放些*|开点*|来点*|来些*) return 0;;
        *) return 1;;
    esac
}

if [ "${1:-}" = --mcp-match ] && [ "$#" -eq 2 ] && music_request "$2"; then exit 1; fi

@CHANNEL_MATCHER@

# Lease the script player's PCM gain only. Normal official music, the
# user's master control and the assistant's output stay untouched.
news_focus() (
    dir=/tmp/lx06-online-music
    [ -d "$dir" ] && [ -O "$dir" ] && [ ! -L "$dir" ] && [ -f "$dir/public-slot" ] || exit 0
    read -r tick _ </proc/uptime || exit 0
    temp=$(mktemp "$dir/.reply.XXXXXX") || exit 0
    printf '%s %s\n' "${tick%%.*}" "$1" >"$temp" && mv -f "$temp" "$dir/pcm-reply-focus" || rm -f "$temp"
)
@OFFICIAL_STREAM@

official_reply() {
    local text bytes seconds
    news_focus 8
    official_speech "$1" || { printf '[错误] 小爱播报请求失败，未重复发送。\n' >&2; return 1; }
    # BusyBox measures the UTF-8 reply in bytes. Use a bounded fallback
    # when playback outlasts the ready event. No writes to the system volume.
    bytes=$(printf '%s' "$1" | wc -c)
    seconds=$((2 + bytes / 13))
    [ "$seconds" -lt 80 ] || seconds=80
    news_focus "$seconds"
}

quote() { printf '%s' "$1" | "$TOOL" quote; }

query_helper() (
    local trace log_dir=/tmp/lx06-keeper-logs line size status=0
    local log=$log_dir/news_mcp.sh.log
    if ! trace=$(mktemp /tmp/lx06-network-cache-log.XXXXXX); then
        "$@"
        exit $?
    fi
    trap "rm -f '$trace'" EXIT
    LX06_NETWORK_SEARCH_TRACE=1 "$@" 2>"$trace" || status=$?
    if [ -s "$trace" ]; then
        (
            mkdir -m 700 "/tmp/lx06-keeper-logs" 2>/dev/null || :
            [ -d "$log_dir" ] && [ -O "$log_dir" ] && [ ! -L "$log_dir" ] || exit 0
            [ ! -L "$log" ] || exit 0
            if [ -e "$log" ]; then
                [ -f "$log" ] && [ -O "$log" ] || exit 0
                size=$(wc -c <"$log") || size=0
                [ "$size" -le 60000 ] || mv -f "$log" "$log.1" || exit 0
            fi
            while IFS= read -r line; do
                case "$line" in
                    'LX06_CACHE_TRACE '*) printf '%s [信息] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "${line#LX06_CACHE_TRACE }";;
                esac
            done <"$trace" >>"$log"
        ) 2>/dev/null || :
    fi
    exit "$status"
)

# Topical news takes priority when the subject itself mentions weather or a
# holiday. Plain forecast and date questions go to their dedicated providers.
search_kind() {
    case "$1" in
        *新闻*|*头条*|*热点*|*热搜*|*要闻*|*最新消息*) printf 'news\n';;
        *营业时间*|*开放时间*|*开放日期*|*开馆*|*闭馆*|*上映*|*开售*|*发售*|*比赛时间*|*航班*|*车次*) printf 'news\n';;
        *天气*|*气温*|*下雨*|*降雨*|*下雪*|*降雪*|*带伞*|*打伞*|*降温*|*冷不冷*|*热不热*|*几度*|*多少度*) printf 'weather\n';;
        *几点*|*报时*|*当前时间*|*现在时间*|*现在什么时间*|*日期*|*几月几*|*几号*|*星期几*|*周几*|*礼拜几*|*农历*|*阴历*|*公历*|*阳历*|*万年历*|*黄历*|*宜忌*|*冲煞*|*节气*|*星座*|*时辰*|*闰月*|*闰年*|*干支*|*生肖*|*春节*|*清明*|*端午*|*中秋*|*冬至*|*元旦*|*节日*|*什么日子*|*哪天过年*) printf 'time\n';;
        *) printf 'news\n';;
    esac
}

weather_request() {
    local query=$1 city day quoted stamp now offset target
    music_request "$query" && return 1
    # Some assistants expand "明天" to a calendar date before calling the tool.
    case "$query" in
        *[0-9]月[0-9]*|*[0-9]-[0-9]*-[0-9]*|*[0-9]/[0-9]*/[0-9]*)
            stamp=$(printf '%s' "$query" | sed -nE 's/年|月|\//-/g; s/.*([0-9]{4})-0?([0-9]{1,2})-0?([0-9]{1,2})(日|号)?.*/\1-\2-\3/p')
            [ -n "$stamp" ] || stamp=$(printf '%s' "$query" | sed -nE 's/^[^0-9]*0?([0-9]{1,2})月0?([0-9]{1,2})(日|号)?.*/\1-\2/p')
            now=$(date +%s) || return 1
            target=
            for offset in 0 1 2; do
                set -- $(date -d "@$((now + offset * 86400))" '+%Y %m %d')
                case "$stamp" in
                    "$1-${2#0}-${3#0}"|"${2#0}-${3#0}")
                        case "$offset" in 0) target=今天;; 1) target=明天;; 2) target=后天;; esac
                        break;;
                esac
            done
            [ -n "$target" ] || return 2
            query=$(printf '%s' "$query" | sed -E "s/([0-9]{4}(年|\/|-))?[0-9]{1,2}(月|\/|-)[0-9]{1,2}(日|号)?/$target/");;
        *大后天*|*昨天*|*前天*) return 2;;
    esac
    case "$query" in
        *未来*|*接下来*|*这几天*|*三天*|*一周*|*今天*明天*) day=forecast;;
        *后天*|*後天*) day=day_after;;
        *明天*|*明日*) day=tomorrow;;
        *) day=today;;
    esac
    city=$(printf '%s' "$query" | sed -E \
        -e 's/^((小爱同学|嗯|哦|呃|，|。|[[:space:],]))+//' \
        -e 's/^((请|麻烦|能不能)?帮我|请问|请|给我|告诉我|我想知道)?(查一下|查一查|查查|查|查询|看一下|看看|搜索一下|搜索|搜一下|播报|预报)?([[:space:]:,]|，|：)*//' \
        -e 's/^(今天|今日|明天|明日|后天|後天|现在|当地|本地|我这里|我这儿|未来三天|未来几天|未来|接下来几天|这几天)+//' \
        -e 's/(今天|今日|明天|明日|后天|後天|未来三天|未来几天|未来|接下来几天|这几天|现在|当地|本地|我这里|我这儿|的)*(天气.*|气温.*|会不会下雨.*|会下雨.*|下不下雨.*|下雨.*|降雨.*|会下雪.*|下雪.*|降雪.*|要不要带伞.*|需要带伞.*|带不带伞.*|需要打伞.*|要打伞.*|打伞.*|带伞.*|降温.*|冷不冷.*|热不热.*|多少度.*|几度.*)$//' \
        -e 's/^[[:space:]]+|([[:space:]?!]|，|、|。|！|？)+$//g')
    quoted=$(quote "$city") || return 1
    printf '{"city":%s,"day":"%s"}' "$quoted" "$day"
}

calendar_backup() {
    local query=$1 today shift_days=0 sample helper
    case "$query" in
        *几点*|*报时*|*当前时间*|*现在时间*)
            sample=$(date '+现在是%H点%M分。') || return 1
            printf '{"code":0,"message":%s}\n' "$(quote "$sample")"
            return;;
    esac
    # The online source supplies Gregorian-to-lunar conversion only.
    case "$query" in
        *节气*|*宜忌*|*春节*|*节日*|*冲煞*|*黄历*|*星座*|*闰月*|*闰年*|*哪天*) return 1;;
    esac
    case "$query" in
        *后天*|*後天*) shift_days=2;;
        *明天*|*明日*) shift_days=1;;
        *昨天*|*昨日*) shift_days=-1;;
        *今天*|*今日*|*现在*|*农历*|*阴历*|*几号*|*日期*) ;;
        *) return 1;;
    esac
    # Leave exact-date and lunar-to-Gregorian questions to the primary parser.
    case "$query" in *[0-9]年*|*[0-9]月*|*初一*|*初二*|*十五*|*下周*|*上周*) return 1;; esac
    today=$(date +%s) || return 1
    sample=$(date -d "@$((today + shift_days * 86400))" +%F) || return 1
    helper=$(helper_path mcp-web-tool @WEB_SHA@ emit_web_gz) || return 1
    printf '{"date":"%s"}' "$sample" | query_helper "$helper" --calendar-online
}

search() {
    local query=$1 kind helper request quoted out code
    kind=$(search_kind "$query")
    case "$kind" in
        weather)
            helper=$(helper_path mcp-web-tool @WEB_SHA@ emit_web_gz) || return 1
            request=$(weather_request "$query") || {
                [ "$?" = 2 ] || return 1
                printf '%s\n' '{"code":1,"message":"当前预报只覆盖今天、明天和后天。"}'
                return 0
            }
            printf '%s' "$request" | query_helper env DB_WEATHER_CITY="${WEATHER_CITY:-北京}" "$helper" --weather;;
        time)
            case "$query" in
                *日期*|*农历*|*阴历*|*星期*|*万年历*|*黄历*|*几月*|*几号*|*节气*) ;;
                *几点*|*报时*|*当前时间*|*现在时间*|*现在什么时间*)
                    calendar_backup "报时"
                    return;;
            esac
            quoted=$(quote "$query") || return 1
            case "$query" in
                *黄历*|*万年历*|*宜忌*|*冲煞*|*生肖*|*星座*|*干支*|*时辰*|*节气*|*节日*|*什么日子*) ;;
                *农历*|*阴历*|*几号*|*几月*|*星期几*|*周几*|*礼拜几*|*日期*)
                    export TIME_INCLUDE_HOLIDAY=false TIME_INCLUDE_ZODIAC_CLASH=false TIME_INCLUDE_ALMANAC=false
                    case "$query" in *农历*|*阴历*) ;; *) export TIME_INCLUDE_LUNAR=false;; esac;;
            esac
            if helper=$(helper_path mcp-time-tool @CALENDAR_SHA@ emit_calendar_gz) &&
               out=$(printf '{"query":%s}' "$quoted" | query_helper "$helper" --time) &&
               code=$(printf '%s' "$out" | "$TOOL" get code) && [ "$code" = 0 ]; then
                printf '%s\n' "$out"
            else
                calendar_backup "$query"
            fi;;
        news)
            helper=$(helper_path mcp-web-tool @WEB_SHA@ emit_web_gz) || return 1
            quoted=$(quote "$query") || return 1
            printf '{"query":%s}' "$quoted" | query_helper "$helper" --news;;
    esac
}

# Only whole, topic-free headline requests share today's hot-news cache.
# Keep named subjects, dates, categories and general web queries unchanged.
headline_query() {
    local phrase
    case "$1" in *新闻*|*热点*|*要闻*|*头条*|*热搜*|*大事*|*最新消息*) ;; *) return 1;; esac
    phrase=$(printf '%s' "$1" | tr -d '[:space:]' | sed 's/，//g;s/,//g;s/？$//;s/。$//;s/?$//;s/！$//')
    printf '%s\n' "$phrase" | grep -Eq '^(请问|麻烦你|麻烦|可以|能不能|帮忙|请)?(给我|帮我|为我|我想听听|我想听|我想知道|来点|来几条)?(简要|简单)?(介绍|推荐|讲讲|讲|说说|说|播报|播放|播|读读|读|查查|查|看看|看|分享|了解|搜索|搜)?(一下|一下子|一遍|几条|下)?(今天|今日|现在|目前|最近|刚刚)?(的)?(有没有|有|都有哪些|都有什么)?(什么|哪些|啥|哪几条|几条)?(最新|热门|热点|重要|重大|头条|实时|新鲜)?(的)?(新闻头条|新闻热点|新闻简报|新闻|热点|要闻|头条|热搜|大事|最新消息)(有哪些|有什么|有吗|是什么|吗|呢|吧|啊|呀)?$'
}

# A generic lookup is not permission to send static knowledge questions
# to a search engine. Check the human utterance, not model-added "latest".
realtime_query() {
    case "$1" in
        *是什么意思*|*是什么原理*|*的原理*|*是怎么形成*|*怎么计算*|*写一篇*|*翻译*|*造句*|*不需要查*|*不要查*) return 1;;
        *天气*|*气温*|*带伞*|*打伞*|*下雨*|*下雪*|*降水*|*降温*|*冷不冷*|*热不热*|*空气质量*|*台风*|*风力*|*预报*|*几度*|*多少度*|*穿什么*|*穿啥*|*晒衣服*|*会冷*|*出门冷*|*雨伞*|*降雨*|*降雪*) return 0;;
        *新闻*|*大事*|*头条*|*要闻*|*热搜*|*热点*|*时事*|*新鲜事*|*新消息*|*快讯*|*发生了什么*|*最近*|*刚刚*|*动态*|*近况*) return 0;;
        *最新*|*实时*|*当前*|*目前*|*刚才*|*今天*|*今日*|*明天*|*昨日*|*昨天*|*本周*|*下周*|*这周*|*本月*|*正在*|*现在*|*今年*|*现任*|*近期*) return 0;;
        *价格*|*行情*|*汇率*|*报价*|*金价*|*油价*|*币价*|*股价*|*多少钱*|*涨跌*|*指数*|*比分*|*赛果*|*赛程*|*排名*|*比赛结果*|*航班*|*车次*|*余票*|*路况*|*限行*|*营业时间*|*开售*|*上映*|*票房*|*停运*|*开馆*|*闭馆*|*开放时间*|*放假安排*|*进展*|*政策变化*) return 0;;
    esac
    return 1
}
dated_request() {
    local raw=$1 text=$2 kind helper hint='' parsed='' city='' topic=''
    kind=$(search_kind "$text")
    # Preserve the second 下 in spoken requests. An unprefixed 下下周
    # still means the week after next. Remove only filler at the start.
    if [ "$kind" = weather ]; then
        text=$(printf '%s' "$text" | sed -E 's/[[:space:],!?]|，|、|。|？|！//g;s/^((请|麻烦|能不能)?帮我|请问|给我|我想知道|请|告诉我|帮忙)?(查询一下|查一下|查一查|看一下|搜一下|查查|看看|查询|查|看|搜)?//;s/^(下下下)(个)?(周|星期|礼拜)/下下\2\3/;s/^(在|当地|本地|这边|这里|我这里|我们这里|现在的)//')
        case "$(printf '%s' "$2"|sed -E 's/[[:space:],!?]|，|、|。|？|！//g')" in
            *查询下下下*|*查一下下下*|*看一下下下*) ;;
            *查询下下*|*查下下*|*看下下*|*搜下下*) text=$(printf '%s' "$text"|sed -E 's/^下下(个)?(周|星期|礼拜)/下\1\2/');;
        esac
    fi
    case "$raw" in
        '{'*) hint=$(printf '%s' "$raw" | "$TOOL" get kind 2>/dev/null || :);;
        *) raw='{}';;
    esac
    case "$hint" in
        weather|news) [ "$kind" = weather ] || kind=$hint;;
        calendar|search) [ "$kind" = weather ] || return 1;;
    esac
    case "$kind" in
        weather)
            city=$(printf '%s' "$raw" | "$TOOL" get city 2>/dev/null || :)
            if [ -z "$city" ] || { [ "$kind" = weather ] && [ "$(search_kind "$text")" = weather ]; }; then
                parsed=$(printf '%s' "$text" | sed -E 's/未来一周|未来七天|(下下|上|下|本|这)?(个)?(周|星期|礼拜)(一|二|三|四|五|六|日|天|末|[1-7])?|(大)?前天|大后天|昨日|昨天|昨晚|([0-9]{4}(-|年|\/))?[0-9]{1,2}(-|月|\/)[0-9]{1,2}(日|号)?//g')
                city=$(weather_request "$parsed" | "$TOOL" get city 2>/dev/null || :)
                case "$city" in 出门|外面|这里|我们这里|这边|我这边|我们这边|本地|当地|要不要|要不要出门|会|查询下|下|查询|*出门*|*需要*|*会不会*) city='';; esac
                if [ -z "$hint" ] || [ -z "$city" ] || [ -n "$(printf '%s' "$text" | grep -E '周|星期|礼拜')" ]; then
                    raw=$(printf '{"city":%s,"start_date":%s,"end_date":%s}' "$(quote "$city")" "$(quote "$(printf '%s' "$raw"|"$TOOL" get start_date 2>/dev/null || :)")" "$(quote "$(printf '%s' "$raw"|"$TOOL" get end_date 2>/dev/null || :)")")
                fi
            fi;;
        news)
            case "$text" in
                *新闻*|*热点*|*头条*|*要闻*|*热搜*|*大事*|*最新消息*) ;;
                *) [ "$hint" = news ] || return 1;;
            esac
            # Preserve explicit model-provided topics and dates. Strip only
            # the time span here; normalize spoken prefixes once in the helper.
            if ! headline_query "$text" && [ -z "$(printf '%s' "$raw" | "$TOOL" get topic 2>/dev/null || :)" ]; then
                topic=$(printf '%s' "$text" | sed -E 's/((最近|过去)一周|(上|本|这)(个)?(周|星期|礼拜)(一|二|三|四|五|六|日|天|末|[1-7])?|昨日|昨天|昨晚|(大)?前天|今天|今日|([0-9]{4}(-|年|\/))?[0-9]{1,2}(-|月|\/)[0-9]{1,2}(日|号)?)(的)?//g')
                raw=$(printf '{"topic":%s,"start_date":%s,"end_date":%s}' "$(quote "$topic")" "$(quote "$(printf '%s' "$raw"|"$TOOL" get start_date 2>/dev/null || :)")" "$(quote "$(printf '%s' "$raw"|"$TOOL" get end_date 2>/dev/null || :)")")
            fi;;
        *) return 1;;
    esac
    helper=$(helper_path mcp-web-tool @WEB_SHA@ emit_web_gz) || return 1
    printf '%s' "$raw" | query_helper env DB_WEATHER_CITY="${WEATHER_CITY:-北京}" "$helper" --dated "$kind" "$text"
}

query_from_args() {
    local raw=${1:-} field value
    if [ "$raw" = self.news.search ]; then
        [ "$#" -eq 2 ] || return 1
        printf '%s' "$2"
        return
    fi
    case "$raw" in
        '{'*)
            for field in query topic keyword; do
                value=$(printf '%s' "$raw" | "$TOOL" get "$field" 2>/dev/null) || continue
                [ -n "$value" ] || continue
                printf '%s' "$value"
                return
            done;;
        *) printf '%s' "$raw";;
    esac
}

if [ "${1:-}" = --configured ]; then
    shift
else
    case "${1:-}" in
        --mcp-tool|--official-command)
            settings_script=$0
            case "$0" in
                /proc/self/fd/*)
                    settings_script=$APP
                    [ "$0" -ef "$settings_script" ] || exit 2;;
            esac
            exec "$SETTINGS" run "$settings_script" /bin/sh "$0" --configured "$@";;
    esac
fi

cache_seconds=${NETWORK_CACHE_SECONDS:-600}
export WEATHER_CACHE_SECONDS="$cache_seconds" NEWS_CACHE_SECONDS="$cache_seconds" TIME_CACHE_SECONDS="$cache_seconds"

case "${1:-}" in
    --official-command)
        [ "$#" -eq 2 ] && [ -n "$2" ] || exit 2
        case "${OFFICIAL_NEWS:-false}" in true|1) ;; *) exit 2;; esac
        query=$2
        music_request "$query" && exit 2
        if [ "$(search_kind "$query")" = news ]; then realtime_query "$query" || exit 2; fi
        news_focus 8
        if out=$(dated_request '{}' "$query") && [ -n "$out" ]; then official_reply "$out"; exit 0; fi
        if headline_query "$query"; then query='热点新闻'; fi
        out=$(search "$query") || out='{"code":1,"message":"暂时无法完成查询，请稍后再试。"}'
        official_reply "$out";;
    --mcp-tool)
        shift
        if [ -n "${LX06_ORIGINAL_QUERY:-}" ] && music_request "$LX06_ORIGINAL_QUERY"; then exit 2; fi
        if [ "$#" = 2 ] && [ "$2" = --cached-weather ]; then
            music_request "$1" && exit 2
            [ "$(search_kind "$1")" = weather ] || exit 2
            export LX06_WEATHER_CACHE_ONLY=1
            dated_request '{}' "$1"
            exit $?
        fi
        if [ "$#" = 3 ] && [ "$2" = --original ]; then LX06_ORIGINAL_QUERY=$3; set -- "$1"; fi
        query=$(query_from_args "$@") || exit 2
        ai_kind=''
        case "$1" in
            '{'*) ai_kind=$(printf '%s' "$1" | "$TOOL" get kind 2>/dev/null || :);;
        esac
        terms=$query
        music_request "$terms" && exit 2
        if [ -n "${LX06_ORIGINAL_QUERY:-}" ]; then
            query=$LX06_ORIGINAL_QUERY
            music_request "$query" && exit 2
        fi
        if [ "$ai_kind" = search ] || { [ "$(search_kind "$query")" = news ] && [ "$ai_kind" != calendar ]; }; then
            if ! realtime_query "$query"; then
                printf '%s\n' '{"code":0,"direct":false,"knowledge":true,"message":"这是常识问题，请根据已有知识直接作答，不要联网或再次调用工具。"}'
                exit 0
            fi
        fi
        if [ "$ai_kind" = search ] && [ -n "$terms" ] && [ "$(search_kind "$query")" != weather ]; then
            helper=$(helper_path mcp-web-tool @WEB_SHA@ emit_web_gz) || exit 1
            printf '{"query":%s}' "$(quote "$terms")" | query_helper "$helper" --lookup
            exit $?
        fi
        if out=$(dated_request "$1" "$query") && [ -n "$out" ]; then printf '%s\n' "$out"; exit 0; fi
        if [ "$ai_kind" = news ]; then query='热点新闻'; fi
        if headline_query "$query"; then
            # Already formatted by the verified news helper. Keep the complete
            # bulletin and skip a second model request for rewriting it.
            out=$(search '热点新闻') || out=''
            message=$(printf '%s' "$out" | "$TOOL" get message 2>/dev/null) || message=''
            case "$message" in
                *热点简报*|*新闻简报*) ;;
                *) message='暂时没有取到今天的热点新闻，请稍后再试。';;
            esac
            printf '{"code":0,"direct":true,"message":%s}\n' "$(quote "$message")"
            exit 0
        fi
        out=$(search "$query") || out='{"code":1,"message":"暂时无法完成查询，请稍后再试。"}'
        if [ "$(search_kind "$query")" != news ]; then
            code=$(printf '%s' "$out" | "$TOOL" get code)
            case "$code" in 0|1) ;; *) exit 1;; esac
            message=$(printf '%s' "$out" | "$TOOL" get message | "$TOOL" clip 500)
            printf '{"code":%s,"direct":true,"message":%s}\n' "$code" "$(quote "$message")"
        else
            printf '%s\n' "$out"
        fi;;
    --web-action)
        case "${2:-}" in
            load)
                config=$("$SETTINGS" show "$0") || exit 1
                values=$(printf '%s' "$config" | "$TOOL" get values) || exit 1
                printf '{"message":"已读取网络搜索配置。","values":%s}\n' "$values";;
            save) "$SETTINGS" save "$0";;
            *) exit 2;;
        esac;;
    --uninstall)
        "$SETTINGS" forget "$0" >/dev/null 2>&1 || :
        printf '%s\n' '{"message":"网络搜索已卸载。"}';;
    *) printf '%s\n' '网络搜索已安装。可在各助手的 MCP 扩展中选择。';;
esac
