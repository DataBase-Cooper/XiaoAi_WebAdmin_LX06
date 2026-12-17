# LX06 boards 1 and 9: never guess a DATA device or reformat after a mount failure.
    if [ "$board_id" = 1 ] || [ "$board_id" = 9 ]; then
        lx06_data_num=$(awk '$1 ~ /^mtd[0-9]+:$/ && $4=="\"data\"" {
            n++; dev=substr($1,4,length($1)-4)
        } END { if(n!=1) exit 1; print dev }' /proc/mtd) || return 1
        [ -n "$lx06_data_num" ] && [ "$(cat "/sys/class/mtd/mtd$lx06_data_num/name")" = data ] || return 1
        if [ ! -e /sys/class/ubi/ubi0/mtd_num ]; then
            ubiattach -p "/dev/mtd$lx06_data_num" || return 1
        fi
        [ "$(cat /sys/class/ubi/ubi0/mtd_num)" = "$lx06_data_num" ] || return 1
        mount -t ubifs /dev/ubi0_0 /data || {
            echo 'LX06: DATA mount failed; preserving partition' >&2
            return 1
        }
    else
        [ -n "$board_id" ] && [ "$(cat /sys/class/mtd/mtd6/name)" = data ] || return 1
