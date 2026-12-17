#!/bin/sh
set -eu
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
reject() { printf '{"ok":false,"error":"%s"}' "$1"; exit "$2"; }
# Only accept a complete local identity. A transient config read failure is
# not evidence that the speaker was signed out. Never cache a previous ID.
read_identity() {
    model=$(micocfg_model 2>/dev/null) && [ -n "$model" ] &&
    configured=$(micocfg_is_config_done 2>/dev/null) && [ -n "$configured" ] &&
    uid=$(micocfg_uid 2>/dev/null) && [ -n "$uid" ] &&
    did=$(micocfg_miot_did 2>/dev/null) && [ -n "$did" ]
}
read_identity || read_identity || reject identity_unavailable 34
# Market identity only. Keep this exact list in sync with market-sign.inc.
case "$model" in LX06|L06A) ;; *) reject device 16;; esac
[ "$configured" = yes ] || reject login 15
for value in "$uid" "$did"; do
    case "$value" in ""|0*|*[!0-9]*) reject login 15;; esac
    [ "$value" != 4294967295 ] || reject login 15
done
hardware=$(printf 'lx06-market-speaker-v2:%s' "$did" | sha256sum | cut -d' ' -f1)
acct=$(printf 'lx06-market-account-v1:%s' "$uid" | sha256sum | cut -d' ' -f1)
# Keep notice state local to this account, speaker and notice revision.
# The read-only probe must not enroll a speaker or contact the market.
case "$1" in
    notice|accept|list|review|create|alias|download|check|sample|negative|warmup|scripts|publish|install|preview|visibility|recipient|repair|inbox|markread)
        [ "${#acct}" -eq 64 ] && [ "${#hardware}" -eq 64 ] || reject login 15
        challenge=$(printf 'wake-notice-v3:%s:%s' "$acct" "$hardware" | sha256sum | cut -d' ' -f1)
        [ "${#challenge}" -eq 64 ] || reject login 15
        consent=/data/lx06/wake-notice-$challenge
        accepted=false
        if [ -f "$consent" ] && [ ! -L "$consent" ] && [ "$(cat "$consent")" = "$challenge" ]; then
            accepted=true
        fi
        case "$1" in
            notice)
                printf '{"ok":true,"accepted":%s,"challenge":"%s"}' "$accepted" "$challenge"
                exit 0;;
            accept)
                [ "$2" = "{\"challenge\":\"$challenge\"}" ] || reject account_changed 30;;
            *)
                [ "$accepted" = true ] || reject consent_required 30
                if [ "$1" = negative ]; then
                    IFS= read -r reviewed && [ "$reviewed" = "$challenge" ] || reject account_changed 30
                fi;;
        esac;;
esac
# Signatures require a fresh registration and matching account and speaker.
# Accept and manual enrollment have no signed request, so verify them directly.
verify_error() {
    case "$1" in
        14) reject registration 33;;
        32) reject registration_unavailable 32;;
        15) reject identity_mismatch 35;;
        34) reject identity_unavailable 34;;
        *) reject device 16;;
    esac
}
case "$1" in
    accept|enroll) printf '%s|%s' "$acct" "$hardware" | /usr/sbin/lx06webd --market-verify || verify_error "$?";;
esac
# A busy media player can be offline independently of Xiaomi registration.
# Signed operations still revalidate the live UID, DID and registration in C.
unset uid did
if [ "$1" = accept ]; then
    if [ "$accepted" != true ]; then
        mkdir -p /data/lx06 || reject consent_save 30
        [ ! -L "$consent" ] && [ ! -d "$consent" ] || reject consent_save 30
        tmp=$(mktemp /data/lx06/.notice.XXXXXX) || reject consent_save 30
        trap 'rm -f "$tmp"' EXIT
        printf '%s\n' "$challenge" > "$tmp" && mv -f "$tmp" "$consent" || reject consent_save 30
        trap - EXIT
    fi
    printf '{"ok":true,"accepted":true}'
    exit 0
fi
config=/data/lx06/wake-report.curl
pair=
# Legacy provisioned speakers keep their credential. New speakers generate
# a private token once. Only a signed list request can start a review.
if [ ! -e "$config" ] && [ ! -L "$config" ]; then
    config=/data/lx06/wake-market.curl
    if [ "$1" = list ] || [ "$1" = scripts ] || [ "$1" = inbox ]; then
        pair=$(/usr/sbin/lx06webd --market-public) || reject device 16
        if [ ! -e "$config" ] && [ ! -L "$config" ]; then
            token=$(/usr/sbin/lx06webd --market-init) || reject device 16
            tmp=$(mktemp /data/lx06/.market.XXXXXX) || reject device 16
            trap 'rm -f "$tmp"' EXIT
            printf 'header = "Authorization: Bearer %s"\n' "$token" > "$tmp" || reject device 16
            ln "$tmp" "$config" || reject device 16
            rm -f "$tmp"
            trap - EXIT
            unset token
        fi
    fi
fi
[ -f "$config" ] && [ ! -L "$config" ] && [ "$(wc -c < "$config")" -le 128 ] || reject device 16
bearer=$(sed -n 's/^header = "Authorization: Bearer \([A-Za-z0-9_-]\{43\}\)"$/\1/p' "$config")
[ "$(printf '%s' "$bearer" | wc -c)" = 43 ] || reject device 16
keyid=$(printf '%s' "$bearer" | sha256sum | cut -d' ' -f1)
if [ "$1" = enroll ]; then
    pub=$(/usr/sbin/lx06webd --market-public) || exit 16
    printf '%s %s %s %s\n' "$keyid" "$acct" "$hardware" "$pub"
    exit 0
