# Standalone research adapter for the published Claude Code manual PKCE flow.
# Public installed-app client ID, NOT a secret or an API key. The official page
# identifies this upstream client as Claude Code. Server acceptance of this
# independently implemented speaker, subscription model access and audio remain
# unverified; do not impersonate CLI headers, billing identity or system prompts.
PROVIDER=claude
CLAUDE_CLIENT=9d1c250a-e61b-44d9-88ed-5944d1962f5e
CLAUDE_AUTHORIZE=https://claude.com/cai/oauth/authorize
CLAUDE_REDIRECT=https://platform.claude.com/oauth/code/callback
TOKEN_URL=https://platform.claude.com/v1/oauth/token
BASE_URL=https://api.anthropic.com/v1
CLAUDE_PROFILE=https://api.anthropic.com/api/oauth/profile
CLAUDE_SCOPE='user:profile user:inference'
REQUIRED_SCOPE=user:inference
MODEL_LIST_KEY=data
LOGIN_PENDING=/tmp/lx06-claude-login
CLAUDE_TEXT_TEST=0
provider_preconnect() { HTTP_WARM_URL=https://api.anthropic.com/; }
provider_headers() {
    printf '%s\n' 'header = "anthropic-version: 2023-06-01"' 'header = "anthropic-beta: oauth-2025-04-20"' \
        'user-agent = "LX06-XiaoAI-WebAdmin/claude-research (Linux; armv7l)"'
}
fail() {
    if [ "$CLAUDE_TEXT_TEST" = 1 ]; then public "$1" >&7; else public "$1"; fi
    exit 1
}
claude_private_dir() {
    [ -d "$1" ] && [ ! -L "$1" ] || return 1
    set -- $(LC_ALL=C ls -ldn "$1" 2>/dev/null)
    [ "${1:-}" = drwx------ ] && [ "${3:-}" = 0 ]
}
claude_private_file() {
    [ -f "$1" ] && [ ! -L "$1" ] || return 1
    set -- $(LC_ALL=C ls -ln "$1" 2>/dev/null)
    [ "${1:-}" = -rw------- ] && [ "${2:-}" = 1 ] && [ "${3:-}" = 0 ]
}
prepare() {
    for dir in "$ROOT" "$ROOT/$PROVIDER"; do
        if [ -e "$dir" ] || [ -L "$dir" ]; then claude_private_dir "$dir" || fail 'Claude 账户目录权限异常，原记录保留。'; fi
    done
    for file in "$ROOT/$PROVIDER/credentials.json" "$ROOT/$PROVIDER/lock"; do
        if [ -e "$file" ] || [ -L "$file" ]; then claude_private_file "$file" || fail 'Claude 账户文件权限异常，原记录保留。'; fi
    done
    account_common_prepare
    provider_codec_runtime || fail '协议组件无法加载，请重新上传完整候选脚本。'
}
claude_get() { "$CODEC" get "$1" < "$2"; }
claude_uuid() {
    case "$1" in ????????-????-????-????-????????????) :;; *) return 1;; esac
    case "$1" in *[!a-fA-F0-9-]*) return 1;; esac
}
claude_pending_clear() {
    if [ -e "$LOGIN_PENDING" ] || [ -L "$LOGIN_PENDING" ]; then
        claude_private_dir "$LOGIN_PENDING" || fail '临时授权目录异常，原账户保留。'
        for f in verifier state created link; do rm -f "$LOGIN_PENDING/$f"; done
        rmdir "$LOGIN_PENDING" || fail '临时授权尚未清理，请稍后重试。'
    fi
}
claude_pending_load() {
    claude_private_dir "$LOGIN_PENDING" || fail '请先点击登录账户。'
    for f in verifier state created link; do claude_private_file "$LOGIN_PENDING/$f" || fail '临时授权记录异常，请重新登录。'; done
    created=$(cat "$LOGIN_PENDING/created")
    case "$created" in ''|*[!0-9]*) fail '临时授权时间无效，请重新登录。';; esac
    read -r uptime rest < /proc/uptime; now=${uptime%%.*}
    if [ "$created" -gt "$now" ] || [ "$((now-created))" -gt 300 ]; then
        claude_pending_clear; fail '本次授权已过期，请重新登录。'
    fi
    for f in verifier state link; do cp "$LOGIN_PENDING/$f" "$WORK/$f"; done
}
login() {
    put client "$CLAUDE_CLIENT"; put scope "$CLAUDE_SCOPE"; put redirect "$CLAUDE_REDIRECT"
    put response code; put method S256; put manual true
    "$TOOL" random | tr -d '\n' > "$WORK/verifier"
    "$TOOL" random | tr -d '\n' > "$WORK/state"
    "$TOOL" pkce < "$WORK/verifier" | tr -d '\n' > "$WORK/challenge"
    query=$("$TOOL" form code "$WORK/manual" client_id "$WORK/client" response_type "$WORK/response" redirect_uri "$WORK/redirect" scope "$WORK/scope" code_challenge "$WORK/challenge" code_challenge_method "$WORK/method" state "$WORK/state")
    put link "$CLAUDE_AUTHORIZE?$query"
    claude_pending_clear; mkdir -m 700 "$LOGIN_PENDING" || fail '无法保存本次授权。'
    for f in verifier state link; do cp "$WORK/$f" "$LOGIN_PENDING/$f"; chmod 600 "$LOGIN_PENDING/$f"; done
    read -r uptime rest < /proc/uptime; printf '%s' "${uptime%%.*}" > "$LOGIN_PENDING/created"; chmod 600 "$LOGIN_PENDING/created"
    put step authorize
    put message '打开官方授权页面（显示 Claude Code）。完成后将官网显示的完整“授权码#状态”填到下方，5 分钟内有效。此独立候选尚未真实账号验收。'
    "$TOOL" object step "$WORK/step" message "$WORK/message" link "$WORK/link"
}
claude_profile() {
    token_safe "$access" && [ "${#access}" -le 8192 ] || fail 'Claude 未返回有效访问凭据。'
    printf 'header = "Authorization: Bearer %s"\n' "$access" > "$WORK/auth"
    printf '%s\n' 'header = "Content-Type: application/json"' 'user-agent = "LX06-XiaoAI-WebAdmin/claude-research (Linux; armv7l)"' >> "$WORK/auth"
    http GET "$CLAUDE_PROFILE" "$WORK/profile" "$WORK/auth" || fail 'Claude 账户身份检查未通过，原授权保留。'
    subject=$(claude_get account.uuid "$WORK/profile" 2>/dev/null || :)
    organization=$(claude_get organization.uuid "$WORK/profile" 2>/dev/null || :)
    claude_uuid "$subject" && claude_uuid "$organization" || fail 'Claude 未返回可校验的账户和组织身份，原授权保留。'
}
claude_save_tokens() {
    access=$(claude_get access_token "$WORK/token" 2>/dev/null || :)
    token_safe "$access" && [ "${#access}" -le 8192 ] || fail 'Claude 访问凭据格式无效。'
    kind=$(claude_get token_type "$WORK/token" 2>/dev/null || :)
    [ "$kind" = Bearer ] || [ "$kind" = bearer ] || fail 'Claude 返回不支持的凭据类型。'
    seconds=$(claude_get expires_in "$WORK/token" 2>/dev/null || :)
    expiry_valid "$seconds" || fail 'Claude 凭据有效期无效。'
    refresh=$(claude_get refresh_token "$WORK/token" 2>/dev/null || :)
    if [ -z "$refresh" ] && [ "$SAVING_REFRESH" = 1 ]; then refresh=$(claude_get refresh_token "$RECORD"); fi
    token_safe "$refresh" && [ "${#refresh}" -le 8192 ] || fail '未取得音箱独立续期凭据，原授权保留。'
    scope=$(claude_get scope "$WORK/token" 2>/dev/null || :)
    if [ -z "$scope" ] && [ "$SAVING_REFRESH" = 1 ]; then scope=$(claude_get scope "$RECORD"); fi
    has_scope "$scope" user:profile && has_scope "$scope" user:inference || fail 'Claude 授权缺少身份或对话权限，原授权保留。'
    for pair in account.uuid organization.uuid; do
        claimed=$(claude_get "$pair" "$WORK/token" 2>/dev/null || :)
        expected=$subject; [ "$pair" != organization.uuid ] || expected=$organization
        [ -z "$claimed" ] || [ "$claimed" = "$expected" ] || fail 'Claude 令牌和身份不一致，原授权保留。'
    done
    put access "$access"; put refresh "$refresh"; put scope "$scope"; put client "$CLAUDE_CLIENT"
    put subject "$subject"; put organization "$organization"; put expiry "$(( $(date +%s) + seconds ))"
    pending=$(mktemp "$ACCOUNT/.credentials.XXXXXX")
    "$TOOL" object access_token "$WORK/access" refresh_token "$WORK/refresh" scope "$WORK/scope" expires_at "$WORK/expiry" client_id "$WORK/client" subject "$WORK/subject" organization "$WORK/organization" > "$pending" || fail '无法保存 Claude 账户。'
    chmod 600 "$pending"; mv -f "$pending" "$RECORD"; pending=
}
complete_login() {
    claude_pending_load
    full=$(field auth_code)
    [ "${#full}" -le 2048 ] || fail '授权码过长，请重新复制官网显示的完整内容。'
    case "$full" in *'#'*) code=${full%%#*}; supplied_state=${full#*#};; *) fail '请填写官网显示的完整“授权码#状态”，不要只复制前半段。';; esac
    case "$code" in ''|*[!a-zA-Z0-9._~+/=-]*) fail '授权码格式无效。';; esac
    case "$supplied_state" in ''|*[!a-zA-Z0-9._~-]*) fail '授权状态格式无效。';; esac
    [ "$supplied_state" = "$(cat "$WORK/state")" ] || fail '授权状态不匹配，请使用本次登录页面显示的完整授权码。'
    put code "$code"; unset full code supplied_state
    put client "$CLAUDE_CLIENT"; put redirect "$CLAUDE_REDIRECT"; put grant authorization_code
    "$TOOL" object grant_type "$WORK/grant" code "$WORK/code" state "$WORK/state" client_id "$WORK/client" code_verifier "$WORK/verifier" redirect_uri "$WORK/redirect" > "$WORK/form"
    printf '%s\n' 'header = "Content-Type: application/json"' > "$WORK/token-config"
    # Each code/state is consumed before the single exchange. Network errors
    # never replay a one-use code or remove a previously working account.
    claude_pending_clear
    http POST "$TOKEN_URL" "$WORK/token" "$WORK/token-config" || fail 'Claude 未接受本次授权码，原账户保留，请重新授权。'
    access=$(claude_get access_token "$WORK/token" 2>/dev/null || :); claude_profile
    SAVING_REFRESH=0
    if [ -f "$RECORD" ]; then
        [ "$(claude_get subject "$RECORD")" = "$subject" ] && [ "$(claude_get organization "$RECORD")" = "$organization" ] || fail '账户或组织不同，请先退出本地账户再切换。'
        SAVING_REFRESH=1
    fi
    claude_save_tokens; account_forget_model_options
    ui_public configure 'Claude 账户身份检查通过。此独立客户端的模型权限、语音与长期稳定性仍待真实验收。请先更新模型列表。'
}
ensure_access() {
    claude_private_file "$RECORD" || fail '请先在扩展中登录 Claude 账户。'
    [ "$(claude_get client_id "$RECORD")" = "$CLAUDE_CLIENT" ] || fail 'Claude 授权客户端不匹配，原记录保留。'
    old_subject=$(claude_get subject "$RECORD"); old_organization=$(claude_get organization "$RECORD")
    claude_uuid "$old_subject" && claude_uuid "$old_organization" || fail 'Claude 账户身份记录无效。'
    scope=$(claude_get scope "$RECORD")
    has_scope "$scope" user:profile && has_scope "$scope" user:inference || fail 'Claude 账户缺少所需权限，请重新授权。'
    expiry=$(claude_get expires_at "$RECORD")
    case "$expiry" in ''|*[!0-9]*|????????????*) fail 'Claude 凭据有效期无效。';; esac
    if [ "$expiry" -le "$(( $(date +%s) + 90 ))" ]; then
        refresh=$(claude_get refresh_token "$RECORD"); token_safe "$refresh" || fail 'Claude 续期凭据无效。'
        put refresh "$refresh"; put client "$CLAUDE_CLIENT"; put scope "$scope"; put grant refresh_token
        "$TOOL" object grant_type "$WORK/grant" refresh_token "$WORK/refresh" client_id "$WORK/client" scope "$WORK/scope" > "$WORK/form"
        printf '%s\n' 'header = "Content-Type: application/json"' > "$WORK/token-config"
        http POST "$TOKEN_URL" "$WORK/token" "$WORK/token-config" || fail 'Claude 账户续期失败，原记录保留；请检查网络或重新登录。'
        access=$(claude_get access_token "$WORK/token" 2>/dev/null || :); claude_profile
        [ "$subject" = "$old_subject" ] && [ "$organization" = "$old_organization" ] || fail '续期后的 Claude 身份发生变化，原记录保留。'
        SAVING_REFRESH=1; claude_save_tokens
    fi
    access=$(claude_get access_token "$RECORD"); token_safe "$access" || fail 'Claude 访问凭据无效。'
    printf 'header = "Authorization: Bearer %s"\n' "$access" > "$WORK/auth"; provider_headers >> "$WORK/auth"
}
models() {
    ensure_access
    http GET "$BASE_URL/models?limit=100" "$WORK/models" "$WORK/auth" || request_failed
    "$CODEC" claude-models < "$WORK/models" > "$WORK/options" || fail '未取得完整真实模型目录，原选择保留；此候选最多接收 64 项且不猜测模型。'
    cat "$WORK/options"
}
claude_inference() {
    model=$(field model); [ -n "$model" ] || fail '请先获取真实模型列表，选择模型并保存。'
    put model "$model"
    "$CODEC" claude-request "$WORK/model" < "$WORK/request" > "$WORK/form" || fail 'Claude 对话消息格式无效。'
    ensure_access
    # Refresh may replace WORK/form. Rebuild from the untouched complete turn.
    "$CODEC" claude-request "$WORK/model" < "$WORK/request" > "$WORK/form" || fail 'Claude 对话消息格式无效。'
    printf '%s\n' 'header = "Content-Type: application/json"' 'header = "Accept: text/event-stream"' >> "$WORK/auth"
    mkfifo "$WORK/stream"; exec 6<>"$WORK/stream"
    "$CODEC" claude-stream < "$WORK/stream" 6>&- & STREAM_PID=$!
    transport_ok=0; http POST "$BASE_URL/messages" "$WORK/stream" "$WORK/auth" streaming && transport_ok=1
    exec 6>&-; parser_ok=0; wait "$STREAM_PID" && parser_ok=1; STREAM_PID=
    [ "$transport_ok" = 1 ] || request_failed
    [ "$parser_ok" = 1 ] || fail 'Claude 回答未完整结束，后续播报已停止；请查看官网权限或更新候选脚本。'
    printf '%s\n' '{"done":true}'
}
model_request() { prepare; claude_inference; }
text_test() {
    question=$(field question); [ -n "$question" ] || fail '请输入测试问题。'
    put question "$question"
    { printf '{"values":'; cat "$WORK/values"; printf ',"input":[{"role":"user","content":'; "$TOOL" quote < "$WORK/question"; printf '}]}'; } > "$WORK/test-request"
    mv "$WORK/test-request" "$WORK/request"
    exec 7>&1; CLAUDE_TEXT_TEST=1; claude_inference > "$WORK/test-events"; CLAUDE_TEXT_TEST=0; exec 7>&-
    : > "$WORK/answer"
    while IFS= read -r event; do printf '%s' "$event" | "$TOOL" get delta >> "$WORK/answer" 2>/dev/null || :; done < "$WORK/test-events"
    "$TOOL" clip 1800 < "$WORK/answer" > "$WORK/public"; "$TOOL" object message "$WORK/public"
}
request_failed() {
    case "${status:-}" in
        400|422) fail 'Claude 拒绝当前请求格式或客户端，请更新候选脚本；没有改用 API Key。';;
        401) fail 'Claude 登录凭据未被接受，请重新授权；原记录保留。';;
        402|403) fail 'Claude 未允许此客户端或当前订阅调用该模型，请在官网确认权限；不会伪装成官方 CLI。';;
        429) fail 'Claude 请求频率或账户额度受限，请稍后再试。';;
        529|503) fail 'Claude 服务暂时繁忙，请稍后再试。';;
        *) fail 'Claude 请求失败，请检查网络或稍后重试。';;
    esac
}
account_load() {
    prepare
    if [ -e "$LOGIN_PENDING" ] || [ -L "$LOGIN_PENDING" ]; then
        if (claude_pending_load); then
            claude_pending_load; put step authorize; put message '请完成本次官网授权，填入完整“授权码#状态”。'
            "$TOOL" object step "$WORK/step" message "$WORK/message" link "$WORK/link"; return
        fi
    fi
    if [ ! -f "$RECORD" ]; then ui_settings login '此为独立 Claude 研究候选，尚未真实账号或语音验收。'; return; fi
    if ! (ensure_access); then ui_settings login 'Claude 登录检查未通过，原记录保留，请检查网络或重新授权。'; return; fi
    ui_settings configure 'Claude 授权记录有效。请先更新模型列表；模型调用、语音和长期续期仍待实际验收。'
}
account_status() {
    ensure_access; claude_profile
    [ "$subject" = "$old_subject" ] && [ "$organization" = "$old_organization" ] || fail 'Claude 账户身份不匹配，原记录保留。'
    ui_public configure 'Claude 账户身份检查通过。剩余额度请到官网查看，此候选不推测可用额度。'
}
logout() {
    claude_pending_clear; rm -f "$RECORD"; account_forget_model_options
    ui_public login '已删除音箱本地 Claude 授权。撤销平台授权请到 Claude 官网操作。'
}
provider_uninstall() { claude_pending_clear; }
dispatch() {
    prepare
    case "$1" in
        login) login;; complete-login) complete_login;; models) models;; status) account_status;; test) text_test;; logout) logout;;
        website) put link https://claude.ai/; put message '在 Claude 官网检查账户、订阅和额度。'; "$TOOL" object message "$WORK/message" link "$WORK/link";;
        *) fail '未知操作。';;
    esac
}
# No audio worker or guessed model before a genuine model choice is saved.
if [ "${1:-}" = --session-worker ] && [ -z "${MODEL_ID:-}" ]; then
    fail '请先在扩展中登录、获取真实模型列表并保存模型。'
fi
