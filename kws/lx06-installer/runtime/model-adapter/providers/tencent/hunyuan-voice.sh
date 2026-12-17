# Hunyuan-only voice experiment. Public website protocol remains upload-owned.
# Yuanbao is intentionally excluded: its chat device-security SDK is not an
# interchangeable cookie-only implementation (see VOICE_CANDIDATE.md).
TENCENT_TRANSPORT_PID=
TENCENT_STREAM_ACTIVE=0
CHAT_ID=
TENCENT_TEXT_TEST=0
fail() {
    # A text-test collector uses a private delta file. Keep its safe failure
    # message on the extension's original stream instead of losing it there.
    if [ "$TENCENT_TEXT_TEST" = 1 ]; then public "$1" >&7; else public "$1"; fi
    exit 1
}
tencent_stop_request() {
    [ "$TENCENT_STREAM_ACTIVE" = 1 ] && [ -n "$CHAT_ID" ] && [ -n "$WORK" ] || return 0
    # Local audio cancellation belongs to the unchanged voice core. This is a
    # separately bounded best-effort server cancellation, never a model retry.
    curl --silent --show-error --proto '=https' --connect-timeout 1 --max-time 2 \
        --config "$WORK/curl-config" --output /dev/null "$API_BASE$STOP_PATH/$CHAT_ID" >/dev/null 2>&1 || :
    TENCENT_STREAM_ACTIVE=0
}
tencent_voice_cleanup() {
    if [ -n "$TENCENT_TRANSPORT_PID" ]; then
        kill "$TENCENT_TRANSPORT_PID" 2>/dev/null || :
        wait "$TENCENT_TRANSPORT_PID" 2>/dev/null || :
        TENCENT_TRANSPORT_PID=
    fi
    tencent_stop_request
    cleanup
    [ -z "$cookie_pending" ] || rm -f "$cookie_pending"
}
trap tencent_voice_cleanup EXIT

