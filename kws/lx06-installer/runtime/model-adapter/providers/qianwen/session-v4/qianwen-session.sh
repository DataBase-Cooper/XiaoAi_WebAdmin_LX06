# Domestic Qianwen official APP session experiment v4. Independent candidate.
# Only public-source-confirmed generate/status/userinfo paths are implemented.
# No SMS automation, browser Cookie import, risk-check bypass or model request.
set -eu
umask 077
TOOL=/usr/bin/lx06-model-tool
ROOT=/data/lx06/model-accounts/qianwen
PENDING=/tmp/lx06-qianwen-login
WORK=
stage=
API=https://api.qianwen.com
cleanup() {
    [ -z "$stage" ] || rm -f "$stage"
    [ -z "$WORK" ] || rm -rf "$WORK"
}
trap cleanup EXIT
trap 'exit 130' TERM INT HUP
meta() {
    [ ! -L "$1" ] || return 1
    local listing mode links uid gid rest
    listing=$(LC_ALL=C ls -nd "$1" 2>/dev/null) || return 1
    IFS=' ' read -r mode links uid gid rest <<QW_META
$listing
QW_META
    [ "$mode" = "$2" ] && [ "$uid" = 0 ] || return 1
    [ -z "${3:-}" ] || [ "$links" = "$3" ]
}
put() { printf '%s' "$2" > "$WORK/$1"; }
get() { "$CODEC" get "$1" < "$2"; }
event() {
    put step "$1"; put message "$2"
    if [ -n "${3:-}" ]; then
        put link "$3"
        put linkLabel "${4:-在千问 APP 确认本次请求}"
        "$TOOL" object step "$WORK/step" message "$WORK/message" link "$WORK/link" linkLabel "$WORK/linkLabel"
    else "$TOOL" object step "$WORK/step" message "$WORK/message"; fi
}
fail() { event "${QW_STEP:-login}" "$1"; exit 1; }
prepare() {
    [ "$(id -u 2>/dev/null)" = 0 ] || exit 1
    [ -x "$TOOL" ] || exit 1
    [ ! -L "$ROOT" ] || exit 1
    mkdir -p "$ROOT"; chmod 700 "$ROOT"
    meta "$ROOT" drwx------ || exit 1
    if [ -e "$ROOT/lock" ] || [ -L "$ROOT/lock" ]; then meta "$ROOT/lock" -rw------- 1 || exit 1; fi
    exec 9>"$ROOT/lock"
    flock -n 9 || exit 1
    WORK=$(mktemp -d /tmp/lx06-qianwen.XXXXXX)
    provider_codec_runtime || fail '协议组件暂时不可用，请稍后重试。'
}
safe_id() { case "$1" in ''|*[!a-zA-Z0-9._-]*) return 1;; esac; [ "${#1}" -le 256 ]; }
safe_requestid() {
    # The official code treats requestId as opaque and URL-encodes it. Accept
    # UUID/base64-style punctuation without allowing controls or header syntax.
    case "$1" in ''|*[!a-zA-Z0-9._~:/+=-]*) return 1;; esac
    [ "${#1}" -le 1024 ]
}
usable_jar() {
    # An HTTP 200/public user object or a comment-only Netscape jar cannot
    # establish an independent speaker session. Require an unexpired cookie
    # eligible for the actual api.qianwen.com identity endpoint.
    [ -f "$1" ] && [ ! -L "$1" ] || return 1
    [ "$(wc -c < "$1")" -le 65536 ] || return 1
    now_epoch=$(date +%s) || return 1
    awk -F '\t' -v now="$now_epoch" '
        /^#HttpOnly_/ { sub(/^#HttpOnly_/, "") }
        /^#/ { next }
        NF == 7 && (($1 == ".qianwen.com" && $2 == "TRUE") ||
        ($1 == "api.qianwen.com" && ($2 == "TRUE" || $2 == "FALSE")) ||
        ($1 == ".api.qianwen.com" && $2 == "TRUE")) &&
        $3 == "/" && ($4 == "TRUE" || $4 == "FALSE") && $5 ~ /^[0-9]+$/ &&
        ($5 == 0 || $5 > now) && length($6) && length($7) { good=1 }
        END { exit good ? 0 : 1 }
    ' "$1"
}
pending_clear() {
    if [ -e "$PENDING" ] || [ -L "$PENDING" ]; then
        meta "$PENDING" drwx------ || fail '临时登录目录异常。'
        for name in cookies.txt requestid deviceid created; do rm -f "$PENDING/$name"; done
        rmdir "$PENDING" || fail '临时登录尚未清理，请稍后重试。'
    fi
}
pending_load() {
    meta "$PENDING" drwx------ || return 1
    for name in cookies.txt requestid deviceid created; do meta "$PENDING/$name" -rw------- 1 || return 1; done
    requestid=$(cat "$PENDING/requestid");deviceid=$(cat "$PENDING/deviceid")
    safe_requestid "$requestid" && safe_id "$deviceid" || return 1
    created=$(cat "$PENDING/created")
    case "$created" in ''|*[!0-9]*) return 1;; esac
    read -r uptime rest < /proc/uptime
    now=${uptime%%.*}
    [ "$created" -le "$now" ] && [ "$((now-created))" -le 180 ]
}
http() {
    endpoint=$1;output=$2;body=$3;jar=$4
    meta "$jar" -rw------- 1 || return 1
    # All endpoints are fixed official HTTPS constants. No redirects, raw
    # responses, credentials or one-use request IDs are written to stdout.
    printf '%s\n' 'header = "Content-Type: application/json"' 'header = "X-Platform: pc_tongyi"' 'referer = "https://www.qianwen.com/"' 'user-agent = "LX06-XiaoAI-WebAdmin/session-experiment (Linux; armv7l)"' > "$WORK/http-config"
    [ -z "${deviceid:-}" ] || printf 'header = "qw-utdid: %s"\n' "$deviceid" >> "$WORK/http-config"
    curl_result=0
    status=$(curl --silent --show-error --proto '=https' --connect-timeout 12 --max-time 25 --max-filesize 131072 --config "$WORK/http-config" --cookie "$jar" --cookie-jar "$jar" --data-binary "@$body" --output "$output" --write-out '%{http_code}' "$endpoint" 2>/dev/null) || curl_result=$?
    # Risk responses stop the automatic flow even when the HTTP status would
    # normally be retryable. Never follow the supplied challenge URL here.
    [ "$(get rgv587_flag "$output" 2>/dev/null || :)" != true ] &&
    [ "$(get data.rgv587_flag "$output" 2>/dev/null || :)" != true ] || return 2
    case "$curl_result" in
        0) :;;
        # Connection/DNS/partial transfer/timeouts may recover on a later
        # explicit AJAX watch. No automatic new login request is generated.
        5|6|7|18|28|35|52|55|56) return 3;;
        *) return 1;;
    esac
    case "$status" in 2??) :;; 408|425|429|5??) return 3;; *) return 1;; esac
    [ "$(get failed "$output" 2>/dev/null || :)" != true ] || return 1
    error=$(get errorCode "$output" 2>/dev/null || :)
    case "$error" in ''|0|null) :;; *) return 1;; esac
    return 0
}
official_link() {
    printf '%s' "$requestid" | "$TOOL" urlencode > "$WORK/encoded-id"
    link="https://m.qianwen.com/app/tongyi/tongyi-hybrid/qr-login?id=$(cat "$WORK/encoded-id")&pha=true"
}
login() {
    # Repeated button presses must not create competing live requests. A user
    # can explicitly cancel this request first, or wait for its bounded expiry.
    if pending_load; then
        official_link
        event authorize '本次请求仍在等待。请在已登录国内手机号账户的千问 APP 内确认；普通浏览器能否完成尚未验证。' "$link"
        return
    fi
    pending_clear
    mkdir -m 700 "$PENDING"
    : > "$PENDING/cookies.txt";chmod 600 "$PENDING/cookies.txt"
    # The official browser's E() fallback explicitly uses crypto.randomUUID().
    # This is a per-login session identifier, not a forged security proof.
    deviceid=$(cat /proc/sys/kernel/random/uuid)
    safe_id "$deviceid" || fail '无法生成本次设备标识。'
    printf '%s' "$deviceid" > "$PENDING/deviceid"
    read -r uptime rest < /proc/uptime
    printf '%s' "${uptime%%.*}" > "$PENDING/created"
    printf '%s' '{}' > "$WORK/body"
    result=0
    http "$API/api/account/login/v2/qrcode/generate" "$WORK/generated" "$WORK/body" "$PENDING/cookies.txt" || result=$?
    if [ "$result" != 0 ]; then
        pending_clear
        if [ "$result" = 2 ]; then fail '官方要求风险验证，请在千问官网或 APP 完成验证；未绕过验证。'; fi
        fail '国内千问未接受登录链接请求；旧会话保留。此功能仍是协议试验。'
    fi
    requestid=$(get data.requestId "$WORK/generated" 2>/dev/null || get requestId "$WORK/generated" 2>/dev/null || :)
    safe_requestid "$requestid" || { pending_clear; fail '官方未提供有效的登录请求编号。'; }
    printf '%s' "$requestid" > "$PENDING/requestid"
    official_link
    event authorize '国内账户登录试验：请在已登录国内手机号账户的千问 APP 内确认音箱本次请求。普通浏览器能否完成尚未验证；此脚本尚未接入语音对话。' "$link"
}
verify_identity() {
    verify_jar=$1
    usable_jar "$verify_jar" || return 1
    printf '%s' '{"clientChannel":"PC"}' > "$WORK/body"
    identity_result=0
    http "$API/growth/user/benefit/user/member/info" "$WORK/identity" "$WORK/body" "$verify_jar" || identity_result=$?
    [ "$identity_result" = 0 ] || return "$identity_result"
    [ "$(get success "$WORK/identity" 2>/dev/null || :)" = true ] &&
    [ "$(get failed "$WORK/identity" 2>/dev/null || :)" = false ] || return 1
    subject=$(get data.userId "$WORK/identity" 2>/dev/null || :)
    safe_id "$subject" || return 1
    usable_jar "$verify_jar" || return 1
}
save_session() {
    source_jar=$1
    [ ! -L "$ROOT/session.json" ] && [ ! -L "$ROOT/identity.json" ] && [ ! -L "$ROOT/cookies.txt" ] || fail '账户文件异常，原会话保留。'
    if [ -f "$ROOT/session.json" ]; then
        meta "$ROOT/session.json" -rw------- 1 || fail '账户文件权限异常。'
        old=$(get subject "$ROOT/session.json" 2>/dev/null || :)
        [ "$old" = "$subject" ] || fail '账户不同，请先退出本地会话再切换。'
    elif [ -f "$ROOT/identity.json" ]; then
        # A prior research record lacks the device binding. Preserve it until
        # a newly approved session proves the SAME identity; never guess it.
        meta "$ROOT/identity.json" -rw------- 1 || fail '账户文件权限异常。'
        old=$(get subject "$ROOT/identity.json" 2>/dev/null || :)
        [ "$old" = "$subject" ] || fail '账户不同，请先退出本地会话再切换。'
    fi
    usable_jar "$source_jar" && safe_id "$deviceid" || fail '音箱会话信息不完整，原会话保留。'
    # One atomic object binds cookies + subject + device UUID. A power loss
    # cannot mix a new cookie jar with an old identity or omit qw-utdid later.
    # Secrets are file inputs, not argv, logs, Web output or browser exports.
    stage=$(mktemp "$ROOT/.session.XXXXXX")
    put subject "$subject";put deviceid "$deviceid"
    "$TOOL" object subject "$WORK/subject" deviceid "$WORK/deviceid" cookies "$source_jar" > "$stage"
    chmod 600 "$stage";mv -f "$stage" "$ROOT/session.json";stage=
    rm -f "$ROOT/cookies.txt" "$ROOT/identity.json"
}
poll() {
    QW_STEP=authorize
    if ! pending_load; then
        pending_clear
        event login '官方登录链接已过期或无效，请重新生成。旧账户会话保留。';return
    fi
    official_link
    put requestid "$requestid"
    "$TOOL" object requestId "$WORK/requestid" > "$WORK/body"
    result=0
    http "$API/api/account/login/v2/qrcode/status" "$WORK/status" "$WORK/body" "$PENDING/cookies.txt" || result=$?
    if [ "$result" != 0 ]; then
        if [ "$result" = 3 ]; then
            event authorize '网络暂时未完成状态查询；保留本次请求，稍后继续检查。尚未判定登录成功。' "$link";return
        fi
        pending_clear
        event login '官方未接受本次状态查询，或要求额外验证。请在官网检查；旧会话保留。';return 1
    fi
    # Official Web 4.12.6 explicitly calls toUpperCase() before enum dispatch.
    state=$(get data.status "$WORK/status" 2>/dev/null || get status "$WORK/status" 2>/dev/null || :)
    state=$(printf '%s' "$state" | tr '[:lower:]' '[:upper:]')
    case "$state" in
        INIT) event authorize '等待官方 APP 确认。当前仅测试国内账户会话，尚未接入语音对话。' "$link";;
        SCANNED) event authorize 'APP 已打开登录请求，请在官方 APP 内确认。' "$link";;
        SUCCESS)
            result=0
            verify_identity "$PENDING/cookies.txt" || result=$?
            if [ "$result" = 3 ]; then
                event authorize '官方已确认本次请求，但音箱身份检查暂未完成；保留等待，未保存为登录成功。' "$link";return
            fi
            if [ "$result" != 0 ]; then
                pending_clear
                event login '官方状态为已确认，但音箱未获得可验证的账户会话；未保存为登录成功。';return 1
            fi
            # The HTTP calls are bounded but can straddle the local deadline.
            # A late identity response must not revive an expired approval.
            if ! pending_load; then
                pending_clear
                event login '身份检查完成时本次请求已过期；未保存，旧账户会话保留。';return
            fi
            save_session "$PENDING/cookies.txt";pending_clear
            event configure '音箱自身会话已通过官方身份接口检查。当前仍是登录试验，语音对话及持续续期尚未接入。';;
        FAIL|TIMEOUT) pending_clear;event login '官方登录请求失败或超时，请重新生成。旧会话保留。';;
        *) pending_clear;event login '官方状态格式变化，未当作登录成功；请更新试验脚本。';return 1;;
    esac
}
account_status() {
    if [ -d "$PENDING" ] && [ ! -L "$PENDING" ]; then poll;return; fi
    if [ -f "$ROOT/session.json" ] && [ ! -L "$ROOT/session.json" ]; then
        meta "$ROOT/session.json" -rw------- 1 || fail '会话文件权限异常。'
        known=$(get subject "$ROOT/session.json" 2>/dev/null || :)
        deviceid=$(get deviceid "$ROOT/session.json" 2>/dev/null || :)
        safe_id "$known" && safe_id "$deviceid" || fail '会话身份或设备绑定不完整，请重新生成官方登录链接；原记录保留。'
        get cookies "$ROOT/session.json" > "$WORK/session-cookies" || fail '会话文件未通过校验，原记录保留。'
        result=0
        verify_identity "$WORK/session-cookies" || result=$?
        if [ "$result" = 0 ]; then
            [ "$known" = "$subject" ] || fail '服务端账户身份变化，原会话保留，请重新登录。'
            # Accept server-driven cookie rotation only after identity checks.
            save_session "$WORK/session-cookies"
            event configure '国内千问会话身份检查通过。尚未验证长期续期，尚未接入语音对话。';return
        fi
        if [ "$result" = 3 ]; then
            event configure '网络暂未完成身份复查；原会话记录保留，本次检查尚未通过。请稍后重试。';return
        fi
        event login '国内千问会话未通过身份检查，可能过期、风险验证或网络问题；原记录保留。';return
    fi
    if [ -e "$ROOT/cookies.txt" ] || [ -e "$ROOT/identity.json" ]; then
        event login '旧研究会话缺少设备绑定，请重新生成官方登录链接；旧记录保留。';return
    fi
    event login '国内千问 APP 会话协议试验；不是国际 Qwen 账户。当前尚未接入语音对话。'
}
cancel() {
    if pending_load; then
        put requestid "$requestid";"$TOOL" object requestId "$WORK/requestid" > "$WORK/body"
        result=0
        http "$API/api/account/login/v2/qrcode/cancel" "$WORK/cancelled" "$WORK/body" "$PENDING/cookies.txt" || result=$?
        if [ "$result" = 3 ]; then
            official_link
            event authorize '暂未收到官方取消确认；本次请求仍保留，请重试取消或等待到期。旧会话未变。' "$link";return
        fi
        if [ "$result" != 0 ]; then
            pending_clear
            event login '已停止音箱等待，官方未确认取消；请求仍可能在到期前有效。旧账户会话保留。';return
        fi
    fi
    pending_clear;event login '已停止本次等待并提交可用的取消请求；旧账户会话保留。'
}
website() {
    # A help link must not send a pending approval back to the login step or
    # create a second request. This is a local presentation operation only.
    if pending_load; then
        web_step=authorize
    elif [ -f "$ROOT/session.json" ] && [ ! -L "$ROOT/session.json" ]; then
        web_step=configure
    else web_step=login;fi
    event "$web_step" '官网仅用于正常账户登录或验证；不要用官网另一个二维码替代音箱本次请求。' https://www.qianwen.com/ 打开国内千问官网
}
logout() {
    pending_clear
    rm -f "$ROOT/session.json" "$ROOT/cookies.txt" "$ROOT/identity.json" "$ROOT"/.session.* "$ROOT"/.cookies.* "$ROOT"/.identity.*
    event login '已删除音箱本地千问会话；未声称撤销平台上的其他登录。'
}
case "${1:-}" in
    --web-action)
        prepare
        case "${2:-}" in
            login) login;; load|status) account_status;; cancel) cancel;; logout) logout;;
            website) website;;
            *) fail '未知操作。';;
        esac;;
    --uninstall)
        prepare;logout
        rm -f "$ROOT/lock";rmdir "$ROOT" || :;;
    --model-request|--wakeup|--session-worker|'')
        # No local wake marker or resident loop is emitted by the builder.
        # Unknown signed chat protocol must not be advertised as dialogue.
        printf '%s\n' '{"message":"国内千问当前仅为 APP 会话登录试验，尚未接入语音对话。"}'
        exit 1;;
    *) exit 2;;
esac
