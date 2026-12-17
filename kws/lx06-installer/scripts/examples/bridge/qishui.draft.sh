#!/bin/sh
# LX06_TEST_FIXTURE_ONLY: offline T21/T23 draft, not installable
# caps-status: unverified; no runtime capability granted
# LX06-AUDIO-MODE: phone-bridge
# LX06-BRIDGE: on
# LX06-BRIDGE-PROTO: 2.0
# LX06-LOCALWAKEUP: on
# LX06-OFFICIALWAKEUP: on
# LX06-PHONE-APPS: qishui
# LX06-PHONE-HOST: @@HOST@@
# LX06-PHONE-PORT: @@PORT@@
# LX06-PHONE-TOKEN: @@TOKEN@@
# LX06-LOCAL-CHANNEL: 我要听{artist}的{song}|播放{artist}的{song}|听{artist}的{song}|我要听{artist}的歌|我要听{query}歌|我要听{query}|来一首{query}|播放{query}
# 小爱通道唤醒词: 我要听{artist}的{song},播放{artist}的{song},听{artist}的{song},我要听{artist}的歌,我要听{query}歌,我要听{query},来一首{query},播放{query},放歌,我要听歌,来首歌
# LX06-QISHUI-PLAY-TPL: 我要听{artist}的{song}|播放{artist}的{song}|听{artist}的{song}|我要听{artist}的歌|我要听{query}歌|我要听{query}|来一首{query}|播放{query}
# LX06-CONN-QISHUI: 放歌|我要听歌|来首歌
# LX06-EXIT-QISHUI: 退出|退出播放|关闭音乐|别播了
# LX06-QISHUI-AUDIO: mic=close,speaker=open,ring=close
# LX06-CHANNEL-WINDOW-START-MS: 5000
# LX06-CHANNEL-WINDOW-MAX-MS: 10000
# LX06-QISHUI-CTL-WINDOW-START-MS: 5000
# LX06-QISHUI-CTL-WINDOW-MAX-MS: 10000
# LX06-QISHUI-CTL-TIMEOUT: resume
# LX06-QISHUI-BARGEIN:
# LX06-QISHUI-CTL: 下一首|切歌 => control op=next
# LX06-QISHUI-CTL: 上一首 => control op=previous
# LX06-QISHUI-CTL: 暂停 => control op=pause
# LX06-QISHUI-CTL: 继续|继续播放 => control op=resume
# LX06-QISHUI-CTL: 单曲循环|循环播放|就播这首 => control op=loop mode=2
# LX06-QISHUI-CTL: 列表循环 => control op=loop mode=1
# LX06-QISHUI-CTL: 顺序播放|别循环了 => control op=loop mode=0
# LX06-QISHUI-CTL: 我要听{artist}的{song} => play artist={artist} song={song}
# LX06-QISHUI-CTL: 播放{artist}的{song} => play artist={artist} song={song}
# LX06-QISHUI-CTL: 听{artist}的{song} => play artist={artist} song={song}
# LX06-QISHUI-CTL: 我要听{artist}的歌 => play artist={artist}
# LX06-QISHUI-CTL: 我要听{query}歌 => play query={query}
# LX06-QISHUI-CTL: 我要听{query} => play query={query}
# LX06-QISHUI-CTL: 来一首{query} => play query={query}
# LX06-QISHUI-CTL: 播放{query} => play query={query}

exit 2
