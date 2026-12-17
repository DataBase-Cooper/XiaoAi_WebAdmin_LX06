#!/bin/sh
# Local candidate; install only after the trusted inventory source is available.
# LX06-HOME-MCP: 1
# LX06-HOME-MCP-CAPABILITIES: 1
# LX06-MCP-XIAOAI-REPLY: silent
# LX06-RUN: root
# LX06-EXTENSION-BEGIN
# {"version":1,"title":"米家设备与情景","load":"load","fields":[{"name":"inventory","label":"米家设备与情景（只读）","type":"select","dynamic":true,"options":["none"]},{"name":"custom_devices","label":"自有设备","type":"textarea"},{"name":"device_scripts","label":"设备动作脚本","type":"select","dynamic":true,"options":["native"]}],"actions":[{"id":"load","label":"读取配置","fields":[]},{"id":"refresh","label":"更新米家设备","fields":[]},{"id":"save","label":"保存自有设备","fields":["custom_devices"]}],"row_types":[{"id":"device","fields":[{"name":"name","label":"设备或情景名称","type":"text","maxBytes":96,"required":true},{"name":"target","label":"控制方式","type":"text","options_source":"device_scripts","maxBytes":80,"required":true},{"name":"kind","label":"操作","type":"select","options":["开关","升降","情景","打开"],"required":true}]}],"repeat_inputs":[{"id":"custom_devices","row_type":"device","display_field":"name","maxRows":8}],"flow":{"initial":"home","steps":[{"id":"home","title":"米家设备与情景","fields":["inventory","custom_devices"],"actions":["refresh","save"]}]}}
# LX06-EXTENSION-END

set -e
umask 077
apps=/data/lx06/apps
installed=$apps/mijia_mcp.sh
settings=/usr/lib/lx06/script-settings
source=/usr/lib/lx06/mijia-home-source
cache_dir=/tmp/lx06-mijia-home
cache=$cache_dir/catalog
. /usr/share/libubox/jshn.sh

generate() (
    json_init
    json_add_int code "$1"
    json_add_string status "$2"
    json_add_string message "$3"
    json_dump
)
end() { generate "$@"; exit 0; }
get() { printf '%s' "$1" | jsonfilter -e "$2"; }
name_ok() {
    [ -n "$1" ] && [ "$(printf '%s' "$1" | wc -c)" -le 96 ] || return 1
    case "$1" in ' '*|*' '|*然后*|*同时*|*并且*|*以及*|*顺便*|*打开*|*关闭*) return 1;; esac
    printf '%s' "$1" | LC_ALL=C awk '
        BEGIN { n=0 }
        { if (++n!=1 || $0 !~ /^([a-zA-Z0-9_ -]|[\343-\357][\200-\277][\200-\277])+$/) exit 1 }
        END { if (n!=1) exit 1 }'
}

is_uint() { case "$1" in 0|[1-9]|[1-9][0-9]|100) return 0;; *) return 1;; esac; }
# This bounds wire format, not the device's temperature range. No exponent,
# leading zeros, whitespace or shell syntax may reach the native adapter.
celsius_ok() {
    case "$1" in ''|*[!0-9.-]*) return 1;; esac
    LC_ALL=C awk -v v="$1" 'BEGIN {exit(v !~ /^-?(0|[1-9][0-9]?[0-9]?[0-9]?)(\.[0-9][0-9]?[0-9]?)?$/)}'
}
canonical() { printf '%s\n' "$1" | sed 's/的//'; }
script_ok() {
    case "$1" in ''|.*|*[!a-zA-Z0-9_.-]*|mijia_mcp.sh) return 1;; *.sh) ;; *) return 1;; esac
    [ "$2" -le 80 ] && [ -f "$apps/$1" ] && [ ! -L "$apps/$1" ] || return 1
    script_header "$(head -c 1024 "$apps/$1")"
}
script_header() {
    printf '%s\n' "$1" | grep -qx '# LX06-HOME-DEVICE-ACTION: 1' &&
    printf '%s\n' "$1" | grep -qx '# LX06-RUN: root'
}

