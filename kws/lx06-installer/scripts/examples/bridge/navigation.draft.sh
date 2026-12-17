#!/bin/sh
# LX06_TEST_FIXTURE_ONLY: hypothetical navigation hook, not installable
# caps-status: unverified; hypothetical hook has no device acceptance
# LX06-AUDIO-MODE: phone-bridge
# LX06-BRIDGE: on
# LX06-BRIDGE-PROTO: 2.0
# LX06-PHONE-APPS: amap
# LX06-PHONE-HOST: @@HOST@@
# LX06-PHONE-PORT: @@PORT@@
# LX06-PHONE-TOKEN: @@TOKEN@@
# LX06-LOCAL-CHANNEL: 去{query}|附近的{query}
# 小爱通道唤醒词: 去{query},附近的{query}
# LX06-AMAP-AUDIO: mic=close,speaker=open,ring=close
# LX06-AMAP-CTL: 还有多远|还要多久 => status
# LX06-AMAP-CTL: 换条路|躲开拥堵 => reroute prefer=avoid_jam
# LX06-AMAP-CTL: 去{query} => go dest={query}
# LX06-AMAP-CTL: 附近的{query} => search keyword={query}
# LX06-AMAP-CTL-WINDOW-START-MS: 5000
# LX06-AMAP-CTL-WINDOW-MAX-MS: 6000
# LX06-AMAP-CTL-TIMEOUT: resume
# LX06-EXIT-AMAP: 退出导航|结束导航

exit 2
