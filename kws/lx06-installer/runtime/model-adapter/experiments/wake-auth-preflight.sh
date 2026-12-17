# Isolated candidate only. This block is generated into each account upload;
# the production builder never reads it. No model request or model list is sent.
voice_auth_start() {
    unset LX06_WAKE_AUTH_DIR
    case "$PROVIDER" in chatgpt|grok) ;; *) return 0;; esac
    [ -x "$WAKE_AUTH_RUNNER" ] || return 0
    "$WAKE_AUTH_RUNNER" --check "${0##*/}" || return 0
    if ! mkdir "$SESSION/auth-preflight"; then return 0; fi
    export LX06_WAKE_AUTH_DIR="$SESSION/auth-preflight"
    "$WAKE_AUTH_RUNNER" --run "${0##*/}" "$LX06_WAKE_AUTH_DIR" "$0" >/dev/null 2>&1 &
    AUTH_PID=$!
}
voice_auth_stop() {
    [ -z "${AUTH_PID:-}" ] || {
        # The shell may already have reaped a completed background helper.
        # Signal only the recorded, still-identical PID/birth, never a reused PID.
        "$WAKE_AUTH_RUNNER" --cancel "${0##*/}" "$LX06_WAKE_AUTH_DIR" >/dev/null 2>&1 || :
        wait "$AUTH_PID" 2>/dev/null || :
        AUTH_PID=
    }
    if [ -n "${LX06_WAKE_AUTH_DIR:-}" ]; then
        # A forced KILL may bypass the original shell's EXIT trap. These
        # directories were created by this preflight inside root-private TMP.
        for auth_work in "$LX06_WAKE_AUTH_DIR"/work.*; do
            [ ! -d "$auth_work" ] || [ -L "$auth_work" ] || rm -rf "$auth_work"
        done
        rm -f "$LX06_WAKE_AUTH_DIR/lease" "$LX06_WAKE_AUTH_DIR/runner" "$LX06_WAKE_AUTH_DIR/result"
        rmdir "$LX06_WAKE_AUTH_DIR" 2>/dev/null || :
    fi
    unset LX06_WAKE_AUTH_DIR
}
wake_auth_barrier() {
    [ -n "${LX06_WAKE_AUTH_DIR:-}" ] || return 0
    "$WAKE_AUTH_RUNNER" --barrier "${0##*/}" "$LX06_WAKE_AUTH_DIR" ||
        fail '账户预备未完成或续期失败；原账户保留，请结束对话后重试。'
}
wake_auth_preflight() {
    case "$PROVIDER" in chatgpt|grok) ;; *) exit 2;; esac
    "$WAKE_AUTH_RUNNER" --check "${0##*/}" || exit 1
    WAKE_AUTH_SERIAL=1
    WAKE_AUTH_PREFLIGHT=1
    prepare <<'WAKE_AUTH_INPUT'
{"values":{}}
WAKE_AUTH_INPUT
    ensure_access
}
