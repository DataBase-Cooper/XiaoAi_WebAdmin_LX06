#!/bin/sh
# Prompt and enrollment from the processed microphone mirror.
set -eu
umask 077
exec 9>/tmp/lx06-ww-mutate.lock
/usr/bin/flock -n 9 || exit 13
cancel=/tmp/lx06-training-job/cancel
check_cancel() { if [ -e /tmp/mipns/mute ]; then exit 23; fi; if [ -f "$cancel" ]; then exit 22; fi; }
check_cancel
# Enrollment has its own subscriber and holds the idle session lease.
case "$(cat /tmp/lx06-openwakeword/capture-status 2>/dev/null)" in
    listening|disabled) ;;
    *) exit 13;;
esac
work=$(mktemp -d /tmp/lx06-train.XXXXXX) || exit 20
mic=
player=
ctl=/usr/lib/lx06/xiaoai/xiaoai-ctl
rearm=0
cleanup() {
    trap '' HUP INT TERM
    for child in "$player" "$mic"; do
        if [ -n "$child" ]; then kill "$child" 2>/dev/null || :; wait "$child" 2>/dev/null || :; fi
    done
    rm -f "$work/prompt.wav" "$work/prompt.txt" "$work/ready" "$work/gate" "$work/diagnostics" || :
    rmdir "$work" 2>/dev/null || :
    if [ "$rearm" = 1 ]; then
        # Drain audio already queued at the end of the take or cancellation.
        sleep .3
        # The bridge still applies the user's official-word switch. Local
        # handoffs to the stock assistant also need the engine enabled.
        "$ctl" kws on || { sleep .1; "$ctl" kws on || exit 20; }
    fi
}
trap cleanup EXIT
trap 'exit 20' HUP INT TERM
wait_child() {
    elapsed=0
    while kill -0 "$1" 2>/dev/null; do
        check_cancel
        [ "$elapsed" -lt 100 ] || exit 20
        sleep .1
        elapsed=$((elapsed+1))
    done
    wait "$1" || exit 20
    check_cancel
}
check_cancel
# The validated market title is a data argument, never shell source. Synthesize
# before pausing wake detection, using the stock short-phrase cache.
[ -n "${3:-}" ] || exit 20
printf '请在提示音后，说“%s”。' "$3" >"$work/prompt.txt"
/usr/bin/timeout -t 8 /usr/bin/lx06-model-audio --synthesize <"$work/prompt.txt" >"$work/prompt.wav" 9>&- &
player=$!
wait_child "$player"
player=
[ -s "$work/prompt.wav" ] || exit 20
# Official wake requests can preempt a busy session or replay on release.
# Stop keywords upstream while keeping the processed microphone running.
exec 8>>/tmp/lx06-kws-gate.lock
/usr/bin/flock 8 || exit 13
check_cancel
rearm=1
"$ctl" kws off || exit 20
check_cancel
printf recording >/tmp/lx06-training-job/next || exit 20
mv -f /tmp/lx06-training-job/next /tmp/lx06-training-job/state || exit 20
# The default ALSA PCM uses the user's existing mysoftvol playback level.
/usr/bin/aplay -q -D default "$work/prompt.wav" 8>&- >/dev/null 2>&1 &
player=$!
wait_child "$player"
player=
# The 918 ms cue is already faint after ~330 ms. Keep the last 700 ms
# while aplay drains and the parent polls for exit. The reader starts
# after the spoken prompt and the 4 s limit includes this history.
# Keep in sync with the cue-tail check in wake-training-api.inc.
/usr/lib/lx06/xiaoai/processed-mic-read --name enrollment --ready-file "$work/ready" \
    --gate-file "$work/gate" --preroll-ms 700 --dur 4 8>&- > "$1" 2>"$work/diagnostics" &
mic=$!
i=0
while [ ! -f "$work/ready" ]; do
    check_cancel
    kill -0 "$mic" 2>/dev/null || exit 20
    [ "$i" -lt 35 ] || exit 20
    sleep .1
    i=$((i+1))
done
/usr/bin/aplay -q -D notify /usr/lib/lx06/wake-training-beep.wav 8>&- >/dev/null 2>&1 &
player=$!
wait_child "$player"
player=
touch "$work/gate"
wait_child "$mic"
mic=
grep -q ' lost=0 ' "$work/diagnostics" || exit 21