# Catalog format is private normalized metadata, with no tokens or device IDs.
# Keep an earlier valid snapshot if refresh fails at any point.
refresh() (
    [ -x "$source" ] || return 1
    [ ! -L "$cache_dir" ] || return 1
    mkdir -p "$cache_dir" || return 1
    next=$(mktemp "$cache_dir/catalog.XXXXXX") || return 1
    trap 'rm -f "$next"' 0
    (ulimit -f 32; timeout 8 "$source" catalog) > "$next" || return 1
    LC_ALL=C awk -F '\t' '
        NR==1 { if ($0!="LX06-HOME-1") exit 1; next }
        (NF!=4 && NF!=5) || (NF==5 && $5 !~ /^(online|offline|unknown)$/) ||
        NR>257 || length($1)>96 || $1 ~ /[[:cntrl:]]/ || $1=="" || seen[$1]++ ||
        $2 !~ /^[a-z_,]+$/ || length($2)>220 { exit 1 }
        {
          n=split($2, caps, ","); for (i=1;i<=n;i++) {
              if (caps[i] !~ /^(none|on|off|temperature|brightness|mode|light_color|light_mode|fresh_air_on|fresh_air_off|raise|lower|stop|scene|query_temperature|query_target_temperature|query_status)$/) exit 1
              if (caps[i]=="none" && n!=1) exit 1
          }
          if (index("," $2 ",",",temperature,")) {
              temp="^-?(0|[1-9][0-9]?[0-9]?[0-9]?)([.][0-9][0-9]?[0-9]?)?$"
              if ($3 !~ temp || $4 !~ temp || $3+0>$4+0) exit 1
          } else if ($3!="-" || $4!="-") exit 1
        }
        END { if (!NR) exit 1 }' "$next" || return 1
    mv -f "$next" "$cache"
)

device_rows() {
    saved=$("$settings" show "$installed" 2>/dev/null) || return 1
    get "$saved" '@.values.custom_devices'
}

find_custom() {
    # Return a single entry, treating aliases with/without 的 as the same name.
    wanted=$(canonical "$1")
    data=$(device_rows) || return 1
    [ -n "$data" ] || return 1
    i=0 match=''
    while [ "$i" -lt 8 ]; do
        row=$(get "$data" "@[$i].fields") || break
        label=$(get "$row" '@.name') || return 1
        if [ "$(canonical "$label")" = "$wanted" ]; then
            [ -z "$match" ] || return 1
            match=$row
        fi
        i=$((i+1))
    done
    [ -n "$match" ] && printf '%s' "$match"
}

show() (
    json_init
    json_add_string message "$1"
    json_add_object options
    json_add_array device_scripts
    json_add_object ''
    json_add_string value native
    json_add_string label '使用原厂小爱'
    json_close_object
    n=0
    for f in "$apps"/*.sh; do
        [ "$n" -lt 15 ] || break
        name=${f##*/}
        script_ok "$name" "${#name}" || continue
        n=$((n+1))
        json_add_object ''
        json_add_string value "$name"
        json_add_string label "$name"
        json_close_object
    done
    json_close_array
    json_add_array inventory
    if [ -r "$cache" ]; then
        i=0 tab=$(printf '\t')
        while IFS="$tab" read -r label caps min max availability; do
            [ -n "$caps" ] || continue
            [ "$i" -lt 40 ] || break
            [ "$(printf '%s' "$label" | wc -c)" -le 96 ] || continue
            if [ "$caps" = none ]; then brief='仅清单'; else brief=$(printf '%.43s' "$caps"); fi
            i=$((i+1))
            json_add_object ''
            json_add_string value "device-$i"
            case "$availability" in online) availability='在线';; offline) availability='离线';; *) availability='状态待查';; esac
            json_add_string label "$label · $availability · $brief"
            json_close_object
        done < "$cache"
    fi
    json_close_array
    json_close_object
    if [ "$2" = load ]; then
        rows=$(device_rows) || rows='[]'
        json_add_object values
        json_add_string custom_devices "${rows:-[]}"
        json_close_object
    fi
    json_dump
)

case "${1:-}" in
    --web-action)
        case "${2:-}" in
            load)
                if [ -r "$cache" ]; then show '米家清单为只读，最多预览 40 条。' load
                else show '尚未同步米家清单。原厂可控的第三方设备可另行添加。' load; fi;;
            refresh)
                if refresh; then show '米家设备已更新。' refresh
                else printf '%s\n' '{"message":"无法从当前米家接口更新设备，原清单保留。"}'; exit 1; fi;;
            save)
                payload=$(head -c 8193)
                rows=$(get "$payload" '@.values.custom_devices') || exit 1
                keys='|'; i=0
                while [ "$i" -lt 8 ]; do
                    row=$(get "$rows" "@[$i].fields") || break
                    label=$(get "$row" '@.name') || exit 1
                    target=$(get "$row" '@.target') || exit 1
                    kind=$(get "$row" '@.kind') || exit 1
                    name_ok "$label" || exit 1
                    key=$(canonical "$label")
                    [ -n "$key" ] || exit 1
                    case "$keys" in *"|$key|"*) exit 1;; esac
                    keys="$keys$key|"
                    case "$kind" in 开关|升降|情景|打开) ;; *) exit 1;; esac
                    [ "$target" = native ] || script_ok "$target" "${#target}" || exit 1
                    i=$((i+1))
                done
                if [ "$i" = 8 ] && get "$rows" '@[8]' >/dev/null; then exit 1; fi
                printf '%s' "$payload" | "$settings" save "$installed" >/dev/null || exit 1
                show '自有设备已保存。' save;;
            *) exit 2;;
        esac
        exit;;
    --home-mcp-action) ;;
    *) printf '%s\n' '米家 MCP 已上传。请在小智的 MCP 扩展中选择此脚本。'; exit 0;;