fi
action=$1
max=12288
fw=$(cat /lx06-firmware-version 2>/dev/null || :)
case "$fw" in *[!A-Za-z0-9.+_-]*) fw=;; esac
arg=$2
acc=/tmp/lx06-training-job/account
case "$action" in
    list|review|create|scripts|alias|preview|install|download|visibility|recipient|inbox|markread) body=$arg; kind=application/json
        case "$action" in preview|install) max=704000;; inbox) max=65536;; scripts) max=32768;; esac;;
    publish|repair) body="@$arg"; kind=application/json;;
    negative|warmup)
        case "$arg" in official_xiaoai|nihao_xiaozhi|nihao_guanjia) ;;
            kw_[1-9]*) case "${arg#kw_}" in *[!0-9]*|??????????*) exit 20;; esac;;
            *) exit 20;; esac
        if [ "$action" = warmup ]; then
            [ "$arg" != official_xiaoai ] && [ ! -e /tmp/mipns/mute ] &&
            [ "$(cat "/data/lx06/warm-owner-$arg" 2>/dev/null)" = "$challenge" ] || exit 30
        fi
        body="@$3"; kind=audio/wav;;
    check|sample)
        case "$arg" in ""|0*|*[!0-9]*) exit 20;; esac
        [ ! -e /tmp/mipns/mute ] || reject muted 23
        if [ "$action" = check ]; then
            body=$(printf '{"id":%s}' "$arg")
            kind=application/json
        else
            [ -f "$acc" ] && [ "$(cat "$acc")" = "$acct" ] || reject account_changed 35
            [ ! -e /tmp/lx06-training-job/cancel ] || exit 22
            body="@$3"
            kind=audio/wav
        fi;;
    *) exit 20;;
esac
case "$action" in list|review|create|scripts|alias|preview|install|download|visibility|recipient|inbox|markread) case "$body" in "{"*"}") ;; *) exit 20;; esac;; esac
case "$action" in sample|negative|warmup) target=$arg;; *) target=-;; esac
case "$body" in
    @*) digest=$(sha256sum "${body#@}" | cut -d' ' -f1);;
    *) digest=$(printf '%s' "$body" | sha256sum | cut -d' ' -f1);;
esac
proof=$(printf 'LX06v2|%s|%s|%s|%s|%s|%s|%s' "$keyid" "$acct" "$hardware" "$action" "$fw" "$target" "$digest" |
    /usr/sbin/lx06webd --market-sign) || verify_error "$?"
[ -n "$proof" ] || reject device 16
# Web88 retries a failed list exactly once, with a fresh signature and a longer
# handshake budget. Never replay a recording, approval or other mutation.
connect=5
duration=10
case "$action:$body" in
    # A reviewed WAV is much larger than a list query. Allow time for the upload
    # and its acknowledgement, without automatically resending a recording.
    sample:*|negative:*) connect=8; duration=35;;
    review:*) max=180000; duration=14;;
    download:*) max=1600000; connect=8; duration=28;;
    list:*'"retry":true'*|list:*'"retry":1'*) connect=8; duration=14;;
esac
request() {
{
  printf 'header = "Authorization: Bearer %s"\n' "$bearer"
  printf 'header = "X-LX06-Proof: %s"\n' "$proof"
  [ -z "$pair" ] || printf 'header = "X-LX06-Pair: %s"\n' "$pair"
  printf 'header = "X-LX06-Speaker: %s"\n' "$hardware"
  printf 'header = "X-LX06-Account: %s"\n' "$acct"
  printf 'header = "X-LX06-Market: %s"\n' "$action"
  [ "$action" != negative ] && [ "$action" != warmup ] || printf 'header = "X-LX06-Wake-Word: %s"\n' "$arg"
  printf 'header = "X-LX06-Firmware: %s"\n' "$fw"
  [ "$action" != sample ] || printf 'header = "X-LX06-Model: %s"\n' "$arg"
} | curl --disable --config - --silent --connect-timeout "$connect" --max-time "$duration" --max-filesize "$max" \
    --proto '=https' --tlsv1.2 --cacert /etc/ssl/certs/ca-certificates.crt \
    -H "Expect:" -H "Content-Type: $kind" --data-binary "$body" https://wakeup.xiaoai.app/api/v1/false-wakes
}
case "$action" in
    download) request || exit 14; exit 0;;
    review|preview|install|scripts|inbox) request || exit 14; exit 0;;
esac
result=$(request) || reject network 14
case "$result" in
    '{"ok":true,'*|'{ "ok":true,'*|'{"ok":true}')
       if [ "$action" = check ]; then printf '%s\n' "$acct" > "$acc"; fi
       printf '%s' "$result";exit 0;;
    '{"ok":false,'*) printf '%s' "$result";;
    *) reject network 14;;
esac
case "$result" in
    *'"unavailable"'*) exit 28;;
    *'"binding"'*) exit 26;;
    *'"review_rejected"'*) exit 31;;
    *'"negative_limit"'*) exit 27;;
    *'"device"'*) exit 16;;
    *'"duplicate"'*) exit 24;;
    *'"quiet"'*) exit 21;;
    *'"model"'*) exit 25;;
    *'"busy"'*|*'"limit"'*) exit 13;;
    *) exit 14;;
esac