tencent_voice_account() {
    tencent_codec || fail '协议组件无法加载，请重新上传完整候选脚本。'
    tencent_load_cookie && tencent_cookie_available || fail '请先在扩展中完成账户登录。原记录保留。'
}
tencent_optional_result() {
    local result=$1 code
    code=$(tencent_get code "$result" 2>/dev/null || :)
    [ -z "$code" ] || [ "$code" = 0 ] || return 1
    code=$(tencent_get error.code "$result" 2>/dev/null || :)
    [ -z "$code" ] || [ "$code" = 0 ] || return 1
}
models() {
    tencent_voice_account
    put agent "$AGENT_ID"
    "$TOOL" object agentId "$WORK/agent" > "$WORK/form"
    tencent_http POST /api/agent/model/list "$WORK/models" || request_failed
    tencent_optional_result "$WORK/models" || fail '平台未接受模型列表请求，原列表保留。'
    "$CODEC" tencent-models < "$WORK/models" > "$WORK/options" || fail '未取得真实模型条目，原列表保留；请检查官网账户权限。'
    cat "$WORK/options"
}
tencent_state_path() {
    CHAT_STATE=${LX06_TENCENT_CHAT_STATE:-$WORK/tencent-chat}
    if [ -n "${LX06_TENCENT_CHAT_STATE:-}" ]; then
        case "$CHAT_STATE" in /tmp/lx06-account-mic.*/tencent-chat) :;; *) fail '会话状态路径无效，请重新唤醒。';; esac
        local dir=${CHAT_STATE%/*} row mode links owner rest
        [ -d "$dir" ] && [ ! -L "$dir" ] || fail '会话目录异常，请重新唤醒。'
        row=$(LC_ALL=C ls -ldn "$dir") || fail '会话目录异常。'
        IFS=' ' read -r mode links owner rest <<META
$row
META
        [ "$mode" = drwx------ ] && [ "$owner" = 0 ] || fail '会话目录权限异常。'
    fi
    [ ! -L "$CHAT_STATE" ] || fail '会话状态文件异常。'
}
tencent_chat_id() {
    tencent_state_path
    CHAT_ID=
    if [ -e "$CHAT_STATE" ]; then
        tencent_regular "$CHAT_STATE" || fail '会话状态文件异常，请重新唤醒。'
        saved_subject=$(get subject "$CHAT_STATE" 2>/dev/null || :)
        saved_model=$(get model "$CHAT_STATE" 2>/dev/null || :)
        [ "$saved_subject" = "$old_subject" ] && [ "$saved_model" = "$model" ] || fail '当前账户或模型已变更，请结束后重新唤醒。'
        CHAT_ID=$(get id "$CHAT_STATE" 2>/dev/null || :)
    else
        # Never silently discard the history of an already-running voice turn.
        if "$CODEC" get input.1 < "$WORK/request" >/dev/null 2>&1; then fail '会话状态已清理，请重新唤醒后继续。'; fi
        put agent "$AGENT_ID"; put force true
        # Exact documented frontend request: forceNew is a JSON boolean.
        { printf '{"agentId":'; "$TOOL" quote < "$WORK/agent"; printf ',"forceNew":true}'; } > "$WORK/form"
        tencent_http POST "$GENERATE_PATH" "$WORK/generated" || request_failed
        tencent_optional_result "$WORK/generated" || fail '平台未接受新会话请求。'
        CHAT_ID=$(tencent_get id "$WORK/generated" 2>/dev/null || :)
    fi
    case "$CHAT_ID" in ''|*[!a-zA-Z0-9_-]*) fail '平台未返回有效会话编号。';; esac
    [ "${#CHAT_ID}" -le 128 ] || fail '平台返回会话编号过长。'
    if [ ! -e "$CHAT_STATE" ]; then
        put chat_id "$CHAT_ID"; put bound_subject "$old_subject"; put model "$model"
        pending=$(mktemp "${CHAT_STATE%/*}/.tencent-chat.XXXXXX")
        "$TOOL" object id "$WORK/chat_id" subject "$WORK/bound_subject" model "$WORK/model" > "$pending" || fail '无法建立本地会话状态。'
        chmod 600 "$pending"; mv -f "$pending" "$CHAT_STATE"; pending=
    fi
}
tencent_stream_start() {
    {
        printf 'header = "Content-Type: application/json"\nheader = "Accept: text/event-stream"\n'
        printf 'header = "Origin: %s"\nheader = "Referer: %s/"\n' "$SITE" "$SITE"
        printf 'header = "X-Source: web"\nheader = "X-Requested-With: XMLHttpRequest"\nheader = "chat_version: v1"\n'
        printf 'header = "X-AgentID: %s"\n' "$AGENT_ID"
        printf 'cookie = "%s"\ncookie-jar = "%s"\n' "$WORK/cookies" "$WORK/cookies-next"
    } > "$WORK/curl-config"
    TENCENT_STREAM_ACTIVE=1
    (ulimit -f 2048; exec curl --no-buffer --fail --silent --show-error --proto '=https' \
        --connect-timeout 12 --max-time 120 --max-filesize 1048576 --config "$WORK/curl-config" \
        --data-binary "@$WORK/form" --output "$WORK/stream" --write-out '%{http_code}' \
        "$API_BASE$CHAT_PATH/$CHAT_ID" 6>&- > "$WORK/http-status" 2>/dev/null) &
    TENCENT_TRANSPORT_PID=$!
}
hunyuan_inference() {
    tencent_voice_account
    model=$(field model)
    case "$model" in ''|*[!a-zA-Z0-9._:/-]*) fail '请先获取真实模型列表，选择模型并保存。';; esac
    [ "${#model}" -le 128 ] || fail '模型编号过长。'
    # Validate the entire complete user turn before creating a cloud session.
    put model "$model"; put agent "$AGENT_ID"
    "$CODEC" tencent-request "$WORK/model" "$WORK/agent" < "$WORK/request" > "$WORK/validated-body" || fail '对话消息格式无效。'
    tencent_chat_id
    mv "$WORK/validated-body" "$WORK/form"
    mkfifo "$WORK/stream"; exec 6<>"$WORK/stream"
    "$CODEC" tencent-stream < "$WORK/stream" 6>&- &
    STREAM_PID=$!
    tencent_stream_start
    transport_ok=0; wait "$TENCENT_TRANSPORT_PID" && transport_ok=1
    TENCENT_TRANSPORT_PID=
    exec 6>&-
    parser_ok=0; wait "$STREAM_PID" && parser_ok=1
    STREAM_PID=
    status=$(cat "$WORK/http-status" 2>/dev/null || printf '%s' 000)
    [ "$transport_ok" = 1 ] || request_failed
    case "$status" in 2??) :;; *) request_failed;; esac
    [ "$parser_ok" = 1 ] || fail '平台回答未完整结束，后续播报已停止。'
    TENCENT_STREAM_ACTIVE=0
    if [ -f "$WORK/cookies-next" ] && [ ! -L "$WORK/cookies-next" ]; then
        chmod 600 "$WORK/cookies-next"; mv -f "$WORK/cookies-next" "$WORK/cookies"
    fi
    # Response cookie rotation is committed only after the same UID is proven.
    tencent_identity && [ "$old_subject" = "$subject" ] || fail '回答已结束，但账户复核未通过；原登录记录保留，请检查账户状态。'
    tencent_save_cookie || fail '无法保存已复核的账户会话。'
    printf '%s\n' '{"done":true}'
}
model_request() { prepare; hunyuan_inference; }
text_test() {
    question=$(field question); model=$(field model)
    [ -n "$question" ] || fail '请输入测试问题。'
    put question "$question"
    { printf '{"values":'; cat "$WORK/values"; printf ',"input":[{"role":"user","content":'; "$TOOL" quote < "$WORK/question"; printf '}]}'; } > "$WORK/test-request"
    mv "$WORK/test-request" "$WORK/request"
    exec 7>&1; TENCENT_TEXT_TEST=1
    hunyuan_inference > "$WORK/test-events"
    TENCENT_TEXT_TEST=0; exec 7>&-
    : > "$WORK/answer"
    while IFS= read -r event; do printf '%s' "$event" | "$TOOL" get delta >> "$WORK/answer" 2>/dev/null || :; done < "$WORK/test-events"
    "$TOOL" clip 1800 < "$WORK/answer" > "$WORK/public"
    "$TOOL" object message "$WORK/public"
}
account_load() {
    prepare; tencent_codec || fail '协议组件无法加载。'
    if ! tencent_load_cookie || ! tencent_identity || [ "$old_subject" != "$subject" ]; then
        ui_settings login '尚未取得有效的音箱账户会话；语音候选尚未真机验收。'; return
    fi
    tencent_save_cookie || fail '无法保存已复核的账户会话。'
    if ! "$SETTINGS" has-options "$0"; then (models) || public '尚未取得模型目录，请点击更新模型列表。'; fi
    ui_settings configure '账户身份检查通过。此语音候选尚未真实账户与真机验收；额度请到官网查看。'
}
account_status() {
    tencent_voice_account
    if ! tencent_identity || [ "$old_subject" != "$subject" ]; then ui_public login '会话已失效或平台要求验证，原记录保留。'; return; fi
    tencent_save_cookie || fail '无法保存已复核的账户会话。'
    ui_public configure '账户身份检查通过。语音与长期会话仍待实际验收；额度请到官网查看。'
}
dispatch() {
    prepare; tencent_codec || fail '协议组件无法加载。'
    case "$1" in
        login|website) tencent_publish_login;;
        sms-login) tencent_sms_login; (models) || public '登录已保存，请重试获取模型目录。';;
        status) account_status;; models) models;; test) text_test;;
        logout) tencent_logout; account_forget_model_options;;
        *) fail '未知操作。';;
    esac
}
# No guessed model and no microphone/audio process before the user selects a
# genuine catalogue entry. This precedes, and does not alter, the stable tail.
if [ "${1:-}" = --session-worker ] && [ -z "${MODEL_ID:-}" ]; then
    fail '请先在扩展中登录、获取真实模型列表并保存一个模型。'
fi
# Uninstall is independent from stdin/network. The surrounding Web manager
# stops this script's trees before this entry; only this provider is removed.
if [ "${1:-}" = --uninstall ]; then
    [ "$(id -u)" = 0 ] || exit 1
    [ ! -e "$ROOT" ] && [ ! -L "$ROOT" ] && exit 0
    [ -d "$ROOT" ] && [ ! -L "$ROOT" ] || exit 1
    ACCOUNT=$ROOT/$PROVIDER
    if [ -e "$ACCOUNT" ] || [ -L "$ACCOUNT" ]; then
        [ -d "$ACCOUNT" ] && [ ! -L "$ACCOUNT" ] || exit 1
        for f in credentials.json session.cookies lock; do [ ! -L "$ACCOUNT/$f" ] || exit 1; done
        exec 9>"$ACCOUNT/lock"; flock -n 9 || exit 1
        rm -f "$ACCOUNT/credentials.json" "$ACCOUNT/session.cookies" "$ACCOUNT/lock"
        rmdir "$ACCOUNT" 2>/dev/null || :
    fi
    "$SETTINGS" forget "$0" || exit 1
    rm -f "/tmp/lx06-$PROVIDER-resident.lock" "/tmp/lx06-wake-${0##*/}.event"
    exit 0
fi