esac

[ "$#" -eq 4 ] || exit 2
action=$2 device=$3 value=$4
name_ok "$device" || end 1 invalid '设备或情景名称无效。'
case "$action:$value" in
    on:|off:|raise:|lower:|stop:|scene:|fresh_air_on:|fresh_air_off:|query_temperature:|query_target_temperature:|query_status:) ;;
    mode:cool|mode:heat|mode:auto|mode:dry|mode:fan|light_color:white|light_color:yellow|light_mode:moonlight|light_mode:highlight) ;;
    temperature:*)
        celsius_ok "$value" || end 1 invalid '温度设定值无效。';;
    brightness:*)
        is_uint "$value" && [ "$value" -ge 1 ] || end 1 invalid '亮度应为 1 至 100。';;
    *) end 1 invalid '不支持该操作。';;
esac

if [ -r "$cache" ]; then
    key=$(canonical "$device")
    found=$(awk -F '\t' -v key="$key" -v exact="$device" '
        NR>1 {
            if ($1==exact) { exact_row=$0; next }
            name=$1; sub(/的/,"",name); if (name==key) { item=$0; n++ }
        }
        END { if (exact_row!="") print exact_row; else if (n==1) print item; else if (n>1) exit 2 }' "$cache") ||
        end 1 ambiguous '有重名设备，请指定设备全名。'
    if [ -n "$found" ]; then
        IFS="$(printf '\t')" read -r device caps min max availability <<EOF
$found
EOF
        case ",$caps," in *",$action,"*) ;; *) end 1 unsupported '该设备未提供这项能力。';; esac
        if [ "$action" = temperature ] && ! LC_ALL=C awk -v v="$value" -v lo="$min" -v hi="$max" \
            'BEGIN { exit(v+0<lo+0 || v+0>hi+0) }'; then
            end 1 invalid "该设备支持设置 $min 至 $max 摄氏度。"
        fi
        [ -x "$source" ] || end 1 unavailable '米家设备数据源暂不可用。'
        # Connectivity cached for display is not a fresh reading. The source
        # owns the live offline/confirmed/unconfirmed result for this action.
        exec timeout 4 "$source" action "$action" "$device" "$value"
    fi
fi

if row=$(find_custom "$device"); then
    device=$(get "$row" '@.name') || exit 2
    target=$(get "$row" '@.target') || exit 2
    kind=$(get "$row" '@.kind') || exit 2
    case "$kind:$action" in 开关:on|开关:off|升降:raise|升降:lower|升降:stop|情景:scene|打开:on) ;;
        *) end 1 unsupported '这项操作未在自有设备中启用。';; esac
    if [ "$target" != native ]; then
        script_ok "$target" "${#target}" || end 1 unavailable '绑定的设备脚本不可用。'
        exec 7< "$apps/$target"
        script_header "$(head -c 1024 /proc/self/fd/7)" || end 1 unavailable '绑定的设备脚本已变更。'
        LX06_HOME_DEVICE_PATH="$apps/$target" exec timeout 4 /bin/sh /proc/self/fd/7 --home-device-action "$action" "$device" "$value"
    fi
else
    [ -r "$cache" ] && end 1 unknown '设备不在米家清单或自有设备中。'
    end 1 unavailable '米家设备清单还未同步。请先在扩展中更新。'
fi

# The original language route is for explicitly added aliases only. Its ACK
# means submitted, with no evidence that the physical device has responded.
case "$action" in
    on) command_text="打开$device";; off) command_text="关闭$device";;
    raise) command_text="升起$device";; lower) command_text="降下$device";;
    stop) command_text="停止$device";; scene) command_text="执行$device";;
esac
json_init
json_add_string nlp_text "$command_text"
json_add_string caller wakeup
json_add_int nlp 1
json_add_int nlp_execute 1
json_add_int tts 0
json_add_int tts_play 0
json_add_int tts_save 0
request=$(json_dump)
reply=$(/bin/ubus -t 3 call mibrain ai_service "$request") || end 1 failed '原厂小爱未返回接收结果。'
[ "$(get "$reply" '@.code')" = 0 ] || end 1 failed '原厂小爱未接受这条指令。'
end 0 accepted '原厂小爱已受理这条指令，未返回设备执行结果。'
