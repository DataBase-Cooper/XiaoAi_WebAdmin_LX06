# Gemini CLI account protocol, derived from Google's Apache-2.0 public source.
# This is a build-time fragment, joined with account-common.sh and account-voice.sh.
# No API key, browser Cookie import, computer inference relay or device deployment.
# Protocol source: google-gemini/gemini-cli @6814e00d6b148c3a1d57244d5d7040f7c541009d.
PROVIDER=gemini
TOKEN_URL=https://oauth2.googleapis.com/token
BASE_URL=https://cloudcode-pa.googleapis.com/v1internal
REQUIRED_SCOPE=https://www.googleapis.com/auth/cloud-platform
MODEL_LIST_KEY=buckets
GEMINI_CLIENT=681255809395-oo8ft2oprdrnp9e3aqf6av3hmdib135j.apps.googleusercontent.com
# Public installed-application client value, not a user's credential. Upstream
# explicitly publishes it for the desktop/authorization-code client.
GEMINI_CLIENT_SECRET=${GEMINI_CLIENT_SECRET:-}
LOGIN_PENDING=/tmp/lx06-gemini-login
provider_preconnect() { HTTP_WARM_URL=https://cloudcode-pa.googleapis.com/; }
provider_headers() {
    printf '%s\n' 'user-agent = "LX06-XiaoAI-WebAdmin/experimental (Linux; armv7l)"'
}
provider_require_codec() {
    if command -v provider_codec_runtime >/dev/null 2>&1; then
        provider_codec_runtime || fail '通用协议组件暂时不可用，请稍后重试。'
    fi
    [ -x "${CODEC:-}" ] || fail '脚本缺少通用协议组件，请重新上传完整脚本。'
}
codec_get() { "$CODEC" get "$1" < "$2"; }
refresh_form() {
    put clientsecret "$GEMINI_CLIENT_SECRET"
    form grant_type "$WORK/grant" client_id "$WORK/client" client_secret "$WORK/clientsecret" refresh_token "$WORK/refresh"
}
gemini_private_dir() {
    [ -d "$1" ] && [ ! -L "$1" ] || return 1
    set -- $(LC_ALL=C ls -ldn "$1" 2>/dev/null)
    [ "${1:-}" = drwx------ ] && [ "${3:-}" = 0 ]
}
gemini_private_file() {
    [ -f "$1" ] && [ ! -L "$1" ] || return 1
    set -- $(LC_ALL=C ls -ln "$1" 2>/dev/null)
    [ "${1:-}" = -rw------- ] && [ "${2:-}" = 1 ] && [ "${3:-}" = 0 ]
}
gemini_pending_clear() {
    if [ -e "$LOGIN_PENDING" ] || [ -L "$LOGIN_PENDING" ]; then
        gemini_private_dir "$LOGIN_PENDING" || fail '临时授权目录异常，原账户保留。'
        for f in verifier redirect state created link; do rm -f "$LOGIN_PENDING/$f"; done
        rmdir "$LOGIN_PENDING" || fail '临时授权尚未清理，请稍后重试。'
    fi
}
gemini_pending_load() {
    gemini_private_dir "$LOGIN_PENDING" || fail '请先点击登录账户。'
    for f in verifier redirect state created link; do
        gemini_private_file "$LOGIN_PENDING/$f" || fail '临时授权记录异常，请重新登录。'
    done
    created=$(cat "$LOGIN_PENDING/created")
    case "$created" in ''|*[!0-9]*) fail '临时授权时间无效，请重新登录。';; esac
    read -r uptime rest < /proc/uptime
    now=${uptime%%.*}
    if [ "$created" -gt "$now" ] || [ "$(( now - created ))" -gt 300 ]; then
        gemini_pending_clear
        fail '本次授权已过期，请重新登录。'
    fi
    for f in verifier redirect state link; do cp "$LOGIN_PENDING/$f" "$WORK/$f"; done
}
login() {
    put client "$GEMINI_CLIENT"
    put scope 'https://www.googleapis.com/auth/cloud-platform https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/userinfo.profile'
    put redirect https://codeassist.google.com/authcode
    put response code; put access offline; put method S256
    "$TOOL" random > "$WORK/verifier"; "$TOOL" random > "$WORK/state"
    for f in verifier state; do value=$(cat "$WORK/$f"); put "$f" "$value"; done
    "$TOOL" pkce < "$WORK/verifier" | tr -d '\n' > "$WORK/challenge"
    query=$("$TOOL" form client_id "$WORK/client" redirect_uri "$WORK/redirect" response_type "$WORK/response" access_type "$WORK/access" scope "$WORK/scope" state "$WORK/state" code_challenge_method "$WORK/method" code_challenge "$WORK/challenge")
    put link "https://accounts.google.com/o/oauth2/v2/auth?$query"
    gemini_pending_clear
    mkdir -m 700 "$LOGIN_PENDING" || fail '无法保存本次授权。'
    for f in verifier redirect state link; do cp "$WORK/$f" "$LOGIN_PENDING/$f"; chmod 600 "$LOGIN_PENDING/$f"; done
    read -r uptime rest < /proc/uptime
    printf '%s' "${uptime%%.*}" > "$LOGIN_PENDING/created"
    chmod 600 "$LOGIN_PENDING/created"
    put message '打开 Google 官方授权页。完成后把官网显示的一次性授权码填到下方，点击完成登录；5 分钟内有效。'
    put ui_step authorize
    "$TOOL" object step "$WORK/ui_step" message "$WORK/message" link "$WORK/link"
}
complete_login() {
    provider_require_codec
    gemini_pending_load
    code=$(field auth_code)
    case "$code" in ''|*[!a-zA-Z0-9._~+/=-]*) fail '请填写官网显示的一次性授权码。';; esac
    [ "${#code}" -le 2048 ] || fail '授权码过长，请重新复制。'
    put code "$code"; unset code
    put client "$GEMINI_CLIENT"; put clientsecret "$GEMINI_CLIENT_SECRET"; put grant authorization_code
    form grant_type "$WORK/grant" client_id "$WORK/client" client_secret "$WORK/clientsecret" code "$WORK/code" code_verifier "$WORK/verifier" redirect_uri "$WORK/redirect"
    # Consume before exchange: a failed one-use authorization is never replayed.
    gemini_pending_clear
    http POST "$TOKEN_URL" "$WORK/token" || fail 'Google 未接受授权码；原账户保留，请重新登录。'
    access=$(get access_token "$WORK/token" 2>/dev/null || :)
    token_safe "$access" || fail 'Google 没有返回有效凭据。'
    printf 'header = "Authorization: Bearer %s"\n' "$access" > "$WORK/auth"
    http GET https://www.googleapis.com/oauth2/v2/userinfo "$WORK/identity" "$WORK/auth" || fail 'Google 账户身份检查未通过；原账户保留。'
    subject=$(get id "$WORK/identity" 2>/dev/null || :)
    case "$subject" in ''|*[!0-9]*|?????????????????????????????????*) fail 'Google 账户身份格式无效；原账户保留。';; esac
    if [ -f "$RECORD" ]; then
        old=$(get subject "$RECORD" 2>/dev/null || :)
        [ "$old" = "$subject" ] || fail '账户不同，请先退出本地账户再切换账号。'
        # Google may omit a new refresh token for an already granted account.
        SAVING_REFRESH=1
    else SAVING_REFRESH=0; fi
    put subject "$subject"
    save_tokens
    if ! (gemini_setup); then
        ui_public configure 'Google 授权已保存，Gemini Code Assist 资格或项目尚未就绪。请查看上方平台提示，再点击账户状态重试。'
        return 1
    fi
    ui_public configure 'Gemini 登录成功，音箱可直接连接 Code Assist。模型与额度以账户返回结果为准。'
}
gemini_project_safe() {
    case "$1" in ''|*[!a-zA-Z0-9._:-]*|?????????????????????????????????????????????????????????????????????????????????????????????????????????????????????????????????*) return 1;; esac
}
gemini_profile_save() {
    gemini_project_safe "$project" || fail '平台未提供有效的 Code Assist 项目。'
    put project "$project"; put tier "$tier"
    [ ! -L "$ACCOUNT/profile.json" ] || fail '账户项目文件异常。'
    pending=$(mktemp "$ACCOUNT/.profile.XXXXXX")
    "$TOOL" object project "$WORK/project" tier "$WORK/tier" > "$pending" || fail '无法保存账户项目。'
    chmod 600 "$pending"; mv -f "$pending" "$ACCOUNT/profile.json"; pending=
}
gemini_setup() {
    provider_require_codec
    ensure_access
    printf '%s' '{"metadata":{"ideType":"IDE_UNSPECIFIED","platform":"PLATFORM_UNSPECIFIED","pluginType":"GEMINI"}}' > "$WORK/form"
    printf '%s\n' 'header = "Content-Type: application/json"' >> "$WORK/auth"
    http POST "$BASE_URL:loadCodeAssist" "$WORK/load" "$WORK/auth" || request_failed
    project=$(get cloudaicompanionProject "$WORK/load" 2>/dev/null || :)
    tier=$(codec_get paidTier.id "$WORK/load" 2>/dev/null || codec_get currentTier.id "$WORK/load" 2>/dev/null || :)
    if gemini_project_safe "$project" && [ -n "$tier" ]; then gemini_profile_save; return; fi
    # Surface official eligibility/verification notices without claiming that a
    # successful OAuth login has granted model access or bypassing verification.
    i=0
    while [ "$i" -lt 16 ]; do
        reason=$(codec_get "ineligibleTiers.$i.reasonCode" "$WORK/load" 2>/dev/null || :)
        [ -n "$reason" ] || break
        if [ "$reason" = VALIDATION_REQUIRED ]; then
            link=$(codec_get "ineligibleTiers.$i.validationUrl" "$WORK/load" 2>/dev/null || :)
            case "$link" in https://accounts.google.com/*|https://myaccount.google.com/*|https://codeassist.google.com/*|https://gemini.google.com/*)
                put link "$link"; put message 'Google 要求先完成官方账户验证，原授权已保留。'; "$TOOL" object message "$WORK/message" link "$WORK/link";;
                *) public 'Google 要求额外账户验证，请在官方账户页面完成。';;
            esac
            return 1
        fi
        i=$((i + 1))
    done
    if [ -n "$tier" ]; then fail '此账户需要 Google Cloud 项目或其他 Code Assist 资格，尚不能直接对话。'; fi
    tier=; i=0
    while [ "$i" -lt 16 ]; do
        candidate=$(codec_get "allowedTiers.$i.id" "$WORK/load" 2>/dev/null || :)
        [ -n "$candidate" ] || break
        isdefault=$(codec_get "allowedTiers.$i.isDefault" "$WORK/load" 2>/dev/null || :)
        if [ "$isdefault" = true ]; then tier=$candidate; break; fi
        i=$((i + 1))
    done
    [ "$tier" = free-tier ] || fail '账户未返回可自动启用的免费 Code Assist 资格，请在官方页面检查权限。'
    # Free accounts must omit a user-defined project (official setup.ts).
    printf '%s' '{"tierId":"free-tier","metadata":{"ideType":"IDE_UNSPECIFIED","platform":"PLATFORM_UNSPECIFIED","pluginType":"GEMINI"}}' > "$WORK/form"
    http POST "$BASE_URL:onboardUser" "$WORK/onboard" "$WORK/auth" || request_failed
    tries=0
    while [ "$(get done "$WORK/onboard" 2>/dev/null || :)" != true ]; do
        operation=$(get name "$WORK/onboard" 2>/dev/null || :)
        case "$operation" in operations/*) :;; *) fail 'Code Assist 初始化状态无效，请稍后重试账户状态。';; esac
        case "$operation" in *[!a-zA-Z0-9._/-]*|*..*) fail 'Code Assist 初始化地址无效。';; esac
        tries=$((tries + 1)); [ "$tries" -le 18 ] || fail 'Code Assist 初始化尚未完成，请稍后重试账户状态。'
        sleep 5
        http GET "$BASE_URL/$operation" "$WORK/onboard" "$WORK/auth" || request_failed
    done
    project=$(codec_get response.cloudaicompanionProject.id "$WORK/onboard" 2>/dev/null || :)
    gemini_profile_save
}
gemini_ensure_project() {
    provider_require_codec
    ensure_access
    if gemini_private_file "$ACCOUNT/profile.json"; then
        project=$(get project "$ACCOUNT/profile.json" 2>/dev/null || :)
        gemini_project_safe "$project" && return
    fi
    gemini_setup
    project=$(get project "$ACCOUNT/profile.json" 2>/dev/null || :)
    gemini_project_safe "$project" || fail 'Code Assist 项目尚未就绪。'
}
models() {
    gemini_ensure_project
    put project "$project"
    "$TOOL" object project "$WORK/project" > "$WORK/form"
    printf '%s\n' 'header = "Content-Type: application/json"' >> "$WORK/auth"
    http POST "$BASE_URL:retrieveUserQuota" "$WORK/quota" "$WORK/auth" || request_failed
    "$CODEC" gemini-models < "$WORK/quota" > "$WORK/options" || fail '平台没有返回可用模型条目；原列表保留。'
    cat "$WORK/options"
}
gemini_inference() {
    gemini_ensure_project
    model=$(field model)
    case "$model" in gemini-*) :;; *) fail '请先获取并选择 Gemini 模型。';; esac
    put model "$model"; put project "$project"
    # IDs contain no identity or credentials and belong to this one request.
    "$TOOL" random | tr -d '\n' > "$WORK/promptid"
    put sessionid "${LX06_MODEL_SESSION_ID:-$(cat "$WORK/promptid")}"
    "$CODEC" gemini-request "$WORK/model" "$WORK/project" "$WORK/promptid" "$WORK/sessionid" < "$WORK/request" > "$WORK/form" || fail '对话消息格式无效。'
    printf '%s\n' 'header = "Content-Type: application/json"' 'header = "Accept: text/event-stream"' >> "$WORK/auth"
    mkfifo "$WORK/stream"
    exec 6<>"$WORK/stream"
    "$CODEC" gemini-stream < "$WORK/stream" 6>&- &
    STREAM_PID=$!
    transport_ok=0
    http POST "$BASE_URL:streamGenerateContent?alt=sse" "$WORK/stream" "$WORK/auth" streaming && transport_ok=1
    exec 6>&-
    parser_ok=0
    wait "$STREAM_PID" && parser_ok=1
    STREAM_PID=
    [ "$transport_ok" = 1 ] || request_failed
    [ "$parser_ok" = 1 ] || fail 'Gemini 未完整返回回答，后续播报已停止。'
    printf '%s\n' '{"done":true}'
}
model_request() { prepare; gemini_inference; }
text_test() {
    model=$(field model); question=$(field question)
    [ -n "$question" ] || fail '请输入测试问题。'
    put question "$question"
    # The same streaming converter serves tests and voice. This is not a hidden
    # non-streaming fallback or an extra inference request.
    { printf '{"values":'; cat "$WORK/values"; printf ',"input":[{"role":"user","content":'; "$TOOL" quote < "$WORK/question"; printf '}]}'; } > "$WORK/test-request"
    mv "$WORK/test-request" "$WORK/request"
    gemini_inference > "$WORK/test-events" || return
    : > "$WORK/answer"
    while IFS= read -r event; do
        printf '%s' "$event" | "$TOOL" get delta >> "$WORK/answer" 2>/dev/null || :
    done < "$WORK/test-events"
    "$TOOL" clip 1800 < "$WORK/answer" > "$WORK/public"
    "$TOOL" object message "$WORK/public"
}
account_status() {
    if [ ! -f "$RECORD" ]; then ui_public login '尚未登录，请用 Google 账户完成官方授权。'; return; fi
    gemini_setup
    ui_public configure 'Google 登录及 Code Assist 账户项目有效。模型与额度请以账户返回结果为准。'
}
provider_ui_pending() {
    if [ "${1:-}" = available ]; then [ -e "$LOGIN_PENDING" ] || [ -L "$LOGIN_PENDING" ]; return; fi
    if ! (gemini_pending_load); then ui_settings login '授权已过期，原账户保留，请重新登录。'; return; fi
    ui_settings authorize
    put message '在 Google 官方页面完成授权后，将页面显示的授权码填到下方。'
    put ui_step authorize
    "$TOOL" object step "$WORK/ui_step" message "$WORK/message" link "$WORK/link"
}
logout() {
    gemini_pending_clear
    rm -f "$RECORD" "$ACCOUNT/profile.json"
    account_forget_model_options
    ui_public login '已删除音箱本地 Gemini 授权。需要撤销 Google 授权时请到 Google 账户设置操作。'
}
provider_uninstall() {
    gemini_pending_clear
    [ ! -L "$ROOT/$PROVIDER/profile.json" ] || return 1
    rm -f "$ROOT/$PROVIDER/profile.json" "$ROOT/$PROVIDER"/.profile.*
}
