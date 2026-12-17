# Experimental official-site SMS session login. No inference or microphone.
# Website assistance performs the platform's normal CAPTCHA/SMS interaction;
# this script never synthesizes CAPTCHA tickets, fingerprints or OAuth clients.
# Added to an upload by build_login_tests.py after the shared bounded primitives.
cookie_pending=
trap 'cleanup; [ -z "$cookie_pending" ] || rm -f "$cookie_pending"' EXIT

tencent_codec() { provider_codec_runtime; [ -x "${CODEC:-}" ]; }
tencent_get() { "$CODEC" get "$1" < "$2"; }
tencent_regular() {
    [ ! -L "$1" ] && [ -f "$1" ] || return 1
    local row mode links owner rest
    row=$(LC_ALL=C ls -ln "$1") || return 1
    IFS=' ' read -r mode links owner rest <<META
$row
META
    [ "$mode" = -rw------- ] && [ "$links" = 1 ] && [ "$owner" = 0 ]
}
tencent_http() {
    local method=$1 path=$2 output=$3
    case "$path" in /*) :;; *) return 1;; esac
    case "$path" in *..*|*\\*|*[!a-zA-Z0-9._/-]*) return 1;; esac
    # Cookie paths are private files; no session value is present in argv,
    # extension output, environment, or shell-evaluated provider instructions.
    {
        printf 'header = "Content-Type: application/json"\n'
        printf 'header = "Origin: %s"\n' "$SITE"
        printf 'header = "Referer: %s/"\n' "$SITE"
        printf 'header = "X-Source: web"\n'
        printf 'header = "X-Requested-With: XMLHttpRequest"\n'
        printf 'cookie = "%s"\ncookie-jar = "%s"\n' "$WORK/cookies" "$WORK/cookies-next"
    } > "$WORK/curl-config"
    if [ "$method" = POST ]; then set -- --data-binary "@$WORK/form"; else set --; fi
    status=$( (ulimit -f 2048; exec curl --silent --show-error --proto '=https' --connect-timeout 12 --max-time 35 --max-filesize 1048576 --config "$WORK/curl-config" --output "$output" --write-out '%{http_code}' "$@" "$API_BASE$path") 2>/dev/null) || return 1
    case "$status" in 2??) :;; *) return 1;; esac
    if [ -f "$WORK/cookies-next" ] && [ ! -L "$WORK/cookies-next" ]; then
        chmod 600 "$WORK/cookies-next"; mv -f "$WORK/cookies-next" "$WORK/cookies"
    fi
}
tencent_cookie_available() {
    # A success body alone is not a speaker login. Require at least one
    # nonempty, unexpired Netscape cookie which curl can send to this API host;
    # HttpOnly entries and zero-expiry session cookies are valid jar entries.
    [ -f "$WORK/cookies" ] && [ ! -L "$WORK/cookies" ] || return 1
    awk -F '\t' -v host="$API_HOST" -v now="$(date +%s)" '
        /^#HttpOnly_/ {sub(/^#HttpOnly_/, "", $1)}
        /^#/ {next}
        NF >= 7 && $6 != "" && $7 != "" && $5 ~ /^[0-9]+$/ && ($5 == "0" || $5 + 0 > now) {
            domain=tolower($1); sub(/^\./, "", domain)
            if (host == domain || ($2 == "TRUE" && length(host) > length(domain) &&
                substr(host, length(host)-length(domain)) == "." domain)) found=1
        }
        END {exit !found}
    ' "$WORK/cookies"
}
tencent_save_cookie() {
    tencent_cookie_available || return 1
    cookie_pending=$(mktemp "$ACCOUNT/.cookies.XXXXXX") || return 1
    cp "$WORK/cookies" "$cookie_pending" && chmod 600 "$cookie_pending" || return 1
    [ ! -L "$ACCOUNT/session.cookies" ] || return 1
    mv -f "$cookie_pending" "$ACCOUNT/session.cookies" || return 1
    cookie_pending=
}
tencent_result_ok() {
    local code
    code=$(tencent_get code "$1" 2>/dev/null || :)
    if [ -n "$code" ]; then [ "$code" = 0 ]; return; fi
    code=$(tencent_get error.code "$1" 2>/dev/null || :)
    [ "$code" = 0 ]
}
tencent_identity() {
    tencent_cookie_available || return 1
    tencent_http GET "$IDENTITY_PATH" "$WORK/identity" || return 1
    tencent_result_ok "$WORK/identity" || return 1
    tencent_cookie_available || return 1
    subject=$(tencent_get data.uid "$WORK/identity" 2>/dev/null || :)
    [ -n "$subject" ] || subject=$(tencent_get uid "$WORK/identity" 2>/dev/null || :)
    case "$subject" in ''|*[!a-zA-Z0-9_-]*) return 1;; esac
    [ "${#subject}" -le 128 ]
}
tencent_load_cookie() {
    tencent_regular "$ACCOUNT/session.cookies" && tencent_regular "$RECORD" || return 1
    cp "$ACCOUNT/session.cookies" "$WORK/cookies"
    old_subject=$(get subject "$RECORD" 2>/dev/null || :)
    [ -n "$old_subject" ] || return 1
}
tencent_publish_login() {
    put link "$SITE/"; put ui_step authorize
    put message '官网选择手机号登录，通过官方安全验证获取短信后，先不要在官网提交验证码。回到这里填写同一手机号和短信码。当前仅测试登录，尚不支持语音对话。'
    "$TOOL" object step "$WORK/ui_step" message "$WORK/message" link "$WORK/link"
}
tencent_sms_login() {
    phone=$(field account); code=$(field sms_code)
    case "$phone" in 1??????????) :;; *) fail '请填写 11 位中国大陆手机号。';; esac
    case "$phone" in *[!0-9]*) fail '手机号只能填写数字。';; esac
    case "$code" in ??????) :;; *) fail '请填写 6 位短信验证码。';; esac
    case "$code" in *[!0-9]*) fail '验证码只能填写数字。';; esac
    if [ -e "$RECORD" ] || [ -L "$RECORD" ]; then
        tencent_load_cookie || fail '原账户记录异常，未覆盖。'
    else
        : > "$WORK/cookies"; old_subject=
    fi
    put phone "$phone"; put code "$code"; unset phone code
    "$TOOL" object phoneNumber "$WORK/phone" verificationCode "$WORK/code" > "$WORK/form"
    # An SMS code is consumed exactly once. No automatic retry on network or
    # service failure; the previous authenticated jar is never overwritten.
    tencent_http POST "$LOGIN_PATH" "$WORK/login" || fail '平台未接受登录请求，原账户保留。请检查官网安全验证与验证码有效期。'
    tencent_result_ok "$WORK/login" || fail '平台拒绝验证码或要求额外验证，原账户保留。请在官网完成验证后重试；不绕过风控。'
    tencent_identity || fail '尚未取得音箱可用的账户会话，未将官网已登录当作音箱登录成功。原记录保留。'
    [ -z "$old_subject" ] || [ "$old_subject" = "$subject" ] || fail '当前是另一个账号，请先退出本地账户后切换。'
    # Prepare both private files before replacing either. The marker holds
    # only the validated account ID, never the phone/SMS or provider raw body.
    put subject "$subject"
    pending=$(mktemp "$ACCOUNT/.credentials.XXXXXX")
    "$TOOL" object subject "$WORK/subject" > "$pending" || fail '无法保存本地账户。'
    chmod 600 "$pending"
    tencent_save_cookie || fail '无法保存已验证的音箱会话，原账户记录保留。'
    mv -f "$pending" "$RECORD"; pending=
    ui_public configure '登录和账户身份检查通过。当前是登录实验，尚未接入模型对话；不保证会话长期有效。手机号和短信码未保存。'
}
tencent_status() {
    if ! tencent_load_cookie; then ui_public login '尚未取得音箱账户会话。当前仅测试登录。'; return; fi
    if ! tencent_identity || [ "$old_subject" != "$subject" ]; then
        ui_public login '会话已失效、平台要求验证或协议不兼容。原记录保留；请重新登录。'; return
    fi
    # Persist provider cookie rotation only after identity is rechecked. Never
    # replace a working local jar with a failed or different-account response.
    tencent_save_cookie || fail '无法保存已验证的音箱会话，原账户记录保留。'
    ui_public configure '当前账户身份检查通过。模型对话与自动续期仍待实现，额度请到官网查看。'
}
tencent_logout() {
    [ ! -L "$RECORD" ] && [ ! -L "$ACCOUNT/session.cookies" ] || fail '本地账户文件异常。'
    rm -f "$RECORD" "$ACCOUNT/session.cookies"
    ui_public login '已退出音箱本地会话。官网登录状态不受此操作影响。'
}
case "${1:-}" in
    --web-action)
        prepare; tencent_codec || fail '协议组件无法加载，请重新上传完整测试脚本。'
        case "${2:-}" in
            load|status) tencent_status;;
            login|website) tencent_publish_login;;
            sms-login) tencent_sms_login;;
            logout) tencent_logout;;
            *) fail '未知操作。';;
        esac;;
    --uninstall)
        [ "$(id -u)" = 0 ] || exit 1
        [ ! -e "$ROOT" ] && [ ! -L "$ROOT" ] && exit 0
        [ -d "$ROOT" ] && [ ! -L "$ROOT" ] || exit 1
        ACCOUNT=$ROOT/$PROVIDER
        [ ! -e "$ACCOUNT" ] && [ ! -L "$ACCOUNT" ] && exit 0
        [ -d "$ACCOUNT" ] && [ ! -L "$ACCOUNT" ] || exit 1
        for f in credentials.json session.cookies lock; do [ ! -L "$ACCOUNT/$f" ] || exit 1; done
        exec 9>"$ACCOUNT/lock"
        flock -n 9 || exit 1
        rm -f "$ACCOUNT/credentials.json" "$ACCOUNT/session.cookies" "$ACCOUNT/lock"
        rmdir "$ACCOUNT" 2>/dev/null || :;;
    *) printf '%s\n' '此脚本仅用于在扩展中测试官方账号登录，尚不支持语音调用。';;
esac
