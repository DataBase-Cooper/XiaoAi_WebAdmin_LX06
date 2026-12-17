#!/bin/sh
# LX06-LOG-NAME: 抖音/B站
# LX06-SCRIPT-VERSION: V20261217-rc164
# LX06-MUSIC-MCP: 1
# LX06-COMBINED-MEDIA: 1
# LX06-MCP-TOOL: self.story.playback
# LX06-MEDIA-SEARCH: 1
# LX06-MCP-DESCRIPTION: 讲故事、视频搜索、抖音/B站/哔哩哔哩搜索或播放及控制。query 传原话。
# LX06-MCP-CHANNEL-WORDS: 讲故事,讲个故事,睡前故事,儿童故事,童话故事,成语故事,下一个故事,上一个故事,下一集,下一级,下一期,播放下一集,讲下一集,听下一集,换一集,换个故事,再讲一遍,故事循环,取消故事循环,停止讲故事,别讲故事了,^(请|麻烦)?(给我|帮我|给宝宝|给小朋友|给孩子)?(随机|随便)?讲.+$,^(请|麻烦)?(给我|帮我)?(说|来个|来一个).*故事$
# LX06-MUSIC-MCP-ASYNC: 1
# LX06-MUSIC-MCP-FINAL: 1
# LX06-MUSIC-MCP-LOCAL-VOICE: 1
# LX06-MUSIC-MCP-SKIP-TITLE: 1
# LX06-MUSIC-MCP-CHANNEL: 1
# LX06-OFFICIAL-MUSIC: 1
# LX06-OFFICIAL-MUSIC-READY: public
# LX06-MCP-XIAOAI-REPLY: silent
# LX06-RUN: root
# LX06-RESIDENT: on
# WEBD-UNINSTALL-TIMEOUT: 12

# LX06-SETTINGS: official_command
# 小爱通道指令=讲故事,讲个故事,说故事,说个故事,来个故事,随机讲故事,随便讲个故事,给宝宝讲故事,给宝宝讲个故事,给小朋友讲故事,给小朋友讲个故事,给孩子讲故事,给孩子讲个故事,儿童故事,睡前故事,童话故事,成语故事,寓言故事,神话故事,西游记故事,三国故事,历史故事,科普故事,恐龙故事,动物故事,绘本故事,习惯故事,民间故事,探险故事,古诗故事,名著故事,上一个故事,再讲一遍,讲个{story}故事,说个{story}故事,讲{story}故事,说{story}故事,来个{story}故事,给我讲{story}故事,帮我讲{story}故事,给宝宝讲{story}故事,给小朋友讲{story}故事,给孩子讲{story}故事,讲{story},给我讲{story},帮我讲{story},给宝宝讲{story},给孩子讲{story},给小朋友讲{story}
# 小爱通道下一个故事=下一个故事,换个故事,换一个故事,下一集,下一级,下一期,播放下一集,讲下一集,听下一集,换一集
# 小爱通道故事循环=故事循环,循环讲故事,单曲循环故事,取消故事循环,关闭故事循环
# 小爱通道停止讲故事=停止讲故事,不要讲故事了,别讲故事了,结束讲故事
# LX06-PANELS: eyJ2ZXJzaW9uIjoxLCJwYWlycyI6W1sibmV4dF93b3JkcyIsImVuZF9kaWFsb2dfbmV4dCJdLFsicHJldmlvdXNfd29yZHMiLCJlbmRfZGlhbG9nX3ByZXZpb3VzIl0sWyJzdG9wX3dvcmRzIiwiZW5kX2RpYWxvZ19zdG9wIl0sWyJzaW5nbGVfd29yZHMiLCJlbmRfZGlhbG9nX3NpbmdsZSJdLFsiY2FuY2VsX3NpbmdsZV93b3JkcyIsImVuZF9kaWFsb2dfY2FuY2VsX3NpbmdsZSJdXSwicm93cyI6W1swLCJkb3V5aW4tY2hlY2siLCJkb3V5aW4tc2F2ZS1jb29raWUiLCJkb3V5aW4tbG9nb3V0Il0sWzAsImJpbGliaWxpLWxvZ2luIiwiYmlsaWJpbGktbG9nb3V0Il0sWzIsInN0b3J5LWNsZWFyLXBsYXllZCJdXSwiZ3VpZGUiOnsidGl0bGUiOiLmk43kvZzmj5DnpLoiLCJjb2x1bW5zIjpbWzAsMV0sWzEsMV0sWzIsMywzXV19LCJmb3JtIjp7InNlY3Rpb25zIjpbWyLlhajlsYDorr7nva4iLCJibHVlIixbIm1jcF9yb3V0ZSIsImRvdXlpbl9jb29raWUiLFsiQGRvdXlpbi1jaGVjayIsIkBkb3V5aW4tc2F2ZS1jb29raWUiLCJAZG91eWluLWxvZ291dCJdLFsiQGJpbGliaWxpLWxvZ2luIiwiQGJpbGliaWxpLWxvZ291dCJdLFsibmV4dF93b3JkcyIsImVuZF9kaWFsb2dfbmV4dCJdLFsicHJldmlvdXNfd29yZHMiLCJlbmRfZGlhbG9nX3ByZXZpb3VzIl0sWyJzdG9wX3dvcmRzIiwiZW5kX2RpYWxvZ19zdG9wIl0sWyJzaW5nbGVfd29yZHMiLCJlbmRfZGlhbG9nX3NpbmdsZSJdLFsiY2FuY2VsX3NpbmdsZV93b3JkcyIsImVuZF9kaWFsb2dfY2FuY2VsX3NpbmdsZSJdLCIjZ3VpZGUiXV0sWyLpn7PkuZDlip/og73phY3nva4iLCJ0ZWFsIixbIm1jcF9jaGFubmVsX3dvcmRzIiwibXVzaWNfc291cmNlX3ByaW9yaXR5IiwicHJlZmxpZ2h0X3NlY29uZHMiLCJvZmZpY2lhbF9tdXNpYyJdXSxbIuaVheS6i+WKn+iDvemFjee9riIsInZpb2xldCIsWyJvZmZpY2lhbF9jb21tYW5kIiwic3Rvcnlfc291cmNlX3ByaW9yaXR5Iiwic3RvcnlfcHJlZmxpZ2h0X3NlY29uZHMiLCJvZmZpY2lhbF9zdG9yeSIsInNraXBfcGxheWVkIixbIkBzdG9yeS1jbGVhci1wbGF5ZWQiXV1dLFsi5pCc57Si5Yqf6IO96YWN572uIiwiYW1iZXIiLFsidmlkZW9fY2hhbm5lbF93b3JkcyIsInZpZGVvX3NvdXJjZV9wcmlvcml0eSJdXV0sImxpbmVzIjp7Im1jcF9jaGFubmVsX3dvcmRzIjo2LCJvZmZpY2lhbF9jb21tYW5kIjo2LCJ2aWRlb19jaGFubmVsX3dvcmRzIjo0fSwiZm9vdGVyIjpbImxvYWQiLCJzYXZlIl0sIndlaWdodHMiOlsxLDJdLCJwcmltYXJ5Ijoic2F2ZSJ9LCJlbiI6eyLlhajlsYDorr7nva4iOiJHZW5lcmFsIHNldHRpbmdzIiwi6Z+z5LmQ5Yqf6IO96YWN572uIjoiTXVzaWMiLCLmlYXkuovlip/og73phY3nva4iOiJTdG9yaWVzIiwi5pCc57Si5Yqf6IO96YWN572uIjoiVmlkZW8gc2VhcmNoIiwi5pON5L2c5o+Q56S6IjoiSG93IHRvIHVzZSIsIumfs+S5kCDCtyDmkq3mlL7mmKXlpKnnmoTmlYXkuovvvI/mnaXngrnovbvpn7PkuZAiOiJNdXNpYyDCtyDmkq3mlL7mmKXlpKnnmoTmlYXkuosgLyDmnaXngrnovbvpn7PkuZAiLCLmlYXkuosgwrcg6K6y5bCP54yq5L2p5aWH56ysM+mbhu+8j+iusuS4quedoeWJjeaVheS6iyI6IlN0b3JpZXMgwrcg6K6y5bCP54yq5L2p5aWH56ysM+mbhiAvIOiusuS4quedoeWJjeaVheS6iyIsIuaQnOe0oiDCtyDmipbpn7PmkJzntKLmlrDpl7vvvI9C56uZ5pKt5pS+6Iiq5ouNIjoiU2VhcmNoIMK3IOaKlumfs+aQnOe0ouaWsOmXuyAvIELnq5nmkq3mlL7oiKrmi40iLCLlgZzmkq0gwrcg5LiN5ZCs5LqGIjoiU3RvcCDCtyDkuI3lkKzkuoYiLCLkuIrkuIDpppbjgIHkuIvkuIDpppbjgIHljZXmm7Llvqrnjq/jgIHlj5bmtojljZXmm7Llvqrnjq8iOiJQcmV2aW91cywgbmV4dCwgcmVwZWF0IG9uZSwgY2FuY2VsIHJlcGVhdCIsIuS4i+S4gOmbhuOAgeWGjeiusuS4gOmBjeOAgeaVheS6i+W+queOr+OAgeWPlua2iOaVheS6i+W+queOryI6Ik5leHQgZXBpc29kZSwgcmVwbGF5LCByZXBlYXQgb25lLCBjYW5jZWwgcmVwZWF0Iiwi6KeG6aKR5pCc57Si5oyJ5LyY5YWI57qn77yM5oyH5a6a5bmz5Y+w5LiN5YiH5o2iXG7pppbpobXlgJLluo/vvIzmkq3lrozlgZzjgIJcbuS4iuS4gOadoeOAgeS4i+S4gOadoeOAgemHjeaSreOAgeWNleadoeW+queOr+OAgeaVtOmhteW+queOr+OAgeWPlua2iOW+queOryI6IlZpZGVvIHNlYXJjaCB1c2VzIHlvdXIgc291cmNlIHByZWZlcmVuY2UuIE5hbWluZyBhIHBsYXRmb3JtIGxvY2tzIGl0LiBOZXdlc3QgZmlyc3QsIGZpcnN0IHBhZ2Ugb25seS4gUHJldmlvdXMsIG5leHQsIHJlcGxheSwgcmVwZWF0IG9uZSwgcmVwZWF0IHBhZ2UsIGNhbmNlbCByZXBlYXQuIiwi54Ot6Zeo5q2M5puy44CB5rWB6KGM5q2M5puy44CB57uP5YW46ICB5q2M44CB5b2x6KeG5q2M5puy44CB5YS/5q2M44CB5pGH5rua5LmQ44CB5rCR6LCj44CB5Y+k6aOO5q2M5puy44CB6K+05ZSx44CB54i15aOr5LmQ44CBREroiJ7mm7LjgIHmiI/mm7LjgIHnuqLmrYzmsJHmrYzjgIHnsqTor63mrYzmm7LjgIHpl73ljZfor63mrYzmm7LjgIHoi7HmlofmrYzmm7LjgIHml6Xpn6nmrYzmm7LjgIHovbvpn7PkuZDjgIHkvKTmhJ/mg4XmrYzjgIHmsrvmhIjmiJblirHlv5fjgIHmrKLlv6vmiJbovbvmnb7jgIHovabovb3pn7PkuZDjgIHov5DliqjlgaXouqvjgIHlub/lnLroiJ4iOiJIaXRzLCBwb3AsIGNsYXNzaWNzLCBzb3VuZHRyYWNrcywgY2hpbGRyZW7igJlzIHNvbmdzLCByb2NrLCBmb2xrLCBDaGluZXNlIHN0eWxlLCByYXAsIGphenosIGRhbmNlLCBvcGVyYSwgcGF0cmlvdGljIGFuZCBmb2xrIHNvbmdzLCBDYW50b25lc2UsIEhva2tpZW4sIEVuZ2xpc2gsIEphcGFuZXNlIGFuZCBLb3JlYW4sIGVhc3kgbGlzdGVuaW5nLCBiYWxsYWRzLCB1cGxpZnRpbmcsIGNoZWVyZnVsLCBkcml2aW5nLCB3b3Jrb3V0cyBhbmQgc3F1YXJlIGRhbmNlLiIsIuedoeWJjeaVheS6i+OAgee7mOacrOaVheS6i+OAgeS5oOaDr+WFu+aIkOOAgeenkeaZruaVheS6i+OAgeWKqOeJqeaVheS6i+OAgeaBkOm+meaVheS6i+OAgeerpeivneaVheS6i+OAgeWvk+iogOaVheS6i+OAgeS+puaOouWGkumZqeOAgeaIkOivreaVheS6i+OAgeelnuivneaVheS6i+OAgeawkemXtOaVheS6i+OAgeWOhuWPsuaVheS6i+OAgeivl+ivjeWbveWtpuOAgeilv+a4uOiusOOAgeS4ieWbveaVheS6i+OAgee7j+WFuOWQjeiRlyI6IkJlZHRpbWUsIHBpY3R1cmUgYm9va3MsIGhhYml0cywgc2NpZW5jZSwgYW5pbWFscywgZGlub3NhdXJzLCBmYWlyeSB0YWxlcywgZmFibGVzLCBkZXRlY3RpdmUgYWR2ZW50dXJlcywgaWRpb21zLCBteXRocywgZm9sa2xvcmUsIGhpc3RvcnksIHBvZXRyeSwgSm91cm5leSB0byB0aGUgV2VzdCwgVGhyZWUgS2luZ2RvbXMgYW5kIGNsYXNzaWNzLiIsIuaQnOe0oumAmumBk+ivje+8iE1DUCAvIOWwj+eIse+8iSI6IlZpZGVvIHNlYXJjaCB0cmlnZ2VycyAoTUNQIC8gWGlhb0FJKSIsIuaVheS6i+mAmumBk+ivje+8iE1DUCAvIOWwj+eIse+8iSI6IlN0b3J5IHRyaWdnZXJzIChNQ1AgLyBYaWFvQUkpIiwi5pCc57Si5rqQ5LyY5YWI57qn77yI5LuF6KeG6aKR5pCc57Si77yJIjoiU291cmNlIHByZWZlcmVuY2UgKGdlbmVyaWMgdmlkZW8gc2VhcmNoZXMgb25seSkiLCLkvovlpoLnu5nlranlrZDorrJ75pWF5LqL5ZCNfe+8jOWkmuS4quivtOazleeUqOmAl+WPt+WIhumalOOAgiI6IkV4YW1wbGU6IOe7meWtqeWtkOiusnvmlYXkuovlkI19LiBTZXBhcmF0ZSBwaHJhc2VzIHdpdGggY29tbWFzLiIsIuS+i+WmguaKlumfs+aQnOe0onvmkJzntKLlhoXlrrl977yM5aSa5Liq6K+05rOV55So6YCX5Y+35YiG6ZqU44CCIjoiRXhhbXBsZTog5oqW6Z+z5pCc57Sie+aQnOe0ouWGheWuuX0uIFNlcGFyYXRlIHBocmFzZXMgd2l0aCBjb21tYXMuIiwi5LiL5LiA5p2h5YiH5o2i6K+NIjoiTmV4dCBpdGVtIHBocmFzZXMiLCLkuIrkuIDmnaHliIfmjaLor40iOiJQcmV2aW91cyBpdGVtIHBocmFzZXMiLCLnu5PmnZ/mkq3mlL7or40iOiJTdG9wIHBsYXliYWNrIHBocmFzZXMiLCLljZXmnaHlvqrnjq/or40iOiJSZXBlYXQgb25lIGl0ZW0gcGhyYXNlcyIsIuWPlua2iOWNleadoeW+queOr+ivjSI6IkNhbmNlbCByZXBlYXQgcGhyYXNlcyJ9fQ==
  # LX06-NORMALIZE: {"next_words":[["，",","],"trimEndComma"],"previous_words":[["，",","],"trimEndComma"],"stop_words":[["，",","],"trimEndComma"],"single_words":[["，",","],"trimEndComma"],"cancel_single_words":[["，",","],"trimEndComma"],"mcp_channel_words":[["，",","],"trimEndComma"],"official_command":[["，",","],"trimEndComma","collapseCommas"],"video_channel_words":[["，",","],"trimEndComma","collapseCommas"]}
# LX06-EXTENSION-BEGIN
# {"version":1,"title":"抖音/B站","description":"音乐 · 播放春天的故事／来点轻音乐\n上一首、下一首、单曲循环、取消单曲循环\n热门歌曲、流行歌曲、经典老歌、影视歌曲、儿歌\n摇滚乐、民谣、古风歌曲、说唱、爵士乐、DJ舞曲\n戏曲、红歌民歌、粤语歌曲、闽南语歌曲、英文歌曲、日韩歌曲\n轻音乐、伤感情歌、治愈或励志、欢快或轻松、车载音乐、运动健身、广场舞\n\n故事 · 讲小猪佩奇第3集／讲个睡前故事\n下一集、再讲一遍、故事循环、取消故事循环\n睡前故事、绘本故事、习惯养成、科普故事、动物故事、恐龙故事\n童话故事、寓言故事、侦探冒险、成语故事、神话故事、民间故事\n历史故事、诗词国学、西游记、三国故事、经典名著\n\n搜索 · 抖音搜索新闻／B站播放航拍\n视频搜索按优先级，指定平台不切换\n首页倒序，播完停。\n上一条、下一条、重播、单条循环、整页循环、取消循环\n\n停播 · 不听了","load":"load","fields":[{"name":"mcp_route","label":"调用方式","type":"select","options":["local","ai"],"optionLabels":["本地直连","云端 AI 判断"],"default":"local","group":"全局设置"},{"name":"douyin_cookie","label":"抖音登录凭据（请用小爱-抖音登录工具）","type":"password","maxBytes":2048,"group":"全局设置"},{"name":"next_words","label":"下一条切换词","type":"text","maxBytes":256,"default":"下一首,下一集,下一个,下一条,下一首歌,播放下一首,播放下一首歌,切到下一首,换一首,换首歌,切歌,下一个故事,换个故事,换一个故事,下一期,播放下一集,换一集,换一条,下一条视频","group":"全局设置"},{"name":"end_dialog_next","label":"命令后结束对话（小智/豆包/超级小爱）","type":"checkbox","widget":"switch","default":"true","group":"全局设置"},{"name":"previous_words","label":"上一条切换词","type":"text","maxBytes":256,"default":"上一首,上一集,上一个,上一条,上一首歌,播放上一首,播放上一首歌,切到上一首,上一个故事,上一期,播放上一集,讲上一集,听上一集,上一条视频,上一个视频,上个视频","group":"全局设置"},{"name":"end_dialog_previous","label":"命令后结束对话（小智/豆包/超级小爱）","type":"checkbox","widget":"switch","default":"true","group":"全局设置"},{"name":"stop_words","label":"结束播放词","type":"text","maxBytes":256,"default":"停止播放,退出播放,闭嘴,关闭音乐,关闭故事,关闭播放,停止,停止音乐,停止播放音乐,停止播放故事,停止播放视频,停止讲故事,停止视频,结束播放,结束讲故事,别放了,别播了,不听了","group":"全局设置"},{"name":"end_dialog_stop","label":"命令后结束对话（小智/豆包/超级小爱）","type":"checkbox","widget":"switch","default":"true","group":"全局设置"},{"name":"single_words","label":"单条循环词","type":"text","maxBytes":256,"default":"单条循环,单曲循环,单集循环,单个循环,循环这一首,循环这一集,循环这一个,循环这一条,循环当前,重复播放,开启单曲循环,打开单曲循环,这首歌单曲循环,故事循环,循环讲故事,单曲循环故事","group":"全局设置"},{"name":"end_dialog_single","label":"命令后结束对话（小智/豆包/超级小爱）","type":"checkbox","widget":"switch","default":"true","group":"全局设置"},{"name":"cancel_single_words","label":"取消单条循环词","type":"text","maxBytes":256,"default":"取消单条循环,取消单曲循环,取消单集循环,取消单个循环,取消循环,关闭循环,退出循环,停止循环,结束循环,取消循环播放,关闭单曲循环,退出单曲循环,不要单曲循环,取消故事循环,关闭故事循环","group":"全局设置"},{"name":"end_dialog_cancel_single","label":"命令后结束对话（小智/豆包/超级小爱）","type":"checkbox","widget":"switch","default":"true","group":"全局设置"},{"name":"mcp_channel_words","label":"音乐通道词（MCP / 小爱）","type":"textarea","maxBytes":1536,"default":"播放音乐,放音乐,放首歌,放点音乐,随机播放,随便播放,随便听听,随机听歌,抖音热歌,热门歌曲,^(播放一首|播放|我要听|我想听|放首|来一首|来首|听) *(?<歌手>.+)的(专辑)?(?<专辑>.+)(专辑)?(里面|当中|里|中)的(?<歌名>.+)$,^(播放|(我)?(要|想)听|放首|来首|听) *《(?<专辑>.+)》专辑$,^((随机)?播放(歌曲|一首|点)?|随便(播放|放)点|(我)?(要|想)听|(放|来)((一)?首|点)|开点|听) *(?<歌名>.*(热门|最火|好听|儿歌|老歌|粤语|影视|助眠|开车|运动|嗨歌|主题曲|插曲|热歌|榜单|排行).*)$,^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|来点|开点|听) *(?<歌手>.+)的专辑(?<专辑>.+)$,^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|来点|开点|听) *(?<歌手>.+)的(?<专辑>.+)专辑$,^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|来点|开点|听) *专辑(?<专辑>.+)$,^(播放|(我)?(要|想)听|(放|来)(一)?首|听) *(?<专辑>.+)专辑$,^(播放(歌曲|一首)?|随便(播放|放)点|(我)?(要|想)听|(放|来)(一)?首|放|来点|开点|听) *(?<歌手>.+)的(歌|歌曲|热门歌曲|代表作)$,^(播放(歌曲|一首)?|随便(播放|放)点|我(要|想)听|(放|来)(一)?首|来点|开点|听) *(?<歌手>.+)的(?<歌名>.+)$,^((随机)?播放(歌曲|一首|点)?|随便(播放|放)点|(我)?(要|想)听|(放|来)((一)?首|点)|开点|听) *(?<歌名>.+)$","group":"音乐功能配置"},{"name":"music_source_priority","label":"音乐源优先级","type":"select","options":["bili_first","douyin_first","bili_only","douyin_only"],"optionLabels":["哔哩哔哩优先（抖音兜底）","抖音优先（哔哩哔哩兜底）","仅使用哔哩哔哩","仅使用抖音"],"default":"bili_first","group":"音乐功能配置"},{"name":"preflight_seconds","label":"音乐预检时长（秒）","type":"number","format":"integer","min":1,"max":5,"default":"2","env":"LX06_MUSIC_PREFLIGHT_SECONDS","group":"音乐功能配置"},{"name":"official_music","label":"小爱点歌（打开小爱也会用该插件）","type":"checkbox","widget":"switch","default":"true","group":"音乐功能配置"},{"name":"official_command","label":"故事通道词（MCP / 小爱）","type":"textarea","maxBytes":1024,"default":"讲故事,讲个故事,说故事,说个故事,来个故事,随机讲故事,随便讲个故事,给宝宝讲故事,给宝宝讲个故事,给小朋友讲故事,给小朋友讲个故事,给孩子讲故事,给孩子讲个故事,儿童故事,睡前故事,童话故事,成语故事,寓言故事,神话故事,西游记故事,三国故事,历史故事,科普故事,恐龙故事,动物故事,绘本故事,习惯故事,民间故事,探险故事,古诗故事,名著故事,上一个故事,再讲一遍,讲个{故事名}故事,说个{故事名}故事,讲{故事名}故事,说{故事名}故事,来个{故事名}故事,给我讲{故事名}故事,帮我讲{故事名}故事,给宝宝讲{故事名}故事,给小朋友讲{故事名}故事,给孩子讲{故事名}故事,讲{故事名},给我讲{故事名},帮我讲{故事名},给宝宝讲{故事名},给孩子讲{故事名},给小朋友讲{故事名}","placeholder":"例如给孩子讲{故事名}，多个说法用逗号分隔。","group":"故事功能配置"},{"name":"story_source_priority","label":"故事源优先级","type":"select","options":["douyin_first","bili_first","bili_only","douyin_only"],"optionLabels":["抖音优先（哔哩哔哩兜底）","哔哩哔哩优先（抖音兜底）","仅使用哔哩哔哩","仅使用抖音"],"default":"douyin_first","group":"故事功能配置"},{"name":"story_preflight_seconds","label":"故事预检时长（秒）","type":"number","format":"integer","min":1,"max":5,"default":"2","env":"LX06_MUSIC_PREFLIGHT_SECONDS","group":"故事功能配置"},{"name":"official_story","label":"小爱讲故事（打开后小爱同学也会用该插件讲故事）","type":"checkbox","widget":"switch","default":"true","group":"故事功能配置"},{"name":"skip_played","label":"跳过已听过的故事（随机点播跳过已听故事，指定故事名仍可重复点播）","type":"checkbox","widget":"switch","default":"true","group":"故事功能配置"},{"name":"video_channel_words","label":"搜索通道词（MCP / 小爱）","type":"textarea","default":"抖音搜索{搜索内容},哔哩哔哩搜索{搜索内容},B站搜索{搜索内容},抖音播放{搜索内容},哔哩哔哩播放{搜索内容},B站播放{搜索内容},视频搜索{搜索内容}","maxBytes":640,"placeholder":"例如抖音搜索{搜索内容}，多个说法用逗号分隔。","group":"搜索功能配置"},{"name":"video_source_priority","label":"搜索源优先级（仅视频搜索）","type":"select","options":["bili_first","douyin_first","bili_only","douyin_only"],"optionLabels":["哔哩哔哩优先（抖音兜底）","抖音优先（哔哩哔哩兜底）","仅使用哔哩哔哩","仅使用抖音"],"default":"bili_first","group":"搜索功能配置"}],"actions":[{"id":"load","label":"读取配置","fields":[]},{"id":"save","label":"保存","fields":["mcp_route","next_words","end_dialog_next","previous_words","end_dialog_previous","stop_words","end_dialog_stop","single_words","end_dialog_single","cancel_single_words","end_dialog_cancel_single","mcp_channel_words","music_source_priority","preflight_seconds","official_music","official_command","story_source_priority","story_preflight_seconds","official_story","skip_played","video_channel_words","video_source_priority"]},{"id":"bilibili-login","label":"哔哩哔哩 App 扫码登录","fields":[]},{"id":"bilibili-logout","label":"退出哔哩哔哩登录","fields":[]},{"id":"douyin-check","label":"检测抖音登录","fields":[]},{"id":"douyin-save-cookie","label":"保存抖音凭据","fields":["douyin_cookie"]},{"id":"douyin-logout","label":"退出抖音登录","fields":[]},{"id":"story-clear-played","label":"清空已听故事记录","fields":[]}]}
# LX06-EXTENSION-END

media_engine=music
media_owner=
{ read -r media_owner </tmp/lx06-online-music/owner; } 2>/dev/null || :
video_setting() {
    local key=$1 def=$2 config value
    config=$( /usr/lib/lx06/script-settings show "$(readlink -f "$0")" 2>/dev/null ) || config=
    if [ -n "$config" ] && value=$(printf '%s' "$config" | jsonfilter -e "@.values.$key" 2>/dev/null); then
        printf '%s' "$value"
    else
        printf '%s' "$def"
    fi
}
# Literal prefixes only. Do not compile administrator or ASR text as regex/shell.
video_words() {
    VW_INPUT="$1" VW_RULES="$2" VW_MODE="${3:-}" LC_ALL=C awk '
    function norm(s){gsub(/[ \t\r]/,"",s); sub(/^b站/,"B站",s);return s}
    BEGIN {
        raw=ENVIRON["VW_RULES"]; q=ENVIRON["VW_INPUT"]
        gsub(/，/,",",raw); gsub(/＝/,"=",raw)
        rows=split(raw,line,"\n")
        for(i=1;i<=rows;i++){
            row=norm(line[i]); if(!length(row))continue
            n=split(row,a,",")
            for(j=1;j<=n;j++){
                w=norm(a[j]);if(!length(w))continue
                sub(/[{](搜索内容|query)[}]$/,"",w)
                if(length(w)>96||w~/[{}="\\[:cntrl:]]/)exit 2
                if(w!~/^(抖音|B站|哔哩哔哩|视频).+/)exit 2
                if(ENVIRON["VW_MODE"]!=""){
                    if(!seen[w]++){
                        sep=(prefixes==""?"":",")
                        prefixes=prefixes sep w
                        templates=templates sep w "{搜索内容}"
                    }
                    continue
                }
                if(length(w)<=best)continue
                for(k=1;k<=length(q);k++){
                    s=norm(substr(q,1,k))
                    if(length(s)>length(w))break
                    if(s==w){best=length(w);result=substr(q,k+1);sub(/^[ \t]+/,"",result);break}
                }
            }
        }
        if(ENVIRON["VW_MODE"]!=""){
            print (ENVIRON["VW_MODE"]=="display" && length(templates)<=640 ? templates : prefixes)
            exit 0
        }
        if(q=="")exit 0
        if(!length(result))exit 1
        print result
    }'
}
# Web88 shows Chinese templates. Existing routers read bare video prefixes
# and {story} directly from DATA. Never transform the music regex or secrets.
media_form() {
    local raw="$1" mode="$2" words clean
    words=$(printf '%s' "$raw" | jsonfilter -e '@.values.video_channel_words' 2>/dev/null) ||
        { printf '%s\n' "$raw"; return 0; }
    clean=$(video_words '' "$words" "$mode") || {
        [ "$mode" = display ] || return 1
        printf '%s\n' "$raw"; return 0
    }
    printf '%s\n' "$raw" | VW_CLEAN="$clean" VW_MODE="$mode" LC_ALL=C awk '
      match($0,/[{,][[:space:]]*"official_command"[[:space:]]*:[[:space:]]*"([^"\\]|\\.)*"/){
          start=RSTART; stop=RSTART+RLENGTH
          field=substr($0,start,RLENGTH)
          match(field,/:[[:space:]]*"/)
          offset=start+RSTART+RLENGTH-1
          title=substr($0,offset,stop-offset-1)
          if(ENVIRON["VW_MODE"]=="display"){
              old=title
              gsub(/[{]story[}]/,"{故事名}",title)
              if(length(title)>1024)title=old
          } else gsub(/[{]故事名[}]/,"{story}",title)
          $0=substr($0,1,offset-1) title substr($0,stop-1)
      }
      match($0,/[{,][[:space:]]*"video_channel_words"[[:space:]]*:[[:space:]]*"([^"\\]|\\.)*"/){
          start=RSTART; stop=RSTART+RLENGTH
          field=substr($0,start,RLENGTH)
          match(field,/:[[:space:]]*"/)
          $0=substr($0,1,start+RSTART+RLENGTH-2) ENVIRON["VW_CLEAN"] "\"" substr($0,stop)
          found++
      }
      {print}
      END {if(found!=1)exit 1}'
}
# Convert only exact old factory presets. The load response does not write DATA.
media_upgrade_presets() {
    sed 's/\("next_words"[[:space:]]*:[[:space:]]*\)"\^((播放)?下一首(歌)?|切到下一首|换一首|换首歌|切歌)\$"/\1"下一首,下一集,下一个,下一条,下一首歌,播放下一首,播放下一首歌,切到下一首,换一首,换首歌,切歌,下一个故事,换个故事,换一个故事,下一期,播放下一集,换一集,换一条,下一条视频"/g;s/\("previous_words"[[:space:]]*:[[:space:]]*\)"\^((播放)?上一首(歌)?|切到上一首)\$"/\1"上一首,上一集,上一个,上一条,上一首歌,播放上一首,播放上一首歌,切到上一首,上一个故事,上一期,播放上一集,讲上一集,听上一集,上一条视频,上一个视频,上个视频"/g;s/\("stop_words"[[:space:]]*:[[:space:]]*\)"\^((停止|结束)播放(音乐)?|停止音乐|闭嘴|音乐停止|关掉音乐|退出音乐播放|(不要|别)放(音乐)?了)\$"/\1"停止播放,退出播放,闭嘴,关闭音乐,关闭故事,关闭播放,停止,停止音乐,停止播放音乐,停止播放故事,停止播放视频,停止讲故事,停止视频,结束播放,结束讲故事,别放了,别播了,不听了"/g;s/\("single_words"[[:space:]]*:[[:space:]]*\)"\^(开启|打开|这首歌)?单曲循环\$"/\1"单条循环,单曲循环,单集循环,单个循环,循环这一首,循环这一集,循环这一个,循环这一条,循环当前,重复播放,开启单曲循环,打开单曲循环,这首歌单曲循环,故事循环,循环讲故事,单曲循环故事"/g;s/\("cancel_single_words"[[:space:]]*:[[:space:]]*\)"\^(取消|关闭|退出|不要)单曲循环\$"/\1"取消单条循环,取消单曲循环,取消单集循环,取消单个循环,取消循环,关闭循环,退出循环,停止循环,结束循环,取消循环播放,关闭单曲循环,退出单曲循环,不要单曲循环,取消故事循环,关闭故事循环"/g'
}
shared_match() {
    local values settings
    settings=$(/usr/lib/lx06/script-settings show "$(readlink -f "$0")" 2>/dev/null) || settings=
    values=$(printf '%s' "$settings" | media_upgrade_presets | jsonfilter -e '@.values.next_words' -e '@.values.previous_words' -e '@.values.stop_words' -e '@.values.single_words' -e '@.values.cancel_single_words' 2>/dev/null) || values=
    [ -n "$values" ] || values='下一首,下一集,下一个,下一条,下一首歌,播放下一首,播放下一首歌,切到下一首,换一首,换首歌,切歌,下一个故事,换个故事,换一个故事,下一期,播放下一集,换一集,换一条,下一条视频
上一首,上一集,上一个,上一条,上一首歌,播放上一首,播放上一首歌,切到上一首,上一个故事,上一期,播放上一集,讲上一集,听上一集,上一条视频,上一个视频,上个视频
停止播放,退出播放,闭嘴,关闭音乐,关闭故事,关闭播放,停止,停止音乐,停止播放音乐,停止播放故事,停止播放视频,停止讲故事,停止视频,结束播放,结束讲故事,别放了,别播了,不听了
单条循环,单曲循环,单集循环,单个循环,循环这一首,循环这一集,循环这一个,循环这一条,循环当前,重复播放,开启单曲循环,打开单曲循环,这首歌单曲循环,故事循环,循环讲故事,单曲循环故事
取消单条循环,取消单曲循环,取消单集循环,取消单个循环,取消循环,关闭循环,退出循环,停止循环,结束循环,取消循环播放,关闭单曲循环,退出单曲循环,不要单曲循环,取消故事循环,关闭故事循环'
    printf '%s\n' "$values" | LC_ALL=C VW_INPUT="$1" awk '
        BEGIN {q=ENVIRON["VW_INPUT"];split("next previous stop single cancel",actions," ")}
        NR<=5 {
            gsub(/，/,","); n=split($0,words,",")
            for(i=1;i<=n&&i<=32;i++){
                w=words[i];sub(/^[ \t]+/,"",w);sub(/[ \t]+$/,"",w)
                if(!length(w))continue
                if(w==q||(substr(w,1,1)=="^"&&substr(w,length(w))=="$"&&q~w)){
                    print actions[NR]; exit
                }
            }
        }'
}
media_control() {
    local raw="$1" cmd rules query choice
    cmd=$(printf '%s' "$raw" | sed -E 's/^(小爱同学|麻烦|请|帮我|给我|嗯|哦|呃|，|。|、|！|？|[[:space:]?!.,])+//; s/(。|！|？|，|、|[[:space:]?!.,])+$//')
    case "$cmd" in
        抖音*|[Bb]站*|哔哩哔哩*|视频*)
            rules=$(video_setting video_channel_words '抖音搜索{搜索内容},哔哩哔哩搜索{搜索内容},B站搜索{搜索内容},抖音播放{搜索内容},哔哩哔哩播放{搜索内容},B站播放{搜索内容},视频搜索{搜索内容}')
            if query=$(video_words "$cmd" "$rules"); then
                case "$cmd" in
                    抖音*) media_value="抖音搜索$query";;
                    视频*) media_value="视频搜索$query";;
                    *) media_value="B站搜索$query";;
                esac
                media_action=play; return 0
            fi;;
    esac
    cmd=$(printf '%s' "$cmd" | tr -d '[:space:]')
    if [ -n "$media_owner" ] || [ -s /tmp/lx06-online-music/play-request ]; then
        case "$cmd" in
            single|cancel|ordered|shuffle|page|next|previous|stop|replay|resume) return 1;;
            *) choice=$(shared_match "$cmd") || choice=;;
        esac
        case "$choice" in
            next|previous|stop) media_action=$choice; return 0;;
            single|cancel) media_action=mode media_value=$choice; return 0;;
        esac
    fi
    if [ -z "$media_owner" ] && [ ! -s /tmp/lx06-online-music/play-request ]; then
        case "$cmd" in
            *音乐*|*歌*|*故事*|*视频*|*音频*|*播*|*放*|停止*) ;;
            *) return 1;;
        esac
    fi
    local target='(音乐|歌曲|歌|故事|视频|音频|这首歌|讲故事|这个故事|这个视频|播放)'
    local halt='(停|停止|停下|停下来|停一下|停掉|停了|停播|停止播放|停止播|不要听了|不想听|不要再放了|停止一下|结束播放|关掉|关闭|结束|别(再)?播(放)?(了)?|不要(再)?播(放)?(了)?|别(再)?讲(了)?|不要(再)?讲(了)?|不听了|不想听了|别(再)?放(了)?|不要(再)?放(了)?|不播了|不放了|别唱了|别说了)'
    if printf '%s' "$cmd" | grep -Eq "^(先|快|赶紧)?($halt$target?|(把)?$target$halt|别(再)?(放|播|讲)${target}了)(吧|啊|啦|了)?$"; then
        media_action=stop
        return 0
    fi
    [ "$media_owner" = video ] || return 1
    case "$cmd" in
        换一个视频|下一个视频|下个视频) media_action=next;;
        重播|重播这一条|重新播放|再放一遍|再播一遍) media_action=replay;;
        循环播放|列表循环|整页循环|开启循环播放) media_action=mode media_value=整页循环;;
        单调循环) media_action=mode media_value=single;;
        顺序播放) media_action=mode media_value=ordered;;
        *) return 1;;
    esac
}
case "${1:-}" in
    --mcp-match|--mcp-tool|--official-command|--official-music|--music-mcp)
        media_raw=${2:-} media_value= media_action=
        if [ "$1" = --music-mcp ]; then
            media_raw=
            case "${2:-}" in play|mode) media_raw=${3:-};; esac
        fi
        if [ "$media_raw" = self.story.playback ]; then media_raw=${3:-}; fi
        case "$media_raw" in
            '{'*'}') media_raw=$(printf '%s' "$media_raw" | jsonfilter -e '@.query' 2>/dev/null || :);;
        esac
        if [ -n "$media_raw" ] && media_control "$media_raw"; then
            case "$1" in
                --mcp-match) printf 'match\n'; exit 0;;
                --official-music) [ "$#" = 3 ] || exit 2; set -- --official-music "${media_value:-$media_action}" "${3:-}";;
                --official-command) media_official=1; set -- --music-mcp "$media_action" "$media_value";;
                *) set -- --music-mcp "$media_action" "$media_value";;
            esac
        elif [ "$1" = --music-mcp ] || [ "$1" = --official-music ] || [ "$1" = --mcp-tool ] || [ "$1" = --official-command ]; then
            case "$media_raw" in
                视频搜索*|抖音搜索*|抖音播放*|[Bb]站搜索*|[Bb]站播放*|哔哩哔哩搜索*|哔哩哔哩播放*)
                    printf '%s\n' '{"code":1,"message":"请在已配置的平台点播词后说出搜索内容。"}'
                    exit 0;;
            esac
        fi;;
esac
case "${1:-}" in
    --mcp-tool|--mcp-match|--official-command|--story-public-refill|--story-pending-refill|--story-memory-retry)
        media_engine=story;;
    --web-action)
        if [ "${2:-}" = story-clear-played ]; then media_engine=story; fi;;
    --music-mcp|--official-music)
        case "${2:-}" in
            next|previous|replay|resume|stop|mode|single|cancel|ordered|shuffle)
                if [ "$media_owner" = story ]; then
                    media_engine=story
                fi;;
        esac;;
esac

if [ "$media_engine" = story ]; then
# 与音乐共享音源登录和播放器。故事单只保存当前会话的节目，已听记录单独保存。

set -e
music_entry=mcp
official_play_wake=
if [ "${media_official:-0}" = 1 ]; then
    music_entry=official
    { IFS= read -r official_play_wake </tmp/lx06-native-wake; } 2>/dev/null || official_play_wake=
fi
service_name=lx06-online-music
state_dir=/tmp/lx06-online-music
export LX06_STORY_ROWS=1
newline='
'
tab=$(printf '\t')
# Reserve working RAM for the stock audio pipeline and concurrent dialogue.
public_audio_reserve_kb=14336
music_log() {
    local _ts _tag _msg="$*" _lf=/tmp/lx06-keeper-logs/online_music_mcp.sh.log _sz
    _ts=$(date '+%Y-%m-%d %H:%M:%S' 2>/dev/null || :)
    case "$_msg" in
        '['*) _tag=;;
        缓存命中\ *|缓存未命中\ *|缓存更新\ *|缓存回退\ *) _tag='[信息] ';;
        已起播*|歌单就绪*|按需补故事队列*|队列续播*) _tag='[成功] ';;
        *触发风控*|*冷却*|*回退*|*未通过*|*警告*|*跳过*) _tag='[警告] ';;
        *失败*|*错误*|*异常*|*无可用*) _tag='[错误] ';;
        *) _tag='[信息] ';;
    esac
    if ( umask 077; mkdir -p /tmp/lx06-keeper-logs 2>/dev/null || :
         if [ -f "$_lf" ] && [ ! -L "$_lf" ]; then
             _sz=$(wc -c <"$_lf" 2>/dev/null || echo 0)
             case "$_sz" in ''|*[!0-9]*) _sz=0;; esac
             [ "$_sz" -le 60000 ] || mv -f "$_lf" "$_lf.1" 2>/dev/null || :
         fi
         [ ! -L "$_lf" ] && printf '%s %s%s\n' "$_ts" "$_tag" "$_msg" >>"$_lf" ) 2>/dev/null; then
        :
    else
        printf '%s %s%s\n' "$_ts" "$_tag" "$_msg" >&2
    fi
}
# The MCP launcher may open this script by file descriptor. Resolve it before
# acquiring fd 9 below so the configured priorities and refill path stay tied
# to the installed script, even when that descriptor was 9.
installed_script=$(readlink -f "$0" 2>/dev/null) || installed_script=$0

SETTINGS=/usr/lib/lx06/script-settings

mcp_channel_match() {
    rules=$1
    case "$rules" in
        *'{故事名}'*) rules=$(printf '%s' "$rules" | sed 's/{故事名}/{story}/g');;
    esac
    utterance=$(printf '%s' "$2" | sed -E 's/^[[:space:]]+//; s/(。|！|？|，|、|[[:space:]?!.,])+$//')
    [ -n "$utterance" ] || return 1
    while [ -n "$rules" ]; do
        rule=${rules%%,*}
        if [ "$rules" = "$rule" ]; then rules=; else rules=${rules#*,}; fi
        case "$rule" in
            *'{story}'*)
                prefix=${rule%%'{story}'*}; suffix=${rule#*'{story}'}
                case "$utterance" in "$prefix"?*"$suffix") return 0;; esac;;
            '^'*'$') printf '%s\n' "$utterance" | grep -Eq -e "$rule" && return 0;;
            '') ;;
            *) [ "$utterance" = "$rule" ] && return 0;;
        esac
    done
    return 1
}

if [ "${1:-}" = --mcp-match ]; then
    [ "$#" -eq 2 ] || exit 2
    # Old DATA may still contain patterns matching 播放…故事 or 播放…集.
    command_text=$(printf '%s' "$2" | sed -E 's/^(小爱同学|麻烦|请|帮我|给我|嗯|哦|呃|，|。|、|！|？|[[:space:]?!,])+//; s/(。|！|？|，|、|[[:space:]?!.,])+$//')
    case "$command_text" in
        播放下一集|听下一集) ;;
        播放*|放一首*|放首*|来一首*|来首*|点一首*|点首*|我要听*|我想听*|想听*|要听*|听*|放一下*|放一曲*|来一曲*|播一首*|播首*|随便播放*|随便放*|随机播放*|放点*|放些*|开点*|来点*|来些*|放故事*|放个*|讲一下*|讲一讲*|讲讲*|讲解*|讲个笑话*|讲一个笑话*|讲笑话*) exit 1;;
    esac
    config=$("$SETTINGS" show "$0") || exit 2
    rules=$(printf '%s' "$config" | jsonfilter -e '@.values.official_command') || exit 2
    rules=$(printf '%s' "$rules" | sed 's/，/,/g')
    # Upgrade only the stock presets. A cleared or edited list is intentional.
    case "$rules" in
        '讲故事,讲个故事,听故事,睡前故事,儿童故事,童话故事,成语故事,下一个故事,上一个故事,下一集,下一级,下一期,播放下一集,讲下一集,听下一集,换一集,换个故事,再讲一遍,故事循环,取消故事循环,停止讲故事,别讲故事了,^.*(讲|说|听|放|播放|来).*(故事)$,^.*(讲|听|播放).+(集|期)$'|\
        '讲故事,讲个故事,听故事,睡前故事,儿童故事,童话故事,成语故事,下一个故事,上一个故事,换个故事,再讲一遍,故事循环,取消故事循环,停止讲故事,别讲故事了,^.*(讲|说|听|放|播放|来).*(故事)$')
            rules=$(head -c 2048 "$0" | sed -n 's/^# LX06-MCP-CHANNEL-WORDS: //p');;
    esac
    controls=$(printf '%s' "$config" | jsonfilter -e '@.values.story_next_words' -e '@.values.story_stop_words' -e '@.values.story_loop_words' | tr '\n' ',' | sed 's/，/,/g')
    if mcp_channel_match "$rules,$controls,停止播放故事,结束播放故事,关掉故事,退出故事,停止讲故事,结束讲故事" "$2"; then printf 'match\n'; exit 0; fi
    exit 1
fi

player() { ubus -t 1 call mediaplayer "$@"; }
get() { printf '%s' "$1" | jsonfilter -e "$2"; }
status() {
    local reply code
    reply=$(ubus -S -t 2 call mediaplayer player_get_play_status) || return "$?"
    code=$(get "$reply" '@.code') || return 1
    [ "$code" = 0 ] || return 1
    get "$reply" '@.info'
}
stopped_status() {
    local attempt=1 info
    while [ "$attempt" -le 3 ]; do
        if info=$(status) && player_fields "$info"; then
            case "$play_status" in 0|3) return 0;; esac
        fi
        attempt=$((attempt + 1))
        [ "$attempt" -le 3 ] || break
        sleep 0.2
    done
    return 1
}
queue() { get "$1" '@.track_list[*]' || :; }

# Read the player fields from one snapshot. jsonfilter emits labelled
# values, so an absent field cannot shift the other fields into its position.
# jsonfilter can return status 1 after emitting the fields that do exist.
player_fields() {
    local fields item key value
    play_status= play_id= play_position= play_duration= play_type=
    fields=$(printf '%s' "$1" | jsonfilter \
        -e 'state=@.status' -e 'kind=@.media_type' -e 'id=@.play_song_detail.audio_id' \
        -e 'pos=@.play_song_detail.position' -e 'length=@.play_song_detail.duration') || :
    while [ -n "$fields" ]; do
        fields=${fields# }
        [ -n "$fields" ] || break
        case "$fields" in *';'*) ;; *) return 1;; esac
        item=${fields%%;*}
        fields=${fields#*;}
        case "$item" in 'export '*=*) ;; *) return 1;; esac
        key=${item%%=*}
        value=${item#*=}
        value=${value#\'}
        value=${value%\'}
        case "$value" in ''|*[!0-9]*) continue;; esac
        case "$key" in
            'export state') play_status=$value;;
            'export kind') play_type=$value;;
            'export id') play_id=$value;;
            'export pos') play_position=$value;;
            'export length') play_duration=$value;;
        esac
    done
    [ -n "$play_status" ]
}
# The stock player's common mode releases URL playback; "common" only pauses it.
stock_aux_active() {
    [ "$(player get_mdc_active_status 2>/dev/null | jsonfilter -e '@.player' 2>/dev/null)" = aux ]
}

stop_player() {
    stock_aux_active && return 1
    ubus -t 4 call mediaplayer player_play_operation '{"action":"stop","media":"common_mode"}'
}
next_track() {
    response=$(player player_play_operation '{"action":"next","media":"common"}') &&
        [ "$(get "$response" '@.code')" = 0 ]
}
stop_refill() { ubus -t 1 call service delete '{"name":"lx06-online-music"}' >/dev/null 2>&1 || :; }
error() { music_log "[警告] $1"; printf '{"code":1,"message":"%s"}\n' "$1"; exit 0; }

uptime_seconds() {
    local elapsed idle
    read -r elapsed idle < /proc/uptime || return 1
    printf '%s' "${elapsed%%.*}"
}

uptime_millis() {
    local elapsed whole fraction
    read -r elapsed _ </proc/uptime || return 1
    whole=${elapsed%.*}
    fraction=${elapsed#*.}
    case "$whole:$fraction" in *[!0-9:]*|:*|*:) return 1;; esac
    [ "${#fraction}" = 2 ] || return 1
    printf '%s\n' "$((whole * 1000 + (1$fraction - 100) * 10))"
}

# Only the worker observing a committed playlist may authorize custom frames.
music_ring_start() {
    local helper release dir=/tmp/lx06-dialog-led
    music_ring_pid=
    helper=/usr/lib/lx06/music-ring
    if [ ! -x "$helper" ]; then
        release=$(installed_music_release) || release="$portable_music_runtime"
        helper="$release/music-ring"
    fi
    [ -f "$helper" ] && [ ! -L "$helper" ] && [ -O "$helper" ] && [ -x "$helper" ] || return 0
    [ -d "$dir" ] || mkdir "$dir" 2>/dev/null || :
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] && [ ! -L "$dir/lease" ] || return 0
    : >>"$dir/lease" || return 0
    rm -f "$state_dir/ring-ready.$$" "$state_dir/ring-yield.$$"
    "$helper" 9>&- </dev/null >/dev/null 2>&1 &
    music_ring_pid=$!
}

music_refill_cleanup() {
    if [ -n "${announce_pid:-}" ]; then
        kill_pid_tree "$announce_pid"
        wait "$announce_pid" 2>/dev/null || :
    fi
    if [ -n "${build_pid:-}" ]; then
        kill_pid_tree "$build_pid"
        wait "$build_pid" 2>/dev/null || :
    fi
    if [ -n "${music_ring_pid:-}" ]; then
        kill "$music_ring_pid" 2>/dev/null || :
        wait "$music_ring_pid" 2>/dev/null || :
        rm -f "$state_dir/ring-ready.$$" "$state_dir/ring-yield.$$"
    fi
    public_drop_stage
}

# Preserve the original gain and stock LED behavior without the optional helper.
music_pcm_led_focus() {
    local tick action event finished kind number owner=- now
    if ! { read -r tick action event finished <"$state_dir/pcm-stock-focus-order"; } 2>/dev/null; then
        return 0
    fi
    [ "$action" = stop ] || return 0
    case "$tick" in ''|*[!0-9]*|??????????*) return 0;; esac
    if { read -r kind number _ </tmp/lx06-native-wake; } 2>/dev/null; then
        case "$kind:$number" in
            local:[0-9]*|official:[0-9]*)
                case "$number" in *[!0-9]*) ;; *) owner="$kind-$number";; esac;;
        esac
    fi
    [ "$owner" = "$finished" ] || return 0
    [ "$event" != idle-observed ] || return 1
    now=$(uptime_seconds) || return 0
    # A short tail allows stock TTS to drain. An LED left behind by a
    # finished dialogue cannot renew focus for the entire playlist.
    [ "$((now * 100 - tick))" -lt 350 ]
}

music_pcm_reconcile_idle() {
    local tick action uptime
    { read -r tick action _ <"$state_dir/pcm-stock-focus-order"; } 2>/dev/null || return 0
    [ "$action" = start ] || return 0
    case "$tick" in ''|*[!0-9]*|??????????*) return 0;; esac
    IFS=' .' read -r uptime _ </proc/uptime || return 0
    [ "$((uptime * 100 - tick))" -ge 2000 ] || return 0
    /bin/wakeup.sh --lx06-music-focus-idle "$tick" >/dev/null 2>&1 || :
}

music_stock_light() (
    local position="$1" flags label silent= dialog=0 speaking=0 rhythm=0 playing=0 labels idle_effect=0 custom=0
    local lease=/tmp/lx06-dialog-led had_gain=0
    local stock_levels=/tmp/lx06-music-duck/stock-levels
    local ready="$state_dir/ring-ready.$$" yield="$state_dir/ring-yield.$$" mixed=0 slot stamp
    if { read -r slot <"$state_dir/public-slot"; } 2>/dev/null && [ -d "$state_dir/public-$slot.pcm" ]; then mixed=1; fi
    if [ -n "${music_ring_pid:-}" ] && kill -0 "$music_ring_pid" 2>/dev/null; then
        custom=1
    elif [ -e "$state_dir/ring-phase" ]; then
        # A command process can race the worker. The worker owns the lamps.
        return 0
    fi
    [ ! -f /tmp/lx06-music-duck/levels ] || return 0
    case "$position" in
        gain-only) [ -f "$stock_levels" ] || return 0;;
        off) ;;
        ''|*[!0-9]*) return 0;;
        *)
            playing=1
            # The native switch controls stock effect 14. A deployed music
            # renderer owns confirmed playback independently of that effect.
            if [ "$custom" = 0 ]; then
                flags=$(player get_playled_status 2>/dev/null | jsonfilter -e '@.info') || return 0
                [ "$flags" = 1 ] || position=off
            fi;;
    esac
    [ -d "$lease" ] || { (umask 077; mkdir "$lease") 2>/dev/null || :; }
    [ -d "$lease" ] && [ ! -L "$lease" ] && [ -O "$lease" ] && [ ! -L "$lease/lease" ] || return 1
    exec 8>>"$lease/lease"
    flock -n -x 8 || return 0
    [ ! -f /tmp/lx06-music-duck/levels ] || return 0
    if [ -r /tmp/silent.flag ]; then read -r silent </tmp/silent.flag || :; fi
    if [ "$silent" = 1 ] && [ "$position" != gain-only ]; then position=off; fi
    flags=$(ubus -t 1 call led status 2>/dev/null | jsonfilter -e '@.info') || return 0
    labels=$(get "$flags" '@.effect[*].type' 2>/dev/null || :)
    for label in $labels; do
        case "$label" in
            1|2|9|11) dialog=1;;
            3) dialog=1 speaking=1;;
            5) [ "$custom" = 1 ] || return 0; idle_effect=1;;
            14) rhythm=1;;
            *) [ "$custom" = 0 ] || : >"$yield"; return 0;;
        esac
    done
    # The ready callback can close the voice hook before the stock effects
    # finish. Refresh focus from the live dialogue effects as well.
    if [ "$mixed" = 1 ]; then
        if [ "$dialog" = 0 ] && [ -f "$state_dir/pcm-stock-focus" ] &&
           [ -f /tmp/lx06-openwakeword/ready ]; then
            music_pcm_reconcile_idle
        fi
        if [ "$dialog" = 1 ] && music_pcm_led_focus && read -r stamp _ </proc/uptime; then
            printf '%s\n' "${stamp%%.*}" >"$state_dir/pcm-stock-effects"
        elif [ -e "$state_dir/pcm-stock-effects" ]; then
            rm -f "$state_dir/pcm-stock-effects"
        fi
    fi
    if [ "$speaking" = 1 ] && [ -f "$stock_levels" ]; then
        /bin/wakeup.sh --lx06-music-stock try-release >/dev/null 2>&1 || :
    fi
    if [ "$position" = gain-only ]; then
        if [ "$custom" = 1 ]; then
            if [ "$dialog" = 1 ]; then : >"$yield"; else rm -f "$ready" "$yield"; fi
        fi
        # A stock TTS handoff can hide the track. Mixer ownership and
        # the dialogue LED lease still suffice to release our gain.
        [ "$dialog" = 1 ] || /bin/wakeup.sh --lx06-music-stock idle >/dev/null 2>&1 || :
        if [ ! -f "$stock_levels" ]; then music_trace stock-gain-released; fi
        return 0
    fi
    if [ "$dialog" = 1 ]; then
        [ "$custom" = 0 ] || : >"$yield"
        if [ "$playing" = 1 ] && [ "$speaking" = 0 ] && [ "$mixed" = 0 ]; then
            if [ -f "$stock_levels" ]; then had_gain=1; fi
            /bin/wakeup.sh --lx06-music-stock active >/dev/null 2>&1 || :
            if [ "$had_gain" = 0 ] && [ -f "$stock_levels" ]; then music_trace stock-gain-held; fi
        fi
        # The wrappers acquire this same lease. Call the LED service while
        # holding it so a wrapper cannot silently skip our transition.
        [ "$rhythm" = 0 ] || ubus -t 1 call led shut '{"L":14}' >/dev/null 2>&1 || :
        return 0
    fi
    if [ -f "$stock_levels" ]; then
        if [ "$rhythm" = 1 ] && [ "$custom" = 0 ]; then
            /bin/wakeup.sh --lx06-music-stock try-release >/dev/null 2>&1 || :
        else
            /bin/wakeup.sh --lx06-music-stock idle >/dev/null 2>&1 || :
        fi
        [ ! -f "$stock_levels" ] || return 0
        music_trace stock-gain-released
    fi
    if [ "$custom" = 1 ]; then
        if [ "$position" = off ]; then
            rm -f "$ready" "$yield"
            return 0
        fi
        # Yield until the targeted stock effects have been relinquished.
        if [ "$idle_effect$rhythm" != 00 ]; then
            rm -f "$ready"
            if [ "$idle_effect" = 1 ]; then ubus -t 1 call led shut '{"L":5}' >/dev/null || return 0; fi
            if [ "$rhythm" = 1 ]; then ubus -t 1 call led shut '{"L":14}' >/dev/null || return 0; fi
            flags=$(ubus -t 1 call led status 2>/dev/null | jsonfilter -e '@.info') || return 0
            case "$flags" in *'"effect"'*) ;; *) return 0;; esac
            labels=$(get "$flags" '@.effect[*].type' 2>/dev/null || :)
            [ -z "$labels" ] || return 0
        fi
        : >"$ready"
        rm -f "$yield"
        return 0
    fi
    # The stock player can lose effect 14 during a wake or a track switch.
    # Restore it only with confirmed playback and with the dialogue lease free.
    if [ "$position" != off ] && [ "$rhythm" = 0 ]; then
        ubus -t 1 call led show '{"L":14}' >/dev/null 2>&1 || return 0
    fi
    if [ "$position" = off ]; then
        if [ "$rhythm" = 1 ] && [ -f "$state_dir/ring-present" ]; then
            ubus -t 1 call led shut '{"L":14}' >/dev/null 2>&1 || return 0
        fi
        rm -f "$state_dir/ring-present"
    else
        : >"$state_dir/ring-present"
    fi
)

music_follow_player() {
    local info failures=0
    while [ -f "$state_dir/last-batch" ]; do
        sleep 0.5
        if ! info=$(status) || ! player_fields "$info"; then
            failures=$((failures + 1))
            [ "$failures" -lt 20 ] || return 1
            continue
        fi
        failures=0
        case "$play_status:$play_type" in
            1:3) music_stock_light "$play_position" || :;;
            0:*|2:3|3:*) music_stock_light off || :; return 0;;
        esac
    done
}


# Check if $1 is a known singer/band (local TSV cache col 1 + fast built-in list). Zero network calls!
music_known_artist() {
    local name="${1:-}"
    [ -n "$name" ] && [ "$name" != - ] || return 1
    case "$name" in
        周杰伦|林俊杰|陈奕迅|邓紫棋|周深|薛之谦|毛不易|王菲|张学友|刘德华|郭富城|黎明|谭咏麟|张国荣|梅艳芳|\
        李宗盛|罗大佑|周华健|任贤齐|齐秦|张信哲|李健|朴树|许巍|赵雷|陈粒|汪峰|伍佰|刀郎|许嵩|汪苏泷|徐良|\
        张杰|张靓颖|田馥甄|张韶涵|蔡依林|孙燕姿|梁静茹|莫文蔚|刘若英|那英|韩红|李荣浩|华晨宇|陶喆|王力宏|\
        潘玮柏|罗志祥|萧敬腾|林宥嘉|杨宗纬|李克勤|古巨基|陈慧娴|容祖儿|谢霆锋|郑中基|黄家驹|Beyond|beyond|\
        陈百强|许冠杰|郑智化|张雨生|赵传|张宇|巫启贤|费玉清|邓丽君|卓依婷|凤凰传奇|降央卓玛|云朵|谭维维|\
        郁可唯|张碧晨|单依纯|袁娅维|周笔畅|李宇春|胡彦斌|胡歌|周传雄|小刚|光良|品冠|曹格|苏打绿|吴青峰|\
        魏如萱|徐佳莹|A-Lin|黄丽玲|戴佩妮|范玮琪|郭静|王心凌|杨丞琳|张悬|陈绮贞|蔡健雅|林忆莲|叶倩文|\
        辛晓琪|万芳|孟庭苇|周慧敏|苏芮|甄妮|彭佳慧|顺子|张惠妹|萧亚轩|李玟|温岚|弦子|金莎|庄心妍|阿悄|\
        本兮|程响|任然|阿悠悠|海来阿木|王琪|大欢|小阿七|半吨兄弟|蓝心羽|陈雪凝|买辣椒也用券|隔壁老樊|颜人中|\
        焦迈奇|柳爽|郭顶|方大同|卢广仲|韦礼安|周兴哲|李圣杰|阿杜|迪克牛仔|动力火车|老狼|郑钧|崔健|窦唯|\
        张楚|何勇|谢天笑|郝云|宋冬野|马頔|尧十三|李志|陈鸿宇|谢春花|花粥|阿肆|回春丹|棱镜|橘子海|康姆士|\
        声音玩具|腰乐队|寸铁|海龟先生|刺猬|达达乐队|麻园诗人|夏日入侵企画|银河快递|队长|黄霄雲|黄霄云|\
        刘宇宁|摩登兄弟|王赫野|姚晓棠|林志炫|齐豫|蔡琴|姜育恒|童安格|王杰|陈淑桦|潘越云|苏慧伦|许茹芸|\
        许美静|江美琪|梁咏琪|郑秀文|杨千嬅|卢巧音|谢安琪|薛凯琪|卫兰|泳儿|侧田|张敬轩|林峯|陈柏宇|周柏豪|\
        洪卓立|麦浚龙|方力申|邓丽欣|吴雨霏|Twins|S.H.E|SHE|五月天|逃跑计划|痛仰|痛仰乐队|新裤子|告五人|\
        二手玫瑰|旅行团|落日飞车|万能青年旅店|草东没有派对|房东的猫|筷子兄弟|水木年华|羽泉|信乐团|飞儿乐团|\
        南拳妈妈|纵贯线|好妹妹|黑豹乐队|唐朝乐队|零点乐队|花儿乐队|大张伟|时代少年团|TFBOYS|王源|王俊凯|\
        易烊千玺|鹿晗|张艺兴|蔡徐坤|于文文|张含韵|尚雯婕|萨顶顶|霍尊|银临|河图|双笙|等什么君|司南|不才|\
        李玉刚|屠洪刚|韩磊|孙楠|刘欢|沙宝亮|满文军|庞龙|郑源|欢子|冷漠|六哲|陈瑞|乌兰图雅|乌兰托娅|格格|\
        玖月奇迹|小虎队|草蜢|陈小春|郑伊健|张远|陆虎|陈楚生|苏醒|王栎鑫|王铮亮|魏晨|胡夏|张栋梁|林宇中|\
        Zyboy忠宇|忠宇|GAI|周延|马思唯|宝石Gem|董宝石|汪东城|范晓萱|阿桑|陈慧琳|黎瑞恩|关淑怡|徐小凤|\
        张明敏|费翔|高胜美|韩宝仪|龙飘飘|李翊君|张清芳|陈明|杨钰莹|毛宁|林依轮|景岗山|零点|黑豹|唐朝|\
        周迅|赵薇|范冰冰|杨幂|肖战|王一博|檀健次|周震南|小鬼|王琳凯|汪小敏|庄达菲|陈粒|房东的猫)
            return 0;;
    esac
    if [ -s "${bili_track_cache:-/data/lx06/online-music/bili-track-ids-v1.tsv}" ]; then
        LX06_ART_CHK="$name" awk -F '\t' '
            NF == 7 && $1 == ENVIRON["LX06_ART_CHK"] { found=1; exit }
            END { exit !found }
        ' "${bili_track_cache:-/data/lx06/online-music/bili-track-ids-v1.tsv}" 2>/dev/null && return 0
    fi
    return 1
}

# Check if "prefix + 的 + suffix" is overwhelmingly a song title containing "的" rather than "歌手的歌名".
music_de_title_like() {
    local pre="$1" suf="$2"
    [ -n "$pre" ] && [ -n "$suf" ] || return 1
    case "$pre" in
        # Locative / temporal / structural endings (e.g. 魔鬼中的天使, 夜空中最亮的星, 夏天的风, 雨后的彩虹)
        *中|*里|*上|*下|*前|*后|*外|*内|*边|*旁|*间|*底|*顶|*处|*时|*候|*年|*月|*天|*夜|*日)
            return 0;;
        # Pronouns / verbs / superlatives / negations / numbers (e.g. 你的答案, 我的歌声里, 最美的期待, 不能说的秘密, 听妈妈的话, 给我一首歌的时间)
        我*|你*|他*|她*|它*|咱*|谁*|什*|这*|那*|最*|不*|没*|别*|会*|能*|要*|想*|爱*|听*|看*|说*|写*|给*|等*|追*|唱*|忘*|留*|走*|来*|去*|飞*|飘*|落*|开*|关*|笑*|哭*|怕*|敢*|懂*|采*|数*|找*|卖*|拔*|一*|两*|三*|四*|五*|六*|七*|八*|九*|十*|百*|千*|万*)
            return 0;;
        # Common family / poetic / adjective / noun prefixes (e.g. 妈妈的话, 隐形的翅膀, 外婆的澎湖湾, 蒲公英的约定, 白色的风车, 月亮代表我的心)
        妈妈|爸爸|父亲|母亲|外婆|外公|爷爷|奶奶|哥哥|姐姐|弟弟|妹妹|宝贝|孩子|小孩|少年|姑娘|女孩|男孩|女人|男人|朋友|恋人|情人|爱人|\
        魔鬼|天使|隐形|月亮|太阳|星星|星空|天空|海洋|大海|海边|春风|秋风|微风|红*|白*|黑*|蓝*|绿*|黄*|紫*|灰*|金*|银*|粉*|\
        简单|温柔|孤独|孤单|寂寞|安静|沉默|熟悉|陌生|幸福|快乐|伤心|难过|痛苦|美丽|漂亮|可爱|亲爱|小小|大大|遥远|平凡|勇敢|自由|永恒|永远|\
        曾经|后来|以后|以前|今天|明天|昨天|今年|去年|青春|岁月|时光|时间|世界|人间|城市|故乡|远方|童话|故事|回忆|往事|梦想|希望|遗憾|错过|约定|承诺|秘密|\
        蜗牛|蝴蝶|玫瑰|蔷薇|蒲公英|向日葵|薰衣草|手写|手心|心动|心碎|失眠|无名|完美|完整|特别|唯一|真正|原来|如果|关于|所有|一切|每个|每次)
            return 0;;
    esac
    # Unknown prefix >= 12 UTF-8 bytes (4+ Chinese chars, e.g. 月亮代表我 / 夜空中最亮 / 父亲写的散文诗) is almost never a singer name
    [ "${#pre}" -ge 12 ] && return 0
    return 1
}

# Classify a "X的Y" phrase into scope=song (confident artist / ambiguous) vs scope=search (song title containing "的").
music_classify_de_phrase() {
    local full="$1" pre suf
    music_de_confident=
    # Handle known artists whose name itself contains "的" (e.g. 房东的猫的云烟成雨)
    case "$full" in
        房东的猫的?*)
            scope=song; artist=房东的猫; music_title=${full#房东的猫的}; selection=$full
            music_de_confident=artist
            return 0;;
    esac
    pre=${full%%的*}
    suf=${full#*的}
    if [ -n "$pre" ] && [ -n "$suf" ]; then
        if music_known_artist "$pre"; then
            scope=song; artist=$pre; music_title=$suf; selection=$full
            music_de_confident=artist
            return 0
        fi
        if music_de_title_like "$pre" "$suf"; then
            scope=search; artist=; music_title=$full; selection=$full
            music_de_confident=title
            return 0
        fi
        scope=song; artist=$pre; music_title=$suf; selection=$full
        music_de_confident=ambiguous
        return 0
    fi
    scope=search; artist=; music_title=$full; selection=$full
    return 0
}

music_scope() {
    local fields title album
    selection=$(printf '%s' "$1" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
    music_album=
    music_title=
    music_de_confident=
    case "$selection" in
        @lx06:*'|'*'|'*)
            fields=${selection#@lx06:}
            artist=${fields%%|*}
            fields=${fields#*|}
            title=${fields%%|*}
            album=${fields#*|}
            case "$album" in *'|'*) return 1;; esac
            [ -n "$artist$title$album" ] || return 1
            music_album=$album
            if [ -n "$title" ] && [ -n "$artist" ]; then
                if [ -z "$album" ]; then
                    music_classify_de_phrase "${artist}的${title}"
                else
                    scope=song; selection="${artist}的$title"; music_title=$title; music_de_confident=artist
                fi
            elif [ -n "$title" ]; then
                if [ -z "$album" ]; then music_scope "$title"; return "$?"; fi
                scope=search; selection=$title; music_title=$title
            elif [ -n "$album" ]; then
                scope=album; selection="专辑$album"
                [ -z "$artist" ] || selection="${artist}的$selection"
            else
                scope=artist; selection="${artist}的歌"
            fi
            request_text="播放$selection"
            return 0;;
    esac
    case "$selection" in
        请帮我*) selection=${selection#请帮我};;
        麻烦帮我*) selection=${selection#麻烦帮我};;
        给宝宝*) selection=${selection#给宝宝};;
        给小朋友*) selection=${selection#给小朋友};;
        给孩子*) selection=${selection#给孩子};;
        帮我*) selection=${selection#帮我};;
        给我*) selection=${selection#给我};;
        请*) selection=${selection#请};;
    esac
    case "$selection" in
        随机播放*) selection=${selection#随机播放};;
        随机放*) selection=${selection#随机放};;
        随便播放点*) selection=${selection#随便播放点};;
        随便播放*) selection=${selection#随便播放};;
        随便放点*) selection=${selection#随便放点};;
        随便放首*) selection=${selection#随便放首};;
        随便放*) selection=${selection#随便放};;
        播放歌曲*) selection=${selection#播放歌曲};;
        播放一首*) selection=${selection#播放一首};;
        播放点*) selection=${selection#播放点};;
        播放*) selection=${selection#播放};;
        放一首*) selection=${selection#放一首};;
        放首*) selection=${selection#放首};;
        放点*) selection=${selection#放点};;
        放些*) selection=${selection#放些};;
        我要听*) selection=${selection#我要听};;
        我想听*) selection=${selection#我想听};;
        开点*) selection=${selection#开点};;
        来一首*) selection=${selection#来一首};;
        来首*) selection=${selection#来首};;
        来点*) selection=${selection#来点};;
        来些*) selection=${selection#来些};;
        听*) selection=${selection#听};;
    esac
    selection=$(printf '%s' "$selection" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
    artist=
    # Preserve real artist requests like '周杰伦的热门歌曲' / '房东的猫的歌' before generic category matching
    case "$selection" in
        *的歌|*的歌曲|*的热门歌曲|*的代表作)
            local maybe_art=
            case "$selection" in
                *的热门歌曲) maybe_art=${selection%的热门歌曲};;
                *的代表作) maybe_art=${selection%的代表作};;
                *的歌曲) maybe_art=${selection%的歌曲};;
                *的歌) maybe_art=${selection%的歌};;
            esac
            case "$maybe_art" in
                ''|*听|最火|很火|爆火|火|热门|流行|好听|最好听|最新|最近|今年|经典|怀旧|以前|伤感|欢快|开心|快乐|轻松|安静|舒缓|放松|治愈|励志|甜蜜|浪漫|温柔|运动|健身|跑步|开车|车载|睡觉|睡前|助眠|学习|工作|读书|跳舞|广场舞|抖音|网红|网络|华语|中文|国语|粤语|港乐|英文|英语|欧美|日文|日语|韩文|韩语|古风|国风|民谣|摇滚|说唱|爵士|儿童|儿歌|适合*|最近*|今年*|现在*|当下*|大家*|年轻人*|女生*|男生*)
                    ;;
                *)
                    scope=artist; artist=$maybe_art; request_text="播放${artist}的歌"
                    return 0;;
            esac;;
    esac
    case "$selection" in
        ''|歌|首歌|一首歌|歌曲|音乐|首音乐|一首音乐|免费音乐|听歌|听音乐|听首歌|听一首歌|播放音乐|播放歌曲|播放一首歌|播放一首音乐|播放点音乐|放音乐|放首歌|放一首歌|放首音乐|放一首音乐|放点音乐|放点歌|来首歌|来一首歌|来首音乐|来一首音乐|来点音乐|来点歌|播音乐|播首歌|播一首歌|点首歌|随机放歌|随机播放音乐|随机播放歌曲|随机歌曲|随机听歌|随便播放|随便播放音乐|随便听听|随便听|随便放首歌|随便放歌|随便放音乐|推荐歌曲|推荐几首歌)
            scope=random; request_text='随机讲故事';;
        *热门歌曲*|*热门音乐*|*热歌*|*最火*|*爆火*|*很火*|*火的歌*|*神曲*|*网红歌*|*网络歌曲*|*新歌*|*最新歌曲*|*排行榜*|*热榜*|*飙升榜*|*榜单*|*KTV*|*ktv*|*好听的歌*|*好听歌曲*|*来点好听*|*抖音热曲*|*抖音热门*|*抖音的歌*)
            selection=热门歌曲; scope=theme; request_text='播放热门歌曲';;
        *儿歌*|*儿童歌曲*|*儿童音乐*|*童谣*|*摇篮曲*|*胎教*|*宝宝巴士*|*贝瓦*)
            selection=儿歌; scope=theme; request_text='播放儿歌';;
        *流行歌曲*|*流行音乐*|*流行歌*|*华语流行*|*流行金曲*|流行|*华语歌曲*|*华语金曲*|*中文歌*|*国语歌*)
            selection=流行歌曲; scope=theme; request_text='播放流行歌曲';;
        *粤语*|*广东歌*|*港乐*|香港老歌)
            selection=粤语歌曲; scope=theme; request_text='播放粤语歌曲';;
        影视歌曲|影视金曲|影视音乐|影视原声|电影歌曲|电视剧歌曲|电影主题曲|电视剧主题曲|影视主题曲|影视插曲|国漫歌曲|OST|ost)
            selection=影视歌曲; scope=theme; request_text='播放影视歌曲';;
        *经典老歌*|*老歌*|*怀旧*|*年代金曲*|经典金曲|*60后*|*70后*|*80后*|*90后*|*八零后*|*九零后*)
            selection=经典老歌; scope=theme; request_text='播放经典老歌';;
        *摇滚*|*乐队歌曲*|重金属|朋克)
            selection=摇滚乐; scope=theme; request_text='播放摇滚乐';;
        *轻音乐*|*纯音乐*|*钢琴曲*|*古筝曲*|*小提琴曲*|*助眠*|*睡眠*|*睡前*|*睡觉*|*催眠*|*冥想*|*放松*|*舒缓*|*安静的歌*|*白噪音*|*班得瑞*|*久石让*)
            selection=轻音乐; scope=theme; request_text='播放轻音乐';;
        *民谣*|*音谣*)
            selection=民谣; scope=theme; request_text='播放民谣';;
        *古风*|*国风*|*中国风*|*戏腔*)
            selection=古风歌曲; scope=theme; request_text='播放古风歌曲';;
        *英文*|*英语歌*|*欧美流行*|*欧美歌曲*|*欧美金曲*|*外文歌*)
            selection=英文歌曲; scope=theme; request_text='播放英文歌曲';;
        *日文*|*日语*|*日本歌*|*韩文*|*韩语*|*韩国歌*|*日韩*|*二次元*|*动漫歌*|*动漫音乐*|*ACG*|*acg*|*KPOP*|*kpop*)
            selection=日韩歌曲; scope=theme; request_text='播放日韩歌曲';;
        *说唱*|*嘻哈*|*饶舌*|*rap*|*RAP*|*hiphop*)
            selection=说唱; scope=theme; request_text='播放说唱';;
        *车载*|*开车*|*自驾*|*兜风*|*公路音乐*)
            selection=车载音乐; scope=theme; request_text='播放车载音乐';;
        *运动*|*健身*|*跑步*|*撸铁*|*燃脂*|*高燃*|*热血*|*提神*)
            selection=运动健身; scope=theme; request_text='播放运动健身歌曲';;
        *嗨歌*|*DJ*|*dj*|*舞曲*|*蹦迪*|*电音*|*电子音乐*|*动感音乐*)
            selection=DJ舞曲; scope=theme; request_text='播放DJ舞曲';;
        *爵士*|*蓝调*|*布鲁斯*|*咖啡厅*|*R\&B*)
            selection=爵士乐; scope=theme; request_text='播放爵士乐';;
        *伤感*|*张感情歌*|情歌|*情歌大全|*经典情歌|*流行情歌|*苦情歌|*抒情歌|*抒情*|*苦情*|*失恋歌*|*失恋音乐*|*难过的歌*|emo|EMO|*emo歌*|*EMO歌*)
            selection=伤感情歌; scope=theme; request_text='播放伤感情歌';;
        治愈|励志|*治愈歌*|*治愈音乐*|*治愈系*|*励志歌*|*励志音乐*|*正能量歌*|*正能量音乐*|*温暖的歌*)
            selection=治愈励志; scope=theme; request_text='播放治愈励志';;
        欢快|轻松|*欢快歌*|*欢快音乐*|*欢快的歌*|*开心歌*|*开心的歌*|*开心音乐*|*快乐歌*|*快乐的歌*|*快乐音乐*|*轻松歌*|*轻松音乐*|*甜歌*|*甜蜜歌*|*甜蜜的歌*|*浪漫歌*|*浪漫音乐*|*告白歌*|*告白的歌*|*恋爱歌*|*恋爱的歌*|*夏日歌*|*夏日音乐*|*下午茶*|*学习音乐*|*学习歌*|*读书音乐*|*工作音乐*|*专注音乐*|*背景音乐*|BGM|bgm)
            selection=欢快轻松; scope=theme; request_text='播放欢快轻松歌曲';;
        *广场舞*|*草原歌*|*跳舞的歌*)
            selection=广场舞; scope=theme; request_text='播放广场舞';;
        *红歌*|*民歌*|*民族歌曲*|*军歌*|*爱国歌曲*)
            selection=红歌民歌; scope=theme; request_text='播放红歌民歌';;
        *闽南语*|*闽南歌*|*台语*)
            selection=闽南语; scope=theme; request_text='播放闽南语歌曲';;
        *戏曲*|*京剧*|*黄梅戏*|*越剧*|*豫剧*|*评剧*|*秦腔*|*昆曲*|*粤剧*)
            selection=戏曲; scope=theme; request_text='播放戏曲';;
        *专辑*)
            scope=album; request_text="播放$selection";;
        *主题曲|*插曲)
            scope=theme; request_text="播放$selection";;
        *的热门歌曲)
            scope=artist; artist=${selection%的热门歌曲}; request_text="播放${artist}的歌";;
        *的代表作)
            scope=artist; artist=${selection%的代表作}; request_text="播放${artist}的歌";;
        *的歌曲)
            scope=artist; artist=${selection%的歌曲}; request_text="播放${artist}的歌";;
        *的歌)
            scope=artist; artist=${selection%的歌}; request_text="播放${artist}的歌";;
        *的?*)
            music_classify_de_phrase "$selection"; request_text="播放$selection";;
        *)
            scope=search; request_text="播放$selection";;
    esac
    [ "$scope" != song ] || [ -n "$artist" ]
}

title_matches() {
    [ "$(printf %s "$1" | tr '[:upper:]' '[:lower:]')" = "$(printf %s "$2" | tr '[:upper:]' '[:lower:]')" ]
}

catalog_line() {
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" \
        "$(printf %s "$4" | tr -d '\r\n\t')" "$(printf %s "$5" | tr -d '\r\n\t')" "${7:-full}" "${6:-}"
}

portable_music_runtime=/data/lx06/music-provider-runtime
bundled_music_sha=ad02f9cfd6acb516a873d01b29aad622942580c06479966bc67ae99ebbf4bbc7
bili_track_cache_dir=/data/lx06/online-music
bili_track_cache=/data/lx06/online-music/story-track-ids-v1.tsv
dy_url_store=/data/lx06/online-music/dy-aac-urls.tsv
legacy_douyin_track_cache=/data/lx06/online-music/.story-no-legacy
douyin_account=/data/lx06/music-accounts/douyin
douyin_ua='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
case "${installed_script##*/}" in
    ''|.*|*[!a-zA-Z0-9_.-]*) bundle_cache=;;
    *) bundle_cache=/tmp/lx06-music-bundle;;
esac

# Legacy installs may still have a complete release on DATA.
installed_music_release() (
    local base="$portable_music_runtime/releases" selected dir item
    for dir in "$portable_music_runtime" "$base"; do
        [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
        case "$(LC_ALL=C ls -ld "$dir")" in drwx------\ *) ;; *) return 1;; esac
    done
    [ -f "$base/current" ] && [ ! -L "$base/current" ] && [ -O "$base/current" ] || return 1
    IFS= read -r selected < "$base/current" || return 1
    case "$selected" in ''|.*|*[!a-zA-Z0-9_.-]*) return 1;; esac
    dir="$base/$selected"
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    case "$(LC_ALL=C ls -ld "$dir")" in drwx------\ *) ;; *) return 1;; esac
    for item in bilibili-catalog bilibili-pcm music-ring login.sh qr-png; do
        [ -f "$dir/$item" ] && [ ! -L "$dir/$item" ] && [ -O "$dir/$item" ] &&
            [ -x "$dir/$item" ] || return 1
    done
    printf '%s\n' "$dir"
)

bundled_music_release() (
    [ -n "$bundle_cache" ] && [ -d "$bundle_cache" ] && [ ! -L "$bundle_cache" ] &&
        [ -O "$bundle_cache" ] || return 1
    local dir="$bundle_cache/$bundled_music_sha" item
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    for item in bilibili-catalog login.sh qr-png douyin-helper music-pcm chrome-fetch; do
        [ -f "$dir/$item" ] && [ ! -L "$dir/$item" ] && [ -O "$dir/$item" ] &&
            [ -x "$dir/$item" ] || return 1
    done
    printf '%s\n' "$dir"
)

lock_music_bundle() {
    [ -d "$bundle_cache" ] && [ ! -L "$bundle_cache" ] && [ -O "$bundle_cache" ] || return 1
    [ ! -e "$bundle_cache/lock" ] || { [ -f "$bundle_cache/lock" ] && [ -O "$bundle_cache/lock" ]; } || return 1
    [ ! -L "$bundle_cache/lock" ] || return 1
    exec 8>"$bundle_cache/lock"
    flock -x 8
}

clear_music_bundle_stage() {
    [ ! -e "$1" ] && [ ! -L "$1" ] && return 0
    [ -d "$1" ] && [ ! -L "$1" ] && [ -O "$1" ] &&
        rm -f "$1/payload.gz" "$1/bilibili-catalog" "$1/login.sh" "$1/qr-png" "$1/bili-track-ids.tsv" "$1/douyin-helper" "$1/music-pcm" "$1/chrome-fetch" && rmdir "$1"
}

prune_music_bundle_dir() {
    local root="$1" keep="${2:-}" version digest
    [ -d "$root" ] && [ ! -L "$root" ] && [ -O "$root" ] || return 0
    for version in "$root"/*; do
        [ -e "$version" ] || continue
        [ "$version" != "$root/lock" ] || continue
        digest=${version##*/}
        [ "$digest" != "$keep" ] || continue
        [ "${#digest}" -eq 64 ] || continue
        case "$digest" in *[!a-f0-9]*) continue;; esac
        if [ -d "$version" ] && [ ! -L "$version" ] && [ -O "$version" ]; then
            clear_music_bundle_stage "$version/stage" 2>/dev/null || :
            rm -f "$version/bilibili-catalog" "$version/login.sh" "$version/qr-png" \
                "$version/bili-track-ids.tsv" "$version/douyin-helper" "$version/music-pcm" "$version/chrome-fetch" 2>/dev/null || :
            rmdir "$version" 2>/dev/null || :
        fi
    done
    if [ -z "$keep" ]; then
        rm -f "$root/lock" 2>/dev/null || :
        rmdir "$root" 2>/dev/null || :
    fi
}

prune_music_runtime_tmp() {
    local legacy f pid
    prune_music_bundle_dir "$bundle_cache" "$bundled_music_sha"
    for legacy in /tmp/lx06-music-bundle-online_music_mcp.sh /tmp/lx06-music-bundle-kids_story_mcp.sh; do
        [ "$legacy" != "$bundle_cache" ] && [ -d "$legacy" ] && prune_music_bundle_dir "$legacy" ''
    done
    if [ -d "$state_dir" ] && [ ! -L "$state_dir" ] && [ -O "$state_dir" ]; then
        for f in "$state_dir"/ring-ready.* "$state_dir"/ring-yield.*; do
            [ -e "$f" ] || continue
            pid=${f##*.}
            case "$pid" in ''|*[!0-9]*) continue;; esac
            kill -0 "$pid" 2>/dev/null || rm -f "$f" 2>/dev/null || :
        done
        find "$state_dir" -maxdepth 1 -name 'dy-aac-*' -type f -mtime +0 -delete 2>/dev/null || :
    fi
}

# Pre-create cache directory, lock file, and seeded TSV track cache on install/load/play
# so runtime cache lookups and inserts never fail on missing directories or permissions.
ensure_bili_track_cache() (
    local seed="${1:-}" tmp
    umask 077
    mkdir -p "$bili_track_cache_dir" /data/lx06/music-accounts 2>/dev/null || return 1
    [ -d "$bili_track_cache_dir" ] && [ ! -L "$bili_track_cache_dir" ] && [ -O "$bili_track_cache_dir" ] || return 1
    chmod 700 "$bili_track_cache_dir" /data/lx06/music-accounts 2>/dev/null || :
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 1
    chmod 600 "$bili_track_cache_dir/.cache.lock" 2>/dev/null || :
    flock -x 6 || return 1
    if [ ! -s "$bili_track_cache" ]; then
        if false && [ -n "$seed" ] && [ -s "$seed" ]; then
            tmp=$(mktemp "$bili_track_cache_dir/.bili-seed.XXXXXX") || return 1
            if cp "$seed" "$tmp" && chmod 600 "$tmp" && mv -f "$tmp" "$bili_track_cache"; then
                :
            else
                rm -f "$tmp"
                return 1
            fi
        else
            : >"$bili_track_cache" || return 1
            chmod 600 "$bili_track_cache" 2>/dev/null || :
        fi
    else
        chmod 600 "$bili_track_cache" 2>/dev/null || :
    fi
    if [ -s "$legacy_douyin_track_cache" ] && [ ! -L "$legacy_douyin_track_cache" ] && [ -f "$bili_track_cache" ]; then
        local mtmp
        if mtmp=$(mktemp "$bili_track_cache_dir/.merge-dy.XXXXXX"); then
            awk -F '\t' 'NR==FNR { seen[$4 "|" $5]=1; print; next }
                NF==7 && ($3=="studio" || $3 ~ /^cat:/) && $4=="douyin-aac" && $5 ~ /^[0-9]+$/ && ($6+0)>=45000 && !seen[$4 "|" $5]++ {
                    if ($3=="studio" && $2 ~ /(盘点|天花板|哪一首|推荐一部|十首|串烧|合集|解说|创作的原声)/) next
                    if ($3 ~ /^cat:/ && $2 ~ /(盘点|天花板|哪一首|推荐一部|十首|解说|创作的原声)/) next
                    if (index($2, "\357\277\275") > 0 || length($2) > 48) next
                    print
                }' "$bili_track_cache" "$legacy_douyin_track_cache" >"$mtmp" &&
                chmod 600 "$mtmp" && mv -f "$mtmp" "$bili_track_cache" && rm -f "$legacy_douyin_track_cache" || rm -f "$mtmp"
        fi
    elif [ -e "$legacy_douyin_track_cache" ]; then
        rm -f "$legacy_douyin_track_cache" 2>/dev/null || :
    fi
    [ -f "$bili_track_cache" ] && [ ! -L "$bili_track_cache" ] && [ -w "$bili_track_cache" ]
)

prepare_music_bundle() (
    [ -n "$bundled_music_sha" ] || { ensure_bili_track_cache '' || :; return 0; }
    [ -n "$bundle_cache" ] || return 1
    dir="$bundle_cache/$bundled_music_sha"
    if bundled_music_release >/dev/null; then
        ensure_bili_track_cache "$dir/bili-track-ids.tsv" || return 1
        if [ -d /tmp/lx06-music-bundle-online_music_mcp.sh ] || [ -d /tmp/lx06-music-bundle-kids_story_mcp.sh ]; then
            prune_music_runtime_tmp
        fi
        return 0
    fi
    stage="$dir/stage"
    umask 077
    mkdir "$bundle_cache" 2>/dev/null || :
    lock_music_bundle || return 1
    if bundled_music_release >/dev/null; then
        ensure_bili_track_cache "$dir/bili-track-ids.tsv" || return 1
        return 0
    fi
    mkdir "$dir" 2>/dev/null || :
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    clear_music_bundle_stage "$stage" || return 1
    mkdir "$stage" 2>/dev/null || :
    [ -d "$stage" ] && [ ! -L "$stage" ] && [ -O "$stage" ] || return 1
    trap 'clear_music_bundle_stage "$stage" || :' EXIT
    # BusyBox awk cannot print a NUL byte. Emit octal escapes for shell printf.
    LC_ALL=C awk 'BEGIN { alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/" }
        $0=="# LX06-MUSIC-PAYLOAD-BEGIN" { payload=1; next }
        $0=="# LX06-MUSIC-PAYLOAD-END" { exit }
        payload && /^# data / {
            row=substr($0,8)
            if (length(row)>76 || length(row)%4) exit 1
            for (i=1; i<=length(row); i+=4) {
                a=index(alphabet,substr(row,i,1))-1; b=index(alphabet,substr(row,i+1,1))-1
                c=index(alphabet,substr(row,i+2,1))-1; d=index(alphabet,substr(row,i+3,1))-1
                if (a<0 || b<0) exit 1
                printf "\\0%03o", a*4+int(b/16)
                if (c<0) break
                printf "\\0%03o", (b%16)*16+int(c/4)
                if (d<0) break
                printf "\\0%03o", (c%4)*64+d
            }
            print ""
        }
    ' "$installed_script" |
        while IFS= read -r escaped; do printf '%b' "$escaped" || exit 1; done >"$stage/payload.gz" || return 1
    digest=$(sha256sum "$stage/payload.gz") || return 1
    [ "${digest%% *}" = "$bundled_music_sha" ] || return 1
    tar -xzf "$stage/payload.gz" -C "$stage" || return 1
    for item in bilibili-catalog login.sh qr-png douyin-helper music-pcm chrome-fetch; do
        [ -f "$stage/$item" ] && [ ! -L "$stage/$item" ] && [ -O "$stage/$item" ] &&
            chmod 700 "$stage/$item" && mv -f "$stage/$item" "$dir/$item" || return 1
    done
    if [ -f "$stage/bili-track-ids.tsv" ] && [ ! -L "$stage/bili-track-ids.tsv" ] && [ -O "$stage/bili-track-ids.tsv" ]; then
        chmod 600 "$stage/bili-track-ids.tsv" && mv -f "$stage/bili-track-ids.tsv" "$dir/bili-track-ids.tsv" || return 1
    fi
    ensure_bili_track_cache "$dir/bili-track-ids.tsv" || return 1
    prune_music_runtime_tmp
    bundled_music_release >/dev/null
)

uninstall_music_bundle() (
    [ -n "$bundled_music_sha" ] && [ -n "$bundle_cache" ] || return 0
    if [ -d "$state_dir" ] && [ ! -L "$state_dir" ] && [ -O "$state_dir" ] &&
       { [ -e "$state_dir/public-slot" ] || [ -e "$state_dir/pending-slot" ] ||
         [ -d "$state_dir/public-a.pcm" ] || [ -d "$state_dir/public-b.pcm" ] ||
         [ -e "$state_dir/play-request" ] || [ -e "$state_dir/memory-retry" ]; }; then
        stopped=$(sh "$installed_script" --music-mcp stop '') || return 1
        [ "$(get "$stopped" '@.code')" = 0 ] || return 1
    fi
    for other in /data/lx06/apps/*.sh; do
        [ -f "$other" ] && [ "$other" != "$installed_script" ] || continue
        if grep -q "^bundled_music_sha=$bundled_music_sha\$" "$other" 2>/dev/null; then
            return 0
        fi
    done
    [ ! -e "$bundle_cache" ] && [ ! -L "$bundle_cache" ] && return 0
    lock_music_bundle || return 1
    for version in "$bundle_cache"/*; do
        [ "$version" != "$bundle_cache/lock" ] || continue
        digest=${version##*/}
        [ "${#digest}" -eq 64 ] || return 1
        case "$digest" in *[!a-f0-9]*) return 1;; esac
        [ -d "$version" ] && [ ! -L "$version" ] && [ -O "$version" ] &&
            clear_music_bundle_stage "$version/stage" &&
            rm -f "$version/bilibili-catalog" "$version/login.sh" "$version/qr-png" "$version/bili-track-ids.tsv" "$version/douyin-helper" "$version/music-pcm" "$version/chrome-fetch" &&
            rmdir "$version" || return 1
    done
    rm -f "$bundle_cache/lock" && rmdir "$bundle_cache"
)

music_provider_release() {
    if [ -n "$bundled_music_sha" ]; then
        bundled_music_release
    else
        installed_music_release
    fi
}

bili_parser() (
    local helper release
    if release=$(music_provider_release); then
        exec "$release/bilibili-catalog" "$@"
    fi
    [ -z "$bundled_music_sha" ] || exit 1
    for helper in "$portable_music_runtime/bilibili-catalog" /usr/lib/lx06/bilibili-catalog; do
        [ -x "$helper" ] && [ -f "$helper" ] && [ ! -L "$helper" ] && [ -O "$helper" ] || continue
        exec "$helper" "$@"
    done
    exit 1
)


douyin_helper() (
    local release
    if release=$(music_provider_release) && [ -x "$release/douyin-helper" ]; then
        exec "$release/douyin-helper" "$@"
    fi
    return 1
)

chrome_fetch() (
    local release
    if [ -x /usr/lib/lx06/chrome-fetch ] && [ -f /usr/lib/lx06/chrome-fetch ] && [ ! -L /usr/lib/lx06/chrome-fetch ] && [ -O /usr/lib/lx06/chrome-fetch ]; then
        exec /usr/lib/lx06/chrome-fetch "$@"
    fi
    if release=$(music_provider_release) && [ -x "$release/chrome-fetch" ]; then
        exec "$release/chrome-fetch" "$@"
    fi
    return 1
)

music_source_priority_mode() {
    local saved mode
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    mode=$(get "$saved" '@.values.story_source_priority') || mode=
    case "$mode" in
        bili_first|douyin_first|bili_only|douyin_only) printf '%s\n' "$mode";;
        *) printf '%s\n' douyin_first;;
    esac
}

music_end_dialog_flag() {
    local key="$1" saved val
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    val=$(get "$saved" "@.values.$key" 2>/dev/null) || val=
    case "$val" in
        false|0) printf '0\n';;
        *) printf '1\n';;
    esac
}

douyin_account_ready() {
    local cookie
    [ -s "$douyin_account" ] && [ ! -L "$douyin_account" ] && [ -O "$douyin_account" ] || return 1
    IFS= read -r cookie <"$douyin_account" 2>/dev/null || return 1
    case "$cookie" in
        *sessionid=*|*sessionid_ss=*|*sid_guard=*) return 0;;
        *) return 1;;
    esac
}

# Music and stories use the same account and rate limit. FD 5 is local
# to each search/save/logout subshell and is released on exit.
douyin_request_lock() {
    local lock="$state_dir/douyin-request.lock"
    mkdir -m 700 -p "$state_dir" 2>/dev/null || return 1
    [ -d "$state_dir" ] && [ -O "$state_dir" ] && [ ! -L "$state_dir" ] || return 1
    [ ! -L "$lock" ] && { [ ! -e "$lock" ] || { [ -f "$lock" ] && [ -O "$lock" ]; }; } || return 1
    exec 5>>"$lock"
    if [ "$1" = update ]; then flock -x 5; else flock -n -x 5; fi
}

douyin_in_cooldown() {
    local until now
    [ -s "$state_dir/douyin-cooldown" ] && [ ! -L "$state_dir/douyin-cooldown" ] || return 1
    IFS= read -r until <"$state_dir/douyin-cooldown" 2>/dev/null || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(date +%s 2>/dev/null || printf 0)
    [ "$now" -gt 0 ] && [ "$now" -lt "$until" ]
}


bili_in_cooldown() {
    local until now
    [ -s "$state_dir/bili-cooldown" ] && [ ! -L "$state_dir/bili-cooldown" ] || return 1
    IFS= read -r until <"$state_dir/bili-cooldown" 2>/dev/null || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(date +%s 2>/dev/null || printf 0)
    [ "$now" -gt 0 ] && [ "$now" -lt "$until" ]
}

# Gentle per-platform search pacing (0ms on first pick; spaces consecutive requests to avoid WAF burst triggers).
music_search_pace() {
    local site="$1" min_ms="$2" pf="$state_dir/last-search-$1" prev now diff wait_ms
    mkdir -m 700 -p "$state_dir" 2>/dev/null || :
    now=$(uptime_millis 2>/dev/null) || return 0
    if [ -r "$pf" ] && [ ! -L "$pf" ]; then
        IFS= read -r prev <"$pf" 2>/dev/null || prev=0
        case "$prev" in ''|*[!0-9]*) prev=0;; esac
        diff=$((now - prev))
        if [ "$diff" -ge 0 ] && [ "$diff" -lt "$min_ms" ]; then
            wait_ms=$((min_ms - diff))
            if [ "$wait_ms" -ge 1000 ]; then
                sleep "$((wait_ms / 1000)).$(( (wait_ms % 1000) / 100 ))" 2>/dev/null || sleep 1
            elif [ "$wait_ms" -ge 100 ]; then
                sleep "0.$((wait_ms / 100))" 2>/dev/null || :
            fi
            now=$(uptime_millis 2>/dev/null) || now=$((now + wait_ms))
        fi
    fi
    printf '%s\n' "$now" >"$pf" 2>/dev/null || :
}

bili_auth_expired() {
    [ -f "$state_dir/bili-expired" ] && [ ! -L "$state_dir/bili-expired" ] || return 1
    if [ -f "$bili_account" ] && [ "$bili_account" -nt "$state_dir/bili-expired" ]; then
        rm -f "$state_dir/bili-expired" 2>/dev/null || :
        return 1
    fi
    return 0
}

douyin_auth_expired() {
    [ -f "$state_dir/douyin-expired" ] && [ ! -L "$state_dir/douyin-expired" ] || return 1
    if [ -f "$douyin_account" ] && [ "$douyin_account" -nt "$state_dir/douyin-expired" ]; then
        rm -f "$state_dir/douyin-expired" 2>/dev/null || :
        return 1
    fi
    return 0
}

music_auth_check_prompt() {
    local mode
    mode=$(music_source_priority_mode)
    if [ "${scope:-}" = video ]; then mode="${artist}_only"; fi
    case "$mode" in
        bili_only|douyin_only) ;;
        *)
            if bili_account_ready && ! bili_auth_expired && ! bili_in_cooldown; then return 1; fi
            if douyin_account_ready && ! douyin_auth_expired && ! douyin_in_cooldown; then return 1; fi;;
    esac
    case "$mode" in
        douyin_only|douyin_first)
            if douyin_auth_expired; then
                printf '%s\n' '请到管理页面重新登录抖音账号。'
            elif ! douyin_account_ready; then
                printf '%s\n' '请到管理页面登录抖音账号。'
            elif douyin_in_cooldown; then
                printf '%s\n' '抖音暂时限制了访问，请稍后重试。'
            else return 1; fi;;
        *)
            if bili_auth_expired; then
                printf '%s\n' '请到管理页面重新登录哔哩哔哩账号。'
            elif ! bili_account_ready; then
                printf '%s\n' '请到管理页面登录哔哩哔哩账号。'
            elif bili_in_cooldown; then
                printf '%s\n' '哔哩哔哩暂时限制了访问，请稍后重试。'
            else return 1; fi;;
    esac
}

music_auth_error() {
    # Only fixed prompts from music_auth_check_prompt are passed here.
    music_log "[警告] $1"
    if [ "$music_entry" = official ]; then official_speak_prompt "$1"; fi
    printf '{"code":1,"message":"%s","speech":"%s","speech_message":"%s"}\n' "$1" "$1" "$1"
    exit 0
}

official_speak_prompt() {
    local msg="$1"
    [ -n "$msg" ] || return 0
    /bin/wakeup.sh --lx06-music-stock release >/dev/null 2>&1 || :
    (
        . /usr/share/libubox/jshn.sh
        json_init
        json_add_string text "$msg"
        json_add_int play 1
        json_add_int save 0
        ubus -t 3 call mibrain text_to_speech "$(json_dump)" >/dev/null 2>&1
    ) || :
}

music_account_ready() {
    ! music_auth_check_prompt >/dev/null
}

douyin_cdn_url() {
    local rest host
    case "$1" in
        https://*) rest=${1#https://};;
        *) return 1;;
    esac
    case "$1" in *[[:cntrl:]\"\'\ \\]*) return 1;; esac
    host=${rest%%/*}
    [ -n "$host" ] && [ "$host" != "$rest" ] || return 1
    case "$host" in
        *.douyinvod.com|*.douyinstatic.com|*.bytecdn.cn|*.snssdk.com|*.zjcdn.com|*.bytegecko.com|*.pstatp.com|*.amemv.com) return 0;;
        *) return 1;;
    esac
}

# Called only as the final pipeline stage. Use its existing child and exec
# the verified parser directly for a single view, without another ash copy.
story_parse_page() {
    if [ "$1" = story-cat ] || [ -z "${page_tail:-}" ]; then
        export DOUYIN_ALT_TITLES="$douyin_alt_titles"
        exec "$dy_parser" parse-search "$1" "$2" "$3" "$state_dir"
    fi
    local mode="$1" title="$2" singer="$3" dir reader rc=0
    if [ -z "${page_tail:-}" ] || ! dir=$(mktemp -d "$state_dir/page.XXXXXXXX"); then
        DOUYIN_ALT_TITLES="$douyin_alt_titles" douyin_helper parse-search "$mode" "$title" "$singer" "$state_dir"
        return $?
    fi
    trap 'rm -f "$dir/pipe"; rmdir "$dir" 2>/dev/null || :' EXIT
    if ! mkfifo "$dir/pipe"; then
        rmdir "$dir" 2>/dev/null || :
        DOUYIN_ALT_TITLES="$douyin_alt_titles" douyin_helper parse-search "$mode" "$title" "$singer" "$state_dir"
        return $?
    fi
    # The provider response can exceed the file limit. Stream it to both views.
    ( DOUYIN_ALT_TITLES= douyin_helper parse-search story-cat 儿童故事 - "$dir" || : ) <"$dir/pipe" >"$page_tail" 2>/dev/null &
    reader=$!
    tee "$dir/pipe" | DOUYIN_ALT_TITLES="$douyin_alt_titles" douyin_helper parse-search "$mode" "$title" "$singer" "$state_dir" || rc=$?
    wait "$reader" || :
    local file
    for file in "$dir"/dy-aac-*; do
        [ -f "$file" ] || continue
        if [ "$rc" = 0 ]; then mv -f "$file" "$state_dir/" || :; else rm -f "$file"; fi
    done
    rm -f "$dir/pipe"
    rmdir "$dir" 2>/dev/null || :
    trap - EXIT
    return "$rc"
}

# All callers capture the result in $(...). That child owns fd 5.
# Cache parsed rows only. Fixed hash slots bound TMP usage even under churn.
# A request/receipt may issue at most two catalog lookups across both sites.
media_catalog() (
    local fn="$1" group="$2" ttl=600 key slot file now then saved status rows rc=0 tmp
    local token="${public_request:-${refill_receipt:-}}" tries=0 last count=0 limit=2 firstid=
    shift
    case "$group:${2:-}" in
        video:*新闻*|video:*最新*|video:*热点*) ttl=120;;
        video:*) ttl=600;;
        story*:*|page-story*:*) ttl=604800;;
        *:*) case "${scope:-}" in
            theme) ttl=43200; [ "${selection:-}" != 热门歌曲 ] || ttl=7200;;
            artist|album) ttl=86400;;
            *) ttl=86400;;
        esac;;
    esac
    umask 077
    key=$(printf '%s\0' "$fn" "$@" "${bili_alt_titles:-}" "${dy_alt_titles:-}" "${douyin_alt_titles:-}" | sha256sum) || return 1
    key=${key%% *}
    slot=${key%"${key#?}"}
    file="$state_dir/catalog-$slot"
    [ ! -L "$file.lock" ] || return 1
    exec 8>"$file.lock"
    until flock -n 8; do
        tries=$((tries+1)); [ "$tries" -lt 120 ] && public_network_allowed || return 5
        sleep 0.1
    done
    now=$(uptime_seconds) || return 1
    if [ -f "$file" ] && [ ! -L "$file" ] &&
       read -r saved then status <"$file" && [ "$saved" = "$key" ]; then
        [ "$status" != miss ] || ttl=300
        if [ "$now" -ge "$then" ] && [ $((now-then)) -lt "$ttl" ]; then
            [ "$status" = hit ] || return 1
            firstid=$(sed -n '2p' "$file" | cut -f1)
            case "$firstid" in
                douyin-aac:*)
                    if [ "${force_fresh:-0}" = 1 ] || ! check_local_url=1 douyin_lookup_aac_url "${firstid#douyin-aac:}" >/dev/null 2>&1; then
                        music_log "目录缓存音源已过期，重新获取"
                        status=stale
                    fi;;
            esac
            if [ "$status" = hit ]; then
                music_log "搜索复用 类型=$group 新增搜索=0"
                tail -n +2 "$file"; return
            fi
        fi
    fi
    public_network_allowed || return 5
    if [ -n "$token" ]; then
        local kind=front
        [ -n "${public_request:-}" ] || kind=follow
        case "$group:${artist:-}" in video:douyin|video:bili) limit=1;; esac
        local budget="$state_dir/catalog-$kind-count"
        [ ! -L "$budget.lock" ] || return 1
        exec 6>"$budget.lock"
        flock -x 6 || return 1
        if [ -f "$budget" ] && [ ! -L "$budget" ] && read -r last count <"$budget" && [ "$last" = "$token" ]; then
            [ "$count" -lt "$limit" ] || { music_log "搜索达到本轮上限 次数=$count"; return 1; }
        else count=0; fi
        count=$((count+1))
        [ ! -L "$budget.new" ] && printf '%s %s\n' "$token" "$count" >"$budget.new" &&
            mv -f "$budget.new" "$budget" || return 1
        exec 6>&-
    fi
    music_log "目录搜索 来源=$fn 类型=$group 本轮次数=$count"
    rows=$("$fn" "$@") || rc=$?
    # Transient errors, cooldowns and expired credentials never become hits.
    case "$rc:$rows" in 0:) status=miss;; 0:*) status=hit;; *) return "$rc";; esac
    if [ "${#rows}" -le 16384 ] && tmp=$(mktemp "$state_dir/.catalog.XXXXXX"); then
        { printf '%s %s %s\n' "$key" "$now" "$status"; printf '%s\n' "$rows"; } >"$tmp" &&
            mv -f "$tmp" "$file" || rm -f "$tmp"
    fi
    [ "$status" = hit ] || return 1
    printf '%s\n' "$rows"
)

douyin_search() { media_catalog fetch_douyin_search "$@"; }
fetch_douyin_search() {
    local mode="$1" query="$2" req_title="${3:--}" req_singer="${4:--}" page="${5:-1}"
    local cookie enc qs ab ab_enc url rc=0 offset=0 now out=
    douyin_account_ready || return 7
    if douyin_in_cooldown; then return 13; fi
    douyin_request_lock search || return 1
    douyin_in_cooldown && return 13
    douyin_auth_expired && return 12
    music_search_pace douyin 2500
    douyin_in_cooldown && return 13
    # Never send offset>0 (is_load_more without search_id triggers Douyin verify_check).
    offset=0
    IFS= read -r cookie <"$douyin_account" || return 7
    enc=$(douyin_helper urlencode "$query") || return 1
    qs="device_platform=webapp&aid=6383&channel=channel_pc_web&search_channel=aweme_general&enable_history=1&keyword=${enc}&search_source=normal_search&query_correct_type=1&is_filter_search=0&from_group_id=&offset=${offset}&count=10&pc_client_type=1&version_code=190600&version_name=19.6.0&cookie_enabled=true&browser_language=zh-CN&browser_platform=Win32&browser_name=Chrome&browser_version=131.0.0.0&browser_online=true"
    ab=$(douyin_helper sign --ua "$douyin_ua" "$qs") || return 1
    ab_enc=$(douyin_helper urlencode "$ab") || return 1
    url="https://www.douyin.com/aweme/v1/web/general/search/single/?${qs}&a_bogus=${ab_enc}"
    mkdir -m 700 -p "$state_dir" 2>/dev/null || :
    # Pure zero-file streaming pipe (bypasses keeper RLIMIT_FSIZE=256KB for 600KB-1.5MB Douyin JSON!).
    # Multi-variant / multi-'的' / ambiguous / ASR-alias alternates run in-memory inside douyin-helper via DOUYIN_ALT_TITLES.
    local dy_release dy_parser dy_fetch
    dy_release=$(music_provider_release) || return 1
    dy_parser="$dy_release/douyin-helper"
    dy_fetch=/usr/lib/lx06/chrome-fetch
    if ! { [ -x "$dy_fetch" ] && [ -f "$dy_fetch" ] && [ ! -L "$dy_fetch" ] && [ -O "$dy_fetch" ]; }; then
        dy_fetch="$dy_release/chrome-fetch"
    fi
    [ -x "$dy_parser" ] && [ -x "$dy_fetch" ] || return 1
    out=$("$dy_fetch" get --site douyin --url "$url" --account "$douyin_account" \
        --state-dir "$state_dir" --referer "https://www.douyin.com/search/${enc}" \
        --sec-site same-origin --json-only --max-bytes 1572864 \
        --connect-timeout 3 --max-time 8 2>/dev/null |
        story_parse_page "$mode" "$req_title" "$req_singer") || rc=$?
    if [ "$rc" = 12 ]; then
        : >"$state_dir/douyin-expired" 2>/dev/null || :
        music_log "抖音搜歌=登录已过期(2483)，需要重新登录抖音"
        return 12
    fi
    if [ "$rc" = 13 ]; then
        now=$(date +%s 2>/dev/null || printf 0)
        if [ "$now" -gt 0 ]; then
            local pending
            pending=$(mktemp "$state_dir/.dy-wait.XXXXXX") || return 13
            if ! { printf '%s\n' "$((now + 180))" >"$pending" && mv -f "$pending" "$state_dir/douyin-cooldown"; }; then
                rm -f "$pending"
                music_log "[警告] 抖音要求验证，保存冷却状态失败"
                return 13
            fi
        fi
        music_log "[警告] 抖音搜索返回验证要求，暂停请求 3 分钟，按音源设置回退"
        return 13
    fi
    if [ "$rc" = 0 ] && [ -n "$out" ]; then
        rm -f "$state_dir/douyin-expired" 2>/dev/null || :
        printf '%s\n' "$out"
        return 0
    fi
    [ "$rc" -ne 0 ] || rc=1
    return "$rc"
}

douyin_lookup_aac_url() (
    local aweme_id="$1" force_fresh="${2:-0}" cache_file="$state_dir/dy-aac-$1" out= row_meta= m_art= m_tit=
    case "$aweme_id" in ''|*[!0-9]*) return 1;; esac
    # 1. Fast path: live /tmp/dy-aac-<id> (checked by pure-C stat + exact hex expiry in URL)
    if [ "$force_fresh" != 1 ] && [ -s "$cache_file" ] && [ ! -L "$cache_file" ] && [ -O "$cache_file" ]; then
        if out=$(douyin_helper url-fresh "$cache_file" 43200 2>/dev/null) && [ -n "$out" ]; then
            printf '%s\n' "$out"
            return 0
        fi
    fi
    # 2. Persistent URL companion cache (survives reboots for up to 20h, verified for exact hex expiry!)
    if [ "$force_fresh" != 1 ] && [ -s "$dy_url_store" ] && [ ! -L "$dy_url_store" ]; then
        local u_saved tmp_u
        u_saved=$(awk -F '\t' -v id="$aweme_id" '("id:" $1)==("id:" id) { print $2; if ($3!="") print $3; if ($4!="") print $4; exit }' "$dy_url_store" 2>/dev/null)
        if [ -n "$u_saved" ]; then
            mkdir -m 700 -p "$state_dir" 2>/dev/null || :
            printf '%s\n' "$u_saved" >"$cache_file" 2>/dev/null || :
            if out=$(douyin_helper url-fresh "$cache_file" 0 2>/dev/null) && [ -n "$out" ]; then
                printf '%s\n' "$out"
                return 0
            fi
            rm -f "$cache_file" 2>/dev/null || :
        fi
    fi
    [ "${check_local_url:-0}" != 1 ] || return 1
    # 3. Refresh via general/search/single (HTTP 200; aweme/detail is 403 Argus-blocked) using shared cache artist/title
    douyin_account_ready || return 1
    if [ -r "$bili_track_cache" ]; then
        row_meta=$(awk -F '\t' -v id="$aweme_id" 'NF==7 && $4=="douyin-aac" && ("id:" $5)==("id:" id) { print $1 "\t" $2; exit }' "$bili_track_cache" 2>/dev/null) || row_meta=
    fi
    if [ -n "$row_meta" ]; then
        IFS="$tab" read -r m_art m_tit <<META_EOF
$row_meta
META_EOF
        [ "$m_art" = - ] && m_art=
        local alt_row
        alt_row=$(story_search_title douyin "${m_tit:--}" "$m_art" 2>/dev/null | head -n 1) || alt_row=
        if [ -s "$cache_file" ] && out=$(douyin_helper url-fresh "$cache_file" 43200 2>/dev/null) && [ -n "$out" ]; then
            printf '%s\n' "$out"
            return 0
        fi
        # Never substitute another upload for an expired playback URL.
    fi
    return 1
)

douyin_shuffle_rows() {
    local seed="${1:-1}" recent_urls= index cur_row
    if [ -n "${state_dir:-}" ]; then
        if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
            recent_urls=$(head -n 16 "$state_dir/last-mixed-pick" | cut -f1 | tr '\n' ' ')
        fi
        if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
            case "$index" in [1-9]|[1-9][0-9]|100)
                cur_row=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || cur_row=
                [ -z "$cur_row" ] || recent_urls="$recent_urls $(printf '%s\n' "$cur_row" | cut -f1)"
            ;; esac
        fi
    fi
    SEED="$seed" LX06_RECENT_URLS=" $recent_urls " awk -F '\t' '
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 48271) % 2147483647
                j = int(st / 2147483647 * i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF >= 6 && !seen[$1]++ {
            if (index(ENVIRON["LX06_RECENT_URLS"], " " $1 " ") > 0) dep[++dn] = $0
            else rows[++n] = $0
        }
        END {
            st = (ENVIRON["SEED"] + 0) + 13
            st = shuf(rows, n, st)
            st = shuf(dep, dn, st)
            for (i = 1; i <= n; i++) print rows[i]
            for (i = 1; i <= dn; i++) print dep[i]
        }
    '
}

douyin_catalog() {
    local page="${1:-}" query= de_q= req_title= req_singer= rows= seed bcount bucket step part= dy_page
    if douyin_in_cooldown; then return 13; fi
    case "$page" in ''|*[!0-9]*) dy_page=1;; *) dy_page=$page;; esac
    case "$scope" in
        song)
            [ "$dy_page" -le 1 ] || return 1
            req_title=${music_title:-${selection#*的}}
            req_singer=${artist:-}
            local dy_num_vars dy_num_q dy_alts
            dy_num_vars=$(music_numeral_variants_clean "$req_title")
            dy_num_q=$(printf '%s\n' "$dy_num_vars" | tr '\n' ' ' | sed -e 's/  */ /g' -e 's/^ //' -e 's/ $//')
            query="${req_singer:+$req_singer }${dy_num_q:-$req_title}"
            dy_alts=$dy_num_vars
            case "$req_title" in
                *的*)
                    de_q=$(music_de_to_space "$req_title")
                    query=$(music_append_unique_tokens "$query" "$de_q")
                    [ -z "$de_q" ] || dy_alts="${dy_alts}${newline}search|${de_q}|-";;
            esac
            query=$(music_with_full_suffix "$query")
            rows=$(douyin_alt_titles="$dy_alts" douyin_search song "$query" "$req_title" "$req_singer" 1) || rows=;;
        search)
            [ "$dy_page" -le 1 ] || return 1
            req_title=${music_title:-$selection}
            local dy_num_vars dy_num_q dy_alts
            dy_num_vars=$(music_numeral_variants_clean "$req_title")
            dy_num_q=$(printf '%s\n' "$dy_num_vars" | tr '\n' ' ' | sed -e 's/  */ /g' -e 's/^ //' -e 's/ $//')
            query="${dy_num_q:-$req_title}"
            dy_alts=$dy_num_vars
            case "$req_title" in
                *的*)
                    de_q=$(music_de_to_space "$req_title")
                    query=$(music_append_unique_tokens "$query" "$de_q")
                    [ -z "$de_q" ] || dy_alts="${dy_alts}${newline}search|${de_q}|-";;
            esac
            query=$(music_with_full_suffix "$query")
            rows=$(douyin_alt_titles="$dy_alts" douyin_search search "$query" "$req_title" "-" 1) || rows=;;
        artist)
            case "$dy_page" in
                1) query="${artist} 歌曲 完整版";;
                2) query="${artist} 经典歌曲 完整版";;
                3) query="${artist} 热门歌曲 完整版";;
                *) query="${artist} 代表作 完整版";;
            esac
            rows=$(douyin_search artist "$query" "-" "$artist" 1) || rows=;;
        album)
            req_title=${music_album:-$selection}
            case "$dy_page" in
                1) query="${artist:+$artist }${req_title}";;
                2) query="${artist:+$artist }${req_title} 专辑";;
                *) query="${artist:+$artist }${req_title} 歌曲";;
            esac
            case "$req_title" in
                *的*) query=$(music_append_unique_tokens "$query" "$(music_de_to_space "$req_title")");;
            esac
            query=$(music_with_full_suffix "$query")
            rows=$(douyin_search search "$query" "$req_title" "${artist:--}" 1) || rows=;;
        theme)
            req_title=${selection:-${request_text#播放}}
            bcount=$(music_category_bucket_count "$req_title")
            seed=$(music_random_seed 2>/dev/null || printf 1)
            if [ -n "$page" ]; then
                bucket=$(( (seed + page - 1) % bcount ))
                query=$(music_category_query "$req_title" "$bucket" douyin)
                rows=$(douyin_search category "$query" "$req_title" "-" 1) || rows=
            else
                for step in 0 1; do
                    ! douyin_in_cooldown || break
                    bucket=$(( (seed + step) % bcount ))
                    query=$(music_category_query "$req_title" "$bucket" douyin)
                    part=$(douyin_search category "$query" "$req_title" "-" 1) || part=
                    [ -z "$part" ] || rows=${rows:+$rows$newline}$part
                    [ -n "$rows" ] && break
                done
                [ -z "$rows" ] || rows=$(printf '%s\n' "$rows" | douyin_shuffle_rows "$seed")
            fi
            if [ -z "$rows" ]; then
                rows=$(music_cache_category_rows "$req_title" douyin_only) || rows=
            fi;;
        chart|random)
            seed=$(music_random_seed 2>/dev/null || printf 1)
            bcount=$(music_category_bucket_count 热门歌曲)
            if [ -n "$page" ]; then
                bucket=$(( (seed + page - 1) % bcount ))
                query=$(music_category_query 热门歌曲 "$bucket" douyin)
                rows=$(douyin_search category "$query" 热门歌曲 "-" 1) || rows=
            else
                for step in 0 1; do
                    ! douyin_in_cooldown || break
                    bucket=$(( (seed + step) % bcount ))
                    query=$(music_category_query 热门歌曲 "$bucket" douyin)
                    part=$(douyin_search category "$query" 热门歌曲 "-" 1) || part=
                    [ -z "$part" ] || rows=${rows:+$rows$newline}$part
                    [ -n "$rows" ] && break
                done
                [ -z "$rows" ] || rows=$(printf '%s\n' "$rows" | douyin_shuffle_rows "$seed")
            fi;;
        *) return 1;;
    esac
    [ -n "$rows" ] || return 1
    printf '%s\n' "$rows"
}

douyin_cache_lookup() (
    local want_artist="${1:-}" want_title="${2:-}"
    [ -s "$bili_track_cache" ] && [ -n "$want_title" ] || return 1
    bili_parser --cache-lookup "$bili_track_cache" "$want_artist" "$want_title" douyin-aac
)

douyin_cache_save() (
    local row="$1" url duration source title credit quality extra kind id tmp cache_kind=story min_ms=45000
    IFS="$tab" read -r url duration source title credit quality extra <<EOF
$row
EOF
    case "$(cat "$state_dir/owner" 2>/dev/null || :)" in music|video) return 0;; esac
    [ "$quality" = full ] && [ "$source" = 抖音 ] || return 0
    case "$url" in
        douyin-aac:*) kind=douyin-aac; id=${url#douyin-aac:};;
        *) return 0;;
    esac
    case "$id" in ''|*[!0-9]*) return 0;; esac
    [ -n "$title" ] || return 0
    [ -n "$credit" ] || credit=-
    case "$title:$credit" in *"$tab"*|*"$newline"*) return 0;; esac
    case "$title" in *盘点*|*天花板*|*哪一首*|*哪首*|*推荐一部*|*十首*|*前十*|*回顾*|*解说*|*分解动作*|*慢动作*|*简单的版本*|*简单版本*|*教大家*|*跟跳*|*创作的原声*) return 0;; esac
    if [ "${scope:-}" != theme ]; then
        case "$title" in *串烧*|*合集*|*合辑*|*专场*|*歌单*) return 0;; esac
    fi
    case "$extra" in ''|*[!0-9]*) extra=1;; esac
    case "$duration" in ''|*[!0-9]*|????????*) return 0;; esac
    local max_ms=900000
    if [ "${scope:-}" = theme ] && [ -n "${selection:-}" ]; then
        cache_kind="cat:${selection}"
        max_ms=7200000
        [ "${selection}" != 儿歌 ] || min_ms=45000
    elif [ "${scope:-}" = album ] && [ -n "${music_album:-${selection:-}}" ]; then
        cache_kind=album
        title=${music_album:-$selection}
        [ -z "${artist:-}" ] || credit=$artist
    fi
    [ "$duration" -ge "$min_ms" ] && [ "$duration" -le "$max_ms" ] || return 0
    umask 077
    mkdir -p "$bili_track_cache_dir" 2>/dev/null || return 0
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 0
    flock -x 6 || return 0
    if [ -r "$bili_track_cache" ] &&
       TRACK_ART="$credit" TRACK_TIT="$title" TRACK_TAG="$cache_kind" TRACK_KIND="$kind" TRACK_ID="$id" awk -F '\t' '
           NF==7 && $1==ENVIRON["TRACK_ART"] && $2==ENVIRON["TRACK_TIT"] && $3==ENVIRON["TRACK_TAG"] && $4==ENVIRON["TRACK_KIND"] && $5==ENVIRON["TRACK_ID"] { found=1; exit }
           END { exit !found }
       ' "$bili_track_cache"; then
        return 0
    fi
    tmp=$(mktemp "$bili_track_cache_dir/.dy-cache.XXXXXX") || return 0
    trap 'rm -f "$tmp"' EXIT
    if [ -r "$bili_track_cache" ]; then
        cat "$bili_track_cache" >"$tmp" || return 0
    fi
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$credit" "$title" "$cache_kind" "$kind" "$id" "$duration" "$extra" >>"$tmp" || return 0
    if [ "$(wc -c <"$tmp")" -le 2097152 ]; then
        mv -f "$tmp" "$bili_track_cache" && chmod 600 "$bili_track_cache" 2>/dev/null || return 0
        trap - EXIT
        music_log "缓存更新 类型=故事 来源=抖音 分类=$cache_kind 歌手=$credit 故事=$title ID=$kind:$id"
    fi
    # Also persist fresh 24h CDN mirror URLs so shared cache hits survive speaker reboots!
    if [ -s "$state_dir/dy-aac-$id" ]; then
        local u1= u2= u3= utmp
        { IFS= read -r u1; IFS= read -r u2 || u2=; IFS= read -r u3 || u3=; } <"$state_dir/dy-aac-$id" 2>/dev/null || :
        if douyin_cdn_url "$u1"; then
            if utmp=$(mktemp "$bili_track_cache_dir/.dy-urls.XXXXXX"); then
                if [ -r "$dy_url_store" ]; then
                    awk -F '\t' -v id="$id" '$1 != id { print }' "$dy_url_store" | tail -n 199 >"$utmp" 2>/dev/null || :
                fi
                printf '%s\t%s\t%s\t%s\n' "$id" "$u1" "$u2" "$u3" >>"$utmp" 2>/dev/null &&
                    chmod 600 "$utmp" && mv -f "$utmp" "$dy_url_store" || rm -f "$utmp"
            fi
        fi
    fi
)

douyin_extract_cookie_input() {
    local raw="$1" extracted
    # Also accept pasted "Copy as cURL" (-H 'cookie: ...' or -b '...')
    case "$raw" in
        *"curl "*)
            extracted=$(printf '%s' "$raw" | sed -n "s/.*-[Hb][[:space:]]*['\"]\([Cc]ookie:[[:space:]]*\)\{0,1\}\([^'\"]*sessionid=[^'\"]*\)['\"].*/\2/p" | head -n 1)
            [ -z "$extracted" ] || raw=$extracted;;
    esac
    raw=$(printf '%s' "$raw" | tr -d '\r\n' | sed 's/^[Cc]ookie:[[:space:]]*//; s/^[[:space:]]*//; s/[[:space:]]*$//')
    printf '%s' "$raw"
}

douyin_save_cookie_action() (
    local payload raw cookie tmp
    payload=$(head -c 8193)
    [ "${#payload}" -le 8192 ] || { printf '%s\n' '{"message":"请求体过大。"}'; return 1; }
    raw=$(get "$payload" '@.values.douyin_cookie') || raw=
    cookie=$(douyin_extract_cookie_input "$raw")
    case "$cookie" in
        *sessionid=*|*sessionid_ss=*|*sid_guard=*) ;;
        *)
            printf '%s\n' '{"message":"未检测到有效的抖音登录 Cookie（缺少 sessionid），请先使用小爱-抖音登录工具。"}'
            return 1;;
    esac
    case "$cookie" in
        *[[:cntrl:]\"\']*)
            printf '%s\n' '{"message":"抖音 Cookie 包含非法字符，请重新同步。"}'
            return 1;;
    esac
    douyin_request_lock update || { printf '%s\n' '{"message":"暂时无法保存抖音登录，请稍后重试。"}'; return 1; }
    umask 077
    mkdir -p /data/lx06/music-accounts 2>/dev/null || { printf '%s\n' '{"message":"无法创建账号目录。"}'; return 1; }
    chmod 700 /data/lx06/music-accounts 2>/dev/null || :
    tmp=$(mktemp /data/lx06/music-accounts/.douyin.XXXXXX) || { printf '%s\n' '{"message":"无法创建临时凭据文件。"}'; return 1; }
    printf '%s\n' "$cookie" >"$tmp" && chmod 600 "$tmp" && mv -f "$tmp" "$douyin_account" || {
        rm -f "$tmp"
        printf '%s\n' '{"message":"保存抖音登录凭据失败。"}'
        return 1
    }
    # Saving a login never sends a test search or cancels a server cooldown.
    rm -f "$state_dir/douyin-expired" "$state_dir/douyin-jar.txt" 2>/dev/null || :
    if douyin_in_cooldown; then
        printf '%s\n' '{"message":"抖音登录已保存。平台验证等待期尚未结束，期间不会发起搜索。"}'
    else
        printf '%s\n' '{"message":"抖音登录已保存。首次点播时再连接抖音。"}'
    fi
)

douyin_logout_action() (
    douyin_request_lock update || { printf '%s\n' '{"message":"暂时无法退出抖音，请稍后重试。"}'; return 1; }
    rm -f "$douyin_account" "$state_dir/douyin-expired" "$state_dir/douyin-jar.txt" 2>/dev/null || :
    printf '%s\n' '{"message":"已退出抖音登录，当前仅使用哔哩哔哩音源。"}'
)

bili_logout_action() {
    rm -f "$bili_account" "$state_dir/bili-expired" "$state_dir/bilibili-jar.txt" "$state_dir/bilibili-jar.lock" 2>/dev/null || :
    printf '%s\n' '{"message":"已退出哔哩哔哩登录。"}'
}

bili_account=/data/lx06/music-accounts/bilibili

bili_account_ready() {
    [ -f "$bili_account" ] && [ ! -L "$bili_account" ] && [ -O "$bili_account" ] && [ -s "$bili_account" ] || return 1
    case "$(ls -ld "$bili_account")" in -rw-------\ *) return 0;; *) return 1;; esac
}

# A failed media lookup must not cascade through the rest of the page.
bili_response_guard() {
    local code now
    code=$(jsonfilter -i "$1" -e '@.code' 2>/dev/null) || code=
    case "$code" in
        -101)
            : >"$state_dir/bili-expired" || :
            return 12;;
        -352|-412|-509) ;;
        *) grep -q '"v_voucher"[[:space:]]*:[[:space:]]*"[^"]' "$1" || return 0;;
    esac
    now=$(date +%s) || return 13
    printf '%s\n' "$((now + 180))" >"$state_dir/bili-cooldown" || :
    return 13
}

bili_api() (
    local path="$1" cookie curl_pid= rc=0 parser_mode= requested= singer=
    shift
    case "$path" in x/web-interface/wbi/search/type|x/player/pagelist|x/player/playurl) ;; *) exit 1;; esac
    if [ "$path" = x/web-interface/wbi/search/type ] && [ "${1:-}" = --parse-catalog ]; then
        parser_mode="$2" requested="$3" singer="$4"
        shift 4
    fi
    bili_account_ready || exit 2
    bili_in_cooldown && exit 13
    bili_auth_expired && exit 12
    if [ "$path" = x/web-interface/wbi/search/type ]; then
        music_search_pace bilibili 800
    fi
    cookie=$(head -c 2049 "$bili_account") || exit 1
    [ "${#cookie}" -le 2048 ] || exit 1
    case "$cookie" in *[!A-Za-z0-9%_,=.+/\;\ -]*) exit 1;; DedeUserID=*'; SESSDATA='?*) ;; *) exit 1;; esac
    local temp
    temp=$(mktemp "$state_dir/api.XXXXXX") || exit 1
    trap 'rm -f "$temp"' EXIT
    trap '[ -z "$curl_pid" ] || { kill "$curl_pid" 2>/dev/null || :; wait "$curl_pid" 2>/dev/null || :; }; rm -f "$temp"; exit 1' TERM INT HUP
    exec 6<"$temp" 7>"$temp"
    # A detached keepalive child keeps this Keeper job occupied for 25s.
    # Use the same authenticated HTTPS client in one-shot mode so the
    # next official stop/skip can enter as soon as playback is handed off.
    set -- get --site bilibili --url "https://api.bilibili.com/$path" \
            --account "$bili_account" --state-dir "$state_dir" \
            --referer 'https://www.bilibili.com/' --origin 'https://www.bilibili.com' \
            --sec-site same-site --json-only --max-bytes 130048 \
            --connect-timeout 2 --max-time 4 "$@"
    # A chunked response can exceed old curl's limit. Keep the kernel cap
    # and let chrome-fetch enforce --max-bytes cleanly.
    trap '' XFSZ
    ulimit -f 256 || exit 1
    if [ "${public_background:-0}" = 1 ]; then
        # A superseded playlist must yield the network lock without waiting
        # for its background catalog response to time out.
        exec 8>&7
        chrome_fetch "$@" >&8 2>/dev/null &
        curl_pid=$!
        while kill -0 "$curl_pid" 2>/dev/null; do
            if ! public_network_allowed; then
                kill "$curl_pid" 2>/dev/null || :
                wait "$curl_pid" 2>/dev/null || :
                exit 5
            fi
            sleep .12
        done
        wait "$curl_pid" || rc=$?
        curl_pid=
    else
        chrome_fetch "$@" >&7 2>/dev/null || rc=$?
    fi
    if [ "$rc" != 0 ]; then
        [ -z "$parser_mode" ] || music_trace catalog-transport-failed
        exit 1
    fi
    if ! [ "$(wc -c </proc/self/fd/6)" -le 131072 ]; then
        [ -z "$parser_mode" ] || music_trace catalog-response-rejected
        exit 1
    fi
    bili_response_guard "$temp" || exit "$?"
    if [ -n "$parser_mode" ]; then
        local prc=0 pout= now=
        pout=$(bili_parser "$parser_mode" "$requested" "$singer" <"$temp") || prc=$?
        if [ "$prc" = 12 ]; then
            : >"$state_dir/bili-expired" 2>/dev/null || :
            music_log "[警告] 哔哩哔哩登录已失效(-101)，需要重新扫码登录"
            music_trace catalog-response-rejected
            exit 12
        elif [ "$prc" = 13 ]; then
            now=$(date +%s 2>/dev/null || printf 0)
            if [ "$now" -gt 0 ]; then
                printf '%s\n' "$((now + 180))" >"$state_dir/bili-cooldown" 2>/dev/null || :
            fi
            music_log "[警告] B站接口触发风控冷却(v_voucher, 3分钟) 自动回退抖音"
            music_trace catalog-response-rejected
            exit 13
        elif [ "$prc" != 0 ]; then
            music_trace catalog-response-rejected
            exit 1
        fi
        # 1-HTTP multi-variant in-memory parse: if primary mode missed, re-parse the SAME JSON across
        # newline-separated "mode|title|singer" (or plain whole-title) alternates with 0 extra HTTP!
        if [ -z "$pout" ] && [ -n "${bili_alt_search_title:-}" ]; then
            local alt_spec alt_m alt_t alt_s
            while IFS= read -r alt_spec; do
                [ -n "$alt_spec" ] || continue
                case "$alt_spec" in
                    *'|'*'|'*)
                        alt_m=${alt_spec%%|*}; alt_t=${alt_spec#*|}; alt_s=${alt_t#*|}; alt_t=${alt_t%%|*};;
                    *)
                        alt_m=search; alt_t=$alt_spec; alt_s=;;
                esac
                [ -n "$alt_t" ] || continue
                pout=$(bili_parser "$alt_m" "$alt_t" "$alt_s" <"$temp" 2>/dev/null) || pout=
                [ -z "$pout" ] || break
            done <<BILI_ALT_EOF
$bili_alt_search_title
BILI_ALT_EOF
        fi
        rm -f "$state_dir/bili-expired" "$state_dir/bili-cooldown" 2>/dev/null || :
        if [ -n "$page_tail" ] && [ "$parser_mode" = story ] && [ -n "$pout" ]; then
            bili_parser story-cat 儿童故事 "" <"$temp" >"$page_tail" 2>/dev/null || :
        fi
        [ -z "$pout" ] || printf '%s\n' "$pout"
        exit 0
    fi
    cat <&6
)

bili_id() {
    [ "${#1}" = 12 ] || return 1
    case "$1" in *[!A-Za-z0-9]*) return 1;; BV*) return 0;; *) return 1;; esac
}

bili_search() {
    local mode="$1" query="$2" requested="$3" singer="$4" page="${5:-}"
    set -- --data-urlencode 'search_type=video' --data-urlencode "keyword=$query"
    [ -z "$page" ] || set -- "$@" --data-urlencode "page=$page" --data-urlencode order=click
    bili_api x/web-interface/wbi/search/type --parse-catalog "$mode" "$requested" "$singer" "$@"
}

bili_numeric_title() {
    case "$1" in
        *岁|*歲|*夜|*天|*年|*日|*月|*秒|*号|*號|*万字|*萬字) bili_parser --title-hanzi "$1";;
        *) return 1;;
    esac
}

# Kill a worker PID and its children + grandchildren (e.g. subshell -> bili_api -> curl)
# without spawning ps. Bounded single pass over /proc/[0-9]*/stat.
kill_pid_tree() {
    local root="$1" descendants
    case "$root" in ''|*[!0-9]*) return 0;; esac
    [ "$root" -gt 1 ] || return 0
    descendants=$(awk -v root="$root" '
        {
            p = FILENAME; sub(/^\/proc\//, "", p); sub(/\/stat$/, "", p)
            s = $0; sub(/^.*\) /, "", s)
            split(s, f, " ")
            pp[p] = f[2]
        }
        END {
            for (p in pp) if (pp[p] == root) { c1[p] = 1; print p }
            for (p in pp) if (pp[p] in c1 && !(p in c1) && p != root) print p
        }
    ' /proc/[0-9]*/stat 2>/dev/null) || descendants=
    if [ -n "$descendants" ]; then kill $descendants 2>/dev/null || :; fi
    kill "$root" 2>/dev/null || :
    sleep 0.05
    if [ -n "$descendants" ]; then kill -9 $descendants 2>/dev/null || :; fi
    kill -9 "$root" 2>/dev/null || :
}

public_kill_stray_preflight() {
    local scratch killed=0
    for scratch in "$state_dir"/pcm.????????; do
        [ -d "$scratch" ] || continue
        public_pcm_remove_path "$scratch" >/dev/null 2>&1 || :
        killed=1
    done
    [ "$killed" = 1 ]
}

# PID reuse is possible long before a stale request file is collected.
# Check the process start tick and the script opened by the MCP launcher.
public_process_tick() {
    local stat
    IFS= read -r stat <"/proc/$1/stat" || return 1
    set -- ${stat##*) }
    [ "$#" -ge 20 ] && printf '%s\n' "${20}"
}

public_foreground_pid() {
    local pid="$1" ticket="$2" saved start arg fd command
    case "$pid" in ''|*[!0-9]*|0|1|"$$") return 1;; esac
    { read -r saved start <"$state_dir/request-owner"; } 2>/dev/null || return 1
    [ -n "$ticket" ] && [ "$ticket" = "$saved" ] && [ -n "$start" ] || return 1
    command=$(tr '\000' '\n' <"/proc/$pid/cmdline" 2>/dev/null | sed -n '2,3p') || return 1
    arg=${command%%"
"*}
    case "${command#*"
"}" in
        --music-mcp|--mcp-tool|--official-music|--official-command|--story-memory-retry|--story-memory-retry) ;;
        *) return 1;;
    esac
    case "$arg" in
        /proc/self/fd/*)
            fd=${arg##*/}
            case "$fd" in ''|*[!0-9]*) return 1;; esac
            arg="/proc/$pid/fd/$fd";;
    esac
    [ "$arg" -ef "$installed_script" ] && [ "$(public_process_tick "$pid")" = "$start" ]
}

# A control can arrive while a worker is publishing the next item. Bind it
# to the original request across track changes, never a later explicit pick.
public_control_lock() {
    local target= current= tries=0 limit=40
    case "${official_token:-}" in
        *~*) target=${official_token##*~};;
        *) { read -r target _ <"$state_dir/request-owner"; } 2>/dev/null || target=;;
    esac
    [ -z "$target" ] || limit=100
    until flock -n 9; do
        tries=$((tries+1))
        [ "$tries" -lt "$limit" ] || return 1
        sleep 0.05
    done
    if [ -n "$target" ]; then
        { read -r current _ <"$state_dir/request-owner"; } 2>/dev/null || current=
        [ "$current" = "$target" ] || return 2
    fi
    return 0
}

# One stop for the whole player. No title, history or queue lookup.
# Both decoder services belong to this player, even during a cross-over.
public_stop_media() {
    local old_req_pid= slot= pending= retry=0 lanes='a b' failed=0 reply lane
    { read -r _ old_req_pid _ <"$state_dir/play-request"; } 2>/dev/null || old_req_pid=
    { read -r slot <"$state_dir/public-slot"; } 2>/dev/null || slot=
    { read -r pending <"$state_dir/pending-slot"; } 2>/dev/null || pending=
    public_request_begin || return 1
    if [ -d "$state_dir/public-a.pcm" ] || [ -d "$state_dir/public-b.pcm" ]; then
        [ "$slot" != b ] || lanes='b a'
        for lane in $lanes; do public_clear_slot "$lane" || retry=1; done
    elif { [ "$slot" = a ] || [ "$slot" = b ] || [ "$pending" = a ] || [ "$pending" = b ]; } && ! stock_aux_active; then
        # Native URL fallback only. A search alone never owns stock audio.
        reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] && stopped_status || failed=1
    fi
    public_reclaim_old_tasks "$old_req_pid"
    if [ "$retry" = 1 ]; then
        # Retry only after revoking preflight and refill ownership.
        for lane in $lanes; do public_clear_slot "$lane" || failed=1; done
    fi
    if [ "$failed" = 1 ]; then
        # Revoke continuations even when a service refused to stop. Keep
        # the slot and service metadata available for another stop request.
        rm -f "$state_dir/current" "$state_dir/playlist-id" "$state_dir/skip" "$state_dir/play-request"
        return 1
    fi
    public_teardown_music
}

public_request_save() {
    local tick
    tick=$(public_process_tick "$$") || return 1
    printf '%s %s\n' "$public_request" "$tick" >"$state_dir/request-owner.new" &&
        mv -f "$state_dir/request-owner.new" "$state_dir/request-owner" &&
        printf '%s %s %s\n' "$public_request" "$$" "$1" >"$state_dir/play-request.new" &&
        mv -f "$state_dir/play-request.new" "$state_dir/play-request"
}

# Cleanup may run after a newer foreground request, or after the memory
# retry worker inherited the same UUID. Only its current PID owns scratch.
public_request_exit() {
    local id pid until retry=
    public_drop_stage
    [ -n "${public_request:-}" ] && flock -n 9 || return 0
    { read -r id pid until <"$state_dir/play-request"; } 2>/dev/null || return 0
    [ "$id" = "$public_request" ] && [ "$pid" = "$$" ] || return 0
    { read -r retry <"$state_dir/memory-retry"; } 2>/dev/null || :
    [ "$retry" != "$id" ] || return 0
    public_kill_stray_preflight || :
    rm -f "$state_dir/play-request" "$state_dir/request-owner"
}

# Caller already holds control.lock and has replaced play-request. Refill and
# retry are procd services. Search jobs are children of the verified request.
public_reclaim_old_tasks() {
    local old_req_pid="${1:-}" reclaimed=0
    if [ -n "$old_req_pid" ] && [ "$old_req_pid" = "${verified_old_pid:-}" ]; then
        kill_pid_tree "$old_req_pid"
        reclaimed=1
    fi
    if public_kill_stray_preflight; then reclaimed=1; fi
    if [ -f "$state_dir/memory-retry" ]; then
        rm -f "$state_dir/memory-retry" "$state_dir/memory-retry.new"
        ubus -t 1 call service delete '{"name":"lx06-bili-memory-retry"}' >/dev/null 2>&1 || :
        reclaimed=1
    fi
    if refill_running; then
        stop_refill
        reclaimed=1
    fi
    rm -f "$state_dir"/catalog.???????? "$state_dir"/catalog.????????.out \
        "$state_dir/skip" "$state_dir/skip.new" "$state_dir/skip-result" "$state_dir/skip-title"
    public_clear_prepared || :
    if [ -e "$state_dir/pending-slot" ]; then
        local pslot=
        { read -r pslot <"$state_dir/pending-slot"; } 2>/dev/null || pslot=
        case "$pslot" in
            a|b)
                local cur_slot=
                { read -r cur_slot <"$state_dir/public-slot"; } 2>/dev/null || cur_slot=
                if [ "$pslot" != "$cur_slot" ]; then public_clear_slot "$pslot" || :; fi;;
        esac
        public_clear_pending || :
        reclaimed=1
    fi
    [ "$reclaimed" = 0 ] || music_log "资源回收 已停止旧搜索/预检/歌单与下一首准备任务"
}

bili_sanitize_queue_row() {
    local url duration source title credit quality
    IFS="$tab" read -r url duration source title credit quality _ <<EOF
$1
EOF
    printf '%s\t%s\t%s\t%s\t%s\t%s\t\n' "$url" "$duration" "$source" "$title" "$credit" "$quality"
}

bili_sanitize_queue_rows() {
    awk -F '\t' 'NF >= 6 { print $1 "\t" $2 "\t" $3 "\t" $4 "\t" $5 "\t" $6 "\t" }'
}

bili_sanitize_page_rows() {
    local max_ms=480000
    [ "${scope:-}" != theme ] || max_ms=7200000
    awk -F '\t' -v max_ms="$max_ms" 'NF >= 6 && ($2 + 0) >= 100000 && ($2 + 0) <= max_ms { print $1 "\t" $2 "\t" $3 "\t" $4 "\t" $5 "\t" $6 "\t\t500000\t1" }'
}

bili_cache_cid_for_bv() {
    local bv="$1"
    [ -s "$bili_track_cache" ] && bili_id "$bv" || return 1
    awk -F '\t' -v bv="$bv" '
        NF == 7 && $4 == "bili" && index($5, bv ":") == 1 {
            c = substr($5, length(bv) + 2)
            if (c ~ /^[0-9]+$/) { print c; found = 1; exit }
        }
        END { exit !found }
    ' "$bili_track_cache"
}

bili_cache_lookup() {
    local singer="${1:-}" title="${2:-}"
    [ -s "$bili_track_cache" ] && [ -n "$title" ] || return 1
    bili_parser --cache-lookup "$bili_track_cache" "$singer" "$title"
}

bili_cache_artist_rows() (
    local singer="${1:-}" exclude_url="${2:-}" seed mode
    [ -s "$bili_track_cache" ] && [ -n "$singer" ] && [ "$singer" != - ] || return 1
    seed=$(music_random_seed) || seed=29
    mode=$(music_source_priority_mode 2>/dev/null || printf bili_first)
    LX06_CACHE_ART="$singer" LX06_CACHE_EX="$exclude_url" LX06_MODE="$mode" awk -F '\t' -v seed="$seed" '
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 48271) % 2147483647
                j = int(st / 2147483647 * i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF == 7 && $3 == "studio" && $1 == ENVIRON["LX06_CACHE_ART"] && ($6 + 0) >= 100000 && ($6 + 0) <= 480000 {
            m = ENVIRON["LX06_MODE"]
            if ($4 == "bili" && $5 ~ /^BV[A-Za-z0-9]{10}(:[0-9]+)?$/) {
                if (m == "douyin_only") next
                bv = $5; sub(/:.*/, "", bv)
                url = "bilibili:" bv
                if (url == ENVIRON["LX06_CACHE_EX"]) next
                r = url "\t" $6 "\t哔哩哔哩\t" $2 "\t" $1 "\tfull\t\t500000\t1"
                if (m == "douyin_first") sec[++sn] = r; else pri[++pn] = r
            } else if ($4 == "douyin-aac" && $5 ~ /^[0-9]+$/) {
                if (m == "bili_only") next
                url = "douyin-aac:" $5
                if (url == ENVIRON["LX06_CACHE_EX"]) next
                r = url "\t" $6 "\t抖音\t" $2 "\t" $1 "\tfull\t\t500000\t1"
                if (m == "douyin_first" || m == "douyin_only") pri[++pn] = r; else sec[++sn] = r
            }
        }
        END {
            if (pn + sn < 1) exit 1
            st = seed + 1
            st = shuf(pri, pn, st)
            st = shuf(sec, sn, st)
            out = 0
            for (i = 1; i <= pn && out < 16; i++) { print pri[i]; out++ }
            for (i = 1; i <= sn && out < 16; i++) { print sec[i]; out++ }
        }
    ' "$bili_track_cache"
)

bili_cache_random_rows() (
    [ -s "$bili_track_cache" ] || return 1
    local seed recent_urls= index cur_row
    seed=$(music_random_seed) || seed=17
    if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
        recent_urls=$(head -n 16 "$state_dir/last-mixed-pick" | cut -f1 | tr '\n' ' ')
    fi
    if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
        case "$index" in [1-9]|[1-9][0-9]|100)
            cur_row=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || cur_row=
            [ -z "$cur_row" ] || recent_urls="$recent_urls $(printf '%s\n' "$cur_row" | cut -f1)"
        ;; esac
    fi
    local mode
    mode=$(music_source_priority_mode 2>/dev/null || printf bili_first)
    LX06_MODE="$mode" LX06_RECENT_URLS=" $recent_urls " awk -F '\t' -v seed="$seed" '
        function push_row(prov, row, url) {
            if (index(ENVIRON["LX06_RECENT_URLS"], " " url " ") > 0) {
                if (prov == "pri") pdep[++pdn] = row; else sdep[++sdn] = row
            } else {
                if (prov == "pri") pri[++pn] = row; else sec[++sn] = row
            }
        }
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 48271) % 2147483647
                j = int(st / 2147483647 * i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF == 7 && $3 == "studio" && ($6 + 0) >= 100000 {
            m = ENVIRON["LX06_MODE"]
            if ($4 == "bili" && $5 ~ /^BV[A-Za-z0-9]{10}(:[0-9]+)?$/) {
                if (m == "douyin_only") next
                bv = $5; sub(/:.*/, "", bv)
                cid = ""; if (index($5, ":") > 0) { cid = $5; sub(/^[^:]*:/, "", cid) }
                url = "bilibili:" bv
                row = url "\t" $6 "\t哔哩哔哩\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t" cid
                push_row((m == "douyin_first") ? "sec" : "pri", row, url)
            } else if ($4 == "douyin-aac" && $5 ~ /^[0-9]+$/) {
                if (m == "bili_only") next
                url = "douyin-aac:" $5
                row = url "\t" $6 "\t抖音\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t0"
                push_row((m == "douyin_first" || m == "douyin_only") ? "pri" : "sec", row, url)
            }
        }
        END {
            if (pn + sn + pdn + sdn < 1) exit 1
            st = seed + 1
            st = shuf(pri, pn, st)
            st = shuf(sec, sn, st)
            out = 0
            for (i = 1; i <= pn && out < 16; i++) { print pri[i]; out++ }
            for (i = 1; i <= sn && out < 16; i++) { print sec[i]; out++ }
            for (i = 1; i <= pdn && out < 16; i++) { print pdep[i]; out++ }
            for (i = 1; i <= sdn && out < 16; i++) { print sdep[i]; out++ }
        }
    ' "$bili_track_cache"
)

bili_cache_save() (
    local row="$1" cid="${2:-}" url duration source title credit quality bv saved_bv saved_cid tmp existing=0
    IFS="$tab" read -r url duration source title credit quality _ <<EOF
$row
EOF
    if [ "$quality" = full ] && [ "$source" = 抖音 ]; then douyin_cache_save "$row"; return 0; fi
    case "$(cat "$state_dir/owner" 2>/dev/null || :)" in music|video) return 0;; esac
    [ "$quality" = full ] && [ "$source" = 哔哩哔哩 ] || return 0
    bv=${url#bilibili:}
    bili_id "$bv" || return 0
    [ -n "$title" ] || return 0
    [ -n "$credit" ] || credit=-
    case "$title:$credit" in *"$tab"*|*"$newline"*) return 0;; esac
    case "$title" in *盘点*|*天花板*|*哪一首*|*哪首*|*推荐一部*|*十首*|*前十*|*回顾*|*解说*|*分解动作*|*慢动作*|*简单的版本*|*简单版本*|*教大家*|*跟跳*) return 0;; esac
    if [ "${scope:-}" != theme ]; then
        case "$title" in *串烧*|*合集*|*合辑*|*专场*|*歌单*) return 0;; esac
    fi
    case "$duration" in ''|*[!0-9]*|????????*) return 0;; esac
    local cache_kind=story min_ms=45000 max_ms=900000
    if [ "${scope:-}" = theme ] && [ -n "${selection:-}" ]; then
        cache_kind="cat:${selection}"
        max_ms=7200000
        [ "${selection}" != 儿歌 ] || min_ms=45000
    elif [ "${scope:-}" = album ] && [ -n "${music_album:-${selection:-}}" ]; then
        cache_kind=album
        title=${music_album:-$selection}
        [ -z "${artist:-}" ] || credit=$artist
    fi
    [ "$duration" -ge "$min_ms" ] && [ "$duration" -le "$max_ms" ] || return 0
    if [ -z "$cid" ] && [ -r "$state_dir/last-resolved-cid" ]; then
        { read -r saved_bv saved_cid <"$state_dir/last-resolved-cid"; } 2>/dev/null || :
        if [ "$saved_bv" = "$bv" ]; then cid=$saved_cid; fi
    fi
    case "$cid" in ''|*[!0-9]*) cid=;; esac
    umask 077
    mkdir -p "$bili_track_cache_dir" 2>/dev/null || return 0
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 0
    flock -x 6 || return 0
    local entry_id="$bv${cid:+:$cid}"
    if [ -r "$bili_track_cache" ] &&
       TRACK_ART="$credit" TRACK_TIT="$title" TRACK_KIND="$cache_kind" TRACK_BV="$bv" TRACK_EID="$entry_id" awk -F '\t' '
           NF==7 && $1==ENVIRON["TRACK_ART"] && $2==ENVIRON["TRACK_TIT"] && $3==ENVIRON["TRACK_KIND"] && $4=="bili" &&
           ($5==ENVIRON["TRACK_EID"] || (ENVIRON["TRACK_EID"]==ENVIRON["TRACK_BV"] && index($5, ENVIRON["TRACK_BV"])==1)) { found=1; exit }
           END { exit !found }
       ' "$bili_track_cache"; then
        return 0
    fi
    tmp=$(mktemp "$bili_track_cache_dir/.bili-cache.XXXXXX") || return 0
    trap 'rm -f "$tmp"' EXIT
    if [ -r "$bili_track_cache" ]; then
        TRACK_ART="$credit" TRACK_TIT="$title" TRACK_KIND="$cache_kind" TRACK_BV="$bv" awk -F '\t' '
            NF==7 && $1==ENVIRON["TRACK_ART"] && $2==ENVIRON["TRACK_TIT"] && $3==ENVIRON["TRACK_KIND"] && $4=="bili" && index($5, ENVIRON["TRACK_BV"])==1 { next }
            { print }
        ' "$bili_track_cache" >"$tmp" || return 0
    fi
    printf '%s\t%s\t%s\tbili\t%s\t%s\t1\n' "$credit" "$title" "$cache_kind" "$entry_id" "$duration" >>"$tmp" || return 0
    if [ "$(wc -c <"$tmp")" -le 2097152 ]; then
        mv -f "$tmp" "$bili_track_cache" || return 0
        trap - EXIT
        music_log "缓存更新 类型=故事 来源=哔哩哔哩 分类=$cache_kind 歌手=$credit 故事=$title ID=$entry_id"
    fi
)

bili_number_variants() {
    bili_parser --number-variants "$1" 2>/dev/null || printf '%s\n' "$1"
}

# Print filtered numeral variants one per line (up to 3) for single-query space joining
# and 1-HTTP multi-title in-memory parsing:
#   - Keeps original + natural Arabic/lowercase Chinese forms (e.g. 1000年以后 + 一千年以后, 1001夜 + 一千零一夜)
#   - For *岁/*歲 titles also keeps full uppercase form (e.g. 17岁 + 十七岁 + 拾柒岁)
#   - Skips bare uppercase (拾柒) and unrelated financial uppercase (壹仟年以后)
music_numeral_variants_clean() {
    local title="$1" variants v seen='|' allow_upper=0 cnt=0
    case "$title" in *岁|*歲) allow_upper=1;; esac
    variants=$(bili_number_variants "$title")
    [ -n "$variants" ] || { printf '%s\n' "$title"; return 0; }
    while IFS= read -r v; do
        [ -n "$v" ] || continue
        case "$v" in
            *壹*|*贰*|*貳*|*叁*|*參*|*肆*|*伍*|*陆*|*陸*|*柒*|*捌*|*玖*|*拾*|*佰*|*仟*)
                [ "$allow_upper" = 1 ] || continue
                case "$v" in *岁|*歲) ;; *) continue;; esac;;
        esac
        case "$seen" in *"|$v|"*) continue;; esac
        seen="${seen}${v}|"
        printf '%s\n' "$v"
        cnt=$((cnt + 1))
        [ "$cnt" -lt 3 ] || break
    done <<EOF
$variants
EOF
    [ "$cnt" -gt 0 ] || printf '%s\n' "$title"
}



music_de_to_space() {
    printf '%s' "$1" | sed -e 's/的/ /g' -e 's/  */ /g' -e 's/^ //' -e 's/ $//'
}

# Group numeral spellings at their original word position, then emit each
# search term once. Full, unsplit titles remain available to the parsers.
music_title_terms() {
    printf '%s\n' "$1" | awk '
        {
            gsub(/的/, " ")
            for (i=1; i<=NF; i++) word[i, NR]=$i
            if (NF>width) width=NF
        }
        END {
            for (i=1; i<=width; i++) {
                for (j=1; j<=NR; j++) {
                    term=word[i,j]
                    if (term!="" && !seen[term]++ && count<12) {
                        printf "%s%s", count ? " " : "", term
                        count++
                    }
                }
            }
            print ""
        }'
}

music_with_full_suffix() {
    case "$1" in
        *完整版*) printf '%s\n' "$1";;
        *) printf '%s 完整版\n' "$1";;
    esac
}

# Append unique space-separated tokens from $2 onto $1 (max 12 tokens) for single-HTTP combined queries.
music_append_unique_tokens() {
    local base="$1" extra="$2" out="$1" tok cnt=0
    for tok in $out; do cnt=$((cnt + 1)); done
    for tok in $extra; do
        [ -n "$tok" ] || continue
        case " $out " in
            *" $tok "*) continue;;
        esac
        [ "$cnt" -lt 12 ] || break
        out=${out:+$out }$tok
        cnt=$((cnt + 1))
    done
    printf '%s\n' "$out"
}

# Return 0 only if playing $1 requires ZERO online search requests.
music_category_bucket_count() {
    case "$1" in
        儿歌) printf '%s\n' 12;;
        热门歌曲) printf '%s\n' 8;;
        *) printf '%s\n' 4;;
    esac
}

music_category_query() {
    local label="$1" bucket="$2" src="${3:-bili}"
    if [ "$src" = douyin ]; then
        case "$label:$bucket" in
            儿歌:0) printf '%s\n' '#儿歌'; return 0;;
            儿歌:1) printf '%s\n' '#经典儿歌'; return 0;;
            儿歌:2) printf '%s\n' '#宝宝儿歌'; return 0;;
            儿歌:3) printf '%s\n' '#儿童歌曲'; return 0;;
            儿歌:4) printf '%s\n' '#童谣'; return 0;;
            儿歌:5) printf '%s\n' '#宝宝巴士儿歌'; return 0;;
            儿歌:6) printf '%s\n' '#贝瓦儿歌'; return 0;;
            儿歌:7) printf '%s\n' '#儿歌 虫儿飞'; return 0;;
            儿歌:8) printf '%s\n' '#儿歌 小星星'; return 0;;
            儿歌:9) printf '%s\n' '#儿歌 听我说谢谢你'; return 0;;
            儿歌:10) printf '%s\n' '#儿歌 两只老虎'; return 0;;
            儿歌:11) printf '%s\n' '#儿歌 葫芦娃'; return 0;;
            流行歌曲:0) printf '%s\n' '#流行歌曲'; return 0;;
            流行歌曲:1) printf '%s\n' '#华语流行'; return 0;;
            流行歌曲:2) printf '%s\n' '#流行金曲'; return 0;;
            流行歌曲:3) printf '%s\n' '#好听的流行歌'; return 0;;
            粤语歌曲:0) printf '%s\n' '#粤语歌'; return 0;;
            粤语歌曲:1) printf '%s\n' '#粤语经典'; return 0;;
            粤语歌曲:2) printf '%s\n' '#港乐'; return 0;;
            粤语歌曲:3) printf '%s\n' '#粤语金曲'; return 0;;
            影视歌曲:0) printf '%s\n' '#影视金曲'; return 0;;
            影视歌曲:1) printf '%s\n' '#电视剧主题曲'; return 0;;
            影视歌曲:2) printf '%s\n' '#电影主题曲'; return 0;;
            影视歌曲:3) printf '%s\n' '#影视原声'; return 0;;
            经典老歌:0) printf '%s\n' '#经典老歌'; return 0;;
            经典老歌:1) printf '%s\n' '#怀旧老歌'; return 0;;
            经典老歌:2) printf '%s\n' '#8090经典老歌'; return 0;;
            经典老歌:3) printf '%s\n' '#港台老歌'; return 0;;
            摇滚乐:0) printf '%s\n' '#摇滚乐'; return 0;;
            摇滚乐:1) printf '%s\n' '#华语摇滚'; return 0;;
            摇滚乐:2) printf '%s\n' '#经典摇滚'; return 0;;
            摇滚乐:3) printf '%s\n' '#摇滚歌曲'; return 0;;
            轻音乐:0) printf '%s\n' '#轻音乐'; return 0;;
            轻音乐:1) printf '%s\n' '#纯音乐'; return 0;;
            轻音乐:2) printf '%s\n' '#钢琴曲'; return 0;;
            轻音乐:3) printf '%s\n' '#助眠音乐'; return 0;;
            民谣:0) printf '%s\n' '#民谣'; return 0;;
            民谣:1) printf '%s\n' '#华语民谣'; return 0;;
            民谣:2) printf '%s\n' '#校园民谣'; return 0;;
            民谣:3) printf '%s\n' '#吉他民谣'; return 0;;
            古风歌曲:0) printf '%s\n' '#古风歌曲'; return 0;;
            古风歌曲:1) printf '%s\n' '#国风音乐'; return 0;;
            古风歌曲:2) printf '%s\n' '#中国风歌曲'; return 0;;
            古风歌曲:3) printf '%s\n' '#古风戏腔'; return 0;;
            英文歌曲:0) printf '%s\n' '#英文歌'; return 0;;
            英文歌曲:1) printf '%s\n' '#欧美金曲'; return 0;;
            英文歌曲:2) printf '%s\n' '#经典英文歌'; return 0;;
            英文歌曲:3) printf '%s\n' '#欧美流行'; return 0;;
            说唱:0) printf '%s\n' '#中文说唱'; return 0;;
            说唱:1) printf '%s\n' '#说唱歌曲'; return 0;;
            说唱:2) printf '%s\n' '#华语嘻哈'; return 0;;
            说唱:3) printf '%s\n' '#中文Rap'; return 0;;
            DJ舞曲:0) printf '%s\n' '#DJ舞曲'; return 0;;
            DJ舞曲:1) printf '%s\n' '#劲爆DJ'; return 0;;
            DJ舞曲:2) printf '%s\n' '#电音舞曲'; return 0;;
            DJ舞曲:3) printf '%s\n' '#高燃嗨歌'; return 0;;
            爵士乐:0) printf '%s\n' '#爵士乐'; return 0;;
            爵士乐:1) printf '%s\n' '#爵士音乐'; return 0;;
            爵士乐:2) printf '%s\n' '#咖啡厅音乐'; return 0;;
            爵士乐:3) printf '%s\n' '#蓝调爵士'; return 0;;
            伤感情歌:0) printf '%s\n' '#伤感情歌'; return 0;;
            伤感情歌:1) printf '%s\n' '#伤感歌曲'; return 0;;
            伤感情歌:2) printf '%s\n' '#抒情情歌'; return 0;;
            伤感情歌:3) printf '%s\n' '#催泪情歌'; return 0;;
            治愈励志:0) printf '%s\n' '#治愈系音乐'; return 0;;
            治愈励志:1) printf '%s\n' '#励志歌曲'; return 0;;
            治愈励志:2) printf '%s\n' '#温暖歌曲'; return 0;;
            治愈励志:3) printf '%s\n' '#正能量歌曲'; return 0;;
            广场舞:0) printf '%s\n' '#广场舞歌曲'; return 0;;
            广场舞:1) printf '%s\n' '#草原歌曲'; return 0;;
            广场舞:2) printf '%s\n' '#凤凰传奇'; return 0;;
            广场舞:3) printf '%s\n' '#热门广场舞'; return 0;;
            红歌民歌:0) printf '%s\n' '#红歌'; return 0;;
            红歌民歌:1) printf '%s\n' '#经典民歌'; return 0;;
            红歌民歌:2) printf '%s\n' '#爱国歌曲'; return 0;;
            红歌民歌:3) printf '%s\n' '#红色经典'; return 0;;
            热门歌曲:0) printf '%s\n' '#抖音热歌'; return 0;;
            热门歌曲:1) printf '%s\n' '#热门歌曲'; return 0;;
            热门歌曲:2) printf '%s\n' '#热歌榜'; return 0;;
            热门歌曲:3) printf '%s\n' '#华语热歌'; return 0;;
            热门歌曲:4) printf '%s\n' '#KTV必点金曲'; return 0;;
            热门歌曲:5) printf '%s\n' '#新歌推荐'; return 0;;
            热门歌曲:6) printf '%s\n' '#爆火神曲'; return 0;;
            热门歌曲:7) printf '%s\n' '#流行热歌'; return 0;;
            车载音乐:0) printf '%s\n' '#车载音乐'; return 0;;
            车载音乐:1) printf '%s\n' '#开车听的歌'; return 0;;
            车载音乐:2) printf '%s\n' '#车载金曲'; return 0;;
            车载音乐:3) printf '%s\n' '#动感车载'; return 0;;
            运动健身:0) printf '%s\n' '#运动歌曲'; return 0;;
            运动健身:1) printf '%s\n' '#运动音乐'; return 0;;
            运动健身:2) printf '%s\n' '#健身音乐'; return 0;;
            运动健身:3) printf '%s\n' '#跑步音乐'; return 0;;
            欢快轻松:0) printf '%s\n' '#欢快音乐'; return 0;;
            欢快轻松:1) printf '%s\n' '#甜歌'; return 0;;
            欢快轻松:2) printf '%s\n' '#轻松音乐'; return 0;;
            欢快轻松:3) printf '%s\n' '#学习背景音乐'; return 0;;
            日韩歌曲:0) printf '%s\n' '#日语歌'; return 0;;
            日韩歌曲:1) printf '%s\n' '#动漫歌曲'; return 0;;
            日韩歌曲:2) printf '%s\n' '#韩语歌'; return 0;;
            日韩歌曲:3) printf '%s\n' '#日韩金曲'; return 0;;
            闽南语:0) printf '%s\n' '#闽南语歌曲'; return 0;;
            闽南语:1) printf '%s\n' '#台语金曲'; return 0;;
            闽南语:2) printf '%s\n' '#闽南语老歌'; return 0;;
            闽南语:3) printf '%s\n' '#经典闽南语'; return 0;;
            戏曲:0) printf '%s\n' '#黄梅戏'; return 0;;
            戏曲:1) printf '%s\n' '#京剧'; return 0;;
            戏曲:2) printf '%s\n' '#越剧'; return 0;;
            戏曲:3) printf '%s\n' '#经典戏曲'; return 0;;
        esac
    fi
    if [ "$label" = 儿歌 ] && [ "$src" = bili ]; then
        case "$bucket" in
            0) printf '%s\n' '儿歌 两只老虎 单曲 MV'; return 0;;
            1) printf '%s\n' '儿歌 小星星 单曲 MV'; return 0;;
            2) printf '%s\n' '儿歌 虫儿飞 单曲 原版'; return 0;;
            3) printf '%s\n' '儿歌 蜗牛与黄鹂鸟 单曲'; return 0;;
            4) printf '%s\n' '儿歌 听我说谢谢你 单曲'; return 0;;
            5) printf '%s\n' '儿歌 采蘑菇的小姑娘 单曲'; return 0;;
            6) printf '%s\n' '儿歌 娃哈哈 单曲'; return 0;;
            7) printf '%s\n' '儿歌 拔萝卜 单曲'; return 0;;
            8) printf '%s\n' '儿歌 小兔子乖乖 单曲'; return 0;;
            9) printf '%s\n' '葫芦娃 主题曲 儿歌 单曲'; return 0;;
            10) printf '%s\n' '黑猫警长 主题曲 儿歌 单曲'; return 0;;
            11) printf '%s\n' '宝宝巴士 儿歌 单曲'; return 0;;
        esac
    fi
    case "$label:$bucket" in
        儿歌:0) printf '%s\n' '儿歌 两只老虎 小星星 完整版';;
        儿歌:1) printf '%s\n' '儿歌 数鸭子 拔萝卜 完整版';;
        儿歌:2) printf '%s\n' '儿歌 小兔子乖乖 虫儿飞 完整版';;
        儿歌:3) printf '%s\n' '儿歌 找朋友 粉刷匠 完整版';;
        儿歌:4) printf '%s\n' '儿歌 葫芦娃 黑猫警长 完整版';;
        儿歌:5) printf '%s\n' '儿歌 小燕子 小红帽 完整版';;
        儿歌:6) printf '%s\n' '儿歌 卖报歌 小毛驴 完整版';;
        儿歌:7) printf '%s\n' '儿歌 蓝精灵 蜗牛与黄鹂鸟 完整版';;
        儿歌:8) printf '%s\n' '儿歌 听我说谢谢你 花园种花 完整版';;
        儿歌:9) printf '%s\n' '儿歌 采蘑菇的小姑娘 捉泥鳅 完整版';;
        儿歌:10) printf '%s\n' '儿歌 娃哈哈 上学歌 完整版';;
        儿歌:11) printf '%s\n' '宝宝巴士 贝瓦儿歌 经典儿歌';;
        流行歌曲:0) printf '%s\n' '华语流行歌曲 官方MV 周杰伦 林俊杰';;
        流行歌曲:1) printf '%s\n' '华语流行金曲 原版单曲 邓紫棋 薛之谦';;
        流行歌曲:2) printf '%s\n' '华语热门歌曲 官方MV 毛不易 周深';;
        流行歌曲:3) printf '%s\n' '华语流行歌曲 官方MV 陈奕迅 李荣浩';;
        粤语歌曲:0) printf '%s\n' '#粤语歌 官方MV';;
        粤语歌曲:1) printf '%s\n' '#粤语经典 原版歌曲';;
        粤语歌曲:2) printf '%s\n' '经典港乐 粤语歌曲';;
        粤语歌曲:3) printf '%s\n' '#粤语金曲 完整版';;
        影视歌曲:0) printf '%s\n' '经典影视金曲 主题曲';;
        影视歌曲:1) printf '%s\n' '电视剧主题曲 经典原声';;
        影视歌曲:2) printf '%s\n' '电影主题曲 影视插曲';;
        影视歌曲:3) printf '%s\n' '国漫经典歌曲 影视原声OST';;
        经典老歌:0) printf '%s\n' '华语经典老歌 官方MV';;
        经典老歌:1) printf '%s\n' '怀旧经典金曲 原版';;
        经典老歌:2) printf '%s\n' '80后90后经典老歌 完整版';;
        经典老歌:3) printf '%s\n' '港台经典老歌 官方MV';;
        摇滚乐:0) printf '%s\n' '华语摇滚 官方MV Beyond 许巍';;
        摇滚乐:1) printf '%s\n' '经典摇滚歌曲 原版 伍佰 汪峰';;
        摇滚乐:2) printf '%s\n' '中国摇滚乐队 官方MV 五月天 逃跑计划';;
        摇滚乐:3) printf '%s\n' '华语摇滚金曲 完整版 痛仰 新裤子';;
        轻音乐:0) printf '%s\n' '治愈轻音乐 纯音乐 班得瑞';;
        轻音乐:1) printf '%s\n' '经典钢琴曲 舒缓纯音乐 久石让';;
        轻音乐:2) printf '%s\n' '助眠轻音乐 放松纯音乐 神秘园';;
        轻音乐:3) printf '%s\n' '古筝纯音乐 经典轻音乐 单曲';;
        民谣:0) printf '%s\n' '华语民谣歌曲 官方MV 赵雷 陈粒';;
        民谣:1) printf '%s\n' '校园民谣 经典单曲 朴树 老狼';;
        民谣:2) printf '%s\n' '好听的民谣歌曲 原版 房东的猫 毛不易';;
        民谣:3) printf '%s\n' '华语吉他民谣 完整版 鹿先森 宋冬野';;
        古风歌曲:0) printf '%s\n' '经典古风歌曲 国风音乐';;
        古风歌曲:1) printf '%s\n' '中国风歌曲 古风金曲';;
        古风歌曲:2) printf '%s\n' '古风戏腔歌曲 完整版';;
        古风歌曲:3) printf '%s\n' '国风热门歌曲 原版';;
        英文歌曲:0) printf '%s\n' '经典英文歌曲 欧美金曲';;
        英文歌曲:1) printf '%s\n' '欧美流行歌曲 Official';;
        英文歌曲:2) printf '%s\n' '好听的英文歌 完整版';;
        英文歌曲:3) printf '%s\n' '欧美热门金曲 英文歌';;
        说唱:0) printf '%s\n' '中文说唱 经典说唱歌曲';;
        说唱:1) printf '%s\n' '华语嘻哈 说唱金曲';;
        说唱:2) printf '%s\n' '好听的说唱歌曲 完整版';;
        说唱:3) printf '%s\n' '中文Rap 热门说唱';;
        DJ舞曲:0) printf '%s\n' '劲爆嗨歌 高燃热血歌曲';;
        DJ舞曲:1) printf '%s\n' '车载动感音乐 DJ舞曲';;
        DJ舞曲:2) printf '%s\n' '电音舞曲 动感嗨歌';;
        DJ舞曲:3) printf '%s\n' '高燃电音 劲爆舞曲';;
        爵士乐:0) printf '%s\n' '经典爵士乐 爵士音乐';;
        爵士乐:1) printf '%s\n' '咖啡厅爵士 轻松爵士乐';;
        爵士乐:2) printf '%s\n' '萨克斯爵士 蓝调布鲁斯';;
        爵士乐:3) printf '%s\n' 'R&B爵士 舒缓音乐';;
        伤感情歌:0) printf '%s\n' '经典伤感情歌 完整版';;
        伤感情歌:1) printf '%s\n' '华语抒情情歌 伤感歌曲';;
        伤感情歌:2) printf '%s\n' '催泪伤感歌曲 原版';;
        伤感情歌:3) printf '%s\n' '温柔情歌 经典抒情';;
        治愈励志:0) printf '%s\n' '治愈系歌曲 温暖歌曲';;
        治愈励志:1) printf '%s\n' '经典励志歌曲 正能量';;
        治愈励志:2) printf '%s\n' '阳光青春 励志金曲';;
        治愈励志:3) printf '%s\n' '温暖治愈 华语歌曲';;
        广场舞:0) printf '%s\n' '经典广场舞歌曲 完整版';;
        广场舞:1) printf '%s\n' '草原经典歌曲 广场舞';;
        广场舞:2) printf '%s\n' '凤凰传奇 广场舞金曲';;
        广场舞:3) printf '%s\n' '热门广场舞 民族舞曲';;
        红歌民歌:0) printf '%s\n' '经典红歌 爱国歌曲';;
        红歌民歌:1) printf '%s\n' '经典民歌 民族歌曲';;
        红歌民歌:2) printf '%s\n' '红色经典歌曲 完整版';;
        红歌民歌:3) printf '%s\n' '经典军歌 民歌金曲';;
        热门歌曲:0) printf '%s\n' '华语热门歌曲 官方MV 完整版';;
        热门歌曲:1) printf '%s\n' '抖音热门歌曲 爆火神曲 原版';;
        热门歌曲:2) printf '%s\n' '最新华语热门金曲 官方MV';;
        热门歌曲:3) printf '%s\n' '全网爆火网络热歌 完整版';;
        热门歌曲:4) printf '%s\n' 'KTV必点华语金曲 官方MV';;
        热门歌曲:5) printf '%s\n' '华语热歌榜 流行金曲 原版';;
        热门歌曲:6) printf '%s\n' '热门华语单曲 周杰伦 林俊杰 邓紫棋';;
        热门歌曲:7) printf '%s\n' '热门华语单曲 陈奕迅 薛之谦 毛不易 周深';;
        车载音乐:0) printf '%s\n' '车载音乐 华语动感歌曲 完整版';;
        车载音乐:1) printf '%s\n' '开车听的歌 经典车载金曲';;
        车载音乐:2) printf '%s\n' '自驾游公路音乐 动感流行';;
        车载音乐:3) printf '%s\n' '车载劲爆金曲 高品质单曲';;
        运动健身:0) printf '%s\n' '#运动歌曲 完整版';;
        运动健身:1) printf '%s\n' '#健身音乐 单曲';;
        运动健身:2) printf '%s\n' '#跑步音乐 高燃单曲';;
        运动健身:3) printf '%s\n' '运动健身歌曲 燃脂战歌';;
        欢快轻松:0) printf '%s\n' '欢快轻松歌曲 甜蜜情歌 完整版';;
        欢快轻松:1) printf '%s\n' '开心快乐的歌 轻快华语流行';;
        欢快轻松:2) printf '%s\n' '浪漫告白甜歌 温柔轻快单曲';;
        欢快轻松:3) printf '%s\n' '学习工作背景音乐 轻松惬意歌曲';;
        日韩歌曲:0) printf '%s\n' '经典日文歌曲 日语金曲 官方MV';;
        日韩歌曲:1) printf '%s\n' '动漫经典主题曲 日语歌曲 完整版';;
        日韩歌曲:2) printf '%s\n' '热门韩语歌曲 KPOP 官方MV';;
        日韩歌曲:3) printf '%s\n' '经典韩剧OST 韩国热门歌曲';;
        闽南语:0) printf '%s\n' '经典闽南语歌曲 爱拼才会赢 完整版';;
        闽南语:1) printf '%s\n' '热门台语金曲 浪子回头 茄子蛋';;
        闽南语:2) printf '%s\n' '闽南语老歌 世界第一等 伍佰';;
        闽南语:3) printf '%s\n' '经典台湾闽南语歌曲 完整版';;
        戏曲:0) printf '%s\n' '#黄梅戏 完整版';;
        戏曲:1) printf '%s\n' '#京剧 名段唱段';;
        戏曲:2) printf '%s\n' '#越剧 名段戏曲';;
        戏曲:3) printf '%s\n' '#豫剧 经典戏曲';;
        *)
            case "$label" in
                *主题曲|*插曲)
                    printf '%s\n' "$(printf '%s' "$label" | sed -e 's/^电视剧//' -e 's/^电影//' -e 's/的主题曲$/ 主题曲/' -e 's/的插曲$/ 插曲/')";;
                *)
                    printf '%s\n' "$label 完整版";;
            esac;;
    esac
}

music_cache_category_rows() (
    local category="$1" mode="${2:-bili_only}" seed recent_urls= index cur_row
    [ -s "$bili_track_cache" ] && [ -n "$category" ] || return 1
    seed=$(music_random_seed 2>/dev/null) || seed=23
    if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
        recent_urls=$(head -n 16 "$state_dir/last-mixed-pick" | cut -f1 | tr '\n' ' ')
    fi
    if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
        case "$index" in [1-9]|[1-9][0-9]|100)
            cur_row=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || cur_row=
            [ -z "$cur_row" ] || recent_urls="$recent_urls $(printf '%s\n' "$cur_row" | cut -f1)"
        ;; esac
    fi
    LX06_CAT="cat:$category" LX06_MODE="$mode" LX06_RECENT_URLS=" $recent_urls " awk -F '\t' -v seed="$seed" '
        function push_row(prov, row, url) {
            if (index(ENVIRON["LX06_RECENT_URLS"], " " url " ") > 0) {
                if (prov == "pri") pdep[++pdn] = row; else sdep[++sdn] = row
            } else {
                if (prov == "pri") pri[++pn] = row; else sec[++sn] = row
            }
        }
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 48271) % 2147483647
                j = int(st / 2147483647 * i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF == 7 && $3 == ENVIRON["LX06_CAT"] && ($6 + 0) >= 45000 {
            m = ENVIRON["LX06_MODE"]
            if ($4 == "bili" && $5 ~ /^BV[A-Za-z0-9]{10}(:[0-9]+)?$/) {
                if (m == "douyin_only") next
                bv = $5; sub(/:.*/, "", bv)
                cid = ""; if (index($5, ":") > 0) { cid = $5; sub(/^[^:]*:/, "", cid) }
                url = "bilibili:" bv
                row = url "\t" $6 "\t哔哩哔哩\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t" cid
                push_row((m == "douyin_first") ? "sec" : "pri", row, url)
            } else if ($4 == "douyin-aac" && $5 ~ /^[0-9]+$/) {
                if (m == "bili_only") next
                url = "douyin-aac:" $5
                row = url "\t" $6 "\t抖音\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t0"
                push_row((m == "douyin_first" || m == "douyin_only") ? "pri" : "sec", row, url)
            }
        }
        END {
            if (pn + sn + pdn + sdn < 1) exit 1
            st = seed + 7
            st = shuf(pri, pn, st)
            st = shuf(sec, sn, st)
            st = shuf(pdep, pdn, st)
            st = shuf(sdep, sdn, st)
            out = 0
            for (i = 1; i <= pn && out < 16; i++) { print pri[i]; out++ }
            for (i = 1; i <= sn && out < 16; i++) { print sec[i]; out++ }
            for (i = 1; i <= pdn && out < 16; i++) { print pdep[i]; out++ }
            for (i = 1; i <= sdn && out < 16; i++) { print sdep[i]; out++ }
        }
    ' "$bili_track_cache"
)

bili_catalog() {
    local page="${1:-}" mode="$scope" title="$selection" singer="$artist" query rows b_num_q b_num_vars b_alts= b_page_num de_q
    case "$page" in ''|*[!0-9]*) b_page_num=1;; *) b_page_num=$page;; esac
    case "$mode" in
      song)
        title=${music_title:-${selection#*的}}
        b_num_vars=$(music_numeral_variants_clean "$title")
        b_num_q=$(printf '%s\n' "$b_num_vars" | tr '\n' ' ' | sed -e 's/  */ /g' -e 's/^ //' -e 's/ $//')
        query="${singer:+$singer }${b_num_q:-$title}${music_album:+ $music_album}"
        case "$title" in
            *的*)
                de_q=$(music_de_to_space "$title")
                query=$(music_append_unique_tokens "$query" "$de_q")
                [ -z "$de_q" ] || b_alts="search|${de_q}|";;
        esac
        case "$singer:$title" in
            周杰伦:风|周杰伦:風|周杰倫:风|周杰倫:風)
                query=$(music_append_unique_tokens "$query" 枫)
                b_alts="${b_alts:+$b_alts$newline}song|枫|${singer}";;
            孙燕姿:意见|孫燕姿:意見|孫燕姿:意见|孙燕姿:意見)
                query=$(music_append_unique_tokens "$query" 遇见)
                b_alts="${b_alts:+$b_alts$newline}song|遇见|${singer}";;
            张学友:一路上牛你|張學友:一路上牛你)
                query=$(music_append_unique_tokens "$query" 一路上有你)
                b_alts="${b_alts:+$b_alts$newline}song|一路上有你|${singer}";;
        esac
        query=$(music_with_full_suffix "$query");;
      search)
        b_num_vars=$(music_numeral_variants_clean "$title")
        b_num_q=$(printf '%s\n' "$b_num_vars" | tr '\n' ' ' | sed -e 's/  */ /g' -e 's/^ //' -e 's/ $//')
        query="${b_num_q:-$title}${music_album:+ $music_album}"
        case "$title" in
            *的*)
                de_q=$(music_de_to_space "$title")
                query=$(music_append_unique_tokens "$query" "$de_q")
                [ -z "$de_q" ] || b_alts="search|${de_q}|";;
        esac
        query=$(music_with_full_suffix "$query");;
      artist)
        case "$b_page_num" in
            1) query="${singer} 歌曲 完整版";;
            2) query="${singer} 经典歌曲 完整版";;
            3) query="${singer} 热门歌曲 完整版";;
            *) query="${singer} 代表作 完整版";;
        esac;;
      album)
        local alb_q=${music_album:-$selection}
        alb_q=$(printf '%s' "$alb_q" | sed -e 's/^专辑//' -e 's/专辑$//')
        mode=search
        title=$alb_q
        if [ -n "$singer" ]; then
            case "$b_page_num" in
                1) query="$singer $alb_q";;
                2) query="$singer $alb_q 专辑";;
                *) query="$singer $alb_q 歌曲";;
            esac
        else
            query="$alb_q 专辑"
        fi
        case "$alb_q" in
            *的*) query=$(music_append_unique_tokens "$query" "$(music_de_to_space "$alb_q")");;
        esac
        query=$(music_with_full_suffix "$query");;
      random) query='官方MV 流行歌曲 完整版';;
      chart)
        case "$selection" in *抖音*) query='抖音热门歌曲 完整版';; *) query=$(music_with_full_suffix "$selection");; esac;;
      theme)
        title=${selection:-${request_text#播放}}
        local cat_bcount cat_bidx
        cat_bcount=$(music_category_bucket_count "$title")
        if [ -n "$page" ]; then
            cat_bidx=$(( (page - 1) % cat_bcount ))
            query=$(music_category_query "$title" "$cat_bidx" bili)
            page=$(( ((page - 1) / cat_bcount) + 1 ))
        else
            cat_bidx=$(music_random_seed 2>/dev/null || printf 0)
            cat_bidx=$((cat_bidx % cat_bcount))
            query=$(music_category_query "$title" "$cat_bidx" bili)
        fi;;
      *) return 0;;
    esac
    # Strictly ONE HTTP search request per bili_catalog call (0 secondary retries, 0 pagelist probing!).
    if [ -n "$page" ]; then
        bili_alt_search_title="$b_alts" bili_search "page-$mode" "$query" "$title" "$singer" "$page"
        return $?
    fi
    bili_alt_search_title="$b_alts" bili_search "$mode" "$query" "$title" "$singer"
}

music_random_seed() {
    local uuid hex
    IFS= read -r uuid </proc/sys/kernel/random/uuid || return 1
    hex=${uuid%%-*}
    case "$hex" in ????????) ;; *) return 1;; esac
    case "$hex" in *[!0-9a-f]*) return 1;; esac
    printf '%s\n' "$((0x$hex & 65535))"
}

# Discover only metadata here. Each selected track is probed on playback.
bili_mixed_catalog() {
    local seed recent= index current= count=0 query page rows= mixed= result step bucket protect=0
    seed=$(music_random_seed) || return 1
    if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
        recent=$(head -n 15 "$state_dir/last-mixed-pick")
    fi
    if [ -n "$recent" ]; then
        protect=$(printf '%s\n' "$recent" | wc -l)
    fi
    if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
        case "$index" in [1-9]|[1-9][0-9]|100) current=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || current=;; esac
    fi
    if [ -n "$current" ]; then
        recent=$current${recent:+$newline$recent}
        protect=$((protect+1))
    fi
    [ "$protect" -le 16 ] || protect=16
    local bcount=4
    [ "$scope" != theme ] || bcount=$(music_category_bucket_count "$selection")
    for step in 0 1; do
        public_network_allowed || return 5
        ! bili_in_cooldown || break
        bucket=$(((seed + step) % bcount))
        page=1
        case "$scope:$selection:$bucket" in
            theme:*)
                query=$(music_category_query "$selection" "$bucket" bili);;
            random:*:0) query='华语流行歌曲 官方MV';;
            random:*:1) query='经典流行歌曲 官方MV';;
            random:*:2) query='港台经典歌曲 官方MV';;
            random:*:3) query='华语热门歌曲 原版MV';;
            chart:*抖音*:0) query='抖音热门歌曲 原版 MV';;
            chart:*抖音*:1) query='抖音热歌 官方MV';;
            chart:*抖音*:2) query='抖音神曲 原版单曲';;
            chart:*抖音*:3) query='抖音热门音乐 高音质 单曲';;
            chart:*) query="$selection 官方MV"; page=$((step + 1));;
        esac
        result=0
        if [ "$scope" = theme ] && [ "$selection" = 儿歌 ]; then
            page=$(bili_search page-theme "$query" "$selection" '') || result=$?
        else
            page=$(bili_search "page-$scope" "$query" "$selection" '' "$page") || result=$?
        fi
        [ "$result" != 5 ] || return 5
        [ "$result" = 0 ] && [ -n "$page" ] || continue
        rows=${rows:+$rows$newline}$page
        mixed=$(printf '%s\n' "$rows" | bili_parser --mix "$seed" "$recent" "$protect") || continue
        [ -n "$mixed" ] || continue
        count=$(printf '%s\n' "$mixed" | wc -l)
        [ "$count" -ge 1 ] && break
    done
    if [ "$count" -ge 1 ]; then
        printf '%s\n' "$mixed"
        return 0
    fi
    if [ "$scope" != theme ]; then
        local fallback
        if fallback=$(bili_cache_random_rows); then
            printf '%s\n' "$fallback" | bili_sanitize_queue_rows
            return 0
        fi
    else
        local cat_fb
        if cat_fb=$(music_cache_category_rows "$selection" "$(music_source_priority_mode 2>/dev/null || printf bili_only)"); then
            printf '%s\n' "$cat_fb" | bili_sanitize_queue_rows
            return 0
        fi
    fi
    [ "$count" -lt 1 ] || printf '%s\n' "$mixed"
}

bili_cdn_url() {
    local path host
    case "$1" in https://*/*) ;; *) return 1;; esac
    case "$1" in *[[:space:]]*|*'"'*|*'\'*) return 1;; esac
    path=${1#https://}; host=${path%%/*}
    case "$host" in *[!A-Za-z0-9.-]*) return 1;; *.bilivideo.com) return 0;; *) return 1;; esac
}

bili_resolve_audio() {
    local bv="$1" expected="$2" mode="${3:-}" hint_cid="${4:-}" reply cid= used_hint=0 duration wanted candidates audio item rc bitrate out
    bili_id "$bv" || return 1
    if [ -z "$hint_cid" ]; then
        hint_cid=$(bili_cache_cid_for_bv "$bv" 2>/dev/null) || hint_cid=
    fi
    case "$hint_cid" in
        ''|*[!0-9]*) hint_cid=;;
        *) cid=$hint_cid; used_hint=1;;
    esac
    if [ -z "$cid" ]; then
        # Only the single audio part is needed. Video detail can contain a large
        # related-video collection and exceed the bounded API response budget.
        reply=$(bili_api x/player/pagelist --data-urlencode "bvid=$bv") || {
            rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
        [ "${#reply}" -le 131072 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" = 0 ] || return 1
        [ "$(get "$reply" '@.data[0].page' 2>/dev/null)" = 1 ] || return 1
        if get "$reply" '@.data[1]' >/dev/null 2>&1; then return 1; fi
        cid=$(get "$reply" '@.data[0].cid' 2>/dev/null) || return 1
        case "$cid" in ''|*[!0-9]*) return 1;; esac
    fi
    [ "${public_live_lane:-0}" != 1 ] || music_trace pcm-video-ready
    reply=$(bili_api x/player/playurl --data-urlencode "bvid=$bv" --data-urlencode "cid=$cid" \
        --data-urlencode fnval=16 --data-urlencode qn=16 --data-urlencode fourk=0) || {
        rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
    if [ "$used_hint" = 1 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" != 0 ]; then
        # Cached CID may have changed; fall back to pagelist once.
        reply=$(bili_api x/player/pagelist --data-urlencode "bvid=$bv") || {
            rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
        [ "${#reply}" -le 131072 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" = 0 ] || return 1
        [ "$(get "$reply" '@.data[0].page' 2>/dev/null)" = 1 ] || return 1
        if get "$reply" '@.data[1]' >/dev/null 2>&1; then return 1; fi
        cid=$(get "$reply" '@.data[0].cid' 2>/dev/null) || return 1
        case "$cid" in ''|*[!0-9]*) return 1;; esac
        reply=$(bili_api x/player/playurl --data-urlencode "bvid=$bv" --data-urlencode "cid=$cid" \
            --data-urlencode fnval=16 --data-urlencode qn=16 --data-urlencode fourk=0) || {
            rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
    fi
    printf '%s %s\n' "$bv" "$cid" >"$state_dir/last-resolved-cid" 2>/dev/null || :
    [ "${public_live_lane:-0}" != 1 ] || music_trace pcm-playurl-ready
    if [ "$mode" = rate ]; then
        printf '%s' "$reply" | bili_parser --audio-rate "$expected"
        return "$?"
    fi
    rc=0
    printf '%s' "$reply" | bili_parser --audio "$expected" ${public_preferred_bitrate:+"$public_preferred_bitrate"} || rc=$?
    # Exit 2 indicates a catalog binary from before the native metadata mode.
    if [ "$rc" != 2 ]; then return "$rc"; fi
    # Older catalog binaries do not implement the optional quality preference.
    [ -z "${public_preferred_bitrate:-}" ] || return 10
    [ "${#reply}" -le 131072 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" = 0 ] || return 1
    case "$(get "$reply" '@.data.is_preview' 2>/dev/null || :)" in 0|false|'') ;; *) return 1;; esac
    duration=$(get "$reply" '@.data.timelength' 2>/dev/null) || return 1
    case "$duration" in ''|*[!0-9]*) return 1;; esac
    [ "${#duration}" -le 7 ] && public_duration_matches "$duration" "$expected" '' || return 1
    candidates=$(get "$reply" '@.data.dash.audio[*]' 2>/dev/null) || return 1
    # Compatibility path for older helpers. The bundled catalog sorts by rate.
    for wanted in 30280 30232 30216; do
        printf '%s\n' "$candidates" | while IFS= read -r audio; do
            [ "$(get "$audio" '@.id' 2>/dev/null)" = "$wanted" ] &&
                [ "$(get "$audio" '@.codecs' 2>/dev/null)" = mp4a.40.2 ] || continue
            bitrate=$(get "$audio" '@.bandwidth' 2>/dev/null || :)
            case "$bitrate" in ''|*[!0-9]*) continue;; esac
            [ "$bitrate" -gt 0 ] || continue
            { get "$audio" '@.baseUrl' 2>/dev/null || get "$audio" '@.base_url' 2>/dev/null || :;
              get "$audio" '@.backupUrl[*]' 2>/dev/null || get "$audio" '@.backup_url[*]' 2>/dev/null || :;
            } | head -n 2 | while IFS= read -r item; do
                bili_cdn_url "$item" || continue
                [ "${#item}" -gt 4096 ] || printf '%s\n' "$item"
            done
            break
        done
    done
}

bili_download_audio() (
    local bv="$1" file="$2" limit="$3" addresses="$4" deadline="$5" address bytes kind budget result limited=0
    ulimit -f "$((limit / 512))" || exit 1
    while IFS= read -r address; do
            bili_cdn_url "$address" || continue
            budget=$(uptime_seconds) || exit 1
            budget=$((deadline - budget))
            [ "$budget" -gt 0 ] || break
            [ "$budget" -le 8 ] || budget=8
            public_network_allowed || exit 5
            # The CDN receives the page Referer, never the account cookie.
            result=0
            printf 'url = "%s"\n' "$address" | curl -qfsS --config - --proto '=https' --connect-timeout 3 --max-time "$budget" \
                -A 'Mozilla/5.0' -e "https://www.bilibili.com/video/$bv/" --max-filesize "$limit" -o "$file" 2>/dev/null || result=$?
            if [ "$result" = 0 ] &&
                bytes=$(wc -c <"$file") && [ "$bytes" -ge 50000 ] && [ "$bytes" -le "$limit" ] &&
                kind=$(dd if="$file" bs=1 skip=4 count=4 2>/dev/null) && [ "$kind" = ftyp ]; then
                exit 0
            fi
            if [ "$result" = 63 ] ||
               { [ "$result" = 23 ] && bytes=$(wc -c <"$file") && [ "$bytes" -ge "$((limit - 512))" ]; }; then
                limited=1
            fi
            # Drop partial bytes before opening another connection. Keep the
            # mktemp pathname allocated and let the owner unlink it on exit.
            : >"$file" || exit 1
    done <<EOF
$addresses
EOF
    [ "$limited" = 0 ] || exit 3
    exit 1
)

# The four small records are private to /tmp and serialized by network.lock.
# Reuse a resolved address for an adjacent track, then resolve again on expiry.
bili_cached_sources() (
    local path id duration expires now
    [ "${public_live_lane:-0}" != 1 ] && [ -z "${public_preferred_bitrate:-}" ] || return 1
    now=$(uptime_seconds) || return 1
    for path in "$state_dir"/bili-source.[1-4]; do
        [ -f "$path" ] && [ ! -L "$path" ] && [ -O "$path" ] || continue
        exec 6<"$path" || continue
        read -r id duration expires <&6 || continue
        [ "$id:$duration" = "$1:$2" ] || continue
        case "$expires" in ''|*[!0-9]*) continue;; esac
        [ "$now" -lt "$expires" ] || continue
        head -c 24600 <&6
        return
    done
    return 1
)

bili_lookup_sources() {
    local bv="$1" duration="$2" deadline="$3" hint_cid="${4:-}" attempt addresses result now slot
    for attempt in 1 2; do
        public_network_allowed || return 5
        result=0
        addresses=$(bili_resolve_audio "$bv" "$duration" '' "$hint_cid") || result=$?
        if [ "$result" != 0 ]; then
            bili_in_cooldown && return 13
            bili_auth_expired && return 12
        fi
        case "$result" in 5|10) return "$result";; esac
        if [ "$result" = 0 ] && [ -n "$addresses" ]; then
            if [ "${public_fresh_source:-0}" != 1 ] && [ "${public_live_lane:-0}" != 1 ] &&
               [ -z "${public_preferred_bitrate:-}" ] &&
               now=$(uptime_seconds) && public_network_allowed; then
                if { printf '%s %s %s\n' "$bv" "$duration" "$((now + 600))"; printf '%s\n' "$addresses"; } \
                     >"$state_dir/bili-source.new"; then
                    for slot in 4 3 2; do
                        [ ! -f "$state_dir/bili-source.$((slot-1))" ] ||
                            mv -f "$state_dir/bili-source.$((slot-1))" "$state_dir/bili-source.$slot" || :
                    done
                    mv -f "$state_dir/bili-source.new" "$state_dir/bili-source.1" || :
                fi
            fi
            printf '%s\n' "$addresses"
            return
        fi
        [ "$result" = 2 ] && [ "$attempt" = 1 ] && [ "$(uptime_seconds)" -lt "$deadline" ] || return 1
        music_trace resolve-retry
    done
}

bili_fetch_audio() (
    local bv="$1" expected="$2" file="$3" limit="$4" cached="${5:-}" deadline addresses result
    deadline=$(uptime_seconds) || return 1
    deadline=$((deadline + 15))
    if [ -z "$cached" ]; then
        cached=$(bili_cached_sources "$bv" "$expected") || cached=
    fi
    if [ -n "$cached" ]; then
        music_trace source-reused
        result=0
        bili_download_audio "$bv" "$file" "$limit" "$cached" "$deadline" || result=$?
        case "$result" in 0|3|5) return "$result";; esac
    fi
    addresses=$(bili_lookup_sources "$bv" "$expected" "$deadline") || return "$?"
    bili_download_audio "$bv" "$file" "$limit" "$addresses" "$deadline"
)

bili_login_status() {
    local message dy_msg saved values
    if bili_account_ready; then
        if bili_auth_expired; then
            message='哔哩哔哩：登录已过期，请重新扫码登录'
        elif bili_in_cooldown; then
            message='哔哩哔哩：已扫码登录（风控冷却中，自动用抖音兜底）'
        else
            message='哔哩哔哩：已扫码登录'
        fi
    else
        message='哔哩哔哩：未登录（请点下方扫码）'
    fi
    if douyin_account_ready; then
        if douyin_auth_expired; then
            dy_msg='抖音：登录已过期，请用小爱-抖音登录工具重新登录'
        elif douyin_in_cooldown; then
            dy_msg='抖音：已保存登录（风控冷却中，自动用B站兜底）'
        else
            dy_msg='抖音：已保存登录'
        fi
    else
        dy_msg='抖音：未登录（请用小爱-抖音登录工具）'
    fi
    local sc_cnt=0 sp_cnt=0
    [ ! -r "$bili_track_cache" ] || sc_cnt=$(wc -l <"$bili_track_cache" 2>/dev/null || printf 0)
    [ ! -r "$story_played_log" ] || sp_cnt=$(wc -l <"$story_played_log" 2>/dev/null || printf 0)
    message="$message ｜ $dy_msg ｜ 故事缓存 ${sc_cnt} 个 / 已听 ${sp_cnt} 个"
    saved=$(/usr/lib/lx06/script-settings show "$installed_script") || return 1
    values=$(get "$saved" '@.values') || return 1
    case "$values" in '{'*'}') printf '{"message":"%s","values":%s}\n' "$message" "$values";; *) return 1;; esac
}

music_channel_rules_valid() {
    local binary
    binary=$(public_pcm_binary) || return 1
    printf '%s' "$1" | "$binary" --validate-channels
}

public_duration_matches() {
    local actual="$1" expected="$2" tolerance=2500
    # The stock decoder can estimate VBR durations imprecisely. Allow a modest
    # difference when the complete file matches the HTTPS Archive manifest.
    if [ -n "$3" ] && [ "$((expected / 10))" -gt "$tolerance" ]; then tolerance=$((expected / 10)); fi
    [ "$actual" -gt 0 ] && [ "$actual" -ge "$((expected - tolerance))" ] &&
        [ "$actual" -le "$((expected + tolerance))" ]
}

# One bounded timestamp per observation. Never pass speech, media IDs,
# URLs, account data, or other caller-controlled fields to this function.
music_trace() {
    local tick
    case "$1" in
        official-play|mcp-play|official-next|mcp-next|request|replacement-ready|replacement-budget-release|replacement-early-release|replacement-stopped|skip|catalog-start|catalog-found|catalog-empty|catalog-ready|catalog-failed|guard-wait|guard-refused|guard-ready|refill-dialog|refill-owned|download-low-ram|download-low-tmp|download-ready|download-done|download-failed|prepared-ready|prepared-used|prepare-refused|submitted|progress|queue-published|slot-released|pending-released|stock-gain-held|stock-gain-released) ;;
        worker-request|worker-running|worker-launch-timeout|worker-entry|worker-admitted|worker-rejected|worker-return|worker-error|worker-signal) ;;
        catalog-published|catalog-merge-failed|catalog-single-track|catalog-search-failed|catalog-publication-deferred|catalog-transport-failed|catalog-response-rejected|catalog-search-retry|refill-eof-single-track|refill-stream-failed) ;;
        resolve-retry|download-budget-exceeded|mode-applied|refill-rebased|source-reused|source-prepared|pcm-low-memory|refill-memory-retry|skip-title-ready|skip-speech-start|skip-speech-end|pcm-prepare-start|pcm-prepare-ready) ;;
        pcm-memory-wait|pcm-memory-ready|pcm-memory-deferred|pcm-memory-resumed|pcm-memory-expired) ;;
        catalog-speech-correction|catalog-source-alternatives|queue-source-replaced|catalog-numeric-variants) ;;
        *) return 0;;
    esac
    read -r tick _ </proc/uptime || return 0
    printf '%s\n' "$tick" >"$state_dir/trace-$1" || :
}

public_download_limit() {
    local memory available swap_free reserve="$public_audio_reserve_kb" limit tmp_free
    memory=$(awk '$1 == "MemAvailable:" {available=$2} $1 == "SwapFree:" {swap=$2} END {print available, swap}' /proc/meminfo) || return 1
    read -r available swap_free <<EOF
$memory
EOF
    case "$available:$swap_free" in *[!0-9:]*|:*|*:) return 1;; esac
    # With little swap left, leave additional physical RAM for allocations
    # that can arrive while curl and the stock player are both active.
    [ "$swap_free" -ge 1024 ] || reserve=$((reserve + 8192))
    limit=$(((available - reserve) * 1024))
    [ "$limit" -ge 262144 ] || { music_trace download-low-ram; return 1; }
    tmp_free=$(df -Pk "$state_dir" | awk 'NR == 2 {print $4}') || return 1
    case "$tmp_free" in ''|*[!0-9]*) return 1;; esac
    # Keep room for dialogue scratch files on the same filesystem.
    if [ "$((tmp_free - 2048))" -lt "$((limit / 1024))" ]; then limit=$(((tmp_free - 2048) * 1024)); fi
    [ "$limit" -ge 262144 ] || { music_trace download-low-tmp; return 1; }
    printf '%s\n' "$limit"
}

public_clear_slot() {
    local file="$state_dir/public-$1.mp3"
    if [ -d "$state_dir/public-$1.pcm" ]; then public_pcm_remove "$1" || return 1; fi
    rm -f "$file" "$file.ready" "$file.headers" "$state_dir/public-$1.m4a"
}

public_pcm_binary() (
    local root path
    if root=$(music_provider_release 2>/dev/null) && [ -x "$root/music-pcm" ] && [ -f "$root/music-pcm" ] && [ ! -L "$root/music-pcm" ] && [ -O "$root/music-pcm" ]; then
        printf '%s\n' "$root/music-pcm"
        return 0
    fi
    path=/usr/lib/lx06/music-pcm
    if [ -x "$path" ] && [ -f "$path" ] && [ ! -L "$path" ] && [ -O "$path" ]; then
        printf '%s\n' "$path"
        return 0
    fi
    root=$(installed_music_release) || root="$portable_music_runtime"
    for path in "$root/music-pcm" "$root/bilibili-pcm" "$portable_music_runtime/bilibili-pcm"; do
        [ -x "$path" ] && [ -f "$path" ] && [ ! -L "$path" ] && [ -O "$path" ] || continue
        printf '%s\n' "$path"
        return 0
    done
    return 1
)

# Progress belongs to the decoder for this slot, independent of the native
# media status (which can describe a simultaneous voice reply).
public_pcm_state() {
    case "$1" in a|b) ;; *) return 1;; esac
    public_pcm_state_path "$state_dir/public-$1.pcm"
}

public_pcm_state_path() {
    local dir="$1" extra
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    { read -r pcm_phase pcm_position pcm_tick pcm_pid pcm_duck extra <"$dir/status" &&
      read -r pcm_duration <"$dir/duration"; } 2>/dev/null || return 1
    [ -z "$extra" ] || return 1
    case "$pcm_position:$pcm_tick:$pcm_pid:$pcm_duration" in *[!0-9:]*|:*|*:|*::* ) return 1;; esac
    case "$pcm_phase" in loading|ready|live|done|error) ;; *) return 1;; esac
    case "$pcm_duck" in 0|1) ;; *) return 1;; esac
    [ "$pcm_duration" -gt 0 ] && [ "$pcm_pid" -gt 1 ]
}

public_pcm_reader() {
    public_pcm_reader_path "$state_dir/public-$1.pcm"
}

public_pcm_reader_path() {
    local fd dir="$1"
    public_pcm_state_path "$dir" || return 1
    for fd in /proc/"$pcm_pid"/fd/*; do
        [ "$fd" -ef "$dir" ] && return 0
    done
    return 1
}

public_pcm_remove() {
    case "$1" in a|b) ;; *) return 1;; esac
    public_pcm_remove_path "$state_dir/public-$1.pcm"
}

public_pcm_remove_path() {
    local dir="$1" attempt=0 service services tick underruns queued buffered extra
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    if { read -r service <"$dir/service"; } 2>/dev/null; then
        case "$service" in lx06-bili-pcm-????????) ;; *) return 1;; esac
        case "$service" in *[!a-zA-Z0-9-]*) return 1;; esac
        if ! ubus -t 1 call service delete "{\"name\":\"$service\"}" >/dev/null 2>&1; then
            services=$(ubus -S -t 1 call service list "{\"name\":\"$service\"}") || return 1
            [ "$services" = '{}' ] || return 1
        fi
    fi
    while public_pcm_reader_path "$dir"; do
        attempt=$((attempt + 1))
        if [ "$attempt" -eq 8 ]; then
            kill "$pcm_pid" 2>/dev/null || :
        elif [ "$attempt" -eq 14 ]; then
            kill -9 "$pcm_pid" 2>/dev/null || :
        elif [ "$attempt" -ge 18 ]; then
            return 1
        fi
        sleep 0.05
    done
    if { read -r tick underruns queued buffered extra <"$dir/underruns"; } 2>/dev/null && [ -z "$extra" ]; then
        case "$tick:$underruns:${queued:-0}:${buffered:-0}" in *[!0-9:]*|:*|*::*|*:) ;; *)
            printf '%s %s %s %s\n' "$tick" "$underruns" "${queued:-0}" "${buffered:-0}" >"$state_dir/last-pcm-underrun" || :;;
        esac
    fi
    if { read -r tick queued buffered extra <"$dir/underrun-timing"; } 2>/dev/null && [ -z "$extra" ]; then
        case "$tick:$queued:$buffered" in *[!0-9:]*|:*|*::*|*:) ;; *)
            printf '%s %s %s\n' "$tick" "$queued" "$buffered" >"$state_dir/last-pcm-underrun-timing" || :;;
        esac
    fi
    # Persist learned full-track EBU-R128 integrated RMS for constant ReplayGain on future plays
    local tid lrms ldb=/data/lx06/music-accounts/loudness.tsv
    if { read -r tid <"$dir/track-id"; } 2>/dev/null && { read -r lrms <"$dir/loudness"; } 2>/dev/null; then
        case "$tid" in
            ''|*[!a-zA-Z0-9_.:-]*) ;;
            *) case "$lrms" in ''|*[!0-9]*) ;; *)
                if [ "$lrms" -ge 500 ] && [ "$lrms" -le 32768 ]; then
                    mkdir -p /data/lx06/music-accounts 2>/dev/null || :
                    [ -f "$ldb" ] || : >"$ldb" 2>/dev/null || :
                    awk -F '\t' -v k="$tid" -v v="$lrms" '
                        $1 != k && NF == 2 { a[++n] = $0 }
                        END {
                            a[++n] = k "\t" v
                            start = n > 1000 ? n - 999 : 1
                            for (i = start; i <= n; i++) print a[i]
                        }
                    ' "$ldb" 2>/dev/null >"$ldb.new.$$" && mv -f "$ldb.new.$$" "$ldb" 2>/dev/null || rm -f "$ldb.new.$$" 2>/dev/null || :
                fi;;
            esac;;
        esac
    fi
    rm -f "$dir/status" "$dir/status.new" "$dir/origin" "$dir/origin.1" "$dir/origin.2" "$dir/service" "$dir/duration" "$dir/probe-window" "$dir/activate" "$dir/finish" \
        "$dir/audible" "$dir/audible.new" "$dir/lane-stream" "$dir/lane-prefill" \
        "$dir/track-id" "$dir/loudness-in" "$dir/loudness" "$dir/loudness.new" \
        "$dir/underruns" "$dir/underruns.new" "$dir/underrun-timing" "$dir/resume" && rmdir "$dir"
}

public_pcm_launch() {
    local dir="$1" path="$2" service="$3" request
    . /usr/share/libubox/jshn.sh
    json_init
    json_add_string name "$service"
    json_add_object instances
    json_add_object audio
    json_add_array command
    json_add_string '' "$path"
    json_add_string '' "$dir"
    json_add_string '' "$state_dir"
    json_close_array
    json_close_object
    json_close_object
    request=$(json_dump) || return 1
    ubus -t 1 call service set "$request" >/dev/null
}

public_pcm_memory_available() {
    awk '
        /^MemAvailable:/ { available=$2 }
        /^MemFree:/ { free=$2 }
        /^CmaFree:/ { cma=$2 }
        /^SwapFree:/ { swap=$2 }
        END {
            # Keep physical non-CMA headroom for kernel stacks while allowing
            # smooth concurrent streaming + voice dialogue backed by zram.
            if (free-cma<2560) exit 1
            if (available>=14336 && swap>=2048) exit 0
            if (available>=18432) exit 0
            exit 1
        }
    ' /proc/meminfo
}

public_pcm_wait_memory() {
    local now
    public_pcm_memory_available && return 0
    [ "${public_background:-0}" != 1 ] &&
        [ -n "${public_request:-}${refill_skip:-}" ] || return 3
    now=$(uptime_millis) || return 3
    if [ -z "$memory_deadline" ]; then
        if [ "${LX06_MCP_SESSION:-0}" = 1 ]; then
            memory_deadline=$((now + 500))
        else
            memory_deadline=$((now + 7000))
        fi
    fi
    music_trace pcm-memory-wait
    while [ "$now" -lt "$memory_deadline" ]; do
        public_network_allowed || return 5
        sleep 0.25
        if public_pcm_memory_available; then
            public_network_allowed || return 5
            music_trace pcm-memory-ready
            return 0
        fi
        now=$(uptime_millis) || break
    done
    return 3
}

public_pcm_prepare() {
    local id="$1" duration="$2" dir="$3" binary="$4" hint_cid="${5:-}" addresses address deadline now attempt=0 service waited
    local memory_deadline= memory_result probe_seconds saved
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    probe_seconds=$(get "$saved" '@.values.story_preflight_seconds') || probe_seconds=2
    case "$probe_seconds" in [1-5]) ;; *) probe_seconds=2;; esac
    local is_douyin=0
    case "$id" in
        douyin-aac:*) is_douyin=1;;
        *) bili_id "$id" || return 1;;
    esac
    public_pcm_wait_memory || { memory_result=$?; if [ "$memory_result" = 3 ]; then music_trace pcm-low-memory; music_log "预检暂缓 原因=可用内存不足"; fi; return "$memory_result"; }
    chmod 700 "$state_dir" 2>/dev/null || :
    service="lx06-bili-pcm-${dir##*.}"
    deadline=$(uptime_seconds) || return 1
    if [ "$is_douyin" = 1 ]; then
        addresses=$(douyin_lookup_aac_url "${id#douyin-aac:}") || return 1
    else
        addresses=$(public_fresh_source=1 bili_lookup_sources "$id" "$duration" "$((deadline+8))" "$hint_cid") || return "$?"
    fi
    while IFS= read -r address; do
        if [ "$is_douyin" = 1 ]; then
            douyin_cdn_url "$address" || continue
        else
            bili_cdn_url "$address" || continue
        fi
        public_network_allowed || return 5
        [ "$attempt" -lt 6 ] || break
        attempt=$((attempt + 1))
        if [ -f "$dir/service" ]; then public_pcm_remove_path "$dir" && mkdir -m 700 "$dir" || return 1; fi
        if [ "${public_live_lane:-0}" = 1 ]; then
            : >"$dir/lane-stream"
            if [ -S "$state_dir/pcm-output.sock" ]; then : >"$dir/lane-prefill"; fi
        fi
        printf '%s\n' "$service" >"$dir/service" && printf '%s\n' "$duration" >"$dir/duration" &&
            printf '%s\n' "$probe_seconds" >"$dir/probe-window" &&
            printf '%s\n' "$id" >"$dir/track-id" &&
            (
                cached_rms=
                if [ -s /data/lx06/music-accounts/loudness.tsv ]; then
                    cached_rms=$(awk -F '\t' -v k="$id" '$1==k {v=$2} END{if(v+0>=500 && v+0<=32768) print v}' /data/lx06/music-accounts/loudness.tsv 2>/dev/null || :)
                fi
                if [ -n "$cached_rms" ]; then
                    printf '%s\n' "$cached_rms" >"$dir/loudness-in" || :
                else
                    rm -f "$dir/loudness-in" 2>/dev/null || :
                fi
            ) &&
            if [ "$is_douyin" = 1 ]; then
                printf 'url = "%s"\nreferer = "https://www.douyin.com/"\nuser-agent = "%s"\n' "$address" "$douyin_ua" >"$dir/origin" || return 1
                local dy_alt dy_idx=0
                rm -f "$dir/origin.1" "$dir/origin.2" 2>/dev/null || :
                while IFS= read -r dy_alt; do
                    [ -n "$dy_alt" ] && [ "$dy_alt" != "$address" ] || continue
                    douyin_cdn_url "$dy_alt" || continue
                    dy_idx=$((dy_idx + 1))
                    printf 'url = "%s"\nreferer = "https://www.douyin.com/"\nuser-agent = "%s"\n' "$dy_alt" "$douyin_ua" >"$dir/origin.$dy_idx" || :
                    [ "$dy_idx" -lt 2 ] || break
                done <<DY_ALT_EOF
$addresses
DY_ALT_EOF
            else
                printf 'url = "%s"\nreferer = "https://www.bilibili.com/video/%s/"\nuser-agent = "Mozilla/5.0"\n' "$address" "$id" >"$dir/origin" || return 1
                # Also write up to 2 backup CDN mirrors of the exact same .m4s file for seamless Range failover.
                local base_path alt_addr alt_path alt_idx=0
                base_path=${address%%\?*}; base_path=${base_path##*/}
                rm -f "$dir/origin.1" "$dir/origin.2" 2>/dev/null || :
                while IFS= read -r alt_addr; do
                    [ -n "$alt_addr" ] && [ "$alt_addr" != "$address" ] || continue
                    bili_cdn_url "$alt_addr" || continue
                    alt_path=${alt_addr%%\?*}; alt_path=${alt_path##*/}
                    [ "$alt_path" = "$base_path" ] || continue
                    alt_idx=$((alt_idx + 1))
                    printf 'url = "%s"\nreferer = "https://www.bilibili.com/video/%s/"\nuser-agent = "Mozilla/5.0"\n' "$alt_addr" "$id" >"$dir/origin.$alt_idx" || :
                    [ "$alt_idx" -lt 2 ] || break
                done <<ALT_EOF
$addresses
ALT_EOF
            fi
        public_pcm_wait_memory || { memory_result=$?; if [ "$memory_result" = 3 ]; then music_trace pcm-low-memory; music_log "预检暂缓 原因=可用内存不足"; fi; return "$memory_result"; }
        public_network_allowed || return 5
        [ "${public_live_lane:-0}" != 1 ] || music_trace pcm-stream-launch
        public_pcm_launch "$dir" "$binary" "$service" || :
        if [ "${public_background:-0}" != 1 ]; then
            waited=0
            "$binary" --wait-ready "$dir" "$state_dir" "${public_request:-}" || waited=$?
            case "$waited" in 0) return 0;; 5) return 5;; 2) ;; *) continue;; esac
        fi
        # A previous binary can still play. Fall back to its status file.
        deadline=$(uptime_millis) || return 1
        deadline=$((deadline+probe_seconds*1000))
        while now=$(uptime_millis) && [ "$now" -lt "$deadline" ]; do
            public_network_allowed || return 5
            if public_pcm_state_path "$dir"; then
                [ "$pcm_phase" != error ] || break
                [ "$pcm_phase" != ready ] || return 0
            fi
            sleep 0.05
        done
    done <<EOF
$addresses
EOF
    music_log "音源预检未通过 候选地址数=${attempt:-0} 预检秒数=$probe_seconds 播放器状态=${pcm_phase:-未就绪}"
    if [ "$is_douyin" = 1 ] && [ "${dy_refreshed:-0}" != 1 ]; then
        rm -f "$state_dir/dy-aac-${id#douyin-aac:}" 2>/dev/null || :
        local fresh_addrs
        if fresh_addrs=$(douyin_lookup_aac_url "${id#douyin-aac:}" 1) && [ -n "$fresh_addrs" ]; then
            dy_refreshed=1 public_pcm_prepare "$id" "$duration" "$dir" "$binary" "$hint_cid"
            return "$?"
        fi
    fi
    return 1
}

public_pcm_prepare_job() (
    local attempts=0
    exec 9>&-
    exec 8>"$state_dir/pcm-candidate.lock"
    until flock -n 8; do
        public_network_allowed || return 5
        attempts=$((attempts + 1))
        [ "$attempts" -lt 20 ] || return 5
        sleep 0.1
    done
    public_network_allowed || return 5
    ( public_network public_pcm_prepare "$@" )
)

public_clear_pending() {
    rm -f "$state_dir/pending-slot" "$state_dir/pending-id" "$state_dir/pending-until" "$state_dir/pending-queue" "$state_dir/pending-scope"
}

# Caller owns control.lock. Stop a native player only when it holds one of
# our files. The independent AUX route must not be stopped on a queue change.
public_retire_player() {
    local slot reply
    for slot in a b; do
        if [ ! -d "$state_dir/public-$slot.pcm" ] && public_player_holds_slot "$slot"; then
            reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] && stopped_status || return 1
            public_player_holds_slot "$slot" && return 1
        fi
        public_clear_slot "$slot" || return 1
    done
}

public_teardown_music() {
    stop_refill
    if command -v public_lane_stop >/dev/null 2>&1; then public_lane_stop; fi
    /bin/wakeup.sh --lx06-music-stock release >/dev/null 2>&1 || :
    music_stock_light off || :
    public_clear_pending
    rm -f "$state_dir/owner" "$state_dir/last-batch" "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/public-queue.new" \
        "$state_dir/skip" "$state_dir/mode" "$state_dir/mode.new" "$state_dir/current" "$state_dir/current.new" \
        "$state_dir/ended" "$state_dir/play-request" "$state_dir/skip-result" "$state_dir/skip-result.new" \
        "$state_dir/skip-title" "$state_dir/skip-title.new" "$state_dir/playlist-id" "$state_dir/visited" "$state_dir/history"
    public_clear_prepared
    public_clear_slot a
    public_clear_slot b
    public_clear_idle_scratch
}

public_missing_title() {
    local slot= reply message='暂时没有找到合适的未听儿童故事，请换个故事名或稍后再试。'
    if [ -d "$state_dir/public-a.pcm" ] || [ -d "$state_dir/public-b.pcm" ]; then
        public_clear_slot a && public_clear_slot b || error '没找到这个故事，暂未确认播放器已停止。'
    elif { read -r slot <"$state_dir/public-slot"; } 2>/dev/null; then
        case "$slot" in
            a|b)
                if public_snapshot && public_player_holds_slot "$slot"; then
                    reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] && stopped_status ||
                        error '没找到这个故事，暂未确认播放器已停止。'
                fi;;
        esac
    fi
    public_teardown_music
    flock -u 9
    if [ "$music_entry" = official ]; then
        (
            . /usr/share/libubox/jshn.sh
            json_init
            json_add_string text "$message"
            json_add_int play 1
            json_add_int save 0
            ubus -t 3 call mibrain text_to_speech "$(json_dump)" >/dev/null
        ) || :
    fi
    error "$message"
}

# A downloader owns this temporary file until it reacquires control.lock.
public_drop_stage() {
    [ -z "${public_stage:-}" ] || rm -f "$public_stage"
    public_stage=
}

# Retire scratch from an interrupted job when no playlist or request owns it.
# Take the network lock as well so a remaining curl cannot be using these paths.
public_clear_idle_scratch() (
    [ ! -e "$state_dir/public-slot" ] && [ ! -e "$state_dir/pending-slot" ] &&
        ! public_request_current && ! refill_running || return 0
    exec 7>"$state_dir/network.lock"
    flock -n 7 || return 0
    for scratch in "$state_dir"/pcm.????????; do
        [ ! -d "$scratch" ] || public_pcm_remove_path "$scratch" || :
    done
    rm -f "$state_dir"/story-tail.???????? "$state_dir"/api.?????? "$state_dir"/catalog.???????? \
        "$state_dir"/catalog.????????.out "$state_dir"/refill.???????? "$state_dir"/bili-source.[1-4] \
        "$state_dir"/bili-source.new
    douyin_helper prune-cache "$state_dir" 7200 >/dev/null 2>&1 || :
)

public_read_receipt() {
    { read -r public_receipt _ <"$state_dir/current"; } 2>/dev/null && [ -n "$public_receipt" ]
}

public_lock_refill() {
    local attempts=0
    until flock -n 9; do
        attempts=$((attempts + 1))
        [ "$attempts" -lt 20 ] || return 1
        sleep 0.1
    done
}

public_request_current() {
    local id pid until now ignored
    { read -r id pid until <"$state_dir/play-request"; } 2>/dev/null || return 1
    case "$pid:$until" in *[!0-9:]*|:*|*:) return 1;; esac
    read -r now ignored </proc/uptime || return 1
    [ -n "$id" ] && [ "${now%%.*}" -lt "$until" ] && kill -0 "$pid" 2>/dev/null || return 1
    [ -z "${1:-}" ] || [ "$id" = "$1" ]
}

public_request_begin() {
    local now previous pid until
    verified_old_pid=
    if { read -r previous pid until <"$state_dir/play-request"; } 2>/dev/null &&
        public_foreground_pid "$pid" "$previous"; then
        verified_old_pid=$pid
    fi
    read -r public_request </proc/sys/kernel/random/uuid || return 1
    [ -n "$public_request" ] && now=$(uptime_seconds) || return 1
    public_request_save "$((now + 120))"
}

public_network_allowed() {
    if [ -n "${public_request:-}" ]; then
        public_request_current "$public_request"
    else
        ! public_request_current && { [ "${public_background:-0}" != 1 ] ||
            { [ "${public_catalog_job:-0}" = 1 ] && [ -s "$state_dir/skip" ]; } ||
            ! public_dialog_busy "${public_catalog_job:-0}"; }
    fi
}

# Serialize network allocations. No curl or parser can inherit the control lock.
# Use the command substitution's process for fd isolation. Non-capturing
# calls explicitly provide their own subshell so fd 9 survives in the parent.
public_network() {
    local attempts=0
    exec 9>&-
    exec 7>"$state_dir/network.lock"
    until flock -n 7; do
        public_network_allowed || return 5
        attempts=$((attempts + 1))
        [ "$attempts" -lt 200 ] || return 5
        sleep 0.1
    done
    public_network_allowed || return 5
    "$@"
}

public_download_stage() {
    local limit
    limit=$(public_download_limit) || return 3
    music_trace download-ready
    local result=0
    bili_fetch_audio "$1" "$2" "$3" "$limit" "${4:-}" || result=$?
    case "$result" in
        0) music_trace download-done;;
        3) music_trace download-budget-exceeded;;
        *) music_trace download-failed;;
    esac
    return "$result"
}

# Only the owning queue may use the spare rows. A new request replaces
# this one bounded list under control.lock; a late worker cannot publish it.
media_pool_store() (
    local id="$1" tmp
    [ -n "$id" ] || return 0
    umask 077
    tmp=$(mktemp "$state_dir/.pool.XXXXXX") || return 1
    { printf '%s\n' "$id"; printf '%s\n' "$2" | LC_ALL=C awk -F '\t' '
        NF>=6 && $6=="full" && !seen[$1]++ && n<32 && bytes+length($0)<24576 {
            print; bytes+=length($0)+1; n++
        }'; } >"$tmp" && mv -f "$tmp" "$state_dir/pool" || rm -f "$tmp"
)
media_pool() {
    local id
    [ -n "${playlist_gen:-}" ] && [ -f "$state_dir/pool" ] && [ ! -L "$state_dir/pool" ] || return 1
    ID="$playlist_gen" awk 'NR==1{if($0!=ENVIRON["ID"])exit 1; next} {print}' "$state_dir/pool"
}

public_refill_still_owns() {
    local queue_owner
    { read -r queue_owner <"$state_dir/owner"; } 2>/dev/null && [ "$queue_owner" = story ] &&
        public_read_receipt && [ "$public_receipt" = "$refill_receipt" ]
}

public_read_skip() {
    local receipt request until now action entry ignored
    { read -r receipt request until action entry <"$state_dir/skip"; } 2>/dev/null || return 1
    [ "$receipt" = "$refill_receipt" ] && [ -n "$request" ] || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    read -r now ignored </proc/uptime && [ "${now%%.*}" -lt "$until" ] || return 1
    case "$action" in ''|next) skip_action=next;; previous|replay) skip_action=$action;; *) return 1;; esac
    skip_entry=$entry
    skip_id=$request
}

public_skip_unchanged() {
    local skip_id= skip_action= skip_entry=
    if [ -n "${refill_skip:-}" ]; then
        public_read_skip && [ "$skip_id" = "$refill_skip" ]
    else
        [ ! -e "$state_dir/skip" ]
    fi
}

public_skip_complete() {
    [ -n "${refill_skip:-}" ] || return 0
    printf '%s %s\n' "$refill_skip" "$1" >"$state_dir/skip-result.new" &&
        mv -f "$state_dir/skip-result.new" "$state_dir/skip-result" || :
}

public_wait_skip_result() {
    local wanted="$1" now deadline id outcome title reported=0 generation= active=
    { read -r generation _ <"$state_dir/request-owner"; } 2>/dev/null || generation=
    now=$(uptime_millis) || return 1
    deadline=$((now+22000))
    flock -u 9 || return 1
    while now=$(uptime_millis) && [ "$now" -lt "$deadline" ]; do
        if [ "${LX06_MCP_SKIP_TITLE:-0}" = 1 ] && [ "$reported" = 0 ] &&
           { IFS="$tab" read -r id title <"$state_dir/skip-title"; } 2>/dev/null &&
           [ "$id" = "$wanted" ] && [ -n "$title" ]; then
            printf 'title\t%s\n' "$title"
            reported=1
        fi
        if { read -r id outcome <"$state_dir/skip-result"; } 2>/dev/null && [ "$id" = "$wanted" ]; then
            [ "$outcome" = played ]
            return "$?"
        fi
        # Stop and explicit replacement invalidate the waiting skip.
        # Do not hold a dialogue for the full 8/22 second timeout.
        if [ -n "$generation" ]; then
            { read -r active _ <"$state_dir/request-owner"; } 2>/dev/null || active=
            [ "$active" = "$generation" ] || return 4
        fi
        sleep 0.08
    done
    return 2
}

public_refill_can_commit() {
    public_refill_still_owns || return 1
    ! public_request_current || return 1
    [ ! -e "$state_dir/pending-slot" ] && public_skip_unchanged && ! public_music_switch_waits || return 1
    public_read_mode
    [ "$queue_mode:$queue_resume" = "$refill_mode" ]
}

public_note_exit() {
    # A single bounded record: no song titles, track identifiers or URLs.
    printf '%s %s\n' "$(uptime_seconds)" "$1" >"$state_dir/refill-exit" || :
}

public_pcm_note_finish() {
    local stage code position extra
    { read -r stage code position extra <"$state_dir/public-$1.pcm/finish"; } 2>/dev/null || return 0
    case "$stage" in launch|stream|wait|download|audio|drain) ;; *) return 0;; esac
    case "${code#-}:$position" in *[!0-9:]*|:*|*:) return 0;; esac
    [ -z "$extra" ] || return 0
    printf '%s %s %s %s\n' "$(uptime_millis)" "$stage" "$code" "$position" >"$state_dir/last-pcm-finish" || :
}

public_record_current() {
    local slot="$1" index="$2" file_id
    if [ -d "$state_dir/public-$slot.pcm" ]; then
        public_pcm_state "$slot" && [ "$pcm_phase" = live ] || return 1
        file_id="pcm:$pcm_pid"
    else
    # The stock BusyBox image has ls but does not ship the stat applet.
        file_id=$(LC_ALL=C ls -Lidn "$state_dir/public-$slot.m4a" | awk 'NR==1 && $1 ~ /^[0-9]+$/ && $6 ~ /^[0-9]+$/ && $6+0>0 {print $1 ":" $6}')
    fi
    [ -n "$file_id" ] || return 1
    printf '%s %s %s %s\n' "$public_submission" "$slot" "$index" "$file_id" >"$state_dir/current.new" &&
        mv -f "$state_dir/current.new" "$state_dir/current"
}

# Call after the new track has confirmed progress, with control.lock held.
# Publish ownership before unlinking the old audio; repeat keeps its own slot.
public_commit_slot() {
    local slot="$1" index="$2" retired had_audio=0
    case "$slot" in a) retired=b;; b) retired=a;; *) return 1;; esac
    public_record_current "$slot" "$index" || return 1
    printf '%s\n' "$slot" >"$state_dir/public-slot" || return 1
    public_clear_pending || return 1
    if [ -e "$state_dir/public-$retired.m4a" ] || [ -d "$state_dir/public-$retired.pcm" ]; then had_audio=1; fi
    public_clear_slot "$retired" || return 1
    if [ "$had_audio" = 1 ]; then music_trace slot-released; fi
}

# Call with control.lock held. A TTS handoff, pause, failed query, or
# playing URL may still need the file. Require two stopped snapshots.
public_reclaim_stopped_cache() {
    local info attempt slot="$1" current duck_dir=/tmp/lx06-music-duck active now
    if [ -n "$slot" ]; then
        read -r current <"$state_dir/public-slot" || return 0
        [ "$slot" = "$current" ] || return 0
    fi
    if { read -r active <"$state_dir/public-slot"; } 2>/dev/null && public_pcm_state "$active"; then
        case "$pcm_phase" in
            done|error) ;;
            live)
                now=$(uptime_millis) || return 0
                [ "$((now-pcm_tick))" -ge 8000 ] || return 0
                public_clear_slot "$active" || return 1;;
            *) return 0;;
        esac
    else
      for attempt in 1 2; do
        [ ! -e "$duck_dir/levels" ] && [ ! -e "$duck_dir/stock-levels" ] || return 0
        info=$(status) && player_fields "$info" || return 0
        case "$play_status:$play_type" in 0:|0:3|3:|3:3) ;; *) return 0;; esac
        [ "$attempt" = 2 ] || sleep 0.25
      done
    fi
    [ ! -e "$duck_dir/levels" ] && [ ! -e "$duck_dir/stock-levels" ] || return 0
    public_player_holds_slot a && return 0
    public_player_holds_slot b && return 0
    public_clear_slot a && public_clear_slot b || return 1
    public_clear_pending && public_clear_prepared &&
        rm -f "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/skip" "$state_dir/last-batch" "$state_dir/current" "$state_dir/ended" "$state_dir/playlist-id" "$state_dir/visited" "$state_dir/history"
}

# A timed-out URL submission can outlive its caller. Allow a replacement
# after the recovery window only if the player positively reports idle.
public_expire_pending() {
    local until now pending
    [ -f "$state_dir/pending-slot" ] || return 0
    read -r until <"$state_dir/pending-until" || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(uptime_seconds) || return 1
    [ "$now" -ge "$until" ] || return 1
    if read -r pending <"$state_dir/pending-slot" && [ -d "$state_dir/public-$pending.pcm" ]; then
        public_clear_slot "$pending" && public_clear_pending
        return "$?"
    fi
    public_reclaim_stopped_cache '' || return 1
    [ ! -f "$state_dir/pending-slot" ]
}

# Wait without monopolizing the lock needed by the confirmation worker.
# A newer command invalidates this wait before we touch the player.
public_wait_pending() {
    local deadline now
    [ -f "$state_dir/pending-slot" ] || return 0
    now=$(uptime_seconds) || return 1
    deadline=$((now + $1))
    while public_request_current "$public_request"; do
        public_expire_pending && return 0
        now=$(uptime_seconds) || break
        [ "$now" -lt "$deadline" ] || break
        flock -u 9 || return 1
        sleep 0.25
        public_lock_refill || return 1
    done
    return 1
}

# Called with control.lock held. A stock catalog track has a numeric audio
# ID; our local and direct-URL tracks do not. Reclaim only when the player
# positively identifies a stock track, never on an incomplete status read.
public_reclaim_native_cache() {
    public_snapshot || return 1
    case "$play_status:$play_type" in 1:3|2:3) ;; *) return 1;; esac
    [ -n "$play_id" ] || return 1
    public_player_holds_slot a && return 1
    public_player_holds_slot b && return 1
    public_clear_slot a && public_clear_slot b && public_clear_prepared &&
        rm -f "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/skip" "$state_dir/last-batch" \
            "$state_dir/current" "$state_dir/ended" "$state_dir/playlist-id" "$state_dir/visited" "$state_dir/history"
}

public_player_holds_slot() {
    local slot="$1" file pid fd pids
    case "$slot" in a|b) ;; *) return 1;; esac
    if [ -d "$state_dir/public-$slot.pcm" ]; then
        public_pcm_reader "$slot" && [ "$pcm_phase" = live ]
        return "$?"
    fi
    file="$state_dir/public-$slot.m4a"
    [ -s "$file" ] && [ ! -L "$file" ] || return 1
    pids=$(pidof mediaplayer) || return 1
    for pid in $pids; do
        case "$pid" in ''|*[!0-9]*) continue;; esac
        for fd in /proc/"$pid"/fd/*; do
            [ "$fd" -ef "$file" ] && [ "$(readlink "$fd")" = "$file" ] && return 0
        done
    done
    return 1
}

public_confirm_progress() {
    local info
    if [ -d "$state_dir/public-$1.pcm" ]; then
        public_pcm_reader "$1" && [ "$pcm_phase" = live ] && [ "$pcm_position" -gt 100 ] || return 1
        play_status=1 play_type=3 play_id= play_position=$pcm_position play_duration=$pcm_duration
        return 0
    fi
    info=$(status) && player_fields "$info" || return 1
    [ "$play_status" = 1 ] && [ "$play_type" = 3 ] && [ -z "$play_id" ] || return 1
    # The decoder's duration may differ from the upstream catalog. Require
    # the player to have opened this local file before claiming its progress.
    [ "${play_position:-0}" -gt 100 ] && [ "${play_duration:-0}" -ge "$play_position" ] &&
        public_player_holds_slot "$1"
}

public_pending_matches() {
    local pending id
    { read -r pending <"$state_dir/pending-slot" && [ "$pending" = "$1" ] &&
      read -r id <"$state_dir/pending-id" && [ "$id" = "$2" ]; } 2>/dev/null
}

# Success passes the lock to the caller, which publishes the queue before
# another control can run. Explicit stop remains available while we wait.
public_wait_late() {
    local slot="$1" submission="$3" deadline previous=0 previous_duration= poll_interval=0.5
    [ -z "${refill_skip:-}" ] || poll_interval=0.20
    [ ! -d "$state_dir/public-$slot.pcm" ] || poll_interval=0.10
    [ -n "$submission" ] || return 1
    if [ -n "${4:-}" ]; then
        deadline=$(( $(uptime_seconds) + $4 ))
    else
        { read -r deadline <"$state_dir/pending-until"; } 2>/dev/null || return 1
        case "$deadline" in ''|*[!0-9]*) return 1;; esac
    fi
    while [ "$(uptime_seconds)" -lt "$deadline" ]; do
        sleep "$poll_interval"
        flock -n 9 || continue
        if ! public_pending_matches "$slot" "$submission"; then
            flock -u 9
            return 1
        fi
        if public_confirm_progress "$slot"; then
            if [ "$previous" -gt 0 ] && [ "$previous_duration" = "$play_duration" ] && [ "$play_position" -gt "$previous" ]; then
                public_submission=$submission
                if ! public_started_at=$(uptime_millis); then
                    flock -u 9
                    return 1
                fi
                # Catch a late native media submission as PCM becomes live.
                if [ "$music_entry" != official ] && [ -z "${refill_receipt:-}" ] &&
                   [ -d "$state_dir/public-$slot.pcm" ]; then
                    if _mp_info=$(status) && player_fields "$_mp_info"; then
                        case "$play_status:$play_type" in
                            1:3|1:5|2:3|2:5) stop_player >/dev/null 2>&1 || :;;
                        esac
                    fi
                fi
                music_trace progress
                return 0
            fi
            previous=$play_position previous_duration=$play_duration
        else
            previous=0
        fi
        flock -u 9
    done
    return 1
}

# Only the worker for this exact submission may retire it. An old worker
# can wake after a stop or replacement has already reused the same slot.
public_complete_pending() {
    public_wait_late "$1" "$2" "$3" && return 0
    public_lock_refill || return 1
    if public_pending_matches "$1" "$3"; then
        public_note_exit unconfirmed-start
        if public_expire_pending; then
            music_trace pending-released
            music_stock_light off || :
        fi
    fi
    flock -u 9
    return 1
}

public_read_player_key() {
    # A snapshot without a usable identity is not permission to stop a player.
    case "$play_status:$play_type" in
        0:|0:3|3:|3:3) current_player_key=idle;;
        1:3|2:3)
            # The stock player can keep its active state while decoder metadata
            # is unavailable. A zero duration does not identify another song.
            [ -n "$play_position" ] && [ "${play_duration:-0}" -gt 0 ] || return 1
            current_player_key="$play_status:$play_id:$play_duration";;
        *) return 1;;
    esac
}

public_player_key() {
    local current_player_key
    public_read_player_key && printf '%s\n' "$current_player_key"
}

public_can_replace() {
    local key="$1" position="$2" stamp="$3" current now elapsed ended_receipt ended_at
    current=$(public_player_key) || return 1
    if [ "${public_proven_eof:-0}" = 1 ]; then
        # Only the owned refill worker can prove this terminal snapshot.
        # The decoder can change status at EOF without changing the track.
        case "$key" in
            idle) [ "$current" = idle ];;
            [12]::*)
                [ "$position" -ge "${key##*:}" ] &&
                    { [ "$current" = idle ] ||
                      { [ "${current#*:}" = "${key#*:}" ] && [ "$play_position" = "$position" ]; }; };;
            *) return 1;;
        esac
        return $?
    fi
    if [ "$current" = idle ]; then
        [ "$key" = idle ] && return 0
        [ "${key%%:*}" = 1 ] || return 1
        # The refill worker can attest natural EOF only for the same track.
        if [ "${public_automatic:-0}" != 1 ]; then
            [ "${public_guard_receipt:-}" ] && public_read_receipt &&
                [ "$public_receipt" = "$public_guard_receipt" ] || return 1
            if { read -r ended_receipt ended_at <"$state_dir/ended"; } 2>/dev/null &&
                [ "$ended_receipt" = "$public_guard_receipt" ] && [ "$ended_at" -ge "$stamp" ]; then
                return 0
            fi
        fi
        now=$(uptime_millis) || return 1
        public_track_ended "${key##*:}" "$position" "$((now - stamp))"
        return $?
    fi
    [ "$current" = "$key" ] && [ "$key" != idle ] || return 1
    if [ "$play_status" = 2 ]; then
        [ "$play_position" = "$position" ]
    else
        # A running URL can restart with the same duration. A backward jump
        # is not a continuation of the snapshot we authorized.
        now=$(uptime_millis) || return 1
        elapsed=$((now - stamp))
        [ "$elapsed" -ge 0 ] && [ "$play_position" -ge "$position" ] &&
            [ "$((play_position - position))" -le "$((elapsed + 1500))" ]
    fi
}

public_snapshot() {
    local info slot now
    if { read -r slot <"$state_dir/public-slot"; } 2>/dev/null && [ -d "$state_dir/public-$slot.pcm" ]; then
        play_status=3 play_type=3 play_id= play_duration=0 play_position=0
        if public_pcm_state "$slot" && [ "$pcm_phase" = live ] && now=$(uptime_millis) &&
           [ "$((now-pcm_tick))" -lt 5000 ]; then
            play_status=1 play_position=$pcm_position play_duration=$pcm_duration
        fi
        return 0
    fi
    info=$(status) && player_fields "$info"
}

public_guard_replacement() {
    public_guard_key=$(public_player_key) || return 1
    public_guard_position=$play_position
    public_guard_stamp=$(uptime_millis)
    public_guard_receipt=
    if [ "${public_automatic:-0}" != 1 ] && [ "${public_guard_key%%:*}" = 1 ] &&
        [ -z "$play_id" ] && public_read_receipt; then
        public_guard_receipt=$public_receipt
    fi
    [ -n "$public_guard_stamp" ]
}

# Official speech can report playing with neither a media type nor any
# track fields. Download while that speech plays. Afterward, replace only
# an idle player or the same owned file that resumed after the reply.
public_unidentified_speech() {
    [ "$music_entry" = official ] || return 1
    case "$play_status:$play_type:$play_id:$play_position:$play_duration" in
        1::::|1:1:*) return 0;;
    esac
    return 1
}

public_wait_idle_guard() {
    local deadline now slot
    now=$(uptime_millis) || return 1
    deadline=$((now + 8000))
    while public_request_current "$public_request"; do
        if public_snapshot; then
            if [ "$(public_player_key)" = idle ]; then public_guard_replacement; return $?; fi
            if [ -n "${deferred_receipt:-}" ] && public_read_receipt &&
               [ "$public_receipt" = "$deferred_receipt" ] &&
               read -r slot <"$state_dir/public-slot" && public_player_holds_slot "$slot"; then
                public_guard_replacement && return 0
            fi
            public_unidentified_speech || return 1
        fi
        now=$(uptime_millis) && [ "$now" -lt "$deadline" ] || return 1
        flock -u 9 || return 1
        sleep 0.4
        public_lock_refill || return 1
        [ ! -e "$state_dir/pending-slot" ] || return 1
    done
    return 1
}

public_dialog_busy() {
    local name stamp now= age limit
    [ ! -e /tmp/lx06-music-duck/levels ] && [ ! -e /tmp/lx06-music-duck/stock-levels ] || return 0
    for name in pcm-stock-focus pcm-stock-effects; do
        # A stale stock animation must not starve the catalog. The actual
        # wake/assistant gain lease still defers background network work.
        [ "${1:-0}" != 1 ] || [ "$name" != pcm-stock-effects ] || continue
        { read -r stamp <"$state_dir/$name"; } 2>/dev/null || continue
        case "$stamp" in ''|0*|*[!0-9]*) continue;; esac
        [ "${#stamp}" -le 10 ] || continue
        [ -n "$now" ] || now=$(uptime_seconds) || return 1
        age=$((now - stamp))
        case "$name" in pcm-stock-focus) limit=120;; *) limit=3;; esac
        [ "$age" -lt 0 ] || [ "$age" -ge "$limit" ] || return 0
    done
    return 1
}

public_music_switch_waits() {
    local slot
    if { read -r slot <"$state_dir/public-slot"; } 2>/dev/null && [ -d "$state_dir/public-$slot.pcm" ]; then return 1; fi
    public_dialog_busy
}

public_prepare_player() {
    public_snapshot || return 1
    public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 1
    [ "${public_automatic:-0}" != 1 ] || ! public_dialog_busy || return 1
    case "$play_status" in
        0|3)
            if [ -z "${refill_receipt:-}" ] && [ -n "${deferred_receipt:-}" ] && [ "${budget_release:-0}" = 0 ]; then
                music_trace replacement-stopped
            fi;;
        1|2)
            # The OEM player may apply a stop even when its reply times out.
            stop_player >/dev/null 2>&1 || :
            stopped_status || return 1
            [ -n "${refill_receipt:-}" ] || music_trace replacement-stopped;;
        *) return 1;;
    esac
}

# If both complete files cannot fit within the download budget, free the
# verified old file and try once more. Wrong tracks and TTS are never stopped.
public_make_room_for_pick() {
    local old_slot
    if [ -n "${refill_receipt:-}" ]; then
        [ -n "${refill_skip:-}" ] && public_refill_can_commit || return 1
    else
        [ -n "${deferred_receipt:-}" ] && public_wait_idle_guard &&
            public_read_receipt && [ "$public_receipt" = "$deferred_receipt" ] || return 1
    fi
    read -r old_slot <"$state_dir/public-slot" || return 1
    case "$old_slot" in a|b) ;; *) return 1;; esac
    public_prepare_player || return 1
    public_player_holds_slot "$old_slot" && return 1
    public_clear_slot "$old_slot" || return 1
    music_trace replacement-budget-release
    public_snapshot && [ "$(public_player_key)" = idle ] && public_guard_replacement
}

# Only the legacy file player needs early release for its download budget.
# A live PCM stream keeps playing until public_start_pcm has a ready candidate.
public_stop_owned_for_new_pick() {
    local old_slot
    [ -n "$deferred_receipt" ] && public_request_current "$public_request" &&
        public_read_receipt && [ "$public_receipt" = "$deferred_receipt" ] &&
        { read -r old_slot <"$state_dir/public-slot"; } 2>/dev/null || return 1
    case "$old_slot" in a|b) ;; *) return 1;; esac
    [ ! -d "$state_dir/public-$old_slot.pcm" ] || return 1
    public_snapshot || return 1
    case "$play_status:$play_type:$play_id" in 1:3:|2:3:) ;; *) return 1;; esac
    public_player_holds_slot "$old_slot" && public_guard_replacement && public_prepare_player || return 1
    public_player_holds_slot "$old_slot" && return 1
    public_clear_slot "$old_slot" && rm -f "$state_dir/skip" "$state_dir/ended" || return 1
    music_trace replacement-early-release
    public_snapshot && [ "$(public_player_key)" = idle ] && public_guard_replacement
}

public_replacement_needs_room() {
    local limit
    [ -n "${refill_skip:-}${deferred_receipt:-}" ] || return 1
    case "$1" in ''|0*|*[!0-9]*) return 1;; esac
    [ "${#1}" -le 6 ] || return 1
    if ! limit=$(public_download_limit); then return 0; fi
    # Use a conservative size estimate for the accepted AAC renditions.
    # If even 64 kbit/s would exceed the budget, avoid failing a full transfer.
    [ "$limit" -lt "$(($1 * 8))" ]
}

public_admit_deferred() {
    [ "${deferred_guard:-0}" = 1 ] || return 0
    if ! public_wait_idle_guard; then
        music_trace guard-refused
        return 1
    fi
    deferred_guard=0
    music_trace guard-ready
}

public_publish_pending() {
    read -r public_submission </proc/sys/kernel/random/uuid || return 1
    [ -n "$public_submission" ] &&
        printf '%s\n' "$public_submission" >"$state_dir/pending-id" &&
        printf '%s\n' "$(( $(uptime_seconds) + 30 ))" >"$state_dir/pending-until" &&
        printf '%s\n' "$1" >"$state_dir/pending-slot"
}

# Compare with the wake that handed off this request before touching stock audio.
public_official_wake_current() {
    local current
    [ -n "$official_play_wake" ] &&
        { IFS= read -r current </tmp/lx06-native-wake; } 2>/dev/null &&
        [ "$current" = "$official_play_wake" ]
}

public_start_pcm() {
    local row="$1" slot="$2" id="$3" duration="$4" binary="$5" hint_cid="${6:-}" directory old_slot result=0 admissible=0
    directory=$(mktemp -d "$state_dir/pcm.XXXXXXXX") || return 1
    flock -u 9
    music_trace pcm-prepare-start
    public_pcm_prepare_job "$id" "$duration" "$directory" "$binary" "$hint_cid" || result=$?
    [ "$result" != 0 ] || music_trace pcm-prepare-ready
    if ! public_lock_refill; then public_pcm_remove_path "$directory" || :; return 5; fi
    if [ -n "${refill_receipt:-}" ]; then
        public_refill_can_commit && admissible=1
    elif public_request_current "$public_request" && [ ! -e "$state_dir/pending-slot" ]; then
        admissible=1
    fi
    if [ "$admissible" != 1 ] || [ "$result" != 0 ]; then
        public_pcm_remove_path "$directory" || :
        [ "$admissible" = 1 ] || return 5
        return "$result"
    fi
    if [ ! -s "$directory/audible" ] || ! public_pcm_reader_path "$directory" || [ "$pcm_phase" != ready ]; then
        public_pcm_remove_path "$directory" || :
        return 1
    fi
    old_slot=
    { read -r old_slot <"$state_dir/public-slot"; } 2>/dev/null || :
    case "$old_slot" in a|b|'') ;; *) public_pcm_remove_path "$directory" || :; return 4;; esac
    if [ -n "$old_slot" ] && [ -d "$state_dir/public-$old_slot.pcm" ]; then
        # Never send a stop to the native player while it may be speaking.
        public_clear_slot "$old_slot" || { public_pcm_remove_path "$directory" || :; return 4; }
    elif [ "$music_entry" != official ] || [ -n "${refill_receipt:-}" ]; then
        if ! public_snapshot; then
            public_pcm_remove_path "$directory" || :
            return 4
        fi
        if [ "$play_type" = 3 ] && [ "$play_status" = 1 ] &&
           { ! public_guard_replacement || ! public_prepare_player; }; then
            public_pcm_remove_path "$directory" || :
            return 4
        fi
    fi
    # Non-official requests retain the existing native-player handoff.
    if [ "$music_entry" != official ] && [ -z "${refill_receipt:-}" ]; then
        if _mp_info=$(status) && player_fields "$_mp_info"; then
            case "$play_status" in
                1|2)
                    stop_player >/dev/null 2>&1 || :
                    stopped_status >/dev/null 2>&1 || :
                    ;;
            esac
        fi
    fi
    if ! public_clear_slot "$slot" || ! mv "$directory" "$state_dir/public-$slot.pcm"; then
        public_pcm_remove_path "$directory" || :
        return 4
    fi
    if ! public_publish_pending "$slot"; then
        public_clear_pending || :
        public_clear_slot "$slot" || :
        return 4
    fi
    if [ -n "${refill_skip:-}" ] && [ "${skip_action:-}" != replay ]; then public_announce_skip "$row"; fi
    if { [ "$music_entry" = official ] && [ -z "${refill_receipt:-}" ] &&
         ! public_official_wake_current; } || ! : >"$state_dir/public-$slot.pcm/activate"; then
        public_clear_pending || :
        public_clear_slot "$slot" || :
        return 4
    fi
    music_trace submitted
    [ -z "${refill_receipt:-}" ] || return 2
    flock -u 9
    public_wait_late "$slot" "$row" "$public_submission" 5 && return 0
    public_lock_refill || return 5
    public_pending_matches "$slot" "$public_submission" || return 5
    return 2
}

public_start() {
    local row="$1" slot="$2" reuse="${3:-}" url duration source digest file playback_url request download id attempt binary hint_cid=
    local budget_release="${deferred_released:-0}"
    [ ! -f "$state_dir/pending-slot" ] || return 2
    IFS="$tab" read -r url duration source _ _ _ digest <<EOF
$row
EOF
    case "$source:$url" in
        哔哩哔哩:bilibili:*|抖音:douyin-aac:*) ;;
        *) return 1;;
    esac
    case "$digest" in ''|*[!0-9]*) ;; *) hint_cid=$digest;; esac
    if [ "$source" = 哔哩哔哩 ] && binary=$(public_pcm_binary); then
        public_start_pcm "$row" "$slot" "${url#bilibili:}" "$duration" "$binary" "$hint_cid"
        return "$?"
    fi
    if [ "$source" = 抖音 ] && [ "${url#douyin-aac:}" != "$url" ] && binary=$(public_pcm_binary); then
        public_start_pcm "$row" "$slot" "$url" "$duration" "$binary" ""
        return "$?"
    fi
    [ "$source" = 哔哩哔哩 ] || return 1
    [ "${public_live_lane:-0}" != 1 ] || return 1
    file="$state_dir/public-$slot.m4a"
    playback_url="file://$file"
    if [ "$reuse" = repeat ]; then
        [ -s "$file" ] && [ ! -L "$file" ] && [ -O "$file" ] || return 1
    fi
    if [ -z "$reuse" ]; then
        public_clear_prepared || return 1
        if [ "$budget_release" = 0 ] && public_replacement_needs_room "$duration"; then
            public_make_room_for_pick || return 3
            deferred_guard=0
            budget_release=1
        fi
        for attempt in 1 2; do
            public_stage=$(mktemp "$state_dir/refill.XXXXXXXX") || return 1
            flock -u 9
            download=0
            ( public_network public_download_stage "${url#bilibili:}" "$duration" "$public_stage" ) || download=$?
            if ! public_lock_refill; then public_drop_stage; return 5; fi
            if [ -n "${refill_receipt:-}" ]; then
                public_refill_can_commit || { public_drop_stage; return 5; }
            elif ! public_request_current "$public_request" || [ -e "$state_dir/pending-slot" ]; then
                public_drop_stage; return 5
            fi
            [ "$download" != 0 ] || break
            public_drop_stage
            [ "$download" = 3 ] && [ "$attempt" = 1 ] && [ "$budget_release" = 0 ] &&
                public_make_room_for_pick ||
                return "$download"
            deferred_guard=0
            budget_release=1
        done
        if [ -z "${refill_receipt:-}" ] && [ -n "${deferred_receipt:-}" ]; then
            music_trace replacement-ready
        fi
        public_admit_deferred || { public_drop_stage; return 4; }
        public_clear_slot "$slot" && mv -f "$public_stage" "$file" || { public_drop_stage; return 1; }
        public_stage=
    fi
    . /usr/share/libubox/jshn.sh
    json_init
    json_add_string url "$playback_url"
    json_add_int type 3
    json_add_string media common
    json_add_string src lx06
    request=$(json_dump)
    # A URL submission can wait behind an active stock playlist. Release the
    # old player before opening the next URL.
    public_prepare_player || { music_trace prepare-refused; return 4; }
    # A late ubus reply does not cancel the submitted URL. Keep the file
    # until the stock player either shows this stream or exhausts the check.
    public_publish_pending "$slot" || return 4
    music_trace submitted
    ubus -t 3 call mediaplayer player_play_url "$request" >/dev/null || :
    # The pending ID fences confirmation while control is unlocked.
    [ -z "${refill_receipt:-}" ] || return 2
    flock -u 9
    public_wait_late "$slot" "$row" "$public_submission" 6 && return 0
    public_lock_refill || return 5
    { read -r id <"$state_dir/pending-id"; } 2>/dev/null && [ "$id" = "$public_submission" ] || return 5
    # The caller arranges bounded late confirmation while retaining both files.
    return 2
}

refill_running() {
    services=$(ubus -t 1 call service list '{"name":"lx06-online-music"}') || return 1
    [ "$(get "$services" '@["lx06-online-music"].instances.refill.running')" = true ]
}

note_batch() {
    # A single bounded receipt in RAM, with no track IDs or song titles.
    count=$(printf '%s\n' "$2" | wc -l)
    printf '%s %s\n' "$1" "$count" >"$state_dir/last-batch"
}

start_music_worker() {
    local argument request attempt poll
    . /usr/share/libubox/jshn.sh
    case "$installed_script" in /data/lx06/apps/*.sh) ;; *) return 1;; esac
    json_init
    json_add_string name "$service_name"
    json_add_object instances
    json_add_object refill
    json_add_array command
    for argument in /bin/sh "$installed_script" "$@"; do json_add_string '' "$argument"; done
    json_close_array
    json_close_object
    json_close_object
    request=$(json_dump) || return 1
    music_trace worker-request
    for attempt in 1 2; do
        # procd may accept the service even if ubus loses its reply.
        ubus -t 1 call service set "$request" >/dev/null 2>&1 || :
        for poll in 1 2 3 4 5 6 7 8 9 10 11 12; do
            if refill_running; then music_trace worker-running; return 0; fi
            sleep 0.2
        done
    done
    music_trace worker-launch-timeout
    return 1
}

# Story TSV extends the player fields with published seconds and uploader ID.
# Parse locally. Reject incomplete series rather than jumping to a later part.
story_plan() {
    ACTION="$1" BASE="$2" SEED="$3" awk -F '\t' '
        function clean(t) {
            gsub(/[[:space:]_.:|()#-]|《|》|【|】|：|，|、|（|）|｜|·|。|—/,"",t)
            sub(/^(经典)?(儿童故事|睡前故事|绘本故事|童话故事|动画片|讲故事)+/,"",t)
            return t
        }
        function number(s,   n,x,y,v) {
            if(s~/^[0-9]+$/)return s+0
            gsub(/零|〇/,"0",s);gsub(/一/,"1",s);gsub(/二|两/,"2",s)
            gsub(/三/,"3",s);gsub(/四/,"4",s);gsub(/五/,"5",s);gsub(/六/,"6",s)
            gsub(/七/,"7",s);gsub(/八/,"8",s);gsub(/九/,"9",s)
            n=split(s,x,"百");v=0
            if(n==2){v=(x[1]==""?1:x[1]+0)*100;s=x[2]}
            n=split(s,y,"十")
            if(n==2)return v+((y[1]==""||y[1]=="0")?1:y[1]+0)*10+y[2]
            return v+s
        }
        function parse(s,   a,m,t,rest,season) {
            t=clean(s);series=t;unit="";ep=0;prefix=0
            if(match(t,/(第)?([0-9]+|(零|〇|一|二|两|三|四|五|六|七|八|九|十|百)+)(集|话|期|章|回|篇|部)/)) {
                a=substr(t,RSTART,RLENGTH); series=substr(t,1,RSTART-1)
                rest=substr(t,RSTART+RLENGTH)
                # Treat the first season as the default. Never flatten seasons 2+.
                if(series=="" && rest!="" && rest!~/(季|集|话|期|部)/) {
                    # Prefix numbering, e.g. "第16集  系列名——本集标题".
                    prefix=1;rest=s;sub(/^.*(集|话|期|章|回|篇|部)([[:space:]|:-]|｜|：)*/,"",rest)
                    sub(/(——|｜|：|[|:#]).*$/,"",rest);series=clean(rest)
                }
                if(match(series,/第?([0-9]+|(零|〇|一|二|两|三|四|五|六|七|八|九|十|百)+)季$/)) {
                    season=substr(series,RSTART,RLENGTH);series=substr(series,1,RSTART-1)
                    sub(/^第/,"",season);sub(/季$/,"",season);season=number(season)
                    if(season!=1)series=series "第" season "季"
                }
                sub(/^第/,"",a);m=a;sub(/(集|话|期|章|回|篇|部)$/,"",m)
                unit=substr(a,length(m)+1);ep=number(m)
            } else if(match(t,/(上|中|下)(集|篇|部)$/)) {
                series=substr(t,1,RSTART-1);a=substr(t,RSTART);unit=a;sub(/^(上|中|下)/,"",unit)
                ep=(a~/^上/?1:(a~/^中/?2:3));unit="part" unit
            } else if(match(t,/[0-9]+$/)) {
                series=substr(t,1,RSTART-1);unit="集";ep=substr(t,RSTART)+0
            } else if(t~/(下篇|下部|下集|中集|大结局|完结篇|最终话|续集|第二季|第[2-9]季)/) ep=-1
        }
        BEGIN {
            act=ENVIRON["ACTION"];srand(1+ENVIRON["SEED"])
            split(ENVIRON["BASE"],b,"\t")
            title=act=="start"?ENVIRON["BASE"]:b[4]
            parse(title);stem=series;num=ep;u=unit
            if(act=="query") {
                if(u~/^part/){ if(num<3)print stem "下" substr(u,5) }
                else if(num>0 && stem!="")print stem "第" (num+1) u
                exit
            }
        }
        NF>=9 && $6=="full" && ($1~/^bilibili:BV[A-Za-z0-9]+$/ || $1~/^douyin-aac:[0-9]+$/) {
            if($4=="" || $4~/儿歌|歌曲|原唱|翻唱|音乐|主题曲|童谣|伴奏|合唱|演唱|歌词|串烧|广告|领取|私信/)next
            if($1==b[1] || (act!="start" && clean($4)==clean(title)))next
            parse($4)
            later=($4~/(第([2-9]|[0-9][0-9]+|二|三|四|五|六|七|八|九|十)季|下篇|下部|下集|中集|大结局|完结篇|最终话|续集|[（(]下[）)])/)
            if(act=="start") {
                if(num>0) {
                    if(ep==num && series==stem && unit==u) {
                        if(prefix)backup[++nb]=$0;else print
                    }
                    next
                }
                if((ep==0 || ep==1) && (title!="" || !later))print
                next
            }
            if(act=="fresh") {
                if(later || (ep!=0 && ep!=1))next
                if(ep==1 && stem==series)next
                n++;if(rand()*n<1)best=$0
                next
            }
            if(b[3]!=$3)next
            if(b[9]~/^[1-9][0-9]*$/ && $9~/^[1-9][0-9]*$/)
                same=("id:" b[9]=="id:" $9)
            else same=(b[5]!="-" && b[5]!="" && b[5]==$5)
            if(num>0) {
                if(stem=="" || series!=stem || unit!=u)next
                if(u~/^part/ && num==1 && ep==3){if(same)lower=$0;next}
                if(ep!=num+1)next
                # The initial queue only preloads the original author. After a
                # lookup, prefer a precise successor to an unrelated opener.
                if(!same) {
                    if(act=="follow" && alternate=="")alternate=$0
                    next
                }
                if(best=="" || ($8+0>b[8]+0 && (!nearest || $8+0<nearest))) {
                    best=$0;nearest=($8+0>b[8]+0 ? $8+0 : 0)
                }
            } else if(same && !later && num==0 && b[8]+0>0 && $8+0>b[8]+0 && (ep==0 || ep==1)) {
                if(!nearest || $8+0<nearest){nearest=$8+0;best=$0}
            }
        }
        END{for(i=1;i<=nb;i++)print backup[i];if(best!="")print best;else if(alternate!="")print alternate;else if(lower!="")print lower}'
}

# A numbered request deliberately resumes a series, even when its next
# episode is in the old played log. Only exact episode matching may use it.
story_explicit_series() {
    [ "${scope:-}" = story ] || return 1
    case "${selection:-}" in
        *[0-9一二三四五六七八九十百两零〇]*集*|*[0-9一二三四五六七八九十百两零〇]*话*|*[0-9一二三四五六七八九十百两零〇]*期*|*[0-9一二三四五六七八九十百两零〇]*章*|*[0-9一二三四五六七八九十百两零〇]*回*|*[0-9一二三四五六七八九十百两零〇]*篇*|*上集|*中集|*上篇|*中篇) return 0;;
    esac
    return 1
}
story_continuation_rows() {
    if [ "${exact_series:-0}" = 1 ]; then cat; else story_keep_authors=1 story_filter_played; fi
}

story_initial_queue() {
    local first="$1" adjacent= exact_series=0
    if story_explicit_series; then exact_series=1; fi
    media_pool_store "${public_submission:-}" "$2$newline$page_extra" || :
    # Only an exact successor may be prepared from the first search response.
    if [ -n "$(story_plan query "$first" 0 </dev/null)" ]; then
        adjacent=$(printf '%s\n' "$2" "$page_extra" | story_continuation_rows | story_plan adjacent "$first" 0) || adjacent=
    fi
    printf '%s\n' "$first"
    [ -z "$adjacent" ] || printf '%s\n' "$adjacent"
}

story_available() {
    case "$1:$2" in bili:douyin_only|douyin:bili_only) return 1;; esac
    case "$1" in
        bili) bili_account_ready && ! bili_in_cooldown;;
        douyin) douyin_account_ready && ! douyin_in_cooldown;;
        *) return 1;;
    esac
}

story_unqueued() {
    if [ -s "$state_dir/public-queue" ]; then
        awk -F '\t' 'NR==FNR{seen[$1]=1; title[$4]=1;next} !seen[$1] && !title[$4]' "$state_dir/public-queue" -
    else cat;fi
}

story_followup() {
    local base="$1" mode platform author target query rows= chosen= seed category author_rows=
    local category_lock=儿童故事 pool= exact_series=0
    if story_explicit_series; then exact_series=1; fi
    if [ "${scope:-}" = theme ] && [ -n "${selection:-}" ]; then category_lock=$selection; fi
    local scope=theme selection="$category_lock" page_tail= public_background=1 public_catalog_job=1
    mode=$(music_source_priority_mode)
    seed=$(music_random_seed) || seed=17
    IFS="$tab" read -r _ _ platform _ author _ <<STORY_CURRENT
$base
STORY_CURRENT
    case "$platform" in 哔哩哔哩) platform=bili;; 抖音) platform=douyin;; *) return 1;; esac
    target=$(story_plan query "$base" 0 </dev/null)
    [ "$exact_series" != 1 ] || [ -n "$target" ] || return 1
    pool=$(media_pool | story_continuation_rows | story_unqueued) || pool=
    if [ -n "$pool" ]; then
        chosen=$(printf '%s\n' "$pool" | story_plan adjacent "$base" "$seed")
        if [ -n "$chosen" ]; then music_log "故事单命中 下一集或同作者新作 新增搜索=0"; printf '%s\n' "$chosen"; return 0; fi
    fi
    if [ "$author" != - ] && [ -n "$author" ] && story_available "$platform" "$mode"; then
        query="$author $target $category_lock"
        case "$platform" in
            bili) rows=$(public_network story_bili_search story-cat "$query" "$category_lock" 1) || rows=;;
            douyin) rows=$(public_network douyin_search story-cat "$query" "$category_lock" - 1) || rows=;;
        esac
        # Do not discard the right next episode because another uploader
        # returned an identically named episode first.
        [ -z "${extra:-}" ] || printf '%s\n' "$rows" >>"$extra"
        chosen=$(printf '%s\n' "$rows" | story_continuation_rows | story_unqueued | story_plan follow "$base" "$seed")
        if [ -n "$chosen" ]; then printf '%s\n' "$chosen"; return 0; fi
        author_rows=$rows
    fi
    if [ -z "$target" ] && [ -n "$pool" ]; then
        chosen=$(printf '%s\n' "$pool" | story_plan fresh "$base" "$seed")
        if [ -n "$chosen" ]; then printf '%s\n' "$chosen"; return 0; fi
    fi
    # Spend the second lookup on the exact episode before starting a new series.
    public_network_allowed || return 1
    if [ -n "$target" ] && story_available "$platform" "$mode"; then
        category=$category_lock
        query=$target
    else
        case "$mode" in douyin_first|douyin_only) platform=douyin;; *) platform=bili;; esac
        if ! story_available "$platform" "$mode"; then
            case "$platform" in douyin) platform=bili;; *) platform=douyin;; esac
            story_available "$platform" "$mode" || return 1
        fi
        category=$category_lock
        query="$category 第一集 完整故事"
    fi
    case "$platform" in
        bili) rows=$(public_network story_bili_search story-cat "$query" "$category" 1) || rows=;;
        douyin) rows=$(public_network douyin_search story-cat "$query" "$category" - 1) || rows=;;
    esac
    [ -z "${extra:-}" ] || printf '%s\n' "$rows" >>"$extra"
    if [ -n "$target" ]; then
        chosen=$(printf '%s\n' "$rows" | story_continuation_rows | story_unqueued | story_plan follow "$base" "$seed")
        if [ -n "$chosen" ]; then printf '%s\n' "$chosen"; return 0; fi
    fi
    if [ "$exact_series" = 1 ]; then
        music_log "未找到同系列下一集 目标=$target，不切换其他系列"
        return 1
    fi
    # Reuse eligible series openers from both responses without another lookup.
    printf '%s\n' "$rows" "$author_rows" "$pool" | story_filter_played | story_unqueued | story_plan fresh "$base" "$seed"
}

public_build_queue() (
    local generation="$1" base="$2" count="$3" receipt="$4" item queue public_request= playlist_gen="$1"
    local extra
    extra=$(mktemp "$state_dir/.storyrows.XXXXXX") || return 1
    trap 'rm -f "$extra"' EXIT
    exec 9>&-
    public_playlist_owns "$generation" && public_refill_still_owns || return 0
    item=$(story_followup "$base") || return 0
    [ -n "$item" ] || return 0
    exec 9>"$state_dir/control.lock"
    public_lock_refill && public_playlist_owns "$generation" && public_refill_still_owns &&
        [ "$public_receipt" = "$receipt" ] && ! public_request_current &&
        [ ! -e "$state_dir/pending-slot" ] &&
        [ "$(wc -l <"$state_dir/public-queue")" = "$count" ] &&
        [ "$(tail -n 1 "$state_dir/public-queue")" = "$base" ] || return 0
    if [ -s "$extra" ]; then
        media_pool_store "$generation" "$(cat "$extra"; media_pool || :)" || :
    fi
    queue=$(cat "$state_dir/public-queue") || return 1
    public_write_queue "$queue$newline$item" || return 1
    printf 'public %s\n' "$((count+1))" >"$state_dir/last-batch"
    music_log "故事单已准备下一集 序号=$((count+1))"
)

public_finish_started_track() {
    local first="$1" remaining="$2" slot="$3" first_clean first_cid tracks source title singer quality continuation='已安排续播。'
    IFS="$tab" read -r _ _ _ _ _ _ first_cid <<EOF
$first
EOF
    case "$first_cid" in ''|*[!0-9]*) first_cid=;; esac
    first_clean=$(bili_sanitize_queue_row "$first")
    tracks=$(story_initial_queue "$first" "$remaining") || tracks=$first
    [ -n "$tracks" ] || tracks=$first
    stop_refill
    public_commit_slot "$slot" 1 || return 4
    case "$scope" in
        random|chart|theme)
            { printf '%s\n' "$first_clean"; head -n 15 "$state_dir/last-mixed-pick" 2>/dev/null || :; } >"$state_dir/last-mixed-pick.new" &&
                mv -f "$state_dir/last-mixed-pick.new" "$state_dir/last-mixed-pick" || :;;
    esac
    # The request is complete; its still-live caller must not block the worker.
    rm -f "$state_dir/play-request"
    public_begin_queue "$tracks" || return 4
    bili_cache_save "$first_clean" "$first_cid" || :
    if ! start_music_worker --story-public-refill "$play_duration" "$play_position" "$public_started_at" "$public_submission" \
            "$scope" "${selection:-}" "${artist:-}" "${request_text:-}"; then
        continuation='续播暂未就绪。'
    else
        music_trace queue-published
    fi
    if [ "${LX06_MCP_SESSION:-0}" = 1 ]; then
        /bin/wakeup.sh --lx06-music-start >/dev/null 2>&1 || :
    else
        music_stock_light "$play_position" || :
    fi
    IFS="$tab" read -r _ _ source title singer quality _ <<EOF
$first_clean
EOF
    music_log "已起播 入口=$music_entry 源=$source 作者=${singer:--} 故事=$title 故事单节目=$(printf '%s\n' "$tracks" | wc -l)"
    json_init
    json_add_int code 0
    json_add_int end_dialog 1
    json_add_string quality "$quality"
    json_add_string message "已从 $source 播放《$title》。$continuation"
    json_dump
}

begin_public_playlist() {
    local tracks="$1" first previous slot result attempts=0 remaining next
    local attempt_limit=3 page_extra=
    case "$tracks" in
        *"$newline#story-page$newline"*)
            page_extra=${tracks#*"$newline#story-page$newline"}
            tracks=${tracks%%"$newline#story-page$newline"*};;
    esac
    previous=$(cat "$state_dir/public-slot" 2>/dev/null || :)
    case "$previous" in a) slot=b;; *) slot=a;; esac
    [ "${#tracks}" -le 8191 ] || return 1
    if [ "$scope" = story ]; then
        remaining=$(printf '%s\n' "$tracks" | story_plan start "$selection" 0)
    else
        remaining=$(printf '%s\n' "$tracks" | story_plan start "" 0)
    fi
    [ -n "$remaining" ] || return 1
    while [ -n "$remaining" ] && [ "$attempts" -lt "$attempt_limit" ]; do
        first=${remaining%%"$newline"*}
        next=${remaining#*"$newline"}
        [ "$next" != "$remaining" ] || next=
        [ "$(printf '%s\n' "$first" | cut -f6)" = full ] || { remaining=$next; continue; }
        if public_start "$first" "$slot"; then break; else result=$?; fi
        if [ "$result" = 2 ]; then
            # The old worker must not mistake this slot for its own next track.
            stop_refill
            if printf '%s\n' "$scope" "${selection:-}" "${artist:-}" "${request_text:-}" "${from_cache:-0}" >"$state_dir/pending-scope" &&
               story_initial_queue "$first" "$next" >"$state_dir/pending-queue"; then
                start_music_worker --story-pending-refill "$slot" "$public_submission" || :
            fi
        fi
        case "$result" in 2|5) ;; *) public_clear_slot "$slot";; esac
        case "$result" in 1|10) ;; *) return "$result";; esac
        attempts=$((attempts + 1))
        remaining=$next
    done
    [ -n "$remaining" ] && [ "$attempts" -lt "$attempt_limit" ] || return 1
    public_finish_started_track "$first" "$remaining" "$slot"
}

public_write_queue() {
    local rows="$1"
    [ -n "$rows" ] && [ "${#rows}" -le 40000 ] || return 1
    printf '%s\n' "$rows" >"$state_dir/public-queue.new" &&
        mv -f "$state_dir/public-queue.new" "$state_dir/public-queue"
}

public_begin_queue() {
    public_clear_prepared
    rm -f "$state_dir/skip" "$state_dir/visited" "$state_dir/playlist-id" "$state_dir/history" "$state_dir/build-online-round"
    printf 'story\n' >"$state_dir/owner" || return 1
    printf 'ordered ordered\n' >"$state_dir/mode.new" && mv -f "$state_dir/mode.new" "$state_dir/mode" || return 1
    public_write_queue "$1" &&
        printf '%s\n' "$public_submission" >"$state_dir/playlist-id" || return 1
    note_batch public "$1"
}

public_playlist_owns() {
    local generation
    [ "$(cat "$state_dir/owner" 2>/dev/null)" = story ] &&
        { read -r generation <"$state_dir/playlist-id"; } 2>/dev/null && [ "$generation" = "$1" ]
}

public_defer_pcm_pick() {
    local now request argument
    case "$installed_script" in /data/lx06/apps/*.sh) ;; *) return 1;; esac
    public_request_current "$public_request" && now=$(uptime_seconds) || return 1
    [ "${#1}" -le 8191 ] || return 1
    printf '%s\n' "$public_request" "$((now + 18))" "$scope" "$selection" "${artist:-}" "$request_text" "$1" >"$state_dir/memory-retry.new" &&
        mv -f "$state_dir/memory-retry.new" "$state_dir/memory-retry" || return 1
    . /usr/share/libubox/jshn.sh
    json_init
    json_add_string name lx06-bili-memory-retry
    json_add_object instances
    json_add_object play
    json_add_array command
    for argument in /bin/sh "$installed_script" --story-memory-retry "$public_request"; do
        json_add_string '' "$argument"
    done
    json_close_array
    json_close_object
    json_close_object
    request=$(json_dump) || return 1
    if ! ubus -t 1 call service set "$request" >/dev/null 2>&1; then
        rm -f "$state_dir/memory-retry"
        return 1
    fi
    music_trace pcm-memory-deferred
    printf '%s\n' '{"code":0,"state":"preparing","message":"正在准备这个故事。"}'
}

public_begin_pick() {
    begin_public_playlist "$1"
}

public_resume_pcm_pick() {
    local ticket="$1" saved until current rows now deferred_guard=1 deferred_receipt=
    public_lock_refill || return 1
    [ -r "$state_dir/memory-retry" ] || return 1
    {
        IFS= read -r saved && IFS= read -r until && IFS= read -r scope &&
            IFS= read -r selection && IFS= read -r artist && IFS= read -r request_text &&
            rows=$(head -c 8192)
    } <"$state_dir/memory-retry" || return 1
    [ "$ticket" = "$saved" ] || return 1
    rm -f "$state_dir/memory-retry"
    { read -r current _ <"$state_dir/play-request"; } 2>/dev/null && [ "$current" = "$ticket" ] || return 0
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(uptime_seconds) && [ "$now" -lt "$until" ] && [ "${#rows}" -le 8191 ] && [ -n "$rows" ] || return 1
    public_request=$ticket
    public_request_save "$until" || return 1
    flock -u 9
    while public_request_current "$public_request"; do
        if public_pcm_memory_available; then
            public_lock_refill && public_request_current "$public_request" || return 0
            [ ! -f "$state_dir/pending-slot" ] || return 0
            public_read_receipt && deferred_receipt=$public_receipt
            music_trace pcm-memory-resumed
            public_begin_pick "$rows"
            return "$?"
        fi
        sleep .25
    done
    music_trace pcm-memory-expired
}

public_prepare_play_context() {
    public_wait_pending 6 || return 4
    public_request_current "$public_request" || return 5
    if public_read_receipt; then deferred_receipt=$public_receipt; fi
    if public_stop_owned_for_new_pick; then
        deferred_released=1
        deferred_guard=0
    fi
    if [ "$deferred_guard" = 1 ] && [ -z "$deferred_receipt" ] &&
       public_snapshot && public_guard_replacement; then
        deferred_guard=0
    fi
    if [ "$deferred_guard" = 1 ]; then music_trace guard-wait; else music_trace guard-ready; fi
    rm -f "$state_dir/skip"
    return 0
}

# Sequential single-shot priority search (anti-risk-control):
#   - Strictly AT MOST 1 HTTP search per platform (Douyin & Bilibili use the exact same unified keyword ending in 完整版).
#   - Numeral variants, multi-'的' / ambiguous 'X的Y' phrases, and ASR aliases are merged into ONE query
#     and parsed in-memory across all alternates on the SAME Page-1 JSON (0 extra HTTP!).
#   - Remaining Page-1 rows are passed directly to public_finish_started_track to build the deduplicated Page-1 playlist.
story_played_log=/data/lx06/online-music/story-played-v1.tsv
story_cursor_file=/data/lx06/online-music/story-page-cursor.tsv

story_skip_played_enabled() {
    local saved val
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    val=$(get "$saved" '@.values.skip_played') || val=
    case "$val" in
        false|0) return 1;;
        *) return 0;;
    esac
}

story_clear_played_action() {
    rm -f "$story_played_log" "$story_cursor_file" 2>/dev/null || :
    printf '%s\n' '{"message":"已清空已听故事记录，随机讲故事将重新从全部故事库中抽选。"}'
}

story_title_key() {
    printf '%s' "$1" | awk '{
        gsub(/《|》|【|】|（|）|，|。|！|？|：|；|、|·|—|“|”|「|」/, "")
        gsub(/[ \t().,!?:;_-]/, "")
        print tolower($0)
    }'
}

story_mark_played() (
    local row="$1" cat_name="${2:-儿童故事}" url title tkey today tmp
    IFS="$tab" read -r url _ _ title _ <<EOF
$row
EOF
    [ -n "$url" ] && [ -n "$title" ] || return 0
    today=$(date +%Y-%m-%d 2>/dev/null || printf '2026-01-01')
    tkey=$(story_title_key "$title")
    umask 077
    mkdir -p "$bili_track_cache_dir" 2>/dev/null || return 0
    exec 6>"$bili_track_cache_dir/.story-played.lock" || return 0
    flock -x 6 || return 0
    tmp=$(mktemp "$bili_track_cache_dir/.played.XXXXXX") || return 0
    trap 'rm -f "$tmp"' EXIT
    if [ -r "$story_played_log" ]; then
        awk -F '\t' -v d="$today" -v u="$url" '!($1==d && $2==u)' "$story_played_log" >"$tmp" || return 0
        if [ "$(wc -l <"$tmp")" -gt 1999 ]; then
            tail -n 1999 "$tmp" >"$tmp.tail" && mv -f "$tmp.tail" "$tmp" || { rm -f "$tmp.tail"; return 0; }
        fi
    fi
    printf '%s\t%s\t%s\t%s\n' "$today" "$url" "$tkey" "$cat_name" >>"$tmp" || return 0
    chmod 600 "$tmp" && mv -f "$tmp" "$story_played_log" && trap - EXIT || :
)

# Filter out played stories from stdin rows:
# - When skip_played=true: exclude ALL URLs & normalized titles in story-played-v1.tsv (plus played cache entries).
# - When skip_played=false: exclude TODAY's (YYYY-MM-DD) played stories + the last 20 played stories (never repeat same day!).
story_filter_played() {
    local skip_all=1 today
    story_skip_played_enabled || skip_all=0
    today=$(date +%Y-%m-%d 2>/dev/null || printf '2026-01-01')
    local request="${1:-}"
    KEEP_AUTHORS="${story_keep_authors:-0}" STORY_TITLE="$request" STORY_SKIP_ALL="$skip_all" STORY_TODAY="$today" STORY_PLAYED="$story_played_log" awk -F '\t' '
        function storykey(t,     a,b,u) {
            t=tolower(t)
            gsub(/《|》|【|】|（|）|，|。|！|？|：|；|、|·|—|“|”|「|」|～|『|』/, "", t)
            gsub(/[[:space:]().,!?:;_~|"-]/, "", t)
            gsub(/完整版|高清版|有声版|配音版|原版/, "", t)
            sub(/儿童故事$/, "", t)
            u=t
            sub(/^(贝瓦|宝宝巴士|凯叔)?(经典)?(儿童故事|睡前故事|童话故事|绘本故事|儿童绘本|成语故事大全|成语故事|寓言故事|讲故事)+/, "", u)
            sub(/(的故事|儿童故事|睡前故事|绘本故事)$/, "", u)
            if(u!="") t=u
            return t
        }
        function episode(t) {
            return t ~ /(第)?([0-9]|零|一|二|三|四|五|六|七|八|九|十|百|两)+(集|话|章|回|部|季|篇)/ || t ~ /(上集|下集|上篇|下篇|上部|下部|[0-9]+)$/
        }
        function aliasof(t,w, x) {
            if (w=="" || length(w)<6 || episode(t)) return 0
            if (index(t,w)) return 1
            x=t
            sub(/学/,"",x)
            return length(w)>=12 && x==w
        }
        function invalid(t) {
            return t ~ /评论区|免费获取|加微信|私信|领取/ || t ~ /^(儿童|睡前|童话|成语|寓言|神话|恐龙|历史|动物|绘本|民间|科普|宝宝|晚安)?故事$/
        }
        BEGIN {
            want=storykey(ENVIRON["STORY_TITLE"])
            skip_all = ENVIRON["STORY_SKIP_ALL"] + 0
            today = ENVIRON["STORY_TODAY"]
            n_hist = 0
            while ((getline line < ENVIRON["STORY_PLAYED"]) > 0) {
                split(line, f, "\t")
                if (f[2] == "") continue
                h_date[++n_hist] = f[1]
                h_url[n_hist] = f[2]
                h_key[n_hist] = storykey(f[3])
                if(f[4]!="" && f[4]!~/故事$/ && index(h_key[n_hist],storykey(f[4])) && !episode(h_key[n_hist]))
                    requested[n_hist]=storykey(f[4])
            }
            close(ENVIRON["STORY_PLAYED"])
            for (i = 1; i <= n_hist; i++) {
                if (skip_all || h_date[i] == today || i > n_hist - 20) {
                    ban_url[h_url[i]] = 1
                    if(requested[i]!="") ban_key[requested[i]]=1
                    if (h_key[i] != "") ban_key[h_key[i]] = 1
                }
            }
        }
        NF >= 6 {
            if (ban_url[$1]) next
            tk=storykey($4)
            if (tk=="" || ban_key[tk] || aliasof(tk,want)) next
            if (invalid($4)) next
            if (!episode(tk)) {
                stem=tk
                sub(/学/,"",stem)
                if (length(stem)>=12 && ban_key[stem]) next
                for(p=9;p<length(tk) && p<=36;p+=3) if (substr(tk,1,p) in ban_key) next
            }
            if (seen_u[$1]++) next
            if (ENVIRON["KEEP_AUTHORS"]!="1" && tk != "" && seen_k[tk]++) next
            print
        }
    '
}

# Persistent per-category page cursor (cycles across pages 1..3 mixed with random seed so it never repeats Page 1 and avoids empty deep offsets!)
story_pick_page() {
    local cat_name="${1:-儿童故事}" seed="${2:-1}" cur=0 next_p tmp
    if [ -r "$story_cursor_file" ]; then
        cur=$(awk -F '\t' -v c="$cat_name" '$1==c { print $2; exit }' "$story_cursor_file" 2>/dev/null || printf 0)
    fi
    case "$cur" in ''|*[!0-9]*) cur=0;; esac
    # Advance across pages 1..3 where both Douyin & Bilibili reliably return fresh stories on the first call
    next_p=$(( ((cur + (seed % 2)) % 3) + 1 ))
    umask 077
    mkdir -p "$bili_track_cache_dir" 2>/dev/null || :
    if tmp=$(mktemp "$bili_track_cache_dir/.scur.XXXXXX" 2>/dev/null); then
        if [ -r "$story_cursor_file" ]; then
            awk -F '\t' -v c="$cat_name" '$1!=c { print }' "$story_cursor_file" >"$tmp" 2>/dev/null || :
        fi
        printf '%s\t%s\n' "$cat_name" "$next_p" >>"$tmp" 2>/dev/null &&
            chmod 600 "$tmp" && mv -f "$tmp" "$story_cursor_file" || rm -f "$tmp"
    fi
    printf '%s\n' "$next_p"
}

story_category_list() {
    printf '%s\n' 睡前故事 童话故事 成语故事 寓言故事 神话故事 西游记 三国故事 历史故事 科普故事 恐龙故事 动物故事 绘本故事 习惯养成 民间故事 侦探冒险 诗词国学 经典名著
}

story_category_bucket_count() {
    case "$1" in
        睡前故事|童话故事|成语故事) printf '%s\n' 8;;
        *) printf '%s\n' 6;;
    esac
}

story_category_hashtag() {
    local label="$1" s="${2:-0}" alt=$(( ${2:-0} % 2 ))
    case "$label:$alt" in
        儿童故事:0) printf '%s\n' '#儿童故事';;
        儿童故事:*) printf '%s\n' '#宝宝故事';;
        睡前故事:0) printf '%s\n' '#睡前故事';;
        睡前故事:*) printf '%s\n' '#晚安故事';;
        童话故事:0) printf '%s\n' '#童话故事';;
        童话故事:*) printf '%s\n' '#安徒生童话';;
        成语故事:0) printf '%s\n' '#成语故事';;
        成语故事:*) printf '%s\n' '#儿童成语故事';;
        寓言故事:0) printf '%s\n' '#寓言故事';;
        寓言故事:*) printf '%s\n' '#伊索寓言';;
        神话故事:0) printf '%s\n' '#神话故事';;
        神话故事:*) printf '%s\n' '#中国神话故事';;
        西游记:0) printf '%s\n' '#西游记故事';;
        西游记:*) printf '%s\n' '#西游记';;
        三国故事:0) printf '%s\n' '#三国故事';;
        三国故事:*) printf '%s\n' '#三国演义';;
        历史故事:0) printf '%s\n' '#历史故事';;
        历史故事:*) printf '%s\n' '#中华上下五千年';;
        科普故事:0) printf '%s\n' '#科普故事';;
        科普故事:*) printf '%s\n' '#十万个为什么';;
        恐龙故事:0) printf '%s\n' '#恐龙故事';;
        恐龙故事:*) printf '%s\n' '#恐龙科普';;
        动物故事:0) printf '%s\n' '#动物故事';;
        动物故事:*) printf '%s\n' '#儿童动物故事';;
        绘本故事:0) printf '%s\n' '#绘本故事';;
        绘本故事:*) printf '%s\n' '#儿童绘本';;
        习惯养成:0) printf '%s\n' '#习惯养成';;
        习惯养成:*) printf '%s\n' '#好习惯故事';;
        民间故事:0) printf '%s\n' '#民间故事';;
        民间故事:*) printf '%s\n' '#中国民间故事';;
        侦探冒险:0) printf '%s\n' '#侦探故事';;
        侦探冒险:*) printf '%s\n' '#儿童探险故事';;
        诗词国学:0) printf '%s\n' '#诗词国学';;
        诗词国学:*) printf '%s\n' '#古诗故事';;
        经典名著:0) printf '%s\n' '#经典名著';;
        经典名著:*) printf '%s\n' '#名著故事';;
        *) printf '#%s\n' "$label";;
    esac
}

story_category_query() {
    local label="$1" bucket="$2"
    case "$label:$bucket" in
        睡前故事:0) printf '%s\n' '儿童睡前故事 晚安故事 宝宝听';;
        睡前故事:1) printf '%s\n' '凯叔睡前故事 儿童绘本故事';;
        睡前故事:2) printf '%s\n' '宝宝巴士睡前故事 温柔哄睡';;
        睡前故事:3) printf '%s\n' '贝瓦儿童睡前故事 经典单集';;
        睡前故事:4) printf '%s\n' '米小圈睡前故事 儿童有声故事';;
        睡前故事:5) printf '%s\n' '小熊小兔睡前童话 晚安故事';;
        睡前故事:6) printf '%s\n' '温暖治愈儿童睡前故事 完整版';;
        睡前故事:7) printf '%s\n' '口袋故事 儿童晚安睡前故事';;

        童话故事:0) printf '%s\n' '安徒生童话 儿童故事 完整版';;
        童话故事:1) printf '%s\n' '格林童话 儿童有声故事';;
        童话故事:2) printf '%s\n' '世界经典童话故事 宝宝听';;
        童话故事:3) printf '%s\n' '公主王子童话故事 儿童版';;
        童话故事:4) printf '%s\n' '丑小鸭 卖火柴的小女孩 童话故事';;
        童话故事:5) printf '%s\n' '白雪公主 灰姑娘 童话故事';;
        童话故事:6) printf '%s\n' '小红帽 拇指姑娘 童话故事';;
        童话故事:7) printf '%s\n' '三只小猪 小红帽 经典童话';;

        成语故事:0) printf '%s\n' '儿童成语故事 经典成语典故';;
        成语故事:1) printf '%s\n' '小学生成语故事 守株待兔 掩耳盗铃';;
        成语故事:2) printf '%s\n' '历史成语故事 卧薪尝胆 破釜沉舟';;
        成语故事:3) printf '%s\n' '动物成语故事 狐假虎威 井底之蛙';;
        成语故事:4) printf '%s\n' '勤奋学习成语故事 囊萤映雪 凿壁偷光';;
        成语故事:5) printf '%s\n' '智慧成语故事 曹冲称象 司马光砸缸';;
        成语故事:6) printf '%s\n' '凯叔成语故事 儿童有声故事';;
        成语故事:7) printf '%s\n' '中华经典成语寓言故事 单集';;

        寓言故事:0) printf '%s\n' '伊索寓言 儿童故事 完整版';;
        寓言故事:1) printf '%s\n' '中国古代寓言故事 儿童版';;
        寓言故事:2) printf '%s\n' '龟兔赛跑 乌鸦喝水 寓言故事';;
        寓言故事:3) printf '%s\n' '农夫与蛇 狼来了 寓言故事';;
        寓言故事:4) printf '%s\n' '小学生必听寓言故事 哲理故事';;
        寓言故事:5) printf '%s\n' '经典智慧寓言故事 有声朗读';;

        神话故事:0) printf '%s\n' '中国古代神话故事 盘古开天地 女娲补天';;
        神话故事:1) printf '%s\n' '中国神话故事 哪吒闹海 精卫填海';;
        神话故事:2) printf '%s\n' '神话故事 后羿射日 嫦娥奔月 夸父逐日';;
        神话故事:3) printf '%s\n' '儿童神话故事 大禹治水 愚公移山';;
        神话故事:4) printf '%s\n' '古希腊神话故事 儿童有声版';;
        神话故事:5) printf '%s\n' '山海经神话故事 儿童版';;

        西游记:0) printf '%s\n' '西游记儿童故事 孙悟空大闹天宫';;
        西游记:1) printf '%s\n' '凯叔西游记 三打白骨精 儿童故事';;
        西游记:2) printf '%s\n' '西游记故事 三借芭蕉扇 火焰山';;
        西游记:3) printf '%s\n' '西游记故事 真假美猴王 盘丝洞';;
        西游记:4) printf '%s\n' '西游记故事 猪八戒 沙僧 取经故事';;
        西游记:5) printf '%s\n' '西游记儿童有声故事 单集';;

        三国故事:0) printf '%s\n' '三国演义儿童故事 桃园三结义 三顾茅庐';;
        三国故事:1) printf '%s\n' '三国故事 诸葛亮 草船借箭 空城计';;
        三国故事:2) printf '%s\n' '三国儿童故事 火烧赤壁 过五关斩六将';;
        三国故事:3) printf '%s\n' '凯叔三国演义 儿童历史故事';;
        三国故事:4) printf '%s\n' '三国演义故事 关羽 张飞 赵云';;
        三国故事:5) printf '%s\n' '少儿三国故事 有声故事单集';;

        历史故事:0) printf '%s\n' '中华上下五千年 儿童历史故事';;
        历史故事:1) printf '%s\n' '中国古代名人故事 儿童有声故事';;
        历史故事:2) printf '%s\n' '儿童历史故事 岳飞 花木兰 孔融让梨';;
        历史故事:3) printf '%s\n' '唐朝宋朝历史故事 儿童版';;
        历史故事:4) printf '%s\n' '秦始皇 汉武帝 儿童历史故事';;
        历史故事:5) printf '%s\n' '中外名人成长故事 儿童故事';;

        科普故事:0) printf '%s\n' '十万个为什么 儿童科普故事';;
        科普故事:1) printf '%s\n' '宇宙太空奥秘 儿童科学故事';;
        科普故事:2) printf '%s\n' '海洋自然百科 儿童科普故事';;
        科普故事:3) printf '%s\n' '人体奥秘生活科学 儿童科普故事';;
        科普故事:4) printf '%s\n' '神奇大自然 动物植物科普故事';;
        科普故事:5) printf '%s\n' '奇妙科学小实验 儿童百科故事';;

        恐龙故事:0) printf '%s\n' '恐龙故事 霸王龙 三角龙 儿童故事';;
        恐龙故事:1) printf '%s\n' '恐龙王国大冒险 儿童恐龙故事';;
        恐龙故事:2) printf '%s\n' '神奇恐龙科普故事 宝宝听';;
        恐龙故事:3) printf '%s\n' '侏罗纪恐龙故事 剑龙 翼龙';;
        恐龙故事:4) printf '%s\n' '宝宝巴士恐龙故事 儿童有声';;
        恐龙故事:5) printf '%s\n' '小恐龙成长冒险故事 睡前故事';;

        动物故事:0) printf '%s\n' '森林小动物故事 儿童故事';;
        动物故事:1) printf '%s\n' '小兔子 小熊 小猴子 儿童动物故事';;
        动物故事:2) printf '%s\n' '聪明的小动物故事 狐狸 狮子 老虎';;
        动物故事:3) printf '%s\n' '小猫小狗农场动物故事 宝宝听';;
        动物故事:4) printf '%s\n' '昆虫王国小蚂蚁小蜜蜂 动物故事';;
        动物故事:5) printf '%s\n' '经典动物绘本故事 有声朗读';;

        绘本故事:0) printf '%s\n' '经典儿童绘本故事 有声绘本';;
        绘本故事:1) printf '%s\n' '幼儿园必读绘本故事 宝宝听';;
        绘本故事:2) printf '%s\n' '早教启蒙图画书 绘本故事';;
        绘本故事:3) printf '%s\n' '温馨亲子绘本故事 讲给宝宝听';;
        绘本故事:4) printf '%s\n' '世界大奖儿童绘本故事 单集';;
        绘本故事:5) printf '%s\n' '睡前绘本故事 故事姐姐讲故事';;

        习惯养成:0) printf '%s\n' '儿童好习惯故事 爱刷牙 爱洗手';;
        习惯养成:1) printf '%s\n' '宝宝情商培养故事 懂礼貌 会分享';;
        习惯养成:2) printf '%s\n' '儿童安全教育故事 自我保护';;
        习惯养成:3) printf '%s\n' '不挑食 按时睡觉 儿童好习惯故事';;
        习惯养成:4) printf '%s\n' '勇敢独立自信 儿童品德故事';;
        习惯养成:5) printf '%s\n' '宝宝巴士好习惯安全故事';;

        民间故事:0) printf '%s\n' '中国传统民间故事 儿童版';;
        民间故事:1) printf '%s\n' '十二生肖的故事 年兽的故事';;
        民间故事:2) printf '%s\n' '传统节日故事 端午 中秋 春节';;
        民间故事:3) printf '%s\n' '经典民间故事 神笔马良 宝莲灯';;
        民间故事:4) printf '%s\n' '牛郎织女 孟姜女 民间故事儿童版';;
        民间故事:5) printf '%s\n' '中华民间传说故事 宝宝听';;

        侦探冒险:0) printf '%s\n' '儿童侦探故事 破案推理故事';;
        侦探冒险:1) printf '%s\n' '口袋神探 神奇校车 儿童探险故事';;
        侦探冒险:2) printf '%s\n' '森林寻宝大冒险 儿童奇幻故事';;
        侦探冒险:3) printf '%s\n' '魔法城堡奇幻冒险 儿童故事';;
        侦探冒险:4) printf '%s\n' '黑猫警长 动物侦探故事 儿童版';;
        侦探冒险:5) printf '%s\n' '少儿冒险探险有声故事 单集';;

        诗词国学:0) printf '%s\n' '唐诗背后的故事 儿童古诗故事';;
        诗词国学:1) printf '%s\n' '李白杜甫诗人故事 儿童国学故事';;
        诗词国学:2) printf '%s\n' '三字经 弟子规 儿童国学故事';;
        诗词国学:3) printf '%s\n' '经典古诗词故事 少儿有声';;
        诗词国学:4) printf '%s\n' '论语成语国学启蒙故事 儿童版';;
        诗词国学:5) printf '%s\n' '凯叔诗词来了 儿童古诗故事';;

        经典名著:0) printf '%s\n' '一千零一夜 阿里巴巴 儿童名著故事';;
        经典名著:1) printf '%s\n' '木偶奇遇记 匹诺曹 经典名著故事';;
        经典名著:2) printf '%s\n' '绿野仙踪 爱丽丝梦游仙境 儿童故事';;
        经典名著:3) printf '%s\n' '水浒传儿童故事 武松打虎 鲁智深';;
        经典名著:4) printf '%s\n' '小王子 鲁滨逊漂流记 儿童名著';;
        经典名著:5) printf '%s\n' '世界经典名著儿童有声故事 单集';;

        *) printf '%s\n' "$label 儿童故事 完整版";;
    esac
}

story_scope() {
    local raw="$1"
    selection=$(printf '%s' "$raw" | awk '{ gsub(/^[ \t]+|[ \t]+$/, ""); gsub(/[.!?]+$|。$|！$|？$/, ""); print }')
    artist=
    music_title=
    music_album=
    case "$selection" in
        请*) selection=${selection#请};;
        麻烦*) selection=${selection#麻烦};;
    esac
    case "$selection" in
        给宝宝*) selection=${selection#给宝宝};;
        给小朋友*) selection=${selection#给小朋友};;
        给孩子*) selection=${selection#给孩子};;
        帮我*) selection=${selection#帮我};;
        给我*) selection=${selection#给我};;
    esac
    case "$selection" in
        随机播放*) selection=${selection#随机播放};;
        随机讲*) selection=${selection#随机讲};;
        随机说*) selection=${selection#随机说};;
        随便讲个*) selection=${selection#随便讲个};;
        随便讲一个*) selection=${selection#随便讲一个};;
        随便讲*) selection=${selection#随便讲};;
        随便说个*) selection=${selection#随便说个};;
        随便放个*) selection=${selection#随便放个};;
        播放一个*) selection=${selection#播放一个};;
        播放个*) selection=${selection#播放个};;
        播放*) selection=${selection#播放};;
        讲一个*) selection=${selection#讲一个};;
        讲个*) selection=${selection#讲个};;
        说一个*) selection=${selection#说一个};;
        说个*) selection=${selection#说个};;
        放一个*) selection=${selection#放一个};;
        放个*) selection=${selection#放个};;
        来一个*) selection=${selection#来一个};;
        来个*) selection=${selection#来个};;
        我要听一个*) selection=${selection#我要听一个};;
        我要听个*) selection=${selection#我要听个};;
        我要听*) selection=${selection#我要听};;
        我想听一个*) selection=${selection#我想听一个};;
        我想听个*) selection=${selection#我想听个};;
        我想听*) selection=${selection#我想听};;
        要听一个*) selection=${selection#要听一个};;
        要听个*) selection=${selection#要听个};;
        要听*) selection=${selection#要听};;
        想听一个*) selection=${selection#想听一个};;
        想听个*) selection=${selection#想听个};;
        想听*) selection=${selection#想听};;
        听一个*) selection=${selection#听一个};;
        听个*) selection=${selection#听个};;
        听*) selection=${selection#听};;
        讲*) selection=${selection#讲};;
        说*) selection=${selection#说};;
        放*) selection=${selection#放};;
    esac
    selection=$(printf '%s' "$selection" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
    if printf '%s\n' "$selection" | grep -Eq '([0-9]|零|〇|一|二|两|三|四|五|六|七|八|九|十|百)(集|话|期|章|回|篇|部)'; then
        selection=${selection%故事}
        selection=${selection%的}
        scope=story; music_title=$selection; request_text="讲故事：$selection"
        return 0
    fi
    case "$selection" in
        ''|故事|儿童故事|小孩故事|宝宝故事|少儿故事|幼儿故事|小故事|好听的故事|经典故事|随机故事|随便故事)
            scope=theme; selection=儿童故事; request_text='随机讲儿童故事';;
        *睡前*|*晚安*|*哄睡*|*摇篮故事*|*催眠故事*)
            scope=theme; selection=睡前故事; request_text='随机讲睡前故事';;
        *童话*|*安徒生*|*格林童话*|*公主故事*|*王子故事*)
            scope=theme; selection=童话故事; request_text='随机讲童话故事';;
        *成语*)
            scope=theme; selection=成语故事; request_text='随机讲成语故事';;
        *寓言*|*伊索*|*哲理故事*)
            scope=theme; selection=寓言故事; request_text='随机讲寓言故事';;
        *神话*)
            scope=theme; selection=神话故事; request_text='随机讲神话故事';;
        西游记|西游记故事|西游故事|孙悟空故事|美猴王故事)
            scope=theme; selection=西游记; request_text='随机讲西游记故事';;
        三国|三国故事|三国演义|三国演义故事)
            scope=theme; selection=三国故事; request_text='随机讲三国故事';;
        *历史*|*名人故事*|*古代故事*|*五千年*)
            scope=theme; selection=历史故事; request_text='随机讲历史故事';;
        *科普*|*十万个为什么*|*科学故事*|*百科故事*|*宇宙故事*|*太空故事*|*自然故事*)
            scope=theme; selection=科普故事; request_text='随机讲科普故事';;
        *恐龙*)
            scope=theme; selection=恐龙故事; request_text='随机讲恐龙故事';;
        *动物故事*|*小动物*|*森林故事*|*昆虫故事*)
            scope=theme; selection=动物故事; request_text='随机讲动物故事';;
        *绘本*|*图画书*|*早教故事*|*启蒙故事*)
            scope=theme; selection=绘本故事; request_text='随机讲绘本故事';;
        *习惯*|*情商*|*安全故事*|*礼貌故事*|*品德故事*|*勇敢故事*)
            scope=theme; selection=习惯养成; request_text='随机讲习惯养成故事';;
        *民间*|*传统故事*|*节日故事*)
            scope=theme; selection=民间故事; request_text='随机讲民间故事';;
        *侦探*|*探险*|*冒险*|*奇幻故事*|*魔法故事*)
            scope=theme; selection=侦探冒险; request_text='随机讲侦探冒险故事';;
        *古诗*|*唐诗*|*诗词*|*国学*|*三字经*|*弟子规*|*论语*)
            scope=theme; selection=诗词国学; request_text='随机讲诗词国学故事';;
        *名著*|*水浒*|*红楼梦*|*一千零一夜*)
            scope=theme; selection=经典名著; request_text='随机讲经典名著故事';;
        *)
            # Specific story title (e.g. 三只小猪的故事 -> 三只小猪)
            case "$selection" in
                *的故事) selection=${selection%的故事};;
                *故事)
                    if [ "${#selection}" -gt 6 ]; then selection=${selection%故事}; fi;;
            esac
            selection=$(printf '%s' "$selection" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
            if [ -z "$selection" ]; then
                scope=theme; selection=儿童故事; request_text='随机讲儿童故事'
            else
                scope=story; music_title=$selection; request_text="讲故事：$selection"
            fi;;
    esac
}

story_bili_search() { media_catalog fetch_story_bili_search "$@"; }
fetch_story_bili_search() {
    local smode="$1" query="$2" req="$3" page="${4:-}"
    set -- --data-urlencode 'search_type=video' --data-urlencode "keyword=$query"
    [ -z "$page" ] || set -- "$@" --data-urlencode "page=$page"
    bili_api x/web-interface/wbi/search/type --parse-catalog "$smode" "$req" '' "$@"
}

# Search once with split title tokens, then match original and alternate titles
# against the same response. Keep the original title for cache and playback.
story_page_matches() {
    local page_tail= exact= rc=0
    page_tail=$(mktemp "$state_dir/story-tail.XXXXXXXX") || page_tail=
    exact=$("$@") || rc=$?
    if [ "$rc" = 0 ] && [ -n "$exact" ]; then
        printf '%s\n' "$exact"
        if [ -s "$page_tail" ]; then
            # Only a queue candidate, never a substitute for the requested first track.
            printf '%s\n' '#story-page'
            head -n 16 "$page_tail"
        fi
    fi
    [ -z "$page_tail" ] || rm -f "$page_tail"
    return "$rc"
}

story_search_title() {
    local platform="$1" title="$2" credit="${3:-}" variants variant words query= alts= rows=
    variants=$(music_numeral_variants_clean "$title")
    query=$(music_title_terms "${variants:-$title}")
    [ -n "$query" ] || query=$title
    while IFS= read -r variant; do
        [ -n "$variant" ] || continue
        words=$variant
        case "$variant" in
            *的*) words=$(music_de_to_space "$variant"); words=${words:-$variant};;
        esac
        if [ "$variant" != "$title" ]; then
            alts="${alts:+$alts$newline}story|${variant}|"
        fi
        if [ "$words" != "$variant" ]; then
            alts="${alts:+$alts$newline}story|${words}|"
        fi
    done <<STORY_VARIANTS
${variants:-$title}
STORY_VARIANTS
    query=$(music_with_full_suffix "${credit:+$credit }$query 儿童故事")
    if [ -n "$(printf '%s\n' "$title" | awk '/([0-9]|零|〇|一|二|两|三|四|五|六|七|八|九|十|百)(集|话|期|章|回|篇|部)/ {print}')" ]; then
        case "$platform" in
            bili) rows=$(story_bili_search story-cat "$query" 儿童故事 1) || return $?;;
            douyin) rows=$(douyin_search story-cat "$query" 儿童故事 - 1) || return $?;;
            *) return 1;;
        esac
        # Keep adjacent candidates separate from the exact requested episode.
        [ -z "$page_tail" ] || printf '%s\n' "$rows" >"$page_tail"
        rows=$(printf '%s\n' "$rows" | story_plan start "$title" 0)
        [ -n "$rows" ] || return 1
        printf '%s\n' "$rows"
        return 0
    fi
    case "$platform" in
        bili) rows=$(bili_alt_search_title="$alts" story_bili_search story "$query" "$title") || return $?;;
        douyin) rows=$(douyin_alt_titles="$alts" douyin_search story "$query" "$title" "-" 1) || return $?;;
        *) return 1;;
    esac
    [ -n "$rows" ] || return 1
    printf '%s\n' "$rows" | REQUEST="$title" awk -F '\t' '
        NF>=6 && $6=="full" {
            if(index($4,ENVIRON["REQUEST"])) print
            else later[++n]=$0
        }
        END { for(i=1;i<=n;i++) print later[i] }'
}

# Multi-page randomized story catalog across Bilibili (pages 1..5, different buckets, strict anti-repeat!)
story_bili_catalog() {
    local req_page="${1:-}" rows= filtered= seed cat_eff bcount bucket page step part q cidx
    seed=$(music_random_seed 2>/dev/null || printf 17)
    if [ "$scope" = story ]; then
        story_page_matches story_search_title bili "$selection"
        return $?
    fi
    # Category / generic random story: rotate across 17 sub-categories when selection=儿童故事,
    # and advance persistent page cursor across pages 1..5 so Page 1 never repeats!
    local base_page
    if [ -n "$req_page" ]; then
        base_page=$req_page
    else
        base_page=$(story_pick_page "$selection" "$seed")
    fi
    local step_list='0'
    [ -z "$req_page" ] || step_list='0'
    for step in $step_list; do
        public_network_allowed || return 5
        ! bili_in_cooldown || break
        if [ "$selection" = 儿童故事 ]; then
            cidx=$(( ((seed + step * 5) % 17) + 1 ))
            cat_eff=$(story_category_list | sed -n "${cidx}p")
        else
            cat_eff=$selection
        fi
        bcount=$(story_category_bucket_count "$cat_eff")
        bucket=$(( (seed + step * 3) % bcount ))
        page=$(( ((base_page - 1 + step) % 5) + 1 ))
        if [ "$step" = 0 ]; then
            q=$(story_category_hashtag "$cat_eff" "$seed")
        else
            q=$(story_category_query "$cat_eff" "$bucket")
            page=1
        fi
        part=$(story_bili_search page-story-cat "$q" "$cat_eff" "$page") || part=
        if [ -z "$part" ] && [ -z "$req_page" ] && [ "$step" = 0 ] && ! bili_in_cooldown; then
            q=$(story_category_query "$cat_eff" "$bucket")
            part=$(story_bili_search page-story-cat "$q" "$cat_eff" 1) || part=
        fi
        [ -n "$part" ] || continue
        part=$(printf '%s\n' "$part" | story_filter_played | story_plan start "" 0)
        [ -n "$part" ] || continue
        rows=${rows:+$rows$newline}$part
        [ -n "$rows" ] && break
    done
    if [ -n "$rows" ]; then
        printf '%s\n' "$rows" | SEED="$seed" awk -F '\t' '
            BEGIN { srand(ENVIRON["SEED"] + 0); n = 0 }
            NF >= 6 && !seen[$1]++ { r[++n] = $0 }
            END {
                for (i = n; i > 1; i--) { j = int(rand() * i) + 1; t = r[i]; r[i] = r[j]; r[j] = t }
                lim = n > 15 ? 15 : n
                for (i = 1; i <= lim; i++) print r[i]
            }
        '
        return 0
    fi
    return 1
}

# Multi-page randomized story catalog across Douyin (pages 1..5 -> offset 0,12,24,36,48, strict anti-repeat!)
story_douyin_catalog() {
    local req_page="${1:-}" rows= seed cat_eff bcount bucket page step part q cidx
    if douyin_in_cooldown; then return 13; fi
    seed=$(music_random_seed 2>/dev/null || printf 29)
    if [ "$scope" = story ]; then
        story_page_matches story_search_title douyin "$selection"
        return $?
    fi
    local base_page
    if [ -n "$req_page" ]; then
        base_page=$req_page
    else
        base_page=$(story_pick_page "$selection" "$seed")
    fi
    local step_list='0'
    [ -z "$req_page" ] || step_list='0'
    for step in $step_list; do
        ! douyin_in_cooldown || break
        if [ "$selection" = 儿童故事 ]; then
            cidx=$(( ((seed + base_page * 3 + step * 5) % 17) + 1 ))
            cat_eff=$(story_category_list | sed -n "${cidx}p")
        else
            cat_eff=$selection
        fi
        bcount=$(story_category_bucket_count "$cat_eff")
        bucket=$(( (seed + base_page + step * 3) % bcount ))
        if [ "$step" = 0 ]; then
            if [ $(( (seed + base_page) % 3 )) -eq 0 ]; then
                q=$(story_category_query "$cat_eff" "$bucket")
            else
                q=$(story_category_hashtag "$cat_eff" "$((seed + base_page))")
            fi
        else
            q=$(story_category_query "$cat_eff" "$bucket")
        fi
        [ "$step" = 0 ] || sleep 2.0
        # Always use page=1 (offset=0) so Douyin never triggers is_load_more verify_check!
        part=$(douyin_search story-cat "$q" "$cat_eff" "-" 1) || part=
        [ -n "$part" ] || continue
        part=$(printf '%s\n' "$part" | story_filter_played | story_plan start "" 0)
        [ -n "$part" ] || continue
        rows=${rows:+$rows$newline}$part
        [ -z "$rows" ] || break
    done
    if [ -n "$rows" ]; then
        printf '%s\n' "$rows" | douyin_shuffle_rows "$seed"
        return 0
    fi
    return 1
}

story_play_from_sources() {
    local rows= failure=0 sp_mode page_tail= page_extra= from_cache=0
    public_clear_idle_scratch
    local old_req_pid=
    { read -r _ old_req_pid _ <"$state_dir/play-request"; } 2>/dev/null || old_req_pid=
    public_request_begin || return 4
    public_reclaim_old_tasks "$old_req_pid"
    # Retire the previous queue before releasing the shared player lock for lookup.
    local previous_owner=
    { read -r previous_owner <"$state_dir/owner"; } 2>/dev/null || :
    local auth_failed=0
    music_account_ready || auth_failed=1
    if [ "$auth_failed" = 1 ] || [ "$previous_owner" = music ] || [ "$previous_owner" = video ]; then
        public_retire_player || return 4
        public_teardown_music
        public_request_begin || return 4
    fi
    [ "$auth_failed" = 0 ] || return 7
    music_trace request
    sp_mode=$(music_source_priority_mode)
    music_log "[提示] 故事点播 入口=$music_entry 模式=$scope 分类/故事=${selection:-儿童故事} 策略=$sp_mode"

    # Old ID caches lack uploader, date and content classification. Use a fresh story feed.
    failure=0
    flock -u 9
    case "$sp_mode" in
        douyin_only)
            rows=$(public_network story_douyin_catalog) || failure=$?;;
        bili_only)
            rows=$(public_network story_bili_catalog) || failure=$?;;
        douyin_first)
            if douyin_account_ready && ! douyin_in_cooldown; then
                rows=$(public_network story_douyin_catalog) || failure=$?
            fi
            if [ -z "$rows" ] && ! douyin_auth_expired && bili_account_ready; then
                failure=0
                rows=$(public_network story_bili_catalog) || failure=$?
            fi;;
        *)
            if bili_account_ready; then
                rows=$(public_network story_bili_catalog) || failure=$?
            fi
            if [ -z "$rows" ] && ! bili_auth_expired && douyin_account_ready && ! douyin_in_cooldown; then
                failure=0
                rows=$(public_network story_douyin_catalog) || failure=$?
            fi;;
    esac
    public_lock_refill && public_request_current "$public_request" || return 9
    if music_auth_check_prompt >/dev/null; then return 7; fi
    [ "$failure" != 5 ] || return 9

    if [ -z "$rows" ]; then
        music_log "故事点播失败 模式=$scope 故事=${selection:-儿童故事}"
        return 1
    fi
    public_prepare_play_context || {
        failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
    }
    if public_begin_pick "$rows"; then return 0; else failure=$?; fi
    if [ "$failure" = 1 ]; then
        local sfb_rows= sfb_rc=0
        if [ "$sp_mode" = douyin_first ] && [ "${rows#douyin-aac:}" != "$rows" ] && bili_account_ready && ! bili_in_cooldown; then
            flock -u 9
            sfb_rows=$(public_network story_bili_catalog) || sfb_rc=$?
            public_lock_refill && public_request_current "$public_request" || return 9
            [ "$sfb_rc" != 5 ] || return 9
        elif [ "$sp_mode" = bili_first ] && [ "${rows#bilibili:}" != "$rows" ] && douyin_account_ready && ! douyin_in_cooldown; then
            flock -u 9
            sfb_rows=$(public_network story_douyin_catalog) || sfb_rc=$?
            public_lock_refill && public_request_current "$public_request" || return 9
            [ "$sfb_rc" != 5 ] || return 9
        fi
        if [ -n "$sfb_rows" ]; then
            music_log "故事主源起播未通过 回退备源 分类=${selection:-儿童故事}"
            if public_begin_pick "$sfb_rows"; then return 0; else failure=$?; fi
        fi
    fi
    if [ "$failure" = 3 ] && [ "${LX06_MCP_SESSION:-0}" = 1 ] && public_defer_pcm_pick "$rows"; then return 0; fi
    case "$failure" in 2|4) return 4;; 3) return 3;; 5) return 9;; esac
    return 8
}

public_track_ended() {
    local duration="$1" position="$2" elapsed="$3" remaining
    [ "$duration" -gt 0 ] && [ "$elapsed" -ge 0 ] && [ "$elapsed" -le 6000 ] || return 1
    [ "$(public_player_key)" = idle ] || return 1
    remaining=$((duration - position))
    [ "$remaining" -ge 0 ] && [ "$remaining" -le "$((elapsed + 1500))" ]
}

# The local M4A decoder can pin position at EOF without changing status.
# Require an unchanged terminal position; ordinary buffering and pauses
# before the end must not advance the queue.
public_pinned_eof() {
    { [ "$1" = 哔哩哔哩 ] || [ "$1" = 抖音 ]; } && [ "$2" -gt 0 ] && [ "$3" -ge "$2" ] &&
        [ "$3" = "$4" ] && [ "$5" -ge 2000 ]
}

public_read_mode() {
    queue_mode=ordered
    queue_resume=ordered
    if [ -f "$state_dir/mode" ]; then
        read -r queue_mode queue_resume <"$state_dir/mode" || :
        case "$queue_mode" in ordered|single|shuffle) ;; *) queue_mode=ordered;; esac
        case "$queue_resume" in shuffle) ;; *) queue_resume=ordered;; esac
    fi
}

# Exact aliases only. A title that contains one of these words still goes to search.
public_mode_word() {
    case "$1" in
        single|单曲循环|开启单曲循环|打开单曲循环|这首歌单曲循环) printf '%s\n' single;;
        ordered|顺序播放|按顺序播放|按歌单顺序播放|切换到顺序播放) printf '%s\n' ordered;;
        shuffle|随机播放|打乱播放|打乱歌单|切换到随机播放) printf '%s\n' shuffle;;
        cancel|取消单曲循环|关闭单曲循环|退出单曲循环|不要单曲循环) printf '%s\n' cancel;;
        *) return 1;;
    esac
}

public_set_mode() {
    local target="$1" message
    public_can_set_mode || error '请先播放一首歌，再切换播放方式。'
    public_read_mode
    case "$target" in
        single) [ "$queue_mode" = single ] || queue_resume=$queue_mode; queue_mode=single; message='已开启故事循环。';;
        ordered) queue_mode=ordered; queue_resume=ordered; message='已切换到顺序播放。';;
        shuffle) queue_mode=shuffle; queue_resume=shuffle; message='已切换到随机播放。';;
        cancel) [ "$queue_mode" != single ] || queue_mode=$queue_resume; message='已取消故事循环。';;
        *) return 1;;
    esac
    printf '%s %s\n' "$queue_mode" "$queue_resume" >"$state_dir/mode.new" &&
        mv -f "$state_dir/mode.new" "$state_dir/mode" || error '未能保存播放方式。'
    music_trace mode-applied
    public_clear_prepared
    local _ed=1
    case "$target" in
        single) _ed=$(music_end_dialog_flag end_dialog_single);;
        cancel) _ed=$(music_end_dialog_flag end_dialog_cancel_single);;
    esac
    printf '{"code":0,"end_dialog":%s,"mode":"%s","message":"%s"}\n' "$_ed" "$queue_mode" "$message"
}

public_can_set_mode() {
    local slot
    [ -s "$state_dir/public-queue" ] &&
        { read -r slot <"$state_dir/public-slot"; } 2>/dev/null &&
        public_read_receipt || return 1
    case "$slot" in a|b) ;; *) return 1;; esac
    [ -s "$state_dir/public-$slot.m4a" ] || [ -d "$state_dir/public-$slot.pcm" ]
}

public_next_index() {
    if [ "$1" = single ]; then printf '%s\n' "$2"; return; fi
    [ "$2" -lt "$3" ] || return 1
    printf '%s\n' "$(($2+1))"
}

public_clear_prepared() {
    rm -f "$state_dir/prepared" "$state_dir/prepared.new" "$state_dir/prepared.m4a"
}

# Resolve another complete copy before advancing past an unavailable song.
# The caller holds control.lock and still owns the current playlist.
public_store_queue_source() {
    local index="$1" previous="$2" row="$3"
    [ "$row" != "$previous" ] || return 0
    [ "$(sed -n "${index}p" "$state_dir/public-queue")" = "$previous" ] || return 1
    { printf '%s\n' "$row"; cat "$state_dir/public-queue"; } |
        awk -v "line=$index" 'NR == 1 { replacement=$0; next } NR == line+1 { $0=replacement } { print }' \
            >"$state_dir/public-queue.new" || return 1
    mv -f "$state_dir/public-queue.new" "$state_dir/public-queue" || return 1
    music_trace queue-source-replaced
}

# The current slot remains intact while searching/downloading a replacement.
# Only a candidate that failed before touching the player (code 1) can be
# skipped. Memory limits or an unconfirmed submission must end the attempt.
public_start_next() {
    local current_index="$1" size="$2" current_slot="$3" mode="$4" verb="${5:-next}"
    local candidate_slot reuse
    previous_from_history=0
    case "$verb" in
        replay) next_index=$current_index;;
        previous)
            [ "$size" -gt 1 ] || return 1
            next_index=$(tail -n 1 "$state_dir/history" 2>/dev/null) || next_index=
            case "$next_index" in ''|*[!0-9]*) next_index=0;; esac
            if [ "$next_index" -ge 1 ] && [ "$next_index" -le "$size" ] && [ "$next_index" != "$current_index" ]; then
                previous_from_history=1
            else
                [ "$current_index" -gt 1 ] || return 1
                next_index=$((current_index-1))
            fi;;
        next)
            next_index=$(public_next_index "$mode" "$current_index" "$size") || return 1;;
        *) return 1;;
    esac
    case "$current_slot" in a) candidate_slot=b;; *) candidate_slot=a;; esac
    reuse=
    if [ "$next_index" = "$current_index" ]; then
        if [ ! -d "$state_dir/public-$current_slot.pcm" ] && ! public_pcm_binary >/dev/null; then
            candidate_slot=$current_slot
            reuse=repeat
        fi
    fi
    # Never step over an unavailable episode.
    next_slot=$candidate_slot
    next_row=$(sed -n "${next_index}p" "$state_dir/public-queue") || return 1
    [ -n "$next_row" ] || return 1
    next_original_row=$next_row
    public_start "$next_row" "$candidate_slot" "$reuse"
}

public_announce_skip() {
    local title
    [ "${announced_skip:-}" != "$refill_skip" ] || return 0
    IFS="$tab" read -r _ _ _ title _ <<EOF
$1
EOF
    [ -n "$title" ] && [ "${#title}" -le 112 ] || return 0
    announced_skip=$refill_skip
    printf '%s\t%s\n' "$refill_skip" "$title" >"$state_dir/skip-title.new" &&
        mv -f "$state_dir/skip-title.new" "$state_dir/skip-title" || return 0
    music_trace skip-title-ready
    [ "$skip_entry" = official ] || return 0
    if [ -n "${announce_pid:-}" ] && kill -0 "$announce_pid" 2>/dev/null; then return 0; fi
    (
        exec 9>&-
        music_trace skip-speech-start
        /bin/wakeup.sh --lx06-music-announce "播放故事$title"
        music_trace skip-speech-end
    ) </dev/null >/dev/null 2>&1 &
    announce_pid=$!
}

public_update_history() {
    local previous="$1" index="$2" pop="$3"
    [ "$previous" != "$index" ] || return 0
    if [ "$pop" = 1 ]; then
        sed '$d' "$state_dir/history" >"$state_dir/history.new" || return 1
    else
        { tail -n 99 "$state_dir/history" 2>/dev/null || :; printf '%s\n' "$previous"; } >"$state_dir/history.new" || return 1
    fi
    mv -f "$state_dir/history.new" "$state_dir/history"
}

# Only stop a still-owned terminal snapshot. After a failed continuation,
# a pause or an unidentifiable player must retain its cache.
public_finish_eof() {
    local slot="$1" reply
    [ "$public_proven_eof" = 1 ] && public_refill_can_commit && public_snapshot || return 1
    public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 1
    if [ "$(public_player_key)" != idle ]; then
        public_refill_can_commit && public_snapshot &&
            public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 1
        if [ "$(public_player_key)" != idle ]; then
            reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] || return 1
        fi
    fi
    public_refill_can_commit || return 1
    public_reclaim_stopped_cache "$slot" || return 1
    [ ! -f "$state_dir/public-slot" ] || return 1
    music_stock_light off || :
}

public_refill() {
    local scope="$5" selection="$6" marked= current index=1 slot next_slot total origin
    local last_duration="$1" last_pos="$2" last_clock="$3" now manual next_index next_row next_original_row result
    local failures=0 unknown_since= advancing=1 transition key current_player_key position stamp busy ended=0
    local terminal_since= terminal_pos= last_busy=0 stream_failed
    local public_guard_key public_guard_position public_guard_stamp public_automatic public_proven_eof
    local refill_receipt="${4:-}" playlist_gen="${4:-}" refill_mode public_receipt skip_id refill_skip light_position same_track
    local build_until=0 build_pid= next_mode skip_action skip_entry command old_index previous_from_history=0
    local unseen_cnt=0
    local announced_skip= next_tit= next_art=
    local memory_retry_at=0 memory_retry_skip= memory_retry_until=0
    local lamp_state= lamp_update_at=0 next_lamp
    local stock_guard_until=$((last_clock + 12000)) stock_guard_next=0 _sg_info
    total=$(wc -l <"$state_dir/public-queue") || return 1
    [ "$total" -gt 0 ] && [ "$total" -le 100 ] || return 1
    current=$(sed -n '1p' "$state_dir/public-queue") || return 1
    read -r slot <"$state_dir/public-slot" || return 1
    public_refill_still_owns || { music_trace worker-rejected; return 1; }
    renice 10 "$$" >/dev/null 2>&1 || :
    music_trace worker-admitted
    local planned_receipt= planned_skip=
    music_ring_start
    while [ -f "$state_dir/public-slot" ]; do
        sleep 0.2
        flock -n 9 || continue
        public_refill_still_owns || return 0
        if [ -d "$state_dir/public-$slot.pcm" ] && now=$(uptime_millis) &&
           [ "$now" -lt "$stock_guard_until" ] && [ "$now" -ge "$stock_guard_next" ]; then
            stock_guard_next=$((now + 1000))
            if _sg_info=$(status) && player_fields "$_sg_info"; then
                case "$play_status:$play_type" in
                    1:3|1:5|2:3|2:5) stop_player >/dev/null 2>&1 || : ;;
                esac
            fi
        fi
        if public_request_current; then
            flock -u 9
            continue
        fi
        if ! public_snapshot; then
            terminal_since= terminal_pos=
            music_stock_light gain-only || :
            flock -u 9
            failures=$((failures + 1))
            # Unknown player state is not permission to unlink its files.
            if [ "$failures" -ge 20 ]; then public_note_exit status-unavailable; return 1; fi
            continue
        fi
        failures=0
        IFS="$tab" read -r _ _ origin _ <<EOF
$current
EOF
        if ! now=$(uptime_millis) || ! public_read_player_key; then
            terminal_since= terminal_pos=
            music_stock_light gain-only || :
            flock -u 9
            # Speech may temporarily obscure player metadata. Persistent
            # unidentifiable playback is never a reason to take over or unlink.
            if [ -n "$now" ]; then
                unknown_since=${unknown_since:-$now}
                if [ "$((now - unknown_since))" -ge 90000 ]; then
                    public_note_exit unidentified-player
                    return 1
                fi
            fi
            continue
        fi
        key=$current_player_key
        unknown_since=
        position=$play_position stamp=$now
        light_position=
        same_track=1
        case "$key" in
            idle) light_position=off;;
            [12]::*)
                if [ "$play_duration" != "$last_duration" ] || [ "$position" -lt "$last_pos" ] ||
                   [ "$((position - last_pos))" -gt "$((now - last_clock + 1500))" ]; then
                    ended=0 advancing=0 terminal_since= terminal_pos=
                    # Stock wake/TTS can reopen the same file and reset the
                    # reported position. Only an exact file match re-anchors it.
                    if public_player_holds_slot "$slot"; then
                        last_duration=$play_duration last_pos=$position last_clock=$now
                        music_trace refill-rebased
                    else
                        same_track=0
                    fi
                fi
                if [ "$same_track" = 1 ]; then
                    light_position=$position
                    if [ "$play_status" = 2 ] || [ "$position" -ge "$play_duration" ]; then light_position=off; fi
                fi;;
        esac
        if [ -n "$light_position" ] && [ ! -e "$state_dir/pending-slot" ] && ! public_request_current; then
            if [ "$light_position" = off ]; then next_lamp=off; else next_lamp=play; fi
        else
            light_position=gain-only next_lamp=gain-only
        fi
        # PCM focus changes are published by the native wake hooks and
        # sampled by the renderer. Avoid spawning the LED status pipeline
        # twice a second during otherwise steady playback.
        if [ ! -d "$state_dir/public-$slot.pcm" ] || [ "$lamp_state" != "$next_lamp" ] ||
           [ "$now" -ge "$lamp_update_at" ]; then
            music_stock_light "$light_position" || :
            lamp_state=$next_lamp lamp_update_at=$((now + 1400))
        fi
        if [ "$same_track" = 1 ] && [ "$key" != idle ] && [ "$play_duration" -gt 0 ] &&
           [ "$position" -ge $((play_duration*9/10)) ] && [ "$marked" != "$refill_receipt" ]; then
            story_mark_played "$current" "$selection" && marked=$refill_receipt || :
        fi
        skip_id= skip_action=
        if [ -e "$state_dir/skip" ] && ! public_read_skip; then rm -f "$state_dir/skip"; fi
        if [ -n "${build_pid:-}" ] && ! kill -0 "$build_pid" 2>/dev/null; then
            total=$(wc -l <"$state_dir/public-queue") || return 1
            [ "$total" -gt 0 ] && [ "$total" -le 100 ] || return 1
            build_pid=
        fi
        # A manual request shares any ongoing prefetch. A later request can
        # retry a miss, but never repeat a lookup on every refill poll.
        if [ -n "$build_pid" ] && [ "$skip_action" = next ]; then planned_skip=$skip_id; fi
        if [ -z "$build_pid" ] && [ "$index" = "$total" ] && [ "$total" -lt 100 ] &&
           { [ "$planned_receipt" != "$refill_receipt" ] ||
             { [ "$skip_action" = next ] && [ "$skip_id" != "$planned_skip" ]; }; }; then
            public_read_mode
            if { [ -n "$skip_id" ] && [ "$skip_action" = next ]; } ||
               { [ -z "$skip_id" ] && [ "$queue_mode" != single ] && ! public_dialog_busy 1 &&
                 { [ "$key" = idle ] || { [ "$play_status" = 1 ] && [ "$play_duration" -gt 0 ] &&
                   [ "$((play_duration-position))" -le 30000 ] && [ "$position" -ge "$((play_duration/2))" ]; }; }; }; then
                planned_receipt=$refill_receipt
                planned_skip=$skip_id
                build_until=$((now + 22000))
                public_build_queue "$playlist_gen" "$current" "$total" "$refill_receipt" 9>&- &
                build_pid=$!
            fi
        fi
        flock -u 9
        busy=0
        if public_music_switch_waits; then busy=1; fi
        if [ "$busy" != "$last_busy" ]; then
            if [ "$busy" = 1 ]; then music_trace refill-dialog; else music_trace refill-owned; fi
            last_busy=$busy
        fi
        transition=
        case "$key" in
            idle)
                stream_failed=0
                if public_pcm_state "$slot"; then
                    ended=0
                    case "$pcm_phase" in done|error) public_pcm_note_finish "$slot";; esac
                    [ "$pcm_phase" != done ] || ended=1
                    [ "$pcm_phase" != error ] || stream_failed=1
                elif [ ! -s "$state_dir/public-$slot.m4a" ]; then
                    ended=0 terminal_since= terminal_pos=
                elif { [ -n "$terminal_since" ] && [ "$((now - terminal_since))" -ge 2000 ]; } ||
                     { [ "$advancing" = 1 ] && public_track_ended "$last_duration" "$last_pos" "$((now - last_clock))"; }; then
                    ended=1
                    if flock -n 9; then
                        if public_refill_still_owns && [ ! -f "$state_dir/pending-slot" ] &&
                            (public_snapshot && [ "$(public_player_key)" = idle ]); then
                            printf '%s %s\n' "$refill_receipt" "$now" >"$state_dir/ended"
                        fi
                        flock -u 9
                    fi
                fi
                [ "$busy" = 0 ] || continue
                if [ -n "$skip_id" ]; then
                    transition=next
                elif [ "$ended" = 1 ]; then
                    transition=end
                elif [ "$stream_failed" = 1 ]; then
                    transition=failed
                else
                    flock -n 9 || continue
                    public_refill_still_owns || return 0
                    if [ ! -f "$state_dir/pending-slot" ] && [ ! -e "$state_dir/skip" ] && ! public_request_current; then
                        public_reclaim_stopped_cache "$slot" || :
                    fi
                    flock -u 9
                    if [ ! -f "$state_dir/public-slot" ]; then
                        public_note_exit stopped
                        music_stock_light off || :
                        return 0
                    fi
                    continue
                fi;;
            1::*|2::*)
                if [ "$same_track" = 0 ]; then
                    [ "$busy" = 0 ] || continue
                    public_note_exit track-changed
                    return 0
                fi
                ended=0
                if [ ! -d "$state_dir/public-$slot.pcm" ] && [ "$origin" = 哔哩哔哩 ] && [ "$position" -ge "$play_duration" ] && [ "$advancing" = 1 ]; then
                    if [ "$position" != "$terminal_pos" ]; then terminal_since=$now terminal_pos=$position; fi
                else
                    terminal_since= terminal_pos=
                    [ "$play_status" != 2 ] || advancing=0
                fi
                if [ -n "$skip_id" ]; then
                    transition=next
                elif [ -n "$terminal_since" ] && public_pinned_eof "$origin" "$play_duration" "$position" "$terminal_pos" "$((now - terminal_since))"; then
                    transition=end
                else
                    if [ "$play_status" = 1 ] && [ "$play_position" -gt "$last_pos" ]; then
                        last_pos=$play_position last_clock=$now advancing=1
                    fi
                    continue
                fi;;
            *)
                ended=0 advancing=0 terminal_since= terminal_pos=
                [ "$busy" = 0 ] && flock -n 9 || continue
                public_refill_still_owns || return 0
                if [ ! -e "$state_dir/pending-slot" ] && ! public_request_current && ! public_dialog_busy &&
                   public_reclaim_native_cache; then
                    public_note_exit foreign-track
                    return 0
                fi
                flock -u 9;;
        esac
        flock -n 9 || continue
        public_refill_still_owns || return 0
        [ "$(cat "$state_dir/public-slot" 2>/dev/null)" = "$slot" ] || return 0
        manual=0 public_automatic=1 public_proven_eof=0
        refill_skip=$skip_id command=next
        if [ "$transition" = next ]; then manual=1 public_automatic=0 command=${skip_action:-next}; fi
        if [ "$now" -lt "$memory_retry_at" ] &&
           { [ "$manual" = 0 ] || [ "$memory_retry_skip" = "$refill_skip" ]; }; then
            flock -u 9
            continue
        fi
        case "$transition" in end|failed) public_proven_eof=1;; esac
        if [ -f "$state_dir/pending-slot" ] || public_request_current || public_music_switch_waits || ! public_snapshot ||
           ! public_skip_unchanged || ! public_can_replace "$key" "$position" "$stamp" || ! public_guard_replacement; then
            flock -u 9
            continue
        fi
        public_read_mode
        if [ "$transition" = failed ]; then
            # The current stream has exhausted its resume attempts. Keep
            # the verified playlist moving without retrying bad bytes forever.
            [ "$queue_mode" != single ] || queue_mode=$queue_resume
            music_trace refill-stream-failed
        fi
        refill_mode="$queue_mode:$queue_resume"
        total=$(wc -l <"$state_dir/public-queue") || return 1
        [ "$total" -gt 0 ] && [ "$total" -le 100 ] || return 1
        if [ "$transition" = end ] && [ "$marked" != "$refill_receipt" ]; then
            story_mark_played "$current" "$selection" && marked=$refill_receipt || :
        fi
        unseen_cnt=$((total-index))
        if [ "$unseen_cnt" -le 0 ] && [ "$command" != replay ] && [ "$command" != previous ] &&
           { [ "$manual" = 1 ] || [ "$queue_mode" != single ]; } &&
           [ "$now" -lt "$build_until" ] && [ -n "${build_pid:-}" ] && kill -0 "$build_pid" 2>/dev/null; then
            flock -u 9
            continue
        fi
        if [ "$manual" != 1 ] && [ "$queue_mode" != single ] && [ "$unseen_cnt" -le 0 ] && [ "$public_proven_eof" = 1 ]; then
            if public_finish_eof "$slot"; then music_trace refill-eof-single-track; return 0; fi
            flock -u 9
            sleep 2
            continue
        fi
        if [ "$manual" = 1 ]; then
            if { [ "$total" -le 1 ] || { [ "$unseen_cnt" -le 0 ] && [ "$command" != previous ]; }; } && [ "$command" != replay ]; then
                public_note_exit next-unavailable
                public_skip_complete unavailable
                rm -f "$state_dir/skip"
                flock -u 9
                continue
            fi
            [ "$queue_mode" != single ] || queue_mode=$queue_resume
        fi
        next_mode=$queue_mode
        old_index=$index
        if public_start_next "$index" "$total" "$slot" "$next_mode" "$command"; then
            [ "$manual" != 1 ] || rm -f "$state_dir/skip"
            current=$next_row index=$next_index
        else
            result=$?
            if [ "$result" = 5 ]; then flock -u 9; continue; fi
            if [ "$result" = 2 ]; then
                [ "$manual" != 1 ] || rm -f "$state_dir/skip"
                flock -u 9
                if ! public_complete_pending "$next_slot" "$next_row" "$public_submission"; then
                    public_skip_complete unavailable
                    return 1
                fi
                current=$next_row index=$next_index
            else
                if [ "$result" = 4 ] && public_music_switch_waits; then flock -u 9; continue; fi
                if [ "$result" = 3 ]; then
                    now=$(uptime_millis) || return 1
                    if [ "$manual" = 1 ] && [ "$memory_retry_skip" != "$refill_skip" ]; then
                        memory_retry_skip=$refill_skip
                        memory_retry_until=$((now + 12000))
                    fi
                    if [ "$manual" = 0 ] || [ "$now" -lt "$memory_retry_until" ]; then
                        memory_retry_at=$((now + 3000 - manual * 1000))
                        music_trace refill-memory-retry
                        flock -u 9
                        continue
                    fi
                fi
                if [ "$manual" = 1 ]; then
                    public_note_exit "next-failed-$result"
                    public_skip_complete unavailable
                    rm -f "$state_dir/skip"
                    flock -u 9
                    continue
                fi
                public_note_exit "next-failed-$result"
                if public_finish_eof "$slot"; then return 0; fi
                flock -u 9
                sleep 2
                continue
            fi
        fi
        public_store_queue_source "$next_index" "${next_original_row:-$next_row}" "$next_row" || return 1
        # Bound a long series without ever wrapping playback to the start.
        if [ "$index" = "$total" ] && [ "$index" -ge 64 ] && [ "$command" = next ] && [ "$next_mode" != single ]; then
            tail -n 16 "$state_dir/public-queue" >"$state_dir/public-queue.new" &&
                mv -f "$state_dir/public-queue.new" "$state_dir/public-queue" || return 1
            index=16 next_index=16 total=16 old_index=15
            rm -f "$state_dir/history"
        fi
        public_commit_slot "$next_slot" "$next_index" || return 1
        scope="${5:-}" selection="${6:-}" bili_cache_save "$next_row" || :
        IFS="$tab" read -r _ _ _ next_tit next_art _ <<EOF
$next_row
EOF
        music_log "队列续播 索引=$index/$total 作者=${next_art:--} 故事=${next_tit:--}"
        public_skip_complete played
        public_clear_prepared
        public_update_history "$old_index" "$index" "$previous_from_history" || :
        refill_receipt=$public_submission
        memory_retry_at=0 memory_retry_skip= memory_retry_until=0
        music_trace queue-published
        slot=$next_slot
        last_pos=$play_position last_duration=$play_duration last_clock=$public_started_at advancing=1 ended=0
        terminal_since= terminal_pos=
        music_stock_light "$play_position" || :
        flock -u 9
    done
}

public_recover_playlist() {
    local slot="$1" submission="$2" first first_clean saved_scope= saved_selection= saved_artist= saved_request=
    case "$slot" in a|b) ;; *) return 1;; esac
    public_pending_matches "$slot" "$submission" || return 1
    IFS= read -r first <"$state_dir/pending-queue" || return 1
    local recovered from_cache=0
    recovered=$(cat "$state_dir/pending-queue") || return 1
    public_complete_pending "$slot" "$first" "$submission" || return 1
    if [ -f "$state_dir/pending-scope" ]; then
        { IFS= read -r saved_scope; IFS= read -r saved_selection; IFS= read -r saved_artist; IFS= read -r saved_request; IFS= read -r from_cache; } \
            <"$state_dir/pending-scope" || :
    fi
    first_clean=$(bili_sanitize_queue_row "$first")
    public_commit_slot "$slot" 1 || return 1
    scope="$saved_scope" public_begin_queue "$recovered" || return 1
    scope="$saved_scope" selection="$saved_selection" bili_cache_save "$first_clean" || :
    music_trace queue-published
    music_stock_light "$play_position" || :
    flock -u 9
    public_refill "$play_duration" "$play_position" "$public_started_at" "$submission" \
        "$saved_scope" "$saved_selection" "$saved_artist" "$saved_request"
}

story_word_in_csv() {
    local needle="$1" csv="$2"
    [ -n "$needle" ] && [ -n "$csv" ] || return 1
    awk -v needle="$needle" -v csv="$csv" 'BEGIN {
        gsub(/，/, ",", csv)
        n = split(csv, a, ",")
        for (i = 1; i <= n; i++) {
            gsub(/^[ \t]+|[ \t]+$/, "", a[i])
            if (a[i] != "" && a[i] == needle) exit 0
        }
        exit 1
    }'
}
story_classify_dispatch() {
    local raw="$1" clean saved cfg_next cfg_loop cfg_stop
    clean=$(printf '%s' "$raw" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//; s/(。|！|？|\.|!|\?)+$//')
    clean=$(printf '%s' "$clean" | sed -E 's/^(请帮我|麻烦帮我|麻烦你|请给我|帮我|给我|麻烦|请) *//')
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    cfg_stop=$(get "$saved" '@.values.story_stop_words' 2>/dev/null) || cfg_stop=
    cfg_next=$(get "$saved" '@.values.story_next_words' 2>/dev/null) || cfg_next=
    cfg_loop=$(get "$saved" '@.values.story_loop_words' 2>/dev/null) || cfg_loop=
    if [ -n "$cfg_stop" ] && story_word_in_csv "$clean" "$cfg_stop"; then printf 'stop\n'; return 0; fi
    if [ -n "$cfg_next" ] && story_word_in_csv "$clean" "$cfg_next"; then printf 'next\n'; return 0; fi
    if [ -n "$cfg_loop" ] && story_word_in_csv "$clean" "$cfg_loop"; then
        case "$clean" in *取消*|*关闭*|*退出*|*不要*|*结束*) printf 'mode-cancel\n';; *) printf 'mode-single\n';; esac
        return 0
    fi
    case "$clean" in
        停止讲故事|停止播放|停止播放故事|结束播放故事|停止播放音乐|停止音乐|闭嘴|不要讲故事了|别讲故事了|别讲了|不要讲了|关掉故事|退出故事|停止|结束讲故事|结束播放)
            printf 'stop\n';;
        下一个故事|换个故事|换一个故事|下一集|下一级|下一期|播放下一集|讲下一集|听下一集|换一集|下一首|下一首歌|下一个|换一个|切歌|跳过)
            printf 'next\n';;
        上一个故事|上一首|上一首歌|上一个)
            printf 'previous\n';;
        再讲一遍|重播|重新讲|重新播放)
            printf 'replay\n';;
        故事循环|循环讲故事|单曲循环故事|单曲循环|开启单曲循环|打开单曲循环|这个故事单曲循环)
            printf 'mode-single\n';;
        取消故事循环|关闭故事循环|退出故事循环|不要故事循环|取消单曲循环|关闭单曲循环|退出单曲循环|不要单曲循环)
            printf 'mode-cancel\n';;
        顺序播放|随机播放)
            printf 'mode\n';;
        *)
            printf 'play\n';;
    esac
}

if [ "${1:-}" = --mcp-tool ] || [ "${1:-}" = --official-command ]; then
    if [ "$1" = --official-command ]; then
        music_entry=official
        { IFS= read -r official_play_wake </tmp/lx06-native-wake; } 2>/dev/null || official_play_wake=
    else
        music_entry=mcp
    fi
    story_raw=${2:-}
    if [ "$1" = --mcp-tool ] && [ "$story_raw" = self.story.playback ]; then
        [ "$#" -eq 3 ] && [ -n "$3" ] || exit 2
        story_raw=$3
    fi
    case "$story_raw" in
        '{'*'}') story_raw=$(get "$story_raw" '@.query' 2>/dev/null || printf '%s' "$story_raw");;
    esac
    story_act=$(story_classify_dispatch "$story_raw")
    case "$story_act" in
        stop|next|previous|replay) set -- --music-mcp "$story_act" '';;
        mode-single) set -- --music-mcp mode single;;
        mode-cancel) set -- --music-mcp mode cancel;;
        mode) set -- --music-mcp mode "$story_raw";;
        *) set -- --music-mcp play "${story_raw:-儿童故事}";;
    esac
fi

if [ "${1:-}" = --official-music ]; then
    if [ "$#" != 3 ] || [ -z "$2" ] || [ -z "$3" ] || [ "${#3}" -gt 159 ]; then
        printf '%s\n' 'music-worker: invalid official launch arguments' >&2
        exit 2
    fi
    permit=/tmp/lx06-official-music-permit
    authorized=
    for attempt in 1 2 3 4 5 6 7 8 9 10; do
        if [ -f "$permit" ] && [ ! -L "$permit" ] && [ -O "$permit" ]; then
            read -r authorized <"$permit" || :
            [ "$authorized" != "$3" ] || break
        fi
        sleep 0.1
    done
    if [ "$authorized" != "$3" ]; then
        printf '%s\n' 'music-worker: official handoff canceled (no matching permit)' >&2
        exit 0
    fi
    rm -f "$permit"
    printf '%s\n' 'music-worker: official handoff accepted' >&2
    music_entry=official
    { IFS= read -r official_play_wake </tmp/lx06-native-wake; } 2>/dev/null || official_play_wake=
    official_token=$3
    case "$2" in
        next|previous|replay|resume|stop) set -- --music-mcp "$2" '';;
        *) if public_mode_word "$2" >/dev/null; then
               set -- --music-mcp mode "$2"
           else
               set -- --music-mcp play "$2"
           fi;;
    esac
fi

case "${1:-}" in
    --uninstall) [ "$#" -eq 1 ] || exit 2; uninstall_music_bundle; exit $?;;
    --web-action)
        case "${2:-}" in
            load)
                if ! prepare_music_bundle; then
                    printf '%s\n' '{"message":"音乐脚本组件初始化失败，请重新上传脚本。"}'
                    exit 1
                fi
                bili_login_status;;
            save)
                /usr/lib/lx06/script-settings save "$installed_script";;
            bilibili-login)
                if ! prepare_music_bundle; then
                    printf '%s\n' '{"message":"音乐脚本组件初始化失败，请重新上传脚本。"}'
                    exit 1
                fi
                if release=$(music_provider_release); then
                    exec sh "$release/login.sh" "$release/qr-png"
                fi
                for helper in /usr/lib/lx06/bilibili-qr "$portable_music_runtime/bilibili-qr" /tmp/lx06-bili-qr-runtime; do
                    [ -d "$helper" ] && [ ! -L "$helper" ] && [ -O "$helper" ] &&
                    [ -f "$helper/login.sh" ] && [ ! -L "$helper/login.sh" ] && [ -O "$helper/login.sh" ] &&
                    [ -x "$helper/qr-png" ] && [ ! -L "$helper/qr-png" ] && [ -O "$helper/qr-png" ] || continue
                    exec sh "$helper/login.sh" "$helper/qr-png"
                done
                printf '%s\n' '{"message":"哔哩哔哩扫码组件未安装。"}'
                exit 1;;
            bilibili-logout)
                bili_logout_action;;
            douyin-save-cookie)
                douyin_save_cookie_action;;
            douyin-logout)
                douyin_logout_action;;
            story-clear-played)
                story_clear_played_action;;
            *) exit 2;;
        esac
        exit $?;;
    --music-mcp)
        [ "$#" -eq 3 ] || exit 2
        if [ "$2" = play ] && [ -n "$bundled_music_sha" ]; then
            public_pcm_binary >/dev/null || error '请先升级到带音乐播放器的固件。'
            prepare_music_bundle || error '音乐脚本组件初始化失败，请重新上传脚本。'
        fi;;
    --story-public-refill) [ "$#" -eq 9 ] || exit 2;;
    --story-pending-refill) [ "$#" -eq 3 ] || exit 2;;
    --story-memory-retry) [ "$#" -eq 2 ] || exit 2;;
    *)
        prepare_music_bundle || exit 1
        printf '%s\n' '儿童故事脚本已就绪，请打开配置页设置（与音乐共用 B 站/抖音登录），小智可在「MCP 扩展」中添加本脚本。'
        exit 0;;
esac
umask 077
mkdir "$state_dir" 2>/dev/null || :
if [ ! -d "$state_dir" ] || [ -L "$state_dir" ] || [ ! -O "$state_dir" ]; then
    printf '%s\n' 'music-worker: invalid state directory' >&2
    exit 2
fi
chmod 700 "$state_dir" 2>/dev/null || :
# Keep focus through lookup, playback, refills and track changes. The kernel
# releases this shared lock when the last worker exits, including on SIGKILL.
[ ! -L "$state_dir/aux-focus.lock" ] || exit 2
exec 4>>"$state_dir/aux-focus.lock"
flock -s 4
exec 9>"$state_dir/control.lock"
if [ "$1" = --story-public-refill ]; then
    music_bg_log=1
    music_trace worker-entry
    trap 'case $? in 0) music_trace worker-return ;; *) music_trace worker-error ;; esac; music_refill_cleanup' EXIT
    trap 'music_trace worker-signal; exit 0' TERM INT
    shift
    public_refill "$@"
    exit 0
fi
if [ "$1" = --story-pending-refill ]; then
    music_bg_log=1
    music_trace worker-entry
    trap 'case $? in 0) music_trace worker-return ;; *) music_trace worker-error ;; esac; music_refill_cleanup' EXIT
    trap 'music_trace worker-signal; exit 0' TERM INT
    public_recover_playlist "$2" "$3"
    exit 0
fi
if [ "$1" = --story-memory-retry ]; then
    trap 'public_request_exit' EXIT
    public_resume_pcm_pick "$2"
    exit $?
fi
case "$2" in
stop|next|previous|replay|resume|mode)
    result=0
    public_control_lock || result=$?
    case "$result" in
        2) music_log '[信息] 播放请求已更新，忽略上一轮控制指令。'; exit 0;;
        1) error '播放器仍在切换，未能确认操作，请重试。';;
    esac;;
*) public_lock_refill || error '音箱正在切换歌单，请稍后再试。';;
esac
if [ "$music_entry" = official ]; then
    # A single bounded receipt proves which official dialog reached the
    # shared player. Keep only a digest and the action, never speech or ID.
    official_dialog=${official_token%:*}
    official_dialog=${official_dialog%:*}
    official_dialog=${official_dialog%:*}
    official_digest=$(printf '%s' "$official_dialog" | sha256sum) || official_digest=
    if [ -n "$official_digest" ]; then
        printf '%s %s\n' "${official_digest%% *}" "$2" >"$state_dir/official-receipt.new" &&
            mv -f "$state_dir/official-receipt.new" "$state_dir/official-receipt" || :
    fi
fi
case "$2" in
    resume)
        public_can_set_mode && read -r slot <"$state_dir/public-slot" || error '当前没有正在播放的故事。'
        if [ -d "$state_dir/public-$slot.pcm" ]; then
            public_pcm_state "$slot" && [ "$pcm_phase" = live ] || error '当前故事没有在播放。'
        else
            info=$(status) && player_fields "$info" && [ "$play_status" = 1 ] || error '当前故事没有在播放。'
        fi
        printf '%s\n' '{"code":0,"message":"正在继续播放当前故事。"}';;
    next|previous|replay)
        [ "$(cat "$state_dir/owner" 2>/dev/null)" = story ] || error '当前没有正在播放的故事。'
        music_trace "$music_entry-next"
        if [ -f "$state_dir/public-slot" ] && [ -s "$state_dir/public-queue" ] &&
           [ ! -e "$state_dir/pending-slot" ] && public_read_receipt && refill_running; then
            read -r skip_request </proc/sys/kernel/random/uuid && skip_now=$(uptime_seconds) || error '无法创建切歌请求。'
            rm -f "$state_dir/play-request"
            printf '%s %s %s %s %s\n' "$public_receipt" "$skip_request" "$((skip_now + 90))" "$2" "$music_entry" >"$state_dir/skip.new" &&
                mv -f "$state_dir/skip.new" "$state_dir/skip" || error '无法通知播放器切歌。'
            music_trace skip
            if [ "$music_entry" = official ]; then
                # The refill worker owns playback and its matching title.
                # Release Keeper so another voice command can arrive at once.
                printf '%s\n' '{"code":0,"message":"已受理故事切换。"}'
                exit 0
            fi
            skip_result=0
            public_wait_skip_result "$skip_request" || skip_result=$?
            case "$skip_result" in
                4) exit 0;;
                1) error '暂时没有找到可以接着播放的故事。';;
                2) error '下一集仍在准备中。';;
            esac
            case "$2" in
                next) message='已切换下一个故事。'; _ed=$(music_end_dialog_flag end_dialog_next);;
                previous) message='已切换上一个故事。'; _ed=$(music_end_dialog_flag end_dialog_previous);;
                replay) message='已重新播放当前故事。'; _ed=1;;
            esac
            music_log "[成功] $message"
            printf '{"code":0,"end_dialog":%s,"message":"%s"}\n' "$_ed" "$message"
        else
            error '当前没有正在播放的故事单。'
        fi;;
    stop)
        public_stop_media || error '无法确认播放器已停止，请重试。'
        music_log '[信息] 故事已停止播放'
        _ed=$(music_end_dialog_flag end_dialog_stop)
        printf '{"code":0,"end_dialog":%s,"message":"故事已停止。"}\n' "$_ed";;
    mode|play)
        music_trace "$music_entry-play"
        [ -n "$3" ] && [ "${#3}" -le 256 ] || exit 2
        text=$(printf '%s' "$3" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/[.!?]$//' -e 's/。$//' -e 's/！$//' -e 's/？$//')
        if mode=$(public_mode_word "$text"); then
            if [ "$mode" != shuffle ] || public_can_set_mode; then public_set_mode "$mode"; exit $?; fi
            text='随机讲故事'
            printf '%s\n' 'shuffle shuffle' >"$state_dir/mode.new" &&
                mv -f "$state_dir/mode.new" "$state_dir/mode" || error '未能保存播放方式。'
        elif [ "$2" = mode ]; then
            error '不支持的播放方式。'
        fi
        story_scope "${text:-儿童故事}"
        if [ "${LX06_MCP_SESSION:-0}" = 1 ]; then
            /bin/wakeup.sh --lx06-music-arm >/dev/null 2>&1 || :
        fi
        trap 'public_request_exit' EXIT
        trap 'exit 0' TERM INT
        if story_play_from_sources; then exit 0
        else
            failure=$?
            [ "$failure" != 9 ] || exit 0
            if [ "$failure" = 5 ] && ! public_request_current "$public_request"; then exit 0; fi
            if auth_msg=$(music_auth_check_prompt) && [ -n "$auth_msg" ]; then music_auth_error "$auth_msg"; fi
            case "$failure" in 1|8) public_request_current "$public_request" && public_missing_title;; esac
            case "$failure" in
                4) error '播放器暂未确认起播，请稍后查看播放状态。';;
                3) error '音箱当前可用内存不足，请稍后重试。';;
                7) error '请到管理页面登录对应账号，才可以点播。';;
                8) error '找到了相关故事，但暂时无法取得可播放的音频。';;
                9) error '本次点歌已取消或有更新的播放请求。';;
                5) error '部分音源暂时未响应，请稍后再试。';;
                6) error '只找到试听版本，未播放。';;
                1) error '暂时没有找到合适的未听儿童故事，请换个故事名或稍后再试。';;
                *) error '没有找到可播放的完整版。';;
            esac
        fi;;
    *) exit 2;;
esac
else
# 音源账号共享。续播只读取音乐曲库，播放历史与偏好不写入故事单。

set -e
music_entry=mcp
official_play_wake=
if [ "${media_official:-0}" = 1 ]; then
    music_entry=official
    { IFS= read -r official_play_wake </tmp/lx06-native-wake; } 2>/dev/null || official_play_wake=
fi
service_name=lx06-online-music
state_dir=/tmp/lx06-online-music
newline='
'
tab=$(printf '\t')
# Reserve working RAM for the stock audio pipeline and concurrent dialogue.
public_audio_reserve_kb=14336
music_log() {
    local _ts _tag _msg="$*" _lf=/tmp/lx06-keeper-logs/online_music_mcp.sh.log _sz
    _ts=$(date '+%Y-%m-%d %H:%M:%S' 2>/dev/null || :)
    case "$_msg" in
        '['*) _tag=;;
        缓存命中\ *|缓存未命中\ *|缓存更新\ *|缓存回退\ *) _tag='[信息] ';;
        已起播*|歌单就绪*|按需补歌单*|队列续播*) _tag='[成功] ';;
        *触发风控*|*冷却*|*回退*|*未通过*|*警告*|*跳过*) _tag='[警告] ';;
        *失败*|*错误*|*异常*|*无可用*) _tag='[错误] ';;
        *) _tag='[信息] ';;
    esac
    if ( umask 077; mkdir -p /tmp/lx06-keeper-logs 2>/dev/null || :
         if [ -f "$_lf" ] && [ ! -L "$_lf" ]; then
             _sz=$(wc -c <"$_lf" 2>/dev/null || echo 0)
             case "$_sz" in ''|*[!0-9]*) _sz=0;; esac
             [ "$_sz" -le 60000 ] || mv -f "$_lf" "$_lf.1" 2>/dev/null || :
         fi
         [ ! -L "$_lf" ] && printf '%s %s%s\n' "$_ts" "$_tag" "$_msg" >>"$_lf" ) 2>/dev/null; then
        :
    else
        printf '%s %s%s\n' "$_ts" "$_tag" "$_msg" >&2
    fi
}
# The MCP launcher may open this script by file descriptor. Resolve it before
# acquiring fd 9 below so the configured priorities and refill path stay tied
# to the installed script, even when that descriptor was 9.
installed_script=$(readlink -f "$0" 2>/dev/null) || installed_script=$0

player() { ubus -t 1 call mediaplayer "$@"; }
get() { printf '%s' "$1" | jsonfilter -e "$2"; }
status() {
    local reply code
    reply=$(ubus -S -t 2 call mediaplayer player_get_play_status) || return "$?"
    code=$(get "$reply" '@.code') || return 1
    [ "$code" = 0 ] || return 1
    get "$reply" '@.info'
}
stopped_status() {
    local attempt=1 info
    while [ "$attempt" -le 3 ]; do
        if info=$(status) && player_fields "$info"; then
            case "$play_status" in 0|3) return 0;; esac
        fi
        attempt=$((attempt + 1))
        [ "$attempt" -le 3 ] || break
        sleep 0.2
    done
    return 1
}
queue() { get "$1" '@.track_list[*]' || :; }

# Read the player fields from one snapshot. jsonfilter emits labelled
# values, so an absent field cannot shift the other fields into its position.
# jsonfilter can return status 1 after emitting the fields that do exist.
player_fields() {
    local fields item key value
    play_status= play_id= play_position= play_duration= play_type=
    fields=$(printf '%s' "$1" | jsonfilter \
        -e 'state=@.status' -e 'kind=@.media_type' -e 'id=@.play_song_detail.audio_id' \
        -e 'pos=@.play_song_detail.position' -e 'length=@.play_song_detail.duration') || :
    while [ -n "$fields" ]; do
        fields=${fields# }
        [ -n "$fields" ] || break
        case "$fields" in *';'*) ;; *) return 1;; esac
        item=${fields%%;*}
        fields=${fields#*;}
        case "$item" in 'export '*=*) ;; *) return 1;; esac
        key=${item%%=*}
        value=${item#*=}
        value=${value#\'}
        value=${value%\'}
        case "$value" in ''|*[!0-9]*) continue;; esac
        case "$key" in
            'export state') play_status=$value;;
            'export kind') play_type=$value;;
            'export id') play_id=$value;;
            'export pos') play_position=$value;;
            'export length') play_duration=$value;;
        esac
    done
    [ -n "$play_status" ]
}
# The stock player's common mode releases URL playback; "common" only pauses it.
stock_aux_active() {
    [ "$(player get_mdc_active_status 2>/dev/null | jsonfilter -e '@.player' 2>/dev/null)" = aux ]
}

stop_player() {
    stock_aux_active && return 1
    ubus -t 4 call mediaplayer player_play_operation '{"action":"stop","media":"common_mode"}'
}
next_track() {
    response=$(player player_play_operation '{"action":"next","media":"common"}') &&
        [ "$(get "$response" '@.code')" = 0 ]
}
stop_refill() { ubus -t 1 call service delete '{"name":"lx06-online-music"}' >/dev/null 2>&1 || :; }
error() { music_log "[警告] $1"; printf '{"code":1,"message":"%s"}\n' "$1"; exit 0; }

uptime_seconds() {
    local elapsed idle
    read -r elapsed idle < /proc/uptime || return 1
    printf '%s' "${elapsed%%.*}"
}

uptime_millis() {
    local elapsed whole fraction
    read -r elapsed _ </proc/uptime || return 1
    whole=${elapsed%.*}
    fraction=${elapsed#*.}
    case "$whole:$fraction" in *[!0-9:]*|:*|*:) return 1;; esac
    [ "${#fraction}" = 2 ] || return 1
    printf '%s\n' "$((whole * 1000 + (1$fraction - 100) * 10))"
}

# Only the worker observing a committed playlist may authorize custom frames.
music_ring_start() {
    local helper release dir=/tmp/lx06-dialog-led
    music_ring_pid=
    helper=/usr/lib/lx06/music-ring
    if [ ! -x "$helper" ]; then
        release=$(installed_music_release) || release="$portable_music_runtime"
        helper="$release/music-ring"
    fi
    [ -f "$helper" ] && [ ! -L "$helper" ] && [ -O "$helper" ] && [ -x "$helper" ] || return 0
    [ -d "$dir" ] || mkdir "$dir" 2>/dev/null || :
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] && [ ! -L "$dir/lease" ] || return 0
    : >>"$dir/lease" || return 0
    rm -f "$state_dir/ring-ready.$$" "$state_dir/ring-yield.$$"
    "$helper" 9>&- </dev/null >/dev/null 2>&1 &
    music_ring_pid=$!
}

music_refill_cleanup() {
    if [ -n "${announce_pid:-}" ]; then
        kill_pid_tree "$announce_pid"
        wait "$announce_pid" 2>/dev/null || :
    fi
    if [ -n "${build_pid:-}" ]; then
        kill_pid_tree "$build_pid"
        wait "$build_pid" 2>/dev/null || :
    fi
    if [ -n "${music_ring_pid:-}" ]; then
        kill "$music_ring_pid" 2>/dev/null || :
        wait "$music_ring_pid" 2>/dev/null || :
        rm -f "$state_dir/ring-ready.$$" "$state_dir/ring-yield.$$"
    fi
    public_drop_stage
}

# Preserve the original gain and stock LED behavior without the optional helper.
music_pcm_led_focus() {
    local tick action event finished kind number owner=- now
    if ! { read -r tick action event finished <"$state_dir/pcm-stock-focus-order"; } 2>/dev/null; then
        return 0
    fi
    [ "$action" = stop ] || return 0
    case "$tick" in ''|*[!0-9]*|??????????*) return 0;; esac
    if { read -r kind number _ </tmp/lx06-native-wake; } 2>/dev/null; then
        case "$kind:$number" in
            local:[0-9]*|official:[0-9]*)
                case "$number" in *[!0-9]*) ;; *) owner="$kind-$number";; esac;;
        esac
    fi
    [ "$owner" = "$finished" ] || return 0
    [ "$event" != idle-observed ] || return 1
    now=$(uptime_seconds) || return 0
    # A short tail allows stock TTS to drain. An LED left behind by a
    # finished dialogue cannot renew focus for the entire playlist.
    [ "$((now * 100 - tick))" -lt 350 ]
}

music_pcm_reconcile_idle() {
    local tick action uptime
    { read -r tick action _ <"$state_dir/pcm-stock-focus-order"; } 2>/dev/null || return 0
    [ "$action" = start ] || return 0
    case "$tick" in ''|*[!0-9]*|??????????*) return 0;; esac
    IFS=' .' read -r uptime _ </proc/uptime || return 0
    [ "$((uptime * 100 - tick))" -ge 2000 ] || return 0
    /bin/wakeup.sh --lx06-music-focus-idle "$tick" >/dev/null 2>&1 || :
}

music_stock_light() (
    local position="$1" flags label silent= dialog=0 speaking=0 rhythm=0 playing=0 labels idle_effect=0 custom=0
    local lease=/tmp/lx06-dialog-led had_gain=0
    local stock_levels=/tmp/lx06-music-duck/stock-levels
    local ready="$state_dir/ring-ready.$$" yield="$state_dir/ring-yield.$$" mixed=0 slot stamp
    if { read -r slot <"$state_dir/public-slot"; } 2>/dev/null && [ -d "$state_dir/public-$slot.pcm" ]; then mixed=1; fi
    if [ -n "${music_ring_pid:-}" ] && kill -0 "$music_ring_pid" 2>/dev/null; then
        custom=1
    elif [ -e "$state_dir/ring-phase" ]; then
        # A command process can race the worker. The worker owns the lamps.
        return 0
    fi
    [ ! -f /tmp/lx06-music-duck/levels ] || return 0
    case "$position" in
        gain-only) [ -f "$stock_levels" ] || return 0;;
        off) ;;
        ''|*[!0-9]*) return 0;;
        *)
            playing=1
            # The native switch controls stock effect 14. A deployed music
            # renderer owns confirmed playback independently of that effect.
            if [ "$custom" = 0 ]; then
                flags=$(player get_playled_status 2>/dev/null | jsonfilter -e '@.info') || return 0
                [ "$flags" = 1 ] || position=off
            fi;;
    esac
    [ -d "$lease" ] || { (umask 077; mkdir "$lease") 2>/dev/null || :; }
    [ -d "$lease" ] && [ ! -L "$lease" ] && [ -O "$lease" ] && [ ! -L "$lease/lease" ] || return 1
    exec 8>>"$lease/lease"
    flock -n -x 8 || return 0
    [ ! -f /tmp/lx06-music-duck/levels ] || return 0
    if [ -r /tmp/silent.flag ]; then read -r silent </tmp/silent.flag || :; fi
    if [ "$silent" = 1 ] && [ "$position" != gain-only ]; then position=off; fi
    flags=$(ubus -t 1 call led status 2>/dev/null | jsonfilter -e '@.info') || return 0
    labels=$(get "$flags" '@.effect[*].type' 2>/dev/null || :)
    for label in $labels; do
        case "$label" in
            1|2|9|11) dialog=1;;
            3) dialog=1 speaking=1;;
            5) [ "$custom" = 1 ] || return 0; idle_effect=1;;
            14) rhythm=1;;
            *) [ "$custom" = 0 ] || : >"$yield"; return 0;;
        esac
    done
    # The ready callback can close the voice hook before the stock effects
    # finish. Refresh focus from the live dialogue effects as well.
    if [ "$mixed" = 1 ]; then
        if [ "$dialog" = 0 ] && [ -f "$state_dir/pcm-stock-focus" ] &&
           [ -f /tmp/lx06-openwakeword/ready ]; then
            music_pcm_reconcile_idle
        fi
        if [ "$dialog" = 1 ] && music_pcm_led_focus && read -r stamp _ </proc/uptime; then
            printf '%s\n' "${stamp%%.*}" >"$state_dir/pcm-stock-effects"
        elif [ -e "$state_dir/pcm-stock-effects" ]; then
            rm -f "$state_dir/pcm-stock-effects"
        fi
    fi
    if [ "$speaking" = 1 ] && [ -f "$stock_levels" ]; then
        /bin/wakeup.sh --lx06-music-stock try-release >/dev/null 2>&1 || :
    fi
    if [ "$position" = gain-only ]; then
        if [ "$custom" = 1 ]; then
            if [ "$dialog" = 1 ]; then : >"$yield"; else rm -f "$ready" "$yield"; fi
        fi
        # A stock TTS handoff can hide the track. Mixer ownership and
        # the dialogue LED lease still suffice to release our gain.
        [ "$dialog" = 1 ] || /bin/wakeup.sh --lx06-music-stock idle >/dev/null 2>&1 || :
        if [ ! -f "$stock_levels" ]; then music_trace stock-gain-released; fi
        return 0
    fi
    if [ "$dialog" = 1 ]; then
        [ "$custom" = 0 ] || : >"$yield"
        if [ "$playing" = 1 ] && [ "$speaking" = 0 ] && [ "$mixed" = 0 ]; then
            if [ -f "$stock_levels" ]; then had_gain=1; fi
            /bin/wakeup.sh --lx06-music-stock active >/dev/null 2>&1 || :
            if [ "$had_gain" = 0 ] && [ -f "$stock_levels" ]; then music_trace stock-gain-held; fi
        fi
        # The wrappers acquire this same lease. Call the LED service while
        # holding it so a wrapper cannot silently skip our transition.
        [ "$rhythm" = 0 ] || ubus -t 1 call led shut '{"L":14}' >/dev/null 2>&1 || :
        return 0
    fi
    if [ -f "$stock_levels" ]; then
        if [ "$rhythm" = 1 ] && [ "$custom" = 0 ]; then
            /bin/wakeup.sh --lx06-music-stock try-release >/dev/null 2>&1 || :
        else
            /bin/wakeup.sh --lx06-music-stock idle >/dev/null 2>&1 || :
        fi
        [ ! -f "$stock_levels" ] || return 0
        music_trace stock-gain-released
    fi
    if [ "$custom" = 1 ]; then
        if [ "$position" = off ]; then
            rm -f "$ready" "$yield"
            return 0
        fi
        # Yield until the targeted stock effects have been relinquished.
        if [ "$idle_effect$rhythm" != 00 ]; then
            rm -f "$ready"
            if [ "$idle_effect" = 1 ]; then ubus -t 1 call led shut '{"L":5}' >/dev/null || return 0; fi
            if [ "$rhythm" = 1 ]; then ubus -t 1 call led shut '{"L":14}' >/dev/null || return 0; fi
            flags=$(ubus -t 1 call led status 2>/dev/null | jsonfilter -e '@.info') || return 0
            case "$flags" in *'"effect"'*) ;; *) return 0;; esac
            labels=$(get "$flags" '@.effect[*].type' 2>/dev/null || :)
            [ -z "$labels" ] || return 0
        fi
        : >"$ready"
        rm -f "$yield"
        return 0
    fi
    # The stock player can lose effect 14 during a wake or a track switch.
    # Restore it only with confirmed playback and with the dialogue lease free.
    if [ "$position" != off ] && [ "$rhythm" = 0 ]; then
        ubus -t 1 call led show '{"L":14}' >/dev/null 2>&1 || return 0
    fi
    if [ "$position" = off ]; then
        if [ "$rhythm" = 1 ] && [ -f "$state_dir/ring-present" ]; then
            ubus -t 1 call led shut '{"L":14}' >/dev/null 2>&1 || return 0
        fi
        rm -f "$state_dir/ring-present"
    else
        : >"$state_dir/ring-present"
    fi
)

music_follow_player() {
    local info failures=0
    while [ -f "$state_dir/last-batch" ]; do
        sleep 0.5
        if ! info=$(status) || ! player_fields "$info"; then
            failures=$((failures + 1))
            [ "$failures" -lt 20 ] || return 1
            continue
        fi
        failures=0
        case "$play_status:$play_type" in
            1:3) music_stock_light "$play_position" || :;;
            0:*|2:3|3:*) music_stock_light off || :; return 0;;
        esac
    done
}


music_builtin_artists="|周杰伦|林俊杰|陈奕迅|邓紫棋|周深|薛之谦|毛不易|王菲|张学友|刘德华|郭富城|黎明|谭咏麟|张国荣|梅艳芳|\
李宗盛|罗大佑|周华健|任贤齐|齐秦|张信哲|李健|朴树|许巍|赵雷|陈粒|汪峰|伍佰|刀郎|许嵩|汪苏泷|徐良|\
张杰|张靓颖|田馥甄|张韶涵|蔡依林|孙燕姿|梁静茹|莫文蔚|刘若英|那英|韩红|李荣浩|华晨宇|陶喆|王力宏|\
潘玮柏|罗志祥|萧敬腾|林宥嘉|杨宗纬|李克勤|古巨基|陈慧娴|容祖儿|谢霆锋|郑中基|黄家驹|Beyond|beyond|\
陈百强|许冠杰|郑智化|张雨生|赵传|张宇|巫启贤|费玉清|邓丽君|卓依婷|凤凰传奇|降央卓玛|云朵|谭维维|\
郁可唯|张碧晨|单依纯|袁娅维|周笔畅|李宇春|胡彦斌|胡歌|周传雄|小刚|光良|品冠|曹格|苏打绿|吴青峰|\
魏如萱|徐佳莹|A-Lin|黄丽玲|戴佩妮|范玮琪|郭静|王心凌|杨丞琳|张悬|陈绮贞|蔡健雅|林忆莲|叶倩文|\
辛晓琪|万芳|孟庭苇|周慧敏|苏芮|甄妮|彭佳慧|顺子|张惠妹|萧亚轩|李玟|温岚|弦子|金莎|庄心妍|阿悄|\
本兮|程响|任然|阿悠悠|海来阿木|王琪|大欢|小阿七|半吨兄弟|蓝心羽|陈雪凝|买辣椒也用券|隔壁老樊|颜人中|\
焦迈奇|柳爽|郭顶|方大同|卢广仲|韦礼安|周兴哲|李圣杰|阿杜|迪克牛仔|动力火车|老狼|郑钧|崔健|窦唯|\
张楚|何勇|谢天笑|郝云|宋冬野|马頔|尧十三|李志|陈鸿宇|谢春花|花粥|阿肆|回春丹|棱镜|橘子海|康姆士|\
声音玩具|腰乐队|寸铁|海龟先生|刺猬|达达乐队|麻园诗人|夏日入侵企画|银河快递|队长|黄霄雲|黄霄云|\
刘宇宁|摩登兄弟|王赫野|姚晓棠|林志炫|齐豫|蔡琴|姜育恒|童安格|王杰|陈淑桦|潘越云|苏慧伦|许茹芸|\
许美静|江美琪|梁咏琪|郑秀文|杨千嬅|卢巧音|谢安琪|薛凯琪|卫兰|泳儿|侧田|张敬轩|林峯|陈柏宇|周柏豪|\
洪卓立|麦浚龙|方力申|邓丽欣|吴雨霏|Twins|S.H.E|SHE|五月天|逃跑计划|痛仰|痛仰乐队|新裤子|告五人|\
二手玫瑰|旅行团|落日飞车|万能青年旅店|草东没有派对|房东的猫|筷子兄弟|水木年华|羽泉|信乐团|飞儿乐团|\
南拳妈妈|纵贯线|好妹妹|黑豹乐队|唐朝乐队|零点乐队|花儿乐队|大张伟|时代少年团|TFBOYS|王源|王俊凯|\
易烊千玺|鹿晗|张艺兴|蔡徐坤|于文文|张含韵|尚雯婕|萨顶顶|霍尊|银临|河图|双笙|等什么君|司南|不才|\
李玉刚|屠洪刚|韩磊|孙楠|刘欢|沙宝亮|满文军|庞龙|郑源|欢子|冷漠|六哲|陈瑞|乌兰图雅|乌兰托娅|格格|\
玖月奇迹|小虎队|草蜢|陈小春|郑伊健|张远|陆虎|陈楚生|苏醒|王栎鑫|王铮亮|魏晨|胡夏|张栋梁|林宇中|\
Zyboy忠宇|忠宇|GAI|周延|马思唯|宝石Gem|董宝石|汪东城|范晓萱|阿桑|陈慧琳|黎瑞恩|关淑怡|徐小凤|\
张明敏|费翔|高胜美|韩宝仪|龙飘飘|李翊君|张清芳|陈明|杨钰莹|毛宁|林依轮|景岗山|零点|黑豹|唐朝|\
张震岳|伍思凯|游鸿明|陈升|周治平|黄品源|张洪量|熊天平|陈晓东|苏永康|许志安|梁汉文|刘惜君|黄绮珊|梁博|郑润泽|承桓|王贰浪|\
周迅|赵薇|范冰冰|杨幂|肖战|王一博|檀健次|周震南|小鬼|王琳凯|汪小敏|庄达菲|陈粒|房东的猫|"

# Check if $1 is a known singer/band (local TSV cache col 1 + fast built-in list). Zero network calls!
music_known_artist() {
    local name="${1:-}"
    [ -n "$name" ] && [ "$name" != - ] || return 1
    case "$music_builtin_artists" in *"|$name|"*) return 0;; esac
    if [ -s "${bili_track_cache:-/data/lx06/online-music/bili-track-ids-v1.tsv}" ]; then
        LX06_ART_CHK="$name" awk -F '\t' '
            NF == 7 && $1 == ENVIRON["LX06_ART_CHK"] { found=1; exit }
            END { exit !found }
        ' "${bili_track_cache:-/data/lx06/online-music/bili-track-ids-v1.tsv}" 2>/dev/null && return 0
    fi
    return 1
}

# Split spoken artist/title pairs using the longest matching local artist name.
music_split_artist_title() {
    local phrase="$1" prefix tail cache="${bili_track_cache:-/data/lx06/online-music/bili-track-ids-v1.tsv}"
    [ -r "$cache" ] || cache=/dev/null
    prefix=$(LX06_SONG_PHRASE="$phrase" LX06_SINGERS="$music_builtin_artists" awk -F '\t' '
        function consider(name,   n, rest) {
            n=length(name)
            if (n <= length(best) || name == "-" || index(phrase, name) != 1) return
            rest=substr(phrase, n+1)
            if (name ~ /[A-Za-z0-9]$/ && rest ~ /^[A-Za-z0-9]/) return
            sub(/^[[:space:]]*/, "", rest)
            sub(/^的/, "", rest)
            sub(/^[[:space:]]*/, "", rest)
            if (rest != "" && rest !~ /^(完整|中文|国语|普通话|粤语|英文|英语|日文|日语|韩文|韩语)版$/) best=name
        }
        BEGIN {
            phrase=ENVIRON["LX06_SONG_PHRASE"]
            count=split(ENVIRON["LX06_SINGERS"], names, /[|]/)
            for (i=1; i<=count; i++) consider(names[i])
        }
        NF==7 {consider($1)}
        END {if (best != "") print best}
    ' "$cache") || return 1
    [ -n "$prefix" ] || return 1
    tail=${phrase#"$prefix"}
    tail=$(printf '%s' "$tail" | sed 's/^[[:space:]]*//;s/^的//;s/^[[:space:]]*//')
    [ -n "$tail" ] || return 1
    artist=$prefix; music_title=$tail; scope=song; music_de_confident=artist
    selection="${artist}的${music_title}"; request_text="播放$selection"
}

# Check if "prefix + 的 + suffix" is overwhelmingly a song title containing "的" rather than "歌手的歌名".
music_de_title_like() {
    local pre="$1" suf="$2"
    [ -n "$pre" ] && [ -n "$suf" ] || return 1
    case "$pre" in
        # Locative / temporal / structural endings (e.g. 魔鬼中的天使, 夜空中最亮的星, 夏天的风, 雨后的彩虹)
        *中|*里|*上|*下|*前|*后|*外|*内|*边|*旁|*间|*底|*顶|*处|*时|*候|*年|*月|*天|*夜|*日)
            return 0;;
        # Pronouns / verbs / superlatives / negations / numbers (e.g. 你的答案, 我的歌声里, 最美的期待, 不能说的秘密, 听妈妈的话, 给我一首歌的时间)
        我*|你*|他*|她*|它*|咱*|谁*|什*|这*|那*|最*|不*|没*|别*|会*|能*|要*|想*|爱*|听*|看*|说*|写*|给*|等*|追*|唱*|忘*|留*|走*|来*|去*|飞*|飘*|落*|开*|关*|笑*|哭*|怕*|敢*|懂*|采*|数*|找*|卖*|拔*|一*|两*|三*|四*|五*|六*|七*|八*|九*|十*|百*|千*|万*)
            return 0;;
        # Common family / poetic / adjective / noun prefixes (e.g. 妈妈的话, 隐形的翅膀, 外婆的澎湖湾, 蒲公英的约定, 白色的风车, 月亮代表我的心)
        妈妈|爸爸|父亲|母亲|外婆|外公|爷爷|奶奶|哥哥|姐姐|弟弟|妹妹|宝贝|孩子|小孩|少年|姑娘|女孩|男孩|女人|男人|朋友|恋人|情人|爱人|\
        魔鬼|天使|隐形|月亮|太阳|星星|星空|天空|海洋|大海|海边|春风|秋风|微风|红*|白*|黑*|蓝*|绿*|黄*|紫*|灰*|金*|银*|粉*|\
        简单|温柔|孤独|孤单|寂寞|安静|沉默|熟悉|陌生|幸福|快乐|伤心|难过|痛苦|美丽|漂亮|可爱|亲爱|小小|大大|遥远|平凡|勇敢|自由|永恒|永远|\
        曾经|后来|以后|以前|今天|明天|昨天|今年|去年|青春|岁月|时光|时间|世界|人间|城市|故乡|远方|童话|故事|回忆|往事|梦想|希望|遗憾|错过|约定|承诺|秘密|\
        蜗牛|蝴蝶|玫瑰|蔷薇|蒲公英|向日葵|薰衣草|手写|手心|心动|心碎|失眠|无名|完美|完整|特别|唯一|真正|原来|如果|关于|所有|一切|每个|每次)
            return 0;;
    esac
    # Unknown prefix >= 12 UTF-8 bytes (4+ Chinese chars, e.g. 月亮代表我 / 夜空中最亮 / 父亲写的散文诗) is almost never a singer name
    [ "${#pre}" -ge 12 ] && return 0
    return 1
}

# Classify a "X的Y" phrase into scope=song (confident artist / ambiguous) vs scope=search (song title containing "的").
music_classify_de_phrase() {
    local full="$1" pre suf
    music_de_confident=
    # Handle known artists whose name itself contains "的" (e.g. 房东的猫的云烟成雨)
    case "$full" in
        房东的猫的?*)
            scope=song; artist=房东的猫; music_title=${full#房东的猫的}; selection=$full
            music_de_confident=artist
            return 0;;
    esac
    pre=${full%%的*}
    suf=${full#*的}
    if [ -n "$pre" ] && [ -n "$suf" ]; then
        if music_known_artist "$pre"; then
            scope=song; artist=$pre; music_title=$suf; selection=$full
            music_de_confident=artist
            return 0
        fi
        if music_de_title_like "$pre" "$suf"; then
            scope=search; artist=; music_title=$full; selection=$full
            music_de_confident=title
            return 0
        fi
        scope=song; artist=$pre; music_title=$suf; selection=$full
        music_de_confident=ambiguous
        return 0
    fi
    scope=search; artist=; music_title=$full; selection=$full
    return 0
}

video_scope() {
    local query
    query=$(printf '%s' "$1" | sed -E 's/^(小爱同学|麻烦|请|帮我|给我|嗯|哦|呃|，|。|、|！|？|[[:space:]?!.,])+//;s/[[:space:]]*搜索[[:space:]]*/搜索/')
    case "$query" in
        抖音搜索*) artist=douyin;;
        视频搜索*) artist=auto;;
        [Bb]站搜索*|哔哩哔哩搜索*) artist=bili;;
        *) return 1;;
    esac
    selection=${query#*搜索}
    scope=video
    request_text=$query
}

# Both providers return the publication time in column eight. Keep equal dates
# in source order, leaving entries without a timestamp at the end of this page.
video_page_rows() {
    LC_ALL=C awk -F '\t' '
        NF >= 8 && $6 == "full" && $2+0 > 0 && !seen[$1]++ && n < 20 {
            stamp = ($8 ~ /^[0-9]+$/ ? $8+0 : 0)
            row = $1 FS $2 FS $3 FS $4 FS $5 FS $6 FS
            for (i = ++n; i > 1 && times[i-1] < stamp; i--) {
                times[i] = times[i-1]; rows[i] = rows[i-1]
            }
            times[i] = stamp; rows[i] = row
        }
        END {
            for (i = 1; i <= n; i++) {
                if (bytes + length(rows[i]) + 1 > 8192) break
                print rows[i]; bytes += length(rows[i]) + 1
            }
        }'
}

music_scope() {
    local fields title album
    selection=$(printf '%s' "$1" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
    music_album=
    music_title=
    music_de_confident=
    if video_scope "$selection"; then return 0; fi
    case "$selection" in
        @lx06:*'|'*'|'*)
            fields=${selection#@lx06:}
            artist=${fields%%|*}
            fields=${fields#*|}
            title=${fields%%|*}
            album=${fields#*|}
            case "$album" in *'|'*) return 1;; esac
            [ -n "$artist$title$album" ] || return 1
            music_album=$album
            if [ -n "$title" ] && [ -n "$artist" ]; then
                if [ -z "$album" ]; then
                    music_classify_de_phrase "${artist}的${title}"
                else
                    scope=song; selection="${artist}的$title"; music_title=$title; music_de_confident=artist
                fi
            elif [ -n "$title" ]; then
                if [ -z "$album" ]; then music_scope "$title"; return "$?"; fi
                scope=search; selection=$title; music_title=$title
            elif [ -n "$album" ]; then
                scope=album; selection="专辑$album"
                [ -z "$artist" ] || selection="${artist}的$selection"
            else
                scope=artist; selection="${artist}的歌"
            fi
            request_text="播放$selection"
            return 0;;
    esac
    case "$selection" in
        请*) selection=${selection#请};;
        麻烦*) selection=${selection#麻烦};;
    esac
    case "$selection" in
        给宝宝*) selection=${selection#给宝宝};;
        给小朋友*) selection=${selection#给小朋友};;
        给孩子*) selection=${selection#给孩子};;
        帮我*) selection=${selection#帮我};;
        给我*) selection=${selection#给我};;
    esac
    case "$selection" in
        随机播放*) selection=${selection#随机播放};;
        随机放*) selection=${selection#随机放};;
        随便播放点*) selection=${selection#随便播放点};;
        随便播放*) selection=${selection#随便播放};;
        随便放点*) selection=${selection#随便放点};;
        随便放首*) selection=${selection#随便放首};;
        随便放*) selection=${selection#随便放};;
        播放歌曲*) selection=${selection#播放歌曲};;
        播放一首*) selection=${selection#播放一首};;
        播放点*) selection=${selection#播放点};;
        播放*) selection=${selection#播放};;
        点一首*|听一首*|播一首*|点首*|听首*|播首*|我要听一首*|我想听一首*|想听一首*|要听一首*) selection=${selection#*首};;
        放一下*) selection=${selection#放一下};;
        放一曲*|来一曲*) selection=${selection#*一曲};;
        放一首*) selection=${selection#放一首};;
        放首*) selection=${selection#放首};;
        放点*) selection=${selection#放点};;
        放些*) selection=${selection#放些};;
        放*的歌|放*的歌曲|放*的热门歌曲|放*的代表作) selection=${selection#放};;
        我要听*) selection=${selection#我要听};;
        我想听*) selection=${selection#我想听};;
        要听*) selection=${selection#要听};;
        想听*) selection=${selection#想听};;
        开点*) selection=${selection#开点};;
        来一首*) selection=${selection#来一首};;
        来首*) selection=${selection#来首};;
        来点*) selection=${selection#来点};;
        来些*) selection=${selection#来些};;
        听*) selection=${selection#听};;
    esac
    selection=$(printf '%s' "$selection" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')
    artist=
    # Preserve real artist requests like '周杰伦的热门歌曲' / '房东的猫的歌' before generic category matching
    case "$selection" in
        *的歌|*的歌曲|*的热门歌曲|*的代表作)
            local maybe_art=
            case "$selection" in
                *的热门歌曲) maybe_art=${selection%的热门歌曲};;
                *的代表作) maybe_art=${selection%的代表作};;
                *的歌曲) maybe_art=${selection%的歌曲};;
                *的歌) maybe_art=${selection%的歌};;
            esac
            case "$maybe_art" in
                ''|*听|最火|很火|爆火|火|热门|流行|好听|最好听|最新|最近|今年|经典|怀旧|以前|伤感|欢快|开心|快乐|轻松|安静|舒缓|放松|治愈|励志|甜蜜|浪漫|温柔|运动|健身|跑步|开车|车载|睡觉|睡前|助眠|学习|工作|读书|跳舞|广场舞|抖音|网红|网络|华语|中文|国语|粤语|港乐|英文|英语|欧美|日文|日语|韩文|韩语|古风|国风|民谣|摇滚|说唱|爵士|儿童|儿歌|适合*|最近*|今年*|现在*|当下*|大家*|年轻人*|女生*|男生*)
                    ;;
                *)
                    scope=artist; artist=$maybe_art; request_text="播放${artist}的歌"
                    return 0;;
            esac;;
    esac
    case "$selection" in
        ?*的*版) if music_split_artist_title "$selection"; then return 0; fi;;
        ?*的?*)
            # An artist name may itself contain a genre, e.g. 儿歌多多.
            if music_known_artist "${selection%%的*}"; then
                music_classify_de_phrase "$selection"
                request_text="播放$selection"
                return 0
            fi;;
    esac
    case "$selection" in
        ''|歌|首歌|一首歌|歌曲|音乐|首音乐|一首音乐|免费音乐|听歌|听音乐|听首歌|听一首歌|播放音乐|播放歌曲|播放一首歌|播放一首音乐|播放点音乐|放音乐|放首歌|放一首歌|放首音乐|放一首音乐|放点音乐|放点歌|来首歌|来一首歌|来首音乐|来一首音乐|来点音乐|来点歌|播音乐|播首歌|播一首歌|点首歌|随机放歌|随机播放音乐|随机播放歌曲|随机歌曲|随机听歌|随便播放|随便播放音乐|随便听听|随便听|随便放首歌|随便放歌|随便放音乐|推荐歌曲|推荐几首歌)
            scope=random; request_text='随机播放歌曲';;
        *热门歌曲*|*热门音乐*|*热歌*|*最火*|*爆火*|*很火*|*火的歌*|*神曲*|*网红歌*|*网络歌曲*|*新歌*|*最新歌曲*|*排行榜*|*热榜*|*飙升榜*|*榜单*|*KTV*|*ktv*|*好听的歌*|*好听歌曲*|*来点好听*|*抖音热曲*|*抖音热门*|*抖音的歌*)
            selection=热门歌曲; scope=theme; request_text='播放热门歌曲';;
        *儿歌*|*儿童歌曲*|*儿童音乐*|*童谣*|*摇篮曲*|*胎教*|*宝宝巴士*|*贝瓦*)
            selection=儿歌; scope=theme; request_text='播放儿歌';;
        *流行歌曲*|*流行音乐*|*流行歌*|*华语流行*|*流行金曲*|流行|*华语歌曲*|*华语金曲*|*中文歌*|*国语歌*)
            selection=流行歌曲; scope=theme; request_text='播放流行歌曲';;
        *粤语*|*广东歌*|*港乐*|香港老歌)
            selection=粤语歌曲; scope=theme; request_text='播放粤语歌曲';;
        影视歌曲|影视金曲|影视音乐|影视原声|电影歌曲|电视剧歌曲|电影主题曲|电视剧主题曲|影视主题曲|影视插曲|国漫歌曲|OST|ost)
            selection=影视歌曲; scope=theme; request_text='播放影视歌曲';;
        *经典老歌*|*老歌*|*怀旧*|*年代金曲*|经典金曲|*60后*|*70后*|*80后*|*90后*|*八零后*|*九零后*)
            selection=经典老歌; scope=theme; request_text='播放经典老歌';;
        *摇滚*|*乐队歌曲*|重金属|朋克)
            selection=摇滚乐; scope=theme; request_text='播放摇滚乐';;
        *轻音乐*|*纯音乐*|*钢琴曲*|*古筝曲*|*小提琴曲*|*助眠*|*睡眠*|*睡前*|*睡觉*|*催眠*|*冥想*|*放松*|*舒缓*|*安静的歌*|*白噪音*|*班得瑞*|*久石让*)
            selection=轻音乐; scope=theme; request_text='播放轻音乐';;
        *民谣*|*音谣*)
            selection=民谣; scope=theme; request_text='播放民谣';;
        *古风*|*国风*|*中国风*|*戏腔*)
            selection=古风歌曲; scope=theme; request_text='播放古风歌曲';;
        *英文*|*英语歌*|*欧美流行*|*欧美歌曲*|*欧美金曲*|*外文歌*)
            selection=英文歌曲; scope=theme; request_text='播放英文歌曲';;
        *日文*|*日语*|*日本歌*|*韩文*|*韩语*|*韩国歌*|*日韩*|*二次元*|*动漫歌*|*动漫音乐*|*ACG*|*acg*|*KPOP*|*kpop*)
            selection=日韩歌曲; scope=theme; request_text='播放日韩歌曲';;
        *说唱*|*嘻哈*|*饶舌*|*rap*|*RAP*|*hiphop*)
            selection=说唱; scope=theme; request_text='播放说唱';;
        *车载*|*开车*|*自驾*|*兜风*|*公路音乐*)
            selection=车载音乐; scope=theme; request_text='播放车载音乐';;
        *运动*|*健身*|*跑步*|*撸铁*|*燃脂*|*高燃*|*热血*|*提神*)
            selection=运动健身; scope=theme; request_text='播放运动健身歌曲';;
        *嗨歌*|*DJ*|*dj*|*舞曲*|*蹦迪*|*电音*|*电子音乐*|*动感音乐*)
            selection=DJ舞曲; scope=theme; request_text='播放DJ舞曲';;
        *爵士*|*蓝调*|*布鲁斯*|*咖啡厅*|*R\&B*)
            selection=爵士乐; scope=theme; request_text='播放爵士乐';;
        *伤感*|*张感情歌*|情歌|*情歌大全|*经典情歌|*流行情歌|*苦情歌|*抒情歌|*抒情*|*苦情*|*失恋歌*|*失恋音乐*|*难过的歌*|emo|EMO|*emo歌*|*EMO歌*)
            selection=伤感情歌; scope=theme; request_text='播放伤感情歌';;
        治愈励志|治愈或励志|治愈|励志|*治愈歌*|*治愈音乐*|*治愈系*|*励志歌*|*励志音乐*|*正能量歌*|*正能量音乐*|*温暖的歌*)
            selection=治愈励志; scope=theme; request_text='播放治愈励志';;
        欢快轻松|欢快或轻松|欢快|轻松|*欢快歌*|*欢快音乐*|*欢快的歌*|*开心歌*|*开心的歌*|*开心音乐*|*快乐歌*|*快乐的歌*|*快乐音乐*|*轻松歌*|*轻松音乐*|*甜歌*|*甜蜜歌*|*甜蜜的歌*|*浪漫歌*|*浪漫音乐*|*告白歌*|*告白的歌*|*恋爱歌*|*恋爱的歌*|*夏日歌*|*夏日音乐*|*下午茶*|*学习音乐*|*学习歌*|*读书音乐*|*工作音乐*|*专注音乐*|*背景音乐*|BGM|bgm)
            selection=欢快轻松; scope=theme; request_text='播放欢快轻松歌曲';;
        *广场舞*|*草原歌*|*跳舞的歌*)
            selection=广场舞; scope=theme; request_text='播放广场舞';;
        *红歌*|*民歌*|*民族歌曲*|*军歌*|*爱国歌曲*)
            selection=红歌民歌; scope=theme; request_text='播放红歌民歌';;
        *闽南语*|*闽南歌*|*台语*)
            selection=闽南语; scope=theme; request_text='播放闽南语歌曲';;
        *戏曲*|*京剧*|*黄梅戏*|*越剧*|*豫剧*|*评剧*|*秦腔*|*昆曲*|*粤剧*)
            selection=戏曲; scope=theme; request_text='播放戏曲';;
        *专辑*)
            scope=album; request_text="播放$selection";;
        *主题曲|*插曲)
            scope=theme; request_text="播放$selection";;
        *的热门歌曲)
            scope=artist; artist=${selection%的热门歌曲}; request_text="播放${artist}的歌";;
        *的代表作)
            scope=artist; artist=${selection%的代表作}; request_text="播放${artist}的歌";;
        *的歌曲)
            scope=artist; artist=${selection%的歌曲}; request_text="播放${artist}的歌";;
        *的歌)
            scope=artist; artist=${selection%的歌}; request_text="播放${artist}的歌";;
        *的?*)
            music_classify_de_phrase "$selection"; request_text="播放$selection";;
        *)
            scope=search; request_text="播放$selection";;
    esac
    [ "$scope" != song ] || [ -n "$artist" ]
}

title_matches() {
    [ "$(printf %s "$1" | tr '[:upper:]' '[:lower:]')" = "$(printf %s "$2" | tr '[:upper:]' '[:lower:]')" ]
}

catalog_line() {
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" \
        "$(printf %s "$4" | tr -d '\r\n\t')" "$(printf %s "$5" | tr -d '\r\n\t')" "${7:-full}" "${6:-}"
}

portable_music_runtime=/data/lx06/music-provider-runtime
bundled_music_sha=ad02f9cfd6acb516a873d01b29aad622942580c06479966bc67ae99ebbf4bbc7
bili_track_cache_dir=/data/lx06/online-music
bili_track_cache=/data/lx06/online-music/bili-track-ids-v1.tsv
dy_url_store=/data/lx06/online-music/dy-aac-urls.tsv
legacy_douyin_track_cache=/data/lx06/online-music/douyin-track-ids-v1.tsv
douyin_account=/data/lx06/music-accounts/douyin
douyin_ua='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
case "${installed_script##*/}" in
    ''|.*|*[!a-zA-Z0-9_.-]*) bundle_cache=;;
    *) bundle_cache=/tmp/lx06-music-bundle;;
esac

# Legacy installs may still have a complete release on DATA.
installed_music_release() (
    local base="$portable_music_runtime/releases" selected dir item
    for dir in "$portable_music_runtime" "$base"; do
        [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
        case "$(LC_ALL=C ls -ld "$dir")" in drwx------\ *) ;; *) return 1;; esac
    done
    [ -f "$base/current" ] && [ ! -L "$base/current" ] && [ -O "$base/current" ] || return 1
    IFS= read -r selected < "$base/current" || return 1
    case "$selected" in ''|.*|*[!a-zA-Z0-9_.-]*) return 1;; esac
    dir="$base/$selected"
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    case "$(LC_ALL=C ls -ld "$dir")" in drwx------\ *) ;; *) return 1;; esac
    for item in bilibili-catalog bilibili-pcm music-ring login.sh qr-png; do
        [ -f "$dir/$item" ] && [ ! -L "$dir/$item" ] && [ -O "$dir/$item" ] &&
            [ -x "$dir/$item" ] || return 1
    done
    printf '%s\n' "$dir"
)

bundled_music_release() (
    [ -n "$bundle_cache" ] && [ -d "$bundle_cache" ] && [ ! -L "$bundle_cache" ] &&
        [ -O "$bundle_cache" ] || return 1
    local dir="$bundle_cache/$bundled_music_sha" item
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    for item in bilibili-catalog login.sh qr-png douyin-helper music-pcm chrome-fetch; do
        [ -f "$dir/$item" ] && [ ! -L "$dir/$item" ] && [ -O "$dir/$item" ] &&
            [ -x "$dir/$item" ] || return 1
    done
    printf '%s\n' "$dir"
)

lock_music_bundle() {
    [ -d "$bundle_cache" ] && [ ! -L "$bundle_cache" ] && [ -O "$bundle_cache" ] || return 1
    [ ! -e "$bundle_cache/lock" ] || { [ -f "$bundle_cache/lock" ] && [ -O "$bundle_cache/lock" ]; } || return 1
    [ ! -L "$bundle_cache/lock" ] || return 1
    exec 8>"$bundle_cache/lock"
    flock -x 8
}

clear_music_bundle_stage() {
    [ ! -e "$1" ] && [ ! -L "$1" ] && return 0
    [ -d "$1" ] && [ ! -L "$1" ] && [ -O "$1" ] &&
        rm -f "$1/payload.gz" "$1/bilibili-catalog" "$1/login.sh" "$1/qr-png" "$1/bili-track-ids.tsv" "$1/douyin-helper" "$1/music-pcm" "$1/chrome-fetch" && rmdir "$1"
}

prune_music_bundle_dir() {
    local root="$1" keep="${2:-}" version digest
    [ -d "$root" ] && [ ! -L "$root" ] && [ -O "$root" ] || return 0
    for version in "$root"/*; do
        [ -e "$version" ] || continue
        [ "$version" != "$root/lock" ] || continue
        digest=${version##*/}
        [ "$digest" != "$keep" ] || continue
        [ "${#digest}" -eq 64 ] || continue
        case "$digest" in *[!a-f0-9]*) continue;; esac
        if [ -d "$version" ] && [ ! -L "$version" ] && [ -O "$version" ]; then
            clear_music_bundle_stage "$version/stage" 2>/dev/null || :
            rm -f "$version/bilibili-catalog" "$version/login.sh" "$version/qr-png" \
                "$version/bili-track-ids.tsv" "$version/douyin-helper" "$version/music-pcm" "$version/chrome-fetch" 2>/dev/null || :
            rmdir "$version" 2>/dev/null || :
        fi
    done
    if [ -z "$keep" ]; then
        rm -f "$root/lock" 2>/dev/null || :
        rmdir "$root" 2>/dev/null || :
    fi
}

prune_music_runtime_tmp() {
    local legacy f pid
    prune_music_bundle_dir "$bundle_cache" "$bundled_music_sha"
    for legacy in /tmp/lx06-music-bundle-online_music_mcp.sh /tmp/lx06-music-bundle-kids_story_mcp.sh; do
        [ "$legacy" != "$bundle_cache" ] && [ -d "$legacy" ] && prune_music_bundle_dir "$legacy" ''
    done
    if [ -d "$state_dir" ] && [ ! -L "$state_dir" ] && [ -O "$state_dir" ]; then
        for f in "$state_dir"/ring-ready.* "$state_dir"/ring-yield.*; do
            [ -e "$f" ] || continue
            pid=${f##*.}
            case "$pid" in ''|*[!0-9]*) continue;; esac
            kill -0 "$pid" 2>/dev/null || rm -f "$f" 2>/dev/null || :
        done
        find "$state_dir" -maxdepth 1 -name 'dy-aac-*' -type f -mtime +0 -delete 2>/dev/null || :
    fi
}

# Pre-create cache directory, lock file, and seeded TSV track cache on install/load/play
# so runtime cache lookups and inserts never fail on missing directories or permissions.
ensure_bili_track_cache() (
    local seed="${1:-}" tmp
    umask 077
    mkdir -p "$bili_track_cache_dir" /data/lx06/music-accounts 2>/dev/null || return 1
    [ -d "$bili_track_cache_dir" ] && [ ! -L "$bili_track_cache_dir" ] && [ -O "$bili_track_cache_dir" ] || return 1
    chmod 700 "$bili_track_cache_dir" /data/lx06/music-accounts 2>/dev/null || :
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 1
    chmod 600 "$bili_track_cache_dir/.cache.lock" 2>/dev/null || :
    flock -x 6 || return 1
    if [ ! -s "$bili_track_cache" ]; then
        if [ -n "$seed" ] && [ -s "$seed" ] && [ ! -L "$seed" ]; then
            tmp=$(mktemp "$bili_track_cache_dir/.bili-seed.XXXXXX") || return 1
            if cp "$seed" "$tmp" && chmod 600 "$tmp" && mv -f "$tmp" "$bili_track_cache"; then
                :
            else
                rm -f "$tmp"
                return 1
            fi
        else
            : >"$bili_track_cache" || return 1
            chmod 600 "$bili_track_cache" 2>/dev/null || :
        fi
    else
        chmod 600 "$bili_track_cache" 2>/dev/null || :
    fi
    if [ -s "$legacy_douyin_track_cache" ] && [ ! -L "$legacy_douyin_track_cache" ] && [ -f "$bili_track_cache" ]; then
        local mtmp
        if mtmp=$(mktemp "$bili_track_cache_dir/.merge-dy.XXXXXX"); then
            awk -F '\t' 'NR==FNR { seen[$4 "|" $5]=1; print; next }
                NF==7 && ($3=="studio" || $3 ~ /^cat:/) && $4=="douyin-aac" && $5 ~ /^[0-9]+$/ && ($6+0)>=45000 && !seen[$4 "|" $5]++ {
                    if ($3=="studio" && $2 ~ /(盘点|天花板|哪一首|推荐一部|十首|串烧|合集|解说|创作的原声)/) next
                    if ($3 ~ /^cat:/ && $2 ~ /(盘点|天花板|哪一首|推荐一部|十首|解说|创作的原声)/) next
                    if (index($2, "\357\277\275") > 0 || length($2) > 48) next
                    print
                }' "$bili_track_cache" "$legacy_douyin_track_cache" >"$mtmp" &&
                chmod 600 "$mtmp" && mv -f "$mtmp" "$bili_track_cache" && rm -f "$legacy_douyin_track_cache" || rm -f "$mtmp"
        fi
    elif [ -e "$legacy_douyin_track_cache" ]; then
        rm -f "$legacy_douyin_track_cache" 2>/dev/null || :
    fi
    [ -f "$bili_track_cache" ] && [ ! -L "$bili_track_cache" ] && [ -w "$bili_track_cache" ]
)

prepare_music_bundle() (
    [ -n "$bundled_music_sha" ] || { ensure_bili_track_cache '' || :; return 0; }
    [ -n "$bundle_cache" ] || return 1
    dir="$bundle_cache/$bundled_music_sha"
    if bundled_music_release >/dev/null; then
        ensure_bili_track_cache "$dir/bili-track-ids.tsv" || return 1
        if [ -d /tmp/lx06-music-bundle-online_music_mcp.sh ] || [ -d /tmp/lx06-music-bundle-kids_story_mcp.sh ]; then
            prune_music_runtime_tmp
        fi
        return 0
    fi
    stage="$dir/stage"
    umask 077
    mkdir "$bundle_cache" 2>/dev/null || :
    lock_music_bundle || return 1
    if bundled_music_release >/dev/null; then
        ensure_bili_track_cache "$dir/bili-track-ids.tsv" || return 1
        return 0
    fi
    mkdir "$dir" 2>/dev/null || :
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    clear_music_bundle_stage "$stage" || return 1
    mkdir "$stage" 2>/dev/null || :
    [ -d "$stage" ] && [ ! -L "$stage" ] && [ -O "$stage" ] || return 1
    trap 'clear_music_bundle_stage "$stage" || :' EXIT
    # BusyBox awk cannot print a NUL byte. Emit octal escapes for shell printf.
    LC_ALL=C awk 'BEGIN { alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/" }
        $0=="# LX06-MUSIC-PAYLOAD-BEGIN" { payload=1; next }
        $0=="# LX06-MUSIC-PAYLOAD-END" { exit }
        payload && /^# data / {
            row=substr($0,8)
            if (length(row)>76 || length(row)%4) exit 1
            for (i=1; i<=length(row); i+=4) {
                a=index(alphabet,substr(row,i,1))-1; b=index(alphabet,substr(row,i+1,1))-1
                c=index(alphabet,substr(row,i+2,1))-1; d=index(alphabet,substr(row,i+3,1))-1
                if (a<0 || b<0) exit 1
                printf "\\0%03o", a*4+int(b/16)
                if (c<0) break
                printf "\\0%03o", (b%16)*16+int(c/4)
                if (d<0) break
                printf "\\0%03o", (c%4)*64+d
            }
            print ""
        }
    ' "$installed_script" |
        while IFS= read -r escaped; do printf '%b' "$escaped" || exit 1; done >"$stage/payload.gz" || return 1
    digest=$(sha256sum "$stage/payload.gz") || return 1
    [ "${digest%% *}" = "$bundled_music_sha" ] || return 1
    tar -xzf "$stage/payload.gz" -C "$stage" || return 1
    for item in bilibili-catalog login.sh qr-png douyin-helper music-pcm chrome-fetch; do
        [ -f "$stage/$item" ] && [ ! -L "$stage/$item" ] && [ -O "$stage/$item" ] &&
            chmod 700 "$stage/$item" && mv -f "$stage/$item" "$dir/$item" || return 1
    done
    if [ -f "$stage/bili-track-ids.tsv" ] && [ ! -L "$stage/bili-track-ids.tsv" ] && [ -O "$stage/bili-track-ids.tsv" ]; then
        chmod 600 "$stage/bili-track-ids.tsv" && mv -f "$stage/bili-track-ids.tsv" "$dir/bili-track-ids.tsv" || return 1
    fi
    ensure_bili_track_cache "$dir/bili-track-ids.tsv" || return 1
    prune_music_runtime_tmp
    bundled_music_release >/dev/null
)

uninstall_music_bundle() (
    [ -n "$bundled_music_sha" ] && [ -n "$bundle_cache" ] || return 0
    if [ -d "$state_dir" ] && [ ! -L "$state_dir" ] && [ -O "$state_dir" ] &&
       { [ -e "$state_dir/public-slot" ] || [ -e "$state_dir/pending-slot" ] ||
         [ -d "$state_dir/public-a.pcm" ] || [ -d "$state_dir/public-b.pcm" ] ||
         [ -e "$state_dir/play-request" ] || [ -e "$state_dir/memory-retry" ]; }; then
        stopped=$(sh "$installed_script" --music-mcp stop '') || return 1
        [ "$(get "$stopped" '@.code')" = 0 ] || return 1
    fi
    for other in /data/lx06/apps/*.sh; do
        [ -f "$other" ] && [ "$other" != "$installed_script" ] || continue
        if grep -q "^bundled_music_sha=$bundled_music_sha\$" "$other" 2>/dev/null; then
            return 0
        fi
    done
    [ ! -e "$bundle_cache" ] && [ ! -L "$bundle_cache" ] && return 0
    lock_music_bundle || return 1
    for version in "$bundle_cache"/*; do
        [ "$version" != "$bundle_cache/lock" ] || continue
        digest=${version##*/}
        [ "${#digest}" -eq 64 ] || return 1
        case "$digest" in *[!a-f0-9]*) return 1;; esac
        [ -d "$version" ] && [ ! -L "$version" ] && [ -O "$version" ] &&
            clear_music_bundle_stage "$version/stage" &&
            rm -f "$version/bilibili-catalog" "$version/login.sh" "$version/qr-png" "$version/bili-track-ids.tsv" "$version/douyin-helper" "$version/music-pcm" "$version/chrome-fetch" &&
            rmdir "$version" || return 1
    done
    rm -f "$bundle_cache/lock" && rmdir "$bundle_cache"
)

music_provider_release() {
    if [ -n "$bundled_music_sha" ]; then
        bundled_music_release
    else
        installed_music_release
    fi
}

bili_parser() (
    local helper release
    if release=$(music_provider_release); then
        exec "$release/bilibili-catalog" "$@"
    fi
    [ -z "$bundled_music_sha" ] || exit 1
    for helper in "$portable_music_runtime/bilibili-catalog" /usr/lib/lx06/bilibili-catalog; do
        [ -x "$helper" ] && [ -f "$helper" ] && [ ! -L "$helper" ] && [ -O "$helper" ] || continue
        exec "$helper" "$@"
    done
    exit 1
)


douyin_helper() (
    local release
    if release=$(music_provider_release) && [ -x "$release/douyin-helper" ]; then
        exec "$release/douyin-helper" "$@"
    fi
    return 1
)

chrome_fetch() (
    local release
    if [ -x /usr/lib/lx06/chrome-fetch ] && [ -f /usr/lib/lx06/chrome-fetch ] && [ ! -L /usr/lib/lx06/chrome-fetch ] && [ -O /usr/lib/lx06/chrome-fetch ]; then
        exec /usr/lib/lx06/chrome-fetch "$@"
    fi
    if release=$(music_provider_release) && [ -x "$release/chrome-fetch" ]; then
        exec "$release/chrome-fetch" "$@"
    fi
    return 1
)

music_source_priority_mode() {
    local saved mode
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    mode=$(get "$saved" '@.values.music_source_priority') || mode=
    case "$mode" in
        bili_first|douyin_first|bili_only|douyin_only) printf '%s\n' "$mode";;
        *) printf '%s\n' bili_first;;
    esac
}

music_end_dialog_flag() {
    local key="$1" saved val
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    val=$(get "$saved" "@.values.$key" 2>/dev/null) || val=
    case "$val" in
        false|0) printf '0\n';;
        *) printf '1\n';;
    esac
}

douyin_account_ready() {
    local cookie
    [ -s "$douyin_account" ] && [ ! -L "$douyin_account" ] && [ -O "$douyin_account" ] || return 1
    IFS= read -r cookie <"$douyin_account" 2>/dev/null || return 1
    case "$cookie" in
        *sessionid=*|*sessionid_ss=*|*sid_guard=*) return 0;;
        *) return 1;;
    esac
}

# Music and stories use the same account and rate limit. FD 5 is local
# to each search/save/logout subshell and is released on exit.
douyin_request_lock() {
    local lock="$state_dir/douyin-request.lock"
    mkdir -m 700 -p "$state_dir" 2>/dev/null || return 1
    [ -d "$state_dir" ] && [ -O "$state_dir" ] && [ ! -L "$state_dir" ] || return 1
    [ ! -L "$lock" ] && { [ ! -e "$lock" ] || { [ -f "$lock" ] && [ -O "$lock" ]; }; } || return 1
    exec 5>>"$lock"
    if [ "$1" = update ]; then flock -x 5; else flock -n -x 5; fi
}

douyin_in_cooldown() {
    local until now
    [ -s "$state_dir/douyin-cooldown" ] && [ ! -L "$state_dir/douyin-cooldown" ] || return 1
    IFS= read -r until <"$state_dir/douyin-cooldown" 2>/dev/null || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(date +%s 2>/dev/null || printf 0)
    [ "$now" -gt 0 ] && [ "$now" -lt "$until" ]
}


bili_in_cooldown() {
    local until now
    [ -s "$state_dir/bili-cooldown" ] && [ ! -L "$state_dir/bili-cooldown" ] || return 1
    IFS= read -r until <"$state_dir/bili-cooldown" 2>/dev/null || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(date +%s 2>/dev/null || printf 0)
    [ "$now" -gt 0 ] && [ "$now" -lt "$until" ]
}

# Gentle per-platform search pacing (0ms on first pick; spaces consecutive requests to avoid WAF burst triggers).
music_search_pace() {
    local site="$1" min_ms="$2" pf="$state_dir/last-search-$1" prev now diff wait_ms
    mkdir -m 700 -p "$state_dir" 2>/dev/null || :
    now=$(uptime_millis 2>/dev/null) || return 0
    if [ -r "$pf" ] && [ ! -L "$pf" ]; then
        IFS= read -r prev <"$pf" 2>/dev/null || prev=0
        case "$prev" in ''|*[!0-9]*) prev=0;; esac
        diff=$((now - prev))
        if [ "$diff" -ge 0 ] && [ "$diff" -lt "$min_ms" ]; then
            wait_ms=$((min_ms - diff))
            if [ "$wait_ms" -ge 1000 ]; then
                sleep "$((wait_ms / 1000)).$(( (wait_ms % 1000) / 100 ))" 2>/dev/null || sleep 1
            elif [ "$wait_ms" -ge 100 ]; then
                sleep "0.$((wait_ms / 100))" 2>/dev/null || :
            fi
            now=$(uptime_millis 2>/dev/null) || now=$((now + wait_ms))
        fi
    fi
    printf '%s\n' "$now" >"$pf" 2>/dev/null || :
}

bili_auth_expired() {
    [ -f "$state_dir/bili-expired" ] && [ ! -L "$state_dir/bili-expired" ] || return 1
    if [ -f "$bili_account" ] && [ "$bili_account" -nt "$state_dir/bili-expired" ]; then
        rm -f "$state_dir/bili-expired" 2>/dev/null || :
        return 1
    fi
    return 0
}

douyin_auth_expired() {
    [ -f "$state_dir/douyin-expired" ] && [ ! -L "$state_dir/douyin-expired" ] || return 1
    if [ -f "$douyin_account" ] && [ "$douyin_account" -nt "$state_dir/douyin-expired" ]; then
        rm -f "$state_dir/douyin-expired" 2>/dev/null || :
        return 1
    fi
    return 0
}

video_priority() {
    local mode
    mode=$(video_setting video_source_priority bili_first 2>/dev/null) || mode=bili_first
    case "$mode" in bili_first|douyin_first|bili_only|douyin_only) printf '%s\n' "$mode";; *) echo bili_first;; esac
}
music_auth_check_prompt() {
    local mode
    mode=$(music_source_priority_mode)
    if [ "${scope:-}" = video ]; then
        if [ "$artist" = auto ]; then mode=$(video_priority); else mode="${artist}_only"; fi
    fi
    case "$mode" in
        bili_only|douyin_only) ;;
        *)
            if bili_account_ready && ! bili_auth_expired && ! bili_in_cooldown; then return 1; fi
            if douyin_account_ready && ! douyin_auth_expired && ! douyin_in_cooldown; then return 1; fi;;
    esac
    case "$mode" in
        douyin_only|douyin_first)
            if douyin_auth_expired; then
                printf '%s\n' '请到管理页面重新登录抖音账号。'
            elif ! douyin_account_ready; then
                printf '%s\n' '请到管理页面登录抖音账号。'
            elif douyin_in_cooldown; then
                printf '%s\n' '抖音暂时限制了访问，请稍后重试。'
            else return 1; fi;;
        *)
            if bili_auth_expired; then
                printf '%s\n' '请到管理页面重新登录哔哩哔哩账号。'
            elif ! bili_account_ready; then
                printf '%s\n' '请到管理页面登录哔哩哔哩账号。'
            elif bili_in_cooldown; then
                printf '%s\n' '哔哩哔哩暂时限制了访问，请稍后重试。'
            else return 1; fi;;
    esac
}

music_auth_error() {
    # Only fixed prompts from music_auth_check_prompt are passed here.
    music_log "[警告] $1"
    if [ "$music_entry" = official ]; then official_speak_prompt "$1"; fi
    printf '{"code":1,"message":"%s","speech":"%s","speech_message":"%s"}\n' "$1" "$1" "$1"
    exit 0
}

official_speak_prompt() {
    local msg="$1"
    [ -n "$msg" ] || return 0
    /bin/wakeup.sh --lx06-music-stock release >/dev/null 2>&1 || :
    (
        . /usr/share/libubox/jshn.sh
        json_init
        json_add_string text "$msg"
        json_add_int play 1
        json_add_int save 0
        ubus -t 3 call mibrain text_to_speech "$(json_dump)" >/dev/null 2>&1
    ) || :
}

music_account_ready() {
    ! music_auth_check_prompt >/dev/null
}

douyin_cdn_url() {
    local rest host
    case "$1" in
        https://*) rest=${1#https://};;
        *) return 1;;
    esac
    case "$1" in *[[:cntrl:]\"\'\ \\]*) return 1;; esac
    host=${rest%%/*}
    [ -n "$host" ] && [ "$host" != "$rest" ] || return 1
    case "$host" in
        *.douyinvod.com|*.douyinstatic.com|*.bytecdn.cn|*.snssdk.com|*.zjcdn.com|*.bytegecko.com|*.pstatp.com|*.amemv.com) return 0;;
        *) return 1;;
    esac
}

# Called only as the final pipeline stage. Use its existing child and exec
# the verified parser directly for a single view, without another ash copy.
music_parse_douyin_page() {
    export LX06_MUSIC_REPORT_RATE=1
    if [ -z "${page_tail:-}" ]; then
        export DOUYIN_ALT_TITLES="$douyin_alt_titles"
        exec "$dy_parser" parse-search "$1" "$2" "$3" "$state_dir"
    fi
    local mode="$1" title="$2" singer="$3" dir reader rc=0
    if [ -z "${page_tail:-}" ] || ! dir=$(mktemp -d "$state_dir/page.XXXXXXXX"); then
        DOUYIN_ALT_TITLES="$douyin_alt_titles" douyin_helper parse-search "$mode" "$title" "$singer" "$state_dir"
        return $?
    fi
    trap 'rm -f "$dir/pipe"; rmdir "$dir" 2>/dev/null || :' EXIT
    if ! mkfifo "$dir/pipe"; then
        rmdir "$dir" 2>/dev/null || :
        DOUYIN_ALT_TITLES="$douyin_alt_titles" douyin_helper parse-search "$mode" "$title" "$singer" "$state_dir"
        return $?
    fi
    # The provider response can exceed the file limit. Stream it to both views.
    ( unset LX06_MUSIC_REPORT_RATE; DOUYIN_ALT_TITLES= douyin_helper parse-search category 热门歌曲 - "$dir" || : ) <"$dir/pipe" >"$page_tail" 2>/dev/null &
    reader=$!
    tee "$dir/pipe" | DOUYIN_ALT_TITLES="$douyin_alt_titles" douyin_helper parse-search "$mode" "$title" "$singer" "$state_dir" || rc=$?
    wait "$reader" || :
    local file
    for file in "$dir"/dy-aac-*; do
        [ -f "$file" ] || continue
        if [ "$rc" = 0 ]; then mv -f "$file" "$state_dir/" || :; else rm -f "$file"; fi
    done
    rm -f "$dir/pipe"
    rmdir "$dir" 2>/dev/null || :
    trap - EXIT
    return "$rc"
}

# All callers capture the result in $(...). That child owns fd 5.
# Cache parsed rows only. Fixed hash slots bound TMP usage even under churn.
# A request/receipt may issue at most two catalog lookups across both sites.
media_catalog() (
    local fn="$1" group="$2" ttl=600 key slot file now then saved status rows rc=0 tmp
    local token="${public_request:-${refill_receipt:-}}" tries=0 last count=0 limit=2 firstid=
    shift
    case "$group:${2:-}" in
        video:*新闻*|video:*最新*|video:*热点*) ttl=120;;
        video:*) ttl=600;;
        story*:*|page-story*:*) ttl=604800;;
        *:*) case "${scope:-}" in
            theme) ttl=43200; [ "${selection:-}" != 热门歌曲 ] || ttl=7200;;
            artist|album) ttl=86400;;
            *) ttl=86400;;
        esac;;
    esac
    umask 077
    key=$(printf '%s\0' "$fn" "$@" "${bili_alt_titles:-}" "${dy_alt_titles:-}" "${douyin_alt_titles:-}" | sha256sum) || return 1
    key=${key%% *}
    slot=${key%"${key#?}"}
    file="$state_dir/catalog-$slot"
    [ ! -L "$file.lock" ] || return 1
    exec 8>"$file.lock"
    until flock -n 8; do
        tries=$((tries+1)); [ "$tries" -lt 120 ] && public_network_allowed || return 5
        sleep 0.1
    done
    now=$(uptime_seconds) || return 1
    if [ -f "$file" ] && [ ! -L "$file" ] &&
       read -r saved then status <"$file" && [ "$saved" = "$key" ]; then
        [ "$status" != miss ] || ttl=300
        if [ "$now" -ge "$then" ] && [ $((now-then)) -lt "$ttl" ]; then
            [ "$status" = hit ] || return 1
            firstid=$(sed -n '2p' "$file" | cut -f1)
            case "$firstid" in
                douyin-aac:*)
                    if [ "${force_fresh:-0}" = 1 ] || ! check_local_url=1 douyin_lookup_aac_url "${firstid#douyin-aac:}" >/dev/null 2>&1; then
                        music_log "目录缓存音源已过期，重新获取"
                        status=stale
                    fi;;
            esac
            if [ "$status" = hit ]; then
                music_log "搜索复用 类型=$group 新增搜索=0"
                tail -n +2 "$file"; return
            fi
        fi
    fi
    public_network_allowed || return 5
    if [ -n "$token" ]; then
        local kind=front
        [ -n "${public_request:-}" ] || kind=follow
        case "$group:${artist:-}" in video:douyin|video:bili) limit=1;; esac
        local budget="$state_dir/catalog-$kind-count"
        [ ! -L "$budget.lock" ] || return 1
        exec 6>"$budget.lock"
        flock -x 6 || return 1
        if [ -f "$budget" ] && [ ! -L "$budget" ] && read -r last count <"$budget" && [ "$last" = "$token" ]; then
            [ "$count" -lt "$limit" ] || { music_log "搜索达到本轮上限 次数=$count"; return 1; }
        else count=0; fi
        count=$((count+1))
        [ ! -L "$budget.new" ] && printf '%s %s\n' "$token" "$count" >"$budget.new" &&
            mv -f "$budget.new" "$budget" || return 1
        exec 6>&-
    fi
    music_log "目录搜索 来源=$fn 类型=$group 本轮次数=$count"
    rows=$("$fn" "$@") || rc=$?
    # Transient errors, cooldowns and expired credentials never become hits.
    case "$rc:$rows" in 0:) status=miss;; 0:*) status=hit;; *) return "$rc";; esac
    if [ "${#rows}" -le 16384 ] && tmp=$(mktemp "$state_dir/.catalog.XXXXXX"); then
        { printf '%s %s %s\n' "$key" "$now" "$status"; printf '%s\n' "$rows"; } >"$tmp" &&
            mv -f "$tmp" "$file" || rm -f "$tmp"
    fi
    [ "$status" = hit ] || return 1
    printf '%s\n' "$rows"
)

douyin_search() { media_catalog fetch_douyin_search "$@"; }
fetch_douyin_search() {
    local mode="$1" query="$2" req_title="${3:--}" req_singer="${4:--}" page="${5:-1}"
    local cookie enc qs ab ab_enc url rc=0 offset=0 now out=
    douyin_account_ready || return 7
    if douyin_in_cooldown; then return 13; fi
    douyin_request_lock search || return 1
    douyin_in_cooldown && return 13
    douyin_auth_expired && return 12
    music_search_pace douyin 2500
    douyin_in_cooldown && return 13
    # Never send offset>0 (is_load_more without search_id triggers Douyin verify_check).
    offset=0
    IFS= read -r cookie <"$douyin_account" || return 7
    enc=$(douyin_helper urlencode "$query") || return 1
    qs="device_platform=webapp&aid=6383&channel=channel_pc_web&search_channel=aweme_general&enable_history=1&keyword=${enc}&search_source=normal_search&query_correct_type=1&is_filter_search=0&from_group_id=&offset=${offset}&count=10&pc_client_type=1&version_code=190600&version_name=19.6.0&cookie_enabled=true&browser_language=zh-CN&browser_platform=Win32&browser_name=Chrome&browser_version=131.0.0.0&browser_online=true"
    ab=$(douyin_helper sign --ua "$douyin_ua" "$qs") || return 1
    ab_enc=$(douyin_helper urlencode "$ab") || return 1
    url="https://www.douyin.com/aweme/v1/web/general/search/single/?${qs}&a_bogus=${ab_enc}"
    mkdir -m 700 -p "$state_dir" 2>/dev/null || :
    # Pure zero-file streaming pipe (bypasses keeper RLIMIT_FSIZE=256KB for 600KB-1.5MB Douyin JSON!).
    # Multi-variant / multi-'的' / ambiguous / ASR-alias alternates run in-memory inside douyin-helper via DOUYIN_ALT_TITLES.
    local dy_release dy_parser dy_fetch
    dy_release=$(music_provider_release) || return 1
    dy_parser="$dy_release/douyin-helper"
    dy_fetch=/usr/lib/lx06/chrome-fetch
    if ! { [ -x "$dy_fetch" ] && [ -f "$dy_fetch" ] && [ ! -L "$dy_fetch" ] && [ -O "$dy_fetch" ]; }; then
        dy_fetch="$dy_release/chrome-fetch"
    fi
    [ -x "$dy_parser" ] && [ -x "$dy_fetch" ] || return 1
    out=$("$dy_fetch" get --site douyin --url "$url" --account "$douyin_account" \
        --state-dir "$state_dir" --referer "https://www.douyin.com/search/${enc}" \
        --sec-site same-origin --json-only --max-bytes 1572864 \
        --connect-timeout 3 --max-time 8 2>/dev/null |
        music_parse_douyin_page "$mode" "$req_title" "$req_singer") || rc=$?
    if [ "$rc" = 12 ]; then
        : >"$state_dir/douyin-expired" 2>/dev/null || :
        music_log "抖音搜歌=登录已过期(2483)，需要重新登录抖音"
        return 12
    fi
    if [ "$rc" = 13 ]; then
        now=$(date +%s 2>/dev/null || printf 0)
        if [ "$now" -gt 0 ]; then
            local pending
            pending=$(mktemp "$state_dir/.dy-wait.XXXXXX") || return 13
            if ! { printf '%s\n' "$((now + 180))" >"$pending" && mv -f "$pending" "$state_dir/douyin-cooldown"; }; then
                rm -f "$pending"
                music_log "[警告] 抖音要求验证，保存冷却状态失败"
                return 13
            fi
        fi
        music_log "[警告] 抖音搜索返回验证要求，暂停请求 3 分钟，按音源设置回退"
        return 13
    fi
    case "$out" in
        *"$newline#preferred-bps="*)
            local best_rate=${out##*"$newline#preferred-bps="}
            out=${out%"$newline#preferred-bps="*}
            case "$best_rate" in
                ''|0|*[!0-9]*) ;;
                *) music_log "抖音搜索 首选音轨=$best_rate bps" ;;
            esac;;
    esac
    if [ "$rc" = 0 ] && [ -n "$out" ]; then
        rm -f "$state_dir/douyin-expired" 2>/dev/null || :
        printf '%s\n' "$out"
        return 0
    fi
    [ "$rc" -ne 0 ] || rc=1
    return "$rc"
}

# The same recording may be reuploaded under a new video id. Only allow an
# exact, full, similar-length row from this response. Never relabel an old URL.
music_refresh_match() {
    ART="$1" TIT="$2" DUR="$3" OLD="$4" awk -F '\t' '
        $1 ~ /^douyin-aac:[0-9]+$/ && $1!="douyin-aac:" ENVIRON["OLD"] &&
        $2 ~ /^[0-9]+$/ && $2>=55000 && $3=="抖音" && $6=="full" &&
        ENVIRON["ART"]!="" && ENVIRON["ART"]!="-" && ("a" $5)==("a" ENVIRON["ART"]) &&
        ("t" $4)==("t" ENVIRON["TIT"]) && $2+0>=ENVIRON["DUR"]-3000 &&
        $2+0<=ENVIRON["DUR"]+3000 {print;exit}'
}

douyin_lookup_aac_url() (
    local aweme_id="$1" force_fresh="${2:-0}" cache_file="$state_dir/dy-aac-$1" out= row_meta= m_art= m_tit= m_q=
    case "$aweme_id" in ''|*[!0-9]*) return 1;; esac
    # 1. Fast path: live /tmp/dy-aac-<id> (checked by pure-C stat + exact hex expiry in URL)
    if [ "$force_fresh" != 1 ] && [ -s "$cache_file" ] && [ ! -L "$cache_file" ] && [ -O "$cache_file" ]; then
        if out=$(douyin_helper url-fresh "$cache_file" 43200 2>/dev/null) && [ -n "$out" ]; then
            printf '%s\n' "$out"
            return 0
        fi
    fi
    [ "${scope:-}" != video ] || return 1
    # 2. Persistent URL companion cache (survives reboots for up to 20h, verified for exact hex expiry!)
    if [ "$force_fresh" != 1 ] && [ -s "$dy_url_store" ] && [ ! -L "$dy_url_store" ]; then
        local u_saved tmp_u
        u_saved=$(awk -F '\t' -v id="$aweme_id" '("id:" $1)==("id:" id) { print $2; if ($3!="") print $3; if ($4!="") print $4; exit }' "$dy_url_store" 2>/dev/null)
        if [ -n "$u_saved" ]; then
            mkdir -m 700 -p "$state_dir" 2>/dev/null || :
            printf '%s\n' "$u_saved" >"$cache_file" 2>/dev/null || :
            if out=$(douyin_helper url-fresh "$cache_file" 0 2>/dev/null) && [ -n "$out" ]; then
                printf '%s\n' "$out"
                return 0
            fi
            rm -f "$cache_file" 2>/dev/null || :
        fi
    fi
    [ "${check_local_url:-0}" != 1 ] || return 1
    # 3. Refresh via general/search/single (HTTP 200; aweme/detail is 403 Argus-blocked) using shared cache artist/title
    douyin_account_ready || return 1
    if [ -r "$bili_track_cache" ]; then
        row_meta=$(awk -F '\t' -v id="$aweme_id" 'NF==7 && $4=="douyin-aac" && ("id:" $5)==("id:" id) { print $1 "\t" $2; exit }' "$bili_track_cache" 2>/dev/null) || row_meta=
    fi
    if [ -n "$row_meta" ]; then
        IFS="$tab" read -r m_art m_tit <<META_EOF
$row_meta
META_EOF
        [ "$m_art" = - ] && m_art=
        m_q="${m_art:+$m_art }${m_tit} 完整版"
        local alt_row refreshed rc=0
        refreshed=$(douyin_search search "$m_q" "${m_tit:--}" "${m_art:--}" 1 2>/dev/null) || rc=$?
        case "$rc" in 7|12|13) return 7;; esac
        if [ -s "$cache_file" ] && out=$(douyin_helper url-fresh "$cache_file" 43200 2>/dev/null) && [ -n "$out" ]; then
            printf '%s\n' "$out"
            return 0
        fi
        if [ -n "${refresh_target:-}" ] && [ "${scope:-}" = artist ] && [ "${artist:-}" = "$m_art" ]; then
            alt_row=$(printf '%s\n' "$refreshed" | music_refresh_match "$m_art" "$m_tit" "$duration" "$aweme_id")
            if [ -n "$alt_row" ] && printf '%s\n' "$alt_row" >"$refresh_target"; then return 14; fi
        fi
        if [ -n "$refreshed" ]; then
            music_log "缓存地址过期，搜索命中其他视频，未匹配原曲或时长"
        else
            music_log "缓存地址过期，没有可用的刷新结果"
        fi
    fi
    return 1
)

douyin_shuffle_rows() {
    local seed="${1:-1}" recent_urls= index cur_row
    if [ -n "${state_dir:-}" ]; then
        if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
            recent_urls=$(head -n 16 "$state_dir/last-mixed-pick" | cut -f1 | tr '\n' ' ')
        fi
        if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
            case "$index" in [1-9]|[1-9][0-9]|100)
                cur_row=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || cur_row=
                [ -z "$cur_row" ] || recent_urls="$recent_urls $(printf '%s\n' "$cur_row" | cut -f1)"
            ;; esac
        fi
    fi
    SEED="$seed" LX06_RECENT_URLS=" $recent_urls " awk -F '\t' '
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 1103515245 + 12345) % 2147483648
                j = (st % i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF >= 6 && !seen[$1]++ {
            if (index(ENVIRON["LX06_RECENT_URLS"], " " $1 " ") > 0) dep[++dn] = $0
            else rows[++n] = $0
        }
        END {
            st = (ENVIRON["SEED"] + 0) + 13
            st = shuf(rows, n, st)
            st = shuf(dep, dn, st)
            for (i = 1; i <= n; i++) print rows[i]
            for (i = 1; i <= dn; i++) print dep[i]
        }
    '
}

douyin_catalog() {
    local page="${1:-}" query= de_q= req_title= req_singer= rows= seed bcount bucket step part= dy_page
    if douyin_in_cooldown; then return 13; fi
    case "$page" in ''|*[!0-9]*) dy_page=1;; *) dy_page=$page;; esac
    case "$scope" in
        song)
            [ "$dy_page" -le 1 ] || return 1
            req_title=${music_title:-${selection#*的}}
            req_singer=${artist:-}
            local dy_num_vars dy_num_q dy_alts
            dy_num_vars=$(music_numeral_variants_clean "$req_title")
            dy_num_q=$(music_title_terms "$dy_num_vars")
            query="${req_singer:+$req_singer }${dy_num_q:-$req_title}"
            dy_alts=$dy_num_vars
            case "$req_title" in
                *的*)
                    de_q=$(music_de_to_space "$req_title")
                    if [ -n "$de_q" ]; then
                        dy_alts="${dy_alts}${newline}song|${de_q}|${req_singer:--}"
                    fi;;
            esac
            query=$(music_with_full_suffix "$query")
            rows=$(douyin_alt_titles="$dy_alts" douyin_search song "$query" "$req_title" "$req_singer" 1) || rows=;;
        search)
            [ "$dy_page" -le 1 ] || return 1
            req_title=${music_title:-$selection}
            local dy_num_vars dy_num_q dy_alts
            dy_num_vars=$(music_numeral_variants_clean "$req_title")
            dy_num_q=$(music_title_terms "$dy_num_vars")
            query="${dy_num_q:-$req_title}"
            dy_alts=$dy_num_vars
            case "$req_title" in
                *的*)
                    de_q=$(music_de_to_space "$req_title")
                    if [ -n "$de_q" ]; then
                        dy_alts="${dy_alts}${newline}search|${de_q}|-"
                    fi;;
            esac
            query=$(music_with_full_suffix "$query")
            rows=$(douyin_alt_titles="$dy_alts" douyin_search search "$query" "$req_title" "-" 1) || rows=;;
        artist)
            case "$dy_page" in
                1) query="${artist} 歌曲 完整版";;
                2) query="${artist} 经典歌曲 完整版";;
                3) query="${artist} 热门歌曲 完整版";;
                *) query="${artist} 代表作 完整版";;
            esac
            rows=$(douyin_search artist "$query" "-" "$artist" 1) || rows=;;
        album)
            req_title=${music_album:-$selection}
            local album_terms
            album_terms=$(music_title_terms "$(music_numeral_variants_clean "$req_title")")
            case "$dy_page" in
                1) query="${artist:+$artist }${album_terms}";;
                2) query="${artist:+$artist }${album_terms} 专辑";;
                *) query="${artist:+$artist }${album_terms} 歌曲";;
            esac
            query=$(music_with_full_suffix "$query")
            rows=$(douyin_search search "$query" "$req_title" "${artist:--}" 1) || rows=;;
        theme)
            req_title=${selection:-${request_text#播放}}
            bcount=$(music_category_bucket_count "$req_title")
            seed=$(music_random_seed 2>/dev/null || printf 1)
            if [ -n "$page" ]; then
                bucket=$(( (seed + page - 1) % bcount ))
                query=$(music_category_query "$req_title" "$bucket" douyin)
                rows=$(douyin_search category "$query" "$req_title" "-" 1) || rows=
            else
                for step in 0; do
                    ! douyin_in_cooldown || break
                    bucket=$(( (seed + step) % bcount ))
                    query=$(music_category_query "$req_title" "$bucket" douyin)
                    part=$(douyin_search category "$query" "$req_title" "-" 1) || part=
                    [ -z "$part" ] || rows=${rows:+$rows$newline}$part
                    [ -n "$rows" ] && break
                done
                [ -z "$rows" ] || rows=$(printf '%s\n' "$rows" | { IFS= read -r best; printf '%s\n' "$best"; douyin_shuffle_rows "$seed"; })
            fi
            if [ -z "$rows" ]; then
                rows=$(music_cache_category_rows "$req_title" douyin_only) || rows=
            fi;;
        chart|random)
            seed=$(music_random_seed 2>/dev/null || printf 1)
            bcount=$(music_category_bucket_count 热门歌曲)
            if [ -n "$page" ]; then
                bucket=$(( (seed + page - 1) % bcount ))
                query=$(music_category_query 热门歌曲 "$bucket" douyin)
                rows=$(douyin_search category "$query" 热门歌曲 "-" 1) || rows=
            else
                for step in 0; do
                    ! douyin_in_cooldown || break
                    bucket=$(( (seed + step) % bcount ))
                    query=$(music_category_query 热门歌曲 "$bucket" douyin)
                    part=$(douyin_search category "$query" 热门歌曲 "-" 1) || part=
                    [ -z "$part" ] || rows=${rows:+$rows$newline}$part
                    [ -n "$rows" ] && break
                done
                [ -z "$rows" ] || rows=$(printf '%s\n' "$rows" | { IFS= read -r best; printf '%s\n' "$best"; douyin_shuffle_rows "$seed"; })
            fi;;
        *) return 1;;
    esac
    [ -n "$rows" ] || return 1
    printf '%s\n' "$rows"
}

douyin_cache_lookup() (
    local want_artist="${1:-}" want_title="${2:-}"
    [ -s "$bili_track_cache" ] && [ -n "$want_title" ] || return 1
    bili_parser --cache-lookup "$bili_track_cache" "$want_artist" "$want_title" douyin-aac
)

douyin_cache_save() (
    local row="$1" url duration source title credit quality extra kind id tmp cache_kind=studio min_ms=55000
    IFS="$tab" read -r url duration source title credit quality extra <<EOF
$row
EOF
    case "$(cat "$state_dir/owner" 2>/dev/null || :)" in story|video) return 0;; esac
    [ "$quality" = full ] && [ "$source" = 抖音 ] || return 0
    case "$url" in
        douyin-aac:*) kind=douyin-aac; id=${url#douyin-aac:};;
        *) return 0;;
    esac
    case "$id" in ''|*[!0-9]*) return 0;; esac
    [ -n "$title" ] || return 0
    [ -n "$credit" ] || credit=-
    case "$title:$credit" in *"$tab"*|*"$newline"*) return 0;; esac
    case "$title" in *盘点*|*天花板*|*哪一首*|*哪首*|*推荐一部*|*十首*|*前十*|*回顾*|*解说*|*分解动作*|*慢动作*|*简单的版本*|*简单版本*|*教大家*|*跟跳*|*创作的原声*) return 0;; esac
    if [ "${scope:-}" != theme ]; then
        case "$title" in *串烧*|*合集*|*合辑*|*专场*|*歌单*) return 0;; esac
    fi
    case "$extra" in ''|*[!0-9]*) extra=1;; esac
    case "$duration" in ''|*[!0-9]*|????????*) return 0;; esac
    local max_ms=900000
    if [ "${scope:-}" = theme ] && [ -n "${selection:-}" ]; then
        cache_kind="cat:${selection}"
        max_ms=7200000
        [ "${selection}" != 儿歌 ] || min_ms=45000
    elif [ "${scope:-}" = album ] && [ -n "${music_album:-${selection:-}}" ]; then
        cache_kind=album
        title=${music_album:-$selection}
        [ -z "${artist:-}" ] || credit=$artist
    fi
    [ "$duration" -ge "$min_ms" ] && [ "$duration" -le "$max_ms" ] || return 0
    umask 077
    mkdir -p "$bili_track_cache_dir" 2>/dev/null || return 0
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 0
    flock -x 6 || return 0
    if [ -r "$bili_track_cache" ] &&
       TRACK_ART="$credit" TRACK_TIT="$title" TRACK_TAG="$cache_kind" TRACK_KIND="$kind" TRACK_ID="$id" awk -F '\t' '
           NF==7 && $1==ENVIRON["TRACK_ART"] && $2==ENVIRON["TRACK_TIT"] && $3==ENVIRON["TRACK_TAG"] && $4==ENVIRON["TRACK_KIND"] && $5==ENVIRON["TRACK_ID"] { found=1; exit }
           END { exit !found }
       ' "$bili_track_cache"; then
        return 0
    fi
    tmp=$(mktemp "$bili_track_cache_dir/.dy-cache.XXXXXX") || return 0
    trap 'rm -f "$tmp"' EXIT
    if [ -r "$bili_track_cache" ]; then
        cat "$bili_track_cache" >"$tmp" || return 0
    fi
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$credit" "$title" "$cache_kind" "$kind" "$id" "$duration" "$extra" >>"$tmp" || return 0
    if [ "$(wc -c <"$tmp")" -le 2097152 ]; then
        mv -f "$tmp" "$bili_track_cache" && chmod 600 "$bili_track_cache" 2>/dev/null || return 0
        trap - EXIT
        music_log "缓存更新 类型=音乐 来源=抖音 分类=$cache_kind 歌手=$credit 歌名=$title ID=$kind:$id"
    fi
    # Also persist fresh 24h CDN mirror URLs so shared cache hits survive speaker reboots!
    if [ -s "$state_dir/dy-aac-$id" ]; then
        local u1= u2= u3= utmp
        { IFS= read -r u1; IFS= read -r u2 || u2=; IFS= read -r u3 || u3=; } <"$state_dir/dy-aac-$id" 2>/dev/null || :
        if douyin_cdn_url "$u1"; then
            if utmp=$(mktemp "$bili_track_cache_dir/.dy-urls.XXXXXX"); then
                if [ -r "$dy_url_store" ]; then
                    awk -F '\t' -v id="$id" '$1 != id { print }' "$dy_url_store" | tail -n 199 >"$utmp" 2>/dev/null || :
                fi
                printf '%s\t%s\t%s\t%s\n' "$id" "$u1" "$u2" "$u3" >>"$utmp" 2>/dev/null &&
                    chmod 600 "$utmp" && mv -f "$utmp" "$dy_url_store" || rm -f "$utmp"
            fi
        fi
    fi
)

douyin_extract_cookie_input() {
    local raw="$1" extracted
    # Also accept pasted "Copy as cURL" (-H 'cookie: ...' or -b '...')
    case "$raw" in
        *"curl "*)
            extracted=$(printf '%s' "$raw" | sed -n "s/.*-[Hb][[:space:]]*['\"]\([Cc]ookie:[[:space:]]*\)\{0,1\}\([^'\"]*sessionid=[^'\"]*\)['\"].*/\2/p" | head -n 1)
            [ -z "$extracted" ] || raw=$extracted;;
    esac
    raw=$(printf '%s' "$raw" | tr -d '\r\n' | sed 's/^[Cc]ookie:[[:space:]]*//; s/^[[:space:]]*//; s/[[:space:]]*$//')
    printf '%s' "$raw"
}

douyin_check_action() (
    local rc=0 rows=
    if ! douyin_account_ready; then
        printf '%s\n' '{"message":"音箱未登录抖音"}'
        return 1
    fi
    if douyin_in_cooldown; then
        printf '%s\n' '{"message":"抖音要求验证，等待期内不发起自检。"}'
        return 1
    fi
    prepare_music_bundle || { printf '%s\n' '{"message":"音乐组件尚未就绪，请稍后再试。"}'; return 1; }
    rows=$(douyin_search song "周杰伦 枫 完整版" "枫" "周杰伦") || rc=$?
    if [ "$rc" = 12 ]; then
        printf '%s\n' '{"message":"音箱抖音登录已失效"}'
    elif [ "$rc" = 0 ] && [ -n "$rows" ]; then
        printf '%s\n' '{"message":"音箱抖音搜歌自检通过"}'
        return 0
    else
        printf '%s\n' '{"message":"音箱抖音自检暂未通过"}'
    fi
    return 1
)

douyin_save_cookie_action() (
    local payload raw cookie tmp
    payload=$(head -c 8193)
    [ "${#payload}" -le 8192 ] || { printf '%s\n' '{"message":"请求体过大。"}'; return 1; }
    raw=$(get "$payload" '@.values.douyin_cookie') || raw=
    cookie=$(douyin_extract_cookie_input "$raw")
    case "$cookie" in
        *sessionid=*|*sessionid_ss=*|*sid_guard=*) ;;
        *)
            printf '%s\n' '{"message":"未检测到有效的抖音登录 Cookie（缺少 sessionid），请先使用小爱-抖音登录工具。"}'
            return 1;;
    esac
    case "$cookie" in
        *[[:cntrl:]\"\']*)
            printf '%s\n' '{"message":"抖音 Cookie 包含非法字符，请重新同步。"}'
            return 1;;
    esac
    douyin_request_lock update || { printf '%s\n' '{"message":"暂时无法保存抖音登录，请稍后重试。"}'; return 1; }
    umask 077
    mkdir -p /data/lx06/music-accounts 2>/dev/null || { printf '%s\n' '{"message":"无法创建账号目录。"}'; return 1; }
    chmod 700 /data/lx06/music-accounts 2>/dev/null || :
    tmp=$(mktemp /data/lx06/music-accounts/.douyin.XXXXXX) || { printf '%s\n' '{"message":"无法创建临时凭据文件。"}'; return 1; }
    printf '%s\n' "$cookie" >"$tmp" && chmod 600 "$tmp" && mv -f "$tmp" "$douyin_account" || {
        rm -f "$tmp"
        printf '%s\n' '{"message":"保存抖音登录凭据失败。"}'
        return 1
    }
    # Saving a login never sends a test search or cancels a server cooldown.
    rm -f "$state_dir/douyin-expired" "$state_dir/douyin-jar.txt" 2>/dev/null || :
    if douyin_in_cooldown; then
        printf '%s\n' '{"message":"抖音登录已保存。平台验证等待期尚未结束，期间不会发起搜索。"}'
    else
        printf '%s\n' '{"message":"抖音登录已保存。首次点播时再连接抖音。"}'
    fi
)

douyin_logout_action() (
    douyin_request_lock update || { printf '%s\n' '{"message":"暂时无法退出抖音，请稍后重试。"}'; return 1; }
    rm -f "$douyin_account" "$state_dir/douyin-expired" "$state_dir/douyin-jar.txt" 2>/dev/null || :
    printf '%s\n' '{"message":"已退出抖音登录，当前仅使用哔哩哔哩音源。"}'
)

bili_logout_action() {
    rm -f "$bili_account" "$state_dir/bili-expired" "$state_dir/bilibili-jar.txt" "$state_dir/bilibili-jar.lock" 2>/dev/null || :
    printf '%s\n' '{"message":"已退出哔哩哔哩登录。"}'
}

bili_account=/data/lx06/music-accounts/bilibili

bili_account_ready() {
    [ -f "$bili_account" ] && [ ! -L "$bili_account" ] && [ -O "$bili_account" ] && [ -s "$bili_account" ] || return 1
    case "$(ls -ld "$bili_account")" in -rw-------\ *) return 0;; *) return 1;; esac
}

# A failed media lookup must not cascade through the rest of the page.
bili_response_guard() {
    local code now
    code=$(jsonfilter -i "$1" -e '@.code' 2>/dev/null) || code=
    case "$code" in
        -101)
            : >"$state_dir/bili-expired" || :
            return 12;;
        -352|-412|-509) ;;
        *) grep -q '"v_voucher"[[:space:]]*:[[:space:]]*"[^"]' "$1" || return 0;;
    esac
    now=$(date +%s) || return 13
    printf '%s\n' "$((now + 180))" >"$state_dir/bili-cooldown" || :
    return 13
}

bili_api() (
    local path="$1" cookie curl_pid= rc=0 parser_mode= requested= singer=
    shift
    case "$path" in x/web-interface/wbi/search/type|x/player/pagelist|x/player/playurl) ;; *) exit 1;; esac
    if [ "$path" = x/web-interface/wbi/search/type ] && [ "${1:-}" = --parse-catalog ]; then
        parser_mode="$2" requested="$3" singer="$4"
        shift 4
    fi
    bili_account_ready || exit 2
    bili_in_cooldown && exit 13
    bili_auth_expired && exit 12
    if [ "$path" = x/web-interface/wbi/search/type ]; then
        music_search_pace bilibili 800
    fi
    cookie=$(head -c 2049 "$bili_account") || exit 1
    [ "${#cookie}" -le 2048 ] || exit 1
    case "$cookie" in *[!A-Za-z0-9%_,=.+/\;\ -]*) exit 1;; DedeUserID=*'; SESSDATA='?*) ;; *) exit 1;; esac
    local temp
    temp=$(mktemp "$state_dir/api.XXXXXX") || exit 1
    trap 'rm -f "$temp"' EXIT
    trap '[ -z "$curl_pid" ] || { kill "$curl_pid" 2>/dev/null || :; wait "$curl_pid" 2>/dev/null || :; }; rm -f "$temp"; exit 1' TERM INT HUP
    exec 6<"$temp" 7>"$temp"
    # A detached keepalive child keeps this Keeper job occupied for 25s.
    # Use the same authenticated HTTPS client in one-shot mode so the
    # next official stop/skip can enter as soon as playback is handed off.
    set -- get --site bilibili --url "https://api.bilibili.com/$path" \
            --account "$bili_account" --state-dir "$state_dir" \
            --referer 'https://www.bilibili.com/' --origin 'https://www.bilibili.com' \
            --sec-site same-site --json-only --max-bytes 130048 \
            --connect-timeout 2 --max-time 4 "$@"
    # A chunked response can exceed old curl's limit. Keep the kernel cap
    # and let chrome-fetch enforce --max-bytes cleanly.
    trap '' XFSZ
    ulimit -f 256 || exit 1
    if [ "${public_background:-0}" = 1 ]; then
        # A superseded playlist must yield the network lock without waiting
        # for its background catalog response to time out.
        exec 8>&7
        chrome_fetch "$@" >&8 2>/dev/null &
        curl_pid=$!
        while kill -0 "$curl_pid" 2>/dev/null; do
            if ! public_network_allowed; then
                kill "$curl_pid" 2>/dev/null || :
                wait "$curl_pid" 2>/dev/null || :
                exit 5
            fi
            sleep .12
        done
        wait "$curl_pid" || rc=$?
        curl_pid=
    else
        chrome_fetch "$@" >&7 2>/dev/null || rc=$?
    fi
    if [ "$rc" != 0 ]; then
        [ -z "$parser_mode" ] || music_trace catalog-transport-failed
        exit 1
    fi
    if ! [ "$(wc -c </proc/self/fd/6)" -le 131072 ]; then
        [ -z "$parser_mode" ] || music_trace catalog-response-rejected
        exit 1
    fi
    bili_response_guard "$temp" || exit "$?"
    if [ -n "$parser_mode" ]; then
        local prc=0 pout= now=
        pout=$(bili_parser "$parser_mode" "$requested" "$singer" <"$temp") || prc=$?
        if [ "$prc" = 12 ]; then
            : >"$state_dir/bili-expired" 2>/dev/null || :
            music_log "[警告] 哔哩哔哩登录已失效(-101)，需要重新扫码登录"
            music_trace catalog-response-rejected
            exit 12
        elif [ "$prc" = 13 ]; then
            now=$(date +%s 2>/dev/null || printf 0)
            if [ "$now" -gt 0 ]; then
                printf '%s\n' "$((now + 180))" >"$state_dir/bili-cooldown" 2>/dev/null || :
            fi
            music_log "[警告] B站接口触发风控冷却(v_voucher, 3分钟) 自动回退抖音"
            music_trace catalog-response-rejected
            exit 13
        elif [ "$prc" != 0 ]; then
            music_trace catalog-response-rejected
            exit 1
        fi
        # 1-HTTP multi-variant in-memory parse: if primary mode missed, re-parse the SAME JSON across
        # newline-separated "mode|title|singer" (or plain whole-title) alternates with 0 extra HTTP!
        if [ -z "$pout" ] && [ -n "${bili_alt_search_title:-}" ]; then
            local alt_spec alt_m alt_t alt_s
            while IFS= read -r alt_spec; do
                [ -n "$alt_spec" ] || continue
                case "$alt_spec" in
                    *'|'*'|'*)
                        alt_m=${alt_spec%%|*}; alt_t=${alt_spec#*|}; alt_s=${alt_t#*|}; alt_t=${alt_t%%|*};;
                    *)
                        alt_m=search; alt_t=$alt_spec; alt_s=;;
                esac
                [ -n "$alt_t" ] || continue
                pout=$(bili_parser "$alt_m" "$alt_t" "$alt_s" <"$temp" 2>/dev/null) || pout=
                [ -z "$pout" ] || break
            done <<BILI_ALT_EOF
$bili_alt_search_title
BILI_ALT_EOF
        fi
        if [ -n "$page_tail" ] && [ -n "$pout" ]; then
            bili_parser random - - <"$temp" >"$page_tail" 2>/dev/null || :
        fi
        rm -f "$state_dir/bili-expired" "$state_dir/bili-cooldown" 2>/dev/null || :
        [ -z "$pout" ] || printf '%s\n' "$pout"
        exit 0
    fi
    cat <&6
)

bili_id() {
    [ "${#1}" = 12 ] || return 1
    case "$1" in *[!A-Za-z0-9]*) return 1;; BV*) return 0;; *) return 1;; esac
}

bili_search() { media_catalog fetch_bili_search "$@"; }
fetch_bili_search() {
    local mode="$1" query="$2" requested="$3" singer="$4" page="${5:-}"
    set -- --data-urlencode 'search_type=video' --data-urlencode "keyword=$query"
    [ -z "$page" ] || set -- "$@" --data-urlencode "page=$page" --data-urlencode order=click
    bili_api x/web-interface/wbi/search/type --parse-catalog "$mode" "$requested" "$singer" "$@"
}

bili_numeric_title() {
    case "$1" in
        *岁|*歲|*夜|*天|*年|*日|*月|*秒|*号|*號|*万字|*萬字) bili_parser --title-hanzi "$1";;
        *) return 1;;
    esac
}

# Kill a worker PID and its children + grandchildren (e.g. subshell -> bili_api -> curl)
# without spawning ps. Bounded single pass over /proc/[0-9]*/stat.
kill_pid_tree() {
    local root="$1" descendants
    case "$root" in ''|*[!0-9]*) return 0;; esac
    [ "$root" -gt 1 ] || return 0
    descendants=$(awk -v root="$root" '
        {
            p = FILENAME; sub(/^\/proc\//, "", p); sub(/\/stat$/, "", p)
            s = $0; sub(/^.*\) /, "", s)
            split(s, f, " ")
            pp[p] = f[2]
        }
        END {
            for (p in pp) if (pp[p] == root) { c1[p] = 1; print p }
            for (p in pp) if (pp[p] in c1 && !(p in c1) && p != root) print p
        }
    ' /proc/[0-9]*/stat 2>/dev/null) || descendants=
    if [ -n "$descendants" ]; then kill $descendants 2>/dev/null || :; fi
    kill "$root" 2>/dev/null || :
    sleep 0.05
    if [ -n "$descendants" ]; then kill -9 $descendants 2>/dev/null || :; fi
    kill -9 "$root" 2>/dev/null || :
}

public_kill_stray_preflight() {
    local scratch killed=0
    for scratch in "$state_dir"/pcm.????????; do
        [ -d "$scratch" ] || continue
        public_pcm_remove_path "$scratch" >/dev/null 2>&1 || :
        killed=1
    done
    [ "$killed" = 1 ]
}

# PID reuse is possible long before a stale request file is collected.
# Check the process start tick and the script opened by the MCP launcher.
public_process_tick() {
    local stat
    IFS= read -r stat <"/proc/$1/stat" || return 1
    set -- ${stat##*) }
    [ "$#" -ge 20 ] && printf '%s\n' "${20}"
}

public_foreground_pid() {
    local pid="$1" ticket="$2" saved start arg fd command
    case "$pid" in ''|*[!0-9]*|0|1|"$$") return 1;; esac
    { read -r saved start <"$state_dir/request-owner"; } 2>/dev/null || return 1
    [ -n "$ticket" ] && [ "$ticket" = "$saved" ] && [ -n "$start" ] || return 1
    command=$(tr '\000' '\n' <"/proc/$pid/cmdline" 2>/dev/null | sed -n '2,3p') || return 1
    arg=${command%%"
"*}
    case "${command#*"
"}" in
        --music-mcp|--mcp-tool|--official-music|--official-command|--music-memory-retry|--story-memory-retry) ;;
        *) return 1;;
    esac
    case "$arg" in
        /proc/self/fd/*)
            fd=${arg##*/}
            case "$fd" in ''|*[!0-9]*) return 1;; esac
            arg="/proc/$pid/fd/$fd";;
    esac
    [ "$arg" -ef "$installed_script" ] && [ "$(public_process_tick "$pid")" = "$start" ]
}

# A control can arrive while a worker is publishing the next item. Bind it
# to the original request across track changes, never a later explicit pick.
public_control_lock() {
    local target= current= tries=0 limit=40
    case "${official_token:-}" in
        *~*) target=${official_token##*~};;
        *) { read -r target _ <"$state_dir/request-owner"; } 2>/dev/null || target=;;
    esac
    [ -z "$target" ] || limit=100
    until flock -n 9; do
        tries=$((tries+1))
        [ "$tries" -lt "$limit" ] || return 1
        sleep 0.05
    done
    if [ -n "$target" ]; then
        { read -r current _ <"$state_dir/request-owner"; } 2>/dev/null || current=
        [ "$current" = "$target" ] || return 2
    fi
    return 0
}

# One stop for the whole player. No title, history or queue lookup.
# Both decoder services belong to this player, even during a cross-over.
public_stop_media() {
    local old_req_pid= slot= pending= retry=0 lanes='a b' failed=0 reply lane
    { read -r _ old_req_pid _ <"$state_dir/play-request"; } 2>/dev/null || old_req_pid=
    { read -r slot <"$state_dir/public-slot"; } 2>/dev/null || slot=
    { read -r pending <"$state_dir/pending-slot"; } 2>/dev/null || pending=
    public_request_begin || return 1
    if [ -d "$state_dir/public-a.pcm" ] || [ -d "$state_dir/public-b.pcm" ]; then
        [ "$slot" != b ] || lanes='b a'
        for lane in $lanes; do public_clear_slot "$lane" || retry=1; done
    elif { [ "$slot" = a ] || [ "$slot" = b ] || [ "$pending" = a ] || [ "$pending" = b ]; } && ! stock_aux_active; then
        # Native URL fallback only. A search alone never owns stock audio.
        reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] && stopped_status || failed=1
    fi
    public_reclaim_old_tasks "$old_req_pid"
    if [ "$retry" = 1 ]; then
        # Retry only after revoking preflight and refill ownership.
        for lane in $lanes; do public_clear_slot "$lane" || failed=1; done
    fi
    if [ "$failed" = 1 ]; then
        # Revoke continuations even when a service refused to stop. Keep
        # the slot and service metadata available for another stop request.
        rm -f "$state_dir/current" "$state_dir/playlist-id" "$state_dir/skip" "$state_dir/play-request"
        return 1
    fi
    public_teardown_music
}

public_request_save() {
    local tick
    tick=$(public_process_tick "$$") || return 1
    printf '%s %s\n' "$public_request" "$tick" >"$state_dir/request-owner.new" &&
        mv -f "$state_dir/request-owner.new" "$state_dir/request-owner" &&
        printf '%s %s %s\n' "$public_request" "$$" "$1" >"$state_dir/play-request.new" &&
        mv -f "$state_dir/play-request.new" "$state_dir/play-request"
}

# Cleanup may run after a newer foreground request, or after the memory
# retry worker inherited the same UUID. Only its current PID owns scratch.
public_request_exit() {
    local id pid until retry=
    public_drop_stage
    [ -n "${public_request:-}" ] && flock -n 9 || return 0
    { read -r id pid until <"$state_dir/play-request"; } 2>/dev/null || return 0
    [ "$id" = "$public_request" ] && [ "$pid" = "$$" ] || return 0
    { read -r retry <"$state_dir/memory-retry"; } 2>/dev/null || :
    [ "$retry" != "$id" ] || return 0
    public_kill_stray_preflight || :
    rm -f "$state_dir/play-request" "$state_dir/request-owner"
}

# Caller already holds control.lock and has replaced play-request. Refill and
# retry are procd services. Search jobs are children of the verified request.
public_reclaim_old_tasks() {
    local old_req_pid="${1:-}" reclaimed=0
    if [ -n "$old_req_pid" ] && [ "$old_req_pid" = "${verified_old_pid:-}" ]; then
        kill_pid_tree "$old_req_pid"
        reclaimed=1
    fi
    if public_kill_stray_preflight; then reclaimed=1; fi
    if [ -f "$state_dir/memory-retry" ]; then
        rm -f "$state_dir/memory-retry" "$state_dir/memory-retry.new"
        ubus -t 1 call service delete '{"name":"lx06-bili-memory-retry"}' >/dev/null 2>&1 || :
        reclaimed=1
    fi
    if refill_running; then
        stop_refill
        reclaimed=1
    fi
    rm -f "$state_dir"/catalog.???????? "$state_dir"/catalog.????????.out \
        "$state_dir/skip" "$state_dir/skip.new" "$state_dir/skip-result" "$state_dir/skip-title"
    public_clear_prepared || :
    if [ -e "$state_dir/pending-slot" ]; then
        local pslot=
        { read -r pslot <"$state_dir/pending-slot"; } 2>/dev/null || pslot=
        case "$pslot" in
            a|b)
                local cur_slot=
                { read -r cur_slot <"$state_dir/public-slot"; } 2>/dev/null || cur_slot=
                if [ "$pslot" != "$cur_slot" ]; then public_clear_slot "$pslot" || :; fi;;
        esac
        public_clear_pending || :
        reclaimed=1
    fi
    [ "$reclaimed" = 0 ] || music_log "资源回收 已停止旧搜索/预检/歌单与下一首准备任务"
}

bili_sanitize_queue_row() {
    local url duration source title credit quality
    IFS="$tab" read -r url duration source title credit quality _ <<EOF
$1
EOF
    printf '%s\t%s\t%s\t%s\t%s\t%s\t\n' "$url" "$duration" "$source" "$title" "$credit" "$quality"
}

bili_sanitize_queue_rows() {
    awk -F '\t' 'NF >= 6 { print $1 "\t" $2 "\t" $3 "\t" $4 "\t" $5 "\t" $6 "\t" }'
}

bili_sanitize_page_rows() {
    local max_ms=480000
    [ "${scope:-}" != theme ] || max_ms=7200000
    awk -F '\t' -v max_ms="$max_ms" 'NF >= 6 && ($2 + 0) >= 100000 && ($2 + 0) <= max_ms { print $1 "\t" $2 "\t" $3 "\t" $4 "\t" $5 "\t" $6 "\t\t500000\t1" }'
}

bili_cache_cid_for_bv() {
    local bv="$1"
    [ -s "$bili_track_cache" ] && bili_id "$bv" || return 1
    awk -F '\t' -v bv="$bv" '
        NF == 7 && $4 == "bili" && index($5, bv ":") == 1 {
            c = substr($5, length(bv) + 2)
            if (c ~ /^[0-9]+$/) { print c; found = 1; exit }
        }
        END { exit !found }
    ' "$bili_track_cache"
}

bili_cache_lookup() {
    local singer="${1:-}" title="${2:-}"
    [ -s "$bili_track_cache" ] && [ -n "$title" ] || return 1
    bili_parser --cache-lookup "$bili_track_cache" "$singer" "$title"
}

bili_cache_artist_rows() (
    local singer="${1:-}" exclude_url="${2:-}" seed mode
    [ -s "$bili_track_cache" ] && [ -n "$singer" ] && [ "$singer" != - ] || return 1
    seed=$(music_random_seed) || seed=29
    mode=$(music_source_priority_mode 2>/dev/null || printf bili_first)
    LX06_CACHE_ART="$singer" LX06_CACHE_EX="$exclude_url" LX06_MODE="$mode" awk -F '\t' -v seed="$seed" '
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 1103515245 + 12345) % 2147483648
                j = (st % i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF == 7 && $3 == "studio" && $1 == ENVIRON["LX06_CACHE_ART"] && ($6 + 0) >= 100000 && ($6 + 0) <= 480000 {
            m = ENVIRON["LX06_MODE"]
            if ($4 == "bili" && $5 ~ /^BV[A-Za-z0-9]{10}(:[0-9]+)?$/) {
                if (m == "douyin_only") next
                bv = $5; sub(/:.*/, "", bv)
                url = "bilibili:" bv
                if (url == ENVIRON["LX06_CACHE_EX"]) next
                r = url "\t" $6 "\t哔哩哔哩\t" $2 "\t" $1 "\tfull\t\t500000\t1"
                if (m == "douyin_first") sec[++sn] = r; else pri[++pn] = r
            } else if ($4 == "douyin-aac" && $5 ~ /^[0-9]+$/) {
                if (m == "bili_only") next
                url = "douyin-aac:" $5
                if (url == ENVIRON["LX06_CACHE_EX"]) next
                r = url "\t" $6 "\t抖音\t" $2 "\t" $1 "\tfull\t\t500000\t1"
                if (m == "douyin_first" || m == "douyin_only") pri[++pn] = r; else sec[++sn] = r
            }
        }
        END {
            if (pn + sn < 1) exit 1
            st = seed + 1
            st = shuf(pri, pn, st)
            st = shuf(sec, sn, st)
            out = 0
            for (i = 1; i <= pn && out < 16; i++) { print pri[i]; out++ }
            for (i = 1; i <= sn && out < 16; i++) { print sec[i]; out++ }
        }
    ' "$bili_track_cache"
)

bili_cache_random_rows() (
    [ -s "$bili_track_cache" ] || return 1
    local seed recent_urls= index cur_row
    seed=$(music_random_seed) || seed=17
    if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
        recent_urls=$(head -n 16 "$state_dir/last-mixed-pick" | cut -f1 | tr '\n' ' ')
    fi
    if [ -s "$state_dir/recent-music" ]; then
        recent_urls="$recent_urls $(cut -f1 "$state_dir/recent-music" | tr '\n' ' ')"
    fi
    if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
        case "$index" in [1-9]|[1-9][0-9]|100)
            cur_row=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || cur_row=
            [ -z "$cur_row" ] || recent_urls="$recent_urls $(printf '%s\n' "$cur_row" | cut -f1)"
        ;; esac
    fi
    local mode
    mode=$(music_source_priority_mode 2>/dev/null || printf bili_first)
    LX06_MODE="$mode" LX06_RECENT_URLS=" $recent_urls " awk -F '\t' -v seed="$seed" '
        function push_row(prov, row, url) {
            if (index(ENVIRON["LX06_RECENT_URLS"], " " url " ") > 0) {
                if (prov == "pri") pdep[++pdn] = row; else sdep[++sdn] = row
            } else {
                if (prov == "pri") pri[++pn] = row; else sec[++sn] = row
            }
        }
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 48271) % 2147483647
                j = int(st / 2147483647 * i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF == 7 && $3 == "studio" && ($6 + 0) >= 100000 {
            m = ENVIRON["LX06_MODE"]
            if ($4 == "bili" && $5 ~ /^BV[A-Za-z0-9]{10}(:[0-9]+)?$/) {
                if (m == "douyin_only") next
                bv = $5; sub(/:.*/, "", bv)
                cid = ""; if (index($5, ":") > 0) { cid = $5; sub(/^[^:]*:/, "", cid) }
                url = "bilibili:" bv
                row = url "\t" $6 "\t哔哩哔哩\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t" cid
                push_row((m == "douyin_first") ? "sec" : "pri", row, url)
            } else if ($4 == "douyin-aac" && $5 ~ /^[0-9]+$/) {
                if (m == "bili_only") next
                url = "douyin-aac:" $5
                row = url "\t" $6 "\t抖音\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t0"
                push_row((m == "douyin_first" || m == "douyin_only") ? "pri" : "sec", row, url)
            }
        }
        END {
            if (pn + sn + pdn + sdn < 1) exit 1
            st = seed + 1
            st = shuf(pri, pn, st)
            st = shuf(sec, sn, st)
            limit = ENVIRON["MUSIC_REFILL_POOL"] == "1" ? 48 : 16
            out = 0
            for (i = 1; i <= pn && out < limit; i++) { print pri[i]; out++ }
            for (i = 1; i <= sn && out < limit; i++) { print sec[i]; out++ }
            for (i = 1; i <= pdn && out < limit; i++) { print pdep[i]; out++ }
            for (i = 1; i <= sdn && out < limit; i++) { print sdep[i]; out++ }
        }
    ' "$bili_track_cache"
)

bili_cache_save() (
    local row="$1" cid="${2:-}" url duration source title credit quality bv saved_bv saved_cid tmp existing=0
    IFS="$tab" read -r url duration source title credit quality _ <<EOF
$row
EOF
    if [ "$quality" = full ] && [ "$source" = 抖音 ]; then douyin_cache_save "$row"; return 0; fi
    case "$(cat "$state_dir/owner" 2>/dev/null || :)" in story|video) return 0;; esac
    [ "$quality" = full ] && [ "$source" = 哔哩哔哩 ] || return 0
    bv=${url#bilibili:}
    bili_id "$bv" || return 0
    [ -n "$title" ] || return 0
    [ -n "$credit" ] || credit=-
    case "$title:$credit" in *"$tab"*|*"$newline"*) return 0;; esac
    case "$title" in *盘点*|*天花板*|*哪一首*|*哪首*|*推荐一部*|*十首*|*前十*|*回顾*|*解说*|*分解动作*|*慢动作*|*简单的版本*|*简单版本*|*教大家*|*跟跳*) return 0;; esac
    if [ "${scope:-}" != theme ]; then
        case "$title" in *串烧*|*合集*|*合辑*|*专场*|*歌单*) return 0;; esac
    fi
    case "$duration" in ''|*[!0-9]*|????????*) return 0;; esac
    local cache_kind=studio min_ms=55000 max_ms=900000
    if [ "${scope:-}" = theme ] && [ -n "${selection:-}" ]; then
        cache_kind="cat:${selection}"
        max_ms=7200000
        [ "${selection}" != 儿歌 ] || min_ms=45000
    elif [ "${scope:-}" = album ] && [ -n "${music_album:-${selection:-}}" ]; then
        cache_kind=album
        title=${music_album:-$selection}
        [ -z "${artist:-}" ] || credit=$artist
    fi
    [ "$duration" -ge "$min_ms" ] && [ "$duration" -le "$max_ms" ] || return 0
    if [ -z "$cid" ] && [ -r "$state_dir/last-resolved-cid" ]; then
        { read -r saved_bv saved_cid <"$state_dir/last-resolved-cid"; } 2>/dev/null || :
        if [ "$saved_bv" = "$bv" ]; then cid=$saved_cid; fi
    fi
    case "$cid" in ''|*[!0-9]*) cid=;; esac
    umask 077
    mkdir -p "$bili_track_cache_dir" 2>/dev/null || return 0
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 0
    flock -x 6 || return 0
    local entry_id="$bv${cid:+:$cid}"
    if [ -r "$bili_track_cache" ] &&
       TRACK_ART="$credit" TRACK_TIT="$title" TRACK_KIND="$cache_kind" TRACK_BV="$bv" TRACK_EID="$entry_id" awk -F '\t' '
           NF==7 && $1==ENVIRON["TRACK_ART"] && $2==ENVIRON["TRACK_TIT"] && $3==ENVIRON["TRACK_KIND"] && $4=="bili" &&
           ($5==ENVIRON["TRACK_EID"] || (ENVIRON["TRACK_EID"]==ENVIRON["TRACK_BV"] && index($5, ENVIRON["TRACK_BV"])==1)) { found=1; exit }
           END { exit !found }
       ' "$bili_track_cache"; then
        return 0
    fi
    tmp=$(mktemp "$bili_track_cache_dir/.bili-cache.XXXXXX") || return 0
    trap 'rm -f "$tmp"' EXIT
    if [ -r "$bili_track_cache" ]; then
        TRACK_ART="$credit" TRACK_TIT="$title" TRACK_KIND="$cache_kind" TRACK_BV="$bv" awk -F '\t' '
            NF==7 && $1==ENVIRON["TRACK_ART"] && $2==ENVIRON["TRACK_TIT"] && $3==ENVIRON["TRACK_KIND"] && $4=="bili" && index($5, ENVIRON["TRACK_BV"])==1 { next }
            { print }
        ' "$bili_track_cache" >"$tmp" || return 0
    fi
    printf '%s\t%s\t%s\tbili\t%s\t%s\t1\n' "$credit" "$title" "$cache_kind" "$entry_id" "$duration" >>"$tmp" || return 0
    if [ "$(wc -c <"$tmp")" -le 2097152 ]; then
        mv -f "$tmp" "$bili_track_cache" || return 0
        trap - EXIT
        music_log "缓存更新 类型=音乐 来源=哔哩哔哩 分类=$cache_kind 歌手=$credit 歌名=$title ID=$entry_id"
    fi
)

bili_number_variants() {
    bili_parser --number-variants "$1" 2>/dev/null || printf '%s\n' "$1"
}

# Print filtered numeral variants one per line (up to 3) for single-query space joining
# and 1-HTTP multi-title in-memory parsing:
#   - Keeps original + natural Arabic/lowercase Chinese forms (e.g. 1000年以后 + 一千年以后)
#   - For *岁/*歲 titles also keeps full uppercase form (e.g. 17岁 + 十七岁 + 拾柒岁)
#   - Skips bare uppercase (拾柒) and unrelated financial uppercase (壹仟年以后)
music_numeral_variants_clean() {
    local title="$1" variants v seen='|' allow_upper=0 cnt=0
    case "$title" in *岁|*歲) allow_upper=1;; esac
    variants=$(bili_number_variants "$title")
    [ -n "$variants" ] || { printf '%s\n' "$title"; return 0; }
    while IFS= read -r v; do
        [ -n "$v" ] || continue
        case "$v" in
            *壹*|*贰*|*貳*|*叁*|*參*|*肆*|*伍*|*陆*|*陸*|*柒*|*捌*|*玖*|*拾*|*佰*|*仟*)
                [ "$allow_upper" = 1 ] || continue
                case "$v" in *岁|*歲) ;; *) continue;; esac;;
        esac
        case "$seen" in *"|$v|"*) continue;; esac
        seen="${seen}${v}|"
        printf '%s\n' "$v"
        cnt=$((cnt + 1))
        [ "$cnt" -lt 3 ] || break
    done <<EOF
$variants
EOF
    [ "$cnt" -gt 0 ] || printf '%s\n' "$title"
}



music_de_to_space() {
    printf '%s' "$1" | sed -e 's/的/ /g' -e 's/  */ /g' -e 's/^ //' -e 's/ $//'
}

# Group numeral spellings at their original word position, then emit each
# search term once. Full, unsplit titles remain available to the parsers.
music_title_terms() {
    printf '%s\n' "$1" | awk '
        {
            gsub(/的/, " ")
            for (i=1; i<=NF; i++) word[i, NR]=$i
            if (NF>width) width=NF
        }
        END {
            for (i=1; i<=width; i++) {
                for (j=1; j<=NR; j++) {
                    term=word[i,j]
                    if (term!="" && !seen[term]++ && count<12) {
                        printf "%s%s", count ? " " : "", term
                        count++
                    }
                }
            }
            print ""
        }'
}

music_with_full_suffix() {
    case "$1" in
        *完整版*) printf '%s\n' "$1";;
        *) printf '%s 完整版\n' "$1";;
    esac
}

# Append unique space-separated tokens from $2 onto $1 (max 12 tokens) for single-HTTP combined queries.
music_append_unique_tokens() {
    local base="$1" extra="$2" out="$1" tok cnt=0
    for tok in $out; do cnt=$((cnt + 1)); done
    for tok in $extra; do
        [ -n "$tok" ] || continue
        case " $out " in
            *" $tok "*) continue;;
        esac
        [ "$cnt" -lt 12 ] || break
        out=${out:+$out }$tok
        cnt=$((cnt + 1))
    done
    printf '%s\n' "$out"
}

# Return 0 only if playing $1 requires ZERO online search requests:
#   - bilibili:BV* plays directly by bvid/cid (0 searches)
#   - douyin-aac:<id> requires a live non-expired CDN URL in $state_dir/dy-aac-<id> or $dy_url_store
music_category_bucket_count() {
    case "$1" in
        儿歌) printf '%s\n' 12;;
        热门歌曲) printf '%s\n' 8;;
        *) printf '%s\n' 4;;
    esac
}

music_category_query() {
    local label="$1" bucket="$2" src="${3:-bili}"
    if [ "$src" = douyin ]; then
        case "$label:$bucket" in
            儿歌:0) printf '%s\n' '#儿歌'; return 0;;
            儿歌:1) printf '%s\n' '#经典儿歌'; return 0;;
            儿歌:2) printf '%s\n' '#宝宝儿歌'; return 0;;
            儿歌:3) printf '%s\n' '#儿童歌曲'; return 0;;
            儿歌:4) printf '%s\n' '#童谣'; return 0;;
            儿歌:5) printf '%s\n' '#宝宝巴士儿歌'; return 0;;
            儿歌:6) printf '%s\n' '#贝瓦儿歌'; return 0;;
            儿歌:7) printf '%s\n' '#儿歌 虫儿飞'; return 0;;
            儿歌:8) printf '%s\n' '#儿歌 小星星'; return 0;;
            儿歌:9) printf '%s\n' '#儿歌 听我说谢谢你'; return 0;;
            儿歌:10) printf '%s\n' '#儿歌 两只老虎'; return 0;;
            儿歌:11) printf '%s\n' '#儿歌 葫芦娃'; return 0;;
            流行歌曲:0) printf '%s\n' '#流行歌曲'; return 0;;
            流行歌曲:1) printf '%s\n' '#华语流行'; return 0;;
            流行歌曲:2) printf '%s\n' '#流行金曲'; return 0;;
            流行歌曲:3) printf '%s\n' '#好听的流行歌'; return 0;;
            粤语歌曲:0) printf '%s\n' '#粤语歌'; return 0;;
            粤语歌曲:1) printf '%s\n' '#粤语经典'; return 0;;
            粤语歌曲:2) printf '%s\n' '#港乐'; return 0;;
            粤语歌曲:3) printf '%s\n' '#粤语金曲'; return 0;;
            影视歌曲:0) printf '%s\n' '#影视金曲'; return 0;;
            影视歌曲:1) printf '%s\n' '#电视剧主题曲'; return 0;;
            影视歌曲:2) printf '%s\n' '#电影主题曲'; return 0;;
            影视歌曲:3) printf '%s\n' '#影视原声'; return 0;;
            经典老歌:0) printf '%s\n' '#经典老歌'; return 0;;
            经典老歌:1) printf '%s\n' '#怀旧老歌'; return 0;;
            经典老歌:2) printf '%s\n' '#8090经典老歌'; return 0;;
            经典老歌:3) printf '%s\n' '#港台老歌'; return 0;;
            摇滚乐:0) printf '%s\n' '#摇滚乐'; return 0;;
            摇滚乐:1) printf '%s\n' '#华语摇滚'; return 0;;
            摇滚乐:2) printf '%s\n' '#经典摇滚'; return 0;;
            摇滚乐:3) printf '%s\n' '#摇滚歌曲'; return 0;;
            轻音乐:0) printf '%s\n' '#轻音乐'; return 0;;
            轻音乐:1) printf '%s\n' '#纯音乐'; return 0;;
            轻音乐:2) printf '%s\n' '#钢琴曲'; return 0;;
            轻音乐:3) printf '%s\n' '#助眠音乐'; return 0;;
            民谣:0) printf '%s\n' '#民谣'; return 0;;
            民谣:1) printf '%s\n' '#华语民谣'; return 0;;
            民谣:2) printf '%s\n' '#校园民谣'; return 0;;
            民谣:3) printf '%s\n' '#吉他民谣'; return 0;;
            古风歌曲:0) printf '%s\n' '#古风歌曲'; return 0;;
            古风歌曲:1) printf '%s\n' '#国风音乐'; return 0;;
            古风歌曲:2) printf '%s\n' '#中国风歌曲'; return 0;;
            古风歌曲:3) printf '%s\n' '#古风戏腔'; return 0;;
            英文歌曲:0) printf '%s\n' '#英文歌'; return 0;;
            英文歌曲:1) printf '%s\n' '#欧美金曲'; return 0;;
            英文歌曲:2) printf '%s\n' '#经典英文歌'; return 0;;
            英文歌曲:3) printf '%s\n' '#欧美流行'; return 0;;
            说唱:0) printf '%s\n' '#中文说唱'; return 0;;
            说唱:1) printf '%s\n' '#说唱歌曲'; return 0;;
            说唱:2) printf '%s\n' '#华语嘻哈'; return 0;;
            说唱:3) printf '%s\n' '#中文Rap'; return 0;;
            DJ舞曲:0) printf '%s\n' '#DJ舞曲'; return 0;;
            DJ舞曲:1) printf '%s\n' '#劲爆DJ'; return 0;;
            DJ舞曲:2) printf '%s\n' '#电音舞曲'; return 0;;
            DJ舞曲:3) printf '%s\n' '#高燃嗨歌'; return 0;;
            爵士乐:0) printf '%s\n' '#爵士乐'; return 0;;
            爵士乐:1) printf '%s\n' '#爵士音乐'; return 0;;
            爵士乐:2) printf '%s\n' '#咖啡厅音乐'; return 0;;
            爵士乐:3) printf '%s\n' '#蓝调爵士'; return 0;;
            伤感情歌:0) printf '%s\n' '#伤感情歌'; return 0;;
            伤感情歌:1) printf '%s\n' '#伤感歌曲'; return 0;;
            伤感情歌:2) printf '%s\n' '#抒情情歌'; return 0;;
            伤感情歌:3) printf '%s\n' '#催泪情歌'; return 0;;
            治愈励志:0) printf '%s\n' '#治愈系音乐'; return 0;;
            治愈励志:1) printf '%s\n' '#励志歌曲'; return 0;;
            治愈励志:2) printf '%s\n' '#温暖歌曲'; return 0;;
            治愈励志:3) printf '%s\n' '#正能量歌曲'; return 0;;
            广场舞:0) printf '%s\n' '#广场舞歌曲'; return 0;;
            广场舞:1) printf '%s\n' '#草原歌曲'; return 0;;
            广场舞:2) printf '%s\n' '#凤凰传奇'; return 0;;
            广场舞:3) printf '%s\n' '#热门广场舞'; return 0;;
            红歌民歌:0) printf '%s\n' '#红歌'; return 0;;
            红歌民歌:1) printf '%s\n' '#经典民歌'; return 0;;
            红歌民歌:2) printf '%s\n' '#爱国歌曲'; return 0;;
            红歌民歌:3) printf '%s\n' '#红色经典'; return 0;;
            热门歌曲:0) printf '%s\n' '#抖音热歌'; return 0;;
            热门歌曲:1) printf '%s\n' '#热门歌曲'; return 0;;
            热门歌曲:2) printf '%s\n' '#热歌榜'; return 0;;
            热门歌曲:3) printf '%s\n' '#华语热歌'; return 0;;
            热门歌曲:4) printf '%s\n' '#KTV必点金曲'; return 0;;
            热门歌曲:5) printf '%s\n' '#新歌推荐'; return 0;;
            热门歌曲:6) printf '%s\n' '#爆火神曲'; return 0;;
            热门歌曲:7) printf '%s\n' '#流行热歌'; return 0;;
            车载音乐:0) printf '%s\n' '#车载音乐'; return 0;;
            车载音乐:1) printf '%s\n' '#开车听的歌'; return 0;;
            车载音乐:2) printf '%s\n' '#车载金曲'; return 0;;
            车载音乐:3) printf '%s\n' '#动感车载'; return 0;;
            运动健身:0) printf '%s\n' '#运动歌曲'; return 0;;
            运动健身:1) printf '%s\n' '#运动音乐'; return 0;;
            运动健身:2) printf '%s\n' '#健身音乐'; return 0;;
            运动健身:3) printf '%s\n' '#跑步音乐'; return 0;;
            欢快轻松:0) printf '%s\n' '#欢快音乐'; return 0;;
            欢快轻松:1) printf '%s\n' '#甜歌'; return 0;;
            欢快轻松:2) printf '%s\n' '#轻松音乐'; return 0;;
            欢快轻松:3) printf '%s\n' '#学习背景音乐'; return 0;;
            日韩歌曲:0) printf '%s\n' '#日语歌'; return 0;;
            日韩歌曲:1) printf '%s\n' '#动漫歌曲'; return 0;;
            日韩歌曲:2) printf '%s\n' '#韩语歌'; return 0;;
            日韩歌曲:3) printf '%s\n' '#日韩金曲'; return 0;;
            闽南语:0) printf '%s\n' '#闽南语歌曲'; return 0;;
            闽南语:1) printf '%s\n' '#台语金曲'; return 0;;
            闽南语:2) printf '%s\n' '#闽南语老歌'; return 0;;
            闽南语:3) printf '%s\n' '#经典闽南语'; return 0;;
            戏曲:0) printf '%s\n' '#黄梅戏'; return 0;;
            戏曲:1) printf '%s\n' '#京剧'; return 0;;
            戏曲:2) printf '%s\n' '#越剧'; return 0;;
            戏曲:3) printf '%s\n' '#经典戏曲'; return 0;;
        esac
    fi
    if [ "$label" = 儿歌 ] && [ "$src" = bili ]; then
        case "$bucket" in
            0) printf '%s\n' '儿歌 两只老虎 单曲 MV'; return 0;;
            1) printf '%s\n' '儿歌 小星星 单曲 MV'; return 0;;
            2) printf '%s\n' '儿歌 虫儿飞 单曲 原版'; return 0;;
            3) printf '%s\n' '儿歌 蜗牛与黄鹂鸟 单曲'; return 0;;
            4) printf '%s\n' '儿歌 听我说谢谢你 单曲'; return 0;;
            5) printf '%s\n' '儿歌 采蘑菇的小姑娘 单曲'; return 0;;
            6) printf '%s\n' '儿歌 娃哈哈 单曲'; return 0;;
            7) printf '%s\n' '儿歌 拔萝卜 单曲'; return 0;;
            8) printf '%s\n' '儿歌 小兔子乖乖 单曲'; return 0;;
            9) printf '%s\n' '葫芦娃 主题曲 儿歌 单曲'; return 0;;
            10) printf '%s\n' '黑猫警长 主题曲 儿歌 单曲'; return 0;;
            11) printf '%s\n' '宝宝巴士 儿歌 单曲'; return 0;;
        esac
    fi
    case "$label:$bucket" in
        儿歌:0) printf '%s\n' '儿歌 两只老虎 小星星 完整版';;
        儿歌:1) printf '%s\n' '儿歌 数鸭子 拔萝卜 完整版';;
        儿歌:2) printf '%s\n' '儿歌 小兔子乖乖 虫儿飞 完整版';;
        儿歌:3) printf '%s\n' '儿歌 找朋友 粉刷匠 完整版';;
        儿歌:4) printf '%s\n' '儿歌 葫芦娃 黑猫警长 完整版';;
        儿歌:5) printf '%s\n' '儿歌 小燕子 小红帽 完整版';;
        儿歌:6) printf '%s\n' '儿歌 卖报歌 小毛驴 完整版';;
        儿歌:7) printf '%s\n' '儿歌 蓝精灵 蜗牛与黄鹂鸟 完整版';;
        儿歌:8) printf '%s\n' '儿歌 听我说谢谢你 花园种花 完整版';;
        儿歌:9) printf '%s\n' '儿歌 采蘑菇的小姑娘 捉泥鳅 完整版';;
        儿歌:10) printf '%s\n' '儿歌 娃哈哈 上学歌 完整版';;
        儿歌:11) printf '%s\n' '宝宝巴士 贝瓦儿歌 经典儿歌';;
        流行歌曲:0) printf '%s\n' '华语流行歌曲 官方MV 周杰伦 林俊杰';;
        流行歌曲:1) printf '%s\n' '华语流行金曲 原版单曲 邓紫棋 薛之谦';;
        流行歌曲:2) printf '%s\n' '华语热门歌曲 官方MV 毛不易 周深';;
        流行歌曲:3) printf '%s\n' '华语流行歌曲 官方MV 陈奕迅 李荣浩';;
        粤语歌曲:0) printf '%s\n' '#粤语歌 官方MV';;
        粤语歌曲:1) printf '%s\n' '#粤语经典 原版歌曲';;
        粤语歌曲:2) printf '%s\n' '经典港乐 粤语歌曲';;
        粤语歌曲:3) printf '%s\n' '#粤语金曲 完整版';;
        影视歌曲:0) printf '%s\n' '经典影视金曲 主题曲';;
        影视歌曲:1) printf '%s\n' '电视剧主题曲 经典原声';;
        影视歌曲:2) printf '%s\n' '电影主题曲 影视插曲';;
        影视歌曲:3) printf '%s\n' '国漫经典歌曲 影视原声OST';;
        经典老歌:0) printf '%s\n' '华语经典老歌 官方MV';;
        经典老歌:1) printf '%s\n' '怀旧经典金曲 原版';;
        经典老歌:2) printf '%s\n' '80后90后经典老歌 完整版';;
        经典老歌:3) printf '%s\n' '港台经典老歌 官方MV';;
        摇滚乐:0) printf '%s\n' '华语摇滚 官方MV Beyond 许巍';;
        摇滚乐:1) printf '%s\n' '经典摇滚歌曲 原版 伍佰 汪峰';;
        摇滚乐:2) printf '%s\n' '中国摇滚乐队 官方MV 五月天 逃跑计划';;
        摇滚乐:3) printf '%s\n' '华语摇滚金曲 完整版 痛仰 新裤子';;
        轻音乐:0) printf '%s\n' '治愈轻音乐 纯音乐 班得瑞';;
        轻音乐:1) printf '%s\n' '经典钢琴曲 舒缓纯音乐 久石让';;
        轻音乐:2) printf '%s\n' '助眠轻音乐 放松纯音乐 神秘园';;
        轻音乐:3) printf '%s\n' '古筝纯音乐 经典轻音乐 单曲';;
        民谣:0) printf '%s\n' '华语民谣歌曲 官方MV 赵雷 陈粒';;
        民谣:1) printf '%s\n' '校园民谣 经典单曲 朴树 老狼';;
        民谣:2) printf '%s\n' '好听的民谣歌曲 原版 房东的猫 毛不易';;
        民谣:3) printf '%s\n' '华语吉他民谣 完整版 鹿先森 宋冬野';;
        古风歌曲:0) printf '%s\n' '经典古风歌曲 国风音乐';;
        古风歌曲:1) printf '%s\n' '中国风歌曲 古风金曲';;
        古风歌曲:2) printf '%s\n' '古风戏腔歌曲 完整版';;
        古风歌曲:3) printf '%s\n' '国风热门歌曲 原版';;
        英文歌曲:0) printf '%s\n' '经典英文歌曲 欧美金曲';;
        英文歌曲:1) printf '%s\n' '欧美流行歌曲 Official';;
        英文歌曲:2) printf '%s\n' '好听的英文歌 完整版';;
        英文歌曲:3) printf '%s\n' '欧美热门金曲 英文歌';;
        说唱:0) printf '%s\n' '中文说唱 经典说唱歌曲';;
        说唱:1) printf '%s\n' '华语嘻哈 说唱金曲';;
        说唱:2) printf '%s\n' '好听的说唱歌曲 完整版';;
        说唱:3) printf '%s\n' '中文Rap 热门说唱';;
        DJ舞曲:0) printf '%s\n' '劲爆嗨歌 高燃热血歌曲';;
        DJ舞曲:1) printf '%s\n' '车载动感音乐 DJ舞曲';;
        DJ舞曲:2) printf '%s\n' '电音舞曲 动感嗨歌';;
        DJ舞曲:3) printf '%s\n' '高燃电音 劲爆舞曲';;
        爵士乐:0) printf '%s\n' '经典爵士乐 爵士音乐';;
        爵士乐:1) printf '%s\n' '咖啡厅爵士 轻松爵士乐';;
        爵士乐:2) printf '%s\n' '萨克斯爵士 蓝调布鲁斯';;
        爵士乐:3) printf '%s\n' 'R&B爵士 舒缓音乐';;
        伤感情歌:0) printf '%s\n' '经典伤感情歌 完整版';;
        伤感情歌:1) printf '%s\n' '华语抒情情歌 伤感歌曲';;
        伤感情歌:2) printf '%s\n' '催泪伤感歌曲 原版';;
        伤感情歌:3) printf '%s\n' '温柔情歌 经典抒情';;
        治愈励志:0) printf '%s\n' '治愈系歌曲 温暖歌曲';;
        治愈励志:1) printf '%s\n' '经典励志歌曲 正能量';;
        治愈励志:2) printf '%s\n' '阳光青春 励志金曲';;
        治愈励志:3) printf '%s\n' '温暖治愈 华语歌曲';;
        广场舞:0) printf '%s\n' '经典广场舞歌曲 完整版';;
        广场舞:1) printf '%s\n' '草原经典歌曲 广场舞';;
        广场舞:2) printf '%s\n' '凤凰传奇 广场舞金曲';;
        广场舞:3) printf '%s\n' '热门广场舞 民族舞曲';;
        红歌民歌:0) printf '%s\n' '经典红歌 爱国歌曲';;
        红歌民歌:1) printf '%s\n' '经典民歌 民族歌曲';;
        红歌民歌:2) printf '%s\n' '红色经典歌曲 完整版';;
        红歌民歌:3) printf '%s\n' '经典军歌 民歌金曲';;
        热门歌曲:0) printf '%s\n' '华语热门歌曲 官方MV 完整版';;
        热门歌曲:1) printf '%s\n' '抖音热门歌曲 爆火神曲 原版';;
        热门歌曲:2) printf '%s\n' '最新华语热门金曲 官方MV';;
        热门歌曲:3) printf '%s\n' '全网爆火网络热歌 完整版';;
        热门歌曲:4) printf '%s\n' 'KTV必点华语金曲 官方MV';;
        热门歌曲:5) printf '%s\n' '华语热歌榜 流行金曲 原版';;
        热门歌曲:6) printf '%s\n' '热门华语单曲 周杰伦 林俊杰 邓紫棋';;
        热门歌曲:7) printf '%s\n' '热门华语单曲 陈奕迅 薛之谦 毛不易 周深';;
        车载音乐:0) printf '%s\n' '车载音乐 华语动感歌曲 完整版';;
        车载音乐:1) printf '%s\n' '开车听的歌 经典车载金曲';;
        车载音乐:2) printf '%s\n' '自驾游公路音乐 动感流行';;
        车载音乐:3) printf '%s\n' '车载劲爆金曲 高品质单曲';;
        运动健身:0) printf '%s\n' '#运动歌曲 完整版';;
        运动健身:1) printf '%s\n' '#健身音乐 单曲';;
        运动健身:2) printf '%s\n' '#跑步音乐 高燃单曲';;
        运动健身:3) printf '%s\n' '运动健身歌曲 燃脂战歌';;
        欢快轻松:0) printf '%s\n' '欢快轻松歌曲 甜蜜情歌 完整版';;
        欢快轻松:1) printf '%s\n' '开心快乐的歌 轻快华语流行';;
        欢快轻松:2) printf '%s\n' '浪漫告白甜歌 温柔轻快单曲';;
        欢快轻松:3) printf '%s\n' '学习工作背景音乐 轻松惬意歌曲';;
        日韩歌曲:0) printf '%s\n' '经典日文歌曲 日语金曲 官方MV';;
        日韩歌曲:1) printf '%s\n' '动漫经典主题曲 日语歌曲 完整版';;
        日韩歌曲:2) printf '%s\n' '热门韩语歌曲 KPOP 官方MV';;
        日韩歌曲:3) printf '%s\n' '经典韩剧OST 韩国热门歌曲';;
        闽南语:0) printf '%s\n' '经典闽南语歌曲 爱拼才会赢 完整版';;
        闽南语:1) printf '%s\n' '热门台语金曲 浪子回头 茄子蛋';;
        闽南语:2) printf '%s\n' '闽南语老歌 世界第一等 伍佰';;
        闽南语:3) printf '%s\n' '经典台湾闽南语歌曲 完整版';;
        戏曲:0) printf '%s\n' '#黄梅戏 完整版';;
        戏曲:1) printf '%s\n' '#京剧 名段唱段';;
        戏曲:2) printf '%s\n' '#越剧 名段戏曲';;
        戏曲:3) printf '%s\n' '#豫剧 经典戏曲';;
        *)
            case "$label" in
                *主题曲|*插曲)
                    printf '%s\n' "$(printf '%s' "$label" | sed -e 's/^电视剧//' -e 's/^电影//' -e 's/的主题曲$/ 主题曲/' -e 's/的插曲$/ 插曲/')";;
                *)
                    printf '%s\n' "$label 完整版";;
            esac;;
    esac
}

music_cache_category_rows() (
    local category="$1" mode="${2:-bili_only}" seed recent_urls= index cur_row
    [ -s "$bili_track_cache" ] && [ -n "$category" ] || return 1
    seed=$(music_random_seed 2>/dev/null) || seed=23
    if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
        recent_urls=$(head -n 16 "$state_dir/last-mixed-pick" | cut -f1 | tr '\n' ' ')
    fi
    if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
        case "$index" in [1-9]|[1-9][0-9]|100)
            cur_row=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || cur_row=
            [ -z "$cur_row" ] || recent_urls="$recent_urls $(printf '%s\n' "$cur_row" | cut -f1)"
        ;; esac
    fi
    LX06_CAT="cat:$category" LX06_MODE="$mode" LX06_RECENT_URLS=" $recent_urls " awk -F '\t' -v seed="$seed" '
        function push_row(prov, row, url) {
            if (index(ENVIRON["LX06_RECENT_URLS"], " " url " ") > 0) {
                if (prov == "pri") pdep[++pdn] = row; else sdep[++sdn] = row
            } else {
                if (prov == "pri") pri[++pn] = row; else sec[++sn] = row
            }
        }
        function shuf(arr, n, st,   i, j, tmp) {
            for (i = n; i > 1; i--) {
                st = (st * 1103515245 + 12345) % 2147483648
                j = (st % i) + 1
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
            }
            return st
        }
        NF == 7 && $3 == ENVIRON["LX06_CAT"] && ($6 + 0) >= 45000 {
            m = ENVIRON["LX06_MODE"]
            if ($4 == "bili" && $5 ~ /^BV[A-Za-z0-9]{10}(:[0-9]+)?$/) {
                if (m == "douyin_only") next
                bv = $5; sub(/:.*/, "", bv)
                cid = ""; if (index($5, ":") > 0) { cid = $5; sub(/^[^:]*:/, "", cid) }
                url = "bilibili:" bv
                row = url "\t" $6 "\t哔哩哔哩\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t" cid
                push_row((m == "douyin_first") ? "sec" : "pri", row, url)
            } else if ($4 == "douyin-aac" && $5 ~ /^[0-9]+$/) {
                if (m == "bili_only") next
                url = "douyin-aac:" $5
                row = url "\t" $6 "\t抖音\t" $2 "\t" ($1 != "" ? $1 : "-") "\tfull\t0"
                push_row((m == "douyin_first" || m == "douyin_only") ? "pri" : "sec", row, url)
            }
        }
        END {
            if (pn + sn + pdn + sdn < 1) exit 1
            st = seed + 7
            st = shuf(pri, pn, st)
            st = shuf(sec, sn, st)
            st = shuf(pdep, pdn, st)
            st = shuf(sdep, sdn, st)
            out = 0
            for (i = 1; i <= pn && out < 16; i++) { print pri[i]; out++ }
            for (i = 1; i <= sn && out < 16; i++) { print sec[i]; out++ }
            for (i = 1; i <= pdn && out < 16; i++) { print pdep[i]; out++ }
            for (i = 1; i <= sdn && out < 16; i++) { print sdep[i]; out++ }
        }
    ' "$bili_track_cache"
)

bili_catalog() {
    local page="${1:-}" mode="$scope" title="$selection" singer="$artist" query rows b_num_q b_num_vars b_alts= b_page_num de_q
    case "$page" in ''|*[!0-9]*) b_page_num=1;; *) b_page_num=$page;; esac
    case "$mode" in
      song)
        title=${music_title:-${selection#*的}}
        b_num_vars=$(music_numeral_variants_clean "$title")
        b_num_q=$(music_title_terms "$b_num_vars")
        query="${singer:+$singer }${b_num_q:-$title}${music_album:+ $music_album}"
        case "$title" in
            *的*)
                de_q=$(music_de_to_space "$title")
                if [ -n "$de_q" ]; then
                    b_alts="song|${de_q}|$singer"
                fi;;
        esac
        case "$singer:$title" in
            周杰伦:风|周杰伦:風|周杰倫:风|周杰倫:風)
                query=$(music_append_unique_tokens "$query" 枫)
                b_alts="${b_alts:+$b_alts$newline}song|枫|${singer}";;
            孙燕姿:意见|孫燕姿:意見|孫燕姿:意见|孙燕姿:意見)
                query=$(music_append_unique_tokens "$query" 遇见)
                b_alts="${b_alts:+$b_alts$newline}song|遇见|${singer}";;
            张学友:一路上牛你|張學友:一路上牛你)
                query=$(music_append_unique_tokens "$query" 一路上有你)
                b_alts="${b_alts:+$b_alts$newline}song|一路上有你|${singer}";;
        esac
        query=$(music_with_full_suffix "$query");;
      search)
        b_num_vars=$(music_numeral_variants_clean "$title")
        b_num_q=$(music_title_terms "$b_num_vars")
        query="${b_num_q:-$title}${music_album:+ $music_album}"
        case "$title" in
            *的*)
                de_q=$(music_de_to_space "$title")
                if [ -n "$de_q" ]; then
                    b_alts="search|${de_q}|"
                fi;;
        esac
        query=$(music_with_full_suffix "$query");;
      artist)
        case "$b_page_num" in
            1) query="${singer} 歌曲 完整版";;
            2) query="${singer} 经典歌曲 完整版";;
            3) query="${singer} 热门歌曲 完整版";;
            *) query="${singer} 代表作 完整版";;
        esac;;
      album)
        local alb_q=${music_album:-$selection}
        alb_q=$(printf '%s' "$alb_q" | sed -e 's/^专辑//' -e 's/专辑$//')
        mode=search
        title=$alb_q
        local album_terms
        album_terms=$(music_title_terms "$(music_numeral_variants_clean "$alb_q")")
        if [ -n "$singer" ]; then
            case "$b_page_num" in
                1) query="$singer $album_terms";;
                2) query="$singer $album_terms 专辑";;
                *) query="$singer $album_terms 歌曲";;
            esac
        else
            query="$album_terms 专辑"
        fi
        query=$(music_with_full_suffix "$query");;
      random) query='官方MV 流行歌曲 完整版';;
      chart)
        case "$selection" in *抖音*) query='抖音热门歌曲 完整版';; *) query=$(music_with_full_suffix "$selection");; esac;;
      theme)
        title=${selection:-${request_text#播放}}
        local cat_bcount cat_bidx
        cat_bcount=$(music_category_bucket_count "$title")
        if [ -n "$page" ]; then
            cat_bidx=$(( (page - 1) % cat_bcount ))
            query=$(music_category_query "$title" "$cat_bidx" bili)
            page=$(( ((page - 1) / cat_bcount) + 1 ))
        else
            cat_bidx=$(music_random_seed 2>/dev/null || printf 0)
            cat_bidx=$((cat_bidx % cat_bcount))
            query=$(music_category_query "$title" "$cat_bidx" bili)
        fi;;
      *) return 0;;
    esac
    # Strictly ONE HTTP search request per bili_catalog call (0 secondary retries, 0 pagelist probing!).
    if [ -n "$page" ]; then
        bili_alt_search_title="$b_alts" bili_search "page-$mode" "$query" "$title" "$singer" "$page"
        return $?
    fi
    bili_alt_search_title="$b_alts" bili_search "$mode" "$query" "$title" "$singer"
}

music_random_seed() {
    local uuid hex
    IFS= read -r uuid </proc/sys/kernel/random/uuid || return 1
    hex=${uuid%%-*}
    case "$hex" in ????????) ;; *) return 1;; esac
    case "$hex" in *[!0-9a-f]*) return 1;; esac
    printf '%s\n' "$((0x$hex & 65535))"
}

# Discover only metadata here. Each selected track is probed on playback.
bili_mixed_catalog() {
    local seed recent= index current= count=0 query page rows= mixed= result step bucket protect=0
    seed=$(music_random_seed) || return 1
    if [ -f "$state_dir/last-mixed-pick" ] && [ ! -L "$state_dir/last-mixed-pick" ]; then
        recent=$(head -n 15 "$state_dir/last-mixed-pick")
    fi
    if [ -n "$recent" ]; then
        protect=$(printf '%s\n' "$recent" | wc -l)
    fi
    if { read -r _ _ index _ <"$state_dir/current"; } 2>/dev/null; then
        case "$index" in [1-9]|[1-9][0-9]|100) current=$(sed -n "${index}p" "$state_dir/public-queue" 2>/dev/null) || current=;; esac
    fi
    if [ -n "$current" ]; then
        recent=$current${recent:+$newline$recent}
        protect=$((protect+1))
    fi
    [ "$protect" -le 16 ] || protect=16
    local bcount=4
    [ "$scope" != theme ] || bcount=$(music_category_bucket_count "$selection")
    for step in 0; do
        public_network_allowed || return 5
        ! bili_in_cooldown || break
        bucket=$(((seed + step) % bcount))
        page=1
        case "$scope:$selection:$bucket" in
            theme:*)
                query=$(music_category_query "$selection" "$bucket" bili);;
            random:*:0) query='华语流行歌曲 官方MV';;
            random:*:1) query='经典流行歌曲 官方MV';;
            random:*:2) query='港台经典歌曲 官方MV';;
            random:*:3) query='华语热门歌曲 原版MV';;
            chart:*抖音*:0) query='抖音热门歌曲 原版 MV';;
            chart:*抖音*:1) query='抖音热歌 官方MV';;
            chart:*抖音*:2) query='抖音神曲 原版单曲';;
            chart:*抖音*:3) query='抖音热门音乐 高音质 单曲';;
            chart:*) query="$selection 官方MV"; page=$((step + 1));;
        esac
        result=0
        if [ "$scope" = theme ] && [ "$selection" = 儿歌 ]; then
            page=$(bili_search page-theme "$query" "$selection" '') || result=$?
        else
            page=$(bili_search "page-$scope" "$query" "$selection" '' "$page") || result=$?
        fi
        [ "$result" != 5 ] || return 5
        [ "$result" = 0 ] && [ -n "$page" ] || continue
        rows=${rows:+$rows$newline}$page
        mixed=$(printf '%s\n' "$rows" | bili_parser --mix "$seed" "$recent" "$protect") || continue
        [ -n "$mixed" ] || continue
        count=$(printf '%s\n' "$mixed" | wc -l)
        [ "$count" -ge 1 ] && break
    done
    if [ "$count" -ge 1 ]; then
        printf '%s\n' "$mixed"
        return 0
    fi
    if [ "$scope" != theme ]; then
        local fallback
        if fallback=$(music_local_choices "") && [ -n "$fallback" ]; then
            printf '%s\n' "$fallback" | bili_sanitize_queue_rows
            return 0
        fi
    else
        local cat_fb
        if cat_fb=$(music_cache_category_rows "$selection" "$(music_source_priority_mode 2>/dev/null || printf bili_only)"); then
            printf '%s\n' "$cat_fb" | bili_sanitize_queue_rows
            return 0
        fi
    fi
    [ "$count" -lt 1 ] || printf '%s\n' "$mixed"
}

bili_cdn_url() {
    local path host
    case "$1" in https://*/*) ;; *) return 1;; esac
    case "$1" in *[[:space:]]*|*'"'*|*'\'*) return 1;; esac
    path=${1#https://}; host=${path%%/*}
    case "$host" in *[!A-Za-z0-9.-]*) return 1;; *.bilivideo.com) return 0;; *) return 1;; esac
}

bili_resolve_audio() {
    local bv="$1" expected="$2" mode="${3:-}" hint_cid="${4:-}" reply cid= used_hint=0 duration wanted candidates audio item rc bitrate out
    bili_id "$bv" || return 1
    if [ -z "$hint_cid" ]; then
        hint_cid=$(bili_cache_cid_for_bv "$bv" 2>/dev/null) || hint_cid=
    fi
    case "$hint_cid" in
        ''|*[!0-9]*) hint_cid=;;
        *) cid=$hint_cid; used_hint=1;;
    esac
    if [ -z "$cid" ]; then
        # Only the single audio part is needed. Video detail can contain a large
        # related-video collection and exceed the bounded API response budget.
        reply=$(bili_api x/player/pagelist --data-urlencode "bvid=$bv") || {
            rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
        [ "${#reply}" -le 131072 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" = 0 ] || return 1
        [ "$(get "$reply" '@.data[0].page' 2>/dev/null)" = 1 ] || return 1
        if get "$reply" '@.data[1]' >/dev/null 2>&1; then return 1; fi
        cid=$(get "$reply" '@.data[0].cid' 2>/dev/null) || return 1
        case "$cid" in ''|*[!0-9]*) return 1;; esac
    fi
    [ "${public_live_lane:-0}" != 1 ] || music_trace pcm-video-ready
    reply=$(bili_api x/player/playurl --data-urlencode "bvid=$bv" --data-urlencode "cid=$cid" \
        --data-urlencode fnval=16 --data-urlencode qn=16 --data-urlencode fourk=0) || {
        rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
    if [ "$used_hint" = 1 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" != 0 ]; then
        # Cached CID may have changed; fall back to pagelist once.
        reply=$(bili_api x/player/pagelist --data-urlencode "bvid=$bv") || {
            rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
        [ "${#reply}" -le 131072 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" = 0 ] || return 1
        [ "$(get "$reply" '@.data[0].page' 2>/dev/null)" = 1 ] || return 1
        if get "$reply" '@.data[1]' >/dev/null 2>&1; then return 1; fi
        cid=$(get "$reply" '@.data[0].cid' 2>/dev/null) || return 1
        case "$cid" in ''|*[!0-9]*) return 1;; esac
        reply=$(bili_api x/player/playurl --data-urlencode "bvid=$bv" --data-urlencode "cid=$cid" \
            --data-urlencode fnval=16 --data-urlencode qn=16 --data-urlencode fourk=0) || {
            rc=$?; [ "$rc" != 5 ] || return 5; return 2; }
    fi
    printf '%s %s\n' "$bv" "$cid" >"$state_dir/last-resolved-cid" 2>/dev/null || :
    [ "${public_live_lane:-0}" != 1 ] || music_trace pcm-playurl-ready
    if [ "$mode" = rate ]; then
        printf '%s' "$reply" | bili_parser --audio-rate "$expected"
        return "$?"
    fi
    # Local second parse of the same reply. The catalog validates duration,
    # preview flags, AAC codec and media hosts before reporting a bitrate.
    bitrate=$(printf '%s' "$reply" | bili_parser --audio-rate "$expected" 2>/dev/null) || bitrate=
    [ -z "$bitrate" ] || bili_note_audio_rate "$bv" "$expected" "$bitrate" || :
    rc=0
    printf '%s' "$reply" | bili_parser --audio "$expected" ${public_preferred_bitrate:+"$public_preferred_bitrate"} || rc=$?
    # Exit 2 indicates a catalog binary from before the native metadata mode.
    if [ "$rc" != 2 ]; then return "$rc"; fi
    # Older catalog binaries do not implement the optional quality preference.
    [ -z "${public_preferred_bitrate:-}" ] || return 10
    [ "${#reply}" -le 131072 ] && [ "$(get "$reply" '@.code' 2>/dev/null)" = 0 ] || return 1
    case "$(get "$reply" '@.data.is_preview' 2>/dev/null || :)" in 0|false|'') ;; *) return 1;; esac
    duration=$(get "$reply" '@.data.timelength' 2>/dev/null) || return 1
    case "$duration" in ''|*[!0-9]*) return 1;; esac
    [ "${#duration}" -le 7 ] && public_duration_matches "$duration" "$expected" '' || return 1
    candidates=$(get "$reply" '@.data.dash.audio[*]' 2>/dev/null) || return 1
    # Compatibility path for older helpers. The bundled catalog sorts by rate.
    for wanted in 30280 30232 30216; do
        printf '%s\n' "$candidates" | while IFS= read -r audio; do
            [ "$(get "$audio" '@.id' 2>/dev/null)" = "$wanted" ] &&
                [ "$(get "$audio" '@.codecs' 2>/dev/null)" = mp4a.40.2 ] || continue
            bitrate=$(get "$audio" '@.bandwidth' 2>/dev/null || :)
            case "$bitrate" in ''|*[!0-9]*) continue;; esac
            [ "$bitrate" -gt 0 ] || continue
            { get "$audio" '@.baseUrl' 2>/dev/null || get "$audio" '@.base_url' 2>/dev/null || :;
              get "$audio" '@.backupUrl[*]' 2>/dev/null || get "$audio" '@.backup_url[*]' 2>/dev/null || :;
            } | head -n 2 | while IFS= read -r item; do
                bili_cdn_url "$item" || continue
                [ "${#item}" -gt 4096 ] || printf '%s\n' "$item"
            done
            break
        done
    done
}

bili_download_audio() (
    local bv="$1" file="$2" limit="$3" addresses="$4" deadline="$5" address bytes kind budget result limited=0
    ulimit -f "$((limit / 512))" || exit 1
    while IFS= read -r address; do
            bili_cdn_url "$address" || continue
            budget=$(uptime_seconds) || exit 1
            budget=$((deadline - budget))
            [ "$budget" -gt 0 ] || break
            [ "$budget" -le 8 ] || budget=8
            public_network_allowed || exit 5
            # The CDN receives the page Referer, never the account cookie.
            result=0
            printf 'url = "%s"\n' "$address" | curl -qfsS --config - --proto '=https' --connect-timeout 3 --max-time "$budget" \
                -A 'Mozilla/5.0' -e "https://www.bilibili.com/video/$bv/" --max-filesize "$limit" -o "$file" 2>/dev/null || result=$?
            if [ "$result" = 0 ] &&
                bytes=$(wc -c <"$file") && [ "$bytes" -ge 50000 ] && [ "$bytes" -le "$limit" ] &&
                kind=$(dd if="$file" bs=1 skip=4 count=4 2>/dev/null) && [ "$kind" = ftyp ]; then
                exit 0
            fi
            if [ "$result" = 63 ] ||
               { [ "$result" = 23 ] && bytes=$(wc -c <"$file") && [ "$bytes" -ge "$((limit - 512))" ]; }; then
                limited=1
            fi
            # Drop partial bytes before opening another connection. Keep the
            # mktemp pathname allocated and let the owner unlink it on exit.
            : >"$file" || exit 1
    done <<EOF
$addresses
EOF
    [ "$limited" = 0 ] || exit 3
    exit 1
)

# The four small records are private to /tmp and serialized by network.lock.
# Reuse a resolved address for an adjacent track, then resolve again on expiry.
bili_cached_sources() (
    local path id duration expires now
    [ "${public_live_lane:-0}" != 1 ] && [ -z "${public_preferred_bitrate:-}" ] || return 1
    now=$(uptime_seconds) || return 1
    for path in "$state_dir"/bili-source.[1-4]; do
        [ -f "$path" ] && [ ! -L "$path" ] && [ -O "$path" ] || continue
        exec 6<"$path" || continue
        read -r id duration expires <&6 || continue
        [ "$id:$duration" = "$1:$2" ] || continue
        case "$expires" in ''|*[!0-9]*) continue;; esac
        [ "$now" -lt "$expires" ] || continue
        head -c 24600 <&6
        return
    done
    return 1
)

bili_lookup_sources() {
    local bv="$1" duration="$2" deadline="$3" hint_cid="${4:-}" attempt addresses result now slot
    for attempt in 1 2; do
        public_network_allowed || return 5
        result=0
        addresses=$(bili_resolve_audio "$bv" "$duration" '' "$hint_cid") || result=$?
        if [ "$result" != 0 ]; then
            bili_in_cooldown && return 13
            bili_auth_expired && return 12
        fi
        case "$result" in 5|10) return "$result";; esac
        if [ "$result" = 0 ] && [ -n "$addresses" ]; then
            if [ "${public_fresh_source:-0}" != 1 ] && [ "${public_live_lane:-0}" != 1 ] &&
               [ -z "${public_preferred_bitrate:-}" ] &&
               now=$(uptime_seconds) && public_network_allowed; then
                if { printf '%s %s %s\n' "$bv" "$duration" "$((now + 600))"; printf '%s\n' "$addresses"; } \
                     >"$state_dir/bili-source.new"; then
                    for slot in 4 3 2; do
                        [ ! -f "$state_dir/bili-source.$((slot-1))" ] ||
                            mv -f "$state_dir/bili-source.$((slot-1))" "$state_dir/bili-source.$slot" || :
                    done
                    mv -f "$state_dir/bili-source.new" "$state_dir/bili-source.1" || :
                fi
            fi
            printf '%s\n' "$addresses"
            return
        fi
        [ "$result" = 2 ] && [ "$attempt" = 1 ] && [ "$(uptime_seconds)" -lt "$deadline" ] || return 1
        music_trace resolve-retry
    done
}

bili_fetch_audio() (
    local bv="$1" expected="$2" file="$3" limit="$4" cached="${5:-}" deadline addresses result
    deadline=$(uptime_seconds) || return 1
    deadline=$((deadline + 15))
    if [ -z "$cached" ]; then
        cached=$(bili_cached_sources "$bv" "$expected") || cached=
    fi
    if [ -n "$cached" ]; then
        music_trace source-reused
        result=0
        bili_download_audio "$bv" "$file" "$limit" "$cached" "$deadline" || result=$?
        case "$result" in 0|3|5) return "$result";; esac
    fi
    addresses=$(bili_lookup_sources "$bv" "$expected" "$deadline") || return "$?"
    bili_download_audio "$bv" "$file" "$limit" "$addresses" "$deadline"
)

bili_login_status() {
    local message dy_msg saved values
    if bili_account_ready; then
        if bili_auth_expired; then
            message='哔哩哔哩：登录已过期，请重新扫码登录'
        elif bili_in_cooldown; then
            message='哔哩哔哩：已扫码登录（风控冷却中，自动用抖音兜底）'
        else
            message='哔哩哔哩：已扫码登录'
        fi
    else
        message='哔哩哔哩：未登录（请点下方扫码）'
    fi
    if douyin_account_ready; then
        if douyin_auth_expired; then
            dy_msg='抖音：登录已过期，请用小爱-抖音登录工具重新登录'
        elif douyin_in_cooldown; then
            dy_msg='抖音：已保存登录（风控冷却中，自动用B站兜底）'
        else
            dy_msg='抖音：已保存登录'
        fi
    else
        dy_msg='抖音：未登录（请用小爱-抖音登录工具）'
    fi
    message="$message ｜ $dy_msg"
    saved=$(/usr/lib/lx06/script-settings show "$installed_script") || return 1
    if command -v media_form >/dev/null; then
        saved=$(media_form "$saved" display) || return 1
    fi
    values=$(get "$saved" '@.values' | media_upgrade_presets) || return 1
    case "$values" in '{'*'}') printf '{"message":"%s","values":%s}\n' "$message" "$values";; *) return 1;; esac
}

music_channel_rules_valid() {
    local binary
    binary=$(public_pcm_binary) || return 1
    printf '%s' "$1" | "$binary" --validate-channels
}

public_duration_matches() {
    local actual="$1" expected="$2" tolerance=2500
    # The stock decoder can estimate VBR durations imprecisely. Allow a modest
    # difference when the complete file matches the HTTPS Archive manifest.
    if [ -n "$3" ] && [ "$((expected / 10))" -gt "$tolerance" ]; then tolerance=$((expected / 10)); fi
    [ "$actual" -gt 0 ] && [ "$actual" -ge "$((expected - tolerance))" ] &&
        [ "$actual" -le "$((expected + tolerance))" ]
}

# One bounded timestamp per observation. Never pass speech, media IDs,
# URLs, account data, or other caller-controlled fields to this function.
music_trace() {
    local tick
    case "$1" in
        official-play|mcp-play|official-next|mcp-next|request|replacement-ready|replacement-budget-release|replacement-early-release|replacement-stopped|skip|catalog-start|catalog-found|catalog-empty|catalog-ready|catalog-failed|guard-wait|guard-refused|guard-ready|refill-dialog|refill-owned|download-low-ram|download-low-tmp|download-ready|download-done|download-failed|prepared-ready|prepared-used|prepare-refused|submitted|progress|queue-published|slot-released|pending-released|stock-gain-held|stock-gain-released) ;;
        worker-request|worker-running|worker-launch-timeout|worker-entry|worker-admitted|worker-rejected|worker-return|worker-error|worker-signal) ;;
        catalog-published|catalog-merge-failed|catalog-single-track|catalog-search-failed|catalog-publication-deferred|catalog-transport-failed|catalog-response-rejected|catalog-search-retry|refill-eof-single-track|refill-stream-failed) ;;
        resolve-retry|download-budget-exceeded|mode-applied|refill-rebased|source-reused|source-prepared|pcm-low-memory|refill-memory-retry|skip-title-ready|skip-speech-start|skip-speech-end|pcm-prepare-start|pcm-prepare-ready) ;;
        pcm-memory-wait|pcm-memory-ready|pcm-memory-deferred|pcm-memory-resumed|pcm-memory-expired) ;;
        catalog-speech-correction|catalog-source-alternatives|queue-source-replaced|catalog-numeric-variants) ;;
        *) return 0;;
    esac
    read -r tick _ </proc/uptime || return 0
    printf '%s\n' "$tick" >"$state_dir/trace-$1" || :
}

public_download_limit() {
    local memory available swap_free reserve="$public_audio_reserve_kb" limit tmp_free
    memory=$(awk '$1 == "MemAvailable:" {available=$2} $1 == "SwapFree:" {swap=$2} END {print available, swap}' /proc/meminfo) || return 1
    read -r available swap_free <<EOF
$memory
EOF
    case "$available:$swap_free" in *[!0-9:]*|:*|*:) return 1;; esac
    # With little swap left, leave additional physical RAM for allocations
    # that can arrive while curl and the stock player are both active.
    [ "$swap_free" -ge 1024 ] || reserve=$((reserve + 8192))
    limit=$(((available - reserve) * 1024))
    [ "$limit" -ge 262144 ] || { music_trace download-low-ram; return 1; }
    tmp_free=$(df -Pk "$state_dir" | awk 'NR == 2 {print $4}') || return 1
    case "$tmp_free" in ''|*[!0-9]*) return 1;; esac
    # Keep room for dialogue scratch files on the same filesystem.
    if [ "$((tmp_free - 2048))" -lt "$((limit / 1024))" ]; then limit=$(((tmp_free - 2048) * 1024)); fi
    [ "$limit" -ge 262144 ] || { music_trace download-low-tmp; return 1; }
    printf '%s\n' "$limit"
}

public_clear_slot() {
    local file="$state_dir/public-$1.mp3"
    if [ -d "$state_dir/public-$1.pcm" ]; then public_pcm_remove "$1" || return 1; fi
    rm -f "$file" "$file.ready" "$file.headers" "$state_dir/public-$1.m4a"
}

public_pcm_binary() (
    local root path
    if root=$(music_provider_release 2>/dev/null) && [ -x "$root/music-pcm" ] && [ -f "$root/music-pcm" ] && [ ! -L "$root/music-pcm" ] && [ -O "$root/music-pcm" ]; then
        printf '%s\n' "$root/music-pcm"
        return 0
    fi
    path=/usr/lib/lx06/music-pcm
    if [ -x "$path" ] && [ -f "$path" ] && [ ! -L "$path" ] && [ -O "$path" ]; then
        printf '%s\n' "$path"
        return 0
    fi
    root=$(installed_music_release) || root="$portable_music_runtime"
    for path in "$root/music-pcm" "$root/bilibili-pcm" "$portable_music_runtime/bilibili-pcm"; do
        [ -x "$path" ] && [ -f "$path" ] && [ ! -L "$path" ] && [ -O "$path" ] || continue
        printf '%s\n' "$path"
        return 0
    done
    return 1
)

# Progress belongs to the decoder for this slot, independent of the native
# media status (which can describe a simultaneous voice reply).
public_pcm_state() {
    case "$1" in a|b) ;; *) return 1;; esac
    public_pcm_state_path "$state_dir/public-$1.pcm"
}

public_pcm_state_path() {
    local dir="$1" extra
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    { read -r pcm_phase pcm_position pcm_tick pcm_pid pcm_duck extra <"$dir/status" &&
      read -r pcm_duration <"$dir/duration"; } 2>/dev/null || return 1
    [ -z "$extra" ] || return 1
    case "$pcm_position:$pcm_tick:$pcm_pid:$pcm_duration" in *[!0-9:]*|:*|*:|*::* ) return 1;; esac
    case "$pcm_phase" in loading|ready|live|done|error) ;; *) return 1;; esac
    case "$pcm_duck" in 0|1) ;; *) return 1;; esac
    [ "$pcm_duration" -gt 0 ] && [ "$pcm_pid" -gt 1 ]
}

public_pcm_reader() {
    public_pcm_reader_path "$state_dir/public-$1.pcm"
}

public_pcm_reader_path() {
    local fd dir="$1"
    public_pcm_state_path "$dir" || return 1
    for fd in /proc/"$pcm_pid"/fd/*; do
        [ "$fd" -ef "$dir" ] && return 0
    done
    return 1
}

public_pcm_remove() {
    case "$1" in a|b) ;; *) return 1;; esac
    public_pcm_remove_path "$state_dir/public-$1.pcm"
}

public_pcm_remove_path() {
    local dir="$1" attempt=0 service services tick underruns queued buffered extra
    [ -d "$dir" ] && [ ! -L "$dir" ] && [ -O "$dir" ] || return 1
    if { read -r service <"$dir/service"; } 2>/dev/null; then
        case "$service" in lx06-bili-pcm-????????) ;; *) return 1;; esac
        case "$service" in *[!a-zA-Z0-9-]*) return 1;; esac
        if ! ubus -t 1 call service delete "{\"name\":\"$service\"}" >/dev/null 2>&1; then
            services=$(ubus -S -t 1 call service list "{\"name\":\"$service\"}") || return 1
            [ "$services" = '{}' ] || return 1
        fi
    fi
    while public_pcm_reader_path "$dir"; do
        attempt=$((attempt + 1))
        if [ "$attempt" -eq 8 ]; then
            kill "$pcm_pid" 2>/dev/null || :
        elif [ "$attempt" -eq 14 ]; then
            kill -9 "$pcm_pid" 2>/dev/null || :
        elif [ "$attempt" -ge 18 ]; then
            return 1
        fi
        sleep 0.05
    done
    if { read -r tick underruns queued buffered extra <"$dir/underruns"; } 2>/dev/null && [ -z "$extra" ]; then
        case "$tick:$underruns:${queued:-0}:${buffered:-0}" in *[!0-9:]*|:*|*::*|*:) ;; *)
            printf '%s %s %s %s\n' "$tick" "$underruns" "${queued:-0}" "${buffered:-0}" >"$state_dir/last-pcm-underrun" || :;;
        esac
    fi
    if { read -r tick queued buffered extra <"$dir/underrun-timing"; } 2>/dev/null && [ -z "$extra" ]; then
        case "$tick:$queued:$buffered" in *[!0-9:]*|:*|*::*|*:) ;; *)
            printf '%s %s %s\n' "$tick" "$queued" "$buffered" >"$state_dir/last-pcm-underrun-timing" || :;;
        esac
    fi
    # Persist learned full-track EBU-R128 integrated RMS for constant ReplayGain on future plays
    local tid lrms ldb=/data/lx06/music-accounts/loudness.tsv
    if { read -r tid <"$dir/track-id"; } 2>/dev/null && { read -r lrms <"$dir/loudness"; } 2>/dev/null; then
        case "$tid" in
            ''|*[!a-zA-Z0-9_.:-]*) ;;
            *) case "$lrms" in ''|*[!0-9]*) ;; *)
                if [ "$lrms" -ge 500 ] && [ "$lrms" -le 32768 ]; then
                    mkdir -p /data/lx06/music-accounts 2>/dev/null || :
                    [ -f "$ldb" ] || : >"$ldb" 2>/dev/null || :
                    awk -F '\t' -v k="$tid" -v v="$lrms" '
                        $1 != k && NF == 2 { a[++n] = $0 }
                        END {
                            a[++n] = k "\t" v
                            start = n > 1000 ? n - 999 : 1
                            for (i = start; i <= n; i++) print a[i]
                        }
                    ' "$ldb" 2>/dev/null >"$ldb.new.$$" && mv -f "$ldb.new.$$" "$ldb" 2>/dev/null || rm -f "$ldb.new.$$" 2>/dev/null || :
                fi;;
            esac;;
        esac
    fi
    rm -f "$dir/status" "$dir/status.new" "$dir/origin" "$dir/origin.1" "$dir/origin.2" "$dir/service" "$dir/duration" "$dir/probe-window" "$dir/activate" "$dir/finish" \
        "$dir/audible" "$dir/audible.new" "$dir/lane-stream" "$dir/lane-prefill" \
        "$dir/track-id" "$dir/loudness-in" "$dir/loudness" "$dir/loudness.new" \
        "$dir/underruns" "$dir/underruns.new" "$dir/underrun-timing" "$dir/resume" && rmdir "$dir"
}

public_pcm_launch() {
    local dir="$1" path="$2" service="$3" request
    . /usr/share/libubox/jshn.sh
    json_init
    json_add_string name "$service"
    json_add_object instances
    json_add_object audio
    json_add_array command
    json_add_string '' "$path"
    json_add_string '' "$dir"
    json_add_string '' "$state_dir"
    json_close_array
    json_close_object
    json_close_object
    request=$(json_dump) || return 1
    ubus -t 1 call service set "$request" >/dev/null
}

public_pcm_memory_available() {
    awk '
        /^MemAvailable:/ { available=$2 }
        /^MemFree:/ { free=$2 }
        /^CmaFree:/ { cma=$2 }
        /^SwapFree:/ { swap=$2 }
        END {
            # Keep physical non-CMA headroom for kernel stacks while allowing
            # smooth concurrent streaming + voice dialogue backed by zram.
            if (free-cma<2560) exit 1
            if (available>=14336 && swap>=2048) exit 0
            if (available>=18432) exit 0
            exit 1
        }
    ' /proc/meminfo
}

public_pcm_wait_memory() {
    local now
    public_pcm_memory_available && return 0
    [ "${public_background:-0}" != 1 ] &&
        [ -n "${public_request:-}${refill_skip:-}" ] || return 3
    now=$(uptime_millis) || return 3
    if [ -z "$memory_deadline" ]; then
        if [ "${LX06_MCP_SESSION:-0}" = 1 ]; then
            memory_deadline=$((now + 500))
        else
            memory_deadline=$((now + 7000))
        fi
    fi
    music_trace pcm-memory-wait
    while [ "$now" -lt "$memory_deadline" ]; do
        public_network_allowed || return 5
        sleep 0.25
        if public_pcm_memory_available; then
            public_network_allowed || return 5
            music_trace pcm-memory-ready
            return 0
        fi
        now=$(uptime_millis) || break
    done
    return 3
}

public_pcm_prepare() {
    local id="$1" duration="$2" dir="$3" binary="$4" hint_cid="${5:-}" addresses address deadline now attempt=0 service waited
    local memory_deadline= memory_result probe_seconds saved
    saved=$(/usr/lib/lx06/script-settings show "$installed_script" 2>/dev/null) || saved=
    probe_seconds=$(get "$saved" '@.values.preflight_seconds') || probe_seconds=2
    case "$probe_seconds" in [1-5]) ;; *) probe_seconds=2;; esac
    local is_douyin=0
    case "$id" in
        douyin-aac:*) is_douyin=1;;
        *) bili_id "$id" || return 1;;
    esac
    public_pcm_wait_memory || { memory_result=$?; if [ "$memory_result" = 3 ]; then music_trace pcm-low-memory; music_log "预检暂缓 原因=可用内存不足"; fi; return "$memory_result"; }
    chmod 700 "$state_dir" 2>/dev/null || :
    service="lx06-bili-pcm-${dir##*.}"
    deadline=$(uptime_seconds) || return 1
    if [ "$is_douyin" = 1 ]; then
        addresses=$(douyin_lookup_aac_url "${id#douyin-aac:}") || return "$?"
    else
        addresses=$(public_fresh_source=1 bili_lookup_sources "$id" "$duration" "$((deadline+8))" "$hint_cid") || return "$?"
    fi
    while IFS= read -r address; do
        if [ "$is_douyin" = 1 ]; then
            douyin_cdn_url "$address" || continue
        else
            bili_cdn_url "$address" || continue
        fi
        public_network_allowed || return 5
        [ "$attempt" -lt 6 ] || break
        attempt=$((attempt + 1))
        if [ -f "$dir/service" ]; then public_pcm_remove_path "$dir" && mkdir -m 700 "$dir" || return 1; fi
        if [ "${public_live_lane:-0}" = 1 ]; then
            : >"$dir/lane-stream"
            if [ -S "$state_dir/pcm-output.sock" ]; then : >"$dir/lane-prefill"; fi
        fi
        printf '%s\n' "$service" >"$dir/service" && printf '%s\n' "$duration" >"$dir/duration" &&
            printf '%s\n' "$probe_seconds" >"$dir/probe-window" &&
            printf '%s\n' "$id" >"$dir/track-id" &&
            (
                cached_rms=
                if [ -s /data/lx06/music-accounts/loudness.tsv ]; then
                    cached_rms=$(awk -F '\t' -v k="$id" '$1==k {v=$2} END{if(v+0>=500 && v+0<=32768) print v}' /data/lx06/music-accounts/loudness.tsv 2>/dev/null || :)
                fi
                if [ -n "$cached_rms" ]; then
                    printf '%s\n' "$cached_rms" >"$dir/loudness-in" || :
                else
                    rm -f "$dir/loudness-in" 2>/dev/null || :
                fi
            ) &&
            if [ "$is_douyin" = 1 ]; then
                printf 'url = "%s"\nreferer = "https://www.douyin.com/"\nuser-agent = "%s"\n' "$address" "$douyin_ua" >"$dir/origin" || return 1
                local dy_alt dy_idx=0
                rm -f "$dir/origin.1" "$dir/origin.2" 2>/dev/null || :
                while IFS= read -r dy_alt; do
                    [ -n "$dy_alt" ] && [ "$dy_alt" != "$address" ] || continue
                    douyin_cdn_url "$dy_alt" || continue
                    dy_idx=$((dy_idx + 1))
                    printf 'url = "%s"\nreferer = "https://www.douyin.com/"\nuser-agent = "%s"\n' "$dy_alt" "$douyin_ua" >"$dir/origin.$dy_idx" || :
                    [ "$dy_idx" -lt 2 ] || break
                done <<DY_ALT_EOF
$addresses
DY_ALT_EOF
            else
                printf 'url = "%s"\nreferer = "https://www.bilibili.com/video/%s/"\nuser-agent = "Mozilla/5.0"\n' "$address" "$id" >"$dir/origin" || return 1
                # Also write up to 2 backup CDN mirrors of the exact same .m4s file for seamless Range failover.
                local base_path alt_addr alt_path alt_idx=0
                base_path=${address%%\?*}; base_path=${base_path##*/}
                rm -f "$dir/origin.1" "$dir/origin.2" 2>/dev/null || :
                while IFS= read -r alt_addr; do
                    [ -n "$alt_addr" ] && [ "$alt_addr" != "$address" ] || continue
                    bili_cdn_url "$alt_addr" || continue
                    alt_path=${alt_addr%%\?*}; alt_path=${alt_path##*/}
                    [ "$alt_path" = "$base_path" ] || continue
                    alt_idx=$((alt_idx + 1))
                    printf 'url = "%s"\nreferer = "https://www.bilibili.com/video/%s/"\nuser-agent = "Mozilla/5.0"\n' "$alt_addr" "$id" >"$dir/origin.$alt_idx" || :
                    [ "$alt_idx" -lt 2 ] || break
                done <<ALT_EOF
$addresses
ALT_EOF
            fi
        public_pcm_wait_memory || { memory_result=$?; if [ "$memory_result" = 3 ]; then music_trace pcm-low-memory; music_log "预检暂缓 原因=可用内存不足"; fi; return "$memory_result"; }
        public_network_allowed || return 5
        [ "${public_live_lane:-0}" != 1 ] || music_trace pcm-stream-launch
        public_pcm_launch "$dir" "$binary" "$service" || :
        if [ "${public_background:-0}" != 1 ]; then
            waited=0
            "$binary" --wait-ready "$dir" "$state_dir" "${public_request:-}" || waited=$?
            case "$waited" in 0) return 0;; 5) return 5;; 2) ;; *) continue;; esac
        fi
        # A previous binary can still play. Fall back to its status file.
        deadline=$(uptime_millis) || return 1
        deadline=$((deadline+probe_seconds*1000))
        while now=$(uptime_millis) && [ "$now" -lt "$deadline" ]; do
            public_network_allowed || return 5
            if public_pcm_state_path "$dir"; then
                [ "$pcm_phase" != error ] || break
                [ "$pcm_phase" != ready ] || return 0
            fi
            sleep 0.05
        done
    done <<EOF
$addresses
EOF
    music_log "音源预检未通过 候选地址数=${attempt:-0} 预检秒数=$probe_seconds 播放器状态=${pcm_phase:-未就绪}"
    if [ "$is_douyin" = 1 ] && [ "${dy_refreshed:-0}" != 1 ]; then
        rm -f "$state_dir/dy-aac-${id#douyin-aac:}" 2>/dev/null || :
        local fresh_addrs
        if fresh_addrs=$(douyin_lookup_aac_url "${id#douyin-aac:}" 1) && [ -n "$fresh_addrs" ]; then
            dy_refreshed=1 public_pcm_prepare "$id" "$duration" "$dir" "$binary" "$hint_cid"
            return "$?"
        fi
    fi
    return 1
}

public_pcm_prepare_job() (
    local attempts=0
    exec 9>&-
    exec 8>"$state_dir/pcm-candidate.lock"
    until flock -n 8; do
        public_network_allowed || return 5
        attempts=$((attempts + 1))
        [ "$attempts" -lt 20 ] || return 5
        sleep 0.1
    done
    public_network_allowed || return 5
    ( public_network public_pcm_prepare "$@" )
)

public_clear_pending() {
    rm -f "$state_dir/pending-slot" "$state_dir/pending-id" "$state_dir/pending-until" "$state_dir/pending-queue" "$state_dir/pending-scope"
}

# Caller owns control.lock. Stop a native player only when it holds one of
# our files. The independent AUX route must not be stopped on a queue change.
public_retire_player() {
    local slot reply
    for slot in a b; do
        if [ ! -d "$state_dir/public-$slot.pcm" ] && public_player_holds_slot "$slot"; then
            reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] && stopped_status || return 1
            public_player_holds_slot "$slot" && return 1
        fi
        public_clear_slot "$slot" || return 1
    done
}

public_teardown_music() {
    stop_refill
    if command -v public_lane_stop >/dev/null 2>&1; then public_lane_stop; fi
    /bin/wakeup.sh --lx06-music-stock release >/dev/null 2>&1 || :
    music_stock_light off || :
    public_clear_pending
    rm -f "$state_dir/owner" "$state_dir/last-batch" "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/public-queue.new" \
        "$state_dir/skip" "$state_dir/mode" "$state_dir/mode.new" "$state_dir/current" "$state_dir/current.new" \
        "$state_dir/ended" "$state_dir/play-request" "$state_dir/skip-result" "$state_dir/skip-result.new" \
        "$state_dir/skip-title" "$state_dir/skip-title.new" "$state_dir/playlist-id" "$state_dir/visited" "$state_dir/history"
    public_clear_prepared
    public_clear_slot a
    public_clear_slot b
    public_clear_idle_scratch
}

public_missing_title() {
    local slot= reply message='没找到这首歌的完整版。'
    if [ -d "$state_dir/public-a.pcm" ] || [ -d "$state_dir/public-b.pcm" ]; then
        public_clear_slot a && public_clear_slot b || error '没找到这首歌的完整版，暂未确认播放器已停止。'
    elif { read -r slot <"$state_dir/public-slot"; } 2>/dev/null; then
        case "$slot" in
            a|b)
                if public_snapshot && public_player_holds_slot "$slot"; then
                    reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] && stopped_status ||
                        error '没找到这首歌的完整版，暂未确认播放器已停止。'
                fi;;
        esac
    fi
    public_teardown_music
    flock -u 9
    if [ "$music_entry" = official ]; then
        (
            . /usr/share/libubox/jshn.sh
            json_init
            json_add_string text "$message"
            json_add_int play 1
            json_add_int save 0
            ubus -t 3 call mibrain text_to_speech "$(json_dump)" >/dev/null
        ) || :
    fi
    error "$message"
}

# A downloader owns this temporary file until it reacquires control.lock.
public_drop_stage() {
    [ -z "${public_stage:-}" ] || rm -f "$public_stage"
    public_stage=
}

# Retire scratch from an interrupted job when no playlist or request owns it.
# Take the network lock as well so a remaining curl cannot be using these paths.
public_clear_idle_scratch() (
    [ ! -e "$state_dir/public-slot" ] && [ ! -e "$state_dir/pending-slot" ] &&
        ! public_request_current && ! refill_running || return 0
    exec 7>"$state_dir/network.lock"
    flock -n 7 || return 0
    for scratch in "$state_dir"/pcm.????????; do
        [ ! -d "$scratch" ] || public_pcm_remove_path "$scratch" || :
    done
    rm -f "$state_dir"/tail.???????? "$state_dir"/api.?????? "$state_dir"/catalog.???????? \
        "$state_dir"/catalog.????????.out "$state_dir"/refill.???????? "$state_dir"/bili-source.[1-4] \
        "$state_dir"/bili-source.new
    douyin_helper prune-cache "$state_dir" 7200 >/dev/null 2>&1 || :
)

public_read_receipt() {
    { read -r public_receipt _ <"$state_dir/current"; } 2>/dev/null && [ -n "$public_receipt" ]
}

public_lock_refill() {
    local attempts=0
    until flock -n 9; do
        attempts=$((attempts + 1))
        [ "$attempts" -lt 20 ] || return 1
        sleep 0.1
    done
}

public_request_current() {
    local id pid until now ignored
    { read -r id pid until <"$state_dir/play-request"; } 2>/dev/null || return 1
    case "$pid:$until" in *[!0-9:]*|:*|*:) return 1;; esac
    read -r now ignored </proc/uptime || return 1
    [ -n "$id" ] && [ "${now%%.*}" -lt "$until" ] && kill -0 "$pid" 2>/dev/null || return 1
    [ -z "${1:-}" ] || [ "$id" = "$1" ]
}

public_request_begin() {
    local now previous pid until
    verified_old_pid=
    if { read -r previous pid until <"$state_dir/play-request"; } 2>/dev/null &&
        public_foreground_pid "$pid" "$previous"; then
        verified_old_pid=$pid
    fi
    read -r public_request </proc/sys/kernel/random/uuid || return 1
    [ -n "$public_request" ] && now=$(uptime_seconds) || return 1
    public_request_save "$((now + 120))"
}

public_network_allowed() {
    if [ -n "${public_request:-}" ]; then
        public_request_current "$public_request"
    else
        ! public_request_current && { [ "${public_background:-0}" != 1 ] ||
            { [ "${public_catalog_job:-0}" = 1 ] && [ -s "$state_dir/skip" ]; } ||
            ! public_dialog_busy "${public_catalog_job:-0}"; }
    fi
}

# Serialize network allocations. No curl or parser can inherit the control lock.
# Use the command substitution's process for fd isolation. Non-capturing
# calls explicitly provide their own subshell so fd 9 survives in the parent.
public_network() {
    local attempts=0
    exec 9>&-
    exec 7>"$state_dir/network.lock"
    until flock -n 7; do
        public_network_allowed || return 5
        attempts=$((attempts + 1))
        [ "$attempts" -lt 200 ] || return 5
        sleep 0.1
    done
    public_network_allowed || return 5
    "$@"
}

public_download_stage() {
    local limit
    limit=$(public_download_limit) || return 3
    music_trace download-ready
    local result=0
    bili_fetch_audio "$1" "$2" "$3" "$limit" "${4:-}" || result=$?
    case "$result" in
        0) music_trace download-done;;
        3) music_trace download-budget-exceeded;;
        *) music_trace download-failed;;
    esac
    return "$result"
}

# Only the owning queue may use the spare rows. A new request replaces
# this one bounded list under control.lock; a late worker cannot publish it.
media_pool_store() (
    local id="$1" tmp
    [ -n "$id" ] || return 0
    umask 077
    tmp=$(mktemp "$state_dir/.pool.XXXXXX") || return 1
    { printf '%s\n' "$id"; printf '%s\n' "$2" | LC_ALL=C awk -F '\t' '
        NF>=6 && $6=="full" && !seen[$1]++ && n<32 && bytes+length($0)<24576 {
            print; bytes+=length($0)+1; n++
        }'; } >"$tmp" && mv -f "$tmp" "$state_dir/pool" || rm -f "$tmp"
)
media_pool() {
    local id
    [ -n "${playlist_gen:-}" ] && [ -f "$state_dir/pool" ] && [ ! -L "$state_dir/pool" ] || return 1
    ID="$playlist_gen" awk 'NR==1{if($0!=ENVIRON["ID"])exit 1; next} {print}' "$state_dir/pool"
}

public_queue_owner() {
    if [ "${scope:-}" = video ]; then printf 'video\n'; else printf 'music\n'; fi
}

public_refill_still_owns() {
    local queue_owner
    { read -r queue_owner <"$state_dir/owner"; } 2>/dev/null && [ "$queue_owner" = "$(public_queue_owner)" ] &&
        public_read_receipt && [ "$public_receipt" = "$refill_receipt" ]
}

public_read_skip() {
    local receipt request until now action entry ignored
    { read -r receipt request until action entry <"$state_dir/skip"; } 2>/dev/null || return 1
    [ "$receipt" = "$refill_receipt" ] && [ -n "$request" ] || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    read -r now ignored </proc/uptime && [ "${now%%.*}" -lt "$until" ] || return 1
    case "$action" in ''|next) skip_action=next;; previous|replay) skip_action=$action;; *) return 1;; esac
    skip_entry=$entry
    skip_id=$request
}

public_skip_unchanged() {
    local skip_id= skip_action= skip_entry=
    if [ -n "${refill_skip:-}" ]; then
        public_read_skip && [ "$skip_id" = "$refill_skip" ]
    else
        [ ! -e "$state_dir/skip" ]
    fi
}

public_skip_complete() {
    [ -n "${refill_skip:-}" ] || return 0
    printf '%s %s\n' "$refill_skip" "$1" >"$state_dir/skip-result.new" &&
        mv -f "$state_dir/skip-result.new" "$state_dir/skip-result" || :
}

public_wait_skip_result() {
    local wanted="$1" now deadline id outcome title reported=0 generation= active=
    { read -r generation _ <"$state_dir/request-owner"; } 2>/dev/null || generation=
    now=$(uptime_millis) || return 1
    deadline=$((now+8000))
    flock -u 9 || return 1
    while now=$(uptime_millis) && [ "$now" -lt "$deadline" ]; do
        if [ "${LX06_MCP_SKIP_TITLE:-0}" = 1 ] && [ "$reported" = 0 ] &&
           { IFS="$tab" read -r id title <"$state_dir/skip-title"; } 2>/dev/null &&
           [ "$id" = "$wanted" ] && [ -n "$title" ]; then
            printf 'title\t%s\n' "$title"
            reported=1
        fi
        if { read -r id outcome <"$state_dir/skip-result"; } 2>/dev/null && [ "$id" = "$wanted" ]; then
            case "$outcome" in ended) return 3;; bili-auth) return 12;; bili-limit) return 13;; esac
            [ "$outcome" = played ]
            return "$?"
        fi
        # Stop and explicit replacement invalidate the waiting skip.
        # Do not hold a dialogue for the full 8/22 second timeout.
        if [ -n "$generation" ]; then
            { read -r active _ <"$state_dir/request-owner"; } 2>/dev/null || active=
            [ "$active" = "$generation" ] || return 4
        fi
        sleep 0.08
    done
    return 2
}

public_refill_can_commit() {
    public_refill_still_owns || return 1
    ! public_request_current || return 1
    [ ! -e "$state_dir/pending-slot" ] && public_skip_unchanged && ! public_music_switch_waits || return 1
    public_read_mode
    [ "$queue_mode:$queue_resume" = "$refill_mode" ]
}

public_note_exit() {
    # A single bounded record: no song titles, track identifiers or URLs.
    printf '%s %s\n' "$(uptime_seconds)" "$1" >"$state_dir/refill-exit" || :
}

public_pcm_note_finish() {
    local stage code position extra
    { read -r stage code position extra <"$state_dir/public-$1.pcm/finish"; } 2>/dev/null || return 0
    case "$stage" in launch|stream|wait|download|audio|drain) ;; *) return 0;; esac
    case "${code#-}:$position" in *[!0-9:]*|:*|*:) return 0;; esac
    [ -z "$extra" ] || return 0
    printf '%s %s %s %s\n' "$(uptime_millis)" "$stage" "$code" "$position" >"$state_dir/last-pcm-finish" || :
}

public_record_current() {
    local slot="$1" index="$2" file_id
    if [ -d "$state_dir/public-$slot.pcm" ]; then
        public_pcm_state "$slot" && [ "$pcm_phase" = live ] || return 1
        file_id="pcm:$pcm_pid"
    else
    # The stock BusyBox image has ls but does not ship the stat applet.
        file_id=$(LC_ALL=C ls -Lidn "$state_dir/public-$slot.m4a" | awk 'NR==1 && $1 ~ /^[0-9]+$/ && $6 ~ /^[0-9]+$/ && $6+0>0 {print $1 ":" $6}')
    fi
    [ -n "$file_id" ] || return 1
    printf '%s %s %s %s\n' "$public_submission" "$slot" "$index" "$file_id" >"$state_dir/current.new" &&
        mv -f "$state_dir/current.new" "$state_dir/current"
}

# Call after the new track has confirmed progress, with control.lock held.
# Publish ownership before unlinking the old audio; repeat keeps its own slot.
public_commit_slot() {
    local slot="$1" index="$2" retired had_audio=0
    case "$slot" in a) retired=b;; b) retired=a;; *) return 1;; esac
    public_record_current "$slot" "$index" || return 1
    printf '%s\n' "$slot" >"$state_dir/public-slot" || return 1
    public_clear_pending || return 1
    if [ -e "$state_dir/public-$retired.m4a" ] || [ -d "$state_dir/public-$retired.pcm" ]; then had_audio=1; fi
    public_clear_slot "$retired" || return 1
    if [ "$had_audio" = 1 ]; then music_trace slot-released; fi
}

# Call with control.lock held. A TTS handoff, pause, failed query, or
# playing URL may still need the file. Require two stopped snapshots.
public_reclaim_stopped_cache() {
    local info attempt slot="$1" current duck_dir=/tmp/lx06-music-duck active now
    if [ -n "$slot" ]; then
        read -r current <"$state_dir/public-slot" || return 0
        [ "$slot" = "$current" ] || return 0
    fi
    if { read -r active <"$state_dir/public-slot"; } 2>/dev/null && public_pcm_state "$active"; then
        case "$pcm_phase" in
            done|error) ;;
            live)
                now=$(uptime_millis) || return 0
                [ "$((now-pcm_tick))" -ge 8000 ] || return 0
                public_clear_slot "$active" || return 1;;
            *) return 0;;
        esac
    else
      for attempt in 1 2; do
        [ ! -e "$duck_dir/levels" ] && [ ! -e "$duck_dir/stock-levels" ] || return 0
        info=$(status) && player_fields "$info" || return 0
        case "$play_status:$play_type" in 0:|0:3|3:|3:3) ;; *) return 0;; esac
        [ "$attempt" = 2 ] || sleep 0.25
      done
    fi
    [ ! -e "$duck_dir/levels" ] && [ ! -e "$duck_dir/stock-levels" ] || return 0
    public_player_holds_slot a && return 0
    public_player_holds_slot b && return 0
    public_clear_slot a && public_clear_slot b || return 1
    public_clear_pending && public_clear_prepared &&
        rm -f "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/skip" "$state_dir/last-batch" "$state_dir/current" "$state_dir/ended" "$state_dir/playlist-id" "$state_dir/visited" "$state_dir/history"
}

# A timed-out URL submission can outlive its caller. Allow a replacement
# after the recovery window only if the player positively reports idle.
public_expire_pending() {
    local until now pending
    [ -f "$state_dir/pending-slot" ] || return 0
    read -r until <"$state_dir/pending-until" || return 1
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(uptime_seconds) || return 1
    [ "$now" -ge "$until" ] || return 1
    if read -r pending <"$state_dir/pending-slot" && [ -d "$state_dir/public-$pending.pcm" ]; then
        public_clear_slot "$pending" && public_clear_pending
        return "$?"
    fi
    public_reclaim_stopped_cache '' || return 1
    [ ! -f "$state_dir/pending-slot" ]
}

# Wait without monopolizing the lock needed by the confirmation worker.
# A newer command invalidates this wait before we touch the player.
public_wait_pending() {
    local deadline now
    [ -f "$state_dir/pending-slot" ] || return 0
    now=$(uptime_seconds) || return 1
    deadline=$((now + $1))
    while public_request_current "$public_request"; do
        public_expire_pending && return 0
        now=$(uptime_seconds) || break
        [ "$now" -lt "$deadline" ] || break
        flock -u 9 || return 1
        sleep 0.25
        public_lock_refill || return 1
    done
    return 1
}

# Called with control.lock held. A stock catalog track has a numeric audio
# ID; our local and direct-URL tracks do not. Reclaim only when the player
# positively identifies a stock track, never on an incomplete status read.
public_reclaim_native_cache() {
    public_snapshot || return 1
    case "$play_status:$play_type" in 1:3|2:3) ;; *) return 1;; esac
    [ -n "$play_id" ] || return 1
    public_player_holds_slot a && return 1
    public_player_holds_slot b && return 1
    public_clear_slot a && public_clear_slot b && public_clear_prepared &&
        rm -f "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/skip" "$state_dir/last-batch" \
            "$state_dir/current" "$state_dir/ended" "$state_dir/playlist-id" "$state_dir/visited" "$state_dir/history"
}

public_player_holds_slot() {
    local slot="$1" file pid fd pids
    case "$slot" in a|b) ;; *) return 1;; esac
    if [ -d "$state_dir/public-$slot.pcm" ]; then
        public_pcm_reader "$slot" && [ "$pcm_phase" = live ]
        return "$?"
    fi
    file="$state_dir/public-$slot.m4a"
    [ -s "$file" ] && [ ! -L "$file" ] || return 1
    pids=$(pidof mediaplayer) || return 1
    for pid in $pids; do
        case "$pid" in ''|*[!0-9]*) continue;; esac
        for fd in /proc/"$pid"/fd/*; do
            [ "$fd" -ef "$file" ] && [ "$(readlink "$fd")" = "$file" ] && return 0
        done
    done
    return 1
}

public_confirm_progress() {
    local info
    if [ -d "$state_dir/public-$1.pcm" ]; then
        public_pcm_reader "$1" && [ "$pcm_phase" = live ] && [ "$pcm_position" -gt 100 ] || return 1
        play_status=1 play_type=3 play_id= play_position=$pcm_position play_duration=$pcm_duration
        return 0
    fi
    info=$(status) && player_fields "$info" || return 1
    [ "$play_status" = 1 ] && [ "$play_type" = 3 ] && [ -z "$play_id" ] || return 1
    # The decoder's duration may differ from the upstream catalog. Require
    # the player to have opened this local file before claiming its progress.
    [ "${play_position:-0}" -gt 100 ] && [ "${play_duration:-0}" -ge "$play_position" ] &&
        public_player_holds_slot "$1"
}

public_pending_matches() {
    local pending id
    { read -r pending <"$state_dir/pending-slot" && [ "$pending" = "$1" ] &&
      read -r id <"$state_dir/pending-id" && [ "$id" = "$2" ]; } 2>/dev/null
}

# Success passes the lock to the caller, which publishes the queue before
# another control can run. Explicit stop remains available while we wait.
public_wait_late() {
    local slot="$1" submission="$3" deadline previous=0 previous_duration= poll_interval=0.5
    [ -z "${refill_skip:-}" ] || poll_interval=0.20
    [ ! -d "$state_dir/public-$slot.pcm" ] || poll_interval=0.10
    [ -n "$submission" ] || return 1
    if [ -n "${4:-}" ]; then
        deadline=$(( $(uptime_seconds) + $4 ))
    else
        { read -r deadline <"$state_dir/pending-until"; } 2>/dev/null || return 1
        case "$deadline" in ''|*[!0-9]*) return 1;; esac
    fi
    while [ "$(uptime_seconds)" -lt "$deadline" ]; do
        sleep "$poll_interval"
        flock -n 9 || continue
        if ! public_pending_matches "$slot" "$submission"; then
            flock -u 9
            return 1
        fi
        if public_confirm_progress "$slot"; then
            if [ "$previous" -gt 0 ] && [ "$previous_duration" = "$play_duration" ] && [ "$play_position" -gt "$previous" ]; then
                public_submission=$submission
                if ! public_started_at=$(uptime_millis); then
                    flock -u 9
                    return 1
                fi
                # Catch a late native media submission as PCM becomes live.
                if [ "$music_entry" != official ] && [ -z "${refill_receipt:-}" ] &&
                   [ -d "$state_dir/public-$slot.pcm" ]; then
                    if _mp_info=$(status) && player_fields "$_mp_info"; then
                        case "$play_status:$play_type" in
                            1:3|1:5|2:3|2:5) stop_player >/dev/null 2>&1 || :;;
                        esac
                    fi
                fi
                music_trace progress
                return 0
            fi
            previous=$play_position previous_duration=$play_duration
        else
            previous=0
        fi
        flock -u 9
    done
    return 1
}

# Only the worker for this exact submission may retire it. An old worker
# can wake after a stop or replacement has already reused the same slot.
public_complete_pending() {
    public_wait_late "$1" "$2" "$3" && return 0
    public_lock_refill || return 1
    if public_pending_matches "$1" "$3"; then
        public_note_exit unconfirmed-start
        if public_expire_pending; then
            music_trace pending-released
            music_stock_light off || :
        fi
    fi
    flock -u 9
    return 1
}

public_read_player_key() {
    # A snapshot without a usable identity is not permission to stop a player.
    case "$play_status:$play_type" in
        0:|0:3|3:|3:3) current_player_key=idle;;
        1:3|2:3)
            # The stock player can keep its active state while decoder metadata
            # is unavailable. A zero duration does not identify another song.
            [ -n "$play_position" ] && [ "${play_duration:-0}" -gt 0 ] || return 1
            current_player_key="$play_status:$play_id:$play_duration";;
        *) return 1;;
    esac
}

public_player_key() {
    local current_player_key
    public_read_player_key && printf '%s\n' "$current_player_key"
}

public_can_replace() {
    local key="$1" position="$2" stamp="$3" current now elapsed ended_receipt ended_at
    current=$(public_player_key) || return 1
    if [ "${public_proven_eof:-0}" = 1 ]; then
        # Only the owned refill worker can prove this terminal snapshot.
        # The decoder can change status at EOF without changing the track.
        case "$key" in
            idle) [ "$current" = idle ];;
            [12]::*)
                [ "$position" -ge "${key##*:}" ] &&
                    { [ "$current" = idle ] ||
                      { [ "${current#*:}" = "${key#*:}" ] && [ "$play_position" = "$position" ]; }; };;
            *) return 1;;
        esac
        return $?
    fi
    if [ "$current" = idle ]; then
        [ "$key" = idle ] && return 0
        [ "${key%%:*}" = 1 ] || return 1
        # The refill worker can attest natural EOF only for the same track.
        if [ "${public_automatic:-0}" != 1 ]; then
            [ "${public_guard_receipt:-}" ] && public_read_receipt &&
                [ "$public_receipt" = "$public_guard_receipt" ] || return 1
            if { read -r ended_receipt ended_at <"$state_dir/ended"; } 2>/dev/null &&
                [ "$ended_receipt" = "$public_guard_receipt" ] && [ "$ended_at" -ge "$stamp" ]; then
                return 0
            fi
        fi
        now=$(uptime_millis) || return 1
        public_track_ended "${key##*:}" "$position" "$((now - stamp))"
        return $?
    fi
    [ "$current" = "$key" ] && [ "$key" != idle ] || return 1
    if [ "$play_status" = 2 ]; then
        [ "$play_position" = "$position" ]
    else
        # A running URL can restart with the same duration. A backward jump
        # is not a continuation of the snapshot we authorized.
        now=$(uptime_millis) || return 1
        elapsed=$((now - stamp))
        [ "$elapsed" -ge 0 ] && [ "$play_position" -ge "$position" ] &&
            [ "$((play_position - position))" -le "$((elapsed + 1500))" ]
    fi
}

public_snapshot() {
    local info slot now
    if { read -r slot <"$state_dir/public-slot"; } 2>/dev/null && [ -d "$state_dir/public-$slot.pcm" ]; then
        play_status=3 play_type=3 play_id= play_duration=0 play_position=0
        if public_pcm_state "$slot" && [ "$pcm_phase" = live ] && now=$(uptime_millis) &&
           [ "$((now-pcm_tick))" -lt 5000 ]; then
            play_status=1 play_position=$pcm_position play_duration=$pcm_duration
        fi
        return 0
    fi
    info=$(status) && player_fields "$info"
}

public_guard_replacement() {
    public_guard_key=$(public_player_key) || return 1
    public_guard_position=$play_position
    public_guard_stamp=$(uptime_millis)
    public_guard_receipt=
    if [ "${public_automatic:-0}" != 1 ] && [ "${public_guard_key%%:*}" = 1 ] &&
        [ -z "$play_id" ] && public_read_receipt; then
        public_guard_receipt=$public_receipt
    fi
    [ -n "$public_guard_stamp" ]
}

# Official speech can report playing with neither a media type nor any
# track fields. Download while that speech plays. Afterward, replace only
# an idle player or the same owned file that resumed after the reply.
public_unidentified_speech() {
    [ "$music_entry" = official ] || return 1
    case "$play_status:$play_type:$play_id:$play_position:$play_duration" in
        1::::|1:1:*) return 0;;
    esac
    return 1
}

public_wait_idle_guard() {
    local deadline now slot
    now=$(uptime_millis) || return 1
    deadline=$((now + 8000))
    while public_request_current "$public_request"; do
        if public_snapshot; then
            if [ "$(public_player_key)" = idle ]; then public_guard_replacement; return $?; fi
            if [ -n "${deferred_receipt:-}" ] && public_read_receipt &&
               [ "$public_receipt" = "$deferred_receipt" ] &&
               read -r slot <"$state_dir/public-slot" && public_player_holds_slot "$slot"; then
                public_guard_replacement && return 0
            fi
            public_unidentified_speech || return 1
        fi
        now=$(uptime_millis) && [ "$now" -lt "$deadline" ] || return 1
        flock -u 9 || return 1
        sleep 0.4
        public_lock_refill || return 1
        [ ! -e "$state_dir/pending-slot" ] || return 1
    done
    return 1
}

public_dialog_busy() {
    local name stamp now= age limit
    [ ! -e /tmp/lx06-music-duck/levels ] && [ ! -e /tmp/lx06-music-duck/stock-levels ] || return 0
    for name in pcm-stock-focus pcm-stock-effects; do
        # A stale stock animation must not starve the catalog. The actual
        # wake/assistant gain lease still defers background network work.
        [ "${1:-0}" != 1 ] || [ "$name" != pcm-stock-effects ] || continue
        { read -r stamp <"$state_dir/$name"; } 2>/dev/null || continue
        case "$stamp" in ''|0*|*[!0-9]*) continue;; esac
        [ "${#stamp}" -le 10 ] || continue
        [ -n "$now" ] || now=$(uptime_seconds) || return 1
        age=$((now - stamp))
        case "$name" in pcm-stock-focus) limit=120;; *) limit=3;; esac
        [ "$age" -lt 0 ] || [ "$age" -ge "$limit" ] || return 0
    done
    return 1
}

public_music_switch_waits() {
    local slot
    if { read -r slot <"$state_dir/public-slot"; } 2>/dev/null && [ -d "$state_dir/public-$slot.pcm" ]; then return 1; fi
    public_dialog_busy
}

public_prepare_player() {
    public_snapshot || return 1
    public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 1
    [ "${public_automatic:-0}" != 1 ] || ! public_dialog_busy || return 1
    case "$play_status" in
        0|3)
            if [ -z "${refill_receipt:-}" ] && [ -n "${deferred_receipt:-}" ] && [ "${budget_release:-0}" = 0 ]; then
                music_trace replacement-stopped
            fi;;
        1|2)
            # The OEM player may apply a stop even when its reply times out.
            stop_player >/dev/null 2>&1 || :
            stopped_status || return 1
            [ -n "${refill_receipt:-}" ] || music_trace replacement-stopped;;
        *) return 1;;
    esac
}

# If both complete files cannot fit within the download budget, free the
# verified old file and try once more. Wrong tracks and TTS are never stopped.
public_make_room_for_pick() {
    local old_slot
    if [ -n "${refill_receipt:-}" ]; then
        [ -n "${refill_skip:-}" ] && public_refill_can_commit || return 1
    else
        [ -n "${deferred_receipt:-}" ] && public_wait_idle_guard &&
            public_read_receipt && [ "$public_receipt" = "$deferred_receipt" ] || return 1
    fi
    read -r old_slot <"$state_dir/public-slot" || return 1
    case "$old_slot" in a|b) ;; *) return 1;; esac
    public_prepare_player || return 1
    public_player_holds_slot "$old_slot" && return 1
    public_clear_slot "$old_slot" || return 1
    music_trace replacement-budget-release
    public_snapshot && [ "$(public_player_key)" = idle ] && public_guard_replacement
}

# Only the legacy file player needs early release for its download budget.
# A live PCM stream keeps playing until public_start_pcm has a ready candidate.
public_stop_owned_for_new_pick() {
    local old_slot
    [ -n "$deferred_receipt" ] && public_request_current "$public_request" &&
        public_read_receipt && [ "$public_receipt" = "$deferred_receipt" ] &&
        { read -r old_slot <"$state_dir/public-slot"; } 2>/dev/null || return 1
    case "$old_slot" in a|b) ;; *) return 1;; esac
    [ ! -d "$state_dir/public-$old_slot.pcm" ] || return 1
    public_snapshot || return 1
    case "$play_status:$play_type:$play_id" in 1:3:|2:3:) ;; *) return 1;; esac
    public_player_holds_slot "$old_slot" && public_guard_replacement && public_prepare_player || return 1
    public_player_holds_slot "$old_slot" && return 1
    public_clear_slot "$old_slot" && rm -f "$state_dir/skip" "$state_dir/ended" || return 1
    music_trace replacement-early-release
    public_snapshot && [ "$(public_player_key)" = idle ] && public_guard_replacement
}

public_replacement_needs_room() {
    local limit
    [ -n "${refill_skip:-}${deferred_receipt:-}" ] || return 1
    case "$1" in ''|0*|*[!0-9]*) return 1;; esac
    [ "${#1}" -le 6 ] || return 1
    if ! limit=$(public_download_limit); then return 0; fi
    # Use a conservative size estimate for the accepted AAC renditions.
    # If even 64 kbit/s would exceed the budget, avoid failing a full transfer.
    [ "$limit" -lt "$(($1 * 8))" ]
}

public_admit_deferred() {
    [ "${deferred_guard:-0}" = 1 ] || return 0
    if ! public_wait_idle_guard; then
        music_trace guard-refused
        return 1
    fi
    deferred_guard=0
    music_trace guard-ready
}

public_publish_pending() {
    read -r public_submission </proc/sys/kernel/random/uuid || return 1
    [ -n "$public_submission" ] &&
        printf '%s\n' "$public_submission" >"$state_dir/pending-id" &&
        printf '%s\n' "$(( $(uptime_seconds) + 30 ))" >"$state_dir/pending-until" &&
        printf '%s\n' "$1" >"$state_dir/pending-slot"
}

# Compare with the wake that handed off this request before touching stock audio.
public_official_wake_current() {
    local current
    [ -n "$official_play_wake" ] &&
        { IFS= read -r current </tmp/lx06-native-wake; } 2>/dev/null &&
        [ "$current" = "$official_play_wake" ]
}

public_start_pcm() {
    local row="$1" slot="$2" id="$3" duration="$4" binary="$5" hint_cid="${6:-}" directory old_slot result=0 admissible=0
    directory=$(mktemp -d "$state_dir/pcm.XXXXXXXX") || return 1
    flock -u 9
    music_trace pcm-prepare-start
    local refresh_target=
    if [ "${refresh_artist:-0}" = 1 ]; then refresh_target="$directory/replacement"; fi
    public_pcm_prepare_job "$id" "$duration" "$directory" "$binary" "$hint_cid" || result=$?
    [ "$result" != 0 ] || music_trace pcm-prepare-ready
    if ! public_lock_refill; then public_pcm_remove_path "$directory" || :; return 5; fi
    if [ -n "${refill_receipt:-}" ]; then
        public_refill_can_commit && admissible=1
    elif public_request_current "$public_request" && [ ! -e "$state_dir/pending-slot" ]; then
        admissible=1
    fi
    if [ "$admissible" != 1 ] || [ "$result" != 0 ]; then
        if [ "$admissible:$result" = 1:14 ] && [ -n "$refresh_target" ]; then
            IFS= read -r refreshed_row <"$refresh_target" || result=1
            rm -f "$refresh_target"
        fi
        if [ "$admissible:$result" = 1:1 ] && [ -s "$directory/status" ]; then
            local stage= code=
            read -r stage _ _ _ code <"$directory/status" || :
            case "$stage" in error|loading|ready) music_log "音频预检失败 阶段=$stage 状态码=$code";; esac
        fi
        public_pcm_remove_path "$directory" || :
        [ "$admissible" = 1 ] || return 5
        return "$result"
    fi
    if [ ! -s "$directory/audible" ] || ! public_pcm_reader_path "$directory" || [ "$pcm_phase" != ready ]; then
        public_pcm_remove_path "$directory" || :
        return 1
    fi
    old_slot=
    { read -r old_slot <"$state_dir/public-slot"; } 2>/dev/null || :
    case "$old_slot" in a|b|'') ;; *) public_pcm_remove_path "$directory" || :; return 4;; esac
    if [ -n "$old_slot" ] && [ -d "$state_dir/public-$old_slot.pcm" ]; then
        # Never send a stop to the native player while it may be speaking.
        public_clear_slot "$old_slot" || { public_pcm_remove_path "$directory" || :; return 4; }
    elif [ "$music_entry" != official ] || [ -n "${refill_receipt:-}" ]; then
        if ! public_snapshot; then
            public_pcm_remove_path "$directory" || :
            return 4
        fi
        if [ "$play_type" = 3 ] && [ "$play_status" = 1 ] &&
           { ! public_guard_replacement || ! public_prepare_player; }; then
            public_pcm_remove_path "$directory" || :
            return 4
        fi
    fi
    # Non-official requests retain the existing native-player handoff.
    if [ "$music_entry" != official ] && [ -z "${refill_receipt:-}" ]; then
        if _mp_info=$(status) && player_fields "$_mp_info"; then
            case "$play_status" in
                1|2)
                    stop_player >/dev/null 2>&1 || :
                    stopped_status >/dev/null 2>&1 || :
                    ;;
            esac
        fi
    fi
    if ! public_clear_slot "$slot" || ! mv "$directory" "$state_dir/public-$slot.pcm"; then
        public_pcm_remove_path "$directory" || :
        return 4
    fi
    if ! public_publish_pending "$slot"; then
        public_clear_pending || :
        public_clear_slot "$slot" || :
        return 4
    fi
    if [ -n "${refill_skip:-}" ] && [ "${skip_action:-}" != replay ]; then public_announce_skip "$row"; fi
    if { [ "$music_entry" = official ] && [ -z "${refill_receipt:-}" ] &&
         ! public_official_wake_current; } || ! : >"$state_dir/public-$slot.pcm/activate"; then
        public_clear_pending || :
        public_clear_slot "$slot" || :
        return 4
    fi
    music_trace submitted
    [ -z "${refill_receipt:-}" ] || return 2
    flock -u 9
    public_wait_late "$slot" "$row" "$public_submission" 5 && return 0
    public_lock_refill || return 5
    public_pending_matches "$slot" "$public_submission" || return 5
    return 2
}

public_start() {
    local row="$1" slot="$2" reuse="${3:-}" url duration source digest file playback_url request download id attempt binary hint_cid=
    local budget_release="${deferred_released:-0}"
    [ ! -f "$state_dir/pending-slot" ] || return 2
    IFS="$tab" read -r url duration source _ _ _ digest <<EOF
$row
EOF
    case "$source:$url" in
        哔哩哔哩:bilibili:*|抖音:douyin-aac:*) ;;
        *) return 1;;
    esac
    case "$digest" in ''|*[!0-9]*) ;; *) hint_cid=$digest;; esac
    if [ "$source" = 哔哩哔哩 ] && binary=$(public_pcm_binary); then
        public_start_pcm "$row" "$slot" "${url#bilibili:}" "$duration" "$binary" "$hint_cid"
        return "$?"
    fi
    if [ "$source" = 抖音 ] && [ "${url#douyin-aac:}" != "$url" ] && binary=$(public_pcm_binary); then
        public_start_pcm "$row" "$slot" "$url" "$duration" "$binary" ""
        return "$?"
    fi
    [ "$source" = 哔哩哔哩 ] || return 1
    [ "${public_live_lane:-0}" != 1 ] || return 1
    file="$state_dir/public-$slot.m4a"
    playback_url="file://$file"
    if [ "$reuse" = repeat ]; then
        [ -s "$file" ] && [ ! -L "$file" ] && [ -O "$file" ] || return 1
    fi
    if [ -z "$reuse" ]; then
        public_clear_prepared || return 1
        if [ "$budget_release" = 0 ] && public_replacement_needs_room "$duration"; then
            public_make_room_for_pick || return 3
            deferred_guard=0
            budget_release=1
        fi
        for attempt in 1 2; do
            public_stage=$(mktemp "$state_dir/refill.XXXXXXXX") || return 1
            flock -u 9
            download=0
            ( public_network public_download_stage "${url#bilibili:}" "$duration" "$public_stage" ) || download=$?
            if ! public_lock_refill; then public_drop_stage; return 5; fi
            if [ -n "${refill_receipt:-}" ]; then
                public_refill_can_commit || { public_drop_stage; return 5; }
            elif ! public_request_current "$public_request" || [ -e "$state_dir/pending-slot" ]; then
                public_drop_stage; return 5
            fi
            [ "$download" != 0 ] || break
            public_drop_stage
            [ "$download" = 3 ] && [ "$attempt" = 1 ] && [ "$budget_release" = 0 ] &&
                public_make_room_for_pick ||
                return "$download"
            deferred_guard=0
            budget_release=1
        done
        if [ -z "${refill_receipt:-}" ] && [ -n "${deferred_receipt:-}" ]; then
            music_trace replacement-ready
        fi
        public_admit_deferred || { public_drop_stage; return 4; }
        public_clear_slot "$slot" && mv -f "$public_stage" "$file" || { public_drop_stage; return 1; }
        public_stage=
    fi
    . /usr/share/libubox/jshn.sh
    json_init
    json_add_string url "$playback_url"
    json_add_int type 3
    json_add_string media common
    json_add_string src lx06
    request=$(json_dump)
    # A URL submission can wait behind an active stock playlist. Release the
    # old player before opening the next URL.
    public_prepare_player || { music_trace prepare-refused; return 4; }
    # A late ubus reply does not cancel the submitted URL. Keep the file
    # until the stock player either shows this stream or exhausts the check.
    public_publish_pending "$slot" || return 4
    music_trace submitted
    ubus -t 3 call mediaplayer player_play_url "$request" >/dev/null || :
    # The pending ID fences confirmation while control is unlocked.
    [ -z "${refill_receipt:-}" ] || return 2
    flock -u 9
    public_wait_late "$slot" "$row" "$public_submission" 6 && return 0
    public_lock_refill || return 5
    { read -r id <"$state_dir/pending-id"; } 2>/dev/null && [ "$id" = "$public_submission" ] || return 5
    # The caller arranges bounded late confirmation while retaining both files.
    return 2
}

refill_running() {
    services=$(ubus -t 1 call service list '{"name":"lx06-online-music"}') || return 1
    [ "$(get "$services" '@["lx06-online-music"].instances.refill.running')" = true ]
}

note_batch() {
    # A single bounded receipt in RAM, with no track IDs or song titles.
    count=$(printf '%s\n' "$2" | wc -l)
    printf '%s %s\n' "$1" "$count" >"$state_dir/last-batch"
}

start_music_worker() {
    local argument request attempt poll
    . /usr/share/libubox/jshn.sh
    case "$installed_script" in /data/lx06/apps/*.sh) ;; *) return 1;; esac
    json_init
    json_add_string name "$service_name"
    json_add_object instances
    json_add_object refill
    json_add_array command
    for argument in /bin/sh "$installed_script" "$@"; do json_add_string '' "$argument"; done
    json_close_array
    json_close_object
    json_close_object
    request=$(json_dump) || return 1
    music_trace worker-request
    for attempt in 1 2; do
        # procd may accept the service even if ubus loses its reply.
        ubus -t 1 call service set "$request" >/dev/null 2>&1 || :
        for poll in 1 2 3 4 5 6 7 8 9 10 11 12; do
            if refill_running; then music_trace worker-running; return 0; fi
            sleep 0.2
        done
    done
    music_trace worker-launch-timeout
    return 1
}

music_remember_played() {
    { printf '%s\n' "$1"; head -n 11 "$state_dir/recent-music" 2>/dev/null || :; } >"$state_dir/recent-music.new" &&
        mv -f "$state_dir/recent-music.new" "$state_dir/recent-music"
}

# Retain the seven-column ID cache. A preference belongs to a credited
# recording, not the provider URL. The last request id makes retries idempotent.
music_note_skip() (
    local row="$1" ticket="$2" file="$bili_track_cache_dir/music-skips-v1.tsv" tmp
    [ -n "$ticket" ] && [ "$(cat "$state_dir/owner")" = music ] || return 1
    umask 077
    [ -d "$bili_track_cache_dir" ] && [ ! -L "$bili_track_cache_dir" ] || return 1
    exec 6>"$bili_track_cache_dir/.cache.lock" || return 1
    flock -x 6 || return 1
    [ ! -L "$file" ] || return 1
    [ -f "$file" ] || : >"$file" || return 1
    tmp=$(mktemp "$bili_track_cache_dir/.skips.XXXXXX") || return 1
    trap 'rm -f "$tmp"' EXIT
    ROW="$row" TICKET="$ticket" awk -F '\t' '
        function norm(s){gsub(/[[:space:]]|《|》|「|」/,"",s);return tolower(s)}
        BEGIN {
            split(ENVIRON["ROW"],r,"\t")
            if(r[6]!="full" || r[4]=="") {bad=1;exit 1}
            key=norm(r[5]) "\t" norm(r[4])
        }
        NF==4 && $3~/^[0-9]+$/ {
            if(($1 "\t" $2)==key) {
                if ($4==ENVIRON["TICKET"]) {bad=3; exit 3}
                count=$3;next
            }
            n++;rows[n%4095]=$0
        }
        END {
            if(bad) exit bad
            # Keep the newest preferences below the device file-size limit.
            for(i=n;i>0 && i>n-4095;i--){
                bytes+=length(rows[i%4095])+1
                if(bytes>180000)break
            }
            for(i=i+1;i<=n;i++)print rows[i%4095]
            print key "\t" (count+1) "\t" ENVIRON["TICKET"]
        }' "$file" >"$tmp" || { [ "$?" = 3 ] && return 0; return 1; }
    [ -s "$tmp" ] && mv -f "$tmp" "$file"
)

# Weighted sampling without replacement. Exclude current and recent titles
# across providers. In a small library relax the recent window oldest first.
music_local_choices() (
    local row="$1" mode seed b=0 d=0
    local input="$bili_track_cache" category="$2" source="$3"
    if [ "$source" = online ]; then input=-; else [ -s "$input" ] || return 1; fi
    mode=$(music_source_priority_mode)
    if [ "$mode" != douyin_only ] && bili_account_ready && ! bili_in_cooldown; then b=1; fi
    if [ "$mode" != bili_only ] && douyin_account_ready && ! douyin_in_cooldown; then d=1; fi
    seed=$(music_random_seed) || return 1
    ARTIST_ONLY="${artist_only:-}" CATEGORY="$category" SOURCE="$source" CURRENT="$row" MODE="$mode" B="$b" D="$d" SEED="$seed" HISTORY="$state_dir/recent-music" \
    SKIPS="$bili_track_cache_dir/music-skips-v1.tsv" awk -F '\t' '
        function norm(s){gsub(/[[:space:]]|《|》|「|」/,"",s);return tolower(s)}
        BEGIN {
            srand(1+ENVIRON["SEED"])
            split(ENVIRON["CURRENT"],c,"\t")
            current=norm(c[4])
            while((getline line < ENVIRON["SKIPS"])>0) {
                split(line,t,"\t"); dislikes[t[1] "\t" t[2]]=t[3]+0
            }
            close(ENVIRON["SKIPS"])
            while((getline line < ENVIRON["HISTORY"])>0) {
                split(line,t,"\t"); name=norm(t[4])
                played[t[1]]=1
                if(!(name in recent)) recent[name]=++age
            }
            close(ENVIRON["HISTORY"])
        }
        ENVIRON["SOURCE"]=="online" {
            if(NF<6 || $6!="full")next
            url=$1;dur=$2;label=$4;credit=$5;cid=$7
            if(url~/^douyin-aac:[0-9]+$/){provider="douyin-aac";sub(/^douyin-aac:/,"",url)}
            else if(url~/^bilibili:BV[A-Za-z0-9]+$/){provider="bili";sub(/^bilibili:/,"",url);if(cid~/^[0-9]+$/ && cid>0)url=url ":" cid}
            else next
            NF=7;$1=credit;$2=label;$3="cat:" ENVIRON["CATEGORY"];$4=provider;$5=url;$6=dur;$7=1
        }
        NF==7 && ($3=="studio" || $3~/^cat:/) && $6~/^[0-9]+$/ && $6>=45000 && $6<=7200000 {
            if(ENVIRON["CATEGORY"]!="" && $3!=("cat:" ENVIRON["CATEGORY"]))next
            if($2~/讲故事|儿童故事|睡前故事|童话故事|故事会|绘本|有声书|寓言故事|动画片|小猪佩奇|凯叔讲|米小圈|第([0-9]|零|一|二|三|四|五|六|七|八|九|十|百)+(集|期|话)/) next
            if(ENVIRON["ARTIST_ONLY"]!="" && norm($1)!=norm(ENVIRON["ARTIST_ONLY"])) next
            title=norm($2)
            if(title=="" || title==current) next
            cid=""
            if($4=="bili" && ENVIRON["B"]+0 && $5~/^BV[A-Za-z0-9]+(:[0-9]+)?$/) {
                split($5,parts,":"); if(length(parts[1])!=12) next
                url="bilibili:" parts[1];cid=parts[2];src="哔哩哔哩"
            } else if($4=="douyin-aac" && ENVIRON["D"]+0 && $5~/^[0-9]+$/) {
                url="douyin-aac:" $5;src="抖音"
            } else next
            if(url==c[1] || seen[url]++) next
            if(ENVIRON["CATEGORY"]!="" && ENVIRON["SOURCE"]!="all") {
                heard=(url in played || title in recent)
                if((ENVIRON["SOURCE"]=="recent")!=heard)next
            }
            k=norm($1==""?"-":$1) "\t" title
            pref=($4=="bili" ? ENVIRON["MODE"]=="bili_first" : ENVIRON["MODE"]=="douyin_first")
            if(k in ids) {if(!pref)next; i=ids[k]} else i=ids[k]=++n
            row[i]=url "\t" $6 "\t" src "\t" $2 "\t" ($1==""?"-":$1) "\tfull\t" cid
            names[i]=title
            weight[i]=1/((1+dislikes[k])*(1+dislikes[k]))
        }
        END {
            for(round=1;round<=3;round++) {
                sum=0; pick=0
                for(i=1;i<=n;i++) {
                    name=names[i]
                    if(used[name])continue
                    if(name in recent && recent[name]<=int((n+1)/2))continue
                    w=weight[i]
                    if(name in recent)w*=0.08*recent[name]/age
                    sum+=w
                    if(rand()*sum<w) pick=i
                }
                if(!pick) {
                    for(i=1;i<=n;i++) if(!used[names[i]] && (!pick || recent[names[i]]>recent[names[pick]])) pick=i
                }
                if(!pick)break
                print row[pick];used[names[pick]]=1
            }
        }' "$input"
)

public_initial_queue() {
    case "${scope:-}" in theme|artist|random|chart|album)
        media_pool_store "${public_submission:-}" "${2:-}" || :;;
    esac
    printf '%s\n' "$1"
    if [ "${scope:-}" = video ] && [ -n "${2:-}" ]; then printf '%s\n' "$2"; fi
}

# Keep the last 32 starts in a ring for previous/replay. Only replace the
# next ring slot after the player accepts an item from the local catalog.
public_next_index() {
    if [ "$1" = single ]; then printf '%s\n' "$2"; return; fi
    [ "$3" -gt 1 ] || return 1
    printf '%s\n' "$(($2 % $3 + 1))"
}

# Preserve ordering within each class. Move only expired Douyin URLs to
# the end. Bilibili ID resolution does not consume a catalog search.
music_ready_first() {
    local item id later=
    while IFS= read -r item; do
        [ -n "$item" ] || continue
        id=${item%%"$tab"*}
        case "$id" in
            douyin-aac:*)
                if ! check_local_url=1 douyin_lookup_aac_url "${id#douyin-aac:}" >/dev/null 2>&1; then
                    later=${later:+$later$newline}$item
                    continue
                fi;;
        esac
        printf '%s\n' "$item"
    done
    [ -z "$later" ] || printf '%s\n' "$later"
}

music_pool_next() {
    local rows result
    rows=$(media_pool | music_local_choices "$current" "${3:-}" online) || rows=
    [ -n "$rows" ] || return 1
    music_log "歌单命中 范围=${3:-$scope} 优先使用已有音源"
    if music_try_next "$1" "$2" "$rows"; then result=0; else result=$?; fi
    case "$result" in 0|2) theme_online=1;; esac
    return "$result"
}

music_local_next() {
    local rows artist_only= result
    case "$scope" in
        album)
            rows=$(media_pool | awk -F '\t' 'NR==FNR {used[$1]=1; next} !used[$1]++ && $6=="full" {print}' "$state_dir/public-queue" -)
            music_try_next "$1" "$2" "$rows"; return $?;;
        artist|song) artist_only="${artist:-}";;
    esac
    if music_pool_next "$1" "$2"; then return 0; else result=$?; fi
    [ "$result" = 1 ] || return "$result"
    rows=$(music_local_choices "$current") || rows=
    if [ -z "$rows" ] && [ "$scope" = song ]; then
        artist_only=
        rows=$(music_local_choices "$current") || rows=
    fi
    music_try_next "$1" "$2" "$rows"
}

music_theme_next() {
    local rows platform providers mode seed buckets query rc result feed
    local public_background=1 public_catalog_job=1 public_request=
    if music_pool_next "$1" "$2" "$selection"; then return 0; else result=$?; fi
    [ "$result" = 1 ] || return "$result"
    rows=$(music_local_choices "$current" "$selection" fresh) || rows=
    if [ -n "$rows" ]; then
        if music_try_next "$1" "$2" "$rows"; then return 0; else result=$?; fi
        [ "$result" = 1 ] || return "$result"
    fi
    mode=$(music_source_priority_mode)
    case "$mode" in
        douyin_only) providers=douyin;;
        bili_only) providers=bili;;
        douyin_first) providers="douyin bili";;
        *) providers="bili douyin";;
    esac
    buckets=$(music_category_bucket_count "$selection")
    seed=$(music_random_seed) || seed=0
    for platform in $providers; do
        case "$platform" in
            douyin) douyin_account_ready && ! douyin_in_cooldown || continue;;
            bili) bili_account_ready && ! bili_in_cooldown || continue;;
        esac
        # One category request per eligible source, outside the player lock.
        query=$(music_category_query "$selection" "$((seed % buckets))" "$platform")
        flock -u 9
        rc=0
        case "$platform" in
            douyin) feed=$(public_network douyin_search category "$query" "$selection" "-" 1) || rc=$?;;
            bili) feed=$(public_network bili_search page-theme "$query" "$selection" "" 1) || rc=$?;;
        esac
        public_lock_refill && public_playlist_owns "$playlist_gen" && public_refill_can_commit &&
            public_snapshot && public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 5
        [ "$rc" != 5 ] || return 5
        [ "$rc" = 0 ] && [ -n "$feed" ] || continue
        media_pool_store "$playlist_gen" "$feed" || :
        rows=$(printf '%s\n' "$feed" | music_local_choices "$current" "$selection" online) || rows=
        [ -n "$rows" ] || continue
        if music_try_next "$1" "$2" "$rows"; then result=0; else result=$?; fi
        case "$result" in 0|2) theme_online=1;return "$result";; 1) ;; *) return "$result";; esac
    done
    # A small local category may have only recently played tracks left.
    rows=$(music_local_choices "$current" "$selection" recent) || rows=
    if [ -n "$rows" ]; then
        if music_try_next "$1" "$2" "$rows"; then return 0; else result=$?; fi
        [ "$result" = 1 ] || return "$result"
    fi
    music_log "分类续播 分类=$selection 没有其他可播歌曲"
    return 1
}


music_try_next() {
    local slot="$1" current_index="$2" rows="$3" candidate result
    [ -n "$rows" ] || return 1
    case "$scope" in
        theme|artist|random|chart) rows=$(printf '%s\n' "$rows" | music_ready_first) || return 1;;
    esac
    next_index=$(public_next_index ordered "$current_index" 32) || return 1
    while IFS= read -r candidate; do
        [ -n "$candidate" ] || continue
        next_row=$candidate next_original_row=$candidate next_slot=$slot
        if public_start "$candidate" "$slot" ""; then return 0; else result=$?; fi
        [ "$result" = 1 ] || return "$result"
        public_clear_slot "$slot"
    done <<MUSIC_LOCAL_ROWS
$rows
MUSIC_LOCAL_ROWS
    return 1
}

music_commit_choice() {
    local idx="$1" row="$2"
    ROW="$row" awk -v i="$idx" 'NR==i {$0=ENVIRON["ROW"]} {print}
        END {if(NR+1==i)print ENVIRON["ROW"];else if(NR<i)exit 1}' \
        "$state_dir/public-queue" >"$state_dir/public-queue.new" &&
        mv -f "$state_dir/public-queue.new" "$state_dir/public-queue"
}

public_finish_started_track() {
    local first="$1" remaining="$2" slot="$3" first_clean first_cid tracks source title singer quality continuation='已安排续播。'
    IFS="$tab" read -r _ _ _ _ _ _ first_cid <<EOF
$first
EOF
    case "$first_cid" in ''|*[!0-9]*) first_cid=;; esac
    first_clean=$(bili_sanitize_queue_row "$first")
    tracks=$(public_initial_queue "$first_clean" "$remaining") || tracks=$first_clean
    [ -n "$tracks" ] || tracks=$first_clean
    stop_refill
    public_commit_slot "$slot" 1 || return 4
    [ "$scope" = video ] || music_remember_played "$first_clean" || :
    case "$scope" in
        random|chart|theme)
            { printf '%s\n' "$first_clean"; head -n 15 "$state_dir/last-mixed-pick" 2>/dev/null || :; } >"$state_dir/last-mixed-pick.new" &&
                mv -f "$state_dir/last-mixed-pick.new" "$state_dir/last-mixed-pick" || :;;
    esac
    # The request is complete; its still-live caller must not block the worker.
    rm -f "$state_dir/play-request"
    public_begin_queue "$tracks" || return 4
    [ "$scope" = video ] || [ "$from_cache" = 1 ] || bili_cache_save "$first_clean" "$first_cid" || :
    if ! start_music_worker --music-public-refill "$play_duration" "$play_position" "$public_started_at" "$public_submission" \
            "$scope" "${selection:-}" "${artist:-}" "${request_text:-}"; then
        continuation='续播暂未就绪。'
    else
        music_trace queue-published
    fi
    if [ "${LX06_MCP_SESSION:-0}" = 1 ]; then
        /bin/wakeup.sh --lx06-music-start >/dev/null 2>&1 || :
    else
        music_stock_light "$play_position" || :
    fi
    IFS="$tab" read -r _ _ source title singer quality _ <<EOF
$first_clean
EOF
    music_log "已起播 入口=$music_entry 源=$source 歌手=${singer:--} 歌名=$title 歌单曲目=$(printf '%s\n' "$tracks" | wc -l)"
    json_init
    json_add_int code 0
    json_add_int end_dialog 1
    json_add_string quality "$quality"
    if [ "$scope" = video ]; then
        json_add_string message "已播放《$title》。"
    else
        json_add_string message "已从 $source 播放《$title》的整曲。$continuation"
    fi
    json_dump
}

begin_public_playlist() {
    local refreshed_row= refresh_artist=0
    local tracks="$1" first first_clean previous slot result attempts=0 remaining next
    local attempt_limit=3
    case "${from_cache:-0}:$scope" in
        1:theme|1:artist|1:random|1:chart)
            tracks=$(printf '%s\n' "$tracks" | music_ready_first) || return 1;;
    esac
    [ "$scope" != video ] || attempt_limit=20
    previous=$(cat "$state_dir/public-slot" 2>/dev/null || :)
    case "$previous" in a) slot=b;; *) slot=a;; esac
    [ "${#tracks}" -le 8191 ] || return 1
    remaining=$tracks
    while [ -n "$remaining" ] && [ "$attempts" -lt "$attempt_limit" ]; do
        first=${remaining%%"$newline"*}
        next=${remaining#*"$newline"}
        [ "$next" != "$remaining" ] || next=
        [ "$(printf '%s\n' "$first" | cut -f6)" = full ] || { remaining=$next; continue; }
        refreshed_row= refresh_artist=0
        [ "${artist_cache:-0}" != 1 ] || refresh_artist=1
        if public_start "$first" "$slot"; then break; else result=$?; fi
        if [ "$result" = 14 ] && [ -n "$refreshed_row" ]; then
            refresh_artist=0
            first=$refreshed_row
            music_log "旧视频地址已失效，同歌手同曲名完整版重新预检"
            if public_start "$first" "$slot"; then break; else result=$?; fi
        fi
        if [ "$result" = 2 ]; then
            # The old worker must not mistake this slot for its own next track.
            stop_refill
            first_clean=$(bili_sanitize_queue_row "$first")
            if printf '%s\n' "$scope" "${selection:-}" "${artist:-}" "${request_text:-}" "${from_cache:-0}" >"$state_dir/pending-scope" &&
               public_initial_queue "$first_clean" "$next" >"$state_dir/pending-queue"; then
                start_music_worker --music-pending-refill "$slot" "$public_submission" || :
            fi
        fi
        case "$result" in 2|5) ;; *) public_clear_slot "$slot";; esac
        case "$result" in 1|10) ;; *) return "$result";; esac
        attempts=$((attempts + 1))
        remaining=$next
    done
    [ -n "$remaining" ] && [ "$attempts" -lt "$attempt_limit" ] || return 1
    public_finish_started_track "$first" "$next" "$slot"
}

public_write_queue() {
    local rows="$1"
    [ -n "$rows" ] && [ "${#rows}" -le 40000 ] || return 1
    printf '%s\n' "$rows" >"$state_dir/public-queue.new" &&
        mv -f "$state_dir/public-queue.new" "$state_dir/public-queue"
}

public_begin_queue() {
    public_clear_prepared
    rm -f "$state_dir/skip" "$state_dir/visited" "$state_dir/playlist-id" "$state_dir/history" "$state_dir/build-online-round"
    public_queue_owner >"$state_dir/owner" || return 1
    case "${scope:-}" in
        theme|random|chart)
            printf 'shuffle shuffle\n' >"$state_dir/mode.new" && mv -f "$state_dir/mode.new" "$state_dir/mode" || :;;
        video|album)
            printf 'ordered ordered\n' >"$state_dir/mode.new" && mv -f "$state_dir/mode.new" "$state_dir/mode" || :;;
    esac
    public_write_queue "$1" &&
        printf '%s\n' "$public_submission" >"$state_dir/playlist-id" || return 1
    note_batch public "$1"
}

public_playlist_owns() {
    local generation
    [ "$(cat "$state_dir/owner" 2>/dev/null)" = "$(public_queue_owner)" ] &&
        { read -r generation <"$state_dir/playlist-id"; } 2>/dev/null && [ "$generation" = "$1" ]
}

public_search_pick() {
    local attempt result rows
    music_trace catalog-start
    for attempt in 1 2; do
        result=0
        local sp_mode
        sp_mode=$(music_source_priority_mode)
        case "$sp_mode" in
            douyin_only)
                rows=$(public_network douyin_catalog) || result=$?
                if douyin_auth_expired; then return 7; fi;;
            douyin_first)
                if douyin_account_ready && ! douyin_in_cooldown; then
                    rows=$(public_network douyin_catalog) || result=$?
                fi
                if douyin_auth_expired; then return 7; fi
                if [ -z "$rows" ] && bili_account_ready; then
                    result=0
                    case "$scope" in
                        random|chart|theme) rows=$(public_network bili_mixed_catalog) || result=$?;;
                        *) rows=$(public_network bili_catalog) || result=$?;;
                    esac
                fi;;
            bili_only)
                case "$scope" in
                    random|chart|theme) rows=$(public_network bili_mixed_catalog) || result=$?;;
                    *) rows=$(public_network bili_catalog) || result=$?;;
                esac
                if bili_auth_expired; then return 7; fi;;
            *)
                if bili_account_ready; then
                    case "$scope" in
                        random|chart|theme) rows=$(public_network bili_mixed_catalog) || result=$?;;
                        *) rows=$(public_network bili_catalog) || result=$?;;
                    esac
                fi
                if bili_auth_expired; then return 7; fi
                if [ -z "$rows" ] && douyin_account_ready; then
                    result=0
                    rows=$(public_network douyin_catalog) || result=$?
                fi;;
        esac
        if [ "$result" = 0 ] && [ -n "$rows" ]; then
            music_trace catalog-found
            printf '%s\n' "$rows"
            return 0
        fi
        [ "$result" = 2 ] &&
            public_request_current "$public_request" && [ "$attempt" = 1 ] || break
        music_trace catalog-search-retry
        sleep 0.6
    done
    return "$result"
}

bili_note_audio_rate() (
    local bv="$1" duration="$2" rate="$3" tmp file="$state_dir/bili-rates.tsv" now
    bili_id "$bv" || return 0
    case "$rate" in ''|0|*[!0-9]*|????????*) return 0;; esac
    case "$duration" in ''|0|*[!0-9]*|????????*) return 0;; esac
    [ "$rate" -ge 8000 ] && [ "$rate" -le 1536000 ] || return 0
    now=$(uptime_seconds) || return 0
    music_log "哔哩哔哩 首选音轨=$rate bps"
    umask 077
    tmp=$(mktemp "$state_dir/rate.XXXXXXXX") || return 0
    trap 'rm -f "$tmp"' EXIT
    if [ -f "$file" ] && [ ! -L "$file" ]; then
        awk -v key="$bv" -v now="$now" 'NF==4 && $1!=key && $4>now' "$file" | tail -n 127 >"$tmp" || return 0
    fi
    printf '%s\t%s\t%s\t%s\n' "$bv" "$duration" "$rate" "$((now + 3600))" >>"$tmp" &&
        mv -f "$tmp" "$file"
)

public_rank_song_rows() (
    local rows="$1" file="$state_dir/bili-rates.tsv" now
    case "$rows" in bilibili:*"$newline"*) ;; *) printf '%s\n' "$rows"; return;; esac
    if [ ! -s "$file" ] || [ -L "$file" ] || ! now=$(uptime_seconds); then
        printf '%s\n' "$rows"; return
    fi
    # A verified high-rate track takes precedence over unknowns. For other
    # candidates keep the search engine's order unless both rates are known.
    printf '%s\n' "$rows" | awk -F '\t' -v now="$now" '
        FILENAME != "-" { if (NF==4 && $4>now) rates["bilibili:" $1 SUBSEP $2]=$3; next }
        {
            lines[++n]=$0
            key=$1 SUBSEP $2
            if ($6=="full" && key in rates) {
                slot[++count]=n; rate[count]=rates[key]+0; row[count]=$0
                if (rate[count]>=120000) rates_count++
            }
        }
        END {
            for (i=1;i<=count;i++) {
                best=0
                for(j=1;j<=count;j++)
                    if(rate[j]>0 && (!best || rate[j]>rate[best])) best=j
                if(best) {lines[slot[i]]=row[best];rate[best]=0}
            }
            if(count && rates_count>0) {
                # Emit high-rate full tracks first, including when the first row is unknown.
                for(i=1;i<=rates_count;i++) { print lines[slot[i]]; used[slot[i]]=1 }
            }
            for(i=1;i<=n;i++)if(!used[i])print lines[i]
        }' "$file" -
)

public_untried_rows() {
    { printf '%s\n' "$1" | head -n 5; shift; printf '%s\n' "$@"; } |
        awk -F '\t' -v tried="$(printf '%s\n' "$1" | head -n 5 | wc -l)" \
            'NR <= tried { seen[$1] = 1; next } NF && !seen[$1]++ { print; if (++count == 3) exit }'
}

public_defer_pcm_pick() {
    local now request argument
    case "$installed_script" in /data/lx06/apps/*.sh) ;; *) return 1;; esac
    public_request_current "$public_request" && now=$(uptime_seconds) || return 1
    [ "${#1}" -le 8191 ] || return 1
    printf '%s\n' "$public_request" "$((now + 18))" "$scope" "$selection" "${artist:-}" "$request_text" "$1" >"$state_dir/memory-retry.new" &&
        mv -f "$state_dir/memory-retry.new" "$state_dir/memory-retry" || return 1
    . /usr/share/libubox/jshn.sh
    json_init
    json_add_string name lx06-bili-memory-retry
    json_add_object instances
    json_add_object play
    json_add_array command
    for argument in /bin/sh "$installed_script" --music-memory-retry "$public_request"; do
        json_add_string '' "$argument"
    done
    json_close_array
    json_close_object
    json_close_object
    request=$(json_dump) || return 1
    if ! ubus -t 1 call service set "$request" >/dev/null 2>&1; then
        rm -f "$state_dir/memory-retry"
        return 1
    fi
    music_trace pcm-memory-deferred
    printf '%s\n' '{"code":0,"state":"preparing","message":"正在准备这首歌曲。"}'
}

public_begin_pick() {
    local ordered
    case "$scope:$1" in
        artist:*|theme:*|chart:*|random:*)
            ordered=$(printf '%s\n' "$1" | music_local_choices "" "$selection" online | head -n 1)
            if [ -n "$ordered" ]; then
                set -- "$ordered$newline$(printf '%s\n' "$1" | awk -F '\t' -v id="${ordered%%"$tab"*}" '$1!=id')"
            fi;;
    esac
    begin_public_playlist "$1"
}

public_resume_pcm_pick() {
    local ticket="$1" saved until current rows now deferred_guard=1 deferred_receipt=
    public_lock_refill || return 1
    [ -r "$state_dir/memory-retry" ] || return 1
    {
        IFS= read -r saved && IFS= read -r until && IFS= read -r scope &&
            IFS= read -r selection && IFS= read -r artist && IFS= read -r request_text &&
            rows=$(head -c 8192)
    } <"$state_dir/memory-retry" || return 1
    [ "$ticket" = "$saved" ] || return 1
    rm -f "$state_dir/memory-retry"
    { read -r current _ <"$state_dir/play-request"; } 2>/dev/null && [ "$current" = "$ticket" ] || return 0
    case "$until" in ''|*[!0-9]*) return 1;; esac
    now=$(uptime_seconds) && [ "$now" -lt "$until" ] && [ "${#rows}" -le 8191 ] && [ -n "$rows" ] || return 1
    public_request=$ticket
    public_request_save "$until" || return 1
    flock -u 9
    while public_request_current "$public_request"; do
        if public_pcm_memory_available; then
            public_lock_refill && public_request_current "$public_request" || return 0
            [ ! -f "$state_dir/pending-slot" ] || return 0
            public_read_receipt && deferred_receipt=$public_receipt
            music_trace pcm-memory-resumed
            public_begin_pick "$rows"
            return "$?"
        fi
        sleep .25
    done
    music_trace pcm-memory-expired
}

public_prepare_play_context() {
    public_wait_pending 6 || return 4
    public_request_current "$public_request" || return 5
    if public_read_receipt; then deferred_receipt=$public_receipt; fi
    if public_stop_owned_for_new_pick; then
        deferred_released=1
        deferred_guard=0
    fi
    if [ "$deferred_guard" = 1 ] && [ -z "$deferred_receipt" ] &&
       public_snapshot && public_guard_replacement; then
        deferred_guard=0
    fi
    if [ "$deferred_guard" = 1 ]; then music_trace guard-wait; else music_trace guard-ready; fi
    rm -f "$state_dir/skip"
    return 0
}

# Sequential single-shot priority search (anti-risk-control):
#   - Strictly AT MOST 1 HTTP search per platform (Douyin & Bilibili use the exact same unified keyword ending in 完整版).
#   - Numeral variants, multi-'的' / ambiguous 'X的Y' phrases, and ASR aliases are merged into ONE query
#     and parsed in-memory across all alternates on the SAME Page-1 JSON (0 extra HTTP!).
#   - Remaining Page-1 rows are passed directly to public_finish_started_track to build the deduplicated Page-1 playlist.
public_parallel_variant_play() {
    local target_title="$1" variants variant previous slot seen_ids=' '
    local attempts=0 attempt_limit=3 result rows= rc=0
    local speech_alt= src_mode primary_plat= secondary_plat= plat
    local tried_bili='|' tried_dy='|' search_count=0
    local de_conf="${music_de_confident:-}" full_phrase= q_main= q_num_terms= dy_alt_titles= bili_alt_titles= de_tokens=
    variants=$(music_numeral_variants_clean "$target_title")
    [ -n "$variants" ] || variants=$target_title
    # Combine natural numeral variants with spaces into ONE single HTTP query
    # and register alternates for 1-HTTP in-memory multi-title parsing on BOTH platforms!
    while IFS= read -r variant; do
        [ -n "$variant" ] || continue
        if [ "$variant" != "$target_title" ]; then
            if [ "$scope" = song ]; then
                bili_alt_titles="${bili_alt_titles:+$bili_alt_titles$newline}song|${variant}|${artist:-}"
                dy_alt_titles="${dy_alt_titles:+$dy_alt_titles$newline}song|${variant}|${artist:--}"
            else
                bili_alt_titles="${bili_alt_titles:+$bili_alt_titles$newline}search|${variant}|"
                dy_alt_titles="${dy_alt_titles:+$dy_alt_titles$newline}search|${variant}|-"
            fi
        fi
    done <<EOF
$variants
EOF
    q_num_terms=$(music_title_terms "$variants")
    [ -n "$q_num_terms" ] || q_num_terms=$target_title
    if [ "$scope" = song ]; then
        case "${artist:-}:$target_title" in
            周杰伦:风|周杰伦:風|周杰倫:风|周杰倫:風) speech_alt=枫;;
            孙燕姿:意见|孫燕姿:意見|孫燕姿:意见|孙燕姿:意見) speech_alt=遇见;;
            张学友:一路上牛你|張學友:一路上牛你) speech_alt=一路上有你;;
        esac
    fi
    if [ "$scope" = song ] && [ -n "${artist:-}" ] && [ -n "$target_title" ]; then
        full_phrase="${artist}的${target_title}"
    fi
    # Split title tokens for the query. Match both spellings on the same page.
    case "$target_title" in
        *的*)
            de_tokens=$(music_de_to_space "$target_title")
            if [ -n "$de_tokens" ]; then
                bili_alt_titles="${bili_alt_titles:+$bili_alt_titles$newline}${scope}|${de_tokens}|${artist:-}"
                dy_alt_titles="${dy_alt_titles:+$dy_alt_titles$newline}${scope}|${de_tokens}|${artist:--}"
            fi;;
    esac
    if [ "$scope" = song ]; then
        q_main="${artist} ${q_num_terms}"
        if [ -n "$full_phrase" ] && [ "$de_conf" != artist ]; then
            # Keep the uncertain whole-title interpretation as a local alternate.
            de_tokens=$(music_de_to_space "$full_phrase")
            bili_alt_titles="search|${full_phrase}|${newline}search|${de_tokens}|${bili_alt_titles:+$newline$bili_alt_titles}"
            dy_alt_titles="search|${full_phrase}|-${newline}search|${de_tokens}|-${dy_alt_titles:+$newline$dy_alt_titles}"
        fi
        if [ -n "$speech_alt" ]; then
            music_trace catalog-speech-correction
            q_main=$(music_append_unique_tokens "$q_main" "$speech_alt")
            bili_alt_titles="${bili_alt_titles:+$bili_alt_titles$newline}song|${speech_alt}|${artist:-}"
            dy_alt_titles="${dy_alt_titles:+$dy_alt_titles$newline}song|${speech_alt}|${artist:--}"
        fi
        [ -z "${music_album:-}" ] || q_main=$(music_append_unique_tokens "$q_main" "$music_album")
        q_main=$(music_with_full_suffix "$q_main")
    else
        q_main=$q_num_terms
        [ -z "${music_album:-}" ] || q_main=$(music_append_unique_tokens "$q_main" "$music_album")
        q_main=$(music_with_full_suffix "$q_main")
    fi
    previous=$(cat "$state_dir/public-slot" 2>/dev/null || :)
    case "$previous" in a) slot=b;; *) slot=a;; esac
    music_trace catalog-start
    src_mode=$(music_source_priority_mode)
    case "$src_mode" in
        bili_only)
            bili_account_ready && ! bili_in_cooldown && primary_plat=bili;;
        douyin_only)
            douyin_account_ready && ! douyin_in_cooldown && primary_plat=douyin;;
        douyin_first)
            if douyin_account_ready && ! douyin_in_cooldown; then primary_plat=douyin; fi
            if bili_account_ready && ! bili_in_cooldown; then
                if [ -z "$primary_plat" ]; then primary_plat=bili; else secondary_plat=bili; fi
            fi;;
        *)
            if bili_account_ready && ! bili_in_cooldown; then primary_plat=bili; fi
            if douyin_account_ready && ! douyin_in_cooldown; then
                if [ -z "$primary_plat" ]; then primary_plat=douyin; else secondary_plat=douyin; fi
            fi;;
    esac
    if [ -z "$primary_plat" ]; then
        if music_auth_check_prompt >/dev/null; then return 7; fi
        return 1
    fi
    music_log "[提示] 顺序搜索 策略=$src_mode 主源=$primary_plat 备源=${secondary_plat:--} 类别=$scope 歌手=${artist:--} 歌名=$target_title 的判定=${de_conf:-normal} 搜索词=[$q_main]"

    # Helper: try starting full-quality Page-1 candidates (capped at attempt_limit=3 clicks),
    # and pass ALL remaining Page-1 rows into public_finish_started_track to form the deduplicated playlist!
    _try_play_batch() {
        local batch="$1" rem="$1" row next_rem cid_url
        [ -n "$batch" ] || return 10
        music_trace catalog-found
        while [ -n "$rem" ]; do
            row=${rem%%"$newline"*}
            next_rem=${rem#*"$newline"}
            [ "$next_rem" != "$rem" ] || next_rem=
            rem=$next_rem
            [ -n "$row" ] || continue
            [ "$attempts" -lt "$attempt_limit" ] || return 10
            [ "$(printf '%s\n' "$row" | cut -f6)" = full ] || continue
            cid_url=${row%%"$tab"*}
            case "$seen_ids" in *" $cid_url "*) continue;; esac
            seen_ids="$seen_ids$cid_url "
            result=0
            if public_start "$row" "$slot"; then
                public_finish_started_track "$row" "$rem" "$slot"
                return "$?"
            else
                result=$?
            fi
            if [ "$result" = 2 ]; then
                stop_refill
                first_clean=$(bili_sanitize_queue_row "$row")
                if printf '%s\n' "$scope" "${selection:-}" "${artist:-}" "${request_text:-}" "${from_cache:-0}" >"$state_dir/pending-scope" &&
                   public_initial_queue "$first_clean" "$rem" >"$state_dir/pending-queue"; then
                    start_music_worker --music-pending-refill "$slot" "$public_submission" || :
                fi
                return 2
            fi
            case "$result" in 5) ;; *) public_clear_slot "$slot";; esac
            if [ "$result" != 1 ] && [ "$result" != 10 ]; then
                return "$result"
            fi
            attempts=$((attempts + 1))
        done
        return 10
    }

    # Helper: run ONE single deduplicated search on $1 (bili|douyin), release control.lock during I/O, then try playing.
    _run_one_search() {
        local p="$1" smode="$2" q="$3" req_t="$4" req_a="$5" alt_t="${6:-}" out= src=0 prc=10
        [ -n "$q" ] || return 10
        public_request_current "$public_request" || return 5
        local page_extra=
        if [ "$p" = bili ]; then
            ! bili_in_cooldown || return 13
            case "$tried_bili" in *"|$q|"*) return 10;; esac
            tried_bili="${tried_bili}${q}|"
            search_count=$((search_count + 1))
            flock -u 9
            out=$(public_background=1 bili_alt_search_title="$alt_t" bili_search "$smode" "$q" "$req_t" "$req_a") || src=$?
            public_lock_refill && public_request_current "$public_request" || return 5
            if [ "$src" = 12 ]; then return 7; fi
            if [ "$src" = 13 ]; then return 13; fi
        else
            ! douyin_in_cooldown || return 13
            case "$tried_dy" in *"|$q|"*) return 10;; esac
            tried_dy="${tried_dy}${q}|"
            search_count=$((search_count + 1))
            flock -u 9
            out=$(douyin_alt_titles="$dy_alt_titles" douyin_search "$smode" "$q" "$req_t" "${req_a:--}") || src=$?
            public_lock_refill && public_request_current "$public_request" || return 5
            if [ "$src" = 12 ]; then return 7; fi
            if [ "$src" = 13 ]; then return 13; fi
        fi
        if [ -z "$out" ]; then
            music_log "搜索未产生候选 平台=$p 返回码=$src"
            return 10
        fi
        if [ "$p" = bili ]; then
            local ordered
            if ordered=$(public_rank_song_rows "$out") && [ -n "$ordered" ]; then out=$ordered; fi
        fi
        if _try_play_batch "$out"; then return 0; else prc=$?; fi
        return "$prc"
    }

    # Strictly ONE HTTP search per platform (identical unified keyword on Douyin & Bilibili).
    for plat in $primary_plat $secondary_plat; do
        [ -n "$plat" ] || continue
        local pr=10
        if [ "$scope" = song ] && [ -n "$full_phrase" ] && [ "$de_conf" = ambiguous ]; then
            # Ambiguous 'X的Y' (unknown artist): try whole-phrase search parse first, song(artist,title) as 0-HTTP alt!
            local amb_bili_alts="song|${target_title}|${artist:-}${bili_alt_titles:+$newline$bili_alt_titles}"
            local amb_dy_alts="song|${target_title}|${artist:--}${dy_alt_titles:+$newline$dy_alt_titles}"
            local saved_dy_alts=$dy_alt_titles
            dy_alt_titles=$amb_dy_alts
            _run_one_search "$plat" search "$q_main" "$full_phrase" "" "$amb_bili_alts" && return 0 || pr=$?
            dy_alt_titles=$saved_dy_alts
        elif [ "$scope" = song ]; then
            _run_one_search "$plat" song "$q_main" "$target_title" "${artist:-}" "$bili_alt_titles" && return 0 || pr=$?
        else
            _run_one_search "$plat" search "$q_main" "$target_title" "" "$bili_alt_titles" && return 0 || pr=$?
        fi
        case "$pr" in 2|3|4|5) return "$pr";; 7) [ "$plat" != "$primary_plat" ] || [ -n "$secondary_plat" ] || return 7; continue;; 13) continue;; esac
    done

    music_log "搜索结束 总请求数=$search_count 尝试起播=$attempts"
    if music_auth_check_prompt >/dev/null; then return 7; fi
    if [ "$attempts" -gt 0 ]; then return 8; fi
    return 1
}

play_from_sources() {
    local page_tail= page_extra= from_cache=0 rows= cache_rows= failure=0 deferred_guard=1 deferred_receipt= deferred_released=0
    local old_req_pid= cache_title=
    public_clear_idle_scratch
    { read -r _ old_req_pid _ <"$state_dir/play-request"; } 2>/dev/null || old_req_pid=
    public_request_begin || return 4
    public_reclaim_old_tasks "$old_req_pid"
    # Only one PCM lane and one queue exist. Drop the previous generation before
    # releasing control.lock for search, even if the lookup later fails.
    local previous_owner=
    { read -r previous_owner <"$state_dir/owner"; } 2>/dev/null || :
    local auth_failed=0
    music_account_ready || auth_failed=1
    if [ "$auth_failed" = 1 ] || [ "$scope" = video ] || [ "$previous_owner" = video ] || [ "$previous_owner" = story ]; then
        public_retire_player || return 4
        public_teardown_music
        public_request_begin || return 4
    fi
    [ "$auth_failed" = 0 ] || return 7
    if [ "$scope" = video ]; then
        local platforms source
        case "$artist" in
            douyin|bili) platforms=$artist;;
            auto)
                case "$(video_priority)" in
                    douyin_only) platforms=douyin;;
                    bili_only) platforms=bili;;
                    douyin_first) platforms='douyin bili';;
                    *) platforms='bili douyin';;
                esac;;
            *) return 1;;
        esac
        for source in $platforms; do
            public_request_current "$public_request" || return 9
            failure=0; rows=
            if [ "$artist" = auto ] && ! (artist=$source; music_account_ready); then failure=7; continue; fi
            flock -u 9 || return 4
            case "$source" in
                douyin) rows=$(public_network douyin_search video "$selection" "$selection" -) || failure=$?;;
                bili) rows=$(public_network bili_search video "$selection" "$selection" '') || failure=$?;;
            esac
            public_lock_refill && public_request_current "$public_request" || return 9
            case "$failure" in 0) ;; 1|7|8|12|13) continue;; *) return "$failure";; esac
            rows=$(printf '%s\n' "$rows" | video_page_rows) && [ -n "$rows" ] || { failure=1; continue; }
            public_prepare_play_context || { failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"; }
            if public_begin_pick "$rows"; then return 0; else failure=$?; fi
            case "$failure" in 1|7|8|12|13) ;; *) return "$failure";; esac
        done
        return "$failure"
    fi
    music_trace request
    cache_title=${music_title:-${selection:-}}
    if [ "$scope" = song ] && [ -z "${music_title:-}" ]; then cache_title=${selection#*的}; fi
    case "$scope" in
        song|search|artist|album)
            local asr_norm n_scope n_art n_tit n_alb
            if asr_norm=$(bili_parser --asr-normalize "$bili_track_cache" "$scope" "${artist:--}" "${cache_title:--}" "${music_album:--}" 2>/dev/null) && [ -n "$asr_norm" ]; then
                IFS="$tab" read -r n_scope n_art n_tit n_alb <<ASR_EOF
$asr_norm
ASR_EOF
                [ "$n_art" = - ] && n_art=
                [ "$n_tit" = - ] && n_tit=
                [ "$n_alb" = - ] && n_alb=
                music_log "ASR纠偏 原=[$scope/${artist:--}/${cache_title:--}/${music_album:--}] -> 新=[$n_scope/${n_art:--}/${n_tit:--}/${n_alb:--}]"
                scope=$n_scope
                artist=$n_art
                music_album=$n_alb
                if [ "$scope" = song ] && [ -n "$artist" ] && [ -n "$n_tit" ]; then
                    music_title=$n_tit
                    cache_title=$n_tit
                    selection="${artist}的${n_tit}"
                elif [ "$scope" = album ]; then
                    [ -n "$n_alb" ] || music_album=$n_tit
                    cache_title=${music_album:-$n_tit}
                    selection="${artist:+${artist}的}${cache_title}专辑"
                elif [ "$scope" = artist ]; then
                    selection="${artist}的歌"
                    cache_title=$selection
                else
                    music_title=$n_tit
                    cache_title=$n_tit
                    selection=$n_tit
                fi
            fi;;
    esac
    music_log "[提示] 搜歌请求 入口=$music_entry 类别=$scope 歌手=${artist:--} 歌名=${cache_title:-随机播放歌曲} 专辑=${music_album:--}"
    # Step 1: Check persistent TSV ID caches (Bilibili & Douyin) according to priority.
    local cache_mode full_cache_title=
    cache_mode=$(music_source_priority_mode)
    if [ "$scope" = song ] && [ -n "${artist:-}" ] && [ -n "$cache_title" ]; then
        full_cache_title="${artist}的${cache_title}"
    fi
    case "$scope" in
        song|search)
            cache_rows=
            case "$cache_mode" in
                douyin_only)
                    cache_rows=$(douyin_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                    if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                        cache_rows=$(douyin_cache_lookup "" "$full_cache_title") || cache_rows=
                    fi;;
                douyin_first)
                    if douyin_account_ready; then
                        cache_rows=$(douyin_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                        if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                            cache_rows=$(douyin_cache_lookup "" "$full_cache_title") || cache_rows=
                        fi
                    fi
                    if [ -z "$cache_rows" ] && bili_account_ready && { ! douyin_account_ready || douyin_in_cooldown; }; then
                        cache_rows=$(bili_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                        if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                            cache_rows=$(bili_cache_lookup "" "$full_cache_title") || cache_rows=
                        fi
                    fi;;
                bili_only)
                    cache_rows=$(bili_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                    if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                        cache_rows=$(bili_cache_lookup "" "$full_cache_title") || cache_rows=
                    fi;;
                *)
                    if bili_account_ready; then
                        cache_rows=$(bili_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                        if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                            cache_rows=$(bili_cache_lookup "" "$full_cache_title") || cache_rows=
                        fi
                    elif douyin_account_ready; then
                        cache_rows=$(douyin_cache_lookup "${artist:-}" "$cache_title") || cache_rows=
                        if [ -z "$cache_rows" ] && [ -n "$full_cache_title" ]; then
                            cache_rows=$(douyin_cache_lookup "" "$full_cache_title") || cache_rows=
                        fi
                    fi;;
            esac
            if [ -n "$cache_rows" ]; then
                music_log "缓存命中 类型=音乐 阶段=候选 歌手=${artist:--} 歌名=$cache_title 候选=$(printf '%s\n' "$cache_rows" | wc -l)"
                public_prepare_play_context || {
                    failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
                }
                if from_cache=1 begin_public_playlist "$cache_rows"; then return 0; else failure=$?; fi
                case "$failure" in
                    2|4) return 4;;
                    3)
                        if [ "${LX06_MCP_SESSION:-0}" = 1 ] && public_defer_pcm_pick "$cache_rows"; then return 0; fi
                        return 3;;
                    5) return 9;;
                esac
                music_log "缓存回退 类型=音乐 目标=在线搜索 原因=预检未通过 歌手=${artist:--} 歌名=$cache_title"
            else
                music_log "缓存未命中 类型=音乐 歌手=${artist:--} 歌名=$cache_title"
            fi;;
        random)
            if cache_rows=$(music_local_choices "") && [ -n "$cache_rows" ]; then
                music_log "缓存命中 类型=音乐 阶段=候选 模式=随机 候选=$(printf '%s\n' "$cache_rows" | wc -l)"
                public_prepare_play_context || {
                    failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
                }
                if begin_public_playlist "$cache_rows"; then return 0; else failure=$?; fi
                case "$failure" in 7|12|13) return "$failure";; esac
                case "$failure" in
                    2|4) return 4;;
                    3)
                        if [ "${LX06_MCP_SESSION:-0}" = 1 ] && public_defer_pcm_pick "$cache_rows"; then return 0; fi
                        return 3;;
                    5) return 9;;
                esac
                music_log "缓存回退 类型=音乐 目标=在线搜索 原因=预检未通过 模式=随机"
            else
                music_log "缓存未命中 类型=音乐 模式=随机"
            fi;;
        theme)
            # Keep the first pick and every continuation on the same category.
            if cache_rows=$(music_local_choices "" "$selection" fresh) && [ -n "$cache_rows" ]; then
                music_log "缓存命中 类型=音乐 阶段=候选 分类=$selection"
                public_prepare_play_context || { failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"; }
                if from_cache=1 begin_public_playlist "$cache_rows"; then return 0; else failure=$?; fi
                case "$failure" in 1) ;; *) return "$failure";; esac
            fi;;
        artist)
            local art_pmode art_pri_cnt=0 art_cache_tried=0
            art_pmode=$(music_source_priority_mode 2>/dev/null || printf bili_only)
            if [ -n "${artist:-}" ] && cache_rows=$(bili_cache_artist_rows "$artist") && [ -n "$cache_rows" ]; then
                case "$art_pmode" in
                    douyin_first|douyin_only) art_pri_cnt=$(printf '%s\n' "$cache_rows" | grep -c '^douyin-aac:' || true);;
                    *) art_pri_cnt=$(printf '%s\n' "$cache_rows" | grep -c '^bilibili:' || true);;
                esac
            fi
            if [ "$art_pri_cnt" -ge 3 ]; then
                art_cache_tried=1
                music_log "缓存命中 类型=音乐 阶段=候选 歌手=$artist 候选=$(printf '%s\n' "$cache_rows" | wc -l)"
                public_prepare_play_context || {
                    failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
                }
                if artist_cache=1 begin_public_playlist "$cache_rows"; then return 0; else failure=$?; fi
                case "$failure" in
                    7|12|13) return "$failure";;
                    2|4) return 4;;
                    3)
                        if [ "${LX06_MCP_SESSION:-0}" = 1 ] && public_defer_pcm_pick "$cache_rows"; then return 0; fi
                        return 3;;
                    5) return 9;;
                esac
                music_log "缓存回退 类型=音乐 目标=在线搜索 原因=预检未通过 歌手=$artist"
            else
                music_log "缓存未命中 类型=音乐 歌手=$artist 主源候选=$art_pri_cnt"
            fi;;
    esac
    # Step 2: Parallel multi-variant search + pipelined preflight for song/search.
    if [ "$scope" = song ] || [ "$scope" = search ]; then
        public_prepare_play_context || {
            failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
        }
        if public_parallel_variant_play "$cache_title"; then return 0; else failure=$?; fi
        case "$failure" in 2|4) return 4;; 3) return 3;; 5) return 9;; 8) return 8;; esac
        music_log "点歌失败 入口=$music_entry 歌手=${artist:--} 歌名=$cache_title 专辑=${music_album:--} 错误码=$failure"
        return 1
    fi
    # Step 3: Live catalog lookup for artist / album / chart / theme / random fallback.
    failure=0
    flock -u 9
    rows=$(public_search_pick) || failure=$?
    public_lock_refill && public_request_current "$public_request" || return 9
    if [ "$failure" = 5 ]; then return 9; fi
    if [ -z "$rows" ] && [ "$scope" = artist ] && [ -n "${artist:-}" ]; then
        if rows=$(bili_cache_artist_rows "$artist") && [ -n "$rows" ]; then
            failure=0
            music_log "缓存回退 类型=音乐 目标=共享缓存 原因=在线未命中 歌手=$artist 候选=$(printf '%s\n' "$rows" | wc -l)"
        fi
    fi
    if [ "$scope" = theme ] && [ -z "$rows" ] && [ "$failure" != 7 ]; then
        rows=$(music_local_choices "" "$selection" all) || rows=
        if [ -z "$rows" ]; then
            music_log "分类点播 分类=$selection 无可播候选"
            return 1
        fi
        [ -z "$rows" ] || { failure=0; from_cache=1; }
    fi
    case "$failure" in 0) ;; 5) return 9;; *) music_trace catalog-failed; return 5;; esac
    [ -n "$rows" ] || { music_trace catalog-empty; music_log "点歌失败 入口=$music_entry 歌手=${artist:--} 歌名=${cache_title:-随机播放歌曲} 专辑=${music_album:--} 错误码=1"; return 1; }
    music_trace catalog-ready
    public_prepare_play_context || {
        failure=$?; [ "$failure" = 5 ] && return 9; return "$failure"
    }
    if public_begin_pick "$rows"; then return 0; else failure=$?; fi
    if [ "$failure" = 1 ]; then
        local fb_mode fb_rows= fb_rc=0
        fb_mode=$(music_source_priority_mode 2>/dev/null || printf bili_first)
        if [ "$fb_mode" = douyin_first ] && [ "${rows#douyin-aac:}" != "$rows" ] && bili_account_ready && ! bili_in_cooldown; then
            flock -u 9
            case "$scope" in
                random|chart|theme) fb_rows=$(public_network bili_mixed_catalog) || fb_rc=$?;;
                *) fb_rows=$(public_network bili_catalog) || fb_rc=$?;;
            esac
            public_lock_refill && public_request_current "$public_request" || return 9
            [ "$fb_rc" != 5 ] || return 9
        elif [ "$fb_mode" = bili_first ] && [ "${rows#bilibili:}" != "$rows" ] && douyin_account_ready && ! douyin_in_cooldown; then
            flock -u 9
            fb_rows=$(public_network douyin_catalog) || fb_rc=$?
            public_lock_refill && public_request_current "$public_request" || return 9
            [ "$fb_rc" != 5 ] || return 9
        fi
        if [ -n "$fb_rows" ]; then
            music_log "主源起播未通过 回退备源 类别=$scope 候选=$(printf '%s\n' "$fb_rows" | wc -l)"
            if public_begin_pick "$fb_rows"; then return 0; else failure=$?; fi
        fi
        if [ "$failure" = 1 ] && [ "$scope" = artist ] && [ -n "${artist:-}" ] && [ "${art_cache_tried:-0}" != 1 ]; then
            if fb_rows=$(bili_cache_artist_rows "$artist") && [ -n "$fb_rows" ]; then
                music_log "缓存回退 类型=音乐 目标=共享缓存 原因=在线候选预检未通过 歌手=$artist 候选=$(printf '%s\n' "$fb_rows" | wc -l)"
                if begin_public_playlist "$fb_rows"; then return 0; else failure=$?; fi
            fi
        fi
    fi
    if [ "$scope" = theme ] && [ "$failure" = 1 ]; then
        fb_rows=$(music_local_choices "" "$selection" recent) || fb_rows=
        if [ -n "$fb_rows" ]; then
            music_log "分类点播 分类=$selection 预检未通过，仅尝试同类缓存"
            if from_cache=1 begin_public_playlist "$fb_rows"; then return 0; else failure=$?; fi
        fi
    fi
    if [ "$failure" = 3 ] && [ "${LX06_MCP_SESSION:-0}" = 1 ] &&
        public_defer_pcm_pick "$rows"; then return 0; fi
    case "$failure" in 2|4) return 4;; 3) return 3;; 5) return 9;; esac
    music_log "点歌失败 入口=$music_entry 歌手=${artist:--} 歌名=${cache_title:-随机播放歌曲} 专辑=${music_album:--} 错误码=8"
    return 8
}

public_track_ended() {
    local duration="$1" position="$2" elapsed="$3" remaining
    [ "$duration" -gt 0 ] && [ "$elapsed" -ge 0 ] && [ "$elapsed" -le 6000 ] || return 1
    [ "$(public_player_key)" = idle ] || return 1
    remaining=$((duration - position))
    [ "$remaining" -ge 0 ] && [ "$remaining" -le "$((elapsed + 1500))" ]
}

# The local M4A decoder can pin position at EOF without changing status.
# Require an unchanged terminal position; ordinary buffering and pauses
# before the end must not advance the queue.
public_pinned_eof() {
    { [ "$1" = 哔哩哔哩 ] || [ "$1" = 抖音 ]; } && [ "$2" -gt 0 ] && [ "$3" -ge "$2" ] &&
        [ "$3" = "$4" ] && [ "$5" -ge 2000 ]
}

public_read_mode() {
    queue_mode=ordered
    queue_resume=ordered
    if [ -f "$state_dir/mode" ]; then
        read -r queue_mode queue_resume <"$state_dir/mode" || :
        case "$queue_mode" in ordered|single|shuffle|page) ;; *) queue_mode=ordered;; esac
        case "$queue_resume" in shuffle|page) ;; *) queue_resume=ordered;; esac
    fi
}

# Exact aliases only. A title that contains one of these words still goes to search.
public_mode_word() {
    if [ "${media_owner:-}" = video ]; then
        case "$1" in
            循环播放|列表循环|整页循环|开启循环播放) printf 'page\n'; return;;
            单条循环|单个循环) printf 'single\n'; return;;
            关闭循环|取消循环|取消循环播放|取消单曲循环) printf 'ordered\n'; return;;
        esac
    fi
    case "$1" in
        single|单曲循环|开启单曲循环|打开单曲循环|这首歌单曲循环) printf '%s\n' single;;
        ordered|顺序播放|按顺序播放|按歌单顺序播放|切换到顺序播放) printf '%s\n' ordered;;
        shuffle|随机播放|打乱播放|打乱歌单|切换到随机播放) printf '%s\n' shuffle;;
        cancel|取消单曲循环|关闭单曲循环|退出单曲循环|不要单曲循环) printf '%s\n' cancel;;
        *) return 1;;
    esac
}

public_set_mode() {
    local target="$1" message
    public_can_set_mode || error '请先播放一首歌，再切换播放方式。'
    public_read_mode
    case "$target" in
        page) queue_mode=page; queue_resume=page; message='已开启搜索结果循环播放。';;
        single) [ "$queue_mode" = single ] || queue_resume=$queue_mode; queue_mode=single; message='已开启单曲循环。'; [ "${media_owner:-}" != video ] || message='已开启单条循环。';;
        ordered) queue_mode=ordered; queue_resume=ordered; message='已切换到顺序播放。';;
        shuffle) queue_mode=shuffle; queue_resume=shuffle; message='已切换到随机播放。';;
        cancel) if [ "${media_owner:-}" = video ]; then
                    queue_mode=ordered; queue_resume=ordered; message='已取消视频循环。'
                else
                    [ "$queue_mode" != single ] || queue_mode=$queue_resume; message='已取消单曲循环。'
                fi;;
        *) return 1;;
    esac
    printf '%s %s\n' "$queue_mode" "$queue_resume" >"$state_dir/mode.new" &&
        mv -f "$state_dir/mode.new" "$state_dir/mode" || error '未能保存播放方式。'
    music_trace mode-applied
    public_clear_prepared
    local _ed=1
    case "$target" in
        single) _ed=$(music_end_dialog_flag end_dialog_single);;
        cancel) _ed=$(music_end_dialog_flag end_dialog_cancel_single);;
    esac
    printf '{"code":0,"end_dialog":%s,"mode":"%s","message":"%s"}\n' "$_ed" "$queue_mode" "$message"
}

public_can_set_mode() {
    local slot
    [ -s "$state_dir/public-queue" ] &&
        { read -r slot <"$state_dir/public-slot"; } 2>/dev/null &&
        public_read_receipt || return 1
    case "$slot" in a|b) ;; *) return 1;; esac
    [ -s "$state_dir/public-$slot.m4a" ] || [ -d "$state_dir/public-$slot.pcm" ]
}

public_clear_prepared() {
    rm -f "$state_dir/prepared" "$state_dir/prepared.new" "$state_dir/prepared.m4a"
}

# Resolve another complete copy before advancing past an unavailable song.
# The caller holds control.lock and still owns the current playlist.
public_start_next() {
    local current_index="$1" size="$2" current_slot="$3" mode="$4" verb="${5:-next}"
    local candidate_slot reuse
    previous_from_history=0
    case "$current_slot" in a) candidate_slot=b;; *) candidate_slot=a;; esac
    case "$verb" in
        next)
            if [ "$scope" = video ] && [ "$mode" != single ]; then
                local attempts=0 rc
                next_index=$current_index
                next_slot=$candidate_slot
                while [ "$attempts" -lt "$size" ]; do
                    next_index=$((next_index + 1))
                    if [ "$next_index" -gt "$size" ]; then
                        [ "$mode" = page ] || return 11
                        next_index=1
                    fi
                    attempts=$((attempts + 1))
                    next_row=$(sed -n "${next_index}p" "$state_dir/public-queue") || return 1
                    next_original_row=$next_row
                    if public_start "$next_row" "$candidate_slot"; then return 0; else rc=$?; fi
                    case "$rc" in 1|10) public_clear_slot "$candidate_slot" || return 4;; *) return "$rc";; esac
                done
                return 11
            fi
            if [ "$mode" != single ]; then
                if [ "$scope" = theme ] && [ -n "$selection" ]; then
                    music_theme_next "$candidate_slot" "$current_index"
                    return $?
                fi
                music_local_next "$candidate_slot" "$current_index"
                return $?
            fi
            next_index=$current_index;;
        replay) next_index=$current_index;;
        previous)
            next_index=$(tail -n 1 "$state_dir/history" 2>/dev/null) || return 1
            case "$next_index" in ""|*[!0-9]*) return 1;; esac
            [ "$next_index" -ge 1 ] && [ "$next_index" -le "$size" ] && [ "$next_index" != "$current_index" ] || return 1
            previous_from_history=1;;
        *) return 1;;
    esac
    reuse=
    if [ "$next_index" = "$current_index" ] && [ ! -d "$state_dir/public-$current_slot.pcm" ] && ! public_pcm_binary >/dev/null; then
        candidate_slot=$current_slot reuse=repeat
    fi
    next_slot=$candidate_slot
    next_row=$(sed -n "${next_index}p" "$state_dir/public-queue") || return 1
    [ -n "$next_row" ] || return 1
    next_original_row=$next_row
    public_start "$next_row" "$candidate_slot" "$reuse"
}

public_announce_skip() {
    [ "${scope:-}" != video ] || return 0
    local title
    [ "${announced_skip:-}" != "$refill_skip" ] || return 0
    IFS="$tab" read -r _ _ _ title _ <<EOF
$1
EOF
    [ -n "$title" ] && [ "${#title}" -le 112 ] || return 0
    announced_skip=$refill_skip
    printf '%s\t%s\n' "$refill_skip" "$title" >"$state_dir/skip-title.new" &&
        mv -f "$state_dir/skip-title.new" "$state_dir/skip-title" || return 0
    music_trace skip-title-ready
    [ "$skip_entry" = official ] || return 0
    if [ -n "${announce_pid:-}" ] && kill -0 "$announce_pid" 2>/dev/null; then return 0; fi
    (
        exec 9>&-
        music_trace skip-speech-start
        /bin/wakeup.sh --lx06-music-announce "播放歌曲$title"
        music_trace skip-speech-end
    ) </dev/null >/dev/null 2>&1 &
    announce_pid=$!
}

public_update_history() {
    local previous="$1" index="$2" pop="$3"
    [ "$previous" != "$index" ] || return 0
    if [ "$pop" = 1 ]; then
        sed '$d' "$state_dir/history" >"$state_dir/history.new" || return 1
    else
        { tail -n 30 "$state_dir/history" 2>/dev/null || :; printf '%s\n' "$previous"; } >"$state_dir/history.new" || return 1
    fi
    mv -f "$state_dir/history.new" "$state_dir/history"
}

# Only stop a still-owned terminal snapshot. After a failed continuation,
# a pause or an unidentifiable player must retain its cache.
public_finish_eof() {
    local slot="$1" reply
    [ "$public_proven_eof" = 1 ] && public_refill_can_commit && public_snapshot || return 1
    public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 1
    if [ "$(public_player_key)" != idle ]; then
        public_refill_can_commit && public_snapshot &&
            public_can_replace "$public_guard_key" "$public_guard_position" "$public_guard_stamp" || return 1
        if [ "$(public_player_key)" != idle ]; then
            reply=$(stop_player) && [ "$(get "$reply" '@.code')" = 0 ] || return 1
        fi
    fi
    public_refill_can_commit || return 1
    public_reclaim_stopped_cache "$slot" || return 1
    [ ! -f "$state_dir/public-slot" ] || return 1
    music_stock_light off || :
}

public_refill() {
    local scope="$5" selection="$6" artist="${7:-}" theme_online=0
    local current index=1 slot next_slot total origin
    local last_duration="$1" last_pos="$2" last_clock="$3" now manual next_index next_row next_original_row result
    local failures=0 unknown_since= advancing=1 transition key current_player_key position stamp busy ended=0
    local terminal_since= terminal_pos= last_busy=0 stream_failed
    local public_guard_key public_guard_position public_guard_stamp public_automatic public_proven_eof
    local refill_receipt="${4:-}" playlist_gen="${4:-}" refill_mode public_receipt skip_id refill_skip light_position same_track
    local counted_skip= next_mode skip_action skip_entry command old_index previous_from_history=0
    local announced_skip= next_tit= next_art=
    local memory_retry_at=0 memory_retry_skip= memory_retry_until=0
    local lamp_state= lamp_update_at=0 next_lamp
    local stock_guard_until=$((last_clock + 12000)) stock_guard_next=0 _sg_info
    total=$(wc -l <"$state_dir/public-queue") || return 1
    [ "$total" -gt 0 ] && [ "$total" -le 100 ] || return 1
    current=$(sed -n '1p' "$state_dir/public-queue") || return 1
    read -r slot <"$state_dir/public-slot" || return 1
    public_refill_still_owns || { music_trace worker-rejected; return 1; }
    renice 10 "$$" >/dev/null 2>&1 || :
    music_trace worker-admitted
    music_ring_start
    while [ -f "$state_dir/public-slot" ]; do
        sleep 0.2
        flock -n 9 || continue
        public_refill_still_owns || return 0
        if [ -d "$state_dir/public-$slot.pcm" ] && now=$(uptime_millis) &&
           [ "$now" -lt "$stock_guard_until" ] && [ "$now" -ge "$stock_guard_next" ]; then
            stock_guard_next=$((now + 1000))
            if _sg_info=$(status) && player_fields "$_sg_info"; then
                case "$play_status:$play_type" in
                    1:3|1:5|2:3|2:5) stop_player >/dev/null 2>&1 || : ;;
                esac
            fi
        fi
        if public_request_current; then
            flock -u 9
            continue
        fi
        if ! public_snapshot; then
            terminal_since= terminal_pos=
            music_stock_light gain-only || :
            flock -u 9
            failures=$((failures + 1))
            # Unknown player state is not permission to unlink its files.
            if [ "$failures" -ge 20 ]; then public_note_exit status-unavailable; return 1; fi
            continue
        fi
        failures=0
        IFS="$tab" read -r _ _ origin _ <<EOF
$current
EOF
        if ! now=$(uptime_millis) || ! public_read_player_key; then
            terminal_since= terminal_pos=
            music_stock_light gain-only || :
            flock -u 9
            # Speech may temporarily obscure player metadata. Persistent
            # unidentifiable playback is never a reason to take over or unlink.
            if [ -n "$now" ]; then
                unknown_since=${unknown_since:-$now}
                if [ "$((now - unknown_since))" -ge 90000 ]; then
                    public_note_exit unidentified-player
                    return 1
                fi
            fi
            continue
        fi
        key=$current_player_key
        unknown_since=
        position=$play_position stamp=$now
        light_position=
        same_track=1
        case "$key" in
            idle) light_position=off;;
            [12]::*)
                if [ "$play_duration" != "$last_duration" ] || [ "$position" -lt "$last_pos" ] ||
                   [ "$((position - last_pos))" -gt "$((now - last_clock + 1500))" ]; then
                    ended=0 advancing=0 terminal_since= terminal_pos=
                    # Stock wake/TTS can reopen the same file and reset the
                    # reported position. Only an exact file match re-anchors it.
                    if public_player_holds_slot "$slot"; then
                        last_duration=$play_duration last_pos=$position last_clock=$now
                        music_trace refill-rebased
                    else
                        same_track=0
                    fi
                fi
                if [ "$same_track" = 1 ]; then
                    light_position=$position
                    if [ "$play_status" = 2 ] || [ "$position" -ge "$play_duration" ]; then light_position=off; fi
                fi;;
        esac
        if [ -n "$light_position" ] && [ ! -e "$state_dir/pending-slot" ] && ! public_request_current; then
            if [ "$light_position" = off ]; then next_lamp=off; else next_lamp=play; fi
        else
            light_position=gain-only next_lamp=gain-only
        fi
        # PCM focus changes are published by the native wake hooks and
        # sampled by the renderer. Avoid spawning the LED status pipeline
        # twice a second during otherwise steady playback.
        if [ ! -d "$state_dir/public-$slot.pcm" ] || [ "$lamp_state" != "$next_lamp" ] ||
           [ "$now" -ge "$lamp_update_at" ]; then
            music_stock_light "$light_position" || :
            lamp_state=$next_lamp lamp_update_at=$((now + 1400))
        fi
        skip_id= skip_action=
        if [ -e "$state_dir/skip" ] && ! public_read_skip; then rm -f "$state_dir/skip"; fi
        flock -u 9
        busy=0
        if public_music_switch_waits; then busy=1; fi
        if [ "$busy" != "$last_busy" ]; then
            if [ "$busy" = 1 ]; then music_trace refill-dialog; else music_trace refill-owned; fi
            last_busy=$busy
        fi
        transition=
        case "$key" in
            idle)
                stream_failed=0
                if public_pcm_state "$slot"; then
                    ended=0
                    case "$pcm_phase" in done|error) public_pcm_note_finish "$slot";; esac
                    [ "$pcm_phase" != done ] || ended=1
                    [ "$pcm_phase" != error ] || stream_failed=1
                elif [ ! -s "$state_dir/public-$slot.m4a" ]; then
                    ended=0 terminal_since= terminal_pos=
                elif { [ -n "$terminal_since" ] && [ "$((now - terminal_since))" -ge 2000 ]; } ||
                     { [ "$advancing" = 1 ] && public_track_ended "$last_duration" "$last_pos" "$((now - last_clock))"; }; then
                    ended=1
                    if flock -n 9; then
                        if public_refill_still_owns && [ ! -f "$state_dir/pending-slot" ] &&
                            (public_snapshot && [ "$(public_player_key)" = idle ]); then
                            printf '%s %s\n' "$refill_receipt" "$now" >"$state_dir/ended"
                        fi
                        flock -u 9
                    fi
                fi
                [ "$busy" = 0 ] || continue
                if [ -n "$skip_id" ]; then
                    transition=next
                elif [ "$ended" = 1 ]; then
                    transition=end
                elif [ "$stream_failed" = 1 ]; then
                    transition=failed
                else
                    flock -n 9 || continue
                    public_refill_still_owns || return 0
                    if [ ! -f "$state_dir/pending-slot" ] && [ ! -e "$state_dir/skip" ] && ! public_request_current; then
                        public_reclaim_stopped_cache "$slot" || :
                    fi
                    flock -u 9
                    if [ ! -f "$state_dir/public-slot" ]; then
                        public_note_exit stopped
                        music_stock_light off || :
                        return 0
                    fi
                    continue
                fi;;
            1::*|2::*)
                if [ "$same_track" = 0 ]; then
                    [ "$busy" = 0 ] || continue
                    public_note_exit track-changed
                    return 0
                fi
                ended=0
                if [ ! -d "$state_dir/public-$slot.pcm" ] && [ "$origin" = 哔哩哔哩 ] && [ "$position" -ge "$play_duration" ] && [ "$advancing" = 1 ]; then
                    if [ "$position" != "$terminal_pos" ]; then terminal_since=$now terminal_pos=$position; fi
                else
                    terminal_since= terminal_pos=
                    [ "$play_status" != 2 ] || advancing=0
                fi
                if [ -n "$skip_id" ]; then
                    transition=next
                elif [ -n "$terminal_since" ] && public_pinned_eof "$origin" "$play_duration" "$position" "$terminal_pos" "$((now - terminal_since))"; then
                    transition=end
                else
                    if [ "$play_status" = 1 ] && [ "$play_position" -gt "$last_pos" ]; then
                        last_pos=$play_position last_clock=$now advancing=1
                    fi
                    continue
                fi;;
            *)
                ended=0 advancing=0 terminal_since= terminal_pos=
                [ "$busy" = 0 ] && flock -n 9 || continue
                public_refill_still_owns || return 0
                if [ ! -e "$state_dir/pending-slot" ] && ! public_request_current && ! public_dialog_busy &&
                   public_reclaim_native_cache; then
                    public_note_exit foreign-track
                    return 0
                fi
                flock -u 9;;
        esac
        flock -n 9 || continue
        public_refill_still_owns || return 0
        [ "$(cat "$state_dir/public-slot" 2>/dev/null)" = "$slot" ] || return 0
        manual=0 public_automatic=1 public_proven_eof=0
        refill_skip=$skip_id command=next
        if [ "$transition" = next ]; then manual=1 public_automatic=0 command=${skip_action:-next}; fi
        if [ "$now" -lt "$memory_retry_at" ] &&
           { [ "$manual" = 0 ] || [ "$memory_retry_skip" = "$refill_skip" ]; }; then
            flock -u 9
            continue
        fi
        case "$transition" in end|failed) public_proven_eof=1;; esac
        if [ -f "$state_dir/pending-slot" ] || public_request_current || public_music_switch_waits || ! public_snapshot ||
           ! public_skip_unchanged || ! public_can_replace "$key" "$position" "$stamp" || ! public_guard_replacement; then
            flock -u 9
            continue
        fi
        public_read_mode
        if [ "$transition" = failed ]; then
            # The current stream has exhausted its resume attempts. Keep
            # the verified playlist moving without retrying bad bytes forever.
            [ "$queue_mode" != single ] || queue_mode=$queue_resume
            music_trace refill-stream-failed
        fi
        refill_mode="$queue_mode:$queue_resume"
        total=$(wc -l <"$state_dir/public-queue") || return 1
        [ "$total" -gt 0 ] && [ "$total" -le 100 ] || return 1
        if [ "$manual" = 1 ]; then
            if [ "$scope" != video ] && [ "$command" = next ] && [ "$counted_skip" != "$refill_skip" ]; then
                if music_note_skip "$current" "$refill_skip"; then
                    counted_skip=$refill_skip
                else
                    music_log "[警告] 跳过次数保存失败"
                fi
            fi
            [ "$queue_mode" != single ] || queue_mode=$queue_resume
        fi
        next_mode=$queue_mode
        old_index=$index
        theme_online=0
        if public_start_next "$index" "$total" "$slot" "$next_mode" "$command"; then
            [ "$manual" != 1 ] || rm -f "$state_dir/skip"
            current=$next_row index=$next_index
        else
            result=$?
            if [ "$result" = 11 ] && [ "$scope" = video ]; then
                public_refill_can_commit && public_playlist_owns "$playlist_gen" || return 0
                public_retire_player || return 1
                public_clear_pending
                public_clear_prepared
                rm -f "$state_dir/public-slot" "$state_dir/public-queue" "$state_dir/current" "$state_dir/owner" \
                    "$state_dir/skip" "$state_dir/history" "$state_dir/mode" "$state_dir/playlist-id" "$state_dir/last-batch" "$state_dir/ended"
                public_skip_complete ended
                music_stock_light off || :
                public_note_exit page-finished
                return 0
            fi
            if [ "$result" = 5 ]; then flock -u 9; continue; fi
            if [ "$result" = 2 ]; then
                [ "$manual" != 1 ] || rm -f "$state_dir/skip"
                flock -u 9
                if ! public_complete_pending "$next_slot" "$next_row" "$public_submission"; then
                    public_skip_complete unavailable
                    return 1
                fi
                current=$next_row index=$next_index
            else
                if [ "$result" = 4 ] && public_music_switch_waits; then flock -u 9; continue; fi
                if [ "$result" = 3 ]; then
                    now=$(uptime_millis) || return 1
                    if [ "$manual" = 1 ] && [ "$memory_retry_skip" != "$refill_skip" ]; then
                        memory_retry_skip=$refill_skip
                        memory_retry_until=$((now + 12000))
                    fi
                    if [ "$manual" = 0 ] || [ "$now" -lt "$memory_retry_until" ]; then
                        memory_retry_at=$((now + 3000 - manual * 1000))
                        music_trace refill-memory-retry
                        flock -u 9
                        continue
                    fi
                fi
                if [ "$manual" = 1 ]; then
                    public_note_exit "next-failed-$result"
                    case "$result" in
                        12) public_skip_complete bili-auth;;
                        13) public_skip_complete bili-limit;;
                        *) public_skip_complete unavailable;;
                    esac
                    rm -f "$state_dir/skip"
                    flock -u 9
                    continue
                fi
                public_note_exit "next-failed-$result"
                if public_finish_eof "$slot"; then return 0; fi
                flock -u 9
                sleep 2
                continue
            fi
        fi
        if [ "$scope" != video ] && [ "$command" = next ] && [ "$next_mode" != single ]; then
            music_commit_choice "$next_index" "$next_row" || return 1
            total=$(wc -l <"$state_dir/public-queue")
            printf 'public %s\n' "$total" >"$state_dir/last-batch"
        fi
        public_commit_slot "$next_slot" "$next_index" || return 1
        if [ "$theme_online" = 1 ]; then
            bili_cache_save "$(bili_sanitize_queue_row "$next_row")" "$(printf '%s' "$next_row" | cut -f7)" || :
        fi
        [ "$scope" = video ] || music_remember_played "$next_row" || :
        IFS="$tab" read -r _ _ _ next_tit next_art _ <<EOF
$next_row
EOF
        music_log "队列续播 索引=$index/$total 歌手=${next_art:--} 歌名=${next_tit:--}"
        public_skip_complete played
        public_clear_prepared
        public_update_history "$old_index" "$index" "$previous_from_history" || :
        refill_receipt=$public_submission
        memory_retry_at=0 memory_retry_skip= memory_retry_until=0
        music_trace queue-published
        slot=$next_slot
        last_pos=$play_position last_duration=$play_duration last_clock=$public_started_at advancing=1 ended=0
        terminal_since= terminal_pos=
        music_stock_light "$play_position" || :
        flock -u 9
    done
}

public_recover_playlist() {
    local slot="$1" submission="$2" first first_clean saved_scope= saved_selection= saved_artist= saved_request=
    case "$slot" in a|b) ;; *) return 1;; esac
    public_pending_matches "$slot" "$submission" || return 1
    IFS= read -r first <"$state_dir/pending-queue" || return 1
    local recovered from_cache=0
    recovered=$(cat "$state_dir/pending-queue") || return 1
    public_complete_pending "$slot" "$first" "$submission" || return 1
    if [ -f "$state_dir/pending-scope" ]; then
        { IFS= read -r saved_scope; IFS= read -r saved_selection; IFS= read -r saved_artist; IFS= read -r saved_request; IFS= read -r from_cache; } \
            <"$state_dir/pending-scope" || :
    fi
    first_clean=$(bili_sanitize_queue_row "$first")
    public_commit_slot "$slot" 1 || return 1
    [ "$saved_scope" = video ] || music_remember_played "$first_clean" || :
    scope="$saved_scope" public_begin_queue "$recovered" || return 1
    [ "$saved_scope" = video ] || [ "$from_cache" = 1 ] || scope="$saved_scope" selection="$saved_selection" bili_cache_save "$first_clean" || :
    music_trace queue-published
    music_stock_light "$play_position" || :
    flock -u 9
    public_refill "$play_duration" "$play_position" "$public_started_at" "$submission" \
        "$saved_scope" "$saved_selection" "$saved_artist" "$saved_request"
}

if [ "${1:-}" = --official-music ]; then
    if [ "$#" != 3 ] || [ -z "$2" ] || [ -z "$3" ] || [ "${#3}" -gt 159 ]; then
        printf '%s\n' 'music-worker: invalid official launch arguments' >&2
        exit 2
    fi
    permit=/tmp/lx06-official-music-permit
    authorized=
    for attempt in 1 2 3 4 5 6 7 8 9 10; do
        if [ -f "$permit" ] && [ ! -L "$permit" ] && [ -O "$permit" ]; then
            read -r authorized <"$permit" || :
            [ "$authorized" != "$3" ] || break
        fi
        sleep 0.1
    done
    if [ "$authorized" != "$3" ]; then
        printf '%s\n' 'music-worker: official handoff canceled (no matching permit)' >&2
        exit 0
    fi
    rm -f "$permit"
    printf '%s\n' 'music-worker: official handoff accepted' >&2
    music_entry=official
    { IFS= read -r official_play_wake </tmp/lx06-native-wake; } 2>/dev/null || official_play_wake=
    official_token=$3
    case "$2" in
        next|previous|replay|resume|stop) set -- --music-mcp "$2" '';;
        *) if public_mode_word "$2" >/dev/null; then
               set -- --music-mcp mode "$2"
           else
               set -- --music-mcp play "$2"
           fi;;
    esac
fi

case "${1:-}" in
    --uninstall) [ "$#" -eq 1 ] || exit 2; uninstall_music_bundle; exit $?;;
    --web-action)
        case "${2:-}" in
            load)
                if ! prepare_music_bundle; then
                    printf '%s\n' '{"message":"音乐脚本组件初始化失败，请重新上传脚本。"}'
                    exit 1
                fi
                bili_login_status;;
            save)
                payload=$(head -c 8193)
                [ "${#payload}" -le 8192 ] || exit 1
                if command -v media_form >/dev/null; then
                    payload=$(media_form "$payload" store) || {
                        printf '%s\n' '{"message":"请以抖音、B站、哔哩哔哩或视频开头，末尾填写一次 {搜索内容}，例如抖音搜索{搜索内容}。"}'
                        exit 1
                    }
                fi
                rules=$(get "$payload" '@.values.mcp_channel_words') || rules=
                if ! music_channel_rules_valid "$rules"; then
                    printf '%s\n' '{"message":"请检查 MCP 通道词。最多 32 条，以逗号分隔。正则须以 ^ 开头、以 $ 结尾，并标记歌手、歌名或专辑。"}'
                    exit 1
                fi
                if command -v media_form >/dev/null; then
                    reply=$(printf '%s' "$payload" | /usr/lib/lx06/script-settings save "$installed_script") ||
                        { printf '%s\n' "$reply"; exit 1; }
                    media_form "$reply" display
                else
                    printf '%s' "$payload" | /usr/lib/lx06/script-settings save "$installed_script"
                fi;;
            bilibili-login)
                if ! prepare_music_bundle; then
                    printf '%s\n' '{"message":"音乐脚本组件初始化失败，请重新上传脚本。"}'
                    exit 1
                fi
                if release=$(music_provider_release); then
                    exec sh "$release/login.sh" "$release/qr-png"
                fi
                for helper in /usr/lib/lx06/bilibili-qr "$portable_music_runtime/bilibili-qr" /tmp/lx06-bili-qr-runtime; do
                    [ -d "$helper" ] && [ ! -L "$helper" ] && [ -O "$helper" ] &&
                    [ -f "$helper/login.sh" ] && [ ! -L "$helper/login.sh" ] && [ -O "$helper/login.sh" ] &&
                    [ -x "$helper/qr-png" ] && [ ! -L "$helper/qr-png" ] && [ -O "$helper/qr-png" ] || continue
                    exec sh "$helper/login.sh" "$helper/qr-png"
                done
                printf '%s\n' '{"message":"哔哩哔哩扫码组件未安装。"}'
                exit 1;;
            bilibili-logout)
                bili_logout_action;;
            douyin-check) douyin_check_action;;
            douyin-save-cookie)
                douyin_save_cookie_action;;
            douyin-logout)
                douyin_logout_action;;
            *) exit 2;;
        esac
        exit $?;;
    --music-mcp)
        [ "$#" -eq 3 ] || exit 2
        if [ "$2" = play ] && [ -n "$bundled_music_sha" ]; then
            public_pcm_binary >/dev/null || error '请先升级到带音乐播放器的固件。'
            prepare_music_bundle || error '音乐脚本组件初始化失败，请重新上传脚本。'
        fi;;
    --music-public-refill) [ "$#" -eq 9 ] || exit 2;;
    --music-pending-refill) [ "$#" -eq 3 ] || exit 2;;
    --music-memory-retry) [ "$#" -eq 2 ] || exit 2;;
    *)
        prepare_music_bundle || exit 1
        printf '%s\n' '请打开本脚本的配置页。小智可在「MCP 扩展」中选择本脚本。'
        exit 0;;
esac
umask 077
mkdir "$state_dir" 2>/dev/null || :
if [ ! -d "$state_dir" ] || [ -L "$state_dir" ] || [ ! -O "$state_dir" ]; then
    printf '%s\n' 'music-worker: invalid state directory' >&2
    exit 2
fi
chmod 700 "$state_dir" 2>/dev/null || :
# Keep focus through lookup, playback, refills and track changes. The kernel
# releases this shared lock when the last worker exits, including on SIGKILL.
[ ! -L "$state_dir/aux-focus.lock" ] || exit 2
exec 4>>"$state_dir/aux-focus.lock"
flock -s 4
exec 9>"$state_dir/control.lock"
if [ "$1" = --music-public-refill ]; then
    music_bg_log=1
    music_trace worker-entry
    trap 'case $? in 0) music_trace worker-return ;; *) music_trace worker-error ;; esac; music_refill_cleanup' EXIT
    trap 'music_trace worker-signal; exit 0' TERM INT
    shift
    public_refill "$@"
    exit 0
fi
if [ "$1" = --music-pending-refill ]; then
    music_bg_log=1
    music_trace worker-entry
    trap 'case $? in 0) music_trace worker-return ;; *) music_trace worker-error ;; esac; music_refill_cleanup' EXIT
    trap 'music_trace worker-signal; exit 0' TERM INT
    public_recover_playlist "$2" "$3"
    exit 0
fi
if [ "$1" = --music-memory-retry ]; then
    trap 'public_request_exit' EXIT
    public_resume_pcm_pick "$2"
    exit $?
fi
case "$2" in
stop|next|previous|replay|resume|mode)
    result=0
    public_control_lock || result=$?
    case "$result" in
        2) music_log '[信息] 播放请求已更新，忽略上一轮控制指令。'; exit 0;;
        1) error '播放器仍在切换，未能确认操作，请重试。';;
    esac;;
*) public_lock_refill || error '音箱正在切换歌单，请稍后再试。';;
esac
if [ "$music_entry" = official ]; then
    # A single bounded receipt proves which official dialog reached the
    # shared player. Keep only a digest and the action, never speech or ID.
    official_dialog=${official_token%:*}
    official_dialog=${official_dialog%:*}
    official_dialog=${official_dialog%:*}
    official_digest=$(printf '%s' "$official_dialog" | sha256sum) || official_digest=
    if [ -n "$official_digest" ]; then
        printf '%s %s\n' "${official_digest%% *}" "$2" >"$state_dir/official-receipt.new" &&
            mv -f "$state_dir/official-receipt.new" "$state_dir/official-receipt" || :
    fi
fi
case "$2" in
    resume)
        public_can_set_mode && read -r slot <"$state_dir/public-slot" || error '没有正在播放的哔哩哔哩歌曲。'
        if [ -d "$state_dir/public-$slot.pcm" ]; then
            public_pcm_state "$slot" && [ "$pcm_phase" = live ] || error '当前歌曲没有在播放。'
        else
            info=$(status) && player_fields "$info" && [ "$play_status" = 1 ] || error '当前歌曲没有在播放。'
        fi
        printf '%s\n' '{"code":0,"message":"正在继续播放当前歌曲。"}';;
    next|previous|replay)
        music_trace "$music_entry-next"
        if [ -f "$state_dir/public-slot" ] && [ -s "$state_dir/public-queue" ] &&
           [ ! -e "$state_dir/pending-slot" ] && public_read_receipt && refill_running; then
            read -r skip_request </proc/sys/kernel/random/uuid && skip_now=$(uptime_seconds) || error '无法创建切歌请求。'
            rm -f "$state_dir/play-request"
            printf '%s %s %s %s %s\n' "$public_receipt" "$skip_request" "$((skip_now + 90))" "$2" "$music_entry" >"$state_dir/skip.new" &&
                mv -f "$state_dir/skip.new" "$state_dir/skip" || error '无法通知播放器切歌。'
            music_trace skip
            if [ "$music_entry" = official ]; then
                # The refill worker owns playback and its matching title.
                # Release Keeper so another voice command can arrive at once.
                printf '%s\n' '{"code":0,"message":"已受理切歌。"}'
                exit 0
            fi
            skip_result=0
            public_wait_skip_result "$skip_request" || skip_result=$?
            case "$skip_result" in
                4) exit 0;;
                12) music_auth_error '请到管理页面重新登录哔哩哔哩账号。';;
                13) music_auth_error '哔哩哔哩暂时限制了访问，请稍后重试。';;
                3) printf '%s\n' '{"code":0,"end_dialog":1,"message":"搜索结果已播完。"}'; exit 0;;
                1) error '音箱没有切换到目标曲目，请重试。';;
                2) error '切歌尚未确认，音箱仍在处理。';;
            esac
            case "$2" in
                next) message='已播放下一首。'; _ed=$(music_end_dialog_flag end_dialog_next);;
                previous) message='已播放上一首。'; _ed=$(music_end_dialog_flag end_dialog_previous);;
                replay) message='已重新播放当前曲目。'; _ed=1;;
            esac
            if [ "${media_owner:-}" = video ]; then
                case "$2" in
                    next) message='已播放下一条。';;
                    previous) message='已播放上一条。';;
                    replay) message='已重新播放当前视频。';;
                esac
            fi
            music_log "[成功] $message"
            printf '{"code":0,"end_dialog":%s,"message":"%s"}\n' "$_ed" "$message"
        else
            error '没有正在播放的哔哩哔哩歌单。'
        fi;;
    stop)
        public_stop_media || error '无法确认播放器已停止，请重试。'
        message='音乐已停止。'
        [ "${media_owner:-}" != video ] || message='视频已停止。'
        music_log "[信息] $message"
        _ed=$(music_end_dialog_flag end_dialog_stop)
        printf '{"code":0,"end_dialog":%s,"message":"%s"}\n' "$_ed" "$message";;
    mode|play)
        music_trace "$music_entry-play"
        [ -n "$3" ] && [ "${#3}" -le 256 ] || exit 2
        text=$(printf '%s' "$3" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/[.!?]$//' -e 's/。$//' -e 's/！$//' -e 's/？$//')
        if mode=$(public_mode_word "$text"); then
            if [ "$mode" != shuffle ] || public_can_set_mode; then public_set_mode "$mode"; exit $?; fi
            text='随机播放歌曲'
            printf '%s\n' 'shuffle shuffle' >"$state_dir/mode.new" &&
                mv -f "$state_dir/mode.new" "$state_dir/mode" || error '未能保存播放方式。'
        elif [ "$2" = mode ]; then
            error '不支持的播放方式。'
        fi
        [ -n "$text" ] && music_scope "$text" || error '请说出要播放的歌曲或歌手。'
        [ "$scope" != video ] || [ -n "$selection" ] || error '请说出要搜索的视频关键词。'
        case "$scope:${music_de_confident:-}" in
            search:*|song:ambiguous) music_split_artist_title "$selection" || :;;
        esac
        if [ "$scope" = song ]; then
            case "$music_title" in
                ?*的完整版)
                    music_title=${music_title%的完整版}
                    selection="${artist}的${music_title}";;
            esac
        fi
        if [ "${LX06_MCP_SESSION:-0}" = 1 ]; then
            /bin/wakeup.sh --lx06-music-arm >/dev/null 2>&1 || :
        fi
        trap 'public_request_exit' EXIT
        trap 'exit 0' TERM INT
        if play_from_sources; then exit 0
        else
            failure=$?
            [ "$failure" != 9 ] || exit 0
            if [ "$failure" = 5 ] && ! public_request_current "$public_request"; then exit 0; fi
            if auth_msg=$(music_auth_check_prompt) && [ -n "$auth_msg" ]; then music_auth_error "$auth_msg"; fi
            case "$scope:$failure" in song:1|search:1|song:8|search:8) public_request_current "$public_request" && public_missing_title;; esac
            case "$scope:$failure" in video:1|video:8) error '首页没有找到可播放的视频。';; esac
            case "$failure" in
                4) error '播放器暂未确认起播，请稍后查看播放状态。';;
                3) error '音箱当前可用内存不足，请稍后重试。';;
                7) error '请到管理页面登录对应账号，才可以点播。';;
                8) error '找到了相关曲目，但暂时无法取得可播放的整曲。';;
                9) error '本次点歌已取消或有更新的播放请求。';;
                5) error '部分音源暂时未响应，请稍后再试。';;
                6) error '只找到试听版本，未播放。';;
                1) error '没找到这首歌的完整版。';;
                *) error '没有找到可播放的完整版。';;
            esac
        fi;;
    *) exit 2;;
esac
fi

# LX06-MUSIC-PAYLOAD-BEGIN
# data H4sIAAAAAAAC/+TdcVgc1d3A+7PsAktCDCpWYra6JKibQHRjiGKlupLNCAYNVrREqVkN0Y1FpZHa
# data NaFxE7HFlvcVhVqS0BYrbVExAaV9wWBDK1relraLxb5EyRtei9lNIMmiJKwJJvd3lm9i3tz7PPf+
# data c+8/N33OfubMnJk5M+c355zZpe0D60rXPSBp0Zr7y+8vfewh9f/CP6f8u87pjOo816WZSzIzM0+v
# data m16/eLHzmmuV3an+P/j33cfL719vt6v/n/57anm+YTKZzuTNyqF07tALSmWKDX+MUcqiYjOVXc2Q
# data bV9VNr29bOgtkzqdrFJOJwspTk3vezq5TNPp9HazpHrTl2mOmk56m4l09r+KXaZoio3mTNHtVX82
# data SYqJptZjSg2GrdHz6u1SY5V90iQpJppOHzTurDqWm75MaWo6Wc5KIbmu06lO8nVnbbvjk/KS/6t7
# data qY+fJOkbsv3s+vmWqmg6fX3aZO7DLbffpU523fNs0hXPjqT+6K+XJX3Uvqbz2SsPXi2P5dWlJYtK
# data 1z36Xd+i+9c/4n3wqscfu2qJOusemf4ftO/wI6fbdcaZFp7+TFH3nlXuAkkXmv53fuqs7fN0O55T
# data /sWzyusH6IFzti8953izz9luOic/85zyt5yzPeOc7c+ds33jOfnsc8r/7Jztb5+VP58YPnt74Jz8
# data 787J/+ic/CXnnC90zvb8c+5X8znbbzsn/9E5+fRz6vvwOdt7zskvOac+956TLzyn/FfPyW8553wv
# data nrP9n+fkPz4nv/ic/BvnXP+z52y/6Jz85efkrz8nrx58sPS7j3vV4+Xr15Q9qR58rGztozrz6JpH
# data ylTZd8vXeO9fr+5/4LH15bK2ZF10W9kD67+tfbwsmi1/rFQ9+NDa8sd1plR2f2TtI4+vLY+WKF8f
# data PbIuuXr12vXrH31sdeljMkyueyxaTJ9EDvvYd8vVg3Kyx6PrdDXWlD72+Nrorvc/vlaXWr16TfmT
# data ZWtXP6D3V3K2tY8+oXeVY05Xl3IPrl97f4m6v/yxddG9vevVdx7XlT+9v1T2se+tXR89iqzz3b/6
# data wXWP3l+6bsNafe5HHnti+qzRM0r3sWa1HtrKVz9yv1z6g3Kyx+R0j5atX/do+YNS4v619z+wbvW6
# data knVPPPJYieQfeuSxR9lj9ZnN3z29XR9Pd0DX6qWH1sixdW6xumXZstVLrlqqbsnPy1m2+pqrMtXq
# data vMLbVsu1rX1o3ePla9cX3ras9LFH1xbe/0Dp2ult/5dbpv/F8B/TmaUv/2P+P60x/d+U+HL79Kjx
# data hGm6f9axd9cVT87UvWAlMam3l7Jd/0tet26Wrk8123U/frFYjTVYh/XYgI3YhM3Ygq3Yjh3Yhd3Y
# data g73YhwEcwEEcwmEcwRCOYRgnMIJTqP4yrQWtmIhJmIwpaEM7pqEDM9CJmZiF2ehCN+ZiPhZgIRZh
# data MXqwBL1YimVYjj6sQD9WYhVWYw3WYT02YCM2YTO2YCu2Ywd2YTf2YC/2YQAHcBCHcBhHMIRjGMYJ
# data jOAUqj7aH62YiEmYjCloQzumoQMz0ImZmIXZ6EI35mI+FmAhFmExerAEvViKZViOPqxAP1ZiFVZj
# data DdZhPTZgIzZhM7ZgK7ZjB3ZhN/ZgL/ZhAAdwEIdwGEcwhGMYxghOofor7Y5WTMQkTMYUtKEd09CB
# data GejETMzCbHShG3MxHwuwEIvRgyXoxVIsw3L0YQX6sRKrsBprsA7rsQEbsQmbsQVbsR07sAu7sRf7
# data MIADOIhDOIwjGMIxDOMERnAK1d9ob7RiIiZjCtrQjmnowAx0YiZmYTa60I35WICFWITF6MES9GIp
# data lmE5+rAC/ViJVViNNViH9diAjdiMLdiK7diBXdiNPdiLfRjAARzEIRzGEQzhGIZxAiM4hervtDNa
# data MRGTMAVtaMc0dGAGOjETszAbXejGXMzHAizEIixGD3qxFMuwHH1YgX6sxCqsxhqsw3pswEZswmZs
# data wVZsxw7swm7swT4M4AAO4hAO4wiGcAzDOIERnEIVoJ3RiomYhMmYgja0Yxo6MAMzMQuz0YVuzMV8
# data LMBCLMJi9GAJerEUy7AcfViBfqzEKqzBOqzHBmzEJmzGFmzFduzALuzGHuzDAA7gIA7hMI5gCMcw
# data jBMYwanT7dtP+2IiJmEypqAN7ZiGDnRiJmZhNrrQjbmYjwVYiEXowRL0YimWYTn6sAL9WInVWIN1
# data WI8N2IhN2Iwt2Irt2IHd2IO92IcBHMBBHMJhHMEQjmEYJzCCU6jep33RiomYhMmYgja0Yxo6MAOd
# data mIlZmI0udGMu5mMBFmIxerAEvViKZViOPqxAP1ZiFVZjDdZhPTZgEzZjC7ZiO3ZgF3ZjD/ZiHwZw
# data AAdxCIcxhGMYxgmM4BSqf9DOaMVETMJkTEEb2jENHZiBTszEbHShG3MxHwuwEIuwGD1Ygl4sxTIs
# data Rx9WoB8rsQqrsQbrsB4bsBGbsBlbsR07sAu7sQd7sQ8DOICDOITDOIIhHMMwRnAK1QDtjFZMxCRM
# data xhS0oR3T0IEZ6MRMzMJsdGMu5mMBFmIRFqMHS9CLpViG5ejDCvRjJVZhNdZgHdZjAzZiEzZjC7Zi
# data O3ZgF3ZjD/ZiHwZwAAdxCIdxBEM4hmGcwAhOofqAdkcrJmISJmMK2jENHZiBmZiF2ejCXMzHAizE
# data IixGD3qxFMuwHH1YgX6sxGqswTqsxwZsxCZsxhZsxQ7swm7swV7swwAO4BAO4wiGcAzDOIERnEL1
# data T9oPEzEJkzEFbWjHNHSgEzMxC7PRhW7MxXwswEIsRg+WoBdLsQzLsQL9WIlVWI01WIf12ICN2ITN
# data 2IKt2IFd2I092It9GMBBHMJhHMEQjmEYJzCCU6j+i/bEREzCZExBG9oxDR3oxEzMwmx0oRtzMR8L
# data sAiL0YMl6MVSLMNy9GEF+rEKq7EG67AeG7ARm7AZW7EdO7ALu7EHe7EPAziAgziEIxjCMQzjBEZw
# data CtUg/SxaMRGTMBlT0IZ2TEMHZqATMzELs9GFbszFfCzAQizCYvRgCXqxFMuwHH1YgX6sxGqswTqs
# data xwZsxCZsxhZsxXbswC7sxl7swwAO4CAO4TCOYAjHMIwTGMEpVHtob7RiIiZhMqagDe2Yhg7MQCdm
# data YhZmowvdmIv5WICFWITF6MES9GIplmE5+rAC/ViJVViNNViH9diAjdiEzdiCrdiOHdiF3diDvdiH
# data ARzAQRzCYRzBEI5hGCcwglOoPqT90YqJmITJmII2tGMaOjADnZiJWZiNLnRjLuZjARZiERajB0vQ
# data i6VYhuXowwr0YyVWYTXWYB3WYwM2YhM2Ywu2Yjt2YBd2Yw/2Yh8GcAAHcQiHcQRDOIZhnMAITqH6
# data iPZHKyZiEiZjCtrQjmnowAx0YiZmYTa60I25mI8FWIhFWIweLEEvlmIZlqMPK9CPlViF1ViDdViP
# data DdiITdiMLdiK7diBXdiNPdiLfRjAARzEIRzGEQzhGIZxAiM4hWqI9kcrJmISJmMK2tCOaejADHRi
# data JmZhNrrQjbmYjwVYiEVYjB4sQS+WYhmWow8r0I+VWIXVWIN1WI8N2IhN2Iwt2Irt2IFd2I092It9
# data GMABHMQhHMYRDOEYhnECIziFai/tj1ZMxCRMxhS0oR3T0IEZ6MRMzMJsdKEbczEfC7AQi7AYPViC
# data XizFMixHH1agHyuxCquxBuuwHhuwEZuwGVuwFduxA7uwG3uwF/swgAM4iEM4jCMYwjEM4wRGcArV
# data f9P+aMVETMJkTEEb2jENHZiBTszELMxGF7oxF/OxAAuxCIvRgyXoxVIsw3L0YQX6sRKrsBprsA7r
# data sQEbsQmbsQVbsR07sAu7sQd7sQ8DOICDOITDOIIhHMMwTmAEp1Dto/3RiomYhMmYgja0Yxo6MAOd
# data mIlZmI0udGMu5mMBFmIRFqMHS9CLpViG5ejDCvRjJVZhNdZgHdZjAzZiEzZjC7ZiO3ZgF3ZjD/Zi
# data HwZwAAdxCIdxBEM4hmGcwAhOoRqm/dGKiZiEyZiCNrRjGjowA52YiVmYjS50Yy7mYwEWYhEWowdL
# data 0IulWIbl6MMK9GMlVmE11mAd1mMDNmITNmMLtmI7dmAXdmMP9mIfBnAAB3EIh3EEQziGYZzACE6h
# data +h/aH62YiEmYjCloQzumoQMz0ImZmIXZ6EI35mI+FmAhFmExerAEvViKZViOPqxAP1ZiFVZjDdZh
# data PTZgIzZhM7ZgK7ZjB3ZhN/ZgL/ZhAAdwEIdwGEcwhGMYxgmM4BSqj2l/tGIiJmEypqAN7ZiGDsxA
# data J2ZiFmajC92Yi/lYgIVYhMXowRL0YimWYTn6sAL9WIk1WIf12ICN2ITN2IKt2I4d2IXd2IO92IcB
# data HMBBHMJhHMEQjmEYJzCCU6j+RXujFRMxCZPRjmnowAx0YiZmYTa60I25mI8FWIhFWIweLEEvlmIZ
# data lqMPK9CPlViF1ViDdViPDdiITdiMLdiK7diBXdiNPdiLfRjAARzEIRzGEQzhGIZxAiM4hWqE9kYr
# data JmISJmMK2tCOaejADHRiJmZhNrrQjbmYjwVYiEVYjB4sQS+WYhmWow8r0I+VWIXVWIN1WI8N2IhN
# data 2Iwt2Irt2IFd2I092It9GMABHMQhHMYRDOEYhnECIziF6hPaH62YiEmYjCloQzumoQMz0ImZmIXZ
# data 6EI35mI+FmAhFmExerAEvViKZViOPqxAP1ZiFVZjDdZhPTZgIzZhM7ZgK7ZjB3ZhN/ZgL/ZhAAdw
# data EIdwGEcwhGMYxgmM4BSq/bQ/WjERkzAZU9CGdkxDB2agEzMxC7PRhW7MxwIsxCIsRg+WoBdLsQzL
# data 0YcV6MdKrMJqrME6rMcGbMQmbMYWbMV27MAu7MYe7MU+DOAADuIQDuMIhnAMwxjBKVRB2hutmIhJ
# data mIwpaEM7pqEDM9CJmZiF2ehCN+ZiPhZgIRZhMXqwBL1YimVYjj6sQD9WYhVWYw3WYT02YCM2YTO2
# data YCu2Ywd2YTf2YC/2YQAHcBCHcBhHMIRhnMAITqEK0e5oxURMwmRMQRvaMQ0dmIFOzMQszEYXujEX
# data 87EAC7EIi9GDJejFUixDH1agHyuxCquxBuuwHhuwEZuwGVuwFTuwC7uxB3uxDwM4gIM4hMM4giEc
# data wzBOYASnUB2gvdGKiZiEyZiCNrRjGjowA52YhdnoQjfmYj4WYCEWYTF6sAS9WIplWI4+rEA/VmIV
# data VmMN1mE9NmAjNmEztmArtmMHdmE39mAv9mEAB3AQh3AYQziGYZzACE6hOkh7oxUTMQmTMQVtaMc0
# data dGAGOjETs9GFbszFfCzAQizCYvRgCXqxFMuwHH1YgX6sxCqsxhqsw3pswEZswmZswVZsxw7swm7s
# data wV7swwAO4CAO4TCOYAjHMIwTGMEpVKO0NyZiEiZjCjoxE7MwG4uwGD3ox0qswmZswVZsxwAO4CAO
# data 4TCOYAjHMIwTGMEpVGPEPVoxEZMwGW1oxzR0YAY6MROzMBtd6MZczMcCLMQiLEYPlqAXS7EMy7EC
# data /ViJVViNNViH9diAjdiEzdiCrdiOHdiF3diDvdiHARzAQRzCYRzBEI5hGCcwglOoDtHeaMVETMJk
# data TEEb2jENHZiBTszELMxGF7oxF/OxAAuxCIvRgyXoxVIsw3L0YQX6sRKrsBprsA7rsQEbsQmbsQVb
# data sR07sAu7sQd7sQ8DOICDOITDOIIhHMMwTmAEp1Adpv3RiomYhMmYgja0Yxo6MAOdmIlZmI0udGMu
# data 5mMBFmIRFqMHS9CLpViG5ejDCvRjJVZhNdZgHdZjAzZiEzZjC7ZiO3ZgF3ZjD/ZiHwZwAAdxCIdx
# data BEM4hmGcwAhOoTpC+6MVEzEJkzEFbWjHNHRgBjoxE7MwG13oxlzMxwIsxCIsRg+WoBdLsQzL0YcV
# data 6MdKrMJqrME6rMcGbMQmbMYWbMV27MAu7MYe7MU+DOAADuIQDuMIhnAMwziBEZxCFab90YqJmITJ
# data mII2tGMaOjADnZiJWZiNLnRjLuZjARZiERajB0vQi6VYhuXowwr0YyVWYTXWYB3WYwM2YhM2Ywu2
# data Yjt2YBd2Yw/2Yh8GcAAHcQiHcQRDOIZhnMAITqEap/3RiomYhMmYgja0Yxo6MAOdmIlZmI0udGMu
# data 5mMBFmIRFqMHS9CLpViG5ejDCvRjJVZhNdZgHdZjAzZiEzZjC7ZiO3ZgF3ZjD/ZiHwZwAAdxCIdx
# data BEM4hmGcwAhOofqU9kcrJmISJmMK2tCOaejADHRiJmZhNrrQjbmYjwVYiEVYjB4sQS+WYhmWow8r
# data 0I+VWIXVWIN1WI8N2IhN2Iwt2Irt2IFd2I092It9GMABHMQhHMYRDOEYhnECIziF6jPaH62YiEmY
# data jCloQzumoQMz0ImZmIXZ6EI35mI+FmAhFmExerAEvViKZViOPqxAP1ZiFVZjDdZhPTZgIzZhM7Zg
# data K7ZjB3ZhN/ZgL/ZhAAdwEIdwGEcwhGMYxgmM4BSqCdofrZiISZiMKWhDO6ahAzPQiZmYhdnoQjfm
# data Yj4WYCEWYTF6sAS9WIplWI4+rEA/VmIVVmMN1mE9NmAjNmEztmArtmMHdmE39mAv9mEAB3AQh3AY
# data RzCEYxjGCYzgFKqjtD9aMRGTMBlT0IZ2TEMHZqATMzELs9GFbszFfCzAQizCYvRgCXqxFMuwHH1Y
# data gX6sxCqsxhqsw3pswEZswmZswVZsxw7swm7swV7swwAO4CAO4TCOYAjHMIwTGMEpVMdof7RiIiZh
# data MqagDe2Yhg7MQCdmYhZmowvdmIv5WICFWITF6MES9GIplmE5+rAC/ViJVViNNViH9diAjdiEzdiC
# data rdiOHdiF3diDvdiHARzAQRzCYRzBEI5hGCcwglOoJml/tGIiJmEypqAN7ZiGDsxAJ2ZiFmajC92Y
# data i/lYgIVYhMXowRL0YimWYTn6sAL9WIlVWI01WIf12ICN2ITN2IKt2I4d2IXd2IO92IcBHMBBHMJh
# data HMEQjmEYJzCCU6gitD9aMRGTMBlT0IZ2TEMHZqATMzELs9GFbszFfCzAQizCYvRgCXqxFMuwHH1Y
# data gX6sxCqsxhqsw3pswEZswmZswVZsxw7swm7swV7swwAO4CAO4TCOYAjHMIwTGMEpVJ/T/mjFREzC
# data ZExBG9oxDR2YgU7MxCzMRhe6MRfzsQALsQiL0YMl6MVSLMNy9GEF+rESq7Aaa7AO67EBG7EJm7EF
# data W7EdO7ALu7EHe7EPAziAgziEwziCIRzDME5gBKdQHaf90YqJmITJmII2tGMaOjADnZiJWZiNLnRj
# data LuZjARZiERajB0vQi6VYhuXowwr0YyVWYTXWYB3WYwM2YhM2Ywu2Yjt2YBd2Yw/2Yh8GcAAHcQiH
# data cQRDOIZhnMAITqE6QfujFRMxCZMxBW1oxzR0YAY6MROzMBtd6MZczMcCLMQiLEYPlqAXS7EMy9GH
# data FejHSqzCaqzBOqzHBmzEJmzGFmzFduzALuzGHuzFPgzgAA7iEA7jCIZwDMM4gRGcQjVF+6MVEzEJ
# data kzEFbWjHNHRgBjoxE7MwG13oxlzMxwIsxCIsRg+WoBdLsQzL0YcV6MdKrMJqrME6rMcGbMQmbMYW
# data bMV27MAu7MYe7MU+DOAADuIQDuMIhnAMwziBEZxC9QXtj1ZMxCRMxhS0oR3T0IEZ6MRMzMJsdKEb
# data czEfC7AYPViCXizFMixHH1agHyuxCquxBuuwHhuwEZuwGVuwFduxA7uwG3uwF/swgAM4iEM4jCMY
# data wjEM4wRGcArVSdoZEzEJkzEFbWjHNHRgBjoxEyOniCtlnj4fJmISJmMK2tCOaejADHRiJmZhNrrQ
# data jbmYjwVYiEVYjB4sQS+W4rBc30Wx0g7aeGkH7YXSDtpLpB20l0o7aC+X+69dKPUQv2KWemgtUg+t
# data HKdQGyf10FqlHtoEqYd2htRDO1PqoU2UemhnSbxrz5N4186WeNcmSbxrL5B41yZLvGsvknjXfkXi
# data XSsXUqNNkXjXzpF410r9G7RzJd61Nol37Vcl3rWXSbxr7RLv2lSJd+08iXftfIl3bZrEu/YKiXft
# data lRLvWofEu3aBxLs2XeJdmyHxrl0k8a69SuLGtejAbQlq1Op/O2QZXvSJZfgXn5w3/NywNfz7T1zP
# data xyj13nMfL/hz9ceu8a5PfLd8ETydz5T86eWMs5bTzlq2nbWcfNZy4lnLlrOWp8JfLk+ctTx21vLI
# data WctDZy0PhP93/XrP2tZ91nLHWcutZy03n7XceNZy/VnLNWctV5217D9r2XfWctlZy96zlj3n1LXw
# data nHzuWWVdZy1nnbXsPGvZcday/azllLOWk85atsryogPhlWbHvohz6etHK75lMZ5t3eieZcTWzutf
# data 6d0XsV2UZTzpPjVpPRJnKIcr7N0y62iksNlry0w1YsNPHY81duTEf7QvEsmM3faPohTvqcmUIw9/
# data bDdM176UeWqy4MiR4LLLTOnq08wt+yKDyV6vPtbHh+NrlOPm8H8//cGBGLO5Nn1dXIal1txfus7R
# data abryxn/ti7S7K9yRoNmn0o8FLNtV+meBubIcDuyLNCTrIwwftsoRQgHppMKb/fNl2wbZVplsj9b1
# data jcPKsV7yPvKvHm497j++8uA9l+yLeFnXKGUelDLF5Oslf5/kC8jX6H0mShLMcvZCOfuytn2RrGRz
# data vd625bD50pTdpvlxtSvDyjrr6Po1CbUvH6tbNqN21qe2B63bVk6o7ziNU5M/l2Nm9VvrT01eeqRj
# data XM2uCZy8bdbRzwtP3r5yonv9Fyu+797kvtnY6LZfpu9aYcRis4z3q4FIeapl3B5vGXea/3pAxasF
# data KvzC5lRDH/G+w/HbLUe7y01L4mvrl3/SnxNcGTbNqI1+vhI0pf0maN7+ZnBGqi77u8PWNjXfXDYr
# data mttBLmHrNYZpvrK/dKxu+QUR01y1wBUO+ePTX+pP2P5hnlzF8ifdO71ZskfS4XBbnFx9XeCDPMu8
# data 6SgYlCuq7jdv1UdUsvyD/ke8lq0OyUUOKcdTE0/tdEhUfHhKLz+5c8b2P+XtlRbX20OHNkfj5/f+
# data t+RO3DTx8M647Xe26eMUHzZvW5ziNGLCuSeV46aJb8l+lq33emfWpsix/nxcr7tT1l22rlP2VOFX
# data /bp2rsNPXxZrzEm/6djynTvzpmtXd/iGYpX+1ET2zodt1xvSFi593ubbvu+edfS9jRt3qnnP5zXX
# data v/zaXyLKnjDva557jFm15vBrp/QZ5u38KKKctx770/rE2tqcWdufmpyzs37d14w1qebwtlPWzoT5
# data N3ik7b4pLT5TjnzzO8td4XZ/x7hVrsWyU9rze7K14N9vbRy3zLSnxp+wTm5wvzMny70sYmmQ8sv0
# data /YofT1NFbn0VpsAzUqtnbk03klI3uC+S6wkfih/PVDO3LzReSi1yf3CdrvnPIrZrZ47KkJfuCj/n
# data 37Bio3vDrS9J+VOTHx7SESRnvDPmhHVJ4jbruMn6jsTNxm3vRHypu/YnLHhqImlnfPpNE7/bsTwy
# data 325aEhMxJcYFv53niN6pedHWat6hMm6a+NWOl4ys4NdS9V1tOBQrrbQs0D03UbbX7/DkxdDyH0b3
# data eG7HqclNhwIR1b3BFj8+02SaLzE0OzuSpJLC1tnW3Wr+8zlH+5Wcd8MOfdVZ3ie9ap75nQ5viuff
# data Io40teimiet2ftunSyzZaVqqI6P40GzHTccydhrU7Y1D6dFWnL9zflDXKf9QR/CbEUv21uXx/VnG
# data rOdPTf5xbNZW3Wa5O2aOm2bGH+3+3nXBJUZZMNVwGKX7LY5HAvEOFV68OUb6GEvl4rzpXqd5TPc5
# data U0+bUmdJP5fQ+nYovDI2PLRrIdFTH93+3c1f9m/m8JFo9P32dbvU4+DYMtvqnNU3Hx5Wuxt3zVK3
# data Pxejav9NxmGZo6wSL5Hk+4lSH1fLnExSSNI+ST2SbvqRUj8XvyvpJRmzA1Wy/scyJ5GU+kOlfvUD
# data pZZL2v+MUl8V35F1h2R5/Fml/l28V9IfZfkmSbdLr9x4sTNa5xujdZ65WfrR794QvaurX9f37I2x
# data Rrmnq17X97clunzn6/sipbdkGRXuVP00junWzHtd3zHpTccshs7f/Hq6HMMlvWDulXIXCtINHW02
# data p/qp9Jdj+yKZD6nxU1nyBMzIMja5Y8K+zxOvlXJ3/sOwLTHXWGrTff+MWGrmty326qOGR0OdeUaW
# data 3MW6E+bo8c9/vWP8F7ML9yzwmbfHPq/Sl/TnylN/1+e+XbFbswy1IM9I3J04L2He7GFl/1Nwet8n
# data Tuh9zMbMPQt9H7YF5Nhx8xyGJdw71dhWvSvTOH9YzbPU5xl/PRB7jfR5o7q99rYs8MVtO78tVnqv
# data /f1q4Z/6dZy4Pr35Quu125e/1q97oJvDr1Xq6P9Ty76IJ27ggEr1yf3cMfqn2RJjp+PjOdO8QHCx
# data 1y6jWtWoo9PjzZMaLTqhHP/s1z3uP4L7Io6vTEeXb9QSHdP6tkhbyLhmeaJl3YWd+yKJ1250X/hq
# data 3Av7ItYr7Klx9frpPT6qrlbhCzbLqMnoeo/UW4Vnbc4y5r7mmTfHMEu/NH5CXaXC8VJq4KLp1jai
# data pWI2O6WGxzY2zlsltfnvE3oMnPLLmHnR9MiVGS016bcbL7/WKMeaIcf6ywk9/jwRqJc+TqXrsbHq
# data Ile09NdG9RO/LiCj2MOvHrNcGF8rLVq00LCO26x6HHMZuoxy3BWYkaqXfzR6elTRuUpyOdExRfa3
# data nR5TdsmYsqdfH3FfxH7Rk+5/RBJrcmWPkYNZMpImX5QbPft/H1SO9/rl3vxk5UTN45ZtntTP3eYT
# data MVvlzqQtM+SzcoNb7/XAaPz2iLsxNcdIGPeoe6U9imRNjmFPTTjqL9su+YJRy3bTEkvtm0f9j/2s
# data X8dfSfQuP63vTPL0Xf61nO37AXP99bK18aBc91VPRmcU03e3XraWBxYbRbL1hYOOZckywqv58bUq
# data o/SsuUSllHookGrMkFF908F9kZLk+O3K8aQ7rl7PCOQulsTXnppcL6W8/U3HMu/U85Y1AX3M0ME4
# data x3179CwiLqvIrY91n5S6S67ekbnRbT6WvOA2Y51XLbhB1tiaZhnH3Xcbl/+P3CuLz/3Z/n2RJPGI
# data mCieFK3icdEiJkgkKjE2qHv+r0d7/rk788/0/EuCn698yr05GJHPTcHI7ZvcPwpOyucPg5P5Fe6f
# data Bo/JZ12wyLAulf5YavVW/2d5cdG5TvHBpmPta9S8S8pMci8Oszbm4JboaP61p/VWfY0qnPn06etV
# data 4aue/uRW3TPYllhrN7jN21dObPmOtf6vEXmJmayQIxauKZ53h9F0dK3nnYi8+Ez6ZZ1lSUN0nZN1
# data Txz8IM8aPdsfD7y6Ynbt+yv+Gklr3Oj+a8TZeH6tPvtbm/8mo2jsseTL9X1zhX+6ZZahj32pTy1y
# data hXdv6V3ZbDzltmyvl7H6BZl/Jj+trpReYE7EbR1PtFpH/2S21q+S2Pn4gH5idm8xXbdy+Wf9idJr
# data 3Bweelpd5Qq/vEUf6ZktCdtNMga/s2V6ThFz0Oxwfbphi7nenqpz8Ybev32LeXt9juvT1i1Nx+ru
# data VKnF85qOrvLM8chM6uAG24W+rxima+zpxwP6/vxcyp66ZPXV6tOtW1a8/jVjjsR6xRYdtTUHmo5N
# data 3Blxq3nWo595P7yrKGLZqK52hW98WuaqW366MuLWV7RNrqj4actWNX/Nq7o3XPG5rsHjW67/14sR
# data j/OGtrhxj0nH3BMHdH84R0bauKM1T1i2/yzncP8Pb1eXy124eJM78dq40XfNRYa+B55oSYuUfDvn
# data s/6n8oqi0R53YJPMOqy135fPxCUJtdcMN47OtL5ns46fWnJf+hWD7/jmv6lnRWr+HKNYZgpyf9be
# data ImP1qckXD+QYq6Kji0OuyHKBmh8TsTqt281HP1tzZ8TyY90fnddv2brM+Npl+goORlo71+ZNP4l/
# data DinHn/t7998s+8+Up+mCAzPlGftX/323LjM8qVmX6T606ECvMRixJL3SeadRZVi21Sy/ul/PxhO2
# data Ow3zaG/MHXJNx0LeNj0z0j1//fLx/r8FndKvWa0ylssZ9vWvIJoPhi6WOpvfvOGyW271pJqjfbTj
# data gJ6bnndgsZFj03fyjdCm/bURjz2nzSz31hmt13shXa+PAvoc5qM1j+8Kpht7g+HBU6e2yvj+pKTb
# data JT36RIx6VsbzayRduUWpqyUdelqpP0l6SdJV/65Uvozv6yR9+keLypbtR/1K/VBcJ2mZpDYpl9ao
# data lP3xGBX6g0V98pRSeyV9IOmvkt6V9LakX0jaKqlW0r9J+qGkzZLe08fZrFRipVIlzUoVStr/nRj1
# data y26LekNM8cSo93dbosdoKYtRB3+tVPXqGLVJlstlebRC5i6blPqxKM+CRIJ1+zuXzKx9xzarduZ2
# data 0w33yRtev3+W9InloWWX/jz9vBr16X/6o8/B5cXzFhj6SVix46seiY+HZCwNzdxmjb5DXBKSucyP
# data Z26bjvlZW3XMZxk/Kzxv+z22U5MzQhL99/5MRlH/j1/RT8i9Eff3Jfq3Lr+yfzr2pa3Dfz0Va/g6
# data k2qShhfIO9LJyakjyvGx9KGF6enGBrcndU3zqcmcUMnlpvlJtfsirh/L038s2aFjZ48cOfPHzxoR
# data 96JhPTI+3rbAcMkRXjiS23Zz9Fj/PGKXMsnpy+RIe4IJ46YE69Ea39syL9VxdHLyPTnXnv7spZfL
# data /h7nEok2jylL9ntL1n8WOF1e1/iw1CiwTUfo5+6E8cSEhNFec5Y8eScnm6Ts3gBxekGNxOl5Ooa3
# data mtNnbq/f7fi6Ob1+d/LXT07mHnF0rjL00XOOqM7YpbO3v5bzlQ/1PZ7r29W25rV9kfKFntQlzRvc
# data X5EyvUduMK4xGlN1j3Vy8o9HkrYn1s7+yflbZ9WfnLzkyOpPlhj7g9Z669KTkyVH9NzsvtdNl3s+
# data +Wm097DWx8t1nJy8W7aYwndu1nWLP1rzvVWfPLFL7sYl+qk5Ke/2p0cGGYMWWrdvkPG5SM5cfUSP
# data FBnD0/1o1mZ11YiMnyNPzhrvS3jKbbtJ5vJz75e7OvhkrpQuPuKXPrrmuheGTZff/Inp8gNBvfZ9
# data ebc82K8W/alf97w9gava9PigxxZXuEFG9MY503X4/eHY6Dg0Z/PpccgVvnDzl+PQLJk9+ebovuzk
# data 5KNHpvtp8+ai5a5PlZSyXDgdm0me30iv9lXPycnsI9M9m/o07Jc7Z+g+TMfBe4f1+X02c8RaYDaS
# data IqZ0+8LjgUULIwG1UIU/lBolb5Xx7psySi+wXfe53ImEo5+t2+DWrWU5sor+zhXeKiUn6iVVfe6O
# data uHV/7ApnbdGxLGd7QEfzgydfHLYaM58/ORk47F8ev6d5VKmZW3Ol/rn624SAvntqwSG5N09NXL9T
# data 352nJsp2Khn1r9k53dbth82Op46l71RX3TSxo+X0fbtporllyQ795i6llp+ctB92dur++eSk7bBu
# data 5W9LzTyOJYaOHnO9J/XkZPPhdImg5KAptTd4fbTk7Yd1pPxOZszZjht4tk7KW/d0DOpzXLNziTyn
# data dockrx4LdEw45F1Bj/wnJzcdXvPaNcbfg9PP2vXRZ23okH7W9NHth/WzNnalftb6gzPGTTP0s1M1
# data Mv0kJkXPfc9OeYqiJTw6sqXFCnXLXKifgH2RjoslfVPPxb4v90sdlhJrFhq6Rz856Tp8g7HQmI7Q
# data rx3WETodMX9pk/HrLj1ayyj09QWe6a17D5hNC6U1fvFFrhzXe2V69J5scOu7Nb1v3bLpCHts8/T+
# data DWf2v+TwjHrZ/wLZJ/zslN4/Q/afUd8Y3X/qkN5fZngXT0dw8SGXng+Tu/uQjubnzorgZ6NxKhFz
# data tz7HrKM9nu+758hZ9h9aYOhryT6kY/qJzUWGKdx6XO9dpp+FkjRfZpu5foGUyDhk0d9Wpck8+Al1
# data hXz+QNKLT7m/Lv3e5xKDb0oMLpXnpOlBST/Y5I47lnxFxL3U+EDe5fR3FSnRb9lWbP5AZmU3GwVy
# data xJjoOXM2m7fqnDuau0G2J9ZYl+o9DkhfV3yt9HUJ0qNdpGcO1tp6Qx/FKfsMRpQ6OemI7uXYHO0j
# data pS99RXpI/Q2KulxlrAw3xCwwUnbPN1wRS7F1t3l+Qq08v4f021SzkfPp7CflmHIPlbxbzaq1bF8m
# data s6FEuYKJpbPGS2dsdFtqv+f9jzZ9vuWb/xlRfstWHWn6/V+Fv7H5jmjchaK5pZsnvdZr1dWjUuOu
# data pdPf5h3boI9g3b5aRiJTOO74YGdGm3X73FdSpK/+21hjZ8K2+cb1ch/M4dePx12auPf25f5PMzer
# data y9sM/c5s2XaDRJnNeXLSesi6XfecVrn66RnIgL7COy+MWDJ0r9Hg13NL3SO410qkljSmWm7Y5LbL
# data M7fxdV2/BYZd6pkfrecP/POjvbl+TobG5C3j/pfOzLvNm83bXjoTL6f89xovHau7OcGnvzc84Z8h
# data 71Ihi3re547benLyxrGTkwve3hp9/m42dE9rG8tty4s+YZ4x/fx1p62Qp2vlftPShKM1T77+iX57
# data mo5N65gp+hb/0o7T0XnTxPYdOvob5i2PWBJ1/J+c3DY2HftFcn9mnNBzymd3yMiUlh599ja4vy+z
# data ulh5Zzs5OTya0mm6NvZozXe79pdLHfS1/XM0t037jTHztgUpDrn/N04px2hglREr732WsLwZOEYC
# data 8sYlvV7FTrlLXavkKizh/5D1n/Vblzbtl3FdrZI1OyL63IEdoWDi1vjo+ZpHvW/KuDajQI469/Os
# data XRVtN+jZ61bdR28bjbRpvzI299XrU3S7x0y1ts03ErbdEb2Sjs/Nl86snbV3xfKkDw/qN5uCO43G
# data 6HcjJyeTx/ZGMmrU5adHyd/t/7xfl7jD0FtL5d15PGBaeiQ4HTf6aM9/3jqurIl7e5cnfjh4q7r8
# data D9HI0T3qdOQcHLVe+7P9U9GjXB89yq1ylAk5yqfBpyYGdny5/sbo9x1/2WFa2rv/vVs3yPvgezJT
# data P7n/3bwn3THBd6Pz6ZOTC0eLdn1wIMaUOM8czphqPe6ffCrh5OSPd/8++s2X9Fi6JVKbJb7X//4t
# data 1iWN6taeCPwHeeuoPzrSrt5iunJjjemK9z+OzXCF79rSGv127eRk5OD09twtEp0Pxmb8WsaElWFT
# data jJw3fuWxU9+5xLPi1cTdGevcRkz4U2nTGydmtOg7XjzaelStvvGYucW263p9HwrVlfI0rLNl6ui/
# data dHS+78I3Z6Tq5dtHY41Am5o/+2pz2cyh+b4VbSsnetcr2RZzIv6FmPDoVG/b2rZS2yfBNa8m6bXh
# data 38t5BvpPTn6wa/bVob26Rpd438pRey/zPL1CzuGO3fZBUcqw6bp/BTvGC2ZfFpg+zyWjZdHvNDau
# data 0Mc3ybqN7pgT1mtiwm9NWTt1Ky/06m9GdNkd8q483K/H9hsnfvmaQ+7gq/p7Bcemie2vla7YLHua
# data a7cZH0Y8588Yn6tiwpu/UJ3yZI2bLDOO9m5wL7+1P2ZR6t41tynpnatfajS+75Zzbpy79Lj7g8jy
# data 8x1yDd4vijpnnrA06rr8anyuaY3NIn3hpoOW7TaZg5rMsUd7v/uH5Y7+wmht78xNlXP6pD3CB/X1
# data zvVaavV3GJbtcbW3SWQk6F8sEvZGEv23GfnLVbjZn7RIhX/ll3FljVX6PP3t9pzLnh1+yWgK1htd
# data wbif7A+mfStGDXRZ1G6Z+/9hg1Ltj8h7geTbNyqVKct/fVLeGWRbtrwfOL8foy6R5JB8lZS9554Y
# data tcyn1Iy3LOqolHvue0qtlZQk228Qc2XbgSeUeln8T/FxSUskfS7biqT82+KP/sOiPpR135HlF70x
# data apXoFu2yrk3SzyT9uFyp8yX9So7TK7ZKWvy4UmvWK3WhpJdl+WeSfirpLSnfKqmF/X8sqV3/35tf
# data b1Z1kkokFUv6YKFSl4pxkvT3h3Hbty9/4EOXMeN5S/ipyIytpqO939HP9vQsv9f30nKZRe+M3z6/
# data U4/w+ptuz85fy3tNza3P50lbuOS58M71xpwwz5mOW5kZHmyWeYQue+PEfa/q5Ut96qrb+i3bf5Fz
# data 695MQ8eCnhd+bVh/g9K73iWRPmOxPv9Ncn7l+EO/1EbmSTHh3cefdr+6fPSjjv5d4+bZvx1KiJaX
# data nlbqfbp+MSdind/S/fwBU1C384fGJ9FZ1jclDu59euaJGalx9dYXLOHzI9Zt0T7r2h05cR+at++N
# data JDXOPBG3JK52LNjXqb/9lfhpLTSaj2XenTAcv32u7x+7jEhaoylTH23m0d6Ndy3/bCitc+Nrv8rJ
# data Hrr84Cfl31ihy668NdUwfd18ImHByoNz7BLDB+6OpEbjOv92uXbXJnnKZkz8anTGjLhRy8xVUtMZ
# data B15uVqkx4a3HdSmL3O8iY7Eu9an0kaE1wVXGy80x4ZuP6zuRnTdzvEvpnqhd3u1/198RXBaxrDBl
# data dgUtGV8NxGZcFoi58uTk+W8voT9rDE33g+pqb0DNs2RsfCGuf0HexldD3pjwL+WIwYCeDdxiPPvJ
# data ldEe7pPgFXnqyum+bouc4b/6M9bpHmAqlOjo77fnxcyzR49rHFCO/+z/al6jTefyD8xw/LH/g4jV
# data r+cc+0ONjl2DY16937As/3Yw+XaXzI4X655O9nu9f3F0zE85oH9r/bX+jtm6searw2p325PX/Xz1
# data Z49mz3pwjnLlzFbea83qpUeVOvwdpbokvSXpwVKlfi4Gy5SyZPywv8O40dj4010rTKmx22QO8MuB
# data ouPu395aYMyXXsonb+lPG28eVTf9fsJ4xS5rbg/pXsv1SotX4nSd/ub5N/5XjmWu2iNzBXOt/oX1
# data kYCuW2Uo1oh3PDT4m7zp6/0w9EyOp9+ue+67Tk62hn65wrbUIn3QvkjlC0VLPnfP/sszodnq5ysc
# data 8ia10a2/2YsLLzu+J1JRsCdS6fzqsthlN/fvifidNbeuuvT5nBvenzvXdazlGyq9Y/e9ObU5S4Zk
# data 7nfUVbTs04aZCUe7XYORBnsg0uJa9mmS+mVOwtGknJbdKs2U9n6ky65OWBqKIzO765Z37I5Jcy9L
# data GLWogshMu1p4Y+CnbU/lnm/43F9Mdsk7rfWjihXTv1Z/Mdl9JMd2d87dN1+n57Vd5q3P56jP/r7Z
# data cjSn8GtGWuZbRr7bFZlZZvfp2HZ2viVP10UBy1F/oSlzImg34motL5iWfjE5dCRuu94WH7Bsm95q
# data WmgKXGN8HDTd8Et5V/t74N2gzKcbY+etziuI3rdrQkmdM8ZjZ5iuiP6qOHH8Gyo167IvJo8feUXm
# data +955KjXF+GJy4sjK8KlrtngOersPXNIU85AeaZYEFq7TZaRnuD/7spebLbX3PPTKsbqchofO9+TK
# data uH9H9PN5zy3y2S+ft9z6pHuD2/zCDM8qIy78zOfx0fFpRbNlu3nbHu/542tnJ/bftCLxythtN+X+
# data o8jnniN35b+PnJzcuCvH+HPQtGDTxNLmOV614MaJxc2r1j3fee9jL3cuzUuSq/hi8tjhsjan3Mtr
# data zuzZfWSWPGff2nWvV6XfOJHSLDWd+1HEVqNrfk/go0iK05S+afK211Yuf/vYyM6rZHT9YtIjbXJL
# data wDw3Md3dL6NF+s0Bk9My3mU21aQaqtYyPtc8N3cg4knV7Td0+KNIqVP6gnI9A/3+xB93mq4bDJpU
# data jFJ7H4n24y8uSlCvf1upwe/EqKz1MerYNWa1omz6d7o/PabUTRal7rpJqf8qUmrTYrNqSE9QLbJt
# data sWy7SNL5kt6SZys6swjfG3kvuD7aZl9M/uBwvFHV+dhtMkpL7Z/ZGXf11ye27JSaxujf0UzX6Vp9
# data MVl9+EjwIfZ4VPYIda69be3t+rd+vdfDO+sipefra9JXJPuqVW2Wo7/7zl8PKJP+jf/0UbyHg8EF
# data xmfBTZ3f5Fi5h5+WlqsIFJJ3RfPlgTuiI3+eoecpEjGHe+Us1+20G4v1/MCqj2YKR059FvyvSEnq
# data izl5/fFybkttvNzfuNplK3R/vtEdX5sT/Z73H8sT+yWucszbZcSzSkQaOZF05zsyH/6vUxnDCduz
# data jDsjC5PkfI+bT5gillGr6Qt5ow21PeyN35pkzHhBzn+ovm3GNqvkvpg8fEh//zrXZKlPlZqFDjll
# data 9tRliovmhg8lteln6t3gP5a/u9e8Pf5o7/dMS8y15u0rlsd8uGs8fvav95qujbvq6xP9O9T8Kw1z
# data 7XhQ/6KcUDsZ1N99XLpjxhVp+2VcuePmSJrHlPmbEf19040TO3Z8+V3RpokfRL8h2TSxf4e8cXap
# data 3TvWKbX6EaX+LvEReUiphdLOf5d1GZL/aJ7MMWR58GGl9Pgo6byYrocNS7upfV8kpTH25W1uWWe2
# data tlty75F32C/kHfyLycLDaaUxqkv/fZ3zF58k23/xidn53HCMvTao1Df+dempq02Hj506mChlWqVM
# data XG78ivhbfe6N8kQ+nWMOxK74R5G5LeWWslvU7oOLzCok6eC3Y1Sz/ju+3IQVPnfCrRvdcy/Z4N4z
# data 2zT6sikv6X/v0y3lu3SSfbr1Pr+dsWLGrfroc33f7kyQkvPbrNKyuqe76tCpyd2n4laY5m10X1Jm
# data fftHsl+17Nck+xlSv4cl3xNUu01Svqi47JZHr0xQla3O35pbzK9XSh8++9ak/A3uCvf7karFpnTz
# data uMn0x0jV+RfvTkm9837TCfO8Oz0p82R24579V2vm7J6fhMyqUtLbIafL0qrrminHv0aS2WcOh2OG
# data F87pz/HFhLtN/gXJ/Zt9pnC38jtm96eYXzDFTFQ8YArfZPK/kbTMuqzxaMOyN482rXTsVnY5jqRb
# data PnUvc/62PscWyD32/gO5x9Y9XpNj3Z1iXJiv5t987NupFe6tOecP3nzs4Xm1ORcPnifvRddELrRv
# data yTm/P3F6WTnflr3K9gf/fIl59BsxmZELCp7Jydx9p+18439kbnTKeVjuQ29Y/2+IKPXPXfq/G1Sx
# data uD9SkVqbY+63LLY4v5jc1FV/Sdktiw5EVj5t5Nyes9Ji7ItYN2+Scc/6/FPuiETKFTM+d2+PqIKL
# data Oi8vezsUeS55nv5t8YvJaw8ldc4cT54ZDsbOuz66JiO6JnZmUNbcHF2TJmssEdNrnwXj5uVF11xy
# data yNF55fyZ43EzZf0N7wcX5MXOK4r2A+cdSpEteu1QMC0vjrUxh6yd8+bvD6bmWVhzfMzRmS1HsESP
# data 0Bace2bL2Ji188b548GUPDNrRsa8bRedyQ2NOdsuPJP755iurXlmTfCyReY9Ty1K2S3Hu1fPkH8Y
# data fEs62RyPxBNpdLU8V5ICknZJ2iGpSdI2SYsOTMpdy1qRtVJdvi8y7NdzhuGap+RzqDGiP1s/d6va
# data 4+6lK07I82KqvcJ3RedS6WfN0V/mfz3uNCekxwzKSHv5eNB+lanflHlIegZnQG01z9OjypYxPYsz
# data kdsgueGAWe64zpVLbo/kbo7mSiX3vuTyorkHJfcXyd0Rzd0nuR7JrYrmiiT3dmDfVecNqstN823u
# data 9qB53uLollvHstrM1y71qUVH+8eDCbdvckeCpsvN88eCj5Uodf0WeRfZodTmF5W6V679tc1K3SGW
# data 3yfvQr+1GPY3k/P0vb19VO26IDqzkv5+NNCZxHLOaGPneSxnj5Z1JrJ87aircwbLzlGVlbLbZE96
# data 22Sfkvi99d+VWifHL5G0WtK3JBVxvoI3L46e7yujzl0XsX+SnPtClmfIuc9n2SLnns3yyYNlnbNY
# data jhx0dc5k+dOD//vc6XKeBZKulDRP0lclpUi68Jzz//Pgl+cPHPzy/H8++OX5ew5+ef7fn3X+jrPO
# data /8Y55//4WzIdkDQg6S+S3pP0B0ldkrJ+G2skXlYYsVyW0Gk1st52SOu9IO/xRwMm+2Qw67ezDMs5
# data W7ec2Vom+8bfrtI2ue+OWObqbeUHUzpNmednHOsv49z+xTHKbDz+W6sxs83ms3Xq7xJiWsvebhpf
# data Y/rPNy5ecMvgFbf+2XVB2BSzOHCPz7vwpv6YJf8WUS7TPNMN64wLI6aViW3xC6/tjxm3mlXat90x
# data C80Ra/7FewovtYxbYx9xXxSxlj501ez+CyMzSh+9aqY4M9scPhF3/1WmwLp0c/88Q82PjVizTdd8
# data MfnwwT8ESzPi++/xqYV/Dzw6z6TPZP/P4IMZvdF17wa88yaCat4fgtWFpmu6ZR61WZ7L8C2XGV8x
# data zD65E8bL486Y/jcSFsQNmuxq/kLPEs8NHnn+fqi/a2z35/j0N5lv+P0+/XvXkfSZ/V0LE/rVeJn5
# data ozcS0i2DjeM1VmU3G18bviPPPG+6ra442Pvm7Wdylx6seXNfxPm8ftfRv4y5ZySMlybcI/d/+rk9
# data 7+Bg26ozOevBxugvuh3jM2aP9d905ihTB6rass/kJg6E5T3VbDXNfzei/E6P2X6DpynoN45J3x5j
# data /Uw+46xh+SyxmuytwZUTG3zHo58m+yfBnE+TfJ8FF5451t/kvWx/4Moz+fck/69A2pn87w/oX4BT
# data z+R/J/n+wKVn8jv0+2Bg7pn8ryX/biDlTP7nku8OXHQm/6LkuwIXnMn/u+TbA8ruDiYZOcGLi5Wa
# data JWmhM0b95V6JaUlPSnpE0v2SfnOPUk88qNRQo1KXS36OpFn36r42fLPFmHv73JWz5H3zKXdLzhXv
# data z9exlm5feFkgfW5M+qV7T/dkdx/o7rzeGLZ9MRl3oL7tmZzz9+yLZPt7bBG3Lvc/e0/3mjlSsw/7
# data zZmfBW3GP+VdqCXH/L7ZZ8q0p0cCEiGbd0ld3pb0w3ui518ZazzbOtt4Jce85/yI6eu61L5IwRb9
# data txitCdbxujiVdvqZ+nMoS84b+/4PpWzmm5U5jt0W4/blR/qTd1Wt0L8D23+px4Mfrjguo4TtjY3u
# data mNofRMcIc+0zK/R39/oztrZSPuOin/G1txsrl88cvNHYOWwx9gSvlLq+uyeZWnQHl/j0dyT29NH+
# data HTkH9qwwbMYvZG42z2daYl8YCfxm1CLxZpo9tNe0NSYahckHCjpftv0iR4Wr/C/77PIkVPrnxqnx
# data zf4OeQfs3Ruz1RItp+QOPRHoGLfM/n3AvDU2uu6YvGeXyrrY2e0By9a46LoxWfeArIufHb93VZ6V
# data lv9Y1n4zEEuZH0muIBBHrlJyeYF4chWSywnEMWI9IbkbJDc9Yj0aan5T/5Vq8t5leQkcuSRU9ObN
# data Z3L3hexv3ngmd3coJE9SHLmCUGvb9WdyuSFf23VncjkhV1vmmdzXQvq3gRU7M40dOZfs+Qr3do1E
# data zIV7kyMx0kPtM9+WPqtf7np0+e70+P6XL7UZr0kbSxwu0nd6zdz49KS99rz9l8XPc06PSaGatq/m
# data nc5Z5RzW3ZlGNNbOtN/0X+plyruS2n3tVTHqeZl3LJCY+2yVUmlieNV0Oi7phKQpSYslmSWdknfA
# data E5ImJYUlHZQ0IukZSU8V6biNrEyUiOuruVj/perJz91xRqqRIBF7avInJ/U3RBajcTRuhvRQu4qM
# data qcljR2KNLctT98REfzeemmw9Mtj5+JxLjZdzEt6fftoigV+OLzKZFkzsWb3w00DT3Cwp9eGRypxZ
# data 0m9fH93nxSNZnSb7guHpfi5pdqB/NHihRLF5PBxrPtq74RVD95Vyxui+2Ue8nXdFHK367L+T48TJ
# data cabPvV7eqj+UqDJZQ+9bl961/ON+Zdfz0Kr0GHWeJD3/ijdqjEuNREP/VvS8X/flR/0bpe950j01
# data +fGR5l1PRr8tm5qMkesqkycxY4/JuMaI2MxLT01+51RH275I70uvGMfdK+WemBNeWh43qOdNul7X
# data RP8CIsswG405d7w/12dyTj/xDc9/7r7aMC/9VY4umxctazuif2l4yeg6q1Xvy9fvYK+Mxs+ocOt3
# data WBmR55qet0pp95EYucdx/3hlVMWatjpkzdRhR5uef+6SOD/Yf5vUcIGh/wrWfkpaR945zdblRkrE
# data tNF+9fGA4+pZgVy5Qkf0usqO9HYuzzMvfdIdO9zab0o7b3hZnmmp/ov1qcmqwybD2XZN9G+YTpyc
# data /g3VzuxTXf15QJc5eVjOleKPljlwUv8V7VC/vvefynu/f3lQ4mCxocu1HNa/E4zNOfSt2PCk2Z7+
# data n4F7F/0p8KvxDLMp/Z09p0eXqUmH3IldZ0aXqUm75N88M7pMTaZI/rUzo8vUZJLkXw5ULHopcMmZ
# data dXGybmvg4jP5k3Lu5wPJMlOabtdj/Dcb6oPJxovyzPz0bqWek/SIpJskJS+MUUvFWv33yTKHfOUu
# data mbdJekbS9yU9Iul+SXfddbpfv9R4rnU6hn4YjaFKv/mai40L5C1D/72bI319QI/305H0u8O6T1xx
# data pgV2HHZ15uVNL//tUFJbZU7V7ndtVxu/ktHkBp9pqY6FnBWPGM2G/uVio7tJImL6O8Uinrnsw/qZ
# data K/iHfuZ0NB07JH1jv29OvERe9BjRyFt06+USX8um4+uGj964JN08mHPc/NlH8Z9+MDo3Lv36wUNz
# data v33p1emXD16ZvzD6JFZIjf58KClTXfm9uyyvz+6b/a5OdfJO+4wky+t3SUTqti4/5HxTzV9SZh2+
# data JO/7tunYefiQjoXt/bOj0XJR3hey/tPo3w91ymjwUv9/BP8l5zyyZ3Zey2VxtNO2Q7p3u9x4K2i6
# data bsbVf+8flrY5ue/UiXcKpb+StECS/1sxKlmnaln3rFKXrp0e2/VMrbFV/1LcuyXOp7+9/daW86Ku
# data 2nJq8m+fF/wfnL0JWFPX9ii+TwZIEASHWhxqAziggKI44FCFEI4Mtiraaq1tQUBDRaGgXrRWgyOK
# data AwpVMKiIQxEUiDgQEfG29l5vh9vE2l6cKm1JTsIkWDAHUPivtXPs9ff+3/ve+17rYu+19z57XHsN
# data ewrMVM1rG1RMR+2n3qwCaxXca9t4Dc+12zq9ITaOxg759An3mF/2mkBJzWr9Y36RgJFmf8DCBIxv
# data wq+C6FcBn96FrwKFmPamWjzzIGBNTQWAjRAwM9iVj3l3AfsV7MrHvJuA1YJ9+piX0Bzf+bQEcnw+
# data 0B7zVROW3C5g12nJloGYLubTI5CuTogppTG1NCbp0z0QYxBiCmnMLRqzLeZziLkuxOTQmEs05mBM
# data MsScF2IymrD1BQKmoXXIFbCN9Ku99CttzLvcy7tHz8GWxHSbBGwFTZeM6Z7OXBDMvbx/9BwsSUwX
# data LWBRNN0imu70Aj8Ox2VVpwOLoSpays0YT/h6ppB+Ov3aX8Am0q+97aXE9IV0CiFmFE03UMCG03TO
# data NN3aGHp2WIjpD33fE273OzcpdM/Dscy7MRZztxBKIEWn4O9qVOhsNMX9mP+YO4TQ1kZv/Z+CvwFS
# data tGGKp89j/mFuFUJ/bUyrahH8tY1hVU2C/06je1WD4P++0aK3CP5/NFbqzYL/ZmOGvl7wX2tcov9d
# data 8F+CUusEf2ljge5XgZcUNeJu9H3NAwEvoPgdTS2ttznmM/Mvwlc5kNtdwb8fcrsj+DOgDQbahu8/
# data jTP/KIRugtQ/CP71kPo7wZ8Mqf+FqZ8NZN42/1MIXQGpvxH80ZD6a8G/FFL/naZewkwx3xRC34G2
# data 3xD8YdD264JfCW2/JvhnQo6Vgn8K5HhF8PtDjpdojucZF/NFIXQUpCgX/ApIUUpb3z/muemCEDoQ
# data yikR/H2hnHOCXwblfCn4RZDLGcH/vEGhO0XLUfe7ZzophD5tCKo4IfR0UwP29E5NvoDXA77ZeFTA
# data HgL2N+MRAfsFsGTjF+F2rvnvBgeUsqP87RwqPUvI/asGRzZQv0/ArtPz1gsMewSd9bltL4ztW0b5
# data pBlDxT4hj3aEfwkSP0iQdi1QgntNJasK/elOEdXkt7j+++EqVgl6nDuUWdsga9OIXBpFMgYkNfGU
# data 8Rrf57Y9DSiHp1HZvb2B138q6EE7IbzMmCTUfn1Dln411L2ASwx/ycXxjsY1o8OkSq6SvcV5sIc4
# data B5CyzKgc7ttRInIewG0hIR4AQwDWA+4IrgOAFOClfwSEd0YRwgM8Hyki2lhCfgf3O8Bvg+u3nJBS
# data cI8DfhRgN0Aa4BvATQGYD/6PwV0C4A3+/gDj0Q/QMEJEXgP3082EfAX+9gWEPAE4Dv46cH8F2AT+
# data H8H9FmAp+MdDeZ/CN6cA14DrDPhO8KdjWoDq+QQUZkKGziPklpeIaMCdDOH+AIcB9wB3GMDrAGrA
# data ZeCKAXrgu+mAPwG3AcAEUAfwAOAXAIuniHwL7jcA/wD/FXB1AOcBigHOAGgg/DC4BwH2A+wD2Cu4
# data GoBNAJ8CeG8k5BnUSzzfDqJVdv3FkXVhd5SDbtUgflPD5vuI7xGFlMrtLGHUt1odKP3ZsU10d/Yd
# data 0GW9C/8chiuUN5Qmuls8g/0766Q4rlTXbjaCXLuIYdsifNlu1bz2jX9j2T7PBvrgfZZpLHMI9DLr
# data 9+z6SObobvZ6qKb1gOaMUmQgY5D+v+wWv27X/iWu8xr+42gyktz4ocAPrY7sfKDIr6wz3H3AEinw
# data OVcrYtHqAy3ESvI2DisYDJzIyiiOc5Vtw12P1j7msw5K2E6V/NmlIUv5SdRKOG3VhA6g50rfZ2e5
# data owYzxLpEL2+8JbnLV56z387cXLYYLA6SfZBjJjn7/mZcxw1OO9nmL7p7Ue7rUssELGkQMbPbV5XZ
# data aymFL+LLSLd8jIZ7OkQ0dsjD9qFiD6zVXuuCBhmzpf29MlVkJYtWe0gk2uu42yTOZkPj7jF45kQu
# data blP1mVn3ZMzvxqVp18c+Nh5NE7UlM/+6KB9zrzZrujjgHxyrmxIunrRB1Tdjd9oIXpwo4ZlhlW0i
# data V7HxvJIxMt5yg6hRQ8STghNlGRDvvDsNU3zAe7uhHjS7/d0yWYZ4EsaQUfa4SEEfc3J1MnwAupzY
# data Mwhq/AvYmE+NaDOUcaI8e9j3Flz/EwvYPwBrAX0aMaSHGxZcIao3o/3mzfqiHLKMAt3th++//378
# data O0B3ALGRhES9KSIswJ3hIpL0NiER4I6OIOSzcKB3AKcDhCTj6iN7p3wN2A29tvIe5F2T2DGl3hQv
# data Aty5Zgw7gY54EJ5gaA2SR5UnVyMdO7AD2X3lb7AZoIlPM8bO26JSTV0e2QK9ns8GBrh+tx90Zue2
# data MLFLm5sz7sYOrPmdfcq6frcXwn0r3o+QnQ+gt1Ex72ILaQwiPu6gLfuIJ4vaNEr/6Yt5T0W/jJG8
# data eNihNCnP+JYonxjpvSCwilzofAmHMhOn3uKCI1OGH1X+Wat86pp6XDn33qzIs91iL+VTt5QP+oi6
# data B6xYzHv5D8kYq2kYpk0rSca6yAwzgCIGZ2jT+mmyk0fpSz/9iZsKIR3c+TeudGzc4nBnhnpIRoNG
# data m3YqWdoml+DMmtcq7gPzaoM/Gw41fs8ykR0Z2Zc9GDroHtgOdCahnXyuWzymT1vvjKq23tnzGu7J
# data OSPx8kqOG4rWXCHny97jsHxHw3S1eFI/pBxoHVCHb1Ub8xdtyQyLeYXif8Yv5X0U/dLCdf3sVDUM
# data a2SP+YbLYL+G8T++kyHvv37ViHTwcJiIzI0SkbeBDtTgfzOMEDlA62Ux25etKH+dJSOHpcXpbvkx
# data RnndAPb9NE9fxjDa19u4dBhYVr4dRmnbbfEnrEujWIqru7dnDkgbKNwnkoN1o2C7bZVPiIeX+yml
# data 1DAAaqEYO9ogHzvSMDDCi1ozG1XdthtPAspbq//wlRs1Y9xgjq2feOeidGyf2odp94d9z/3u6wDh
# data Epx7rV2i3LF/GqBMERPwiYqZLOJvzy3lxDzzxr+5q+F0XSREyroCxTlVDEjr1rlB+WlPCryH1M5S
# data S8a9/tA+PiflbKjsYeowebfDfA8W1435kG7bhBp5twzwbtuvLW50NbeRg5htaMdIWWd2XNog/ahk
# data lP8THdzudtvYJ1MuitUB/CD/oY4OP3fbJj4Rqxfyo/xxF4uZzHEOra3iOp8A46q0zIqStM8qBs8j
# data o7aoXpsq9tQP9oZSWlrcK8RTQsc9Mw6EmKCnXu5bVB/+Fftri0InnsKGPjP6sLK6imEVHQe3dNY6
# data IX96mj4gQDXEPr6+WhzbmeLJZRwzGXyrSriJx8BWBmjNx3l73d8F5m0izFW8X5vXK227TnDO5vQq
# data 0vx1OGO7bSta/jtjUy9LIKS2RayWsp5pAXx//yFS0V2iwJ0CplTBOnlOgPilLRKWyRWnTfdpMyrT
# data fNSYbqi08edLvtaHmILx77aFtTBa3O2uM87w/vXhTC9xt4Q84KZeJm3XxWCFZruwpG2omGENfLTH
# data wLA0oIPpLQOou7Hlti6HT5ywjZ5AyOHTJqSC73qKC431bnFS4GqHf1C37fINOeg5zZwsYqPqCUf8
# data 2gyOYXet73ukqRq4lDmEHALYDjAFYDbQR9wcO22TtCBd37eXDCcjnEa78czsAXpGMTC6tfpUm7/D
# data x107n19vk7vKa78b4h9wqls681LjQ1dRrWO3JM7CEUWjwEOBLoDWBrKZ5SKWGUUUuK5AfP5mJGOc
# data axy95F7HleuMoeF96HpCt21nC/FebcSR9W95zVttDAqXtvUh9hgn72jjW+H4hkO3rQCs7feN0+kN
# data sG6wvalOaXSkPfm28RHvlpVH78rOMTziB2rs92aDDWGQr6SlwHtmbRD4epoLvKfWjgyXdJSniHJ7
# data bTt7NRV4qiPi2T9TjyrHPgJOxeC4X2sOZyVtQ0m37UpzMItnPrpt5c3ycUOMslxJx6WUpFYC1vjK
# data 3gyd/BjW/E4z493H6JPmP+M+zE+H2lt83ARJndzH1SgfJzEyowPZPshvtzmV4N1OceNOMTMlhB/h
# data +yn3ps+Te1t8trSvLoPee7SaPGIJ+RGAwHj0gvu12u1ypnKqcV5rb8DX0QY+w3/O07Dl2Up/w5yn
# data 7uCOA1cG7iijyMvAZyn6V4Q8dROFPM2XGPi9bqJusaj/+weVrz/K4nMUEXrSoYk6xH+h8AQfAd9h
# data RZQO05O2DAbSisUdyvnuQKGjmonCrZp4/cwxXj9xuP/mFJmndH1I0gJ18rmbVJJnI0bg+t7LHbdu
# data 27dNL3fcSA1Z6EgmDRLBHOvLSpGK+w3177U97P0FfBLWAfq11/Zz73YlY1AMSa7+mVd7/MKrJxwF
# data GeD2CPfy27mfof9+4eOYbZDGfUgTh2ty1ZZkoGvtdUZRzyVfdgC+I0sL08mg7IHNUuCXyJ92NgEF
# data 65Orlww+rpRQrhozffDYtnsffBgzY7BP8z1G0WrfL6T3iswaMT2B/4emD3Ufaz4NR9qKawrSJVG7
# data a0wMlhsY1GOr1idSa6bbtgis7U+oPXXa4wmnFkIjIHQFDa30qOfihdBZEBpLQ2s97nExQugkCP2Y
# data hj73+Df3kRDqDaHLaKj3hK+5pULocAhdQkPnTqjkFguh/SH0XRqaNuECt1AIlUHoAlrv6TGF3Hwh
# data 9DlYke/QtN9POMLNFUKfQmgEDW2asJcLF0LNEDrHXofgdC5UCH0IoSE0NCx4PacUQg0QGmSvQ/Aq
# data bpYQ+g+wQmcK/ptghU4X/NcgdSCtW0TMIm6qEFoKKSYL/iJIEUDzux0cwk0QQo9D6HgaygcHcrjX
# data dL03Wu9L7TmmIyqmx9bK23eSA6vBOuQYRRdXpCLknddE5CC4/uCOgXk0BNxEwCXgfghuy0AReQfc
# data WnBng/sVuA8g3XlwN30ENhC4EgjXgNsRQsgn4JrBXQTuf8CdBe5tcL3B1YN7CaAMoGuAiBSAqwWo
# data Bf9ecL8CtxRgaDju1Eqx5s8WLeixZfMSdn7V6/Me88s0APQkxbICvOPTpRrHMpMD0gboFSzu3Yo8
# data USMAHtSYpXPwDKb+4sZondQznPpPN/qDfwH1H2/Em7LMiN+49v4isjqUkGNKQgoBzipf7iveLK/V
# data idNWVXTb1jf2envX9CqSYKZKGolsFtjdbsb+c4lX6rs4z58vwnm+W99XuOmr7Amilj5I+Uaqa4Jk
# data 9/R3BA7/O4el/wPsbRPwgUbOnbUCL5gLdRgE5W4vb728q9z5vHPpahbPJvXPd/236zfOWrHPYWF9
# data VmogCkfMm54+8p63BiQh47lF5dgmk/6Tz/DA9J5s8FNG/PILPO0mbi16Qbx/M77xDu7CbVY5PD3j
# data 0W1b1ojnfWWTxnsgN3eiLyb8aBAP7evz/aO+ng5PSz36BgJNQl1vGd3e2azyYs8rpT8xb70GEi8S
# data JN41sJ78WWZSN10beWLUcQqfsnuePhcMy3xKDFt8GoxF0La1MjFpyiEkJBjs/suoXZFRvmnE928G
# data L4cRoAddaRCrmckL+RFBCt+nBrlvq2Gcb4vBz7fJ8LFvg+F0R9BCpxlSH9O90x1bQmQzGJ+6e6fb
# data vMWMz8N7ycPGj5vDjwpaaHBgf+YkrXXimz7OoC+JW2+KNGNDjacZcetssaSdjxNNHhbyI6RAjWrg
# data XykmGYuFk1rjjSPEWkbcvilW1DpbdPqiGNIPDLkCX/DiVp/hxk8wnVjjM9RYgt/CF4OMVuFsVz/j
# data aUl/KKVuoKh908SBIXjCS8s4h2BuEsgnGzSrPIDjMPI8tWj6gtRvLGeynUoGs6LsXtva3uklUnYw
# data 0KUYsNW9Z5QhD3Yog41kVEKkjp3KlrOTWJc2d3oDTFZCskVa0BOJGP+WLwn1MhR05CtLOvKDL3ac
# data nif/SQd/RXfwbNV/ng+chHpo/zrpwRc2w3NpHsa135FmYezt59Kj29ioBsI03t2qdDMyk5gpl5UG
# data 40zdkga5OM3I+CUZXXUgaSYp2FXUDpJoF7Dixq2iO3xg3xe2zh6JluSJGzPFP1G8recoT8qrwOr4
# data 2kDy5qOWZ3XTiycxU+9wjJb4VBoI1UIuGbSh0mydwaXNg3FpGww6A54tP2c8yjNuZMwZQ0nbckaq
# data /dfFvmPG1KqeMUTRxbT9y1F+t6otzrWvoaptpavCuNLHxbDKx6nuFKTFlE73MHaXUdz6RBzns83o
# data NAlt4MPc7aCvHHn6ZRv98nfDOq6qba1rA2CrXG2cyE9kZMbvf5TJicZ301ruNKDdJDfqwU7SGMn4
# data Le2byxi/2e2flX3G4W75lvb1ZSK/LbbUssUNcvmW9qSyiZPWcL+7iojdVs1gdeU/WMVe4rSheqKY
# data QPtt1Vx8nQb0HwvuB6LOFaDzYFHT+tZif3GLZMeiZt4RnSrKfoO+ljHZ+PE8Z/bjt7eooqd+rhJr
# data 85UzHpAR+Z4erLxIltNti7KKvMgJJhts0Y2L6YmAR7ysXFYizX7AS+YTv0nGx3zYwajIThWeGRBr
# data S5QLHh7jFclk/CYjgXaWG4BIYaYyXkz2b5QnfW8J0mPMKcMYNdbtFtT2mEE2+So3hnVsK4BxSrF4
# data 6+0c9grEHTAwk/BeWDk3XveAJ274TbElSz+DFXmOoa967e4pbyNy+SNjqNP9b1kywuGoDyvNLQDO
# data Y7b0aZP1Ocd1G8ewsiKgALoSwUz6k5Pm4csn3baZljr9aF047aXNlnK9vC2awZz9WceDuGMNOffp
# data 88gx76dQ5/tDIsiI+2wfes8Mc7tisd/y28Z1GREf9FfuxHdL+6Qy1whZSYGHJBdtxwKLJBctEonF
# data Lh9Hcr/NIuT5cBG5tllCnMCvm0nIRvB//xYhJTMI+WyGfX1Nwg5ij8EsBu3oII71G3Ss1SCFu2y/
# data PsESH/O56WQkr5J1/LZyMT8ZqHuqEV8CmMMu5iUfEL8w40cg1TYd3KK6xnaqiPaYMvyB/V0BaZHk
# data i25btGVJpEubWx/7zVBR9hJ6R3q+cVFkBt7dyl5IV5tAiIbGwti6gSZfZXhNp28Tu159+HaEpGSj
# data Sl6nYLE2GXpZ4zeycLByannnqdEeOIYjLHguu8uW8cTe8uPAo0o4vJ3ZRe//nzfOisCXBjgO5rV/
# data JozFfIhJfhKtW0DTXHoSqJ8SsZDF3DZCm58/2QQ5OHVkbQRup8UTJWIYqV0vYKScTj4S530bKrvf
# data hxUdjfZYwhpZMrLL9vuTL7gc4xLIi31C6WnyPm4GWN2ivEAIm/nEoBPTO45dtilPtrG5eswVzznC
# data +NNcnR59G+pyf1DEh5Cf/d62pKjLVvnk5Y3FT7lO4zQWwwbRXXtmchvIow4YzxFviMgvmySkBvw/
# data TifkALjPYVy14N8NsBhgDeAN0+lYzxnIbmV3Q51SnmjYAqXfT9HePrViD+w7F3ZCVRjrC3FxTzSh
# data bxhBihLgjZ2OrJz62jsd2DJdgW6X0tkQCFzXpcuRTdTjXQ1/wBy6dinFoIWIJxeF/lZr12LIiC7O
# data vv8sY0+Ff10+kEWKutSioS2/2B2tP/EO3ma+NQrPFZ3T5wvvi8m6CvTIuzYY8XxMUHel7gjaIB1T
# data 41A3WQDyWlrnjeMNluRvoEWEUHrFkM0Q0mTo4PC7Zd2OwxUs0MPoF7bD3fZ9i8e8+yFca1WHv08p
# data MJLeDGSMxHcucBmCcR3zEuxxuBeVpP+M1qnLFtWCt4Y2CFgEYF8Zp+jXC7iyBfcUiO9MYwqt6UJa
# data U8zja80a/RohlT+k+tKYKGDegBUYE4Q27++0rzzkcmT0LLaYw9a4Q4piw37BjuiiN+yVBjL+koGM
# data W2n8kO7JdIG1i+d6NpV5pW2rUIB0lfXpsm1tsWt5hWw6Kx78MbswNMUYFR7IEi9HXu6PeTU022/r
# data v03XzIGCKR5VFiHg9tfkIsrmCG+vzepEXFmG/eVryBSsAphfzf46Mh5Xmp/pZ0GNLguWAVCvEPNR
# data 2X6wCjaoirhpQsz5ZrwTO6cMY+eVDdJPgtg8Dm8wHTdOFNIcpeU7lY0X8EMUF5X5CvgeineVsrSn
# data ttIcvcp4M5PdZXvaPIRnhorUjDaK91D0Aa11M02VTFNNLGMUYdwbMB8MQ0SkcBohReB+BKAE2A34
# data DoCGQEJ6BovISvB/DFAIuBUgGcBnLiHV4F4CEAEsA/h1KiHh4N4Cdwq4Z8G9OZmQqwClk+18lozG
# data E3Z7wBqtZPXsLPYHK5lYxTqWOBQvCpX81Auc135SSnpOAXEOVT+AZHxhk3XjXT+JalFoS61jHjP1
# data EcrLMQ55A3H1VI4rqPY9iYecbPyjh3i7X0Ql/3+MZFwA7nrIHUvmsrfZ79ji0Am1GF+rktWQEQMb
# data ZZJvQHYOiyban3SM16C6SNahWHrOG19qUznmvLB918WGXroj1Tp5SlWibocpxaHNtYx2OKQfoCNe
# data 5OiA6P5ase7NaEZRyD3mszSo2w2TN3LEU3oO8vD0Zh0PORSLsl/YznY9sko9RNrB+oGsjpWq9HiK
# data 89M9yteNWB+QCp9ijVQqxvc0G4jtcs4Mnf3sb2V7lbOfrS0jI0TdzlUn2QL2N04ejl/IjBkQv7KM
# data GSHpFmWQESfZuxyGfFQm9+24txR444mdDNEczhX2j66x/ykXsfJSl7ZJfVzaLsnICOnBCSDBJ0X3
# data 2D558S69o4kv600FXW6tPISNoC8jfceToDdy/KAn2C684+7LutTZ45C/zOyar1OwdvyFbXKXROWV
# data 5phNfJqNziUubd5ylzZfGd7dcciOYPFWnQf7L/jrzd6GvyQ7BDhgR4+73l+9mI75PZ7QtxyeGWp5
# data omkeiiOYZDz3NDH1nz7yWrxP/4nBQTtULZnxUxuRhTWKZQER0BIn+wuA82HMmBxypMt2vKnAW/JQ
# data mhvF4p3F588/YJUs8cB3BG50a3SjIzD9fJAwkP4Spt/5P9LXP4f291GyH7AM/eY0fDP0//dN4v/4
# data 5tvnxE9r7P+SH4Bl6ib4b4JVtt/4AUs87bl9DpS80yDNXUq/K32u4QysFl9GleVyQ2GOPJ1EyA2A
# data d98jJG/Sf+fMvnJn1qGEaSuQ6dmXO1Pj0vrqRyVvqHNpG+iEmoVIG0XH7AerJO8H3j3rhS2xM7di
# data HEvqHFQBaTN09niUVNHAydqNwAmLcZWJZONrcP49WTq/CNkFRy3uryCv6GoE69hJxH4Vyt6xaxI5
# data jcxoWV3KUEmjyOmr0BlC6J7GyWxAHe48UY7dtEQvaRNDvM+dIVDPIRktw7RpnppTyXXc68KJqi6b
# data Q5O/kMr9Tn9I1cj1/yuOb3wZ53THBeIecRKgza9CxXeYyaOSF7FbQT4ECrs5b0EfNU8gJPRdQjqB
# data 3ziBXZoQQEhF1Eu7vy97pxz0GTwBr4iidnwS1HoazNPTsh7bgs7bersWEtEbzEqpphvaK2a9QywG
# data 4uNcM4ENZomfc42CRS2mtsEuoe5z9vdeJkI/PjYE07hvG/CVpe+55MvO7GtscfkL25FOD9YBevun
# data zu1DsWemN4pA35AYx1BNrb0hV1fgO6CWKfEEWnCHEHODpK0Id/klY4BeJPxp317bsd6xuNau6OaI
# data opPD05BS1uudTDYL0vdv9HXHO32bVS9sMZ0OHR+skOL5MyfQJGacg1HFPEkjk0XywlDbaXBkvfU4
# data y6+19XFtMr5Zt5TuBb6wPe5itI6NYnmyXklDsFQ8P76U9WDDIP5HmPkPDQ51SoqDnIZYq4FRCKcM
# data a7L6U3tpjpTNnpsdcb98k6ovzBT7zcRHz4m3+D5RLMW0u9y9xN0k5KhaMrbD+JNV3L+wkZHhW0bO
# data Ps21OyMlZUroyc9Ug4EGohtQTsv8Z6T5+zwG3RuED9ulWkD7bdoyMuZn4yaY+86yEBi7jSpRq98L
# data fAniWyNwDv+4GRUdN7bcql0LKRTyk14K6IuNqkioTd8XxLvSGMY+t617sYDFXvl3g7yRSOaGygyf
# data CDP2VgOukx7RSFQ/88kFqCV/1JDO5upi6Y3GLtsvVrUugrVrzYUNgfqPwiWNcoIxRQ1hKonqJDtQ
# data OFOI+QdhGBsWOgDP9M1kAhU+NsPpRrlY5OP0aH746TaRk8jTnu/MBjxZt4gtZOeGvl+L+3/4vaJB
# data An+dGiYU43u2cuiruSo3PBP/Zr5yGe/hJgIpbzPadwFmt0eWzYx4K3wjfbfxFn0VVlk2PTyM5p9i
# data RW1hetkmD8y3i2IBZdY1uA6sNJIjQz38I/zZVUlU+7eOSXJou066bOXWxjW4ej0kjYwdWDOYDYdv
# data z1qxl+e1b0xhFAtD/sFHT3Dl5rIrOfup2OMG4rUH4ouhlQ4++Y+Gwby218AZWphjHAx4cZuYvKxT
# data phFP5TrxYuedHFLXiB7ifdVoMpMa/I20MzC3D7fJyB/jCXkL/J4ADADnT8j3ACsnEvLBOJj/4J8O
# data 0B8gCuDYeCLQpDN7oWPE59BiiwI4gAv4kRKlbUMdcf86EPc8ZMAL5D22fl0uHac3htOXd/p04d7Y
# data AvrKjbQLd0PwlSLS5Z+Gc2EMtZ7uWNT6cDqXce/dQPkA9PsLuwX2Lw7fh0X+7cKuj7zQsfpzR9QN
# data nNDWI17f4oh5v2uIYvHdkR5bFYzWO0as32qs34GTvrwBX8juso2APnpqwPs5xG+a4bchkLcH3qX1
# data Z0XdkkM9tq+6NBXE9zeUmQr7m95d9HWBR6CL/4KhMIoXLXga5EfjWxVzqhaF0Tc4ImOG4w1PNxiF
# data cdZ5rXF95uMtW1koPf+Qx75NJQyTR7wi6saw/+CYSf/mwiNBCzmaWPqYVxyM4sWaTtUtjoyvM5xi
# data 62DkQOoMQN4pyZNq8dUJdQVabqpQsUHecXvDh6G1D67iWyhr70PLp0VI23qniSF+amRiyEaoh+TQ
# data 6Y7ba4epxkSii+s1wx9eVjKP4sbNNo6PFNF78DBHLCHDliiXBK/imIAS5a0HPxhXDZNk29+dCGfx
# data 7QiwQywS7RvsTc49Ihzfptgo6bj9GcybaaJuWeC8BncFSDGLrGTeMJSF7qwYdOWx8EUUu4R16nac
# data Og16z9MizouiPH2YRRp5hWNy8R2Mc52Mlpki7ridymTruJfvHByeKCL5KWIyj+vt3QnuZgC8370M
# data 3IEA/QHwTrfEO/nyAOPCITIft1r5XKJwGrlJdVBJfkqujl2G+4zycZJaaTfxZyb4Bz6ltzvbuNIm
# data GUm+LPZ2YYezbsZFQ5Cfu1u2K52MDmEoM9JU3qpOm+GJXSYlVxPFcy4RvkGaGw4admZ5BkiiR9aB
# data qcRnodHAK6h21Yfuq920ykbtWn7T2icgJJYo6E7dAYNVXhLGHolcCtztM+Agf++N1v2hXqiX+Pka
# data a4Yy44cYDwJVaD/09xlh5KIP0HRhNOX53jCdV8IMPePlFROb9LWe8WOMt0CHAy62/EdOMt7ZuD1s
# data LLs9PA04kz/Uef0Td31Sa5z4j+gH2NaALk7kZ4EvJJo/uOAkeZVITcYOf3RUOcyoWRWkxxS3rH3f
# data Gx13y9ov4I+4s1xq5F2ra38sOak3UBeb4AMli/xiY2Q1mAfxOhWbwy2HPLwgDw9jYcKAscMfMhMZ
# data v8KYDOPvCUAVn55KusXLNEy3KIB4buPTPLbxiR4fRXrG40sG+AJExoKvraL33oz5GnT4+zGruULI
# data bYvtk7Kjyi3tK8vu8vPp2qjMaK/bwPe+jL9lfT0gdsUSLnZ14WqY4WMCQWr5pou98CVHfsljfoRO
# data 1rjNqVu1hJdo71pf6x/JKlb32lxBliYbIkA/XQLyiQV9IuH+Xas7I2mbL95nERPX757bDnRiKT9Y
# data HQPk2U4lMM/eczgywComkpKXKTZ3Qk/HD+Eah4sPMT7BtTeUs+982eggq2x73XV67WP+fJZPeKdK
# data B70fxnbaFj0RH9WEjjP+hj2RfCqJdDPTR0SK8pbQsfxHT7SuEjQEea0iIoR19nDquJK8Ed/Gy+q0
# data tbYMi8S6f6bCuut6wnSDIY07pLn+V5pfW2KTiI/G+Jifr3GkrX+4ZAtnCN1qPA82SX9fQvhGGXnq
# data Q8g1cGvA/RygvVVEnjqJSC64sxpk5KQ3IRPHAr8HeB2gZwykkYvI6+G4M4u7SZKY57bEbgnrXoVv
# data cX3XZdHjOcjRXbV6V7qe0Gnrai7Suwj+9uY0fR/B39IcppcLfkvzyzsTgdXMiG7uOJSxAcraCJAG
# data sH6MXQdH3oiSZPuHwey28mx2/oVjnkNKR5dJsryLxNn/BFrvtCW3HPMMZhcUfUMxdUtUxMKws23D
# data xM6gfbh4gR6ZnaZy1opav+MDdWiThrEukJ9di3LO7bSNbXH2fmqcEy7ydM7Fuq2l70ueBfnkzjNJ
# data ZFycMTjcpW2ZTEJjDzUz9C2r7ZrHfGtWkNfMCLyJvFEVwuJ75Xk8xn5nnBpRWDqvPSg1jOpAARCz
# data l8dTBDeMQaDZufZK6C2cFp74XjaARE9dFjIiMl9Z9jAAtILzhjERJ72m0S99aK5reKIbn4z9/DPv
# data D5RkaC7wHgu6inNewCIxtCC3WaydwIpBX8D6ibVikJs+aQ90YyDtHsC/5qOD0WJP5zpt55vt52WG
# data OG7pSCvbxzGB9w0By8R0Z4Y33OUKFDbOKXyD6jd6RsALxuFoi4jcHEXIYKCHmeCfADRSCLAGYN1o
# data Qqojgryqwyaw9l5IA61wEJ9OX4MLK6sMt/ca3xSouyL4nzZh/83aWoErcB0rVrxH16vwzf8gqO/v
# data 9CW5duOFd4K8LkRsFvrWn2VaG3vtb8y9CelwLyaxB3vuWATott0lHeNDbs/IBpvdrawgwqXDcyP2
# data vjQPv15Iv/6+V0O/JmV4SnICPx/K8m12gL/uzVEsanlBQBe6WGk2vlLO+O+kep4Y/M/u7EOp/OyS
# data eomwsnZFAyWkob4SSdemfindER701+x41JlWhWcBj/FLqjQ0HGi0ybtqs+D/pInXbxL8cU239RsF
# data /0dNufo0wb+kSa1fL/ijmgL1a6kW3Elf/JvdfrzU5VlGGNoc89q3pCxgXZ7tDULbvtPW0LQqYhVo
# data GppYsASyF7A4HkzrO70yXQbEY42f8ljjz0tjhdEYCzkuMuJr96mlXvTdvqRSD7awqNM2iJalLn0/
# data 3N5aTO3chG97zzG8G05AewyjYSJIN8uQHjrzTkGjEykAC/JaW4Hr5NooFm9wddqmNKFN4eSPfTKA
# data t2v5rNC2nsaQ4Q7sCR/ydJ9GxAbT9MObAlhm1rUPFWM/NwxnN9dJgcIN9C272WUKc+E5XAGJAv59
# data 0Wi/azq3t5hjVUEgmZ/b8romhKfTnK80hulR5+60BTUp9F7UN71JoZO3OYhzlRk1DmwAqwPbdpBw
# data v/BUo9yhYJx3TcGocbrBvIO/fUY4GiYKrbjTSLyq3s3nmFn4/kNuwCDyDdD+uGYRqQT3IsA7jiJS
# data 1yQiP8NcGQH4aQcR0QBMf4uQ6xBWNoKQYHDnAkQA7AFIADjeKCLDwXUAmDeSkO8AtihAeRm3pX1j
# data GZY6Iy1Vjy9WHqW/ZoPuY97f24s96REIVlinra4R5Jz3SS/4KyMedr6B4x7Vgy/w+yTjqZnKHp80
# data H7xD427nwJsbnfOQd2xsFGunscDLVtr5RwrgY8C2RR7SaUtsRM4SxAIH0cHowyh8DBLm9uv20ZMA
# data vhhfx5wTRH87ohPsfdSnH/PlQop2wFnATws47nHPAjxXwOsbKqse83sF7GGDpgpXRjrB4l9S5UF9
# data d4Tb+2KtppUhj/m40WSEuONSqgcbwkucN6oe80sch0Vja7kX3nqx9idePeGUsubZrgvI99TBW02P
# data +cA5m1Tx3GN+ErgxHKOopav0Zb2Pee/XpVn2ss824LurLgJGfwEAKPVw+mPeWajdYVyF+PMDuSzb
# data RYujYML3egfZ4zKo9foQQuqFkM005CeNVIu/DnRXCF1LQ29DuluD7PPvk4YwPeo0DgYtaOhDdTIt
# data vlN8FVIUCSmWNuCMLTwPvSbkMp/mcgbS7BVCwmgIvn68SQiZRUOyISRZCJlCQ/bgW75CiC8NSYeQ
# data RULICAhJw9/4EPBheAfDQPzWQFigENa/AX8dCU87lPf4VwDNCeEOEL4U0rkLeA9YUFGAOwv4M8Aj
# data cE1BwFusuKcAffiaHTdbayE3C73x1Yn2PlBrnYAZrHhX6a6A3bbivbHvhe++tfKA3RSwr6w38bVf
# data AbtuzQDsvPDdefqO/YuSx3yBEH+e2uPtEJIVHwTzJ2sk8XhV5uieO1Kp8UdJEFt44YVtYjf050iU
# data LfIsku3P4t7eNEh37LkDTfdjCc410Quk3B6rK+hlFitKFUbtkOUP9sRrPOPD+C/gPRUgWXxcj25V
# data dtwpLOq1zevGX73a0l5WIsnzpGtcBXQd4csSRy3yeODw5Ac+I3Aw8PoMKfal41HHPOT7EOqLKWBu
# data WR/ztSMAJMj/HfNQAqQBJwD+/9xN56jdB9/j3TY7VY2zBtG7bXbM24oy+YkGuUwLvqEdp4AW5FtR
# data /9qscmQdOtJWnG2TyN/nJWXXqDWDVqb3FDzf/9T4A+9bMJJ9q47xSjajXNVYdymt994asoCNHgz6
# data oKVPFp6bEfk53QPKGngGJITYUwKygtKg1VsXO3gAz8xU+PxoLGYx91qDU1tvwO/LFGM/M5zwMdZu
# data uBDFIjdAOdRp62slXrgOKAWZ0m2b3JNOf6PkGLQO+sYBZ88hjfwo6gZ8eGEZ7iEtDel7qNNWaukI
# data d2Dt7S23aOj8LtK0CXLwrAV7IG4rjp/qhS4i4tntVFwZGsD2PXpU2fvs9+ILkeibbXtUbBK02O2W
# data QP0fgn+zBfObu7VOKBOsLYh9FG73J9PYt7beD0dMbZFm0ReGt0q1/wl/PGyDCiXMRxb7r6g93io/
# data vOr3o+wGDtrj6M9Ogxp99UJRpRVWm44Vf0fPOaTFHger6HDx7bnBwH3LZ+KMLH2BVLS3eBo9U/wl
# data xXYU+7KMV59sP454dXN9csZwMF5ZKzgpfSn3kzLUKIssDlooTTmBHcS+qZZq+/HMd0xArnIx73tT
# data BP5nd6B/Z2LpUWUX5m1Rxc1eLGhtEfR7Qk8HAB1fi6e9tMUWUYw3TC9pTtHTXLyt5Yn9JGSJhmHH
# data sq3DemyjXmCL7C/DHtUgRw1KH8vaX7FnX2Do7vRKeuNkRPEHrCddNXpuuwgaRLxxv3BnGGiUjtsu
# data TSbtaZ6+rr/FsFP5+T0x5L1TKbmHZ0Xwnq/NsARqOtFytlEGGkBNe+c5WSORLmXxXf/nNnf6JvCT
# data c6XwhY/w+sWHhiK2VCm/BzzPArko8IyV/ZT107vJwh2PTtsyi4zeI8d7XoLGZinQfUI1HN6W8kQd
# data LqX3zVC7ZelLCNfP4Qugeihry7Mr5+zjSlqHpqNE5m0Xn2CIOPe6f4D+GB/kMb8E700PSNeyiyM+
# data oHsuvM3ypNc26Bp+RdJxF2M59zKX4xoy4gMukNVwb7C5XMFOhpAToHgsdCTdHoRMAe9Zq4gc8SJk
# data EvjLwZWDKwHoBj8P8AnABj9CKi0i4gx+CUByACG7JhPyPvhVALMBpgC85knISsj3Bbh+wwkpAfcs
# data vpUG/hUAR8G/D+DnoYSkgJsAEA2wGGA6xAcA+CIAPhKg/Q3IA+Ah5JloFpEY0INuAawEKDCJyLE3
# data CXmuwN+/ZMhpFnQuwAl8zwBIhhEiAjBDWfUANyFMPhx/S5Uhz/uKyH6AMZC3izukB3BSQRsBPwfw
# data JYB8CCG/vxPI8jbFE7QTge81Ehmu74OFUhLILoCYvS0SNrliPvj6PhmLpxidPCi93uyWVY1l7S+g
# data X+u26K5B6sJQyZ0+9G1IpD3Q1pT97gwUtM1lQ2KHj/eR184v8WTdIbfTLcRT9G6PWcX+Ltw86uP6
# data tdE1byzkPk3VY8uir2UXFDWb7eO8pd1aap8bptL5JS/nBss/MoNcvNitspr7aksjTnV8HVBAraJt
# data RX110sP/NJ0Hqi0sQrokT3DePNKcC3d5mjnaPneGtYhZ5Eyz229cOMpWvfL6RsE8SDUGpUFxo1y+
# data RSWh89/hoAzqvqdFxIaFOt0pbiRihzx31iGbtylbHLQ424due3lXzWwkXtJsefYBym+BH9A33gs0
# data ewXc3GzXrnZTHPP4tXlXuFvWBpUE5kQtTZ2p2SakNgipNZTbOmVj2I3mzeEa1t6SyuatbCX9RUCn
# data 9A1gv+iiMfQ8fUF/Svp6gVecpvi4dJQ5HxlctMxo6N2siq5t/LyGJe4OVMsbk27/ZcGn6XkscqfC
# data oh6brQtHASU2/qIESpxR6Q5Ubzusee034iXPvqrcc+dsoyO0vMB1x8Np7Gi6x8LbypsD6VsFjrws
# data i7c1NTuqFLrXhR2KAYbRJbkscF3gNIqxnYbRZZWhs9tXgrWL7Q9mlcMwh03NH3KOPHMM6OSw9PBi
# data jvGKB9jIKYU2Tac9dUDzv7ZmBlpxG+fTNPi+/gHj1HA7hr/3l2GcLGBDAEs3TsQ+i3Vn+9GedaMn
# data Hv5WNi68H+19GcWTynwEnFB8ZZm3kAdPf0Hu47KRAt5K8cVl9h7do8EeXWv8O0h03vZJMxN4wnvW
# data s4lljjR2YPqLOlIT/b2UlHcx5Opg4B0DCfkGYL+TiLwB+EaYp1uG2N0kAL+BeDaakM/APxncmQMI
# data 6QfgBFDXnxAdwHmAUfDtT+D+ANAYbp8Fp5uSq6zYVrWdW+c3+Vc5nXCDmshq5rQyjid0fwh8fD9Y
# data 5L8J/gywyB8L/q1NjriSNdpF+2pvI0Vtaf+1NIRjRrdxf2d/MyN17NLg689WM7b/c3zBV+5G36W8
# data VKqss1NZpgapA0dKmvcBO5HFE6DTXkRXyWm6glJXrVOjmJFrj7J5IKeOAqXgO0Q2w1JI6Xiw23b5
# data ebl+CfTqzSbHvJONTiDnbrTvKB0C1OrUSBiFz+b2zaVLaa4F9J31v5XimEQZ3Wjf79cUC/NLQddo
# data /qNx0vropHnzSyYC3XfbBvUUnkP96G5PoB60BQb9/+7BfBaWvt/gKA4Ce+cYn++Pbb0D36Jr1hwW
# data 8nxGf3vuK02PbeYNbHsmh2X/3YBUoG6yU8H4UgVg0U0F4MfbUqOLeNvYprl12CtqDlNGCSmHlI4u
# data tf+mzz95/P2ngLShVYVCyA0eX5/y8/CH9EFNqGHMaheVot6BsQ08rtAhbwXeRCYAd/2NxzNVPbbW
# data 6ke8e1aFGb8b3jSWxV8e7bHd4fHVroucvWWz2h9dCGtwlC1pkMtmtf/nAnKCSB32uQOt9b8vvM/O
# data h1r/u3H+edyrfN7jlealf4/ucvK2W412GX8T7OrR59DiBo0F/B4s2tu87VIj2n+fG1/X/6tNJJZl
# data 99EOAItQHCDLFmvJiL5HPdjQMLR+Q3iZr+xoGv6CqG9wxLBo/FWqzZVBQk8HNTppQdvymWL479gF
# data vsA1njfLcJyGgracrxhdklKBdHXMMEzQd7oMZOxhA45AQWOB98FahYfdj7uFHtCqQM6F6oyDyux9
# data Mbu9H/iCJqDPuayWQ8nRQilhVnvEhe+hxzI8C8+RsbPaQy645hf4etcUjCC+s9pnXnD6UERPjzsY
# data 7PJvRCPKv6scM7OFE3lt5aRHh7Mol6RZ4onyQ4tNr8GcfQNkdn+AoQDDAf6EuX4CwAPgq3siqnMs
# data eI2QbWp8RTBT6Wb8iu45bEvC/QZlUpRuMIzmCv6PBLHqjxhc2z8VjXePDNah/TVrgI6et9F9w9dY
# data CZtdnss+sg5LkRwkYx3uq4fjfdFe/wF0zViclK3sZ2T8XI30PpNHhj9vG9co0eIexh/RxOtU/C3r
# data G15EwXGxkHK48VQS4zP0IRNwauUPVocl4kYYzSPithwHrMFgaP0PVnlA4eA+2Q4lokMvdxbwJMAj
# data Y8G7D+hr7It4H/9spdRgf8dI4vrM+COHe/p9/vzd3S3gN/dB9E1uabrRyhzFtQSFcXskrr75s58B
# data ded1eeums/bf0flbV93Kza/EZXa563DXSKKNjaY5RhKv73g3/xMc3nGdZVz7Stp1Xf5/5bOw6xav
# data IWteiV3RVflXrKorTSfxe8P4ZaNMJB072BgfFk/3oIKANicJ6zm3+O0k5pXv8ZxTtYHxq4K6nIqu
# data 5BhFM9RB5OpiXPJKqoAuPJco8iuCVF4rz3BRr8SNfKV+YqhfBpn7SuygV2LbO2/xe0noK7GOXQqd
# data 2E9lIFCvLBL0SkxXZ6D+rVfwp514LzLHv0Jv3x1yDeiXLWnLEYuy+5f8YHVe0pfuETn/tUdU2SPT
# data b+dziMhvS/s7ZT6v5PRDZ5je+xX8m06cPzPLYCxWBnJeYYyXczH+8qj00E0+Y4J991Aa8HWMu9dN
# data q2iJYwxpjQYefsYoPTqYvrjN21RW+55kPmeaj+m/skp3fWV1DFi4/KqZ1HzVD/R9ABbkYgDAFKOM
# data uIMrAdgJ86vUDXRhcL8A2AuwHSAE4C2AX38WkV/64dzqo7upTp4jVi+Bv1vpTNuoC0pw09epM5Ti
# data WpBHXrExbtV3rEScO6fX+1ntzYs2TqTur56/7E8uEFK7sG7sKfUqXXSCAu9F+GP6wOpHand10Ryw
# data IY1EYeM81PhasLSfLMbG2S47sBq17Nht3dqEHP2khEsdZHbf+yuHTY2R6HUxP1jJ5AGsE+vB7lAT
# data yAGo2Ss1xn7fQlzeWj1F/QufEezq2/Ewetg/+AzGXUH8SLdk5Qw6//9pFfX/J/Rpdwz3gHRLY5nJ
# data SxPIWF3NshjA/vxzibgbX3t2FxfVaAaLu6UdRTWq6LULjFzyZeKlGi72B21+/FCmsM1f2nJRPk5a
# data 6xOyXdkOLegTnVxd2BYjlfqJahdPHxDyJ1fYFgwYUzt1uk14Q1iUILus1Nn7qbxDs8WbchhZtb2v
# data 8PTyn3P6ssFqCdtrU/WmK5fdwdNSbK+n92JjvNp/HjM5PjpGjWGTIfZtGjsVYvsYY9X4vsLSYcuj
# data x7LkcK/to14RPQX0pvf0e8vVy7xFbQwTE11nxC9e781Qjr8nmqhgl0cjts5bQcP79MaqJQHblB61
# data vC3Hgnp/Ooul3cPfecLf+OwlF6cDn7gvcfv5pYbfYsRvYqMruLXe0toPvB1qPb0vGMZ7lxiwZde5
# data ZYE3L47uIq1fOz77+SRHaoIlKiYZKCKetuJOzw5lnzs8WNNjWAcaYughF6dAGVoJuZtcHatmIG8L
# data paHXWINVLA7RadzFd+5apf65c+ZTWgqsPqUeOiRbyd+LVburbDb+yR9qonhDZYpuE06DO7O7ygex
# data Lm1ix0tK6U+r1Kih/KYhioF19l87ngR81/nBzYv7eDFZ5u1sYDztJ7Nu9aLukqHBUhzt93ig1Wzo
# data s3vBNN69Vzy89cGDi54+fQzrfBprV/sMqF0OGlWZZkzteB/GsMznN6M9L8jZv9eWD/nV4hqa5Bq3
# data Zoajz51aUWEUvnygcpszAUz2Y729vS8BTGGK++E79AAuXve4FT56o7PXz5zc6ydO0iaVlYfq7uD5
# data a0mbSH6fdZgUTmv1A+hmZx6gPdmHZ/qcDP3TyJybD+EnIDzPODaB0YoqGhKe6ojPIcOpjiUhFR0k
# data ad9PjHaLz72Lw2qZEft4ZzcJWJfic+6szRb1xJNlaL5vCb/hrmIL2Hzu5Zcza+Y9e5HKZP/K4e2t
# data r//c1T+4VcNgjOOd5a2zRSLMT7GPd3G7y+ENsa//dPRXtmpEFR2a2fI70a1vEjGmIJACUvV1+zun
# data dSats0lsq6s4unULkWCsP8RCir6QwtWtnJN5LeScvBZwDWrikbdoCNd6+XV2OLu7XMrW6ciYIQ8M
# data wDkzlYMeFevO6lC+MZJTarFPX+NAT+IhLsI2qdm7VnF/4COLRTBXmnrkwDVwlOkMDH6TfcQrNCHq
# data QaATLB2mjCYHh4AM6bVdeiEdLr0P6SZ7s3R2pSPF5vbYZ2Tii3Rl4E/MFPTv78EbT+7GMfS040Do
# data +T8eoG+rkPY9SHv/TuQwBRsbjdh075/oDEzpwZcKFSxpHQX657/oN2rhm5nwzc2/vpn5YhfoOsvV
# data jnWUG7yoVP4dMGbi8mh7maoX+C5gEefrfcVwhrYqaCyezwQ95x621F7/Xts0IXcXyP0p5SeuLzy9
# data pfR3R2ia4Eumz7xlRrxp9bnXWPrSCLS191fuA2+xUQShH3r9yd3lJRp7Ptbn6UopzafxuZT19ZYD
# data fwgJ/cagZCXAn5Az9XtxkyOtj8Ur1R/6tBpsto9a/OhrDq/BnLfcZaaujL6H8zYY65pRLmEVesoj
# data aX3JGPx9xWcG++/l2GyJLbesJN59FKQInMgSD1ERUwZSPt1mi24hnrizyOT02jRAuRDK3H+AZ8Zu
# data vhBpS5R3jXf5vRMcusWqAjUTaNf08Dwp3t3OKHcXykyuDgFuwRu2wd8Ow9fw96mBjGk1MKXDgJb8
# data YX74QjmQdoI/aHTiUDzZSrzrHqCN88hIb3K9QP9/jPYyHXNflmXgFLqXrXC8Qd+ND3mdBakHFNwX
# data KTg9I9TpUQRwOHe5vJthMtWMj8j4dgLxEyEFTvKok3bLD01ULVIT32cPikIlDyXd8pxJqnh1Myfv
# data lsaXAMV3GAOhhpeaRezPwDmHDjmqbDIGqKexyCUTwXo3GfHeDH1nYw7SRkb56yxowHxY1iM+qABt
# data U4nxr77fRTz+xRM3XPENof2A1u4Tw2Flcy3SekPtatbN0xvKK2zup51OX7n8wSqJAO03sNc24wWe
# data 1xVrIQf//3CjzEvqky+/waKU29Yr0aKNpqD37webWy/j65HZ5b229b1v6O36d2s18e58QMbZDPRM
# data a1S2WuLTZrxjFU+qH7J8+KyxjbVj1KILnlDiYBUZDRKgSYKv2jSKJRI+aJPNFtQsYR2jnTwZsGOZ
# data IzZbZZOYVajxjB5zlIz93tA/jYz9lzEg+l8gn2RBflaZptqCvx/yFvDdIIA+gusmuKMEd7LgigXX
# data QXAHCm5fwXUR3JGC219wvQVXJLjugisXXCfBffnfzPHxq2eRUTGrk2eQUV5pE6eiEzAN/n66Lmkt
# data OIn4ZyX8+V2TCbCXPKmqIVbtlT80u+orNfXX9tZXnq6v3G3Sauuv5Zh2XKiv3GbaUVKvP2bal87l
# data 3SDm/BOEK9tFTNtruJIzBMBSfoqYD+7iykrN2ovEsm2/+Ys8Yio9Bv+IpbrKeqKiXp9FuGtlgs96
# data qJDLukRMB05zF44R055zXH4B4Y6dRMe084x5WwUxHSkyX9hLVBEk7hNiyTiOGXM5lyEDYtGftdQU
# data Q8ZnLdXVBGqNlSeWi/DRgW3EmldJoKLEnHmD1FedIPWVu4gl6zykywI4SFYkxsQSdUJKfCr89UMn
# data acWKhNiEmERiPlJg3ncCKp5rPqwnpv0nuN0Z6JhydNQ5VU5M1V9AFUylpyHVXvMXlzCFtSQXwiyX
# data igg45mtZxHzhFIZ/bNJWW8oukI+5i6fRfXI9A2oA3V2dD/690PU5AIeJSV9TX5lPzJVl2Demap3l
# data y53QdqHFgP8XgRjT7i8F3J7SuusgRfYUma+XvExZdcC0o9KiSccuNGs05iNf4viYq45in1tP7Yde
# data uQC1Q58lU2c+vIuYz3/J3QCs7BJtbW6VKTuDcBmXTadKiCX7mKV8G6m/ftq8/QQxX6wyb4d+2aMz
# data 1RzBypvyr8EAEcu+3dBJMMqFtNTyg9TJ13DpJcR0ptoEY2A+m2/a9wUx7z9kObmXmK5rYAyJZVex
# data 9dwNYqnJgjYQU/oZyzUo8ip8fgZqVWiqKUEaMh+7AR2QT/M8csZ64hw6tOJHzmDnQghi4CAGRGw+
# data f9K0A8jhSLVpH1TzQDmGmzMOYP/UXzsP3UisVdvNhTsgjFiu7MEAi64EHfOew0hndofbdoEW+hcC
# data 3/+FWI8UvUTOHH8lJmOn+TyQX2WVtTCXBh849D9GkHC7d5lOX6Jh4Cu/QWtVuct04QgSKzoj1xF/
# data sjwhMQFh+shU+cg4uSk7x5R9zv5XjkGp8hXrEhPlZO4S/ykfL1w0L+r9j6PmLV5I/O2xBD8aGfff
# data bJTvkWBliCqUnRMWHhE59+135s1fELVw0bvvLV7y/tKY5bFx8StWqhM+WZW4ek1S8qcpqWvXrf9b
# data 2oaN/hMmBkyaPGVq4DTyahUIFg59moVdayrLthRpcBabdu8j0B2WMpj8Z2rMlZWEcpNqYk7Pst7I
# data Q1Lldp8DIs01558n9foC87YypBfrkUtAGoXWvHPABA6hU3/jLAQAUR6xlO0jkIXpwlliytpnOXiE
# data JG5ISYhNJbFJ6+NTSEr86oQ0kpiwPp7871vxv2/5f9s3zo/EJC5ft5qMHDdtciqBT+MSkshadfzq
# data eGjFRW7bl1B+hlW7E+j1uPkQUNSFvUjSdo5GuUHmdcFnuq6nc6k6A524TzDMzsnQN3Lc2NSR62CM
# data qAf+h6yAd+adILEJcSRuXUrM2oSkNSQ5JmUtUYzz+5go/IB7ZJLUpDUrwZNORqaOG4ntj4snfhP8
# data J5C4mLUx0BGp6xLXkuR1ywGNp3mT1ZCfqfwAt7e4vvqc6Qyww9KLyLRhfEy7ykwHcgAnnK4C0pjy
# data MwS2bv5iR/21TLJ8PXy8NmFtInTsurXqpBSydkNy/JoY6I7UtUkpG+x//WJj1hJ7ln9o9tD8q/JM
# data F86ZLmSRtTEriZfcxUkoSxALpquXKGe5dIzLhiE9cMpSmCkUaaeglwgwwAPlxC43uKrr0PmUFWdo
# data X4oSe8z+cuBCxHw9x3TmAHayRZ8hRFk1u3G4TOUHoWEw8y9ipZAEc6ooRWVoOW2laUcFsLcCDuXF
# data tWvASEz7d5oOXCSp8TEpsWoYyYL6ymzLjYOEO3+ewIgkpK4lKTFr4pJWk1g1jtBLGaKIoQTzF7p6
# data XWpCrAI6Mf6VwP8FXb2exMYhSaxNWB2fGL9m5Vo1SUj9ODklfn1C/N/IipjE1HgY3VQ1WQ5F/i0h
# data DuJx2IH6VydPihk3yX/cRIhKjX83JZG6H6+jnthV65Lf/ctnDwQmQPz81qxbvTw+xW99TEpCzJq1
# data qRASGxOrjvdLTEqClCRmzQYSl7RuQ8IawfGLAZkJYzz9FVxgSXaG9yozGpnq9H/LtzCpnx8lLz91
# data zJqNWDfaY34xqSl+MYlr41PWIBlvQvoZmcod3T4SK4uRa5JSVsckJmxEGp8weRpMo1T5y3//zTQ1
# data ad2aOMw0PmVl/EvXL1W9bsWKRMQFn9/amIREjAYmAtnjEPqlYMECgi5yBT+cjankv+zi/4WZkpFx
# data TjCtoR4k+N1FYR+HLpkfHhWqciKe6z9en7QOxiHFk7z38Xvz3g0JC416tS/HTZj4f+zO/8ue96eJ
# data TfpL9VVnTDf2Eu7LQ8Ry6iSx3NAT69Y9xHo4G2YqyPzqgvoqYNJVh9HhMirhHzg67vxB+LrCtOsk
# data FfGgOYBjyrI7Z6oJV6qhkr7ynPkEzPkLp7nM88R0WocanjUnr756HzHvLTYVpQM73W8+dsaccRAL
# data MJ3O585dA+UEsqm/Vkqsxw6Zc88AQyk31cAc1h5Hx6y9AQoOMecWmU6DjKjag445dz86oNGYsvSW
# data GmByNfmoxaFGW1kMSstJc/5uwPaZc8son8jRmfNRp7mEHMN89SqV+Dl67vph6lwtItylHFToirYS
# data 6659powr6FhOVVM5sOsQyL2LL3WJPaB4VG2jusRFqktAAOoS6JRtp/L+y7OWHTlQy51UQ96js17P
# data RsUDVEOqiWh2m0svE6wUOln70LGrLlS5OXwOfcXHhTBUSFCjgQBwzPobOCTmzOvm3fvqrx+1XC4k
# data 5svFwOeww05fggof5r7YC6wLOoO7sJtqVYfzTeU6HCnL3u2Q0qLNhL7YV18NKu6BK6asMi6nnJh1
# data JyygyFvzQOBdRW2pXp/H7QdZUZPOlWSaDmRSHQxkuF35JMEhc0hM7EoSqkI9DCV+5Px588mq5KRk
# data EumH3gj88wniIG/Ml85w+7ebKjNAB9jBgQZdeo5EBasWh789fyF5f17wwnnKcKKcGxwSOT/8nUii
# data XLSQhL9LlOFzlMHvzCHzXmrtoEaaarahcmjJz8eGY1VMB/dweahxZELPAFkdgJpSajx6GLVJVCrr
# data KzNN+zIse6+AL9tcUQRi4xB3PZtwu7ZZtm9FrR58BJQ8y0kNtPAiKHUw5rm076G9oAkr57xNlq9c
# data TSyV57itehjVreZMUFN25KNebdpx3nK1DEyRL6iWl7GT6sH79uN4Ri56j6xau56Yjx+pr9ljPlaO
# data fWw684WlZgexHNbW6zMt5WeJuUxL6RVm4sEi81UdjEexJfOAueIqCiT8CloJJhpILJgFVdx2aMm1
# data LyygonD7M6FLTLugprtOm3aVg2izy/1K0+VzxHL5Mo4nYldBU7u0A5sE3YQDZtqppdi1Qsvui1S5
# data ydFxZw5T7S3joOnQXvgLbPhlUG6BSaeDxEBFuy37dwNdo6oPfY1CFiav5cgB6Ec0C0xVp0wFl9BO
# data 4PYfNudDa3dZamB66veadpSbtDes2h3QCftMp0tN+7K5/VpiytBYt4Ghcu2gOf8yNSeOHMDPwfzg
# data 8g4RU+ZlND+suRWmHbvR4rJsq7bugplceJaaj2dywISAgSowXwRTbutVarnsOWTeBj2ceRYd4EZA
# data HhB33lwBDOKqDgPtxg1XUUU+idm4kUTgH8uRfZbiGmKq3Ga9mG4+XEaUievAbFxO/5oOHTZ9cdK0
# data fweJGqUkKaOWE2VSamoMaPFFph2ZmNqqRQMYJsXbJD4OiKW4GNVB65krloy94BxCJyUmmUQhBM8H
# data qzRZDRMkLCE5DJw5weFIg1wmtPVkNdrb5oovwLIjlt03IJyYL92AcrjdwLbPnTdrjplyyqjieaoC
# data NS2YVXPiVyM9IJ8/Dc08cs5UuptwWq2pdBfaftQqupCFHNx0+jCaUKFrViYmgLIRL7iLYjYkgt4X
# data HAe6CYlYl7oW1ILQOMVCdXw8qEBEmbJuTZLi7ZiUVAJ/kkBlDUlKjEtOjNlAghNj1igWxySuAg09
# data BNSkxIR4xXzQIknw+hSQt4vjU9cmJqyIJ3MT1qxKWKOYH5OyirydAApVfKIiApQWUHXJ3Ji4DYo5
# data MStjSFQCqAhrYogyIREzCk2gtUN7trCI2rP5megDrko5bcZFdCDacmoHTI+8+hsgebKv1FfiugMw
# data wzwCrLC+SlOvzzBlaYn52H5u/25TBlrIlWgxwphZCw+aNcXUVgGjNveCGRRIy+XT9devgNV2ub7y
# data GHJwMFC44iPAW3aACKqv3GO+WAHkjARrOV9AzAUnTdoLiJSfAr4OBR7Guc5dRPmBZj9Opr3AGEoz
# data TTvPW3ftx2G0FuRQi/msHv4RGGwu8zoI1kvmgoPEUg41OYMTDYC7eIZw289aanA6ESuY4jsyzKdK
# data 0SSzboPJvO8ITE9sjDnrsLnqBklJil1FovAPSDXr0T1EGb8hCRSk5XaHKz5LyedSDljhwO8PWnQw
# data d3KyzPnHkPeYKsoJd0RbX1WOpirOt2OHQIMwH9lhugZFHC63nDqN876+5iTo3SZtIYi1bTALLaUn
# data TRmHUHpDzesr9dQ6353J7S/hDpbjsgGufoBste46aNLBBM/PBIoWWKX5cjouFdgdYXXDjrxc96DJ
# data /gci2OVCBofLkaFZ866YDu+kjHEPkP4BUEnyuF1fmL6sAY6Rbj2WZ9kLPZ1zsv7GMWDKhLuSbdpR
# data Scy7rloy9pBAf9RsptG/5soyNEio5nTqZYF0uUVYdfkfizPUOXsYeQD40AEM1QJcGjhpT7j/hCX9
# data Ipm3cBFJAqsC2CrKL+7iZSrd6dIQFTlVp8zHdHQlorKM6iRn88CHkgCMYpTFpoxc042rUCOgkQum
# data Qwes105gey1gxphK9cixgXyB9sw7vjQVXUKCh242ZZ4GX5Fp3zbT+R0oj2AAuTNnaLbaasu+U9A9
# data Oyy7Kyx7KqjA2EnljnXbQe5LDTILlEw7vjR/cYB+W7PTAuoB0nfeDdP1a8Ry/YuXGhS1iumKH3b+
# data /8fXmcBXVV37fx/rCArOFsc4B6nIoCKKAyAiAufmDmEQBFMSIAIJBgIEsN4k3MwjCSQhCYGQiYRM
# data JJA5qUPtUzvY915t+zq9V3PuYK32ladWq/b/XfvcQLXv/T/c3OHcc/Zee42/tdY+l45Cf2GRPlDX
# data GH4XOFGplac/L5h+VLyyQEV/6bAu/BS2WsNlgWIY0tZidReEmkFORRn+GrBrj9QaAo3lmNmY99Z1
# data RgLwfs04337xmlb7aR46SRWzLDuuS5R9g8IUIae8hgdiqbMKm7G4YAWiPtARwq1AlD+3NFhUbeVX
# data yamWr5Rjo30HeZCvtzBC6Bhqmz0smosgAifxIz1W3hEVLG4J5jRYTeliTJh5sLUhdEDPh0OxesVC
# data D/pz6jWZHEMfJTeFmvbK0PFuqbsFTg4HUk8JmwByzCQnBKvKAtlAgwIQWagvLdRLdC06QWAOtnfj
# data HniA2oHXB61iL8/iKGBOoDFfvEYoMzNYXhwszFT+/Gx/V32oC+/Ym4MOaSpS663+Hv2utczfnq/1
# data raueFcgi5KUkSwqD0Bjs6QpWwsLcTH9HKfSBcKzCYr2OiiF4BACvAI8K3A55x97ZxdSPBg+FIbi8
# data +4O3RO1Vr/aoiL0Rdul16bJz70mOPxqqOnv87HuOR8pZWgOrOyxvSxhNWWnFaGBXGE1ZrS1hM7cG
# data T1mtvSKfUFrJaO+QOP3QvsZQf1n4XaC7xX8sV+zC39DmBydZOdmoV7CwXV9blcthFWw9FDx+REzL
# data X58TthpmE5tqGVDBpk6BVMHTFQKwsKFQzWn/6VNyffiddjZV55xNoIiso7xdSuyFpVZxrbLf6WN4
# data yYp+ZChJGGHi3OeFUxdMXTo1Ivxqv4Q/qYUL5O2CpWrD1LipWzjJflUb4rZEqGeekT9QTQqvc1dG
# data qAUxxFhewNpmhLJtNVA4DFJTdklFyhL2AXlnC40UI1xvsXqOckhexLmPfQm66BYgHKpv1S/H2vWL
# data rsaAkcemaffqgl14qGBPk8SSikMyAHGCdzpbK9wfKD2lT9yYmLwtjvPaZcqY+MDIgK6uaQ+pa1na
# data QwaPd2pYg/OUyrCkTDUldmW4RB/s6Paf2q8Dev0gYFESROQYqjwtb+pIIKqarNTTxNNQaiZ5J159
# data hLAMgAiSRop2E0IE3AIFB5pC3hwNMdrLJE7Ki5Q6W8skP7UGaySxatyH4+wXmMXXAtUFaUhqUl0V
# data KJXKeKbVN6ACR7r9R7Gr9gHpmcAJyyfeIRWhB0prgmkHdXZRJt2WdrIWwTuBxlyloUCaArlaB4hu
# data dYPBk5huW7blI/5l9QSyKwCIZQRbbacHajmYMdqPqeQVh44RHnJPkMipQF+zzuLIq0sHRvukxNoe
# data 3F8RLhqGfZ7+lJFjH+y2X1r0C9A0kNumPdOhtOChVA38cQ2B3KJAbq9d9UX+Vb2wTuq/sCjYuF/e
# data BUYGdUE4u1gfHy4MDJUF+ps5o99GZuTNxVLzJZ7wjpVlWm2cX9ccON4vjQPJefynevzdLLC+nigA
# data lu2Rwh1C0fG5KF9nR705ZHvSzcJi+4h9VdXybeBQptULtzsySHu05KpykVJvsLhSig8SUOsIcb6u
# data wPCQtmZx85V9/pJ8QS3BrD7LWxNoa1UQY9UUAHOUP61GKANNwyOWy8UtfsE+pUWW5GUVQ6HmJny6
# data OPRQWZ9VBxpv0TN7a4I5rcED2f7sTF08R40DleUsg4V1WU2sqKTZKtov5ZLAMN6shbCCNpwctvKR
# data Ql1vIAtOVBwScG+V7AtUH9WhjlFEG4YxIjzWkUHBNiSmoA+y/ZxANwpRcpJIqov4gjfALwd8ohdi
# data W1IckZde29JKNfwg09VRoTVPavLEWq1PfJIeIPniMdDhUJWujAxV6bK97pxZvQ3hIrlOhzHeQcGW
# data nQHWK5cV5UvhWeYJtp0MF395N9rbPFYJ1uXl8Ae72RD+YDcgxj5UZTObKLH9Ltg+IADe/lZ8i82d
# data sbM1x8Y+6BcJtWI9ukKsqdOH/WWndX/CPqczN9yw+OalWuZ9I/79rbqRpEkYOye1yO8FCp4YHFtR
# data 6ilrUIw3x5+GzwPxHATfH/UGfcCVzNP+aq+cHDiAT0o97S9COkVF/kY8x0nCywFplAbbcW/l3Zqw
# data Q2VgDMEZloT89qMy9HTBEmWntY+z3804e6Qu/G7m2SPZ4XdWUZaUuqdPmyaVswf080z9PEM/wx6p
# data qAu29PqAiEGvlzQ4z+rrQh3xvcquEdhVJxWsJPcs1X3CYrxHb0Owu1FqNoE2TjyVG2zHPzYeA7rY
# data vU5YWRFoEo5W6GZPVoZ4r5Bvv1XUKOVBSTXCsrG7AVJs6O0NOwqe/RVt4ayLz6N9R/CK4jte7SFv
# data toZzX+2xRtJF4+0ulDQ8AjUwMgNkVICV+HO8/ipcbKEOZDWtaACXZudqjSo6LHVPe0C7TyBlHB0Z
# data T2cJ5gxV5Eun1MrP1C+F5SFvjRQheNEdoczC8Du/rxZsqxLiN2zcvi4xKU5t25y4My5WzYwNFLQH
# data Bg6oh8be2C8y+OhQgfQW09okWbI/hFNKPXZprVVcJO9sCK2PFR4L96L8eZna4DrqAP2hTLIncqLW
# data Un9pH6HUjtwSUzkzJh6uYlJhqeizvLB+uBlKVFJczDrdl/L39FjZzSjaAWns4qqkAuYv2K8Nue44
# data UNNfPSJOC90LkQFZmUd4Ec+BGw6/I76F35Gtgniset0wsz+wLNv5eFkFEFNZnT5x94GWGnnBq/ir
# data 65W/sFW8PrT6D5M8ADDQJ9ysv3tA4INV1CkOyX+gWw7goQNtZVZFU5hZ4Z64xjh6a4HmlDZTfYzE
# data tikz3JGW0pONc+QlONIdBjSiJjagkXLyusSEdXFJ26UDJVmiNKIy+6U2YC8lE6WBu9qb+pqAPV//
# data gOexP9vAh2xRJSds3Zy8YQOaEbMuUWov6/AQZVLU5SV0pFUjowgbGuHMhAYbSYkRwkXJRiX6I5FT
# data RRgl3NBqc6wDXZdpUtt1qcE+jEkFs/sxdswutB/Nzc8J+wQsO9xIwy2IPB/QzzP18wz9PF0/B1O1
# data LgVHDuuX4w3BVGJndrN4FHkZbFczSUWw13xpzpFz+QuagvlFoibpTepBPcgs/fyQfoZlYqcjZWpj
# data 4tb4dYnqaUfUovkOVtstBf9A0wCZsIYcOZ2Bkh7xETqt1gVg9CZQlA4/pSQLxsIiiq2GtFBls6RM
# data VkMWD7gi8BFmBNOHxA8d2ifpJB4BmoCbVhEuFYhTmBMoPgTYCPc2dF25MM+f1ew/li9RNlQN2CpK
# data 9Z/yScYlJ1q+jtH+Vqu/UOCm1VFutdX6j2TpUmtVU7B+xPKlS698dKCe6D3alyu2AxCy8nt0AXno
# data eLCiT+/IqB8SXS5pVUsTX4jfniiFeanqjI60BdIGpfSfLklcPrAp2JEa9OYReVmF3SVo96dX+U8e
# data ZdX+w+Sv9X3aqDOyg6fqrGOpKpieZ7X38ezPrfdL+bajEGcbaK4OA+Nwi6ioQAU7M/ynMvwn+/wC
# data LoYLEEyoc1CMWNTNaq0DYhIQiM2AgBarsxPIpWzigkMnAo0DwoVw0UdW1OcTljemEgXaADBqMfTC
# data BImg/p5yf2eHFklDqmS1Au8rj7C+scXqjEhoz/ORoB71nwQE+bKFWNhYh7s5WOU/ofNgy7ufRB5G
# data 1FuFPaDuemCj4K4jaYyAcyPEojOHgiNV+B2mQzQid8QnbrG4HCqKBcV5cXZtdYGqGrkM/QkM+KSD
# data bWUdkkf9kNiYVFCr6zXe2FcoZPgPNfrLGyU6+PelKiu9ULJ08uIjPTqhI4OS+KD7aDpienVHC7Os
# data KZHdSChE+DwhKb9O+jfdRzR4FM6DvYcL/ANII7U9kNqCT9eDtOpCvi9bMGxweNifm211H5fwGUTE
# data ZDysDf0a7c+QAiGptEXobCpX0pGqH9SbfQpOSqnA7rPJkFJOALP0HSV3PiZUin8p8+nKnO7iibYd
# data a9OVs+ZU3LMIJ7OZxUo/RiJlus8uJTT7j9ZrGNw7pJbEbNse8WQMHlP3GzqhJy+DB3NojWrr85eX
# data WIVlo4N14rnqu3T2hFvbNwJ7lWi0FG+KBqyslrCtSv21KlvotbUXuMLVEvEx6qKMgPjaehS43i6Y
# data CNlns9ZQ/Uggd3B08Ig2EJz+SJWelqiZ0RGqJGiMlMs6Orp1YkaefjIVLUjXGONEk2RJrcfDwpQO
# data Tk+75lZ/pdRfIBSHC8lWXaHwVnzT0QYNx8n1OoqF6l5W13RUl/L7B0KVXh3AyE06IDozmwyDVPpw
# data qLcGrBWszpasQxKPhrTRPjK5g8WyyjKfThAGGsUQwSoi9VBzqtgLqi1MwGv5vQUooAQQ0jDdzKkO
# data NOCjMnKs+gOSVYIU/MekmSPr79D0hspHrIyysN0FgASSrH69WSvMFHeu28HyoarGGvadBYPShg2l
# data lqBsY2WyLBl/dLjS8g2EW8oydtVgoLrya13hMNl221gGLjstSZY/vcsmR2fttjDrB/G54ZEFuHQd
# data EHpGycSB5qLIVVZJqvSUAuk1UiSvlM5BrphVS0Uw77RUy7PKxbmJg+rP1aX/rE6mkWZpeqEMjBSL
# data hxSIINRcLIp8/IQKHR2xDjTYJ6oxmhqDR5usknrZ7VMq2/OOYHDh74bbpEQ+hD/LlyomVhKu8PTm
# data yLxD4MjUTPGMeAMAveB6UXuv1xo5xWlSkpCmV8iboXtfmHN5KacKUzgQHM5GM/0CbLWzGqMLZcrI
# data D+T0BTvJ16qykBhaypRaYmktdodN7wgkry7tRNcCI9KHqCW+WnUttrcqlbKubePS6NMi0AD6dJey
# data VwToYF7ZAslKR1r0xs/uI6FaZHSwFev3t+WK+7T7JQhAKLCjgq1wweITgTqcW3+R1XNYVoFpgC0D
# data pVVi06LT3mGxBewmONQWrj/iaA9Ka9cOdzYV2vnr9CFMhtWWivVJWo8jlDzFVjJlh5VAWXcgN02S
# data SUn/zpZJbRMIu8hnYlIko7f6G+C1ZF1W4Wl/+hHdPBOXQOqg4URRYyitQUl5b9/pYF46Jk201w3U
# data 4SxrpEJj6uoOq79RwBrqLMUI0kCrsE9ilF328R/sQF1B0AVWcQMrQv0t2Sqly52jgw1CWH9OcLgv
# data nE0K9j2aZ9v9Ca63Y5wKDB5kzIdmz3pgluzGk4wsVIGnbZUxdT5MXMU7ePMIfNLEsao6NGQasxl/
# data bz8MgN29Vmu5DC+l7IqhQGqHxEOUWnyMcDy9S6r1gE2ptvSXYou2BgjyDnR2hcrAXJkZVl0mHkNF
# data PzQL9H1ciLTzMKneH+zQV6QHeySxaQ/U9VtDB8I1N6nV4/skj5HtnFnVrECo8fcexaE1W/sRfke5
# data VhZMKr1LBb1d0jgOnjolkEbKsUXZVmNGqK5ImrWy1bfrQOjACItUgaGT4DDB1R3FOvJUNRFSrLp9
# data nHYai9Iba8k12gslqmQNhLOV7labYg3o8Oz2xf7WOq7imRO1yAsGZkybNk2+CuQV+LN6cJIieSmn
# data kLcCfoL9WHphM6OEKqTapy2tI0N8niQYvQV+r6772Jth/NqopdRoy1nwcWmNGC2ha4zgqn7dFYGb
# data ehMeBAvi7OmSLMa+QKpmgmU1npKdpwQzQUZth0b7sqUOGaoctmWgZM/BkUFghL2Jxuo/oLvsvb26
# data 4gWg0ZEFBZEoIjhb9nT7cq38Kit3P04ol3NmzSAZ1mkRZoShB6u7g9WkFZkHrI5heWd1Z/pzq5Td
# data iQvDBZs4bYFDkvL4jxT7DyP4Oml5iMkebNcopqAm2OETVnd0Ipez+ArEoMte1QXSzpT6XXVJqJYU
# data paCFzD1Yekj6WFJSzzuICpBUNY4OFevT28oClZXKP1QeKGjz1xAaSztCDfWB0n1ifrA5VLlP7wkc
# data OWqVnFShoaJAI5bZWBVMO+lP3S+lfelohWqOy9YIq7XCX39Ed97qD2lRpR+1hhr8ByUBLvBXNEkn
# data ntECtY18gKZUvJjuw+YfEBfSbzf5OElabG31Vnm2btlBZP8JLZzsEiKCFDSsnEpwoGyqDg3ss9pO
# data h473hfurtuhks0B737nWGVIKFnTyxl85GN6LCVLReYN+ARfz0LtN0o/oXnRRo//AiaBvGH3slvZv
# data lyDrOouUs6Zf2CnoM/xuMMfuIhfg5znQKnlBjTQna0NVGaHSXOElDJCTRgcGgt118FGqfFKQOyLk
# data 9AUKsgkTWnKVTVqU0mMsI1iJWYu6y1dV6G6XHszXrcVR00AA0YXQ4SKCabAAumtTrSZfYKBbzguc
# data KA0c8NmCztTby4qaQkdP85DOKSfJeTAwMNBG0ifQx3+0WIkfL2gLFDXLWiTXkzbnQFuw+7DIm1XI
# data DhbkMtp7WJo6cGq0/1BwSLakHYab4Y64tB+qJD+XPm1geMjfBZBr7ZG9Wr591mCNhuS5XXZmqtt+
# data qBmHbbStRzheztliu/5jnaEDVcwkG26YRcu9IivUOxLWqGD2sCiL1S9O1Wog6W7KtUry9YrSjvDQ
# data tfPqevmM85eCXncHgF2FDpWSG8r9A005+KCO4PAxf91+cGagFM/Yq4jmeBHx4xKOagqDnc1jEKav
# data WmNdPGJGBRpkh0/ZTGb1NgD/BZeRuujSTDrvwtsf5HxdXrbPF42x8g+iy/6a7nAEru8SeC1lgtoy
# data cLrdrZU4L7AhtUX6YuLoy0dA5sK4QOeQrl/IPhybs1LOb/TnYilpJzkpkEVMIF3OK7MqG4OFeVK9
# data CjU3+Q9USHk8VF4jrVoYRKxlptqwYdlbySxf/egwGpiqdxGnDUhDuFfaOgEBBf09BBpJDv11Pt0q
# data tjdDDBRbnbljRQ8MuA+00V7qL08js/DJi3iAcvtg9onwd+Hz5y1Y6TCfFMmFBiotATxdHeJd7c05
# data Ee6d8eu3S2PTbmJuiNsiDb+zn8NNwHOf7a1B0ufOkv5llmRP0i3V4EJgFQFcbvUZ7T8gnZknn2Hi
# data 4Gk7767KtZ9tDCmxaF9vRKTs3xgsCWRnTVZPxu/enRIhz4kRkdiGbN/P6Z2sMOLgSKbkJyjBMTxf
# data e7iDeY4uHEEYt+AAIUo6mee+XbgxkYwxEj3FwqzM9snh3X6hyozAQMnoUIl6OiZh010J39229ZGl
# data id/dHJeiHpiREGsfcG9Piovbbr/36P38S+JitsSopXGbE2Pj18XY30Q+nbwlZntceIz4XZPV0vkR
# data 4n6lgKa7C5LJDOX7M9MEt5u7d8YnROArgj3pumaal81DuWJS7BH0rqe4bWpRmIbkpKS4hNi4JPvj
# data k3ExSZGuuC3kwXFJcWE6Z0yb/sDkMDFj301W7uRN8QJcs/ZbDXVqedy6jdviNttnLWSKmIRY9eTY
# data sMsSk3bKgW0xCXI3kr351s7IA7q4mCr2dDxbOvQCqQEDJ45I7O/ptOqaxeFzCq4iVNwiYCHYTayp
# data JjpIi0Dqxmch6L1YkdSSGyrsDlvO6tXJ06bNePBsgA1/xtMG849JS13K3r7as8WZ8DKXxO+Im3zv
# data /PmeZfdOfyC8a7+2mGRR2ltDx+0j/s7McKt4tLdFtqsCwYP5UjYJ+fb7q9s/Gsyyv0AHPxrMxm2V
# data 4vz9Za3oXTNJnp04Wt4KvaWwrEwnhkNdxEONWYfb/V1D/tP6diQimuDIwXIpwWRlhA4Nyy0CbVm6
# data TtvXj48TQ5DqKvlpb36wvZ7MCswpnspOFMTXVB7W5pJXpT+1nfaX5wmy1ClPqxwLFKYFao5pJ3Xs
# data dKC/U+9WrJKMtC6COZWd/UKJlBH6shBMuAlF4icwC4lm9Y35uMYiic+C5E91RET+40Ftk8J1b750
# data I+yahEZLh/xVzeRuwmjc8HDBqN6RUist9QFS1qwByJUTCR79B2RxRflyZxJJj+SLRGbx9mAD2QlQ
# data VGBpP5lrteWhV8hJl0yKTpDHBguP+wuLZA92IL3BnzoIfVIr0xl5f66tE8H27sloVgYPqdMGDjQH
# data 8/bpyoOu7Op7tcoLBbcLfq2p91cI0WKDEvlR26xqXVQpkxJXKGM/tHXKzTbl9bqi4a2xCo+dK8hO
# data IQfnQVwLq+CTz2g2nS0Phw+fvWVxsj1N4+jwmNI+GbclkaOVlaHqWoAdsSv8BQZ8v9ShSMtbJS3H
# data UM4WmeSCVpCznXh1WL4hcnD/wTLZe2kdzwgXr8MDbdk6c+qMyeHShqRlleUabhPvu5oFGA80hypP
# data B2oLwmXns0ux34jLzq23pa9r5eHvF3uWcdDe+D45vG1fs7LcGuojfanlnVAlgFO7V+xDRGwXZc8u
# data ctose5H/sLavnSH80ZMH0mukHl5eYmX0jLE1O9PfdmpyuE7+f9P9te/PXqS3PyltR1K6keZOxaH/
# data VWC2mwp7IclJq7KkwAqG1Hs1Qab1VlPmlG+0AqZYfSdxKFNsrk0JNAzIFnOdFgePNiHuKWfr/udE
# data Lm1UYDD+59wmGdlwn40l/DMtGKEuQIBHahusof3h4qBG3gJQBV0263qKVKIxaQjxnyYRKM/2+xp1
# data abheqPV7q9ECjRP35wX6G0WIWWXBrA41Y8ZUm7h3qt85FX438s7wOz3vnOR54GdhbX1n8J2hr33f
# data 9U7vO53vDP0s/WdpP8vTBJ4Ac2Z7Rwfqw5mmVZ+p+3BFpwJFp/V9nPWnQ77mxB2J4WKv/Q3+OFyU
# data 81ZbI2ClQcvXigDsKrXOyZvET9u3htrtCnTf7gYpqylVd40LUfQuubw3Hx+sa2KtpaMDdRAxFlyy
# data uuW2toY2BUKTmoZkhMirMZcYLR9sJ41DlbtCrLZcPIfeyapbMsH2dlJ1vay2Xv/hFqkych6+X3bK
# data 9NXYH+3SHSBn7JP9ffjj0BEE3D4YzGq2SmSjYV84ltYPBdL6dNsaRNt1QL4Me9P9ucF0aen4fXmy
# data 50sj5BrUINRXp/fkVOWK35Batmy1k6Q2XKnPbFeijlktssLMfr3fXjdaSGNH+3xhlpzVNr3FWbQo
# data N9g+fFZXZzyAGtkpiN2j/8b+LXtnaaClYrIMLjYz3BbKIKkra8MbSKHR7oDwZSizwN7jGI48dqtI
# data ipVyB5849XD1UTYH2A3HCtLuQ8NWfneEON2BjFDVQdv1kuj05wWL8mQeKXzyXNXBM6EOVQH2kRoe
# data 6zh3brEu6lRC+lFhmkTO4MiQkOvL1hlzfokA5WB6HiargqdT/WXHwzdO/BMuEUeTnRsYqP1HRKKT
# data 8oI2/dLdIjkOiblkLjwP6IICsHaUHNxKLdQF6swCEW7baUk8g9lYa/VY2iIH8GnF+9CAArHWRoiF
# data XQyW2W8biBhFxgkBK1Ie0erBs1WcE2zP1o0UbUzhXXQd6QAkDh0Kyh5c3dqTFGqkXBReEGpftf0I
# data r2fM2+smoddqO/TPx63Mo//siP1HijXD/6/vxxy1Xf/75qB6C5d01bLyreGy/zX8jI5U+3PqWNs3
# data rhXg0N79zYOVh+Gu3eb5xlf2zSl2DmojnHAPPDhSLuYznGUr4jcvkxpA1ujIUXfiZtwXgVlytdZv
# data nBUoY95aq7dNbgJtG7G/jYpJ2j7dfjt9+n08Zjyo7OpkaL/O3P2DR2xf5z9ZoeSW0roW2SRsd0IQ
# data VbCt41xXSoxb2v95KpDdh32H236yhbFoiAgq9hfsSLWGSnTZ3Wd/KYVju+woCabVNmIVD4UboOTH
# data nukzZp7bSmdX50F0oK/6LhsWVA4Hs6r8FYdxqsdAxlja9NmzZwlXpG4iqlXXaRUMCNjVzQdd7C89
# data OdpH3sAjNSJSvpLWRIHM0FsHKERMqZmopBTvqrIlbu0r1HwegOKqSu3SMvIl26/1iaZ3HBvrNPta
# data Zdt4ZaWuf5eGGxa4/HOO60Hphhw/8b96LbnZoS1Ve63RvjwGl7qnr1NSSrsKG+wp/ojT9uedNXu5
# data N2Gk0t6BKZ1g2RhRmCubKXX/5Ou+oDBfZFSkjXB/zb2E/Nn/2Lr732mqawyOHIYmG7uIVgSz+2V/
# data Udvpf0CLpBVgC2mkHcwMJzsNVeL+G6rslGdy2Mbt9PMclAuTpvcefO2QPzVXawioP6NHnWuj9aN4
# data p/7hzDFMZbe6hTf2fhFps+BMZM/TGLPGYsvJLnG9fchUh1cJT/rNP8Lir9PyjRFEFzKPso6zWKjW
# data X1EWKmnVNbdG2bD5/79+7C64sc8nGuUusKYqHmNQbzBfkBIJub0LRm8iag51Dn4NSooNIMcZ0+x+
# data XzhB9GWD2x6QKnt4A7SW3DeJkFTjwAmSiXCv9pyOnvUJU6dP95/sDfqGtUVW2ZPYNisbpPe3yk1Y
# data vt5/nOafF3uWOd9kHmcWk9JYRd1Br7SLlGCJA3LfnVUudzNVWW3HgsPD4pIC/X36gN6ZryREZUhm
# data R7TRN85WV/k7a8akS9gErBwsOpfJC0o4i1uZTnZGH8r4v3l/Do+NDmX4943INpEDI4CTrwlVCrrS
# data irZvPclPV7oLkS+bBgoaI+2N9chnc1gDmgLDOYH0HHKJNPvGQTyPNMcLWY0/vU/wWW+O1Vs9+dwZ
# data /9cJUvGoGpSOhwQI6CMN2Jc6FioAm/Vwq6YL2CvIN9hdY+8e0HsgjqZZVRnh2qyEvNZaASXifeXG
# data 5I8G80iopW1d2U0qL73IqhpczjmOiDuVG5hrS/yy77inR5LSb6hoeKeF7nxWNJHzBvpHlNRlc4eD
# data aRmy9YekYrTXvjt3uEONDh6WVriV1RG+h1rG05iZhDtLgEXDcLhXLsXT1HxBGEVDwobszIhIQJGU
# data ANKOSTlD54JyVnXtZLkaFKfvJ2qvtz281HQFipxs9B8ttmqb9O855JWBgez+ggbJ9rd2gOnO9Q9X
# data ibYGcJ/pVWBjIWNYItRYhOuuFKw7XK2CrSfEy2UVM8ThA1ZdtxQTCotDVdlimbUNUu3zWUOdwA59
# data g8DpRnFTwY4s6aEBLgXEB7KxDaTdClysIBRW22T0apgGKTpp7PZ3epUG2LnSE9HBlKCot97ZGav3
# data EBlW4HiP3neanx6o9EX4M4bDxwKpIwLlA83VVmWOoDZhUg6zM0ZGj9V9XECwfqNzX6usJJjVp2/7
# data IZnxNluD+0Z7a+2MYuz70z6dHIxtaLBvYkei4l/BhKS75Fj2nabhG91lS4LcZp/XLDv07Vu7OQzr
# data en3SldQoue64IOjhilDXYamwk66cuwHumxD4a4npmLX3D/uH91lASgYReQns/rpzlvFK2/1lB5UN
# data 8vSBpipJB6zCLHsLhxRkMvPsXEDUR+q31SPAc523dnaqYN5p2SMz6BX0Kl2IbA0+7MQ7vH9kuDp4
# data 6qAGweGEIr1QG0tOjm18/txB8eEDFZqtjHGqRe6mtA2cdE03E8vb5Wd6ygukoac7zmfrdzlNsq1M
# data 7lyyvaSd6+qbTVr0/eSF7aBxksZmudtkOFvpHzgJF1ZFjwPDddKSmJ+8eXty0lj9OHFH+F1kVPK2
# data jWP1Wbf8KMU/VJgDIzX+ocxQ2YCyso/biI/sXzglu24OFcodoLKZ1m532DTb9qTZTDLY1uX3HpAt
# data KsNeaWSfkvs0u/FbckVpnwqmHfRnldtNlyyJcW1VZC9p4iVQkUHvud1O4f0b0nke2zEEOPHnjsiY
# data hLJgW7i8IpWhoTYAyj97fY2Rz37G//3BWyVaYJd+yVuLpGsbrG0RpjcdtQYL/+CtVmcvCBzwBVNz
# data ZPdDbwke1b5hxZ4UzZVbvIM5rf720vDeOrk7o8tutI/tR4mIPNsUtatIuYWgrlBD0/yNcQnrUgQ3
# data Sx+iNj04kiptvWD3KattWP9WQGqLNr/DwcphaRNbhS1SQ20sUmLQGT32ZiP9voOHvVsh3E+WzeAS
# data 0etkxxxYzWo7LN+gy9IOFK3F46b1wesy+R2Msxsd5GaT3irpK/rTTvjRpOB+2SBj7RtxJyTunPqM
# data 9Pek4oBSBkuqQyfl15T6g+2plq8zXLmwb9YPtZQHe2pCh3N1O3K4yKquU65FTy6IcLginly0AKZk
# data dvlbB0TCEgYt32mh0OYbxiSAoKRZirW6oqGCNX2h+k4MKS5JN26KhoBT/r6D/q4cvfU4tcTKObzw
# data yfnKrqFhZHZVTe9ZGq6wfC2h9CZBPujCgTzy/wH9A2ASIw7YObTcTyoFr7lb4hLGcNnIAAnXw/an
# data sxoxWc4M5vWRbesdhKf0bxfIzTi2cMQp6DqH0CL3atnbmuxthMhDUE7w1Cl/1QlxNhLo2zrEVQWH
# data BsT/4oMKS3UOUlMg9Y6ObhUcadY31VdKDSqcyNi/VxBKKwEBB1qOhPcLC1PsbEz2Epxu8HeJ7yjQ
# data 9zpqyC71ncBh8vrUItmVEkpvlZn0z6ZIWq/LPyCy2grdVj56OgzWR0eOK7kfGp5KGqZvvUKE7T2S
# data cOV0BqrFL559M1nODcgPmOiqsP9kl/+UbHPL0p6ypFmaNPamenGOtQU8BB/gXlYmx/HQmCEVsFEg
# data TT28i69xzP2QIh5tCrcWhGQd589uLENZNCDQrRR/fo2+vbIiS7dw68/tMPRXHJKNZdIxLz6siRyy
# data byvLR0xV+fb2bCnS2z8+SAzTp1fv103UsjKrV9Khc5tbQ4ePWMcbA/VccyyVb4KNaWPsDtdmyqok
# data PAqDC5sRkx1KZHOK7NloLVKBxlzdjqzhoXTvvE3v2C5stjGKLHVfTbAxW+7Ht1JBG4DqIq8/+7QK
# data tRbKPg3ZGNleJjfdA9B1e8L2ARH3RqiI++6LUN+N4REvv9kkfxt4SlTf5RHHsbgE+eNYvNrKx3g5
# data J16+j4/jTz7w5VY+J6t1MTzi+UuQvw08Jap1cu26jTHyFy9PCfppg9qtn3nPORvj5C9BP8mxeLVt
# data o5ycqD8lMvJG/adHSNZDJNtXJ+sj+gDjxMtdDRyWK+QhZ8oZcgLfx8bwiOcvQf428MQxmTGWg7Kw
# data WFlYLAuLjddHk1WsjBfLeLHykFMYLzZZXhPV+hgeCfK3Qa2HV+tZwnoZb32yWs81W5PVBubbwDkb
# data 5JwNjL6B8zZw3gY5b0OifuI0ecTIX7w8JegnvkqWj/IpUW3kwhfkESN/CWoTf/JmgzwnqhcwjReg
# data /IVkXuQb/UWifuaQjPlCslzFI14u3sBTotoUxyNB/vicqJ+S1SZ5xMhfvDwl6Ce+SpaP8ilRbY7h
# data Ec9fgvxt4IljUCi/CaY2Q+NmoXGzpm+z0LcZ2jbHyyF9JFltltk2M9tmHjt4lvN3cBIzbGaGLQy/
# data hWNbZIgtjLCF4fG/8scB3ssMW2TsLYy9JV4+6G+S1RaOMfKWZJXAKAmclyCjJHBuQhwPjjFQggyU
# data wHsZKEGTmiDDJTBcQrwc0kcYREhN4HUHz3IuZCZA4tYYHphFjPz2nVgBF29l8K0MvlUG3yojb5Ux
# data tzLm1nj5oK0lWb0YzyNG/hL00wZ5TuQpjj85pI8k6mfOloeciZRfhEFJckES5ycxVZJMlRSvkuTs
# data JMZOkgdnJyGwJDkbWrdB6DaObZMrt3HlNq7cJlduwzi3iXFuE+Pcps1ym5glMFD+EvSTHGPobRv1
# data X4x+itfPCfaznJCsj+gDXM4HuUIecpJ8Kd/x1XYu3c6x7XLZdqbaLhNs56CwY7swYjuM2C5M2J6o
# data n5LVdnnI1wy0PVleE9XOGB7x/CXI3wa1E+7vhOKdMt5Ovk9Wu+J5xMhfgn7aIM+Jahec3BUvf3JY
# data H03Uz1whDzmbSVJieMgL36VwWUqcSonnIR/5lKhfk1WKPOQ8Rk3hst0xPOL5k7fi7Lh0N7Tthrbd
# data cbb3k7947Qblie9h925h9+6N9hnyZaJ+xwy7N+q/GP0Ur58T7Gc5IVkf0QcYSP70hXKdPORUOUX8
# data oCg+x61jfZKqE0ZS5de0lL9mv/Ln58lPHsnmCekWA7xaZQ+xsst9+i49/TOx+t6ziraQ91CwvVof
# data rsoNNh/+h8PHO/VdafrHZPUJY7e+24dPhc8+ex+8/r1J/euu4Xfh6+zb4/XA+idUw+/GaNB3zetf
# data stQ/qRp+F/7Wvpk+/C58npoTtyVi3eaYbdsevW1TXMrOxKTY2x6TX7h9z5v20WDqR4M173l5PvTR
# data YOV73pz3vLnveYve8xZ/NCj7NF7tec/r/Wgw/w/e0j94G0gVSAb+4C3/g7fiPS8D5IMKWqy0YvlF
# data h9YW+zcc7F9tkB9pqO4M1TaFWtoCFYPB1CH/vspgc7MsPPWYVVdrVe0PpRb4K9KCx44GjxWGvBWW
# data NzeUti90MDdUVhWqGArsO+rPOB060ONvSrPSekIHS4INucHUk8GyfPk1t/qSYHlraDg/WFETbMux
# data vMXBpvJgc0cgrT9wqiHQcdQ62BZqOBHMyrQ68v2tJwPdPjgfqjwpv+9QnO2HzpbS0f60wIGWQHZG
# data sKHZ6sgNHS0PpR7xdxwL9ACIKkM5Xv/BnsDw8WBDfyivPXS0MDRw2GpvCGblhFIr/Jk9/lZoK0ER
# data rKz6UGVtsK3E8h0PHRqwhvP8rUX+pr7gQE7ooFfJFoPqDgFerRX2D8LYv3FBam9jK9nXwKPohGA2
# data fT+Vv29YWs+VrQLhyk7bt4TqDUHNwZFySdN8XaHyLuk0j2ToAl7R6GBdqKybFEFuqyYVAfIcbrF8
# data UmGwCnuswnJwK9A62JEqO+oHKuz75HS9vgBUZZ1MlZ4rSttfHKqukJ+ZG9o/OlQy2tcZKB0AActv
# data c7YPkLHLT/d1lAb65XdVQiWn/QdbR/uywWKh0opQbZU0VdsO+8sayVqlLVGQIbd9yC95tgDzgm3H
# data 7R9xkT7kiUb/keLgUIP8HNDG7du3bnv4vvvUVPl5RP0TnFPXJW5Raq2xQJ1RC4zb1BXG9cZSw6uu
# data VXHGKnWPetn4q5qoItUX6mq1xpipFqpI4y71lGpRq4wrjc1qrXrW+ETtNpape1Wb2mssMOaohcZe
# data o0llqY/Uj1WemmcMM36KsdhIMnYpp2pQ/62C6lO1Ud3F8R9wxhlGXmI4jAjm7Ven1DjjY86KM3YZ
# data kSpKTeFdtdrItWfUYiNHfZcZXZz5qPGUUax8KoFRIlSyels5+PYRo0V9psYpl3EB/9YaN/HcoBao
# data BCNbrWQ9t6lslakuZCU96nr1AjNMY9XLlWnM4cyPWc8jqp0RJ3Lt2+r7arWx25jIvGkqVV1gRCs3
# data VBTz/WIoWM5qlvF9rPGyegkqrzAWGvdC3fXGrXp04cM4tV79XF3EmDcZM+Djs2qeEg7NhVf7uHKW
# data kQSHbjTimG+52mfEqV+rOcbP1TpjPtQUqvdVHTRcyOxRyqtmGz7mjlTpKsW4W1WoJkbcyyhvIZdY
# data vllqdMORncaN8PeQukX9Fsp3wo/L1QPKRIYFKsv4lKvWGVOYrQlJXALdZ5Sb+e9Bosc5lsaaliM9
# data v1qmzlMTVLwaryKMx1SGmslYa6E4U92qDqp8zvmYtaUbzxi9ahsS/pwRUqFyAnz4ExLYZzwC3zKM
# data UWR1UkVz1SYls14Mj2caVyHZP6hZ6nx1t7oO6S8xTqAL17LCNDgwxdiH3uWoFejTOKOe1S82Nhrr
# data jWhjsko2TOMFVaJeU4vVY0akscp4VD3NueOMr9QF8KFDLTFqeY1XHuNq5JUFz33Gami5BalFqFz1
# data r+o5ZcClF4whRnlVXYxGFcAtQhlz/BBdX8jqr1a71GTWXYV+NnLENFqZ5YxKMyajZfORaZq6H63/
# data NWt2cf5y+Fmk9qon4Eu08ZhxPitETxWgEf7NV49pDforPEznm6cNj5GiNjBmB9r5nJrKsUlGQIXg
# data 0JXMs4Hzy5HzrazqOnSnBO5tYvyljDnLcBpHmGUDFMwy/oLlerl2HCu9mVUuR4s/RA8+hfaJ6mXm
# data a1JfoYOxaNFio1+1spa9xu+wgy/VDXyXjY4loUnj0IvX1ErjFVWvlkPj22iOy7iEc+I09y9RM1nX
# data Sihcjl6koBeR2EM8kqpSS41NyqOqme9L5rscvYiEvonGzVjKS8ydwkjj0b505NmvfsJc49DKa9V2
# data o1B1qViji7U8g2YtRI+G1PNokFf9HV+Qz3XZ6nN0x8S2m+DNs8j7RmTXpHaq2Wo9mrPKyIBDU9Ce
# data SLThS+R0hTGJMW+GU7HGHYYLO43g+C3QtRwO32M8qcqwyywk+BjvUtC5ZOMCvESJmo5dRXLVNcj8
# data RcabgfeYzzjLOb5WPYe1evk8Bx3ZCQWPMXuStrpnjT6sq03NNZ43PHDnM7UCXVyC1idC9wF1F1aW
# data wneLjdvRzvuQ/k54+qzBqvCDa+Doj/i81nhEjTLueNa1RX3CkZ9BY6yxx1ivZsCbJPUOHuR9fMku
# data 9UPojzeWIo14juchu+VqD9xcj9foRMK/hvoXVBJjtqL9P0DLU4zn4OpatckowV+ZxjI4t9Yw1J8Z
# data bwd6Nd94Hovw40cNvGwVa3pYRRkTODcFbyJ691v1lvqusVa9h82K5vwIDY0ydsCDa/HA6xh7lXGf
# data MU0ZrHEm9r8YrtSp+4wtxh6uXoY93YJkb8U/NjHOdcY81pFslOJDrjfalMIb3I9+fAdNmohEj2AX
# data lrraeNn4FdqyQB1jrrvR9zxWuI5xfoLOH0GLd8LjJ/ElzxvvEYVeYu4kNHEF9CUZr6s/8j4O/1PO
# data +MvwKwb0lKiH1ZXGnWhCJDRnqkXozd3qRb5JQHK/whry0REDOZ/POffgrc+oG7CeD+H+enShDwtZ
# data pC5TMcarUPsB1nS7ymGME8y9Td2E7a0xniDeZDBaF9zK5noTLyC+O4MxLiemjEO/XmQ117Gql9V5
# data 6PBP+bfQ+AK5pbEKN9ryE/W4sQSurTcOY3sLjR60Yb3agt7FYodx+KqveP5c7eHIzcYL8GQtOrMJ
# data 7q2F5p1GFXZzBs6nGBehnW51qZqBXe8mzhxAoml8akJLF+OVUtH4w3yeZ6zGi83Dfifimd/GIu5W
# data d6j71BF0qpO1eIyFrH0V2vC84VRxUPakKlXXo8fz0JcK/NM7HFsH7/rR60no3kpeI/EqW9S70Hot
# data 4z5CXEmBF+9D2VVGObFgMRz6gDV8rMd9EoleouYS5VYZi1QjEfouNcWYhkZdzvoeYtURSGsAHxlh
# data rENz3sZSWtSLxnLjTSyO+IN2JMHb8+D2BYYXzpTAQ8EgU7Cs5fiqauT0JLqwFDnFMePL6MNDxnQs
# data 6DnixFbofRT6KpD4UuygGf6uwn5/jAZHo02ZvL+U8fahrZuJW/PUjejJ79XvOCMNal9Udxvj8AJP
# data Mfdy1QcNsg4vY2er19VvoC8OPrvhexyy+jlW+7AaQU5/hd8+aM5ExpFEh4XGJOPPXLWPdfqwo7VY
# data 781Q6+Ob+Wj0s8a3OH4KeTWhuQuNX2CP+djyXHTtNeaYT5z8UnvOa4gQVzDu95g7R9WitxGc9wj2
# data udwYYe710D8RnsTA1zhWfRUzmdozfIi0b2P8uXDgVvVv6k14vQSfMMn4JaP0qTugJhOdPghC8xkP
# data qamseDyriCKKXMKa18MVJ1Z1Cr2IwCv7+H4c9vwa/mkaq98GD24xzlOTQY478FGPghfi4cgCKF5L
# data xIkkAt+E/FYY4pX3QFUsPioBaqLAGncSuSsVSAJ6vXDmVbz5ctaTyOo/g9abiSqLscpt/O1RD4EX
# data Io2VxOJbwKs3wteFRi7j3GBEYZNpjHa98Sz8isW6TsD3Z/Gqq6HgebiyHzllc/4v8boTsfAs4pwg
# data ocXQ9d8S/43t2AA4iViwhL8srGYu8luLrsQZ9/L8LDR+jJQLiEtfgj9MeF4rmAAbi2M9y1hPO7ax
# data AZ/4BhayEE0bQuYrsbgUYoxP7TJOIcs4ENwyrLlOHYXrkxlxFmNn4BWi0LPJxmXE1PXqSbyBePub
# data ke/HcEk84GStObOh9jYi1ROMPU8JYr0Xfq/Eg8XiFz6F8lhWdTNo0StYk7jo4NtsNCeSeH0b0TSS
# data FS4ENc/Egi31sNEMfXtAHylo3iN4nSXGxSBt/Dz+ewtreJXIvhxcNIB+C9Z2gXXEy7wLwvJA5R7N
# data 8RfgqxdfNoFvwYkggsX4hhjGDOFbXie6LCdv8EDNMqxJsOUEuBRBDrAOa4qDimNI6HxVo06A8VzE
# data k+fhhyDQWGYqAm2ILH7L8wSNodEnzliuduDh5kLXq0hkF9qaw7sFxgTi0CdiqXBhE1rZhSd+SXut
# data SVjmHEb+troCzfuAK8Vqgox5B+c/RdbyAGM8gsfbLtmD6sabLUcvjqrHwdRL4EqcsZdvn4OHu4zH
# data iRXi692aqseY7QJsc4bxAP8eYr6njEE8025Q72J4NNk4xDpSiFzv4kfc0FuER9oNapmMLY+iu1PV
# data 7fBmK17sd+iLhcR24dua0ftHtP/4AI6vJ7/YCDf/CuLMwPeuNf4NeiI5ay8alQxPV7PWVOjCWo3f
# data q+3KgY4uhI5Y6P8f/L2phANF6kaseiM++DBYcwmZQSJjvYT9TyYuVWuK96DP/wGSW4FvfwPpjUdb
# data vdDwGJjuHvi0AN87i1Xu0pxZyNXz0MBJxIzx0DeJXCkeH+wwUuHZ+XD+U676GA7GGW8o4ZjYw2po
# data aNSeuRpPsB6s/DEruQmU+LZ6wBhgHUWMvA5NuZIo8SleYDIe4gyzT+F1IbpyPlr6fayxDRTxCqM+
# data p9bqnG85keZi9PkujU0/AUt/gnWdUZLlpPO3CivKxHN0qelIfBf/moiy94Ezc/GQu1jvLXi3b4ND
# data VmLnD5N3zoOKMuhLMWqY8So4/RvQ8R3qW0To5ViACR66i5Fvx6deIJmt8ZLxqPE0OecOdDWEFpaR
# data W37CTJcgy4lIXiLlm/iuZ8ng3mCMvWjuLVjau8Ts5YztZ1UbJQfCkuex0izQVoBZLsSjdUL7OnKl
# data X4OvEqBIYs8upPyVut2IN/bj/7+HXvwIC9kAxX/F3irIQecTSU/BkWlkTe9gG+KZvHDZgHuzsX/J
# data nR/Bny8mp5qDbqTjDy+A0zfg9/PRyDqiRJpgFlbQqi6EIjAZM/8Imk180lK4Nl/9BcvyEmH/hxWs
# data wb+dxiru4KyD6gl0bzZXPYROXQjvN0LbHHQlnjgmtYJLjExjBchvFl5sLbHlWTLU76ADeVz9JOes
# data Aa/WgswikPJJqP8OMh2HLsxGHmngvTXE7yuNP+DfLkJmH6MfjIMN3Ig0LiQuXAUlV+MJt5H3zoL3
# data KeCON5HPCTxBhvoI3Z2I30xUucT/O/BGn8Ld2epl411G6lIPwonVRNVJxg1KkNtnSPFCZk1Hu69T
# data AXRsk3Geka3xYAp6sxJuxBqr8FZu+LweL/8qEn+D1dyNt/NhtROw+9XqCpCiT2OiTzlvORnGNij1
# data oAG1ZMcn0BiXsRNOZHPdclZM3o5XwPNgQZH4r+3kXd3kFiuMHDQjy+jQ/lLqHBfB3Txo2UIcWE5U
# data PMJsiehKFd5uo/EtNOcwaOtWMpLvcc0SxpxhbGI1MWQCI3ijZMaPY/Sfc84eMMntWGc2sRYfSvRd
# data wxgvMd4C9P5aJdninaw5B3/wOc+bmLcFjqwwBLVFGP+JDv4QffGi4ZegLXORifjSlZz/U3zNl+jK
# data OvD7DUSbm9CAHGMD3BtvfMCav0SuO41jUH071v8KIyxEcpdinRHGXkaQDGcZWUk83ms12GESGtyE
# data r/o2yOEKtHERV0XgG2bjy1eDfV5XW/FSmWRvz4EsLSxvMhrjJWZMZA43FO0kCl1KBN7CKmZy7RZD
# data 6it3Yb/LkGM5MTBF45hUrllK9L8aTXiLuc8ow7iEvGoptG/CapOMXyPzm5FCGp74x8zUgY0Lrk7h
# data uyuQXYohOV8X/qdW/pNhJNeEzUYhr73YsdSQksjp1oKdTkFxMny9n4i7kAzhPP7lY6PYEFq/B7vK
# data 08hyp/EodHxK7rdJ7SMy34dOzUErW8hnR9TFIDsfnL4BnCdcug/v74KPLihsB92dUZs5J0NHnJnE
# data 8GvIeRuhPRl0Fw0/1iLVFI5lobOLsLFeVrkGjbwJPDINibiwxCnodqP6CTq0gnGmgLuLQCUxIJk/
# data 43lr0ak7lSAtFzK92MjC81yMvicZU7l6luog6kzTtnwfnNuNlNKJ13vhzC60IxsUMgXKbsNylxjJ
# data SCQGu8lFW1az5nmMdhce2AH3psBVYgp6/RkorR5b/hyPejP68zE5+R5dOxuFliUa61WSt7qZXyqJ
# data N8LTXUQj0eozILJHdGb3pnoAaTzEp+vRXMHEHxK/mrUPIx/SPn9UPQM2mYdPXa9rjW/Dg0XMMUHJ
# data v4n8DSHzt7G6Gaz0Cq5Iw7ZWQumX6IR4h0EkIPXXx7CRe+H4crTjc8ZMYG7xiCVE1m6ObDTu5N86
# data 7OgRqP0C7yS2eDM8OYP+JwouIJcBGeI1FpOBvQpFT5EpecEhTxvRnBWNB1uLX1lP3nQTElnCzG/j
# data N1+DE++j1yPoutQ07IroLtYfYUg0QquRViyzJuPVtuMNXMz/FbnKq6oBVLZaOVllJBr1azQqBN/P
# data 4EH2IoEVxK83iHyrofsysgvJS3vRgmvwRDlo90usczWZpxc/vAQJ7uPbhRq97yCi3w/aB63C+z34
# data 2vk6vnRggR+zRqmdphs3MoKXY99DU34LB3YQxy7GQpZwxUp4fgxuSu6WwJgjZK2/ws5uhBaTjDIf
# data fD+LOQSdNzPjM1wzV12GfG5TV2NB8UTWZ9H0RHxUuiF1ySV4gDNo1Eyk+A5WOROuTDYmIh9BNs8j
# data 393wdRrUrEJrXkdm64kiPjBwms7ybuLfXqj5Eg1JIo49YzwNJxfip1Yg5Viu8EPl48Zr6o9csQud
# data 3g6W8jHaAvxytRKUs4rZ13N2B76VjANpLWEtnxGVloF/vgffp8GxKUSJeTqDS+H5fuNB9HEzeiv1
# data uAHspxubPKUkOs5lng+RVxfxtYmZbkDqtdCzlvMGkUYEdrcHTYxh7cKlANzvIirUce3t+JS9oOwI
# data vM1dICMyMDjzAdeL9zyfqC120qzuxQtfhSW8SD65El6uRG9jWHk0USCeoxcg3SvUD0BoL6E/W4w8
# data znkBa1tt5DLXfVB1O56tGH1NgVufQF0Ws4dAbtOJ7nvxq/OUYOK7Wcvd4IVH0KjVaFAd363Cp7qg
# data cw3RaiYR9XykuAAalzFqIrqRyOq+j+2Nxzp8YLlVXGHg3VbA+TRkdh0edDl6Lx2CSxj/cjDNJMaI
# data RisvNqR+HQGvNoLWBvASS7j2BPOtQspbyCVdaNoleKcH8aYW2mDwfjlx7wLQzXPGHXDzTxr3LeJz
# data LNr2G/zlW9hkHfb0tsa168kLPwYbL8G3rGe2Jji6CE+axpX7sYOv+OfC156H339B9THKRiLFb9Dk
# data 8VjiUo1s4zj/1+QGPnzvLWjjUrTpEMgjDv8rniofyT9vfAff3IQP+jlIbwuWfSv69Yr6Nj7wRtDT
# data LmTvgQdDvJpo/05mGsH7pLCqHCzmfFbGykGaYq0r0LA4coUFUJsHVU+DbxZw/kJdF5DceR5rGYcH
# data KcGe38B/7SReOUG5sejcXuz+OXzURejDF0qo6sAPNhO5skAc+3R/6bDugs2E020al1nqb/BsKbbx
# data DrTGsK5LjavxgpsYycD6Z6mZjLPCkBxQ9Hcl+jgJH/w0+GcD3BcruEidB2JehE9vJ95LNNgJBy4j
# data E5mIbj+CbT9k3My/dcZtWJZ4tF9LpgUquAkN/AlrwjMTtwXlufgmE9mIxXSAXHZik6eh2QU374Er
# data 0gd4XHdORH9+phbgDU8QifLgxX9B6WrGvYBj0hGYirbuRd+FihLomsNoD8ILL7xbgfZfjSzXIYWv
# data OHs1Xno73Hoam5zIOCng78VocZ0Szs8wPFjJBLRqIRyapTOQnaDEONawlmh9Ffnx04IjlaCWW4yH
# data ycNmgFp6dT9um/F3vMPz+IK9SMrgrLXMMQ//uYL1f4mNPgEquhALfhzK9/J5DTpnYOEL0N9roH8P
# data /vkh5B1HnvxHJLGWyPItHVHSlFSCV2GJATT+Fbzv2/BkOTl1inScOLqE46+B5ObgI9PJzNYiiZ0c
# data WW/44MEKrO1V1laFNr8F7ltFLNgFEpoLdWnwI0fdyRmLoOFtfGQmer2I+daA+YYY8x74eg8Y7odY
# data 8YfgiVeIyJ/CnSfUXUY6nGzTlZov0fEpaFk23kZqlDcZgolmgwAMjniRzhJiYBV5Vh8R9WWknc7M
# data E9HRl8kulkjlCB3HW0HVNmhfDucvB3Vdg/7Eo6VNcHUO8p4C595BF6SCu8S4G7o+JW49g7eJgR9/
# data Zz0fwJv5+EYD3zqeLHkB/B/PfHeiyYtY3eXI+APOm4v0bkY676I1F6sriciz4eQO4sdmJPk5K3pC
# data esGsYgm+5BV1HbFb6i1NaGkksc7UvZDl5Bgpxj7i1i54Au4DKb1KdJptfMiqdxqPKVnr1fClC5+/
# data hPMlAp9nSO7fhHUmgdUjjceIkVdjz7uZ/XXoe5VR34TXnynR2Qik6OVTpq5LLDEkcnfz+QYwzwXk
# data cilcdY+aYoh2yoyS169BlldDzXmGk5jxN676GznnvSqNuf4Khy/H9j/lDxswfFhRLn74GbB8CZJ/
# data GrQQh/ziwCRN2OB2NET8mOTBk7HcZ1ipxOrVSurBF/CXjLfcpbssaWjiXHStCT2LZLWXgqF8HEkw
# data pCJ7Dd93IgETap6AJ18h8yqxNKzpRvR2gvo2mrmReBCppKK5Sv7DbvUccTVNW+bnyMCrvmMc5Ijk
# data yQmsZR4eeI7MjZ040BxoI0v9E7ZbTdxeo338g9AzAapqef2A9f0Az70JjnWxlnlQgj3ica/FBo8y
# data vmSm9dDoIwpfwBXXcPZ2+GTjCR/oeg/ftPBvEnyZhZZkwKEryHWkRraLsWYw70xw4A2MtcUoRn/+
# data wLslSGgKdpcNR6Q3mYIGneG4S2rqyC0SScURmyW7XEv8F09YpWtpC+HJNN1Nek79iNl6iMgpjOYm
# data mkVw9mqiy3KifBYauIRxd0OhVGKmoCNrZT8BGn4xkitX3yJ2vKRi0HvBkxlo9xzynygQ3zK05X5D
# data urLSJ2zn7wy8m07k3oxMF+JNbsGr34P3+woKtoMUulUq3CiB64LharnydSUVlEhjKXy9XGrwGjd2
# data 8/4NpJWtpGq+E0tfgy00oc1pYJ8P8Sv1WO99xlv4WBcYYZLxItR9jJfZA33Zxgo04O+c8TkxLB7c
# data /hTIpFfvW1jPNxfgO5LJkFMMyRnFr7/IClaDhUaYp535l/HeNBQzZCKVJfB+HfPLXoVF0g/ltV1J
# data 5/5Tzp3FmvcagiCSQGLn861LKmnEiP14tx2SAakodavxY2iWzPF2PPhGolEkPq2O0UfRuUKoD+JD
# data ovBEa9Dsycwyhzl/xXM7kawT2f2avLYZRJOFls5kHvEHU6SzxlouMRrg416ksgev/BySW41t3spq
# data xd94sAU3dvwjokMpmCAO6j7maA6I7yYkfxu6cBPy2kP8Gs8s040gXmEfWUwqckzRSO15MmrJtKVr
# data naN+BwcrWOULsguFoz4VTXb1J/XvzDdL9UPLIXKQzaz9HbT1t7K3Bc0U7x4CK8wzfok0mtHOh9C0
# data I6x4FVQKnZ9wVgY45368dYTxE2Wqy6FVkONyjaVeI2950HiCfLebecchravAujOl/wWdbVjqd9CF
# data GDDlXKNZ98PWGlcRa+5Um9G7X6GLKZy3U1vNc/BvMtfJ+xv5F4kuPETOeBfYcA+v0sO4SG2Fcxcx
# data 0m6ouB45J6Cp45RY271wYgke5xE49wqafg9ofzJe/7tYeRqeVNZ0AzySmP1jPPECIqpUcG/Ak0lF
# data ZRANmqgzqhTo/RhflsmIXjz4GbgrfuRSMmovmNCtz9lIXvIsiGMmtrEQz2JCxa2aJqn9GmjkdMaW
# data PKlE14jisKC1huxGmoCXnmRcij1k6f6DRJQhfEgq+jnEPDPQvLuRaqeS3tbfyIWeN76rPegMqLwZ
# data 6Up1dZ/OL29Gt8bBtzkg06+4xsOqLzBkN8Ze7CgVbzEBK3xJ7/+QDMqDr43RfZSpxvNGvxJfJbsJ
# data JmA5j+E/mpRkXddB2YjuzMVir7E6XplQla6zyUh02cRaYpGs1NYG4WWOStM7GQqwuuUgxMnGt1nJ
# data Y/jkRKSyktnXYzkeOJmFXM/oDvsEXf36b7g3Bz/xY/Wwpi1GZ2MTwTxxholeXqLxoUN2Uan/gbqF
# data oOFd6E+q7kRXg0qlRjAXf1CEJe7Dev2g6leIMRej9SvJmXbBD69yYOegEvKaRejWOHzJeFZdyzdN
# data aEEMOvuBkr0/y5HfD/BoO9CjB0BS70LvJ0ScZqJEGbozAUmtRIsuBTG8pHJA4hmsYyOjeuFmPfS+
# data CF1ridqcSSxwo4lSGxxnTDfWMNv14APTkErEg3imLfAxGc7+CrTiIka9qqv3Xeq/sKiPoYVMCy2W
# data Hlgko78kXQFQ0VLjFo3SJPe4lHVORBMmoY0v4k224COXoz9PM8sXyCgJGYonNIirgvJuNKR3P4f5
# data 7+LTW4y5mrxgr1GDXj0PzkgxZO2peArBSDdIPQEOLJO9GdKnVYLgpJ/1BJgtBf1/ldUfgS7px86G
# data Xun5f4XWb0ErYqA+Av13GdJruhy6YqFpiNdqVvkkWcVJNQ29PIa3XYLV3IN0PsN/CFKNxFqlsjwT
# data HNaLvd/Gaoc46zZtqR+A9PZC+ySp9mnv9QoyfRlc0MSI+Vj0l8pp/B7ue7B8E548ayTrPUFrjWvx
# data UVJVxQup2/DCu9Gtz8Ay68nhzsfmUom2IbDlMvgSYM7xGvWRQ6ANrWSij+K171J/Yaw4VqPIP5qZ
# data v1wjnKWMfT2eupf1z0LXN7DqJHTiEkaZgkwfhsoniCYfo3k70CsHWpLNMTIA7HAG86SBizbBVfwf
# data 52Qg+SWgL6IL532JjDJ0xfN6VhTLiFOktoc8dnCsCf2Jwx9HMobUrAWbeyXPkN0HeLMd2Nx5+LYz
# data 6K/0c71KfMgoVvssOdpy5NyD3UpH2s0sUuNPwjqzGC8Jm9gJFXvARV+CFYWLVeh6JOuL1IjhLo2d
# data U6RaBLrYpGfYZaxifTer7zF2pq5UfcrzGnTgJTDj3SDRPBDBXiPT+APySkeXSnTmdicjzWf1+G1B
# data 44z0lsb+UrNwYVdrsEzpt61A8j7i3Cooe5Vo9yZeZgr68BwWIbu+XoVjostp6l+Q5lZmr9V7YVbh
# data 3bcj/fUg+6fhQaSSCtRcfMwebDeObF5i7C3kIMuwqDfRgIk8jxfvAc+/DRI2wey3cXUKFjzD+LNG
# data SnvxlFFQeCnjPUxmXoUWDUkdGD1JREp2H7MN25bYtwravmDEo3B7uUbhEch0BhjjfXh4FNy1HAx8
# data OfFtFTn8i4ZE0dXYw41E4STWlEmcXI4kVuu8KAsUIz0Hn9GKvZCrGlkg8EvIe0SfUoxpIN5PiEdS
# data mZkHJSGNQ+ydek1ESJCyqkBqf8Muu8D9acSMCRyVToQXO2ohct+jphnT1W6ukL1P4+BDBquaJ3sC
# data sKDvME8Wo/9JXWLM4vrHwBZnuOJX2OkD6jIy7SfUTbrWvYTPGcjhQTyVVLXbsKkIMKJgnli0aykr
# data WEhG+Sw8XIFlvqz1cjwavh796EIHpfu9C941gbo/h9svGLJz7iu+8+nuZAs+ezzc3iwVYqkQwgXh
# data 7/tY+FKyxS7OasMzyF62iTpLlX93YoXTeT2he21x2kq2gJ1iiPTZstcX3U3gSvETCw2px82Gjlzt
# data LaKIP9ew+gQ8vfTtL5PqBXY+Gb26X9AbWfkKLO5aEOGjrPoLHW1n6TrGC6xA9hVtAd8uQxp7GK8L
# data OUgM6dV7dJbg8e/llawL/LwXvXlMfA84fhqa/JxxPpyUFeXibybw2YXVvM661pLhrwNpDyLXKlCL
# data B193MRYk/fBEtOELVn81Hn481GRiVbJvOo58LMUQ1H6MlUkdbaMh3m8NllEAL5qIdLJ3agt6fyea
# data +jTWZOJvJ+hdDrehU9cwVjsxOxbc+AVW/T4SW4ueoq+gqI1EwXnE1USkOQU/XwcGnIP8TPDMXfDE
# data B+4oJ3bXK+nK/QJrmEaMfUAdRud2MYKHCPkVKHcmeP5ayez1Du+VoI1YQzL73ayjRWVrvf8bOHcx
# data 1vMWnDqff+OROZKELzuhLRlKT+i9XoItXVj799XvsfpVjDsdTi7BpnbDsfHg94uU8PkzOIAXU8Xw
# data 8mX1qPEbEE4c1+/ibz0otAQduJbXDeSCb8OfVDLTWONhbKUdb/exdBHQgml4fNnVtlRJPyyKM+6C
# data 02t0B3sOGdl8OFmEx90rtVz1FHhT9t0+z/G1IMFdxtV673UEqGAmvu95cMVeeLESn/EAWnkADbvP
# data kAxqCjJag8YsM2ar08jDbXSAkPBP6N0xUG2WUsTsHYb0yofwWo9D/2GJwsSu+9DebOw/n3W+z0oW
# data aOt+BVv6K2N8AjIwiaCfwp9n1D1oi4EHGyGWe3h+E8tcq6TD/isy3Q5ouBh6U8OZwQCjSzVvLnFF
# data /LfUVaVftFj75gcZ+wnmrEdvmqUGxjUOtOr76nY84Co497QxVV0m/h9/kAaiLua7JHi3iW+mGW8Q
# data YZ3wKYmV5CGHY3L3AKhc8vbvaU2VmPqlqiEbTSLb+Tt6KJnOYuS7mOxiPJS5wUPPoyGZULgP/6bw
# data mOO1B+kCkd+JFZ1kjfvgzir0ZoJk8XiEKax2I1S9j/bfh3TbsXvTkPrLQqxxLxb8PFyp1jtSb+PT
# data EmIg+NyYCo9/AjVkGIbszJIMkSiA/k2BU/OxDskrndDfxJiCLmWvnBcpPwKN78Pvl9EODxrVpu7A
# data uz1vGFDWhWZOxHcJCpB/85DMfvzSa+jZWqzDacgukNV4ivN4/ZQoKfutLmHWy6UvgM4vxPMmKqla
# data 3E+keZ5X6TIsYMREJHIXNCw3FkjNHi9/EahhK3R2QeE1SjpfqXA3xihBgn9WTxiJ+v0suP+yYDE4
# data NQBFVxJbI/C5f0a/lyHnicx+D1jvCv55sJSpekf1JGLpOmgQlDGTLHIJdMWBn1zQlMZZl6CLa40o
# data 8hwHdnG15IJQ8q9gDpN4fDMcB30jrw7sQNDAFcSTn5IdVmMdDvyaG1QpuyBXMuaXXN1NdI5UkfrO
# data g0wsa57xO0F+Bj6eM31YYy/e508aPa8yCpTUf0qQ4ySOpZDbLsYbd6BNk3RdeSYr3IO0HHDqUTRq
# data Lr4tgWiwFn9ZQjZzUsmuwUXowxpWfRg7nA02MECeXqLrV+jwVcSDVulWKNmjWc26LoDHI3rfYQvx
# data bSF0v8l3snPdzXeym60Lbb2EWaZzhexklzs2fPBD9s+tg/JmZCx3bMw2NqM7siP6cySXiRYdVrfq
# data +0TeRfNyOEPqZ0+S88s9G7Jz7nJ1FeuTuB6PP2yAZqdxJVx9A43dxJolBjWBoPNkxyXefZS4CSWs
# data XvYEPGus1lxeD1cj8flRoMdl6OMpkOk4KMpnbpGeiYdajG2+rs5DEz8gAuziuETrEbT/OV1NjyHi
# data deA7fCpPa14M0SEeTyYZewFx7FXd9bsRivqZUXa/vgki2MtMEVD4rtqGjN4k0k7B/8r9Kl/CgyYk
# data MUnvCRaf8IamcwF56XpsWToZ0Zy7GA0UP/QFdpBkyJ7muzX+aofjIrtSqJnOjM8Y0u1Jxy9tEIM0
# data v2VeZF5sXmKOM8ebl5qXmRPMy80rzKvMq81rzGvNb5uTzOvNG8wbzZvMm83bzDvMO827zUjzHnOK
# data +R3zXnOaOcO833zQfMicbT5sPmI+aj5mPm7ONxeYC82nzUXmYnOJudQ0TYcZZbpMt+kxl5krzJXm
# data avM5c4251nzejDHXm/HmVvNFc5v5PTPDzDKzzVwzz8w3C8xCs9jcb5aYpeYBs9w8ZFaaNeYR86hZ
# data a9aZ9WaD2Wg2mcfNFvOE2Wq2mSfNLvOU2W8OmCPm981XzFfN18zXzR+Yb5g/NN803zLfNn9s/sT8
# data mflv5r+bPzffNX9h/tL8lflb83fm783/Mt8zR03LDJrvm380PzD/bP7FPGN+bH5ifmr+zfzS/DtK
# data eoljnOMyxwTHRMfljisc1zm+7ZjkuN5xg+Nmxy2OCMdtjjscdzructztuMcxxXGfY5pjhuN+x4OO
# data hxwPO+Y4HnXMdzzlWOowHQ5HlMPpcDuiHcsdKxwrHc86VjlWO55zrHGsdTzvWOeIdcQ5NjjiHZsd
# data iY6tjm2O7Y4djj2OvY7vOV52pDv2ObIc2Y5cR76j0FHsKHWUOSod1Y4jjmOOekeDo9HR5DjuaHac
# data cLQ52h2nHCOO1xyvO37geMvxE8dPHe84fub4heOXjv9w/MbxW8fvHL93/JfjPYffEXSEHO87/uT4
# data 0PGR478dZxx/dXzu+MpxadRlUROjroy6OurbUZOiro+6MeqWqFuj7oy6KyoyanLUPVHfibo3amrU
# data w1Fzoh6Lmh+1MOrpqCVRZpQjKjrq2ajVUXFRm6N2RO2M2hP1vaiXo7xRvqisqPyoY1H1UY1RTVHH
# data o05EnYzqjxqI+mnUu1H/EeWPCkR9EPWnqA+jzkR9HPW3qAudFznHO6903up83PmEc65zvvNJ5wLn
# data U86nnYuci51LnU6nxxntXOZ81rna+V1nnHOjc5Nzs3OLM8G51fmic5tzuzPZucO507nLmeLc49zr
# data fMnpdaY605w+Z5Yz25nnzHfudx5wHnSWOSuclc4q5xFnrbPOWe9scZ5wtjs7nJ3Ok84u5ynnaWeP
# data c8A56Bxyft/5uvMN5w+dbzrfdv7I+VPnz5y/dv7W+Z/O/3KOOv/o/JPzI+efnWecHzs/cf7V+Znz
# data c+ffnF84v3T+3QmodZ3n+pbrQtdFrotd41yXuSa4rnBd6brWdZ3r265JrutdN7huckW47nBFuia7
# data prjudU11TXPNdD3omuV6yDXb9bDrEdejrsddT7jmuua55ruecS1xLXVFuZwuj2uZa7VrjSvGFefa
# data 4Ip3veBKdCW5XnK97Ep1pbmyXEWuElelq9p12FXjOuI66qp1HXM1uY67ml0trhOuVlen66SryzXs
# data GnG95vqh603X2653XP/qetf1S9fvXaOuP7s+c33u+sr1d5dyX+C+0H2x+zL3RPfl7mvc17qvc09y
# data X+++yR3hvtV9u/su9z3uqe7Z7ofdj7gfcz/unuue717gXuh+2r3I/YzbdDvcTrfL7XZHu5e5l7uf
# data da92r3GvdT/vjnF/173OHete797gjndvcie4E91b3S+6t7m3u5PdO9273LvdL7vT3PvcPneGO9ud
# data 685z57sPuMvdh9zV7hp3rfuYu97d4G5yH3e3uU+7B9wj7lfcr7r/xf2m+y332+4fuX/s/pn7393v
# data un/h/qX7V+5fu3/v/k/3e+5Rt+X2u4PukPt99x/dH7j/5P7Q/ZH7z+7/dv/Ffcb9sfsT96fuv7o/
# data c//N/YX7S7fh+ZbnfM+Fnos9l3jGeS71XOaZ4JnoudxzhedKz1WeazzXeq7z3OC5yXOz5xZPhOdW
# data z+2euzx3eyI9kz1TPN/x3OuZ6rnPM90zw3O/5wHPQ57Znkc8czyPeZ7wzPc85Xna84xnsSfK4/K4
# data PR5PtGeZZ7lnhWelZ5Vntee7nljPes9Gz4ueJM82T7Jnh2enZ5dnj2ev5yWP15Pm2efJ8OR68jwF
# data nkJPkWe/p9RzwHPQU+E55Kn0VHuOeeo8DZ5GT5PnuKfZ0+I54Wn1tHs6PV2ebk+vZ8Az5BnxfN/z
# data iudVz+ueNzw/9PyL503Pjzw/9vzE81PPO56fef7V82+ef/f83PMLz688/+H5jee3nt95fu+xPH5P
# data wBP0hDzve/7k+dDzF88Zz+eeLzxfev7uMaIvjL4o+pLoidGXR18RfXX0DdER0bdF3x59R/Td0fdE
# data fyd6avR90dOip0fPjJ4VPSf6sejHo+dGz49+Mvqp6EXRz0RHRUdHL4teHR0THRsdF70+ekP0C9Gb
# data o7dEJ0QnR++I3hm96/+xdxfuaWQP3/CTurt7U3d3d7fdJoRAgOAECcElxQOkQIAWSEIoqbu7d9tt
# data u3XXrbt7d+vt++Vm+u7vfq73vp8/4N25rs/1nTMzDOOccya7TdYn5yQbkk3J5mRLsjXZluxIdibn
# data Jc9OdiV7k/3JgeTC5KLkSPK85JLkZckbkjclb0nelrwjeVfynuS9yQeTDyUfTT6RfDL5bPK55PPJ
# data F5IvJV9PvpF8K/lO8r3k+8kPkh8mP05+mvws+Xnyq+S3ye+S/0r+kPwt+XsyKgEpFVIqplRJqZZS
# data PaVBSuOUZinNU1qltE5pl9I5pUtKj5SeKb1T+qYMSBmUMixlcsqUlKkpM1NIKakp5BRqCjOFncJP
# data EaRkpghTRCnZKaoUfUpOSm6KPSU/xZsyN2VRyrqUbSm7U46lXEi5nPJnyrWUGyk3U26l3E65k3I3
# data 5X7Ks5QXKa9T3qS8T/kr5VPK55RvKd9TfqSUJpUhlSNVIFUkVSI1ITUntSK1J3UgdSR1JnUhdSV1
# data I3Un9SINIA0kDSINJQ0njSSNI00kTSZNIU0lTSNNJ80gkUhpJAqJSkon0Uh0EoOUQWKTuCQ+SUDK
# data JAlJYlIWSU5SkdQkPSmHZCFZSTZSLslOcpHcpDmkuaRi0nzSAtJC0iLSYtJS0jLSCtIq0hrSWtJG
# data 0mbSdtIB0u+k46RTpNOkc6QLpIukK6SrpD9JN0i3SLdJ90kvSK9I70kfSZ9In0nfSAmppVLLpZZP
# data rZxaNbVmat3UhqnNUluktkxtndoxtXtqn9TRqZNTp6TOSJ2ZmppKS+WkClNFqYZUU6o51Zqam5qX
# data Oid1bmpRajg1mlqSujx1Reru1P2ph1LPpl5MvZ/6LPV56svU16nvUv9O/ZRailyGXJ5clVydXIdc
# data l1yP3JDciNyE3JzcmtyG3I7cgdyR3InchdyV3I3cg9yb3I/cnzyAPJA8mDyCPJI8mjyOPJ48gTyJ
# data PJU8jTyDPJOcTE4hk8ip5DQyg8wkc8hysoKsImvIWvIssplsIVvJNrKd7CA7ybPJHvIc8lxyiFxA
# data LiJHyYvIi8lLyMvJK8gryavIa8nryBvJO8i7yHvJh8nHyMfJZ8hnyefI58kXyJfJV8h/kq+Tb5Dv
# data kR+QH5Ofkz+Rv5B/kBPTSqeVSSubVi6tfFqFtIppVdJqptVOa5DWJK15Wou0Vmlt0jqk9UjrmdY7
# data rW/a4LThaWPTJqRNTEtOS0tjpvHSMtMUaco0VZo6TZdmTJuTFk4rTluZtjFtU9qWtO1pe9P2px1I
# data O5p2Iu1c2oW0S2lX0q6n3U67k3Yv7WHak7RnaW/SKlLqUepTelJ6U/pRhlOmU2ZQfqXMpCRTSJRU
# data CpmSRqFQqJR0Cp3CpLAobAqHwqUIKJkUEUVKyabIKUqKjjKLYqKYKVaKjZJLcVCclDyKi+KmeClz
# data KUFKAaWQUkQJU4opEco8SpQyn7KAspCyiLKYsoSylLKSsoqynrKJspmyhbKVsp2yg7KHspeyj3KA
# data cpByiHKY8gflBOUM5RzlPOUG5SblFuUO5T7lAeUx5SXlNeUj5RPlM+UL5SvlByWRWoZajlqRWola
# data nVqTWodal1qP2oDaiNqE2pSaRG1NbUNtR+1M7UHtTe1PHUAdSB1EHUwdQh1KHUYdTh1BHUkdQx1P
# data nUCdSJ1EnUqdRp1OnUFNppKpNCqDmkFlUTlULlVCzaJmU7VUHdVINVMtVCfVTfVQfVQ/NUANUQuo
# data hdQiaphaTI1QF1IXUVdQV1FXU9dQN1A3UbdQt1G3U/dQ91H3Uw9Sj1PPUa9S71DvUx9QH1IfU59S
# data X1BfU79QS6WXTi+XXj69Wnqd9HrpjdObpbdOb5veLr1Depf0rum904ekD00flz4xfVL65PTUdEp6
# data erogXZguSs9KV6Rb0ovS56VvSz+UfjL9WvqN9Jvpd9Lvpj9If5j+KP1x+pP0Z+kv01+lv0l/m/4u
# data /X36h/Rv6d/TE2mlaKVpZWnlaBVoVWjVaTVoNWl1aHVp9WgNaA1pjWiNaU1oTWltae1oXWhdaT1o
# data /Wj9aYNog2lDaCNpo2ljaJNpM2nJNAqNRsugMWkympymoKloGpqOpqfl0GbRjDQTzUaz0xy02TQX
# data zUvz0fy0ubQALUgL0QpoRbQwLUKL0kpo82lLaEtpy2hraJtoW2hbadto22k7aHtpR2nHaGdp52jn
# data aZdo12iPaU9p72l/0z7QPtO+037QYq9VStFL08vQK9Ar0SvTq9Nr0mvT69Lr0xvQG9Ob01vQ29Db
# data 0tvRO9A70rvQu9F70AfQB9IH04fTp9N/of9KT6an0En0VHo6PYPOpLPpXLqAnkkX0cV0KT2bLqer
# data 6Vq6np5DN9HNdAvdRs+lO+hOeh59Nt1Fd9N99Dn0IL2AXkgvokfoC+jL6Svpa+hr6Vvo2+i76Xvo
# data v9MP0g/RD9OP0k/QT9JP08/Qz9LP0S/RL9Ov0K/Sb9Bv0+/Q79Mf0Z/Sn9Ff0F/S39D/on+kf6F/
# data o3+n/6AnMBIZpRilGWUYZRnlGJUYVRnVGNUZtRh1GHUZ9RgNGY0ZTRhNGS0YLRltGG0Z7RjtGR0Y
# data HRmdGN0YfRiDGIMZwxgjGCMZoxiTGFMY0xm/MJIZZEYaI53BZLAYbAaPwWcIGJkMIUPEEDOyGFKG
# data nKFiaBhaho6hZ+QwZjGMDCvDxshjuBkexhxGgBFihBnFjHmMEsZ8xiLGUsZyxirGasYaxjrGBsZG
# data xmbGdsYuxm7GIcZhxjHGccZZxkXGFcafjOuMG4xbjNuMh4xHjMeMJ4xnjOeMF4yXjFeM14x3jPeM
# data vxmfGJ8Zsdev5TIqZFTMqJpRLaN6Rt2MRhnNM1pktMpondE2o11Gp4xhGeMzJmZMzpiaMSMjOSM9
# data g5nBy+BnSDOUGeoMV0Z+RiBjXsayjOUZKzJWZ2zL2JtxIONIxrGM4xlnM85lXMh4mPFXxo+McswK
# data zErMyswqzKrMaszqzBrMmsxazLrMesz6zAbMRszGzObMlswkZmtmG2ZHZmdmV2YvZm9mP+YQ5lDm
# data MOZw5gjmKOY45njmBOYk5mTmFOZU5gzmL8xfmTOZqUwKk8XkMnlMATOTKWSKmGKmhJnFlDLlTBVT
# data y8xhGphGpolpY+YxZzP9zDnMucwgM8QsYBYyw8xiZglzPnMBcyFzMXMJczlzFXM1cwNzC3MHcxdz
# data N3MPcx/zAPMg8xDzMPMP5hHmUeYx5gnmSeYp5hnmOeZ55gXmJeZl5hXmVeafzGvM68xbzLvMe8wH
# data zIfMR8zHzCfM58wXzJfMV8w3zHfM98y/mR+YX5nfmN+ZP5iJrFKs8qwKrIqsaqyarHqsRqzGrKas
# data ZqzmrBaslqwkVitWa1YbVntWR1YnVjdWT9YA1kDWENZI1ijWGNZY1gTWJNZk1hTWVNY01nRWMovG
# data orMyWEwWi8VjCVhiloSVzVKx1CwdS88ysSwsB8vJymPNZrlZ+Swvy8eawwqxClnzWQtZi1hLWMtY
# data y1krWCtZq1lrWGtZ61mbWJtZ21jbWTtZu1l7WQdZh1lHWSdZp1inWWdY51iXWDdZt1l3WPdYT1hP
# data WS9Yb1nvWX+zPrK+sX6wYv8xZSl2WXZldhV2dXYNdm12HXZjdhN2M3YLdkt2W3ZHdmd2F3Zv9kD2
# data EPYw9gj2aPYY9lj2OPZ49kT2L+yZ7FQ2jc1jC9hitoatZevYFraNnct2sP3sOewgO8QuYkfZi9kr
# data 2KvZa9hr2evZW9jb2NvZO9m72b+xD7APsU+yT7HPsM+xL7OvsG+y77Lvsx+yEzgVObU4DThtOJ04
# data XTndOL05fTh9Of05AziDOEM5wzhjOOM5EziTOdM4MzjJnBQOmUPhpHNoHCaHxeFyhBwRR8qRcRQc
# data NcfBcXHcHB/Hz5nLKeAUcYo5EU4JZwFnMWcJZxlnBWcVZw1nHWc9ZwdnN2cPZz/nd85BziHOYc5x
# data zgnOKc5pzjnOJc5lzm3OXc4DzkPOI85jzhPOc84LzkvOK85rzhvO35wPnM+cBG4pbmluOW4lbhVu
# data NW51bm1uHW5dbkNuU25zbgtuG247bntuF243bg9ub24fbl/uYO5Q7gjuKO4k7mTuNO4v3F+5M7nJ
# data 3BQuiZvGpXMzuGwul8vnSrhZXClXwVVx1Vwd18C1cG1cB9fN9XND3ALuPO4y7nLuWu5m7g7uXu5V
# data 7jXude4N7kPuE+5r7lvuO+577gfuJ+5X7nfuD24CrwKvIq8SrzKvKq8Grw6vLq8+rzGvKa85ry2v
# data Pa8jrxOvM68LrxuvB683rw9vIG8IbzhvJG8UbyxvPG8CbzJvKm8abzpvBu9XXgqPyqPx6DwGL4PH
# data 4fF5Al4mT8zL4kl5Mp6cp+SpeTk8A8/IM/NsPAcvj+fi+XhBXgGvkBfmRXjzeFHeQt4i3hLeMt5y
# data 3kreKt4a3jreet4m3hbeVt423nbeft7vvIO807wzvLO8c7zzvAu8K7yrvD9513k3eDd5t3l3eQ94
# data T3jPea94r3lveO9473nfeD94Cfyy/PL8CvyK/Er8yvwq/Gr86vya/Nr8evz6/Kb8lvwO/I78nvxe
# data /H78/vwB/MH8Ifyh/OH8EfyR/FH80fwx/LH88fwJ/In8yfyp/On8Gfxf+TP5yXwGP4PP5LP4bD6H
# data z+Xz+Hy+gC/kK/gqvppv5lv5uXw738ufyy/gL+Qv5S/jL+ev4a/jr+dv4m/h/8Y/wD/KP84/yT/H
# data v8i/wv+Tf5t/j/+S/5r/hv8X/xP/M/8rP1FQVlBZUFVQTVBDUEvQXNBC0FrQRdBd0FswQDBEMEww
# data UjBTQBKkCdIFNAFDwBJwBUKBRJAtUAs0Aq0gR2ASWAQ2gV3gEDgFeQKPICAICgoFxYKIYJlguWCV
# data YI1gg2CzYJtgl2C/4JjghOCU4IzgguCa4JbgtuCF4K3gm+CHoFJm/cwGmc0zW2a2z+yY2S2zR2af
# data zCGZQzNHZ47LnJ6ZmknOpGRmZHIyszO1mTmZpkxbZn6mL9OfWZA5P3NF5qrM1ZkthC2FScJWwtbC
# data dsKewn7CAcKBwqHCUcKxwnHCCcLJQrKQKWQJ2UKOkCvkCTOFWqFemCM0Cy1Cq9AmtAsdwjzhbKFL
# data 6BHOEc4VhoRhYbFwgXClcJNws3CLcJtwn3C/8IDwkPC48KTwtPCc8LzwgvCi8JLwsvCq8JrwjvCp
# data 8JnwlfCd8C/hJ+E3YVlROVF5UVVRdVENUU1RbVEdUV1RPVEDUUNRI1FjUXNRS1GSqLWoraidqL2o
# data g6ijqKuom6i7qKeot6iPqL9oiGi4aIRopGisaJxogmiiaLpopihZRBJRRFRRuogmoosYogwRW8QX
# data CUSZIqlIJlKIVCKtaJbIIDKLLCKrKFdkFzlFeSK3yCvyieaKAqIiUbGoRLRAtEi0WLREtFS0TLRC
# data tFK0SrRGtFa0QbRRtEm0XbRDtEu0W7RHtFe0T3RQdEh0VHRMdEJ0RnRedEF0UXRJdFl0TXRTdFt0
# data R3RXdE/0QPRY9FT0TPRS9Er0WvRG9E70l+hv0QfRR9Fn0RfRV9E30XdRoriMuLy4sriKuJq4lri+
# data uKG4kbixuJm4jbiduKO4k7iruIe4p7iXuI94gHiQeLB4iHioeIR4lHiMeKx4nHi8eKJ4kniKeKp4
# data mniG+Bfxr+KZYrI4TUwV08QMMUvMFQvEmWKJOEusEKvFGnGO2CLOFTvFeWK3OF/sF88VB8RBcbF4
# data njgqLhHPFy8QLxIvFi8VLxMvF68QrxSvEq8VrxNvFG8RbxfvE/8mPig+JD4s/kN8XHxCfFZ8SXxF
# data fFV8Q3xTfFt8R3xf/FD8TPxc/FL8RvxO/EH8SfxF/FVcVlJJUkVSVVJNUkNSU1JHUk9SX9JI0lTS
# data QtJS0krSWtJG0kHSSdJF0k3SU9Jb0l8yUDJKMloyRTJV8qtkpiRFkiqhSOgSoUQiMUiMEqskV2KX
# data 5Em8Ep+kUBKRlEgWSpZIlklWStZJNkg2SjZLtkq2SXZKdkn2SPZLDkj+kByXnJaclZyXXJBclFyW
# data /Cm5KbkluS25I7kruS95IHkoeSx5Inkv+SQplVUuq2JW9azaWXWy6ma1yGqd1SGrY1anrC5Z3bJ6
# data ZPXK6ps1NGts1risSVlTslKzqFm0LGYWN0ucJcmSZSmyNFm6rJwsW5YzKy/LneXJys+KZC3IWpa1
# data KWtr1o6s37IOZB3NOpt1Lutm1u2sO1kvs15l1ZQ2kjaWtpL2kQ6QTpZOk9KkQqlIKpZmSaVSpVQl
# data 1UhzpAapUWqS5krzpLOl+dI50oA0KA1Ji6QR6TzpKulq6RrpWuk66QbpJuk26XbpDuku6W7pHulv
# data 0v3SA9LfpUekx6RXpFel16S3pPelD6WPpI+lT6TPpM+lL6SvpB+kn6TfpBWzK2XXyK6dXTe7XnaD
# data 7IbZjbLbZnfL7p7dI7tv9pjsidmTs6dmU7Np2exsbjYvm58tyZZly7M12brsWdm27NnZ3uxAdmF2
# data UXZJ9vzs5dmrszdlb8nekf179qnsC9kXs29nP8h+lP0y+1N2OVlTWXtZR1lnWXdZD1kfWV9ZP1l/
# data 2QDZINkQ2TDZONl42WTZFNkvshQZWUaRpcvosgwZU8aV8WQCmUSWJZPJlDKtTCczyIwyk8wss8lm
# data y1wyj8wrmyMrka2WrZGtk62XbZZtlW2TbZftkO2XHZD9LjsoOyI7KTslOyM7J7ssuyq7KbstuyN7
# data LHsiey57IXspeyV7LXsjeyt7J3sv+yD7KPss+yL7KkuUl5ZXkleT15bXldeT15c3ljeRN5U3k7eU
# data J8nbyDvIO8o7yTvLu8p7yHvL+8n7ywfIh8qHyafIp8t/kZPkDLlILpZnyQ1ym9whz5O75Plyvzwk
# data L5aXyBfKV8hXydfK18nXyzfKN8m3yXfKd8l/kx+QH5EflR+Tn5Sflp+Rn5Vfld+U35Y/kD+SP5G/
# data kL+Vl1aUVZRTVFRUUlRX1FA0UjRWJCnaKNoq2is6Kjoruiq6K3opeiv6KPoqBitGKJIVJAVZkaag
# data KKgKmoKuECukCpVCrTAoTAqzwqpwKFyKfIVPEVFEFcsUyxUrFDsV5xTXFTcVtxV3FfcU9xUPFS8V
# data rxTvFX8rPih+KMooqyqrK2sqaysbKBsqGymbKJsr2yjbKzsoOyk7K7souym7K3soeyp7Kfso+yn7
# data KwcqBymHKocrxyjHKycpJyunKqcpZyrJyjQlRUlVcpRcZaZSplQoNUqt0qi0Ku1Kl9Kr9CvnKAPK
# data kLJAWaQMK+cpS5TzlQuUi5SLlUuUq5SrlWuV65TrlRuUG5WblJuVW5TblTuUu5V7lHuVB5S/Kw8q
# data Dyn/UB5RHlUeU55UnlNeUF5UXlJeUV5T3lTeVd5T3lc+VD5SPlY+VT5Tvla+Ub5XflJ+Vf5QJqgS
# data VaVVZVWVVFVUNVR1VfVVDVQNVY1VzVUtVEmq1qo2qraqDqqOqk6qLqruql6q3qo+qv6qwaqhqmGq
# data 4apRqsmqKaqZqhQVVUVTsVRCVZZKo9KrZqkMKovKprKrHCqnyqXKV/lVc1UhVZFqsWqtaoNqo2qz
# data ap/qgOqQ6rDqiOqY6qTqlOq06ozqrOqc6oLqkuqy6orqmuqW6oHqpeqV6o3qreq96qPqk+qr6rsq
# data UV1GXV5dQV1RXVldVd1Q3UjdXN1CnaRuq26v7qDuou6m7qPuq+6n7q8eqB6sHq4eoR6lHqeerp6h
# data TlNT1Blqppql5qi5ar5aqBaptepZaoPaqDapbepctVvtUeer/eo56hL1fPVC9RL1MvUK9Ur1avV6
# data 9Sb1FvUu9R71PvVJ9WX1NfV19V31PfUD9SP1E/Uz9XP1C/VL9Tv13+qP6m/q7+of6gRNoqaUpqKm
# data iqaqpqamlqaOpp6mvqaBppGmiaapprmmlaaNpq2mnaaDprOmi6a7premn6a/ZoBmoGaQZrBmqGa4
# data ZoxmnGayZqpmuuYXTbImRUPSpGsyNUKNSCPWSDRqTY7GocnTuDUeTb7Gr5mrKdAUasKaYk1EU6JZ
# data oFmkWaJZplmv2aDZqNmk2azZodmr2a85pDmqOaY5rjmjuaC5qLmqeax5rnmrea/5oPmsSdSW1dbW
# data NtO21vbWDtQO0g7WDtUO147QjtWO107Q/qpN0ZK0aVqKlqpN19K0dC1Dy9RytDwtXyvWZmnVWo1W
# data pzVpzVqbNlc7W+vVhrXLtJu0O7Q7tbu0e7R7tb9p92t/1x7WHtUe157UntWe017UXtHe0t7T3tc+
# data 1D7SPtE+077QvtK+1n7UftF+0yboSulK68rpKuuq6qrp6ujq6xrpmula6Frpeun66QboBukG64bo
# data hunG6mboSDqpTqFT6dQ6jU6r0+mMOpPOrLPqbDq7zqnz6Py6ObqgLqQr0BXqIrp5uhLdfN0S3VLd
# data ct1q3RrdJt0+3XHdJd1V3U3dLd1t3T3dA91D3QvdK90n3WfdN90PXWl9GX05fQV9JX1lfXV9TX0d
# data fV19Q31jfTN9C31rfRt9W317fUd9J31nfVd9D30vfX/9QP1g/VD9GP04/QT9JP1k/TT9dP0M/S/6
# data mfoUfao+TU/Rp+sZeqZeos/Wy/RKvVqv1ev1Br1Jn6v36H36gD6oL9BH9PP0C/QL9Uv1y/TL9Sv0
# data K/Wr9Kv1a/Qb9Jv12/X79Yf1f+hP6M/qz+uv6v/U39Df0T/QP9Q/1b/Uv9F/0H/Vf9eXz6mcUyWn
# data ek69nOY5bXPa5XTM6Z8zLGd4zoicKTnyHEWOPicnZ1ZOXo4/Z05OMKcgpzAnkjMvJ5pTkrMwZ3HO
# data kpyVOWtzNuRszNmUsyNnd86enL05+3MO5fyRcyTnWM6JnJM5F3Mu5VzOuZpzPedWzu2cxzmvcj7m
# data fMmpNKvFrKRZ7WZ1mtVtlmSWetbSWWtnDTKMMIwzWAzFhhLDfMMCw0LDIsNiwxLDUsMyw3LDCsNK
# data wyrDasMawzrDesMGw0bDJsMWw1bDNsN2ww7DTsMew17DPsNvhv2GA4bfDQcNhwyHDX8YjhiOGo4Z
# data jhtOGE4aThlOG84YzhrOGc4bLhguGi4brhiuGv40XDNcN9ww3DTcMtw23DHcNdwzPDA8NDwyPDY8
# data MTw1PDO8MLw0vDK8NrwxvDW8M7w3/GX42/DB8NHw2fDF8NXwzfDd8MOQYEw0ljKWNpYxljWWM5Y3
# data VjBWNFY2VjFWNVYzVjfWNNYy1jbWMdY11jPWNzYwNjQ2MjY2NjE2NTY3tjC2NCYZWxlbG9sY2xrb
# data GdsbOxg7GjsZOxu7GLsauxm7G3sYexp7GXsb+xj7GvsbBxpHGkcbxxinG2cYZxqTjSRjqjHNSDdm
# data GJlGvlFgzDRKjNlGmVFh1BoNRrNxttFtzDcGjGHjPGPUWGJcYFxsXGZcZ1xv3Gjcbtxh3G3cY9xn
# data 3G88ZDxmPGE8ZbxgvGi8YrxlvG28Y3xgfGh8YnxpfG18Y3xn/GL8akwwJZpKm8qYyprKmSqbqpiq
# data mmqYapnqmOqa6pnqmxqYGpqamFqYkkxtTG1N7UztTR1MHU09TL1MfUx9Tf1M/U2DTENMw0wjTaNM
# data Y00TTZNMk01TTL+YZppSTWkmgSnTlG0ymkwmq8lmspscpjyTy+Q2zTWFTIWmsKnYFDHNM5WY5psW
# data mBaaFpuWmFaYVppWmdaY1prWmTaYNpo2m7aZdpp2m/aY9pr2mX4z7TcdMP1uOmg6bDphOmk6Zbpk
# data umy6avrTdM103XTDdNN0x3Tf9MD0yPTY9MT01PTM9Nz0wvTK9Nr0xvTW9M703vS36aPps+mr6Zup
# data lLmcuaK5krmquZq5urmGuaa5lrm2uY65nrmBuZG5mbmzuZu5h7mnua+5v3moeax5vHmieZJ5snm6
# data eYb5V/NMc7KZbE4zM8wcM88sMIvNErPUnG1WmLVmnVlvzjHPMhvMRrPJbDE7zbPNXrPfXGguNkfM
# data 88yLzEvNy80rzZvMO827zL+Z95sPmH83HzYfM58w3zM/Mj81Pze/ML8zvzd/MX81fzcnWBItpSxl
# data LGUt5SxVLFUtNSy1LHUsjS1NLM0szS0tLUmWVpb2lo6WTpbOli6Wbpbulh6WXpbelj6WvpZ+lv6W
# data AZZBlqGW0ZZxlgmWSZZpllRLmoVu4VskliyL1CKzyC0Ki9ais8yyGCxGi8Viszgtsy0ui8eSb/Fa
# data /JY5lgJLoaXIErHMs5RYFlgWW5ZYllqWW1ZYVlpWWVZb1ljWWtZZ1ls2WDZZNlu2WbZbdlj2WPZa
# data 9lsOWv6wHLEcsxy3nLCctJyynLactZyznLdcsFy0XLZcsVyzXLfctNyy3Lbcsdyz3Lc8sDy0PLO8
# data sryxvLd8sHyyfLEkWktZS1vLWMtay1nLWytYK1qrWKtZq1trWutY61rrWxtZG1ubWNtZ21s7WTtb
# data u1i7WXtYe1l7W/tY+1r7WwdYB1oHW4dbR1nHWsdZJ1inWadbZ1h/sc60plkpVqqVZqVbGdYMK8vK
# data tnKsXCvPyrcKrJlWoVVkFVsl1iyr2qqx6q051lnWXKvdmmfNt86xzrUWWoutEWvUOt+63LrCutK6
# data yrreusG60brJutm61brNut26w7rTutu6x/qbdb/1kPUP6zHrCetp6wXrJesV63XrDest623rHesD
# data 6xPrU+tr6xvrW+tH6yfrN2uirbStjK2crbKtiq2qrZqtuq2mrYGtia2prbWtja2trZ2tva2Hrb9t
# data sG2Ibaxtho1kI9vSbBQb1ZZhY9kENqFNZBPbsm1ym9KmsmlsOpvF5rA5bXk2l81ty7cV2IpsEdsC
# data 2zrbRttm23bbDttO2x7bPtt+20HbUdsx20nbGdtZ23nbJdsN2y3bbds92wPbQ9tz22vbV9sPW5Xc
# data mrm1c+vnNsptntsyt1Nu59x+uf1zB+QOzB2UOzh3SO6o3PG5E3In5qbkknNpuexcfq4sV5GrzdXl
# data 6nMNubbc3FxHrje3ODeSuzh3ee7K3LW563LX527L3ZG7P/do7uncM7nncy/mXs+9n/sk90vuj9yy
# data 9pr2evZ29g72/vbB9in2qfZp9un2GfaZ9jQ7zc60C+0iu8SebdfadXa9Pcc+y26wG+0mu9lusc+2
# data u+xuu8c+1x60R+zz7Ivsi+3L7MvtK+wr7avt6+zr7Rvsm+1b7FvtO+2/2Q/aD9v/sB+1H7Mft5+y
# data n7afsZ+1X7BfsV+1X7PftN+y37c/sb+wv7S/tr+xv7W/s7+3f7R/sn+3JzhKOUo7yjsqOCo6Kjmq
# data Omo5ajvqOuo7GjgaOZo4mjlaOpIcrRxtHB0cXR09HL0d/RyDHEMdwxzjHOMdExyTHVMdvzpIDrKD
# data 4WA52A6OQ+KQOhQOlUPvyHHMchgcFofVketwOlwOj2Ouo8BR4ljuWOVY7VjjWOfY5Nji2OnY4/jN
# data cdhxzHHccdZxznHecc1x2/HA8dTx0vHJ8d1R2lnJWdtZ11nP2djZ0pnk7Okc4BzsHO4c7RzjnOyc
# data 4pzpJDnJzgwn08lysp0cJ98pcAqdIqfEKXXKnGrnLKfBaXSanRanzZnrdDpdTo9zjjPkjDgXOhc7
# data VznXODc4tzl3O/c7DzgPOQ87jzpPOc85LzgvOq84rzpvOe867znvOx84HztfO9843znfOz86Pzm/
# data Or87S+VVyquRVyuvdl7DvEZ5jfNa5rXJ65jXKa97Xu+8vnkj8kbn0fLoedw8fZ4xz5xnzbPn7c87
# data kHcw71De4bw/8o7kHc07lnc870TeqbzTeWfyzuady7uU92fe9bybeffyHuQ9zHuW9yrvXV7C7PKz
# data h84eP1s7O2/27NlzZ5d3tXVxXSLXfNcC10LXItdi1xLXUtcy13LXCtdK1yrXGtda1zrXetdG1ybX
# data ZtcW11bXNtd21w7XTtdu1x7XXtc+12+u/a4Drt9dB12HXIddR1xHXcdcx10nXCddp1ynXWdd51zn
# data XRdcF12XXJddV1xXXX+6rrmuu264brpuuW677rjuuu657rseuB66Hrkeu564nrmeu164XrpeuV67
# data 3rjeut653rv+cv3t+uD66Prk+uz64vrq+ub67vrhSnAnuku5S7vLuMu6y7nLuyu4K7kru6u4q7qr
# data uau7a7hrumu5a7vruOu667nruxu4G7obuRu7m7ibupu7W7hbupPcrdyt3W3cbd3t3O3dHdwd3Z3c
# data nd1d3F3d3dzd3T3cPd293L3dfdx93f3cI9xj3ePcE9yT3cnuNHeGm+nOdAvdcrfGrXXr3BZ3rjvP
# data Pdvtdgfche6mnmae5p6WniRPK09rTxtPW087T3tPB09HTydPZ08XT1dPN093Tw9PT08vT29PH09f
# data Tz9Pf88Az0DPIM9gzxDPUM8wz3DPCM9IzyjPaM8Yz1jPOM94zwTPRM8kz2TPFM9UzzTPdM+vnpme
# data ZE+KJ9VD9qR5KB6qJ91D8zA8GR6mh+Vhe7genkfoEXukHrlH4VF6VB61x+yxeXI9sz0uj98T8JR4
# data Fnk2eDZ5Nnu2eLZ7dnp2e/Z69nl+9xz0HPYc95zwnPKc9pz1XPJc9vzpuea54bnpueW557nveex5
# data 6nnmee555Xnn+cvzwfPR88nz2fPF881TNr9ifqX8KvnV8+vkN81vlt88Pym/VX6H/I75nfO75nfL
# data 75HfJ39A/sD8IfnD80fkj8wfnT8uf3z+hPyJ+ZPyZ+T/kk/O5+YL8kX54vysfGm+LF+Rr8rPyTfm
# data m/Nz8x353nxffiA/kh/NX5W/On9d/sb8nfmn8rlenpfvFXiFXpFX7JV4s7xSb7ZX5pV7FV6lV+VV
# data ezVerVfn1XtzvLO8Bq/Ra/ZavFavzZvrtXsdXqc3zzvb6/J6vPler9fn9XvnegPeoDfkLfAWeou8
# data YW+xN+KNeku8i7zLvSu8q7zrvRu8W707vHu8e737vQe8B72HvH94j3hPec94z3rPey94L3qveK96
# data r3mve294b3pvee9673sfeB96H3ufeJ96n3lfeF96X3vfeT94P3o/eb95E3yJvlK+0r4yvrK+cr6K
# data vkq+yr6qvuq+Gr6avlq+Or56vvq+Rr7Gvqa+Zr7mvha+lr4kX1tfF19XXzdfH19fX3/fIN9g31Df
# data CN9I32jfON8U3zTfdN8M3y++X30kX6qP4mP6WD6Oj+8T+yQ+hU/pm+Uz+kw+i8/qc/pcPr9vri/o
# data K/AV+Yp983wLfAt9i3xLfSt9q31rfet8630bfJt8m31bfFt92307fDt9u3x7fft9B32HfH/4jvlO
# data +U77zvjO+s77Lvuu+a77bvju+O76Hvoe+R77nvle+F753vs++r75vvtK+cv4G/qb+ZP8rfzd/D38
# data A/yj/GP9E/wT/ZP8k/1T/FP90/zT/b/4Sf40f7qf5s/wM/0sP9vP8Qv8mX6RX+LP8kv92X6ZX+FX
# data +lV+tV/j1/pn+Q1+oz/X7/Dn+V1+t9/j9/n9/jn+sL/Yv9C/yL/Sv8a/1r/Ov9m/xb/T/4f/qP+Y
# data /4T/pP+U/7T/rP+6XzEnf87aOUfmDJ2bOdc799jcS3OHBoSB3IA94Ag4A3mB2QFXwB3wBPID3oAv
# data MCcwNxAIBAMFgaJAOFAciATmBaKBksD8wILAwsCiwOLAksDSwLLA8sCKwMrAqsDqwJrA2sC6wPrA
# data hsDGwKbA5sCWwNbAtsD2wI7AzsCuwO7AnsDewL7Ab4H9gQOB3wMHA4cChwNHAkcDxwLHAycCJwOn
# data AmcCZwPnAhcDlwKXA1cCVwPXAtcDNwI3A7cCtwN3AncD9wL3Aw8CjwKPA08CTwPPAs8DLwIvA68C
# data rwNvAm8D7wLvA38F/g58CHwMfAp8DnwNfAt8D/wIJAQTg6WCpYNlgmWD5YLlgxWCFYOVgpWDVYJV
# data g9WC1YM1gjWDtYK1g3WCdYP1gvWDDYINg42CjYNNg82CzYMtg0nBVsHWwTbBtsH2wQ7BjsFOwc7B
# data LsGuwW7B7sEewZ7B3sE+wb7BfsH+wQHBgcFBwcHBocFhweHBEcGRwdHBMcGxwXHBCcGJwcnBKcGp
# data wWnB6cEZwV+CvwZnBlOCpGBqkBykBKnB9CAtSA9mBJlBVpAd5AS5QV6QHxQEM4PCoCgoDmYFpcHs
# data oCwoD6qCxuDj4JPg0+Cz4Ivgy+Cr4Ovgm+Db4Lvg++Bfwb+DH4Ifg5+Cn4Nfgl+D34LfgwmhxFCp
# data UOlQmVDZULlQhVDFUKVQ5VCVUNVQtVD1UI1QzVCtUJ1Q3VC9UP1Qw1CjUJNQ01DzUMtQUqhjqGuo
# data R6hnqFeod6hPqG9oUGhwaEhoWGh4aGRodGhMaGxoXGh8aEJoUmhyaEpoemhmKDlECdFDGSFmiB3i
# data hfghQSgzJArJQoqQMqQKqUO5IXvIGXKFPCFvyBcKhApChaGiUCS0LLQ+tCm0NbQjtDu0J7Q39Fto
# data f+hg6FDocOiP0NHQidDJ0KnQ6dC50MXQ7dDj0JPQ09Cr0LvQ36EPoU+h76GEgsSCMgXlCsoXVCio
# data WFC1oFpB9YLaBfUKmhQ0K+hY0KWge0HPgv4FAwqGFvxS8GtBSgG5gFJAK2AUZBQwCzgFggJ5gaJA
# data VZBTkFvgKvAU+AvmFAQKCgvmFywqWFWwpmBdwcaCzQUPCx4VPCl4WvCs4HnBi4J3BX8V/F2gLFQV
# data qgs1hdpCXaG+MKdwVqGh0FhoKjQXWgqthbbC3EJ7oaPQWZhXOLvQXegp9Bb6Cv2FcwsDhaHCgsLC
# data wnBhcWGkcF5htLCkcH7hgsKFhYsLlxQuLVxWeKrwbOG5wvOFFwuvFF4t/LPwZuGtwkeFjwurFtUo
# data 6lo0syi5iFXEKeIV8YsERZlFwiJRkbhIUpRVJC3KLpIVKYqURaoidZGuKKdoVpGxyFRkLrIV5RbZ
# data ixxFzqLZRa4iT5G3yFfkL5pTNLcoUBQsChUVFBUWFRUtKVpeJAqLw5JwVlgazg7Lw4qwMqwKq8Oa
# data sDasC+vDOeFZYUPYGDaFzWFL2BbODdvDjrAzPDvsCrvD3rAv7A/PCc8Nh8IF4cJwOFwcjoTnhaPh
# data kvD88ILwwvCi8OLwkvCy8PLw+vCG8NbwtvD28M7w7vBv4f3hA+FD4ePhE+Gz4fPhK+Fb4Tvhh+Fn
# data 4RfhV+FP4S/h0sUViqsX1y5uXtyquFtxz+JBxYOLRxSPLB5VPLp4TPG44vHFE4qnFE8rnlE8szgn
# data YoyYI5ZIbsQecUScEVfEE8mP+CL+yJxIIBKMhCPFkUgkGimJzI8siCyMLIosjiyJLI0siyyPrIis
# data iqyJrI2sj2yIbIxsimyObIlsjWyLbI/sjOyK7I7sifweORg5FDkc+SNyLHI8ciJyMnIqcjpyJnI+
# data ciFyMXIpcjlyJXI1cj1yI3IzcityN9I82iLaMpoUbRVtE20bbR/tEO0Y7RTtHO0S7RbtEe0Z7RXt
# data E+0b7RftHx0QHRgdEh0aHRYdER0ZHRUdHR0THRsdFx0fnRCdGJ0UnRydGp0WnRFNjpKiqdG0KCVK
# data jdKirCg7yo3yovyoIJoZFUZFUXFUGs2OyqOGqDFqiTqizqgrOic6NzovWhJdGt0c3R7dFd0T3Rs9
# data GD0aPRk9FT0dPRu9EL0SvRa9Hr0RvRW9Hb0bfRB9FH0SfRp9Ff0U/RL9Gv0erVxStaRaSY2S2iX1
# data SxqWtChJKulc0q2kX8mAkkElQ0qGlowumV4yo8RYYiqxlthKckvsJY4SZ0leyewSV4m7pKgkXFJc
# data UlIyv2RIQkLCcKhMZA0i2xLZh8jSRJYjsg6R1YisSmQbImsR2Z7IUkQ2ILIikZWI/DnUuPLdmEiM
# data lyG2J1YeNzX5v6aVJtb1cz4bDI2+Hxs7elqCPkmhlXKSBiaxOcykzklZ8vioIEOCkiRDHJvFkmXJ
# data 5V0UWVmi2L/0KenCzJBzMFfFkckFWRIs0K8fihkyFl+g4LBi//I0pmWI2X17J81K+Hf4d/h3+Hf4
# data d/h3+Hf4d/h3+Hf4d/h3+Hf4d/j/4fBgbkLCEmheLTFhfdXEhGiTxIS5aK13rp+YQMK02P8naTGs
# data go1Q8e+EhB3I3+EYtP2WkHD0c0LCWYyzMC9xKHJQYkL5KYkJlaF3/8SE6khp+8SE2siznePLPZuc
# data mPAK3sHEIYkJH5D+lokJX5A/oDSWdWC5qh8SEioCuUpiAgVqYrw18hdsaxpkAB8kIAc1GMEeK3dI
# data THAhvTAHCiACi0DWKzGBjvU0Lp2YIEC2QcqRoQqJCbOQtIr4fqQfiiGpY2LCEmQpbP86JB/zdyC3
# data IH9HypAnkQuQl5Ee5B1kIdb7LLYe5FvkJyiN75+P76mKXImsj2wJXaEPjIQJXxISWmDZhtjfJsjj
# data OM4/970trG2TmKCplJhw9a+EBCPyI9KOvI30ID1fExICyEcov4FijDfBtOqwEOOrYQf8DifhRmxZ
# data eANfoGzlxIRa0ATaQncYCKNhBrBBDWbIh0JYCKthK/wGx+AC3ISXleM9Qj+wLV8q/nMd1UaWxfc1
# data QlZB1oam0A66QktMbw8vPyUk9EG5G8YHI0dBq1KJCVOQJMgAYaX4d5TCceqD7xgMY6E9ytORJIiU
# data x/kvHz/fsXMcO4+xc5cD1orx81ZQMX4eV1WMn999cBTOww14BG8qxr/rb5y/b9C+TmJCGUyrjO2s
# data jPz8MSGhLrIMys2hLhzGtjfHtLbQEe4lYh+Rga/xe/Eu1rMZtNheE+zCOB15AHkETkHs3wC4iLwO
# data TyrEt6EfcjTMABoIQVMhfo3Hru/Yvsau327IAaXj1/Ao5EyYCLMhF8u7K8Sv/9i1uZJYtwPfb8Px
# data coEPhuKeCpb/5ziuhA2wHfaVj1/vh5Hj4CRcgEewAvv6BvkFnN0TEypg/bWgObSF7sT3lcb8v8vh
# data mEKl8vH7piayQeycQTfoC8OJ74jtz1RkKtBBAHLQlY+vLx/bT8O6CpF8ZBDJQWaBCmaBDV6BC+ZA
# data ESwtFz9GsWOzHuPb4CCcgotwCx6Wi39HCdZZXBafQS5EroD1sB1+gz/gJFyAW/AU3sBnKId11IaG
# data kARdYSiMh+lAwjW+4O/49bEG66+Oz2xG1kM2hdbQHjpDd+gHQ2EkTIDpQAIa8EEGWrCCBwJl4/vQ
# data F9+xDd+1Fw7BEJSHw8TYd2OZUcgZkArnMb88plUmPrsL27OtTGLCbjiA8f3II3AOrsBNeAzP4TX8
# data XSb+uaNY1orxXq1xnJF+KIQS+PojIWEpcg2x7BksOw3jl5EpyHRgw2xsy2DcExKMKyGHWP4mlisX
# data +17kLJzDGhhvCh2hHwyFMcSyr7BMCZb5G7kUuQY2wy44AtfgAbyCT6Xjn8nG9boP93hZlB8iY/fp
# data EEzbiHEDsgqm14b60BnP6/5V/jmX2+E7xu/+L/foKOI+nUjcpxTggCj2O1U6fg/NIq7P2D0Su+9i
# data 91hsiJ2jhtiOFvAa3/OBOKex8xY7zz/PbWx77xLPmJ7Yvpbf/tm22NAOn+8KfWA9pv3n9XECYtdG
# data 7PkQW+9O+BNuxvYLnhDrGIzPMjD+pTn2CeMTgYeyBJSQA1aInd/YufRDIWjxPF2IXFEq/lsRey7E
# data rpP/2r/Y8YbrifFnqALjT5EvoSKWf4vkYpoY/sL4V0jE9HJQBWpCvVLx348usWMCQ2E8TIZppf45
# data V7HjEhsGYB2jYArkYr0kJA04oAQLzIGSxPh5WA87YT8cgXPEuXHjs1dwvc5F3kKGkQ9jdazYuYrV
# data s5AfkN+hLD5TBWpDU2gNsX+tvCexrr0NE/9L8Y/4+NUmcR1Qd4jlqmpxXRrHlWsVN7F6nKp53BJ8
# data PiavUeJ/6fIlPp40GM8t/F7LcRxY+P06g3rehtqJ/1XfuwwvUUf8Cw7BTZT1mGeFIHhgI6Zvhsdw
# data F67DJejSAOcSBsBplIchhfXwvEJObxDft9v4viU1UZ+AtFrxaY8wrYAoR2vGpwWxrRqMGyEPfHC6
# data 2j+fidUbMjEtm/hcg8/xz8TqS7G6U2z4C8v0xPwBMBzGwVRIBiqw/mMbvmLZ5zVQb4VvUAbzKkNd
# data SCK2qTS+YznmrYMd8Bv8AaegAOfpIvJujfiyW/DbL8G4EnLACnMhDAtq/PO9ItwPvVAeAqNhEvwS
# data +w7UmclIBvCIdVb6HHvphmc01ITGkAQdiPk1MX8nzv9+OAKn4RLcgPuwMVYXxPXyDONv4VP1f7Yj
# data dvwWoryCmBarY26qHq9/xobmmM9COROyQQNGsIMHAlD8H+trGztWOAa9MG0gjIOpkAzU/1iuC5br
# data DYOgWWy9zfDMrB7fzs7/sdxtnPtHMBLLTYhdoxj/CKWwTEWoAfX/Y/npWCYf84NQAutgH5yAS/9x
# data HcUydt3E9j92Hcauz9i1FbuGYvteAfuwFPN/1rFjQ6yO3gfPtX24f2JtqVibahOukYV18WxA7ocj
# data sGYAnjf4TOweitXfY3X2WP2xDFFvjNUfY7+/p7HsJfiE5W4g79eMP7uf1Yy3097G5kHs+R37DUqo
# data Fb9XK9WK/0bVqRWvvzVGJkEHYt/+z7bfNYyXx7SacAX35V0YiPFe2P7nGB+CHF0t/tlPY/F8hYRx
# data uBegInxE+Qv8gNIoV4AqUB1qQ31oAs0hCdpBZ+gOvWEADIZhMBLGwkSYBi2xjb8iU4EKGcAFEchA
# data DXowgR1mQz4EoAjmwSJYAethC+yEfXAA/oDjcArOw2W4BrfgLjyEp/AKGDjf72L7C18gYTye2VAR
# data qkEtqA+NoRm0gnbQCZKwH3XwmdKo43VDuSf0hUEwDEbBeJgE02AMlvsFmQJpQAfHd7SLsQ4Wxnkg
# data BCkoQQs5YIJcmA0+CEAhpONzTOCBHDQQiX0GaQYvBCEcOz+TcG0gF8NK2ABbYRfMx2cWwTJYDeth
# data K+yCffA7HIZjcBouwlW4CXfhATyBl/AW/oJP8B1KT8B1CJWgGtSGBtAMkqAtdIQu0AP6wEAYCsdi
# data dWBkPuo045CTYDqkAAXowAI+iCAblKABPZjABk6IoF7mRvogAEVwEed+HnIBLIGVsAY2wjbYBfvg
# data IByB43AapuA8nkNegj/hFtyDh/AUXsI7+Bu+QOJE/GZDJagGtaE+NIHmkATtoFNsGZyPI9AN4z2h
# data LwyEYTAKxsEkmA7JkAY0YAIPhCABGahhFljADrPBC0EogggsgCVwLdbmQa6FVni2bURuhV2wF36H
# data P+AYnIbzcBneof59DXkL7sHj2HbifD1Hvoa/4BN8h9K4BitCNagF9aEpJEFb6AQ9oB8MhVEwHqbA
# data NJyr6ciZQAIqMIANmZjHR4pACkrQYpoWaQAz2MEFXghAEcyD+bAEVsAa2ACbYTvshv1wCI7CKTgL
# data F+AyXIPb8BCewSt4Bx/gK5SajPMOFaEa1IK60BCaQRK0gR04Xu2RXaA79IEBMBhGwBiYAJNhOswE
# data MqTj2ZGOzAAOZIIE5KCBWWAGO7jBByEohhJYDCthPWyD3bAfDkNHrPsY8jSch0twDW5BDVyfiXAP
# data 448mx9s/x1vE8weRp4m8TuS1TvF8SJQ/EVmxZTxrE9mUyHZE9iByKJFTiTQ2i7e5eC3jmU2kgchY
# data PS2Ws4myn0hPw3gGiXIJkauJ3Erk4Zbx9twZIv8k8j6Rb4gskxTPykTWTYq3ARsS2YHIvkRmNIq3
# data DVs2jufwpHiOS4q3G/9qFM/LRM4kptOIZBIpIPJxo3gbs3PTeIqT4qkmslfTeNvSkBRPJ5FBIhcm
# data xdudG4k82Tieu4nyUSLvEvkqKd5n85XICk3jWalVvP8tVq+KZX2i3IzINkT2aRXvs6M3ieeCpvFc
# data 3iTej3eUyANE3m8S76diNI+nmEgdkYNbxdvRY4kkE8klUkykmkgfkfNaxdvegebxXNA83g5f2Sqe
# data m4ncT+SFVvF+tZtEviSS3Dyef7WK97f9ILJy63jWah3vi6O1iGcTotyWyC6t423N743jOZAoTySy
# data VpN43sR8ek+cs6bxJLWOZ0brxP/3PUCTDvFj0orIjkT2ILJ/h3/6/GI5hihP7hDv30pBpkNmh/i1
# data qibSRmSgQ7zfaUGH+LW+qkP8XtzSIb6NuzvE+zZ+Dv9bv8h/9nfErouf/bixayl23f7sJ4ntY4jo
# data y4wdr//sM4n1q5hax/tWHK3jfbr+1vH+XhnRB2wl+oFjfcKxPqNYv2YxllkC61r/937JWH/kzz7U
# data Ha3j/fy/t47325xEXoY78Bjeto6/V/DhvNbpgWVj5wFthfJQExpDG+gGA9rE+yVf/eyTRHkizAQa
# data 8Nv80696kuhr/dkXu4Hon1W2iZ8rY5t4f6yA6C+N9aXyif7An/3psX70OVgu1oZZjtwCy5vG+5wO
# data YPwEXILb8BTet4n3j8f6w79jvGzbeF95dWRDaAVdoB+MgEmQDFTgghR0YIN8KISFsBq2wm/wB5yF
# data K3AXnsPfkNAuMaEqNIKW0BUGtfunb3kMxqcBGRggbhfvK471H//s51W3i/cJNiX6BGP9hLFjbMZ0
# data F8yBCKyATfAbnIeNOCav8DtyA+Otm8ff2cTe3TxC+T2Ub49zC62hH0yBtPbx9zyZSAUcwjr0SCfM
# data gQisgK2wBw7CKbgDb+ALVOgQP06x66tuh/+5/XYM7bSz9f5pv/1sz8Xab28x/xMkoPwe5S9QCm26
# data DlAR6kGr+v+0+WLtvXEwFeXpsfeCRPuPhuyMFCCl0Cs2DdfNyth7OJRtEIAFsKo+0R9YG8cXKkB1
# data mAjbUWfsWwfXY514O3Y40dcc6x+O9QcPwfTRMAm4WF4MCpgB+/DZw3ASLsENKIP29H1kLbR5nyHf
# data wlcoh/2sAY2gNfSArnhGDK0X71sZj5wGKZAO7HrxfqlY30usXzMV3ydDWQv0WF8XcjYEoLhe/D3G
# data EuQ62AG/QawfOjbEtutr/fi2lW6A37wG8f2N7ff2/9j+2L7EjsH9/2G7f27Pz+2LbXtNrKteg/g+
# data xLY/th8tGsS3+efxjh3n/+pH/xx/X/uzry7WR7cLYv15sX6800Qf3XWizy7Wd/ezny82xPoxYv0P
# data Cagj38R2PIDn8A4+QyK2tzLUhSbQFrrEzi8MgwnwK6QDD7JBD7ngrvvPe+YijCfju+YjV8C6ukRf
# data /dj/+7vRd1hmLJbZA6ehDxyAH/AXnnVHkD2I6UOhey1c67A+No7rdxzRTzgTmQES0EAuzMEyXmQE
# data VsBW+A1OwmW4D2/gC9G3EusfsmOd//U+Fn7BMSpG0pHrkFykHEx14t8zBNMKML4AlsNElHchj8HZ
# data OvF1/rx3GkILaAddoU/t/36+Y/dH7JqNXav/ed/8PPceoq+2BJbBz/7d7bH7Cg7BcThbO359xK6b
# data n/fmPOJvAa5g3gN4Cz+gHLaxKtSBxpBU55/r/P+8l2ND/Sl4JkIn6A8jpyT+f/6dwjRMJwM39rcE
# data /8MysWFW7O8GwP+/LBMbijF/Caz7vyy3A/N/h5Nw+X9Z9uc7ZxquWX6sL5F4JyjD+M/3Fdpq8fcS
# data JmTs3YQD+fO9ws93CrHh5zP05/N8G8b3w/Gq8Wf73ar//Rn+89neuFr8Gd62WvxZHHt+x57Tsed2
# data 7L5NJvrsOuAe6QMjYEqsnoLfkRPwBiqirtUEOhPZl8hFjeIZa4MMIXIikgoimAVFUAL74ARch+fw
# data DsqgDTcGKmF/fkXyQQsm8EEYNsEeOAZn4QFUQX1uBqTG2iVgBj8UwpLY32LAcbjYOV6324vf4vcY
# data /wKluuDzXeJ1w/M4lvUw3qJLvN4Vho4Y79El/hs8gMhfkHQQEZnbJV4f8yLXwnY4C9fgATyHr1Cx
# data K65h6NM1Xt8bRuTYrvF6zhQkAzK7/vc2rZoo24h0EelpEM/VRPkPIm8QWa1bPBsQ2YbIzkTG3h3E
# data cjhRnkLkc2K9LKJMIspWohwlcmXPeK4lyruIPELkUyITuseTRqynMVEeROR0IklIDcyBMqjzchrE
# data 6/KqxvFs3COebZDdoC9Mhl+BBSrYDb/DGbgMd+AZNO8Zv176IAfDNBAQdf9BRBtLTpRNRI4hpvdG
# data ejCtAJbBWngAr6AUtrsKJEE3GAbTYn83BDmwG47C1VjfBJTtjToHtIMe8CukE8kmUghKMPaO16ft
# data SA8shp0gxv2xH3kcrsDd3vH2yRPkO/gMZfrgOKHuWQ3ZoE88u8K4PvHjkIbM6BNv/2QT6SZyMZEH
# data ibxP5Ccim/aNZx8iJxLJIVJPZITIlUQeQD6Dv6BsPxw3aAPdYDBMADIIQAUGCMNi2Ai7iTzdL94u
# data sxLtszcol+mPOkX/ePunVv94Gy+JyP5EDiT6MGRE2UjkGiIPE1l5QDzHEJlBZHPi8wqirCfSQuRi
# data Ijcj98IVSBiIZwgMh1lwCG5Bl0Hx6SQkDxRggFzwQgl8GhRvx9QdjOcqtIWRMJlIyeB4+9dLZITI
# data pUT+SvRFtSH6si6ivAnz9sAxuDz4v/cdVB4Sz9g79FoYbzgkni2I7E7kQCJHw9Qh8eOdiqQPiefa
# data FvG2M2tIPKVIHdhgOxyAc3ALvkDZoYkJzaA9TISZRFKACaKh8baOZWi8nRW77/MwHoKNsBvOwGX4
# data OjT+nI9lxWE4btABRsI0oAJrWLwNriXSjvTAQbgBj+Al/AU1h+PYDY9nEnSDAcPjfQqpTeI5eXi8
# data 7ZdCZDpSDrOIdEAAimEVbCEydhxi7cdDw+MZK5/A+CV4CC+g5Qj8ZoyI5yAYCROIpBKpBAvkERki
# data MvZ3KbFcNCLeZ7AVeRReEdl2JH43IXVkvJ+AgzSDH6KwHLbDIbgzMv67FOv/eIbxL1B2VLyNXR3Z
# data HDpAdxgOE2HGqHhbPAOZDfpR8T6a0Kh/+hZjOY8o7yDKx5BbMe0AnINbo+L9Ma+ILDs6nlWI/H/Y
# data eRfwpqp04X/vJG2TUKBAwQIF0wtQLm1za5IWGNs0CS2UO2i5TUmblEbSJCQplIpjuShFUUFQuSoq
# data KCpqEdCiYPGM4/HM0RnqODOoODJj07QUtQW0lVu+d+39pk3TOur5fzPPef7femH1t9bea73r/q61
# data 9t6tAMbbcPDLwOWCmwluAbglyJXISnD3G/j5Rp4PPQr+3eCeB3cM3BkD/4zkU5jnH4H/r+D84NqR
# data nUiBkWcksD+424z8s4cEYAq4dHCZRv69OWEuOCs4u5E/t69FViO3AfeAOwjuLXD/aeSfaX05nGcb
# data 8iu43gbuGjgpnF8GmfD5EvB2cOPBZYLLBjcf3DIT/+xkhYl/HuFF3oMk3zw8BP7HwT0L7gi4enD/
# data Be4suL+C+xt5PwvOZ+LbLXTdD+4LgvuU4PpuRTqRq4P7h7ie+5YnkS8g30L+J7IhqB/pi+u5P7mC
# data vIYUDec5CJmATEPqkHcgC4b3tJOLh/d8tr8Cw/cO7/lsfyfyKeSryDrkB8O77W1oPzaF9edNpHQE
# data z1hkAjIFqUJmIachF4zofuZPWIasQN6HfAD5MPI55BcpPefdmZD5F/qO4G8jes7X4DuEG/iuQYjv
# data GqTIUSN7voNQIHVII+7n5iEXIUtG9tzv3Yt8ELl9JD9vPfjN514Mk3oQuvCdw2F8x/Aa8iTy/ZE9
# data 30H8dWT3s2/Cb0b2fFa+Ab/T6hff81n5cLT7yciJSLIfIdRheBaS9FdwvQh9N1GKXB32ruLR+O53
# data FoQnwt5ZBN9h/An5Rci7DPJ8+xvk9fie71CGjuq5jwm+0yHfuwTf5QT3SeT5uAE5A1mItCKdo/hn
# data 6GuRg+/gWY3vEDaN6vlOYdco/jnxnjj++Qzh6xgmzzk/HNVtf8n9b5EBZNzo7v0MCWcg85CFSCty
# data MtKNJO/0yLP4x5BPI19H1o/my/NnJBmvhP8YzT/Hjbidf45LxkHwXBB6fgieF+bd3v3u5p+9WyLz
# data lHDz7b3fFREevb37vEreS/w3knz3Svgxhv+BbLm9ez0klCCHIZOQGtyfZSPJt/6E0zF8l6znvtCK
# data tCPXIbfIus/JhM8gyf6PtDf5/QHCZ5Enkb9FfoT8AulHtiOvI8nvGRBakCdQ/1wMxyPHIgcj5cjf
# data I5/t1/1s5n3Y+54DG9gf2v8d6M+TAfI3LWCfCXwP3Fm4/9/Ah6H/q6FdPwf3MYQ/BXcBnB/cN+C+
# data A0f6Q8jwzy0GgYsDdzv5/RiG/+7YA2k7h4D9GQx2jOG/z58LrhBcEbhShj/TrQH3G3D3g9sK7oHh
# data +C0e2LWPYI19EfL5Aa55Ye8xCvge9MEzcO0VcEfBjb8GbRPg60dS2lmeq+FHNPnurZz/+x2fXGWY
# data 4cCa3wuYkQz/9zVGkO9OIRyP4e9uBZzHIV0E+E+J+L8H8iHL/x0PQvJ3RMjf7BiK7Un+XseUgID7
# data mx0wFLm/GzKIPLsDV2vn/SlR/N8LqbEyzBDyjBLcaOT1QMAJycS3gM2QWQBIdLUBayB8DfhS9M//
# data naUptwRd/kvl/zvdj8mnzm6/CFq2E8atIBr2u+CGRfPfj5Nvy4/id+Lk+0HybSD5Tpu8q/grXPs7
# data fo9Lvssl3+eS73RJeA2Ej8Aadg/QBbpbdjDMfzUzzO+O8fkFQuRf/Xtlofn8O/KjQoUKFSpUqFCh
# data QoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUK
# data FSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpU
# data qFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFCh
# data QoUKFSpUqFChQoUKFSpUqFChQoUKFSpUqFChQoUKFSpU/p0yLTc3S5ZisBbbzA6ZQpmmTpOnZoxH
# data H5OjhChmq7nYxrAp4I3QpuYwkdKoHDErEUhFg0VD2Fh2KHubMI4dzo4QxLOJLJPmKfN43V5zMZPm
# data cHqtaSscFWnFFTa7JdVmYdJsDq/V7WK4q2VmTxmTZlnr8Kwt5+l183dWW90em9PRI1AE99xWO4nH
# data e1x2L9Fng59eayX8LIUA3HJazF4zk5Yzb2aatdJmqWTSrGVFpW5zuRVLlKPPT/WaV2DIZS5ZaV5h
# data 5VUVmd1u81peVdBP1HEZup1cKc3lthIomdPL32LSij0eJq3EWV5udXj5fM1er9tWXOG1en5JX/QD
# data FwVOAM7L8i455L4IORoci/F2sbwbHhKPRY4F930g4CTxjrO8iwvRI0Inx7xJvA9Z3rVBIALCQowT
# data A06HYRLvlIh3H7K9880GF8B8ayJ59+uQfAXoZoK7hfGaI3lH0kbg/WD8peAkeC0linc11p71EIOz
# data Yjw9uFo77+Qsf/+2kHgOLCtkx1wo5110H+1sC4l3qRwd2zMecd6QeOecvLuxqbe+qpB4n1zlnbiP
# data fKtD+vf8Vd4x7/eOV8PHc20g8d5iOUf0RYfF2xGirxHiECfqI9/9IeOvGeIQJ+sj3ssh8cRvs5zz
# data 9hHvJLgBOGZqfi8A1ztf4n4HbiDG2wrxtv5IvAasB4m3DeJtg3hHVL3z/Ru2MYk35ZYAHMsljAgb
# data L/4QfVMCEC/AMu/1ke+lkHjBGaB7t3e+l1EviaF7VwhOwKRci+oVrwP1yTFM4o0Om78sekCXK3j9
# data Toin6mOed5eNly0QL6aPefn/Z7E7V9gcsPT8K/OQg2jlco7yXlQoQYLX8LpWpVYwMvm/owEqPF6z
# data Wyb7f3Ufk5SQXmxzpHvKpEmy+XMMhakFthKrw2NNzbfAqmwrtVndWbKcaXMKUlWww3E67GulHqtX
# data lmqtkFaUmz0rZXKtVlps9linlnm9Lk9WerrL7PG4nG5vWrHNbiOOLPHplV3XU7khl77GWpy+yl3i
# data tFil5pISZ4XD65maTvYF6fZKuSa9vMJjK0kN3pGWuK1cecz2qcnBi+nBDKSlZps9ZbzsHpnLDfuk
# data Utm4exLLrR4P7E4SsxLHeBLvXeoYJ0tMViROlsHOxitTTJbdK4Wq2S09Uo3x8LFk62R3e5yOUpsd
# data 9lxQVbioTCRJpC631WV2W4uwCEUer9NtJTqkMpBSp1tGbju8MptDxlUGkt4TLO+Y9An3ghqLk4tM
# data ZIks1QIx+DSJsmWysWPhWoIstaD31dTZPa6tWydzW70Vbth8dqlzWd3lNg/Z83mmJqcU5BblFBRM
# data zZXZPbJUe0g+4/tMXAJ9SOJ060gktbiDyJoJ6+5AWTNhfFfaydCcHnMJp8LidFg5j62UrwJRFqx5
# data eNVCrk+Wecusjq5SlK+02KDJy2VgL3pEVP4q3WJdne6osNtJ8bHlQjMIr1SpTRrSxj+jKCHt/M/0
# data /lQrd6Xt3c4/0sYW95rKVE6WyqB5oVnhZ0lZudPSqxlCNIa2PtfoXJN3TxQs+xK+nj2uhzU6RCnt
# data lTS0kfq4wzVTr8z66gC8Jpf+2PwhCckMlo1rPv6879E3fa/s8m043LR/Y8vubY11Dze98pz/mVe/
# data qt4wTrrG6V4JbV6+0mstd5F+TfeWuzh7kUrsQOoqd1ohJ1zT81Nd6jGvtlqmSr1us0s2zl3O15Vo
# data Si+zmi1wRoI56S4nw46/DEG+OR1wgUvc1WKyYHL+8mSo4jiZsTB/AWrncxwny1s4R5Y/a4FsgXHe
# data TKnbuqrC6vGClUjh2iNJNs96t7XEK3NyB7QqqwWaCCwjGF2PzLoacllDsoL8ZB6rG+LA3LJ6HOO8
# data MrMFQl4bjCGzjCRM4/RV2G3lkC2US6PmByiaswq3XTZVRuxf0PyBYUuv8Lg5i19CbqeuKvXMl6Wm
# data utxOr1M2jrfh4+CCwwmXKtfKxk0YJ1vaNVBSU0ucDgeUPdVrK7c6K7wyFVwrN1dyYZkWA2A4raR8
# data MpVSq9GFps+RjZvprLLZ7eb0jDT5ODJk//myIUs1hPcWX4pS2wpZqnS8lBhZGBLYyBCXrEXpK6wO
# data q9vstfJzkB9cTU8eaDr2eHP9U02PHPLt2Onb8SL/s2nLy/4D65v2Pex78BlulC0BLSnc6gAeoj9R
# data Ni47jaxU44i2rPGJ0KxyfsDzqnuo2/dSc/1O396nGt/a6n/7OKjmlEJrT+1DK3dGhnuoWbrSuvZH
# data o/GrZRFECcZGewJXODsybty6CUsSzKlVOamL5amZRanLwI5g5blK+ja/0vTwq6QhHq8hpQqaEFLj
# data e5JAzb3QunarTKHUhVav78TB3KH0JHeuk8cFexMneM/OLMsIXk8l3gpvWbqnxOxIha3AHeMmJHbX
# data bypXJc4UcmrDq7Gv1re/OrQa0pBqQHmwGhkKZR/VCEscVg0ZtOCSrBUwncuyli37yYz59uu5geA0
# data rZN1rQwrwOjJUo2rZON+HdY8S7vaZ+lPNdDSO5ZAr0LfQsempWfdMXVs0ZiJv0ldNjF53M+s4djk
# data e6BkSROW3nHvWL6miWPDmnxsYtfy83OqnSQzEssDK7+sGAptAUs2yzB9/uxZYNBKnG5Lmiy/VGZ2
# data yKwOkotbVup2lpOw005CNgfsvMESeGEdBFX8MuEB01ZutsNOqhy0wX6q20jaymE/N4mzi6RlnG5b
# data FZdWZrc5Vso8XrAqMmIoPGnSVW6YRN2dwps/7BZiBzmrAJGCfb/K3TWCbXfqZ89bI58xbYVzwvgu
# data w7XKXcQbmntWuceMmTrh3vBtE0YIjqCurpqYTsYQZBW6WvdIxyeZSlZ8/hJkkdSt8F5+Zk8dt27c
# data 1Knjgr3TrTBcLz8HVrnJFFhhlSnVwQW7+zLMDKVcreu+kZLC35ONkanHg3VLta4K2jcuo+Ac5ANc
# data dtwevgjWiHKXt2v/271skmqF7zJ+ZG8+CeZ90Ed6MmzHjsr47uN0We0e608r7VtVlxLYm9zboxKw
# data +XjtTf/Ow6GmXJbjcsn4KfDtqa2+k2/49h1u2vJQ0763GusehD1J86sHufnlcK7hzhElsCCmwqhP
# data LVXI0kFtSXqFiyyM5OhgdVimkoZOgcjjZRNlCm3G+PFSu9njnarTKOQK6ZoyWDX57iBRSD+R5QzS
# data cU2JpwaP3QrGRMVvuftc+lxOu/2OcFPKDXhYNb02R4VVGhwnP3eR65EQJq3X+qNrVIiC0B0vl6hr
# data jhHhKt1l4Pkr8kz5eK5gpFlI/l0JuWL0nNA9utz35utd/QT92Gc/Jd47rmduKl3QzHUt1aCnuX5z
# data 076neT0tmx9ueqLWv/tt3+nHcaEJppd3Gwd+UzfH7IaqkgMyFNS52gYmLhU2+RVgueZbvam5TudK
# data G+x2+E1MmmyWldvZ2Twuu3ktmSjlaT0UlnDxyQnDvGalbFyPezKZ12l3rrG6U5KhwX4jS/81HMlT
# data +RRZS5ZkeVzmEitZvdJxYoaKp6I4Jf3XS36dtWxCz7iTEhPHT5ZBeWxe0DvJNSlxMneBxF/qTk6f
# data JEtMnCRzLVEsGz+5l1aY+pCIlGWJwbJsyWznsiUzy5ctyTEvW5JvW7ZklmPZ1HRibkILngCxJ4cW
# data weIsN9scU5em3dFjWUxZMnmpuzvauuTx6eNlDmult+9ikBJyjTLfOH++IWdBztTulXNM0aSpaROX
# data ppN1E5TAjtszlcT/CU0GOOYshM14vmHqEtDCJ66wWfpMe29Y2DjLALaB6CPZkUaAlOODoxks1GQZ
# data sVjk6iSuRGEaxoVvgHuOPLS4OF4Se254yByAMc3PARjTjacf8J085nu0tun1Z5r2beE3qr5HX2us
# data 3w+nLv+eTfxY57d6nG0Lzer/4+mtxyjkDmVdR7nuI246tyXinxHhYa73Jh6Ly5XV/+AbTdXr+yhr
# data 6Jasq3V+1XWkg34oXx16mgs7z/7yLPGgGXqJPy92n1LBPNgc1lTu4Rb3+CrVWumyQa7/LA4X726z
# data O81b6f1Z8ezOkpXhD0yyfqR1epvSkAWQr25TzTbfg0/zFrSHFu64K0ej2LUL4dY03nBLuadCfDP6
# data X9nie+d+3ko3v3F/05Nv9G1jpfTd8r9TVrlTXY4V/9o8uOf/GRl9P/9XypUarTr8+b88Q0mf//87
# data 5D5jgYllu990CZkU7r3X11EMoybvkFnuRXCEmpExUrgXz4zk3p3GKhkm6MT4/i743o+8Q1SHuGyW
# data d8H7wpD378F38MPxHtvHe7fjSt5F4Fs5cn/fLeJYztnhQiXL50vuk/erB28Rx3KuE8KdWK6ud89s
# data z28FkkPuESdTdrudDO+C9+b6vJa+2jIS3/fPg/uh5bNAHha2u36EsdgO02YtZOxZY7Wf//HPW1TG
# data v6y+vLHxTcfCjzLTwZ6n2y2pYOMrKlPN7vKy0jSPM00V+p7z57yfTI4I9qs05CsCEr6NCXnVzgwG
# data tyQknAjuqZAwmSC/CovPhoXvDgtPCAvPDAu7w8JvheUnD7u/ICw8LCQ8CJw27L44LGwKi/9fYfnF
# data hMWPDwszpaX2Ck8Z46rwlpSZ3Yy52On2Mh6vxeZgiorMHtgheovIaseUrrB6PXDHbbc6mHJrOezP
# data SajE43KQ+M4KL7la4lrLXS1zQ/KSSnNRqc1httuqrORmuXO1FS7DMCgpIibKW0Q2x4zbbPNYGXKV
# data DAcNM60gX59bpExTM0X5C2YWwQbRusLm8VrdC2bm2mH1XWAuthM9K8qdDtRTxEftM2LXGBFw86j7
# data X18hMhMfDGm3WJutP0m7E8Nk7JPvRw4gOwMsfk8i4NgI4aEwGZoJYZxeIoxmmDbCgQxzlRAa/gbh
# data EIY5DBwGk+YIIaSrJYRJd5wQ7FUdIXT6KUIJw5whhGH/HmE/hvmAEPR/SAglPUs4gGE+IYRKnCOE
# data gXGeECboBcKhMI6yU1tOMUyruPp0s+hCqk904WnfgAuPXhC3veNbeg1mwfuP/uP232/9x9Jrp3xB
# data /4IQf0GI3xDinxLiV4f4J4X4k0P88SH+2BB/dIhfFOK/8UO3/2qI/xL4U1vaZmdfZhO+7Hzv6KoZ
# data r3y/bup1w8BXUkxLOoXyEWWBjuPfyk6ysv5w/XRz26N356eY1hoCHU98O3GpdOLlhtzRx75j7vvm
# data 4/6Xz+dG7GCSByRNWjC7LaDc9uJHLawyxcQmRewR7mR2sG3DbzIpn52N2NW/fZKEaXvyBtM+MIJp
# data F0ujX/paPNdUbcozrYz/r04mO2rHRy3Rhoc7ddlM2/gfYkxzTUzbmB/YpItxWzrFcsF1aUdUez9B
# data 5GOvf1ftfP1c/+++LZ199ZT7mCuQcM9b/S/f51JWZ5k2Xr0vt8N1rNp58bakY6sCHau/VZkSTQuM
# data v/qTMINJhDSW2W3V0lcYvTGrIWrM7DZGzCanG17Tzz5nuCjOaRvOtF3qlOeJEyoNTFvmD+l5/RPz
# data TcSf/0NqXuQeBefP/WFiHpM4iPNP/WH8jHsMS8r6HWXa/tIplQU69N+OmUFaMA5aMPLb3PhCfWHO
# data Un/Ublb92ap+hpN+JiFi10ct4sFs265rXwALj/YbFdH6J0bYFiWccE14JbaTOTPpolCYtIBV1Bib
# data G6L2sspRhuf9rmWzv29fxWbIDGxb2a1ok7hVxHBX2sy3akz7/Uz9Iz+wnH18P4FhvgRjdh7cn8H9
# data AdwHnSxTCPegxv3ADRCcutskOs4e/7Iz7kDEc3sMcE0oPi7KWwyLZKDjP74JdDR+s6mD5b4fi5U/
# data 7YuVPe0Tyh+9IJDt8MPq9tXoQDq7KBC4aIc4c8i6lxc1I2p6peEeQ5Vho154NmLGnwqFR+OmuaYx
# data 9W9BnDpw08EVEJucJ5lRaZBMv8cwckSV4dOBbOtzbH5MzzTbIO5WcPHglpM0J6QzpNOJ9pGVK09K
# data IGbSUTG0PGnlPChtfSByBpt4j2GES3x6MaS59D3L5BF7D/4scO9B+whHCTvZURLpRv21Bte0zhOj
# data If3islGV7ATFp0srBRPSzz5VOWL2y+JU9j5DRJs8wngxdmjn0kDH4m8qlwU67vwmlutpduKW+oPM
# data VJmobYrIcPGJ2Jp63TJShgHcXcHEAZ9Gz4hsuyPyHsMuuD7lG+kMBsq1eHnnadhgjP2Df6rsCpRl
# data AKkfbDj+BuU8Q8oK/ueBrhMik3iWMe43hkN6psF12l0W28mOnB/vWS6ceHTB1YZAx3OBdkjvhbgd
# data JyJN/U3sa4NMOlOsKdDxaECUEOj4G/yUQ+izQPzRBFMK+P4c+LLTcIZJhNmpEqlFU3fqxec+zdXB
# data ndVcit8FhLVtp4UTdtYfXfri0hnZ4oTcK7CyZzIXo5nqi/OFHQ2sshHylG2s+9oFeUaNYWS/leRc
# data i7gqamNF7NTftv5WIGzdIJx9MVsQez3y6uevf/z6xosC4caLIuG511s+dp3uPMGmiEwDTKPPRiWw
# data bbfdlE1i2gVRTDsbMfBsVKuBsTHZDCtn26Q3s5mDjFTNpEacj0xSuXSmztMjZN/5vQvZqckjoN3G
# data fec/+h0zW3wi7WM2JbpBmrQoN26GQPHMdeGQQnEt3DlcD7WUi08LdJEpg8992cy0iQZJBw2KiWb6
# data JQmvs22sPDvmov8Dptnfnws3+s0wjrIvm5XifHHePYa1hkqwcfaviZbP/XGyT6HeL7/00kt/gc1Q
# data ADYDT44iY3HG6HETpZ/ePmP21Xvdt+ffDumGqviUc74ePiNKwepIiUZKolJG8WWQxsfEx48dNmx6
# data lUHQulG4627x6Vj0F67s9A9Gf5z9sj8G/efsl/wDIIf73P3zB3Tl8JGfkV2AMrW3tbU9BWX6HZTp
# data aZjfXvCXgVsKbg64KeBK4N51cDHjXScE5+TX2KuSswNnvJU4MD8G9BViib+/xGYWxJOxNqpMBnG4
# data Ps38Jubr3Ii2qIgj2Y8vm5S7c2F8GauOX37RfwlsyxDQeRSc7kTu6AgTaYl4KOdL7pH58aB3Jer9
# data /SWw8SI2hbkuuipqF4lmXxTFDuL7/8bwJIE8MpW5LrzyXLtUyFMrPNgqFH1QnzzlYPtZ4bHvmmZL
# data PpWA3lfd4nxJl96P/TKT7jRTvxPK8fZIhtkP5ZgC/hLwb+DKJKo82D40Yl+q8NxWPfvpTr303ADo
# data 3/7KAVwrVmPp1l0SXBcNYsd8GMO2RbGsOuIa2y5YlnRUf5EVfv66cKHudCL4rvm/h7YdBbqXgW5Y
# data L6dFmWpM202jTUzycX3057Aubl47nM0Q72KT5sF8OhOYafz+c1bd5mfGgH2Wdvj1ZWxrDhtzYrte
# data +lkclOMPiXH5cVCO7VgO3SVmQsIXG8t26Ec3vFsmaNULd+uHNwhtO/TDGnLh55AGtmwnU2072rph
# data YL/PN+g/rGeS2KRNevH57frj9YyMlcUZYk4zSd/5mSRG1ul3QHkfH8EwSXx5Z29motoHRdxfG21a
# data b4KV53rEZZmpP6y9UcqPY1hloKOpdaJpjItNZBIiZczOQMfDgQmwckcmMFzogYAkiUkYYRKbotol
# data EeTKvXBFDLFTTCS0OiBOkiSON/GxnYG5sJYHOsS3atsZ8bjzJ9sjBw74IlIbmSSEFDouxbKAMCky
# data MRNT3BmIqCV7ixGdETERSSM6I5kRJkEms1OgA4saYDMOGyVnmbRvG5YZv27o8DNjxe2ByRmmy35W
# data U2v84xfMmF8bL/t1JyJM/cqiTcKTQw1xiQkm2SiYha1jlutO604Ix0eYok3ST2Og5fMH8+P+CLZ8
# data VWug46lb0fmC0bPbxjNrDXX1UUoYq4PGG7b/cIbZ/oNFEXNd2Ham9R8MGW9XRzPMSDignoS2PQ/+
# data mBPCyufah4r2TRKeewjG2Q59v3P9YLTmuPvl94NchN8JPHw+plbBdeEgpvXvDBlp2ZXiHKaNZaDP
# data 6h8BPcfiGOYK6I05Lqrcqo+A8Sr8dFmnaAaTtLuJ0DVNfKLwJBnB7Ym8HRBeHp7Eax7RylQeaB8q
# data 3AczkNiwK4m8DQvG+NovPq2GPBZBHlFQ7sHg14L/6nAyNjpmR02oMd1mYrf1+zSLWMDEzPwsLvVE
# data 1H/xotj0Zee5A4GO0wGyb1hvYu/4b6PgcyHXZ8zYDBO7a7FpPPR4ZaDtZGR6BNi6qDZp4oR0Tc40
# data JqK1n6gxl1gT4YV+8HMTOBI7G+IvD2y6yAhJ6PPXSTj5Fpvxa8OLxr809Gtn+33ol16PuHq8feEd
# data W+uZZDb5Kz/RJQU7ctV/6Lp0yOyLK0Wi1vmiP/ojiXZY7dg27fUP9dH1bDKT/KGfv5J2fevwd7iU
# data fHjs9WjDG/5PwH7/AAePgdAexK7DHMmJGj/U1O9TA7RBZGJuvoFrgwxsg7KLObCuC1urmbOdBmX2
# data Ze2cnIu/ZaVJ0abiwexk5rrg8oaLBlFng+Hi+uRNVw+bHmgbHNk4RHpWTWxOojpfHaLtr37TNdGV
# data RJOwjRWKYQax6kDHCzcjJ11peP9K9ZCoRHINxuRNSbI48f0rZ4YM4lbvJ26+f4WBORfF3X30JtHx
# data XvsAltOSyGvZdHPgpMsN4B8X6PDfEpnuGf33keSeCfaTrJbEDHS4b0rSLzdEjfvP9oHCf4wkeZG7
# data /D3LTfaOyw0H28UCsm8XJ0D/5izynQUb8h0csPvBeDkTz9vXFyD8tzjetuyBFf3J2ijT/s4a+Red
# data 22rZx0Q7XCdtR7/sTM78QyL8HA5OQubCUJwLZ1reamcGir6Q7d1jZM+nTIz+4stOUeYfIa4I4opC
# data 4jb72b3CicJzCXtZlXjiyk+/7GzWnYV4zXHgxN3xPvF/2Xlel335CyWMVLh3jty7XMG19/v+c50i
# data uWCHYM+5zmj567A76P+nLzvrIPY/IPZxiH08JPZr/mMY4yDE+ApiHIAYB0JiPAX6GGauKWJHoOPm
# data 9Yi9MSn9oVzVENsHsddB7HUhsTf72UTB7g3Z2/W3fyaSi9tjxHEGkeE45HHbZ5J2VjLggrSdlbK7
# data 50CvvnRTuG3gSSZtVwPMM8lUU52pwDTL+HSDcO/x1t8OFHPt5W9gZA9B/rdxs48dJ9o742imiaR+
# data 6CYL8c4MPFc/2cTuYLWi9LaG2RcfFDAJg5SFpv6vzcsNWvtvmpmkXab+O2qNAxv6731Orz37ZeeH
# data 2svQrh/eBi6qu11T/JNNi00pZaIEUqJAxxfXU8rmQl7rr0MecKcM9t1/ut5aNsMoPC9uZ8UxGZ/4
# data XyqbfbFFyCacXeq8KBGS88xiE6lpXM5kkzg70PH29SY/X1/lzd8xpMSk/wu130P+hZB/YUj+zU3j
# data R042icYvNh2uF8FqFOjYd73/bka22DRDT+wo0V5Yv0g/2ZTPhQMdW6/331sYNR5qFKu9ARpjQGNM
# data iMb6JplpU9tNEamXGHa9Xoj/sv7q59L2gGrcxIFkhGlmX93p/rKzcRi4SNKTG7iefLbpUnIzjLNP
# data SscnsnvnmH5jAItePM/wGKwRj/1wZo4AxsPa6+xuEdcb791YOXrUxIhtwh1S0HlwWOTlJ5JgHEVm
# data X14xmGi7p2kCrMQDDpOzZ6BjbLNwLzu2ULXSIOyU2Qe8RlpbV6ng2g3WwGszjVGdbL/sK/+1YXJl
# data YTb4o7/1f9ESCauyzMSMe11/rp5VTTDthnyZ5gEvS3acNGadV5pg9TAuOh+x1zz8clySKenpIaCj
# data bsFDesEugaGj4QMDqxHsPab/7PwirsSt18nPuOui0bAGqgvB/7sbzNjGmCiTcfRXjHAHk5p9/o3W
# data 9wZWQduez8i+fBe07rmh4CJI607iWjemKa4zSiYzJVVKd8/PFu4R77jV8ci3wr1QH8E/FjCJJaNF
# data O+C0O6TfY7vgRHX+B9GewZ3sHaLHCrNjXP32sMrH9d+eZ7VPwzk5adduvag+cve8EXGdwhhWtX6B
# data YLfU8IQ/MnV2GysR10eMiWglo0sgFO2QtAd008CSCKYe8Yv2vADXmQni+l2mjzrF1aR9D7WKWcGe
# data QlPEdmjpGzUnhXsjdh/T9/8iac+VmELTn5ZezhW0RQlYzZAcwR7eEn55rQ4slOAsaf8/+iFH8Xl/
# data IZx4Ah2Tb4hM799+Qn/m8pvVzjZhhKg1QnL/RV+leOzhVl+lpDVCKNjxfrtIGJvITKyrX6LPNdbV
# data 55oSwcZ+GjXoz++3R0VdjM80FZqEj8EO6YZwzzMjSUsLbwj2kKuBjlvX2V/97WM2IyL1Tw0DXp5j
# data Gm4i46r4h6jRzJXa6rdgL5XyxUJTdFLO92NWXYS1h+XWHmNEZ4PxojTjtdjstpeqwYKLD7b3i4yA
# data llKYZpiyQHN5DIz1a0oIkXxYTaCj/Fot7KdYbWR6c0MSNx8vXiN2NrvtwfVMorONyf2oRZAk2LPI
# data lLSLH6XN1xebvmhhYZatuFFoMkCK49f7t+skESajce15MmYhJJ5pZK68Xc2Mi2gPZM42nrl8E/y/
# data Mp3WM1dGrYedZ7uzTcLEJuXlCq9HMkxKXX22XmxgdUzbwFusTpKSfXn4+n/AqvnbxL/n/4NbNf/K
# data zb6vGmG+wI6UtFHMtfHEn1hoEmQEOiTXtNBDkFdbQLfoolgo2FtoWrxs9zLYByQxSdMNOQZimQId
# data 3/1Q1y4Y+HUD6dOT4GtqYDNe00thZ/klWNiX9ecbvoe95T2jM0zCHe2wt3xTf1/HtNeEe5kxT+nb
# data /GdgV/eDuz7/DFemd7gy7W5kxsYnak2vw0zOM93q0H+jN/G9eOXaHGNCA6uJSBvZIFSz2tP69gay
# data 5kWclZuYsRNM+RDn+WtZwLrhfOmevpbJ7Zov/pACJ1LGsND/1Res+u9+Epec4x+9RtJHNoznYv0V
# data Y/H5sWMDHW9d22D6vb+7PNlQnmtfkxxIeV7+ifLkQJxfQ3lyoDy8zbkLykP2ZM9iTkO6ypPDlWda
# data V3lIrEcxFp8fKY8byxMFq5uCG4Gwi7omeoLVVENIwYWXX6s2DmgQ7Z7HhRZBKKphHt6bByFxvVA9
# data y/jl56z2syYyAkn5yD3DNeYoqyHtZjRehRF8tknK5T5pxj59v08LYfT8LrEwvzBk9IA9flu4d5FJ
# data sGefPmnXO/XCnYK9CTCv7rsmgBEv2CGeeN/VB19N2Bs1sd+nM6Cnt7pn5M/IC92zHHw7gZsJgQ7r
# data NXZXwu7FUI7Ga6wsq1FuEiSQstzq8AaMxkjTHR23vyIbLdgNVlTOjD1nOhPDtLXeFOxdMiJyR+7I
# data qB0Re/vBCbckXrrjDl+dchyzAc6VLwxlmG9gP3on+O8B/+fgTwP/fPCPgH3WYPBrwf8buN4Ie1YJ
# data +GPh+n+A3x/LMMPBvxP8J2P563+Bvdr1IQzjJjrBfw/4JeAXgX88+D+G/dvvId63gxnmMPhrwf8M
# data +M+A/3mI99+DGGYM+Asgn1UDGeYSpKkD3V8MYJg88A8Ap+rPMPUQ7w+Q7ko06Id4bSdEJpHsodqB
# data pqFwOo7cdqtjYkCyjZULYdeS4upX23Z6f2eBXAk2jU0YvDfyMLtj0F5mx0ctQmPM3o9aoryBjr9c
# data a/XHnHigVrwPrqrZJJjV6o9a2NyUZHJS/M9rkbUxcKIrPBkNvXw9sV9+NNfLfq6Xb3XsvCSs3K2P
# data /HiHXvRpoEP+AzljwblNds3P1KdAWWf2g3aJJs9uUo6yuhhYe1aeZGXi0+TcNFEZPDddR232S/LJ
# data komtnzKyryH9ZzEME5AyzCsDyfMF3dHomYbR9xpiO9nbbaAj5oIEdGiUEu4phfDyQBWvY/qlFJiJ
# data 8ktMSkuD7vROSPsE6Hkb9NgGknLc6thzKzc+5ix5atXvT1Ew9ua6o/KjuLE33cPrSLkUJT8jFsNZ
# data cR6kXQNplw/k9t45EaZhpttNNaaWk4uPkucK5Ur+uYLwu3mYVnpJJLvVUQanAX38bQ2DIc4q5eD8
# data wSFxLvkHmUicOyFObvzXZ8ceVcI800GpT7WKklJMv2thNL9rEXhhv7mevBuZDPnnQv6Xwd0Gfh1f
# data llxSFvKEYdHJLKhFkRvPkd/dhSV5v1UMOg+2VoN2VsbA2Bh1KwpylDYooFTrlfJ8RUj8Jj+T8lGn
# data qDrii/8YxcDJ7WOYX4+1MgnsFLFpdptU3L89WiLcDq2f/tJJxVHydEX4stLEKm51PHRLuPdt/diz
# data o0HrE8rR+aNDtL7tl2f96XUJnJRHwN2HlMPzR4TcPeJnFeLrjEw4/uMGacIMkxLKa7nFyFiwZKKX
# data BU8MaRnI3N88kEkxcc8rNjL1W6HuRyUM0wLzYin414P/A/BHgn8i+HeCvxlcf/CbB5B2CkyLhNN2
# data f2ilyVCCp5ST8ydz48WN40XJtdLgVpEpwSTgWunBm9Wm2vbAHdIGJaR4TqnIV4ak8EE7sTv5VtJx
# data rcS0ftl55ACcmKc+Y7pmEO4cCiP0mZOTjgpfzjJFcuvUtZvCvbnGiWcToZ8c7oT8xBB9p/1zIMa5
# data i3NOjoLcXlGOyh8VcvdV/4FWKZMK1lYiKTiaZyI6+3Fng1sdf7xZYPrAzya/T9rqSdJWD0BbyU0i
# data 0labmfpSqP9DYobJBLuhBv8i8B8A/1WYj41ACYTdwPfBtUYxjLM/f74kT7cfqr3NtAvK9cDFDaYv
# data Ohds29+5tNZ1cthevemjFmYHa4oF6yG8C/Z7tYGOE539uLPR7ItbRHLTILUlN0rdGEPOx6JbtUfn
# data wtgLdOTeOqBXnpsAa03k4UDHgVtdmhJiwSoFdZ3zk5VOcqsQUgkgVQqkuq0r1fDAV/5njQPPqZZO
# data XMDKNxivNYhkczmbd/QGsXmCs2DRDjX4GZnOdcLfdgJ2LDA/omSxpv6jIS+hcEe/z8aStUo5Nn8s
# data 18YP4xiQX7wvVfjagPNDXOKEySZiPxJuQpvu7G7TCLCkJ76rni35TJAwpFpsmgxxBt6cbEo0DUho
# data 8sfkP6wffH5ItTBhhytSRu6x3L1+CYcH3+q4foP4pQm/uyJhGvzEav1JKUar9TCOgTv0A5li6JfN
# data sEW7HfriAtjNCPDvBzd9tLjeNe1MW/L6Gn325WHrB+mZttvW116rvnL02vrLz7YKhb9tv10oelbQ
# data KhxC9v1Pm5j6164w1bWt797H1OtbBYKU+gOt77pqW9eHhNdDOCcknANhNiTMQvhdZ0j65ZA+JLwe
# data wjkh4RwIsyFhFsLvFoWknwPpQ8LrIZwTEs6BMBsSZiH87uyQ9NmQPiS8HsI5IeEcCLMhYRbC794R
# data kl4O6UPC6yGcExLOgTAbEmYh/G56SHoZpA8Jr4dwTkg4B8JsSJiF8Lu3h6SPgfQh4fUQzgkJ50CY
# data DQmzEH53YEh6BtKHhNdDOCcknANhNiTMMjEm1zTYk8sYmWsaGSn/0X67QHZN0OaaJj5K3rMwbZaT
# data zPjOs8ITgY6Pbp1ujswWXGeuPNMqZF3TuI8IxjNtv1pffZGNzqvP108fzbTdvl7I5NXn6h+CcTia
# data G4dJ649d23gZtLcdgHxJDqIDTKtgMIxD5kkch8e4cZjdCoeP+uda3/Uc48ZhMLwewjkh4RwIsyFh
# data FsJkHHalLznGjcOu9BDOCQnnQJgNCbMQJuOwK/38Y9w47EoP4ZyQcA6E2ZAwC2EyDrvS5x7jxmFX
# data egjnhIRzIMyGhFkIk3HYlV51jBuHXekhnBMSzoEwGxJmIUzGYVf6pGPcOOxKD+GckHAOhNmQMAth
# data Mg670g85xo3DrvQQzgkJ50CYDQmzECbjsCu98Bg3DrvSQzgnJJwDYTYkzApPwbklD06drmn7LgZ9
# data unpGJqqfffGSKxt2jN3jk8RNgjHKx2JSPqiHc3F2XT2Mp2ymLbqOGX+VG6/Hw8ar4MTsNjFzs6Pz
# data G8Fp8s0I+V6EfCkzFf+2Sz9kDHIsMgMpREYiY5EDkP2RY5CDkSlIATIOKUFKkUHpL2W2zJk1rb90
# data hJTJzzPMY/INOQuYfOMsA+Nxl6QX/esl3V3hIL8Zg7/mH/yFifRV7lS7zWtNX211WJxu/PsAK6yO
# data tBKm1Gz3WBm5bMpUmaOiXG/zcp/SB71wVaEhF1IqHB7bCofVIrM7HSvGrzbbZb/6VVe0qVNlcqZL
# data a9Gdxnnz82fPKpqZP4toIL+RASoIINRHtJxCRinXkZtuq6fC7iWx0QfXlJkatY5RKvjE3C/Awn30
# data kQJqteQCV4VK4quUTQmJyF1fS3xru64zjhBlE2Qqvv5cdFApU2NdZAlTZbMWFhQwKX3XbYJMzf3K
# data 0fgfK3pKn5XtTsfnm2JzeMdzf/SBNHRXAO5omWLSvNDSigy+kT3WFZ5gscj353ar4ydav9zmuJP/
# data i1Xct/ndIXLPXBl6rzv0o/3UXWBrib2rvMQP11XkQqrip+oUHGy5ZWZ3cLTxfrieP2uBQtOdFdS/
# data wOpY4S0j8boDvSOWlBTj2EUfN3QZPglpIvJ7VAs9VgsZsMHLU/jLuWaXucTmXRt6a4xMxzfsP6kx
# data dCM3En983AebdvVPtSvXaHDZbeVGIfp6RJ9nNBqK5s8umD0T0hiM0yDMJbUFa0eKPUGm6x4zoTXg
# data OoLrgEz+Qp9TLUOjAylgyB8w6xr9coVSpc7QaHWZOfpcg9E0LS9/+oyCmbNmz5k7b/6ChXfeVbho
# data sSx5zISJqWnpWbxy7rdPyO8lEfboLO6vd/Q1gPlSpHX3MURKVTAW2wpSnWBZsHf4e+Pk47iu53qd
# data +MZljuutZ2pwFDFcaYKafrwu5uISi7V0RZnt7pX2cofTBXbCW7F6TeXaqu6WmJjOMCVme8l86wry
# data Z9b0wdwYHMu55LduuPHErxPRuN5IcL3qj9/RxqATh8Qzu1xgp0niBU59RWmp1c2ssHpnVZTPM68x
# data QPPNdFoq7FYP2AIv79XzvyXMlNoA7jlWh9nuXcuVYI7Z67W6HR5UQFLnwnBa43RbPEwgSjowdsTg
# data 2LjR4EaMHhYXPzoeZPToEeBCJSCNGTE4LmbwsGEQa1hcXHz8CJD43hLoP2wwxBw8LDYufkRc7GgS
# data czSnLFzjoPhhMcNATVx8XDxohIwh07jRvSTAEhGAiIhEgkSJxRKJNDo6uv+AgTGDBg8ZEjt0WNzw
# data ABcNokRERJD70n79B8QMGjQ4duhtw0fEj7o9IWnM2JSJqemKAB8vMlIsFkujY6IHxQweGnvbbcNH
# data jkpMTCJR5KoM3eRf5RhIRKIPIvbrFxMzOGbI0OHDhyeOliWNSZkAsTSZU+7Qm6bPnLsivB+65yzc
# data mk/WG+hS+9qZYAEZi9u8xuR0l5v50cF2/X4Av8/oTsr/djeOL0+OZbXZUQK6QeMCp9ds51KbLRZj
# data SUmOw5JP/oyh3WpebYXxb7XMd9qd5U5HrrPcVeG1GmyrbR6nm8u6u/dJqMC2osxrqnCUkF/4Dg4r
# data yAGH0PwSp9vaszZ8pJBrNg+MK6vbVtLjWo7dVWZ29LoROmO4gc01Tvf9cvNKq34t+TOFPa/1zoJc
# data /ZFMyC1jiY35X7c/PPfnwH1syN9ei8Fv/cnvKoSOgeB98ssQvxlx6/cmw2zmnkTvWhf5PTKLtThx
# data UqLTw3ttZgeEHOZycqvE7fR4Ur1Op72kzGxzpJLfW4a7uPZABK0WgmZ3SRnsBUu8FW6SyFxu0agT
# data 76W/sUWFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQ
# data oUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKF
# data ChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUq
# data VKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQoUKFChUqVKhQ
# data oULlXyU+McMcAseC/0Fw0eCSIximP7BwHMMMB+67xTIjgSJwI8AdgHA8hr+7FXAeh8SQhJkkZJhI
# data 4IcQlgK/AtcPXAy4oZifkOgLsIwAWAkuFtwgcLeBOyLi/UuBg4FzwA0BB8VjRiOvBwJOUC++BZwC
# data 8QJ8mGkDxkD4GlD0C+p/8Bbb5ZdH/M9dX/JDyHUR1Hhabm6WLMVgLbaZHTKFMk2dJk/NGI8+JkcJ
# data 0cxWc7GNYVPAG6FNzWEipVE5YlYikIoGi4awsexQ9jZhHDucHSGIZxNZJs1T5vG6veZiJs3h9FrT
# data Vjgq0oorbHZLqs3CpNkcXqvbxXBXy8yeMibNstbhWVvO0+vm76y2uj02p6NHoAjuua12Eo/3uOxe
# data os8GP73WSvhZCgG45bSYvWYmLWfezDRrpc1SyaRZy4pK3eZyK5YoR5+f6jWvwJDLXLLSvMLKqyoy
# data u93mtbyqoB8yNJfbSqAwTsiEV17s8TBpJc7ycqvDy2dl9nrdtuIKr9Xzs/uZjMMocGTceVneJTOh
# data /cMLGWcsxtvF8m54SLzgaBkL7nsYayQeGf/ExYXoEaGTY94CnBfELcf5IsQ4ZH7oMCzAeUTcV33k
# data m83wY57EI+OduEkh+QrQzQR3C+OReUKcjOHzZUPiLwUnwTRk3hE3J6weZN5ZMZ4e5ylxlXh/WEg8
# data B+qPRDtCXHQf7WwLiRecQx+ExSPOGxKvM4J3yxO644mRVSHxiN0iTtxHvtUh/bt8HO+OS3vHq+Hj
# data uTYQG6XknZjprksw3o4QffFK3on6yHd/yPiTKdH1Ee/lkHjZSt55+4h3EtyAoD0FG7bvVu98ifsd
# data uIEYj9jtAz8SrwHbTog28SDE68TxEjoOPsP6Bu34vgDDWPrQ92VIPL42bJ/94UO9Qo4CcGyf4+Ui
# data 6pN39TvLzdXQ+UHcFV6Xi+mapyyj6mMedZeNl0VwRcj2jvd/Q4ptdluq1w22D8yyJ83rWf1/fx2X
# data g2jUao4gYVRoFGpt8Bp/XaFQZigZmfzfscmo8HjNbpns/9U91qyqNTZHy9ubmt/c2FSzTdK8dQv8
# data l3i8FRabU0IGh0R/pyJPo56pWWMsW5ilVil1aoUmE/5JFEoF9JZEIW186/HmjS9I/Ee2+7a9EJ72
# data 7hnqtYrFWqsyS6WCFJmZOp1EqVFhyrff9m96Q+LbvMX39CPhKfUZkLJQW+rMUmSq5Dq1TquSKFVh
# data Kbc94n/7hebq+8MT69RqhWKltqw4S6HIyFRmZsghsVrZI7F/30P+F+vDU87KgZSrtIvmk2x1crVS
# data nSFRZmRiytOPNx1fL/HVPtpUW9dcvy888fyKXKNeZXQZs0gSrU4lJy2lVGNL+TYf9G2ubTx1wHdo
# data s6RpX7V/w8tNtdubnny05ble1c+xQjmU2sUVWQq1Qq3K0Ml1UAWdBjXV7PK986bv4UckvofXN9Zt
# data 9L2+PlxBmWquVq8zTtNmqbQZikw5dF2GAsqiJhqUP0eDd3HFjKoVxllzs1Ry6HKVJkOnUHQ3o2/7
# data YahKy95NEhhATbseDU++MMOg0M8wqrxQALVSpYb2VGVKVOqMruSQu2/9IYmvptq3Zbvv+Q1Nzz4f
# data rqSi7K7VmmnG6RlZSo1cpdaptCq5VqIg/dFTScvew41vvRWefFXBWkuVwrhiFQxdnVahhIaUk/4M
# data SX7wJV/Nfol/9+mmJw9BAVoeeCxciSInd2aVx2iam6VWK6FT1AqVDnpVofwlSjS5illVWqNrNZQk
# data U8cNDTKyFCrsju2Hm/bD0Hhe0vTUy+Fp52bm3a2xGNcqs2A4atRQ/AwFpNVquwrw42mtc6eXalRG
# data fSWk1WUqlDqFRg0DSasLz9d/+O2W53eHJ59hg1m4VpuXm5WRIVfIVTpFpkSpVIVn3HfieTOnzYCG
# data M5ZmwUzSwGjOlCshU6W6O+83j0r8O58mff/K1l5NVqYoq8ozTlsJ7Q6tBVXX6LRgPdTduf+z5Lku
# data SO40TnPxyVVaDSQNJofcX9nt3/y474V6ie9Ute+Fh5o2b2h864FeTV8J9Z+n1a3MUmVoYEprtTCQ
# data ofkUv0SJo3LFiqqVxnmWLJUC7JFWroXWCCpRhChpqtneWPdwy553mus396qOR3tX1SyjG0oiVyoz
# data NRqVQq2UqIJWGGwSaYnTj7WcPCjxP3QErJvv4IuNdQ827avpZeNyV3qqKoyLF0PLKDQqjUaZoYGG
# data lQeNy6kDTRsP+J4/KWl+Y33Tky+GJ59ZMH2Npso4784sVSY3HeTqzNCS/ETyeUaTs8pmrLRCk2Zq
# data 1ZmqTEgpUXFzmjTpqQP+Z19o2n1Y4rt/i3/PpqYnTvq2bQ9X4rwTzKNDuxhsk1KuJqNZJVHolF0l
# data aN7yjm/XFon/5UO+k8d7zQmS2Kw1eMBM67TKDBWZTYrMYOLnfa9sk0Dj+fc9HZ6y1Agp1doydxYs
# data K1qtUq6CflTqMOU726AXwMhLml57tLGuuumVQ+Hpq+aDBbForeYshUauUGlhIoMCVbeC5ocO+bdv
# data kvhrjsJ6CrX37zvl3783XE35YlAzS6uaAWoUmWCPwIzAeMLqNz15f/MzW317n208ua1l19MSfq1q
# data 2Xi68dQe377DvVYa0hoZ2tXGLFigM9SZGlUmMRDYHE37H/G9+qR/715J0xO1vgd2kx558oU+ptti
# data F6hZrC2YAaMCKqbVgK3XKcKVkIrt2dT49nONb7/Za5+xCuaaWesqy8rQ6KB1dQp1SKX2P9L88HNN
# data J16UQIf6YNXct6Wxrpe9v2sOqHBpp62AQmjA1oO167aTP0+F2wsqpmszdFmw5GpgZGkVQRXKEBVN
# data 6x/qY70xWBbm6WcZZxRkgZkgw1GjUpLGVIeXoO/k8wvX3lk13Th3BlmuFDoNFF9DKqAJ5n64se4p
# data /7ZjZLWDlgxPvsJkWKVXGFebYcVVKTRaJSk3WDxc7ZqeerKx/kGw2BIYnL6HN0IrNL59CPZQ4Xru
# data LCybBnbbpgN7BesNbB0UnN3W/UI9pfqVq8GA37mI2BkFGM8MpUoT1KPsqQcGemPd5j4ma97aleYq
# data g9FSQJToVCqyeCu6t2Q/T8nCOZXTNEajyQINq5BrMuRkKxpUElqSpk31jXWPNG3qtRnSutXFVWuM
# data 1gzYyMphdGTC1AUNKuXP1jBjboWiqtyYN52sAkqFDqy4GjbDKk14RWAVaK7f1bTxmO/QyV7FmAEz
# data v1Jr9sK2UEPMp45sRdS/SEf5PMXcqkrjKgtZGNUw9aF3iZLubmm6/4XmbQ+TyQprUdPRDeEaFuXB
# data HJmvvXMhmAytAhYPaFQYZ92lQAUtvffXc/WQVKmdNScrA+ZHhkpD5oc6OLKeXd+yf3fz1pOSpo33
# data 92FjFlZlqhbdZcy1ZMFOGOy+LjNTLQ+eJ5Q/mfxOb6VWM9O40kBGgZKsXUqy7mmCVurZHU11+yW+
# data N9/0PfpceFoz7J2q5hoVs0ijQQfCDkzV1f8/kXZFKaQ1Ggvm8WnBtsIcCBk7R59urANTVCvxPfCw
# data b+fRpmfvb37waHNtLz0ZK1fmVU0zFnDrNmzHNCqdGjbDwUPBz9azyKqwVc0zznCT8oCNhn1hpjqo
# data hytP8ztkCG3z3d9rtZg5PbeiapGx2MVthjPhgARdCHM62Iav1/hgA9R4+gCsNL4dL7Vs7tULq0oX
# data OvR3GudXEBupBTun4XLP1PbQ0LL/saZdvdZPdXnVWr3NmJsDeweYg5lw0NN1GcifSJubAUaoUJtr
# data ytIqdTqtPBM2LV0bOf/Gp31P7mh+437fjkMweo5BBWCdgnOZb9tJX00tbOp8DxzpVZMKj1ezwOg0
# data w3jSKsG6wWoFOhVYGv8jDzXtrpW0bH4YCtWy+RH/Iy/7t9f2Wm/ugmKVayvuysrQZmgyMpQwqtTa
# data bg1oZve91VRX11TzKPp7n5QKCowKzWrjChcsfbDd1SnxrK3socr36hbf86/2Squ6O1PjMi4kyyZs
# data ynRa2OxDs2aoeqRtfugonPaajr3U67Rt8zo0dxvvgrlBjqpy6FStBnZ0wXbYfZrsTnefljS/dqip
# data +pHGkzWwkQAL1WsL4VUUVM00uorJuFTC6kuO0LAvRetANnOvbmk6cAqHF+mmt6tBW7ieSpXXaK00
# data lpvJMVwBh0YNnBtD+qVLDxg4sNW+HdV9mOtVsxbcrSk2LgZznUnWCdjrZkJ7ZgS75vSTzYerYaYd
# data gZ2i79Gapv2HGut6L17FipVVLuMsG5mx0C5y6I8MiUIrx1H3s5S4Mz1r4AjnWQPDDA6NsJvIyFAH
# data lSiksNVtevyIpGnXa3B2gJ99jI2F02GMzdV6yrIUKiXsKlQZ5CCEK2jzQ482b3mr5fnDuWVWR8la
# data SdOTb8Dxw/fsxub6Xo0yd4UnD47jemJB4QCihe07WYxV2l+uqnKhQ6EpNWqhVspMtVYNpzs1jDlV
# data Bt80RNWDr5Ja+bb1qk/xLKhPldYwB9YfFdgBlYo82pAHK/TwluZ9z0p8Dz/o33DSV7+xlym3ae7W
# data zzG6FpLhASuQSqOVK7ufLTXvfMa3/lDL3vsl/reebd7yesvLu5rffLrlqYd6NYZOsUZfZfTAsQ76
# data BdYDuS6DDFftL9RTUgVL4t3au4uhNhk6WE4VxIrIcctJ1Ow9zRnVui3+3e/47n+FPLF5a2dj3Uv+
# data Q/v9z/d68FJgBX13EYtC1kfYwilg3Cozukv1y9RZiqGx9bAdz4J1CwqXoew+wjc/sbfx5EPNtc9L
# data mk7t9G3fFZ5Wabvr7qoZxunFcExTgz0iu8nMoFH66eSLCwvNeoNxpZf0FBwJ1FpY87ptWvOrdT6y
# data mz/4Yss7u333v9yy8TCo871a3/R4r1VnjmKlosprvEtBZiJUSKEDfd0PE36JqpLVK1dV5RhzV3Lb
# data WjUZuWSXrgmOXFBV/yRYGGjht3gDBfaqeeNW//5qMHpgc3w1L/ex+XdlLrxTbzUumknWxQyNPAPO
# data DqAvU9Ndwv+J2jVO7gns9Lthz5QBBzyyZUClUNbjJ/2PbGmqu59bY7a8BFuGXvNUyZ01S3Rkxwk9
# data kCHPDNm1Np840bTviO/oUUnT/Vt9jx+Co7NvV6/zqrrwLitsvArIY7gMjVKXCVZUBxuOzF+ixJbr
# data maZZbMzIJUoylTCWtDpl8FGgUtpSvbH5ze3Nrz7jq3mM1AYOAk1Hnmna8HrjqYPhqgo10CZqrakM
# data Dkqw0GQquIeCOEN6KGo68WZLXa+txBozdLxK68zM0sHhXQ0LJTnWoD1u2bCjse60b9teskzxy13z
# data a72MunkhqFioXZwHR3juyZaOzFI52qCWx55ueXxz0xt7Jc2vvki6pmZzy56+HhOb9LAdcxhnmbjt
# data mE6lyMxQq7sPBD9bT3He4qpFGcbpeVlKsmKCYc8gG3MVHpBadtX79r7T/Mxh8liHVGvflqbXn4Gf
# data /n1Pk6cUNUfBzve1oq+dadIYjIpC7jyuVqlgq9n1EFrxP1Zb4sibCxuvggWwdsCeiVgj8lAz+Gyb
# data qH11v6S5er2/pg5++p7vtUUwkqm7SLs2MytTnqkmDzZhJCm6S/UTyecSm5inVc/P0im4fXzI9rll
# data d43v0OPN9feTJ+t9nEVNFepyxUxtaQZMKJ0StsAK8nIi+PDtp1KbS4tVVbnGijw4RYIthgWYezEi
# data 7535odONJ++HLUHzC73W3tVzuBUnZz53ApQrM8njI3V3CZre3N70zPPklQ4sXb7aXnbZfXeZFYyp
# data bi15+kYe9/BH2YxgA+59A1ZefPrk31vXWP9M8+aXfG/2emAxx8M9XS64O0sBswAsXqaW7NOCal48
# data 0njy6aJct7m42OYlU9F3tB5GSa8zcaVpbpXaWDWfrBIasi/KJIeCoOH8uWqqSp0zYVuQOQuMghZm
# data NNgDnbrbVJLle+M+/zuPSHzvVDe+9ZDv0ZeaN5727X3Kt/1YL/tA7MsarWsWeXkDB30YI9ruM1K3
# data JvKq4MVTLTt6bVEy5oOCEq0KDgVg53RwtoA+VirD0/tP9eoadSmk9JCjOez0lGoVnNFgZAdN29ub
# data Wt7ZRN5fteztdbJbYZm1pirPuGBVFtSdPBpRKcmsCJ7qMW3Lnp2+1+t6zQeDS6cxGadnwoSElStD
# data rYU9NyyJuBWiH7P9LxWLs2KtzZFaZrW7rO5/UR5kWdT2eu+PVMrh8K4Oe/8vVyvl9P3/v0PuMxaY
# data WLb7ixIhk8J9XxKhYhg10E7uiZgINSNjpHBvFBPPfXuk28kwQSfG72SC39eQb3XUIS6b5V3wvjDk
# data +7XgN2zD8R7bx/ct53byLgK/fiH3k9uIYznXOJBhrg7k8yX3yRc9V28Sx3IuqDQy9Nsttue3dskh
# data 94gz7Ox28J9zwXtzfV5LX20Zid/LzYP7oeU7D2UjThTyfVsstsO0WQuZ/OS/l318Zbzh2IjE/dPt
# data T9xXx9z9cbrdVpxut6TabY6KylSzu7ysNM3jTFOFfk/0c74DOp8U7FdpyFd4JBzHfUcWFPJN6wy2
# data Z1gTEk4k39OGhMmEeTQs/dCw9MPC7t8KC5eHxfeG3T8aFk4NCz8ZFt4Qpm9y2P3pYWFjWPzQbxrJ
# data t77fh8X/dViYDQvfDAu/HxY+HxY+EhauDwvPCytfYlj4sbD+uC0s/R/CwqVhYXeYvqrw8oTd7x8W
# data jgmLLw67HxsWLgxr34th6S1h8V8NC68Pi68PH09h4Y6w8KCw8FNh5akLr09Y+Jmw8hwKuy8Mux8f
# data FlaGl0fQs/9eDrsfHz4ewsInw8LJYWHG43WXuNYybqvZYrG5GY/b7LAwpU6X1UFuOUrKXUyJ3emx
# data kpteW7mVKSqyV8J66GUqHGB4VjKuCm9JmdlNNNjtzhLGXOx0eyGtxcZp8DrtdmaF1euyWfggaIeg
# data hwTskEm5tdxjJfHd5ItuUhqPi7tKcgYtzgovU0ry4H56uDtQ3lKuUEw5nycpLilgUVGJd63LWlRc
# data RK5CNlbHaqLE6nbztTF7rERv6Rq3zWtlSkmtGbPXaSM/7FzuZW7IyG1zeEuZVR5Sk6BOiOBcY3Vz
# data muFapbmo1OYw221VVi4xnxp0Q/vYikuKyJbBW1RuJq3gQIWQH2k/7iP5IrvFtrocWiMYtnWFV5Q7
# data HZi+qOu2RWmv6gpU2MIS25UWhmRL7L+G+FaUQBFISEE+2y9SpWUw0wry9blFyjQ1U5S/YGYRNIp1
# data hc3jtboXzMy1Ox3WBeZiu5W/1+edrrWB/GORof+EfVzr/seGxBL+ZEphr3QC/AqXZf7M8naFzIeF
# data Y9f2IyvVVyzTtfL/N9ttd2Jttv6kzK14n6y1xAamICch5Ug1UoecgsxGGpB5yALkHOQCZCFyKXI5
# data 0oIsQ9qRLqQXWYlch6xGbkLWILcityF3Inch9yEPIA8iDyOPIGuRx5F1yFPIM8j3kB8gP0SeRX6C
# data PIc8j7yAbEQ2Iy8hryI7kTeQTDtPEVKMjEbGIGORcch4pBqpQ05BZiOXIpcjLchNyBrkVuQRZC3y
# data OLIO+QnyHPI88gKyEdmMvIRsQ15FdiJvIJnL2A5IMTIGGYuMQ8YjZchkZApyElKOVCN1yCnIbKQB
# data mYcsQM5BLkAWIpcilyMtyDKkC+lFViLXIauRm5A1yK3IbcidyF3IfcgDyIPIw8gjyFrkcWQd8hTy
# data DPI95AfID5FnkZ8gzyHPIy8gG5HNyEvINuRV5A0kcwX7GSlGRiNjkLHIOGQ8UoZMRqYgJyHlSDVS
# data h5yCzEYakHnIAuQc5AJkIXIpcjnSgixD2pEupBdZiVyHrEZuQtYgtyK3IXcidyH3IQ8gDyIPI48g
# data jyPrkKeQZ5DvIT9Afog8i/wEeQ55HnkB2YhsRl5CtiGvIjuRN4L9fRX7GxmNjEHGIuOQ8UgZMhmZ
# data gpyElCPVSB1yCjIbaUDmIQuQC5CFyKXI5UgLsgxpR7qQXmQlch1yE7IGuRW5DbkTuQu5D3kAeRB5
# data BFmLPI6sQ55CnkG+h/wA+SHyLPIT5DnkeeQFZCOyGXkJ2Ya8iuxE3kCKvsP+RUYjY5CxyDhkPFKG
# data TEamICch5Ug1cgoyG2lA5iELkHOQC5CFyKXI5UgLsgxpR7qQXuQ6ZDVyE7IGuRW5DbkTuQu5D3kA
# data eRB5GHkEWYs8jjyFPIN8D/kB8kPkWeQnyHPI88gLyEZkM/IS8iqyE3kDyXyP/YsUI6ORMchYZBwy
# data HpmMTEFOQsqRaqQOOQWZjTQgC5BzkAuQhcilyOVIC9KOdCG9yErkOmQ1chOyBrkNuRO5C7kPeQB5
# data EHkYeQR5HFmHPIU8g3wP+QHyQ+RZ5CfIc8gLyEZkM/ISsg15FdmJvIFkOrA/kWJkNDIWGYeMR8qQ
# data ycgU5CSkHKlG6pBTkNnIPGQBcg5yAbIQuRS5HGlBliHtSBfSi6xErkNWIzchtyK3IXcidyH3IQ8g
# data DyIPI48ga5HHkXXIU8gzyPeQHyDPIj9BnkOeR15ANiKbkZeQbciryE7kjWC/dmK/IqORMchYZBwy
# data HilDJiNTkJOQcqQOOQWZjTQg85AFyDnIBchC5FLkcqQFWYa0I11IL7ISuQ5ZjdyErEFuRe5E7kLu
# data Qx5AHkQeRh5B1iKPI+uQp5BnkO8hP0B+iDyL/AR5DnkeeQHZiGxGXkK2Ia8iO5E3kMwP2N9IMTIa
# data GYOMRcYh45EyZDIyBTkJKUeqkVOQ2UgDMg9ZgJyDXIAsRC5FLkdakGVIF9KLrERWIzcha5BbkTuR
# data u5D7kAeQB5GHkbXI48g65CnkGeR7yA+RZ5GfIM8hzyMvIBuRzchLyKvITuQNJHMN+xEpRkYjY5Fx
# data yHikDJmMTEFOQsqRauQUZDbSgMxDFiDnIBcgC5HLkRZkGdKOdCG9yErkOmQ1sga5FbkNuRO5C7kP
# data eRB5GHkEWYs8jqxDnkKeQb6H/AD5IfIs8hzyPPICshHZjLyEvIrsRN5AMtexH5FiZDQyBhmLjEfK
# data kMnIFOQkpBypRuqQU5AGZB6yADkHuQBZiFyKXI4sQ9qRLqQXWYlch6xGbkLWILchdyJ3IfchDyAP
# data Ig8jjyCPI+uQp5BnkO/9H8beBK6pY4sfn5uFJCyC4oKIGohaBMSwaLHaGkK4BbHFtaVVnyCgWK2i
# data qMU9iFaqVtG4AHFBUYsrRG1LRMW2trW+2iZKX10f9D3IypIomCtbfmduxpa+3+/z+f/f6+R7zrlz
# data Z86cOXPmzM0NErxN8GeCOoK1BB8QfEKwnmADQRPBJoI2gm0EGYJdBFEXmVeCQoKeBH0I9ifoRzCA
# data oJjgCILBBMMISglGE4whOImgjKCCYALBqQSnEZxFMIVgKsEMglkElxLMJriKYC7BDQSVBLcSLCC4
# data i2Ahwf0EiwgeJlhK8CTBcoLnCVYSvEKwiuA1gjcJ3iJ4m+DPBHUEawk+IPiEYD1BE8EmgjaCbQQZ
# data gl0EUTeZb4JCgp4EfQj2J+hHMICgmOAIgsEEwwhKCcYQnERQRlBBMIHgVILTCM4imEJwLsFUghkE
# data swguJZhNcBXBDQSVBLcSLCC4i2Ahwf0EiwgeJlhK8CTBcoLnCVYSvEKwiuA1gjcJ3ib4M0EdwVqC
# data Dwg+IVhPsIGgiWATQcZJ5hFxXPWBH8CH+hjdoD7G/lAf43D896kAQ8AvMEaBP2DEX54DDuRCOxh5
# data 4A8Y8d/MwSgAf8AoBH/AKAJ/wOgO/oDRA/wBoyf4A0Yv8AeMfcAfMHqDP2D0gfWPsS/4BcZ+4BcY
# data fcEvMA4Av8A4EPwCIwxoKkY/8AuMg8EvMPqDX2AcAn6BMQD8AuNQ8AuMw8AvMMJ4l2IUg19gDAS/
# data wBgEcQCjBPwD4wjwD4wjwT8wjgL/wPga+AfGYPAPjKPBPzCGgn9gDHP97ZmB4eAfGMeCf2CUgn9g
# data jAD/wBgJ/oExGvwD4zjwD4zjwT8wvg7+gTEG4gDGCeAnGN8AP8E4CfwE45vgJxjfAj/BOBn8BKMM
# data 5ks2xlzLRVah8rqJVz+mkVd/rLFP/Z56oe1GY9cjCqEf9vxn6J1d/+nquNb4im7rRTf1oht60U96
# data 0bW96J970bd60dd60Vd60ed70Sd70Yd70ft70bt60Vt70Rt60at60Ut70Rm96Lm96Fm96Km9aEUv
# data elIvOroXHdaLHtGLDuhF9+9Fe/aieb3orpe97N+LbupFN/Sin/Sia3vRP/eib/Wir/Wir/Siz/ei
# data T/aiD/ei9/eid/Wit/aiN/SiV/Wil/aiM3rRc3vRs3rRU3vRCkzjd37MtmQqODppTDNn54V2ybxt
# data lesVbrQX7aZyfzI2ya3kfop7VniiX9ZahdOR3cqRjK6fmhWaKKYxf7AlpZoT3qbzar8xK7kNxfpE
# data i1PLs5yOUa38YdQjSuJbzwsKpJ2O0hY3OhjwWisn/PlTSW5iqFCfnqsIbdaX5UZN9KuhJFzVe/91
# data hjaClGur59ZPbDP6kj4yWriFKBjZluX7EMmHLShYZvs2nxP+te5CFvXmAIbyxhJVvrvY6RjfiiS/
# data G1HNWw8o1Ib30hSEaChN7yN0BHA2E5KdbNnBFRa72ylRDM1TOR2RbIvD8t+Nlz0Pzecdo4IE6rEK
# data /9RcGMtbrQJ1Suod+m0a6rtX0Zfinz6usiPvyW1rK5B4joXH9S/k650OuiW5bV2OspN7ZYjdOU5G
# data K+zOqEHQdlULN1j2LCS/jsnI4MXIFJsUEWAJphmPSZKPDoLt3qtjpo7wGR9Hxz4TUusUUrj+Qwv+
# data LGkJPEvRUppnq3LWMWE8L7tOyAsst4dxchU820WQBYzwavdayC9apzj9IsP99Iul3NPtbov7FuzL
# data HawsyUaSOwyS/gTF6VjVsuosl+YGDi6/y/BKefvQPn4Jx1bYeZdBhS+mtJ17xCCfdQpeEbLVdj8E
# data mVd7R2odc6sM2Y52a2G8P9ckWxIRJR5tMa91OgJaptBtZwSg463mKTTUXTyBTqCRLdPZoYgB6fnm
# data crsnhSUiJ2Xb3a2kKdvObqFtNhfZZgt4KmQ7y+WrKFseyM6KKNvG7keMECXaKFGKFvylWQlt9Gkp
# data sMAW6QhuoYLuMEIxnnlBi4/71Zb69ceabyw5/axpJa842XbC82bCay1u66en8ou/NXMGfQvad7f8
# data uH5QS+EbH4feqqGi4mwUd4gVIa7tLMUFHWJtFDUzrW9ass2Hm9F+e8W3ZrfvnA5T87Hms+tjmwZ4
# data zO/Y+RyF8VTbWgRLjjV/sf6fzwUSgQo+44SqZMuQdJFKQn/aIpiDr19uEa7H9KUWzyXbWtx2Xm+5
# data vZP7CHwgSmFH3MeXUJi76hXv5J1+MZV767kg5Pvngtc+XOexr2TD41wv1ekXYdzTLzzdPPeVrOuz
# data 79GGIWu99/moBpXkbOyrQiE5a/uprJcOMh5KXxXcF9cfdBiQPkAVSnMeLbdtjrP6DekzUDVIjUI5
# data j6g349het04ZpPKwc7le9g2idYrHl4SBCWDRw834c1nzhHODab4KSXi0Pz2d4XlQkcKQfAviMvqn
# data Zo9A7FF54i0Wiu9VcvrZzytmy/qUzJZ5l/yaOlvmU/INg0pny/qWFFj4/NmyfiUzZbySeTKeep5M
# data AEUIRQTFHYqvepvFnT9P1l+9Ueb22jzZAJANhDIIil+LzxvzZH0k35ipGASffAkV5L4gU+ZZss3W
# data w/dI+2falAXcoG/M7hyvImH6UPE3Zi+OR8md9IEl35h9JIKSHRmtQXcyfEqmZApBMlDSDz79JP1L
# data diwcUHJnoR/cGbCSZ/9Q0Bf0VYqrUB+4Piwqr7n/jm/MgRJ3kBaKVUHfMPvF3nBllGQQfAZLRoPk
# data vNgXrlaKRfC5S/oNUy79xiyN+4a5DfQV8aggwd5vzOESsGWToPjnIF6h0yFv4qlHJ3LttzlFEJ+4
# data 7ZU5fRnKQ87wvFXyl3oUtF+Onkfm8dQfRJ9+MdctjhkxjbLxu/iwIjhdfFgH2DujspPb+ufkKL2T
# data +LbZ/Hgbh786G43S0F90cqUyIUeKKKdjQROfHl7vehNnmcz1ByH3yMhfGZOh3O3+586ePfvjewiN
# data mo5QHmDwEoT2Afr9TqHuWQgdmImQyM7h8q2fulfLlc+alZTtZucDiA/ItpfDtS2D1bGX6x73gOH5
# data xDOjxMgm51C2656UTU7JLZ6cOwxP/ABWIrKFIY843niO7b4nxxbGkVk8kW8crFF0h/GUiuxckdDu
# data KdTG337sZhcJ3OxCDxwTOE08Wj7su6H8omkMbwiHoYbzC1Vyhx4FzmYCxVSERs5lqLGM3sue6+53
# data LtmGcHRmPArvB/lnOx0N1jl0EC2gqcA7ruiUddeM3P3KObbwlxC7Kv0vetj5EC101qHnttAf0hPo
# data IVkyhjfR6Vhp9bDzqDomeKT/uWm0O0MVrlMgVRzEpvmdvCKn4z0r3ptmWcXwOc2KNX3XOg0+p1jr
# data GCbarYQKlNG1KZFZEtgN1lgDs/AuE9bELfKC3ZJfeb2Js/O6ybbHvRjf6Wmdpn03frPDfJ53bKwC
# data 7x8p1nzak/53g4i93mVBwZvbHp3HdX5n66zP4qt+bahj9kcn2zjuTxlP2H/5qjqmIHou/YBerxAC
# data rYxerxABbgB0B8wFFKi0cFd2xibFE8ClgA8aBjPUECoyjuENv2U4Ho/nFWZRWlFDjeeMhzmVwvxJ
# data xxrFNjE3duLgUI+HpXYpVxQqABzDpUK5D+cHU7pNwRzYzfZZZzaMFNcxfrDf7rKG5m5Q8Ky+vg9y
# data nY5PgePavLkBivpci9FJ9uRCS66WH77Z0XruNzNP8puZQ/3NOsk821NtO6m7zoJ3dJntgpIT7qur
# data yFp1IblN6TOahhkX3mV0eZTtj04eLdSsOvqWFs/Jpxan42G1IXmzwmz0al+1DnbM2T7jktsKZsTS
# data 4HPKO2bkhmcwEmYN2ao7YCcRH5T7PTw+d/3oAXrYdy9TkeAvC/Ee0qmAnacjaihP9chM7dsbz38I
# data vqP0YzjijSEBetYDLL8xpmUIxnLsnFf7b7P8osXQ6r0uFDy57eC5YFi10zqCNVHgi6PpGOB+6kSj
# data 5PUocFJQRCr2JptFFhRBY00WdKPg33SYWsHqNCX+l3vQk88bo+/oqcgPYF937WrPzEXa0XAHZavr
# data xrU/7ADd+u2Qf30P78mfzQ0bfQnq47onjVQgrjG5x2LEWm3v8tG4dKbG89qVGaD5W0fl9seVhiPE
# data 1rfM2NIasPTktsBz3PAInSkLW5RHX8wCm2SG0Fwxzkf+xfrlqHOhi7lt2XGX21Hy5rbh56wfodDN
# data jiHn4LoZhbk9DV1aJOc+/c7/sNz5wufctkQp28dZM5/G1hGcQ6Mq6Y+TM+unvLjJ+8WINYuxSPyk
# data Gl+GCqNi3EP66rxCvHVY8xCw5yzdaqLlUnMMzDQ13umwmP9thCjweYNxbCAXspYRoJddNzaQAnqY
# data hYJ+LDrwE49H9EMaoqx3kWZscF9dtd3d+986ZFNBq48eJ1tEgz3slEeixX+tzOLun2ipX2syVtuF
# data 3j/r357ibxVQi2GP3CvPgc/v7sEh2pFllicVya8/9bHncpMt9SvldsSZGb/SKuJcvo9zW5/oEDq5
# data 7WAaHhENFt2rx/7mZ0HhP9cgCQW7wbGrcWQsnmZsySVnscWzznLDh7MW/9nsRv8Gviqj8Whd9jp3
# data to55UohglT0phZzZ/FIhoDsUuOVnYA+MIeD5RVeT2/54r96I7B48QVAijXXwBKtY9KDZnBm0h93H
# data I7nt5gq0P45OwZlYhtNRbg6iP4CZxfYEH9Q/ZepffzWvvwDnE3NMfudpp/9R+Y+PUqC9DtN3Rmef
# data 8yXO8YM+Q/aZmQNnuF6+HzcNoVYoz6EYoIAfok8AmXfhrJyBkC/sM23ADwQ+D/BEMkKZc+D8/DZC
# data b4AsApAHiGcMSh/OtY9o3hXqCsSVUn5ZiQJkXOEVXsKHDM7zGJPTcdJ8658U4kHf/aXHGvuLjzVy
# data pXvqOWKVEaEZ/x3mHEt90uW0nIc6+O/TuiUIkgRTchXrFesU+XKujp90P4Wr8Xs7+21Uc+JnCpVC
# data 2QF1bfhZW4IoKVchmrJeMcR/neKhN2UtoxJ9/n5PLtRfBWUu3IPftRd+6Z7kPgW3PiR3iVYENSUa
# data YdJ6hR/M6DDQtsbplkQFrVf4Zwuvy+G+MLivCfoKBzoIyi04h/hM6Zt004wkKMgnySfxppnj65PE
# data TePaH8Zx27dyuc9acuLSyuxTZpa1e/mWvZgnyU8TJX2XhiTchUhy0+wvwXotH6jM0V7qn4jcdjz6
# data XT5i0DXp8jPv9umshLNbbACNRu2Wuz1u8EdB/rPd1AGpEG/z3OxUHx/GTbki3s3O8fxXDRq5kF5D
# data 8+w83u0aH6bPtF3x5TXotWQLf2RVzfZ58RZhfBXsEmPjVsQnWw4kfP+cP64feCuP4e2aPY/HcOfe
# data qfnx+bYBb46cPW8X1BTYJgt4DGfu+Zo3R/4G16m5140+X4oSFVlbsk7IRfe4Weq5oomPLw0K5T6I
# data 7eA+fyxAv/lcpyK3pLYYm5ybnVSMOMiHoSZztdlvl9lFFDWaeugV2q7nZD83xnzJA48MMFG0XvPO
# data sPR5XNtNjjKEp/O1Kb25eipIVD+athtbQz0f1EG5GRpdQwVxguIC5viXyKmHSJI+O+Y6L+iFkRvU
# data ZsRn2wvtfTd6ng+iqULKLkNJubyIvgxv7hBenIWfDhFkbmhcXxhJgRx4CeRsE5v1QbSPeAZkKJRU
# data EaxafCArz8KlfJfkWXJiZ36Ub1mdnm+huPmWFXFQJPfTzXoJjYJmslm0LOQh1EbUd4xn33Y9dYx3
# data cRzMjvev3t8/ZQKUh0zeaBsUXslTM/97joqin5pF9cmWyA8pa+QH3uHJT15P/sEu5i4CiyUpjtPJ
# data lpxF3EM74LOW8YmYqNhl4QiWyyYq8ix9BHEKOKMpt1uQO/cYNT7ZsmkCL/ptxW66iuYc0ylk4VWK
# data ZEvXh5zC/dAK8/52C/P6dotQUE776XnnYU+IpNS3zJxT/sMDom6Z3QpvmXkrYMTDZ8EoVHI8gr6p
# data LyC+9N2IM5sEejZkU/70GaNPkpttuOBHu1gw1cL38LBwPNI7BI5kVtdP0ndYPvkINF3BVXla+Nyr
# data iiQLlztTsduCQFtv2WlYC4Pjf16748j2dZxlzJdedL4fFakM1Jn91+QzYp/pco5tMmSbkykenVIz
# data Rf4CfWuXcWnL+2sEocmWHwUPamRvoECOXQzyGI5YMflqj+ON1qg+W5k5qVuZFGmUpzGTB5ptZT6Q
# data RrmjUVuZD6UyiWShZNllue+ToOGjaT7cC6Oc/M/soe6fZw/1HNLnnWwKZrxA/hx2/usmRhZs0A4W
# data 0zLYh/7T8x/wHiaOB2tGLAIdpQX0AFrtJ7P+J/sWcOJlN+0yQYLiqtztUY9D3iJZFqqQLIQ28mWj
# data 3qB7HDEtk8NHLXzx1BWvq3sq5B6PWoYIYe+RhSfQ5TWyUZFQa1SL7HWLEY3qBK/n057Y/sNFWiEd
# data cz0YrtY3o+B2HSV2wFUvmvc/V+/9eXWM2ZHMo2OSJiSjkXVMg3K9oo6pL9yMP0sZ+HxS+RLy3Q7F
# data +KROiJSUalTuKO04OpjmVuLZPc3mgJwHVDQ10m4Uh1N6KrrZiMZIdaiYGySGnmpbULBRRxHuF+Dq
# data ddygCTTmfgDuIXCxLHcTuHvAJbJcFXD/BG46y10C7hZwH7DcWeCu6+rC+zxAIylJgOIKrNcI9srR
# data lhgNd/y4XDSmXW83ur+7ScEYqZFcSRP4z9tJCNXBnpIGp54piQjNAWxMQegdwOzJrmdZfPp4JQpO
# data 0Y1NFAatVfQ41kBP0/V8u5A3NhC33wV2S9Rtlb+t4w3ZHKZ40DrUxFpTB2cIgZXnTtODIDJ5d+S/
# data nMgMFvcTcGrHTKRCpQ96HBebuVnvx89kRkuFDDXRqufZlVzqzSUKFMRllGED4C611jd5KL1Z8T7D
# data 2ymDVq82b5XzH4r9Y2kpaNLTVKChxgnHtOpF9WX2QM68EP6DoFCu7rVQSjc39N96JA5kZ4QSd8BY
# data l8B4xn9F4THFutE+cIYYAJ6021mkqYWVX2XnePd5gl6rivd64jElFLITZZqbtUC8Dvopb5ZkUVES
# data dh8YTbtZt4thZppQ8Asd9brBKAJbcWlpzLeXRCHeD8vsaRx+COdBmf19hGNxLOFeBy7Z5pRmv41t
# data 6k0PpLdV4mcynt06M+W7U869j8R8l7ZZP80NGg2nuJFUVH7qAzN1fHq87R6cPcRJAbcZoXTa3KBg
# data vn6Qpo8GSdbPpsT/Nc6FjPR35cz4p/d24Roy3dzV+HmecudQrmpm/L0HPvM4+5yOC05OCVXIsVKi
# data YoYL2cEpJ48uZnhAlTrzgcJnPbWTUsdZeJ5TLR6ecy3I80rtCI7Cwo3mqnlxuG+FxaP/yfaUJDFd
# data 3a5cvuSeZwSnZEf8wHto7GodCs/RWQOOyrMfBnqk2YZTa2e/qbj1fFtfnm0yL822mcqwbeYtzj6f
# data nVJ/f+7c0EZ9MSOQrg79A1AIPf/DWWlH7o8eFzMi4N53codRqvvAuQM3DTiO6mfgPIBLdHLUUNfz
# data 1mOqxAdOyu5SmYXrg0/Mpe1zZZWg19f3QFefRZf/cVlm2SlG7Upp6NCj8hEP8zzTbN6sXjef8yOw
# data Touzb4KGkP8jzKXaNqMz2aZsQf0nmmWazWH8B0tgPMKHG2YPpd8wXmlHy73vnQMJ9SCUbjceF7lG
# data NpltEY9uabYFaiknO9vWV1xpLxhuvfetsdS+jPv4kluo24PpQUGwD/naKG+/GrEYjX2iWxJwWf7w
# data Xu7sX/G+Ghs7mkd70xzwWuxnToezEzxj5jn5i3tuWc/mBoXw9CgIrsT2pZ8a1odE67F3OB1NnflZ
# data R+RuD5/N3RgCu3lUWSol/reReh1BbOkL/nW7B5+ZcMz8vbMMav4KNd8I+RlqTqDL4P5vnSj4e/b6
# data j+z1GrgeFsJhW3pi3Bjytb7WOCdETHr7ku2NA3XmhdwG75/ARuNSaKOMbeMU28aRXm00G+eFPAF9
# data vkj9Iuu6vPLhQEYAay3M+5xOaKvjzgv9QtfjuGblZkUxflI1z/LbMWyLtyE607srnY6N2AaHkuPx
# data 6uiDV8d2iCpKiPpufuA9QaFD9JzzYvaJ+CwYZ5PuCPgoCjXp3IOoM3AqklCqHsdUK6X+3gzZd+gT
# data nV9uZYfSJhM9MI4J5dWsD8hP1THCUn38rw97HOusfoy7lMqKYHyl/vwffhuccCJrb/yAh3DClILs
# data ZkAbWi7Sx4e6PwgJdX8YCtmYmM3EeL9RkSdSTcbM0A7d70M458aO9aODa8a+FkHjfeuJRQC760cK
# data 2GkZaUCPY791epOPB8Q+K9aJgjzcC1J6HBPwmC+0b5uXB+Om8LhzquVcdu7Xhwh0CGKtF1ylsBWS
# data DQbXfDR35Gcdk4vY2Xdj5+jPOnt8zgRfFFYct/sIca5MM1snIcmPkDcnmDmS0/ZJXI7q1yRqL342
# data giSTggbTnCIve6qIZmSTehzjrTJyMiqHM3ctO7dfd9Saqctz4u/eg3hZ6s9wxW+E/Ah98osTwJNg
# data h7YEa6oTE2i8R0RaCrUu3/Bz4s9ifK9EJa+4F5R1D3xDZnupxN7xjbGS3OEHd18kdD+Ln5ZSl9n9
# data qKfGs0QmtOBz9xMlbm1lR1mWOl727Dcl1mJ9yDrW05yOhazc7SGWbiT+V2M8bV/K5aqKk/Dzr/UK
# data niosCAVyi2gm+3CP41uLlN1pnY7obnyCTK3AtJyMtKYtpeKvsW5um15BRfGKZexob5pTNNsSZaxu
# data V83BmnxCXzGnVCe3bV6JAkeX/8Cgwh5HoYW1A6vbUKwb+O1gPewvC9jvLboi6QnDvdr3g/6XunBN
# data LrFVTdvgCpe1BOxIThipQHzd3G2FdVmoE8G6nKl3OqwvcctcdtRzIK9HbK1/dcuNLqs8Zq/z2Ovz
# data Qia3rarAlvCyn3R36TmNduk5idXz1ktX70Nhpu7P7a1pWS9N57GaXnz5SlOvv2l6j2i6HzSdB3br
# data uTgBJJdB681tFRdxjd8hY0Yj8Gn9cnvHTLndGVkcv8rK4XjdSzFzKPmwWLsz6pJdmYyfKETcR0Eu
# data z32P2RqGQjY7Pr+In8tAG59FaX4zV/nGxudYRdyaF3kX65hdpfz2N9Z8z5jC+dYtQaDtIk77G6s6
# data FBNpKT3Dtau3Kxf2OG6YBe3KRaflz/Tfm6s+Szf8Zr4ioUKgP88fHye3dcwt7fTs49lJ/QFxwQx9
# data U5XtHdPS7IjKAz0p6sv7VcYTExBKgRINRQJlMJQHMQjtgbIbys1pg1BcDJtDxeG1vRfW9YCXvdf1
# data nBA+O1t98XqN62pwrWnuS7ym+WyMdflwWj22poOpZe+dd28UGxM+IF5vZcqgfj82BnizMly7nnHN
# data TRxZcW+zVx4Z65hCJRpFVTCKSbAOYmgzjQ72ON4yv1rvlZ3TLmO8Se6XsPe/ETIc7o+lXStdbirQ
# data jmZrl3Xjz7Okrte93l7wC/GCvV1NMPOXdOwo812y7V3nwTPa9XsgL2sdB7nml7BLz6DalbPuMW3T
# data apk26RE5pUsZkn0dtRdMo9oLpk8zc6ZNN3PSi+TCmi/lfN1FeX6s8BHOqJqMtUwTusc0SW/6G4yU
# data uAGy+35TNygkWTmaBVneiTPlukuPL6XUpMjjnk3gUp2cKIkNxaWnxlwvzUrQQrQx8SFOK01Zsh7H
# data YRMlwSP8xXTzUgvo9vG7P8T+p5pC+AyNcrM01KT+DDXfS0uJBfU9jlQT3rcGSH3bUOozfcx1fL7x
# data hplO0AhzYzRCOnMYrqOk8feppVp8lqHGV8b31Q1g3ArxN4DPYO8LM2nncbMgBxbPZAKlJfJmnRHO
# data L1bjebkQrkpNcG8Y7qWf9EP+o1o44ZjOznPxc/j3ainxffZUhf0rRSO6LMyVQb+4loAupanoIgah
# data Vz1/LffV+ZGebbpuh631zP/03Mj2LKRfWZFHSzUoV6zxGj77z5MSnr0fnK9OSsJEH6iFn9Jdc8q0
# data buSJ3XonivGrocQ+1ylxl9E5EaETUQgNScQ7Ox9qiCOcjrEvefS06kHJdUyqEgp7upoLp6uXig5F
# data OE2Ni8r11eIzpG07B05GUrrbUd9aqHGDaI3pR62pGj54LKZrW6VAT2fpX1pRcJ2eGvEHzF3WWQp9
# data PR6hj6DvBVA+jsJrEZ9A65hKpTd+Oi5iFEL7bSHk1tPE9Gi4X9fiRldpgoHa2uqmwN/a4FZvtWRp
# data PpV73Ns25JMxwichdAQdA1JbC86/sW1FdkoktAuFWjvX+4EeSYJy+2k+CPgkVKQP1Xw4TDtXPDpA
# data Jxrtr0NBHbMMRkkIpZPBSg3MDYIZ6mur86bgqkPfn+7HUEPEozuAY3RPjB2zqGgP+oHRl35sfHKG
# data Pbe8LQDdlxYm2yifAvqlotvBaeXRpRo0CuLaOIhrcecgDlyXD7v3MQLbyYNr3qQXB3TDuVEKtux2
# data 7GhBI1w25dHuSaesbu6lg2fQVOAHsCcNyep2fNviptgS/+ghktxmUGrZbJPR9DWFutCrGDaIvl85
# data DDwNBU/ScXPvXxbivbin8jIKj34akJTcVrpiyJT1cDKW0Jzz6xRimjrQ7XBvFUPUvbky4VlsIO6B
# data N2zY4zpmaiEa+VIhsG4Lxs9vf2ZSNTLQ705LLM2hsabCVoqNR3iE1LiLEAu4Y4x6zMtbZ7JxBNVc
# data j0DoApRD41znVDZ/erbhnR7Hgp7/Z/YE13Du5HQkXMWRtsfxbs+rSPsqW1D/0eeiKxvysnJQVGq3
# data o7JFxp6jnQ7JS/yGwc48fOaN6IGIlx8Xr7Tl572W1QHxUWbblPd9IhUlhQi5FmamslmqDQ7it9eu
# data wPfyXwbW32Cf7nc7TjanVB9gyiPiqodBtjGBxrvbXfMwidOxpSNb8xQodh+ihI/vwp4XHKiZAq1k
# data r4M7M1pw38+7XdFWaYvPe5VNJeZh7Y8bvyB9rGz205ZC76YVNcYyIssCWSrIAlZ8aTxGZP9oRv+X
# data FpM7UPAd3V963Hosf+azYgd+uk/V1CS3rVtBdXJtJzopyRC/781fSa4YPyetjW/GOVqPEmtZ2l2W
# data VQQ5mkPZATMgsz1n8z3If1k5/2HHnzbfb/SCtYOfaLOZWTn4XmW3o635VWa2iMF2/5VtdTUee9lM
# data sPuPSsjMCgezmZnMdlP5MdheRmz/DM7ma/S4/jzorQRyo8F/y40SXn5Q79LmnV7X54VM1fFfNH00
# data jM2PXLnR8PIf8bsPjovNuLXxxPIRJDcaw+ZGE6DFAcwBpumtam0M1Mp0FmmmJMawFilvCtYmEPpE
# data U4yGnjIRVgNaMY3G87mBbdWDtOr9t93zBtk9nzFNsFNSZF/vcbR1uWrTpPZkV4ZgjGDzz27HqqZS
# data 8K6mYZ9BFtqzctje4eXDKrod77I9/asLj3YEHi3koGLQHq2cAPKvnFhvEUT1uzox0XZKk1Q7jNAK
# data sOdN3RCiO9goFWs/rPkr0PE92Nsntw2pIKtrj0vrQ8wZw8aQNv0sA6r5RoqQFcoqKMlQYqFEQ2kd
# data i1BzOEIGKA1QNMDnA4ZBCYHyPNy1rnm0F32mEn87iQJxZDY14bFkd9WSNe7KhtzYuR1d6Vrh71e5
# data 5ndeV9n/rPCTf4jOcVT3ktYruH+ee4QXhapux7UmGXliFu7EHlfIrvRJXa9WesGfKz0fVhu3GK90
# data uMtaWo3rBXdhvxY87AS/4OmDg0aDzN05sN4Pn0PZteUHa2svkwUr3I+sLAFZ4ZVTgll/WMWOjNv1
# data an0n/7m+32bX92njabLStliDteB7K/n2YEpM/2Q8TuRrQM5v17ExZw7zu/EwkX9kxStzN7uG7ndi
# data TTkP8bp0rYgeR43zG6PLYrc6/3d9XoGcUXrJdWbIcO9k88ZptN/Fu7BrdzvEf1pNBSfwozpMneh0
# data 2ezQPZfFVNAO/nYW22uEtZSNQvtX4Jpre/Dnjs5X54jN5BwRzfb8k3EZ0d/dKmWtvJrVzo21Mlfv
# data B+3cWvHYyPvTxjxJj6MOZu8+xC8esfJd1sp+gXMhjt5i4+hN63fs6upxxDlvsKeSuIrPjLNJX7UW
# data Mclua7vGG6cT6W32/Jmn5F3kFf5gphDrJ6w2m1/Mq8C23Nz2QYXLhkGsnMvacHLbvIo6hnccfxcP
# data 9hN1sPZLoP0qwH7KbocSTtquJ7/P2RNoz0VMU39a5MVFV/69uc0OJ6fpkHlgK26xFME8R7M2XOTE
# data n6Y/T41PL7psGMDa8EdjEFnFWZZs7Z+nHC7vsWuMlS/rjPtNAvQpFJdNtD3/Ym2iZU9qPDUKndx2
# data +eJoGr8/V/zygoEKbDTgcaVcZFfbnjljENofhtBZKIegxEN5E0ptKKxlKOOhvAflRghCJSGuNV1I
# data b6EvtHM3DqU5F73at679Jx1Jo9eiabT3ZRwHsqAYGhVT+6jXIXJZ/BnKhyr5ul252QOutEB+5U9H
# data 5FKRgxnK4xJIYTeK4ioeX6qf6waSP2bZoIYf7U+fkwsf7ypBkpmzP1cPTfWC3tj4FHnv0vG5QsXN
# data S6Pmnp4VOOv03AiFH8NN/elS2twVsl1H7bOoqD/Y77lc728WjLnwbNfGkL2wBvrfNfeV1DFh0WsV
# data gkIfer3iNRw1zHVMQP/KDuXzLWDlvkVzRAEgvQRST1Y6pNAllYD0tLknEcuGEtlwkB02x2g6EvsW
# data 4Rk6yL5bcFXZD2yObJeU7e/4QbyTWdBrGxVudP24U3aeMIXh1VRDBu+mp14PHscf26Z/yiQox9en
# data QM0Qy6fylof91KetSPQBzbWKULdjKbTZoNfaOd6ih/9JPGPn8vqpuUFrFX6Dux0lZqmmnzpJ4ctQ
# data k8Shev1UGoWt0/UrSR92b644ZLmuJzTngVf7LchT+xXL6HPQwxozChIyPLGOaPyW+Vd2RCPIiEbC
# data iKLNWDK6cI4oSBVUMlLtG+epugoa48wAv+f5rh6FymyX8i4n3TX7xni1F0i47Y70IVl4zPfyKtjn
# data NANUWK5NxFdAV8hNheY+hToNll4hUgpyK/y98bmX2Gr1Snzt4p93OB0xL7nD8JuwfVS416n6u8wI
# data 5V0mDEo0lBTl5j8C6E+NYL3KB/RBjEqcg+w1HiU76R0T3gV2Kz3VWN8HcJUSTXlxO2eAahvW/I0D
# data pN41U4FGxdJYI6cjndWnRLmHlTkdbQzm9yl7j3SP/i+uj+pT0tJBk1chCt6kyyd39oOWNuiVhPMA
# data brV+E+F4wC3TrydcN/SxSL+WcNUMl8Yt/UOP7Q47mdJDJVKtJFeNrD4T85aTXt8zYT4qbynh32X5
# data 0LzFhKdZXpK3kPBvmVx2Haj6d/0CIos24Xc0PqqYT/gwE1gNJAsq9DQKTdBPSEo3Yjsm6/FcCHTF
# data 9LikAapxSb6qu8y0wg+MkUmMgZKMNlKST4xY5/E6L/VJlkrSUxKYuVIPVSLbdpejB854tP5twr0A
# data brJeQThbq0s3L9V26A/PmAh6CCu9y8SUuuZuMDt3D+DqX1fsRhc1ovRnVl7FWu2o0nWHJ+uRUKMQ
# data 6hbC3RPAgwrfNyKJSEVJPCCL+BH0/t4o+2QIKpxPodJqL5T634Fo3miEsi5SKBwwBkoolJGQ40Qf
# data o1BlMELZULKgrHgNoaCjFOoEPAnlt1EIFR6hWPlOoM9BHhQO9GtQxLguyHwB3aB0A90GxQplM5Q1
# data UCZCiYYyBoqn+htapHKNIyeJ9X6zVwH2frz2VrKruMvxYWuwJpvQs1pzq/H4w3VFDJJO1Cwhlk0g
# data lhWrJPWvfPc+5MbzYR6TaLBd4Z8WAuvYDK4+30v6hnatuRi2RxnM8n8MSPIYLK5UCg7vkviD/QSq
# data 4OgZkJGFqk6cE6r81SEl39l3cUvkKU+GgM9QtoAtAjUVGvvcb0tiEs4DBcVe7fbU9TgHNYnVSRAV
# data rs0ESaYw6j7Tlo3Gxtpit2DfoWxntgSoh5fMtHA8Ym110ArUWuhmD+a5h5bXuEu8VThncI863S7O
# data 8VK5q71LVPJY25l8D7VKI1GPLPGN66MPUqdrxyTkggVkrTHQkz09BLj75ipJl0PX4lEEthjjBTvE
# data q7cWa5mbb6FQ3lNeuzS7xzH/pUyLxzBJ76/mtRfMoib6q3YbT9qD3aT4e2DImFp1Q4przWcj0WiZ
# data rVXpmUhNxE9Dd8pX2hGn4Z5AjceLRxtBzwvgdHJRl+NKi+AAfh8f+xj2N+U/T6LjIxA6DntrqwSh
# data g0D/1Ox0vgf+MR/KTTKzWS0COLlfZVfg1+zsotDLuqtkflNaUPB5HWiGehwFoNdpHe/FrUz8vTiO
# data Lcd0msRgtt5bUK9IV2s+H3nmnSPyT6wcau8j0N/nc6ARf+ejOf4LrIiDQjiP5sgXWOUc2QtthGs0
# data NS82VtQy5ZHeqlrmfKSPyls9oIQK9VHjbKSmppapZK9cYa+o5C6580V6hS87L/3VPiWqWOeLORW8
# data 9tocPxWvvV/OMPhU5gSS3WV7nmvd5ue5xobgRL6VjM7C/jpgTV4geMDxTI4quU28Ypg6mN44hVL5
# data qdexzyywZdexo6Tan63ocWzuwRFMUrGGtPFtc4p2FaGvNQdrVxL6q+ZSTfa7wfQmhVt7X7gvnb1P
# data UOEG+Rm235weHD9j8roN1GubjIvIXSXQWiah90Nr6YTe3SzWpCViHRasqDPOJ9KtIJ3HStesqDXO
# data JdJckH7ISrel/WRMIdJlIH2Ple5MuwFZrUu6AKQzWWlh2mXIasmsgzSZlarTyo3vEulUkE5lpSfS
# data jhinEKkcpAms9GzaPuOr+DsepPGs9FLadmMckYbBiGIJPQpqTGZraNPWGN8iUn+QTmKlNWlLjG8Q
# data qQ9IY1jprbRU4+tEygPpOFZ6O222MYpIO5rEmggsfZaRNsUoJdIWOKvO041ha+vT3oJ1sgfWSHUQ
# data Qt5QhkGJCEQoAPD2IQrtB3oPlB1QCoGvAvwKyhUoCuBPAYYDHgT0A9wOyAHcBNh0kEL7ohD6F+AH
# data wN8EnAJ4FnAi4H7AMMDTYoRWAu0F9FzAHuBpwFZAKWA9oD9gLSAHsI6ZNtA1loImmbaOSSDclibs
# data w18p65iYgayXPruS1uMIY08Nugt1TPDAtQrsb44u7H8/XghUYy/nqIapsY9jDw8tERbheRSx+eVo
# data 9nwb3T24ENevgBZMA/DzW+qFJ9XtmN9TWY2ft63tKayuY2rZKxADm1KAu024mCYxcDcJF9lkAm2v
# data EC6kqRK484Qb0ZQLXCnhAthxFRFuYBMewfILo9k8a9P/tUbrmOyRUDIp1TqFn3oTWav/bnJ7kUXh
# data 8Z5jx5t8Aa/+fmxcW6+pYxQDXFZrssqAm0S4eiu24eo8PDLPnmmgxYgB2FP6puGWPmXfSQ65MILV
# data JD5vwh91jJDc+a01C2ojwl2zSoFr6+/irliDoY+m/rilp2k8Qx3TQK6Us3c9IFwpe5eOcCXWbLjr
# data Vn/XXAZA5KDZ/i3nwYrQlh+cuyuhLrYGO/9sW6Xk7nVsW0WEW8VqsIvVoCntu8Y6Ziu5spCtt4Fw
# data qWy9bFzv2ckVFVAvi1yZwbaeSrip7F2zCKdg75rKtt6Zth/uUrBa9zi+6cS23wsaR8PVGgM+Jf3l
# data Q29246tbzmM/Q11S1p+ms7Lc8/h8RObfiiXLz7vefO9y9GH5Ree7CO/G8vPPvyR8D/tm9fvnhUU9
# data jprOPurBhTu1zxOFRbjXgogeRxmr09vnW1kZeDjLTz7vpfYoibNw+LMtIj6yyfL+ysDjNH/RQ3LZ
# data ud/yxzvCoo0K/otrsT2OdWwLw87jfaavTljEf+E5vcexvDNF4/rdWt/z/yLf/k7oxDMoOj9UPeey
# data /5HSKe++SJXg71uENb60d0kJ2dVuPpu3pSQJ9rgS/L6uKvZkjb+aa+/Pn/4fT8hmbpGxZFE9jjfZ
# data nv84N5T1SMGWoerBquu9NBvDXtefe6XTSJb/6ZxI7X8Ehd7Qtfxx+VX8t/ho3F4o+u4wVBDJh6xk
# data Vt88w3kimcZKsvrmGspfZX0WseY0jqUvtvb92HCKSCeBtIyNsP5pCwzHiTQSpMfYurf7vm84+ir6
# data g/QwKzX1nWooIdIAkBaxLQSmxRoOvYr+ID3A1o0OHG9QEakbSPey0rmBoYbCV9HfLNbsZqW5gWLD
# data rlf5P0h3sNLzgQMMnxFpA0i3uzQLdDdsI9JHIM1ndRib5mzcQqS/mFO0SkLfNgdrN73a/aH2BrYN
# data vwhT4zoirYIauYS+BDXWsDUmRfzeuJpIT4M0h5VmRPzcuCLRtW5GdvzUuJzMczTMY2IHnrfmswPV
# data 1dqPiN/6srL/nl1EeA+Wf3w2g/Bclr9/tve5Uma7phwMvgLx/+wRA6qxJXJQ9nM+8oa9RQgl6ACF
# data WoYhdGc/hb4NBRyO0A9QaqDcgHIVyldQVkGdEKjz+lCE0oB/oKLQXpDtgJIPZTfw2YCLoSyA8h7w
# data QVB3AtCRUEKheILMD7AvlIZ9FGoMQOjfUH6HchF4JeAnUD4F+gDcexnKFigboPiAzD4EdNpLocPA
# data KwBHQFkF9fHv5CdBiYfyVSGFxgOWAr4GuAPQD3AVoAjwH4Ad0E4CoBUwEvAJYADgXUA3wBuAtj0U
# data qgB8BFgKqIZyEMp54LcDboGyA+gcwFWA6+BsNRdQBvx4KIl+CP09hkxum1iBJYf+fCIBvmDC0WEs
# data Kx9WhOWDs3ocw1+69mssDfxT2v9lcNzmtmsXBhmx/NNerWxlW6m48Njof8S7ZGPSxsT7fj6wsy+A
# data HLtYjiPKhkRV7FrFCBJVehwtjF91LvEaE2PSriH0f5gqyGhd9BOmADJaF/0vJkWbTWgdE6xdRug7
# data DNIMHheAnwjq8Wl+Qq+nGDv/FkNnslzau5jHv8/FegebstiTZSC7Rz+HzJXEAtNNDZLg73oGqXoc
# data RcwgtXuhTDuiJOSyX1Es7Bx7QOJGp16OHCfRDKND6oOg50e6ajbnv543n6ZG3WXmVj74w/VkAbct
# data 0UTQMrrT0dIq1FKj+tZTkl+NKPRtPRoLs3IG37m57fUz8+l/0PjOTfUo1K7D+orpV9afzRRq/z5L
# data U5kE7d9nKI5xL2Q0Y8ahsTNZbZDtYB4Kn9zmfsavGD+Nu/tSqg2kMXWb/eZwcd7rNJIMOshvV2ZS
# data o9xV8voRR78z+rOns05HUesgGDXW0FLu0tBQHvymtB5L/iCSp+VY31H1qCa7tMfpM9cTXRiI0CIo
# data OeB/1GCEjgG+gNIGpRWKDYpmAEIHoAwdgH9IMbntKtvaef3r9KCDd5ngSjPRIKVVqBmh9tXiOuXl
# data r2mGqgfBCXhy24lykdoVWfYz5RHBKpw7jsx7mujH3jWePBd4BLvzKBV+9vO1EwVP1f/O7tbdjkrg
# data 4vW1hDsD3Fv6e4Q7Adzr+l8Jp3YWVN8l9AFnSvU/Cb3HGVz9E6E/czLaHwmd77yt/Z7QG51F2u8I
# data /YkzS/sNoVc4Y7Q1rKbdjiXstzp3lIPHBbP572/KUey4flO+rek9192O95xI039crfli5NFE14pS
# data xQ5WV9W4j/PVeKi52jFvnmPbD9zb7ZA5ZWwWwNMFFuPvsGOcSCt5E2cK3vrCJHxy9VGvs3K5gsfH
# data SLz3nA5ZEPTw4ZuHk4RF6xXcF4en45bedk5jW3qrzVzhaustbK22/1QIislTgHROJxUFZ3TKD7y7
# data siX2WRNHrN42LfaZjeNenDcNj+qoEoUjm1pZpxnEjvIgzFpCZJkGr6Vuh7knV7OZzNyHLQnav4/7
# data EZxU5+gGq/EoUeh7uoHqKO1qVutux1649o7eXe2hFUncVTxJUj0atcOAwt9q21fxcfJmhcBez1XH
# data b2rbWSFon73Irxi/ITGVQcGb2rZUBLLvS8Sz3PoK7HfuB78zDDqEva/GIFLXG+aR+SruidHOITT+
# data Pmly2+gK73GjjKPYbyHGV7yv6b0Gux157Fk7pGLwm68Z3dVWrSjIfZ+gCKw1Hay1gOpEQdJE76IC
# data uU+xe9EKO6LO11CBKJCr4FpjubHP2qiZ0wRqKkoAcWdsDZL8YQwA/x8OfT3XeQCFd9JP9APVVo2W
# data jTZ65VAyo2thRm8++1EZQXR9swf/Ak1mu6HET0ao0JXQl/LZNiVXkl0/mljQBpnvNL2rpfNKj14t
# data CR4HknYGs+080VEj/zDW1FIIzRQgvIe3QlH3R+i/sNb/gPIUygMotVDuQ/kFyg4o16FUQdFAOQcl
# data F8cGKD/6IrT0Mwp9CGU0xIGn/eB8WgB7OLTZDKUKrqv7IpQNiDWcpz/VS78PHpcR/X6CMSTq/xpj
# data xCM+TUn+snioAtvcZVlO+/aZsIao78xuVJLRu/if/j7FaVYOR/bi64g5frHPlq/Avwokz4baPqrY
# data SfyyTzP+/mCOyI9GY37VD6Xn/n/ce/0eNbLeSIm1xoFHaOM7tAJKEn3FSI3UGMVq15oQAG5qs17A
# data 63JTW/sF2MNeG45PAx54VXmouPZg3tIkNEpwcL2iv+qGXAYRrppdi40X8L1vtf1xITMhF7Sb1IzX
# data 5KML6UmvldxPwWO+Z66i7poRNT9RUIL/qkenY2tzj+On67+Zr9DJNmfUcpuII6YjYMXOau5vRSLa
# data SnEhpni6qyT+C61UHw8Vvz06J5MWlCyI5+ruMyP6bJcH6eI1U//2rLPTUd6cyGrQ1YQ12HNBDhrE
# data J+qwDpAZ4CeS+HtOQUkojbI64ZTf49h43X/xfaZ/pXDfDIsHGqCjwtbYIR97fN+MfNxLEuOzwaLu
# data jz1Kdsg3WRE6XvMdE3aDGics+Y4JDve0U57c9oKZl40um81h7TC5bUHF6GSv9hcZo5PQyM2K4/R6
# data RTjtrhK88JzpoRpR/9B89ms4r6YLVfhNgWo75S0s+gTmKIkWtdeurKp5aD7/NdrnXtLp6GnymvJh
# data PNiBczWW/9ijWFjU7fihC2mp8dQ4UXvBBwL1Ofnvek747Cf4CS6eKcGxYCNeB3hN6MB/90LZ7A05
# data HiD+uyRbAZ8+cDqfgB8/gnJ0K4UMfWCNgE5YG/cSsNRirBNoxHVpiZ8lCouqamqxXioJzNGlphNJ
# data c7Be3OrYPkSvdV0JWjwXywNw7OV08gvfhJo2K/6NcMEsgfqy/Ge94ADM+bX9yWjU/qRx9GYF/l25
# data yyotRl77zRyhCn+X9xjOZ+N1/aHVTkepteAyjs05l/G+Oufy9kT2ySZYE/vQDqtPNX5a6sU+Le2j
# data 8lJToX3Y0+PAx7VMFfus9Fqkj+qp2TvSN85Th8/WMV18Okbr9SJlMH466qvCNvTRu54hC4qw7vMC
# data PNScTiTtdBRaBQdc+m83CIvOwLVOx3tWabV7USKMbYZVWO1bJLKXgnSq9YH2oVkR6B43SHemvTa7
# data 28HrKgSJLFD2okrqpS7x76NOt1JUP79YiAixz1Zkb5HjWHvT9s4W11xeNbqeik9in4p3OWq7hYUx
# data Gvysudsxo9OVPwhVME85AtWJC9RYPMpreE6Ax7bpo0q/HIutsxa/Cw4rwDJEDTlj6EydKzPZqnRl
# data g2b2Ozq8h3JwHigOqo6egm26TnGlHknuQg74BnvHEr2r/hfKh7TROES9/jKWphLpD0rXc2SL8tVz
# data 5EaoJ2Gz1U7HLQvOIh4oxSRrugan0z6wY+Ko+aOO166c2a/kPnMb7vOrkdO+9KAp6xSr6yW5pYED
# data pgTTKNSzJo6W0Ovgzk1W13Pr72GHRhF4HM1Kr6T1Cq8pqYGn2x+nrlM8qce+vjWfQr94IbQTfH05
# data +HO8J0JGd4QyPSCuQ9kKsnzg9wB9uv3XxWI6Eb/r11kM2ntc/nVKEvRWGhgMs6qwiukuR2EXunyH
# data jeedjo8sccPy6KOhgx5w6EAa19lqgbVqd04YwIjE4hC+rph2q785BWv8xIjH2KpHEj4jkmLdh+n+
# data yvnztYPqv+7VVx92dP171cj5n6cs0/QSsLqSPUlsbttYgddCWDkKXao7PQX77zpFauCc+r9GFMiO
# data aL0Wz04fNs/P0Rwms9JhTtHE0SVg6xpjEt1hLAI7OtjPNuMh+LQb+7C9OC6CDmtd7b3sOML4ROyd
# data gkL71ySxc3Lc2Pss/YU+kuU/+/Ps1en4wYx/6fIpmfsbZh8NfjJTwp6D8qbgeqmB6xRh5UOg7m4L
# data /uZnpg7icaC0Hn9T0deIZ1qiyZ2CuXWK3Ub8vKDTgSxmY0rutyEyW6ES2VrROcgkdip9Gc7YexoK
# data 4rAshNJJQpr1frn+NBXl43pjNNih98VvjHqIgzuAY3T+uf5s7WOjDfoIjVdJ0rCSueKQJTpRyGKd
# data F34PYlZf2gP/xj9UHAJ3hDC6EM37U/BsYW8cbwmmwesWdzmMLxPASxpeBsPnfZbWvRSq12v3M7dg
# data Db+OvxdKw+u403HSTEluwcp2rVSwgRjWNBc9u5YtVAmLoc5Kdt1DnlbXMUQdV81rr8zZ3/yPnX50
# data H1W3Y/bLPmqhNgZmJybhDZqnylXA/vXBU7Mg4vNmzs5OR5DZA3IzD5W765uzKHfI0sZc9SqiouSz
# data 0ujtxsH0TqNIHaoZze6K2TAzv+hxpO3DRtpRbOsSaF0Crd81Uyp0IFeBW+90tJn0xlffq0E0R95H
# data dOYq3zOQJe6MrXmx6sJJNhoi87LGobC2+kOpg/X3EK8xKNNFCEUBnwb0HCizoThgTVqFCC2Ga79D
# data qYCiAn4k4F4BQsWwNpOhVAC9yMP1Dgwayb5d0i7Y6KGqY0qj75r5FOxTPvgvlHx6jruvrL1lFU8V
# data SI9M7XZQHQJaqBmV9a42BtbWaRMlZr93hHvxd448NeQZkWXthlVl7SaYCZx1CIpvmZGbmD6VGmvm
# data SLocD5iyrKPyOvatryfsm0Fdjl8Y/DYLRByIvZQqKZ6Pf9mj9GO40o2hg/X421K39YKSmYxw0gyG
# data F1b24nLfvnEyW1ieM0lY4ky4n5KrGAx+nmXGOs01eYqvGHlq/Hc7ytrr15S1/zs7IrXT4WN2vR/W
# data 5cjvdP2SqMuxD3RJYv92B357847eq1hKY406HQNNRVqeWkyXtTet6HJ0dOHa68mvC74ibzxeYrU/
# data Zaxj38zqcHS1xmieEhq/DSCz/Usppj+92OX4B9uP0vYLHpN4Dqyvn5Sn2w3rXaNPZh6z75Ly7z12
# data vUkqnRfqqYfra/7F9nfzXiT0Ny/kGvR3OVVrTAFdxjGPGaFSF2+9N5gRQn2jbj3E7WLl5DHo+UHl
# data 9cTT7fXZWI9LrTqcMaSk0MJOPuNmFVJwtukcCPdwNdQ4PCofMqofyKi+ZUf1JfQitFPcf0JNyJGc
# data p8GfRapy9g0E0Cx3vcJT9QDuc9+nkvPxb0Lxb5Ngtli9V95jf0n6672+WT/N3Tj6n9CiKvU2rBE8
# data J6fbb2QPBgsnmETFsiAZaFDdgYL/q8PPSe44H0B/7pDvP77n+q3T73rPYipKVIR/89nhmNI6zSJy
# data H66fPGboExjVBzJa1Ml/6WYVwajCYVQiqS+MCvZedzG0VuZ0jexLMjIN6KGnX/1+6Q70XNBpYWns
# data E7mE2tQpNPrGbW7bc/F77cfsG2sdDmFrsHYJoTmtqZo08LusP/0uzBRDdzjErV7iXIOHejRNqVJo
# data rhpBRsSXdDuGdfPoFO07mnkQHTocC1rzaD8Nl322r1KiEfhOXisK+7kGiSlxiiEB+F2tPDqjPoBe
# data UB8E+4MMJD0tPLWQ4Uk3BGKuoBW/+b5Ih+yUaEMgvmMTeNt8HU8tyeZm80tc2QLe9eNy98FO/75O
# data EQA7lhiFKHT84mlQ/3RLpdYN9oR39Pg7TtzC0ZYsLegclgTrYoiGq/bPRSEyfWQiHnFhi+yyh3oG
# data xC4UNxpONPhJ0uUu0CH8mM7Njn/Fi/sr1qGwQ3refndWo/GtbqDjIV2pVcSbqkkfht9r9grZr3MP
# data 2ae73F6zee9D/HRnc0VOLm4Bhf5Xn2vkHv6Gfsr0Ly03Dpi6QXHK6FasMXKLbxjPtd/M/Rlypkad
# data D9iw0uizi0Kn3V25tgrwBcS2ViiLoOC/pRoP8S5B6MKRUErcENoI6TofSjPFxrxYJe1Jn6wcRAsv
# data 4BzBv6f/5VSErRBEu9GxoD8NVASbh5idS2kpSKQtrrxktxN/Uj34156djkfOCaw03zkCv4OYR4kf
# data G/HfDsV/NxT/C31v4j/lBcWDoA/BUQTHEeQSdCPYn2Afgl4ERxLsRzCYIIegH0ERQXeCr/5nVn/1
# data X+X2hiplw9VdDVUnG6o+a1SrG67ub9x2oaEqv3HbuQbtkcbP84zFN5Dh8DFkPFeKjBXbUdaqVdk5
# data b4wdixYsXrUybVUmxvkskZG2Km1+Dv7XHlevXDp/6eKcVQj/447zgUML0tKXrM5myYVpS5dilmXS
# data 8D9/Pv/jzFVpKH35msyVaOnalYvTc9DKzI8X56KROWNH5ozMQRlrx6SlpY9BizPm438Cc+TSpRlo
# data 1eJVSzPh/lVZy1eijNWgweLly1D20rS1bMOLM3PGfLw6Z3E6Cv84Owo0WozSPsn8OHP+4gyUkZmT
# data jtJXZoLS89l/sHPZ4vQly9KAWA1X1yzOyFz+56jmsxqCV6cDs2j5yrUobeUqPLSc5csWIWPJVpSz
# data CkvZzzFQCTVurTFc2IXBeO4UmO2UqbIMLV28JhM1XtM27teghmtXGk/tQYYDxY0XTiNDwR6D+hJq
# data uHq+8bMvkLl6q+HENpChjI+QqeAovtR4qBw3aNz/pfnYZWTSnjbVnAXTiF/9h0zXq+FKg7YQGa9W
# data EKpxxxnjYZixSydNFRdQ43WN6YtPkbF6T+O2KpMyD7dn2LvdUF2CGvecNJftRqadGsPB7chUcQWr
# data qJiCjAVfNpadA2VPGrYeQ4ZL1YatBahRW9N4+CroBT2dwI2Yrp82Xb8OI1MChUw1hY07ylFj3inT
# data 1XPI9PVew4VTyHD+RGPNOayk4cgNGMVhtvNDp8zHzmDAvQLJwqHrjZ8fAo0qsc7YchVH/qvcgRor
# data VKZyJWqs3GPcdbbh+pnGU9tR4/aKxj37TRcvIaPmMlxpPFyAgDNWg1HPNF4oZBm2BTIThgPbGq7u
# data BHMXso0fOd742efIeOoormE6VWOoqkLsEoDB7P60cQ+0+8VeQ/FFZMgrNN8oBnuWGz87AxYsMhw+
# data jxq0pYb8CmSo3Gs+dAUZdp8wF59BjZ/uw9Bw4zQIwJKHTBWfI2gQz3Jj4eemvYdgUo2fFZB5xVRD
# data 1SVj/hdEG6Jh48VdhgNX8FXXGEFwBP/39RU8H6YrR4wqaK9A3XD9MLhf4+5jjWWVMMEHYOIbL56E
# data 2kWGg9qP1xCCbYel4LrhKjjG7mOsDO6DiTYcKjV8fgwtXJoGKyIDXzCfK4Kapivl5DY0NUU6fn7s
# data bEVi8vwZse8mzZ81IzYunnV/cXrasozFsOwzc94cmSFOX/5xdtpK/A+hYi4nc2lm+qrMjPkLsuEq
# data rFh3tDAzM+N/7vl/1BoZHjFuQg5AjDSHZQAkIi93lyIzZyXP+GD+jOT3Z6KM5avXLl6GI8MbI3NE
# data +GaRYcdBUF6E2RzRwtVLl4qkrgsjc9z//9XHFdmO3pk9MzFu/oz4ackzZsHAZ8UjSfbKzIWZK1dm
# data Zoz5S1v87/yuzpmfvjzDFQBJlGGjHwk4yxYuR7GzZyXMj0+ZljgjXuGOgiDSLV64dn56Vmb6kiDU
# data m0Pvxc9IpD+YH5cQH5fkjhTJsz9IfHd+7NRZ82clzpoaPxO9s3zd4qVL08aOC5eKg99fvCxj+Sc5
# data 4ndniSOk4dKJYhCMj54ozh0fPVocm529NPP9zAVJi1eNHRf1enjUeHFwUsKsd6aGiZcuXpIpfhu6
# data Wz5aHJe1cvnHmWMjoiLCpfj/4plpC9NWLia3oIysdblodU7aosw3cLjJWbxo2YbV+N8lxkPeABOe
# data kzkmJzNtZXoWYTIgmC9euoEdzRiIveLw8HB39CeLcAtoDNyTmQGwKgc+VkP0X5KRHZEV/WFSzmx5
# data jHTsOwvXfBI1PiVx0YzIcaHvT49dGr/49XenLli+4oNZydNWr/uY/mjKspVrcyckvPe2Im3mqrhM
# data NDIjDEVKo2M2TBgv3RA5blz0hoiomPFAARsRNSFygxT+D+aJikQK6GtRVuSHH+dMJ329h/uKmBE9
# data bsz7s3Ffue9O/eRVX0muvl6fkLDg7XRXX3+OH/UeP+o9fjL5hIEbxixcmZkDdVauXpYJ+wTYw7W9
# data of8qd6Jvz6Fvq4HaBQWi0qUvTWeP4mDbUHWYjWDVZYYjGtMZDQ7TOHxhgBoQPjGHATjzMRUJplgI
# data HCtkYyorOHgGU7hhCLAYrhewIeBAsbF8J1qyag1e/oavCvAuYy7+3FSZjxo/387CniKz8hjEwFIA
# data V2TaQyjDthOG/TdgB12UtSp9+cpMlIP/DegMFJVh3F1hrD6AYl4RLsCNN1zfDWDcchGZt3/uYiBA
# data ftZQfZBte/+Jxr2FbHS8usuUf5yV7SkzFrIx0bBrO2yjsBecbNy207x9F/yHDPu1xmsHWfi6HJkv
# data 7AcKpS021lTj8aUtNlzb7yJwA2mLGwsLYBdALmnDtRJCGQ7DQL8+DgyGRvVRDKaaK8i1o+KKOISW
# data b8EVXTLTji1EZqxQQgKzLD1z5SpkVF8x7PwcmU9dYKGsAgPEfDA7BtP2q8hQtY3NBKq2N1y9Cvpg
# data pnFbOeytf2dOfkH4hqrPDXv2QQpAKLO6Gq1elr109aJFYOy09OWrc1ZBrmP6ugLrbzp+qPHkFQzm
# data 0gts7pEFFTJZSuwiDcUl7NCLS/BwTF+XN2phIys6BQIyOOPuSlDh1fj23GgshQoFew1FFbCBGz6D
# data jerkGdOXhXgPKqtkp7Cs0rj/GNYvrwI1nrpOxMbqa6bPruJ91KA8iMznr5F9zpj3ZeO1LciQv8Ow
# data BRTZct54cC+orDRtOwX+9ZXhiBJXNh44DLd+ZSiE6SgsNHxxHVKRYrP6AOy24Pvg30VX2C245JC5
# data ei+kT3sbdx2Evfc4bjoC8gLDoa/AZEpCRf4pOUkosK9Z/SkG0429KEIqbag6i8axn1HsZyT7CfOB
# data q5lqjhr2Qfawe6dJuc30eZlJCWnJvl2N2svGSzdgUWIDgUEaqg4aD0BypN7ZUA3eVHXadOULnCMZ
# data L0KNL3eaKraC8TSGPLBhwafYlIbKK4Yv97FJ1alrhhOnWZU/z4cUHRMnwQSHyxvzvoLEx5y33XSx
# data EoxaY96+u6G62ISVg8Ro906c9EAyB3kHLKFCDDifuXAIkj7o+xhcNn2xFdKiq2zIOLLbWAypzqnt
# data jdpqdslchhVaesVwHBZbRTXkG5D5lRqrYdFrrzRug5qf58FyhPk1bQH77tgCMQcytIrGz3ESc8H4
# data xU7sPHg9GPK3NR6AVPPkNdMlyIIvfgamg2F+bfysGBmu/B/23jyuyWv7F95PJgKiULWKQ2kY1Chq
# data I6JS9ShCfBSwxVbbWmsLCCgoAgVURFvjjDOCVRRradVqHcGp4oSn0ta29pxE7a8oWm0rJCGAwSmp
# data CtzvehI05vR33/f+8b6f+7mXXb+stedhrb322js5J5sFxVm9ovqTL2jut+EmVhWe1W88dbsUrvDm
# data r2CMIItDhrwtdrfH7vURqVq2UYgtX2VLPGoj+wSyejPTrz5Ia1C942D1dorl6lefYMZtJ7A25MFh
# data NQy784jTl50WXLqVG4T0s+v1ZzbrT+5FiZO3T2lul+aQ70deG+4+4DCSFVUHUX7nXv1XJ1nVtmJ9
# data LrbMir36pcchzq+rj66mhb99age5edjQjG5Ra5cIO2rbp5Su37qi6gTNZXnV8kKo5wnDBly1DmIJ
# data Cqp2wplddkR/lrzoIuMOWPXC0up8WIxjO6t2LGKGtSsNOaVVsLYHoXhfnaz6bJ3h4OfYL5/RYPRn
# data 12EhMEO0sa86J49EX0Ue5ZYzxr17oJQY9W7j5lLs1aqD+2CaCjBSiP1I1R5cLPL3VuWiSu46/dky
# data VrXvy6o9EOrhs1VrsaY7T+hzjpN9gAhRcil8VEGaZ2GFcB8oOk2LXLVs/+0Tp6Aqq/RHIdD8w/pc
# data 7KVlJ7DFyQG373Rw2EMt215wylt8XcGzf841b4lsWwn7IWiFwBkOnSL/25ZLlss2pJbSwjBbIgIh
# data 20maB799I6qusCdjzwv2wlamZLXdh3euKqxoaRk2O93KbENoKQPrh1uZfvX+lsucYJ+Fs4aOEbrd
# data HFhTtfYTumHpDx0UbncnThm/KCAOtluovXIFLHQLV3xW4BaX2ivTxQFXOdodFMP90bhig1AbDcPb
# data h+svtHpmm3DFWPuJkLepWLh3ChcC2BxmzPsCh6bQ8i7hIkkHIs5O2HZjwWc0VmFZ0GTuWrok0QQM
# data x1fRhA0l+wRyaCkR/e4vDdh71QXLqRXDqhLj6Xy6ouJyKdxZNSurDx4T5g5icziEC2tOSfXq09Ur
# data 10JchmNfYKvsxf7EwUpnk81E6vdDfzT6AyuFW+KmbVXFJTg4mGHNUjJXhauxvHAQcL1ZfxxWQb+x
# data mFWXfGaAjTBugdn+Wrg/4joGIVef3kf+QvX+z6uWLcGBOJ38ILrNzUxLTWMz6A8uitVHd+nXLa06
# data kcPmpcZmpE5NYlNx85mZlpQyk02FK5o0m8x0VRk8gbJ9woV64zbDtm00dOqgasMqspow3Jgbtsh6
# data soLVJ76q3rqJ7rd0zb19YjVsomENTpYDX+KaiIT86iN7mH7FEsPSxXS7Asf0Sw7gpMO4D+tzlkPx
# data CwTJYRa4ahtOfAVNIPti/Arbd9k2up5jo+FsxzgWGT5fQzprX2Dhvrq8UIid/MKw0qYikOyuTZSF
# data 4wjHk+1QakkqKKoqKUFhrPJKw7qVECcd1piJcGteuxIKhPN3Z9WKYpwAdNXWr9tUvS0HnKGMlGdN
# data 1bJi2Gxj4TLyEqt2Hqxam69fVwhbpjEuWQchbKjeBm1YVVJVthnH85GqZZDugR2GJWeMK9Yz46d5
# data OCgYzrjqJXAZdm00fL2BzgxB81flgYNz+yWRqsX7q4/sZdVfl1BsRmx2NjPkfyq4oyeWGA8vqt50
# data CNKbnZCBE3hT1SefV61bxtJ7TmVTUzMyYpkhdw8cRCqTED+LVRWcqsrH3XbXcUPOGpYem8YSk9IS
# data oRPTY5NIGHR8GD8/Qw82OAgNGpjdlWeRzoxf7a/WfFq18RAdR3ryZtbhTN+FowAauxvWF1qwibzu
# data hJTpuPMlsszYecmp6Sw2HhdbNoO8shSMQJGRmJCQHpvCpsL9T1XMwkUB7mJyPD1Xsdjk2BTF3Njk
# data mQnpbG5CRmZy0jRy1VJmJqUocKWYyWYlxSXGJiQrZkBVce+mAxeSJLXALqSdScf+jmUM7sDts0Vw
# data kI5APsyYD+cBZ+R67DKceQdW2s62qtxC4fRft7IqZytM84mqY18JjkfBgeqlZXTq3D59nJ409Hs3
# data w8zDET4AdSMbZHPRUeIYbT3sQP3hPIyALimkXnQQH1xdtXw/HBNaN2MRHFHNIv3q07CfR6uLIOZD
# data heQdFuSTDdEf3sWMpWVVy3JwYLP0VFx9pybMS02JZ/q9XwoLfnRj1aJd5NIZSkrpXMNZKoz367Ww
# data AnurjsAL2lx4+1QxudGkXZ/m4cSt3rys6uRmMoaGHTtJo2+XfY6NXFX4BezUEigbDs8qnJM4okmp
# data d34F/2M7NPL2iVJSfswFo10N1bE/lrFqjaZ6824WrMIxyV4V/lafOES+PFmysuXkIAlH/MZjVWdK
# data iBh2LyezmJqRSa8/gt0QbnKCip84RGbF+OUWcLSGVbs+MZQto6Mf9qJq/WrBJTj7ddXadcxQfKAq
# data b73x5GeCv7ke5/XBUtrEkBIqVi/bXbXnKIkSg61avRPcHnI69i9jOJkxc/2uXUKzhWfgqGLDLTOs
# data PGJYdUQQ3JazVadP2g8I0h79AcHRql6fKyTs3G3n9PsLhTUULmL0TEVvitiYAlm+i7Ywbn/Cu976
# data A1VnN+s3bIeFWIaNYjiIlT24r+roOuNenBS5y6s/24V50VGk310ApYJJyxOs3rI82nZVh47jn+Ad
# data 7IfRPHlYsEZL1gkOYelpmjQNsOAz/BPc9/V7oVyGLZDGJ8VGbAjy/FZvNOR+WrV2m91bRNrt0k34
# data xwxb9qEFwblaeZbki4XWH8YO+LpqTREzbNhnWAXnZwkpG/TYcOBL4ydCf9gXVSfI+d1UvWqXMFqk
# data rfhEcLUxmkOFxq+OklWC04TrDC0czjY6Smnw2zbrV0Lh1xlPLTWWLjaegFnN3Q9bbDh01FD8Bf7d
# data PoPNumZT1QZNNV1aYDEL4UmvJYtsXLHCULDBsB7n89qV1Ud2GY9ge59YBR0RRrFoV9XJrwXuwObq
# data Q2sFzTqyCzOgSRDJzyF7hzEavj5iKNwiuNzFG8mxyVletX6DMI8tZ8ijNi7Lq8rF7WTnNto3dBPQ
# data IHZ2L67r5EVWHz1FV86q3BJyPKo/OUoJ2EP6g5urtuyxX9btL77Cu/DWpc/5UtW4QsLrpBON7our
# data Sqo/LSPHE8e+8ctNxAlkRREITQP70s7hxtHCrVyLCO034+dnYZr2GNbmUv0le5hh9w4sJ10lwOEA
# data hUtETxJ2Tn8Qt6hPyDitzCE/wR63Rej9HfI6eBy338+wTOQX0c1s6vRZ5JSRL4P7DJwb2Li9Vesx
# data yJV08xUecA99AlHaX0urzxwUnihW7sUNkjjBg14n5H6xlFwGeFm4WNI8Bwl/Bwp/A4W/A4S/hkXC
# data CwWulzZnMp9u3gNVmJYx7zPW3/ZyOSc1vn9c6qyWKL08JsXZUqbOy0yIi0/pH5fC+mekZGTEz7Sl
# data Z88QUluKTKcXP1s0jaqn2fjYWQmz5ggsThYcZsJ0YDYOHRBeXLYcNGq2wmcXkretNuzd7pD8VYlt
# data yjvtpZ8+WtmSj9lLP33BEpZP+KzBztnr2V60hIaFzwTsXMsYhBcuYUmFjwrsnD3X9vBl5+zlGNdO
# data NSBwYNCgwUOCXx0VGqYezTP2v91ncBe3Ny/k7LzEPh6Kj3n9LSFNbG+rJT8e+Lhr04+8OorN982c
# data l5bgO9Q3PmGqb1/f1AwbmxSbghh9moV4XDqcoX6ZqanJ8CCSUvpNjc1IQO6chPSMpNQUFBgyBFF6
# data vEyCAmXOTqdKsbPiBwf5fsRaQ2toDa2hNbSG1tAaWkNraA2toTW0htbQGlpDa2gNraE1tIbW0Bpa
# data Q2toDa2hNbSG1tAaWkNraA2toTW0htbQGlpDa2gNraE1tIbW0BpaQ2toDa2hNbSG1tAaWkNraA2t
# data oTW0htbQGlpDa2gNraE1tIbW0BpaQ2toDa2hNbSG1tAaWkNraA2toTW0htbQGlpDa/jfODQOZOwM
# data 8EEeY7OAhcBqYDPwBVACnAHcsxmrXcHY4QWMfbKIscmLGbuH+Hbwj0C5HMbkQD3SV6OsB/iuoJ1A
# data FUAfYAAwDHgb6aNBxwE9wU8AnQzEAolAP6Slgs4BPgKWAquBYOob9DPgS+AAcBQ4BXyTY5vP5PmM
# data DdcwFgKEATwQAVzAHC4B1wEjcC/vv1mQfMbcgM6AT/5/v279kRcMhOb/z9d3HPLfBmL+H8rNQH4m
# data 8DGQ8z8pewXr+ztwFOt+FrgANACPgRuAHohF/kxACswGPl1sq+u9gbEewCvAq0AIEAFMBD4AEoBk
# data YB5wGmsWBDlowK8FNgO7gaPA2Q02GX0LegXrfXGDrf13lqAdwA/oAyQAE1BuJnANCFyKfoFTuZAX
# data sAj5OcB6IBn4AWlaIAP8r6C/AdngDaB3gL8Ahr4MaGskdOFT9N0RuueGNCP4APAd7WMhfQ1az1gH
# data 0GGgE5dBVuttOhkOOh7gl9n08x3wHwAz0Ob7QAL4VGABsBzIBYqAvcBR4CxwAfgFuAkYgXtAI+CC
# data MXYEegFDATXwBvAekACkAvOAJcBaYDPwOVCSaxv3xxhfDnB8HfYdUA78C6gAbgJ5yKsGLcF860Dv
# data A48BEfp2BzoBCqDPelt7W1D+dcjyZZTpDagAfi1jQ0BHAZHAW0A0MA1IA7KBpcA6oAD4Ati/ztZe
# data EdoTg3db92xfD7Pv7WysXUekL1zJmJe9/BX0dQB1Ktfa9vcfoAagHngAPFlrK3cUZUatte1pGt9r
# data wETgPWAqkASkAS8Dc4GPgQ3Au+irEHQXcBg4DXwH/Gxv97c1WDugCqgF7gGPABfkvwB42dvsCaho
# data Xez1TmE8H6JcCpAFLASWA2uBjUAh8AVwCCgFzgE/Aro1tvrfoH4S1v3+asgHECHdDXgB6Ax4A72B
# data IOAfQDjwJvCBvf4PqF+EeruBg8BhoBQ4A5QDPwGXgKvAn0DNalu991Gv9yrMBRiyyrb/4rNtNpf2
# data 4V9ke5G+zV7+MuJTwU8HUoAs4GMgB1gD5NnL0f4dCZ4HXltt28sTQd+z5/+O/PbguwAK4Ank0gd0
# data ABBsL0P79gf0rQVuADWABZAgv429zF2y/UibA3wELAVWAwXAPuAYULbKVpbmwrAPJiA+GYi1z3m0
# data fd60FomrbHo3boGtjgvKtwNeBHxXPb9WI1bZ1uqofY3G2fvpjrI/YT6XAD/wfYCr4G8BeqAeeLDS
# data tgY0bzHquQEdgW72NoJRZy70IWulbX8sB3KBkUhfg/SNpMdAEbALOAycBMqBCyttbWxFuTbgX6Px
# data g/YAAoFQIGqlbS/EADOAD+11hmFMoWTzaO2xDlrgV+A3oAqoBR4CjYDEXodsqvcKm30lO0t2lexr
# data MOho4E1gCpAE5CM9A1QDrAW2AjuBEuAUcAH4Bbi5wtZ2y9kQBAwDQoFwYPySZ+dHgv08oHOA7L/j
# data ObEJ2A7sAYqBk8A/gQvAv4FfgErgdzo3lth8hpYziM6sO0h7ArhCfzsBLwH+QMDSZ+cThREY76b5
# data tnl/AOydb7O5dJ7QWfI22l0w/9mZQYHKtF1hq0uB6jUvZ0zmkEZt6pHWAFiBRUuf5VH7V5F2a7kt
# data jfqm8hROgO5B+iHgOHAGKAd+Ai4tf9ZGGcqlIz4PWAKsAjYAhctt+d8hvz/4YGAkwAOvAROB94BE
# data e7mfUY4DLwc8gC6AAujl0Bed/d9hLbTAr8BvQBVQC9wDHi2zlatEua3gdwIHgWPAaXveH8h7D/xU
# data IAlIA+YCHwPLgNk4x9aA5i971i+ty3B7nM7w15bZZELBjLw24NsDXQAF0AvoDwxyaMOCclew9pXA
# data H8Ad4CHQCEgcyjWhnBTydQdOIK8M+A742UFuOeDXAx1QpiuwCXwRsBcocSjng7wQxMcAbwCxwIfA
# data xw5l/s6/+zfwXw7+XYu/R/5dW6Aj0A3wBXoDKuAdYAigBt5Y/MwnJH9wIZADrAc22f3D3cBhoBQ4
# data B3wP/AuoBAzAA/InsW/aA92X2MZKvvsxjW1fka9IPuN54EdAB1QAN4FqwAw8AjiMuw3QHugG+AP9
# data gWAgFBgHvA3EADOAD4GPgWXAGiAf2AbsAvYt+l/3a/87f7bFlxXkhLuBEugPBAFDgRBgTJ7NnrTY
# data nNfzbPccg4Ndeivveb/rLSBa88wfSNM8Ows+1tjs/zKN7QzI19hs/E6NzcYf1Nja0mJsvwK/AVXA
# data HeAvQIy+2gKd7eOiQL/T9BNno7/gjzvodT/bb0N5ZWFPgPqbOdaN2X67qSugRLy7Pf6gqTn1KOpJ
# data qZ7U9ltTFznbb0QFiGy/UUW/B/Wi/T5CvwV1v4kTfg/qHGf7TaoXgM50bvra+Ity229RjUfnHUDl
# data JDM7fdzcnIpq8ibQNUhoBqW2zKByxB+B+on/399n7zdyT3mD3//Z+O/C5z2f8RJIZkxY2FCFUi38
# data CpdiQGD/oP6qfoN62zk2KhDFYhNipyYxjn4pTDqk3ygmc3MZJedcRW6S9pIOXEfuRa6z2IvrwnUV
# data ded8OdY/IzEjMz0zdirrn5KamdB/esrs/lNnJyXH90uKZ/2TUjIT0tOYkJoYm5HI+sfPS8mYN8tG
# data M9NtOfaf+3ouEo289IRkKmdj0pIzqb0k/M1MyMLfaYggKzU+NjOW9R/15mv9E7KS4rNY/4TE6Gnp
# data sbMS7CMaFRreLzN2uj2WFhs3M3Z6gq2p6Nj09Nh5tqZaeGpO6DA9VRhl7KykOIwsNdOWxfpPzchg
# data 9GN0sxJSMm39xmZmpidNnZ2ZkPG/8t5C+8eF2X4/LZOzwZ85ystu0+x7mcoVcDZ0cSjXouUk6of2
# data PUP7luDl0I7EDpW9b5F9PxM8JbZ9LmbPfuctmD37fTfa/4QA0X/2G8Ke7VXap4TFDv2K7HiNzlB7
# data OdrfBKortee3lJ/CbL9HJ7LbCwLZC8d5kL1IsJcLtdsXAtkdid3mtJRLsY9VZrd/BPe/Weckh3It
# data ++qo6PlyhEyHckU9bch641k5uZ1mO5Qje0uQ/02/Ggf5KrJs8Or+n+VybOXSaG2DN9pA7bk7lct3
# data aC9kow2Sv+n3Uwf9U2+0QfE35fY5lIvfaEPm35QrZbbfHxTbzxV/83/2S/gW8LCXo/NG+d+U09nn
# data QeX6olxflLvQ9j/7/c2+xmK7zb/faKsoddIXvUN7dE7db8Lacf/Zb61DOdusub+V2117u2KBigBO
# data 2DfO5Sz29lRP9YMT9rTjPuLsDNpKY0/3M8cG/s0+fzY2W3iX+uX+s5xjmDU7IymuX1rcrP8P349V
# data CENUKoGqnGmgKmjQwKdp9vQhgwIDmUL1/8fj9uyMzNh0heL/1rf9haPH8Rz3TDPETCnoiQ4HThD5
# data lRLBcEqDYAHckPcSvECyNfIS6GsL7Presk9ozwU5IISzoSVf7HBetZxZXex53N/o6Z4SG6R2Lab8
# data i08InIAidFg+Vi70S/m0M28/IXACvOi842zjemqruefPVn+HPELHkmeAWRPQkvdGVWb8362lzH4+
# data vol8x/EFYcKElvkJ7dvXgX4v9dMN7QP3lKoNkrtLFhUW7pn45uU+bV5JTpr6Cnyl5KSU2Vn9YtNn
# data JU7rn5Haf2CLP/2x3QJRnyuZYgBTh+ZQGl13hKvXoSBD6Ohfak/9mbfg7LV3ul39cFL3OROHb3z3
# data zuZ5fzf24Z1b5O/mcDpT3IsVOZx15KMXSp6Pl0ufjy8WPx//2Cn/bYc4jmaW6tTev2TP4rQxTU75
# data fzjFHfWlvf2scYwPchrP19zz8Zed2kt2Gm8vp/ZGOcXzndqLcOrPwyme6dT+Zqf4KKf4eKfxve/U
# data 3kWn/OlO47vrVP6Jkzx3O9XXOeX/4TSeOU7tq5zyE5ziD53aL3WKr3Rqb4dT3MtpPEqn9s86tVfi
# data VP+o0/wPOpXv4NReP6f8sU7xLk7t+TrV/8Z5vE7x807tSZzqb3eKL3DSr2VO+V2c4j84zX+kszyd
# data 8jmn9j245/ffdKf8eGd9dIonOcXFsufjl5zGe82p/AqneJRTeW+n8YQ6lKe3hEtO8nF3am+d03qY
# data nOLBTu2PdYrvdRrPXaf4F079bXTu3ym+wGm8R5ztpVP5y07xaKfxdXW2Z075Sqf8Qc7r7bQex5zi
# data S5zaa+NsH5za+9gpPsNpvtud4lKn8gXO6+8UP+0UT3Qab43TedLk1P4PTvWvOsXbO5X3cRrvcKd8
# data i1P9LU7l2zuNz80pX+QUd3MqX+GUP88pfx7mmzvado57wrN6B/Fkscge92JrnPKznOIfIJ72tHwX
# data NsMpvtSpPMtIiY/GFSI6Pj017WkkY250Wmx67KyM6FmxycmpcUJGXGZydEJywqzoObHJsxOiMxIy
# data o5Pi/6YKZZBjnhmdmZiekJGYmvys1Nz0pMyEpKfR6Shqq/V3PTj0TYXjklMzEv6u3LT0BKf0pHhh
# data FPR79H9XgbqlR6zpCekO849NSmHR0dNnpabYhx/9N5OLm52eTk9ELTnpCXGpcxyaeVbyuVGlpiWk
# data /McQ/25tkfy04nPtPV8sPSH22aI+bZwiaekJqPD36yE83E2LjXNo/j8FYFvm2Ng4NaYWn5AezScl
# data JzvGbZQXHuMckqNoFA7xMQmZEzIxzlnhKdNSHTPCnDsIS02ZljT9zdi5LI00JjY+mt7eooVnwZaU
# data WbMzE7KiZ6dgwWY+TZyRCpG1ROLwNzPh+SYwPYgybmZGUnYCZJuQnp6SGo0mYjPpZTJNWMW41JSU
# data hDhINCElnqXEpqRmJCckpLG5sUmZadDvp82nYn0ykqanxCY/30d8QkZmeuo8p5E+N86MhORpzzdE
# data rTNhMzxf79nEoVhzHBrIzIhLTIgXRPU3NZCflp6amRqXmsymxaVkJv9Nmb8fp9BXBgabkMkSsqhP
# data lEqJm5XG0pLSEhgWPCllZmwmm5aaPhNjmi4oZ3JSRiYJe2pqOipnxkMK9FycCj2JTshCg7MSZsUl
# data pjPsM1rCmaRA04QVsRUTMigHWwlaFEuNpCcnkESggVQbE6I0ekyemgS5UIMYE+rRWFPTMln87LRA
# data lkZdCm3OjE4XCqXNwwLYDAUlz0bHSLbtkGeVY+PiEtIyg9jsWbEZM6nVhJQ5NLu4VHSSlEqDiI6e
# data lgXdwcwFLaEyszHi6OgkNPLqq9FzpmXExaZMY3E0L7IomUmzhE5p4tHRcVmx0dOSoCykedR9rLAq
# data s2As2DTqPiPDNm2aVnQ0boxxdqszi+zQNKhqajoT5JqUCj2Zh/0JNiVzGkoLr/nRs5Pjk+bMSo1/
# data lpCEhKcx59ykvyvtXACinRqbkTo7JZ5urIEUnRY/sx8269O4XX8orqK4kDOYuOlxmAPFBkANhGf1
# data 6OipGRm2eTnysKy2GLacwNsp7cAxYWHRA/sPYmPGhYeGRQf2H6B6yg55lviMDQx8ygax6PCJr0HR
# data IUnS0PSJr8HWpCRMjJ2anGDL+9ucljuzWPg0RSz8xwFS4b1CZE/jhLSWmEzgxU/zRajLMRdwcntZ
# data zl6rpUWxvRz3NC5+WpJzKCfBf8/GILL3aWtP8rQlydMSz/rhnuaKnmv52dhbxmtrUeRQhrO/zdDf
# data cJntLYT8rbd6zmtDrx4bZC3vkFI20p4fA+Ru2CSjF6Qt9rTOSUlt6WV5pz2+WciXsYP2+GIhLmWl
# data 9nhHobyYlT9tn2Ov2PPY03zR03x6k6HnDq2dXrHTCju9bqe37NTazNk/NxAJtKOdetlpdztNFNuo
# data AeVflDNWS9SNPqcEDWXsPtHXcP8mmkofaHKsE3w5d6LwIT2JwpfuSBRj9SLqgvaJoj0FUVfG/Ili
# data RZVE3RnrSxQzVBFtx1gQUQ/cY4hiEYYTxcUohCgcRDXRDrjXEO3I2DiiLzI2nmgnxiYSxUQmEfVi
# data bApRuHkxRLvi/ke0G+ZLtDt8S6IvwUck6s1YJtGXGcsiCgVYQNSHMQ1RX8aWEvVjLIeoP2NriPaA
# data HhDtifsS0V7w+4kqGdtGtDdjRUT7MLaTaABje4j2ZWw/0X6MFRPtj/s+0VcYO0FUhfsB0QGMnSMa
# data yFg50YGMXSAaBH0gOgj6QHQw9IHoEOgD0WDoA9FXoQ9EhzJ2m+gwyJnocMiZ6D8gZ6IjbJ8hdBoJ
# data vSEaAnkTpUcjyL0T9EBCNAzyJ6qG/ImOhvyJ8pA/0TGQP9GxkD/RcMifaATkTzQS8ic6DvIn+jrk
# data TzQK8ic6HvIn+gbkT/RNyJ/oBMif6ETIn+hbkD/RtyF/ou9A/kQnQf5E34X8iU6G/Im+B/kTnQL5
# data E30f8if6AeRPNBryJ4qNnUU0FvInOhXyJxoH+RONh/yJwnSuIToN8ic6HfInmgj5E02C/InOgPyJ
# data zoT8iSZD/kRnQf5EUyB/ommQP9EPIX+i6ZA/0QzIn2gm5E90NuRPdA7kT3Qu5E80C/InOg/yJ5oN
# data +ROdD/kTXQD5E/0I8gvpZ0wVM5Ncc8YgudWvSnLrs6p2t9bfkpvPVu2s5ljWmEY9+279H94/rvmj
# data 6OHpqha+wIHPdeBzHHiNA58F3rGtZIe8eAd+igM/0YEf58CrHfjhDnyQA9/Xgfd34Ls78B0deHcH
# data XuLAP3nwjL/vwNc68Lcd+OsO/BUH/qIDX+7An3bgjzrw+x34nQ78Ngd+owO/xoFf6sAvcOAzHfhk
# data Bz7egZ/iwE904Mc58GoHfrgDH+TA933wvLwVDnleDrynAy934JkDb73/jDc78AYH/pYDX+HAax34
# data Cw78OQf+hANf7MDvceCLHPgCBz7Xgc9x4DUOfNZ9J913yIt34Kc48BMd+HEOvNqBH+7ABznwfR14
# data fwe+uwPf0YF3d+AlDvyTew6678DXOvC3HfjrDvwVB/6iA1/uwJ924I868Psd+J0O/DYHfqMDv8aB
# data X+rAL3DgMx34ZAc+3oGf4sBPdODHOfBqB364Ax/kwPd14P0d+O4OfEcH3t2BlzjwT+46rL8DX+vA
# data 33bgrxNPb/9Gc5RIKeM/L27Lt9WNS/w5XMHPUzdbgupkPFOGmAs0Kt6n+IzBvF6s/AD539nz/euU
# data pXsShZwokflc6T/t6V51EqGebNGeRM5867GL9/DKU+HHIyjvXN3JcA0fdd+3/Tx1MN9sOVF3ooF5
# data SHn/SqZUVHK8214VUoPrlaXtCsX308KOPAiJ4rRK3vOW5/ZmS3nd8lCrTuoTgjJT6pny7rVmy6Z6
# data caKSbxPQVttsybwTwnO3mJKrbLak3KH2k+8sNXOy7XrOv9ky7c4dvRTj+k6zNTwxkUbzTS2N86zm
# data F6M4TpJPo135WMKreM687DHrK+VDrol6Rt3PzhA/lj3mzG9Yl0cyXw3vwU+skbr9bJT7hTSs0LC+
# data okoFehp8h+vJ+jU/TDo059YS+0rk1dIKjrwffWihPWWVPeXtQwvsKZpaRWnLGr5+Zq49dQ5G9qGO
# data UzToM8Plfm57KZWZs5uZ8pj2U6sy5suGAWJJwKGKT629VQElbgF7dZ9a+6hYwJc61YhdeskWJebw
# data ijXxSNsGpat0y9t+EbyCZ+bJzTElsi0y37EY77l6GW8ucbHHTtZbS5iPfE+zZWPtSUgkv5KZrza3
# data 4UNGi/gMkwu3uvKwSc7iwE0a/WED436uXKyX9lQINZUkx/raaq7nQz3r3fxwzqGxkfPV0vwx+CsT
# data /rrk/6p3O0iSldSGlISNZT5Z6kRVs2Vd7YUSUc9/V3M+lGeoVZUQ3Vs/XChRpx82dgBvK5ldS3Jp
# data tmyrZ33v6AaPG6kYHNVsGVe/QJ2YuFDNmQ88KorZk/i91cA48+5HuxIVMcow3ZX+4cyvK68UVrR/
# data bUB48SONmVLmqUNcv7de5GjkvrWUGnU/ZGC5VTWQ+Ye4evp+b93DfPg2e9w2QmJ13uFR9+W+tlZi
# data al28g691i8Qlz2e++ryxI7ddz3LkTGN+JFoDf+tjIBNoB1+sN+47IygN/thSYB2wBigEhsF3u48y
# data DwDznxz7F/AdEHyLYztBs5E+F3gN6It4B98BNHuTlCetZvVcv9M3uH9IGzTimeoO1kkL3F45qvPh
# data ffmycSre08oNUw2LfrTkyekGVw92t0rj8pgb8Hkou/uHhgv8JLT+OvP7etwCdbmxYwfWe+T9EYeO
# data jWW9mC/zy1KzzZz5349IQwce4nxEimbLx7Xl1o4iSulzKNXcRvSqMIK3a2kFOHOfx1L+RGi5VcPY
# data veOaHbOuWHMYC2DmS5pmS7yp3JqT9hnkf9l6EboZYt6waNtrH6mZf6deN63Ji63qCmv5gIwSeUOi
# data K+ngmyZ5g5lxfhesigHYAXWUdq3mpnXsYk7Bmcc+sZVfXVJhPccxn2aLrG5KyerICuuFkPnqo4+W
# data 3n8pMd41R+gtKGOFQE/7TC4pu/fees73vHWPD/Mh/rL1BEe6pkEJryR5CbTQ9LFQuoCj2HbTfCG2
# data TYh9UDdPiHUUUaxd3RzEuiV3K5n9GuvF+X+k5hQic5snzHzmr/SIAP5no4jLVof4sM2kq1NqXfhZ
# data Y6Pun8uYFZ6lngz7p0lstowwSb1dK+d7jwgQVwzlSarTakkPO9WxviFm8aI4WiHzJ3+14WPDRYLu
# data 6qzBL7ANnFn8qKCK+Sj0zKcN762Puq+BdApojZnU3Nyk4WntyZqm6HbMCsNod9YgT/OGff2/v3XF
# data uv9DMf9OKWwm5aQ16G0p7JWR95WHxkIjrlg908eUemE0y4USrN9Cy8uHbuhZwF/aK/Y1WFM7Yhxp
# data Buu1APshzcT5kU0sty5VXbEWqMqtG1XMjzSmHG2VGxf47Y6ZHq+PKbdqPyw3ZiPH+mG59QLgD1xJ
# data U5XSqJstrwtj/U4vNW91mMld2PSQmh2zhLEEqDGGi6rXb8HWPk0bKqSxgBhdV6zba7c0P+1koxbL
# data WcofHMvEvUgC6oV9WPs7x04DeUDP3zi2DjQZiAHeBNTAYGAC9mUwyufe4FgfUDfEv8OeXApMAfoC
# data X+L+1UVYrf0DTpVcsV5R7SgRm6v/opHklLB+X18fVtIeo+H82wtrr01bUe0pxFmvxdXCeLGucw92
# data KHVH6tzqNsKeMOjdQG8Lfy16V/x9XM3K+t/kmAr3PjmoAvQu8Bj3wXvAQ6AZiDKzNkA70ekZvOQo
# data d/Sm1atIumOrGmli+VHJ2MlWlLPk1DRbLpnog74n9H101WdVHRWfVYlV62+JFPl6xt7807v5FS6y
# data sbnGUMGx+/TdobEukS4RWer56mz1klCxVhp5eZK4xGtM2hhWNhRrGAx8h7Jm+qL6WNfILLVrBHZH
# data 12z1VQ/OtIML93y+jifKuwMFqENftZEfc4t0i6DWu2XNLHVFSb8SOe1K7JInhmZLWbMskvOdr+6a
# data Jj/zG+SRiHq1qDr1GsfOIl6uZ2V2/2XUTet4DeyDkXHjazhxNy1O7TkVVnka84t8qAkseiyT4AQf
# data 1Ww5XtOWl/CpsCHuisklux/LOOaHE6dGxBd5jTJJOZzDi4byL/AWtL0NfaiOMd9Or0n4z6fI+7jr
# data +vX218Vmu/r2eCS61wHTflHbr3c3HRd4R9+5z/2rnzfEiqUBoquqV117e1Zwgf59/tRttPozOl9C
# data XGW3bPl6If/2VdUZpniiZ4qlzHyM+Un4KLMmdFvohyYRk15mCik/oUYkk+rMZwrlYTWLM/LkZv13
# data XlE149lok8jlaGhIzbdpH5pc3KNq3pLKLn/ZLRYns5dXEI9caUuNG3rVMa2RTZjsFRqjSVwc2uN6
# data hafY7CKRmv4U+6gndw+Y0qxQjGL+4hA5Lw9mSs/rEd6pZhccXFE1l0TssehuRRnzfUH9zwY55/eI
# data MyvCVGeWhHQPa4/zpRojt+jFWSK+OUCuC8sSm82cubdUKzY3if8IkGmZIm3M+XujWAezzOMvbW6W
# data 2NUj4L723L1FTBzsVcYhN/iYlJfz7rA115sLSmZmTc2aEMIFeFTsyyrKWlLDRO3N7h5ynYdyTRlT
# data cAqPgJwyDVY8WFi10KxFWf0U39wbJf7m3jkRN+y8SdwB4x0ojshWi0wvtNdOCWFpYyQzGFuc5Rou
# data MruLwrLmqV9QLzHLRUvMnkKtC7PO32MdtCEVIaSbNUmM0SxkIlkfOWbRTiwK6FgWdT83Juq+Z1ra
# data GFhx/LUek2C8pmYpvKl24E41u/DkA11s5viPFB+FJYY1WdbciaN2xLIAeZnCLGZMKS9T8dYzHuGe
# data xyBj9Tx1llLE7ynL8tV0zfdkSvUj8T2X+tyhIrNYbK3XZ3OmJeL8uq7Z0+tXZCvqe7npr3ueYWVT
# data 6QvZDzzjmGkRlxPKdGljtHUsOx+YW79ixtz677Nv1XIz/qzlsu/oc+tEk4/Xs6G5dZIZuSihrZNN
# data 1tbJswfVyyLM9WNm3KwbETG6fsmMIfUJ2Tfrhk+eXd9r6Gd1w/rcrBvW1b++R8TNuqGT4+p3DZ1T
# data P33y3PpvsxPqd04eXP8n+OXZqB8xuL58xpz6pWhbGjGovsfkMfXnI4bU90I/XPac+qoZ2joXlPdD
# data P72Hzq1f2kdTJ8kOqk/AeMTZU+t3oB//ob3qRdl+9X7I3wWUZwfWfx8RV/85+KrsjPoxk4fUi1En
# data LmJ2/R+Tp9cvzh5SH0dtY0y7ZpyrY0Mz63cD+uxzdXLEOaSPGTq43gW8C9JEQ2fXS4YOqldP1tTJ
# data kCYeqqmTTiY5X9EOGHF4fdrIX4+8P/LUWv+RH3VTj5zSfcFI9UuHRsCOjJHwsJ4b8opZr7/Un4WK
# data KtuTZ77iClbR9UBMcgrvmlvEN9RPzz7O74fkJQ0hbj8jDyue3a5B3o5WwFO1v0HuDolAKiuyPZHy
# data OkDSGj/6Yp3bjJYcauVineuMfyHnNx3uHA3+bs0Wn2byBbybb9S5ZUsaxrq7NmS18+TjhT5/RtqN
# data OvdsG+8Ovp2dbwfe0857Zm+vc80+VstNPguNeAiqq2MzEupl2aPRa696afaLkOPn0JQ3RhejRC40
# data oxdyOtX3zN6DVIxYSJuOUjzSkzH6X3TckLn6k9Nx5tSzbBW0srH+XHbn+ly3IpM2jd3zYOxw2hgx
# data L3oQE5OH+YRzeXUhbjRn0YPxMZ7HRA8U8aSjuUJKSIyq3sXts7qx0G8XtyP1bbNd6lcIpfPqNMhX
# data xVDZz+pGCelU51LdOaRrYmjdPqsb/jT9itCeZ4zoQVG8rc5gp7xzyGPxtnoqp7xb9n4CnqZDY8H3
# data ghxWN3tpRA/lMTfrethG/VAeAuoGqqBdebNOIZS01fKmfPYs3g2t/zPmWdwL8UUO8ReFunl1i8F3
# data sPOi7L/qJfbexzVPehO7nr0VxjRVYayoSc3kn49maT+PZh+2H8PW541ht86rGdOGsiededYhewy7
# data 3u07xoK+Yax9GEtkJ9PGhCWaj7UpZQrzGUliQndpjH/WmlCLjhsm8Q+LYX6jEllvs1aWyL06G3mD
# data s0bFyMwLXVxM5zsMlrW5siX0j8vf4OQQJXZVi2JCEy91DY3hFFf13PA/dL/ozcdCvduMY4pUMxvt
# data 1hOnwUhxqfmMatjVw6695RXGrp8/lnQuNv3qIboue8xU9Tgp7uh/vnjxovXY8u7JvSR8W34oz3Dj
# data a7Jcr3eJ4Pxe5f002eoAnlK+qeeCZ9htvhV2zyvadr535rtFbCr2RontdRL4zzN4H16saLL412t4
# data VYkC6XPuMEUn2q2LJPaXAxZ1Vyf7tMmyt25ZaJ2OG/EqH8hTyUe1UoF+cIf1u33jYOgf2vldOli5
# data 4W4BN3DjdrFKNdeEOx3Zgy18n8icYo6fr87je0bcsIZovBKbLFPqpN7ia0whF6xDCv8ybmdNln/h
# data jqoEDbyzw9s14E5FjDdrUAj3M0V3t956Het1lB/Oj+Dd+O5W7j3VP0yHXQOuV+x8LArjhvTtwj2W
# data DQwzVc05EXrn+sQamfjf5MOkM7/xfDjavFtXBN9AJiqvFHeLqjGkx5pkXNjoDaOO4ixlipPCeLU6
# data jrkcc1EkoXx5bVYpV+AaqXksDjzXmd4wzpm+CGFb/9n5m8diTlz8vlXyOMrcrOJ4q37Jb93COhzj
# data hHp7atNK2TbW172SK2B+soh/dm6ydK+n+uWoJyqGVio4/pE+JNRDeDdy5weEFxbn8aIDWCk+xo/u
# data yL2aFaWKLJvXE36rT1TbBkmbyViZhepX0UPfusn8q7yUZ5BeT/AyxIhX1Gl41u8PLet/S8uUv2lf
# data 5ScL6R3rXHim/C8d3ai+aZLx9PZztonrr+E734iquTXfcZU+qAsZ/aGpDed27VVBm0bU+WUpSyeU
# data cgryHcS3/LJwaw2warsJr1k+grTOmb6Crxf3PmMTgbRjgeNyiheoeyQNOqIax/z6vQ7/cdAC9c9G
# data bjD7ROQn9u3CK5KaLEH1TNnmGucn2vQz7ZOn6Uqkd6/0GyfbK/1qgZpShtaeKOEUHW69HO4ZFIA1
# data mqcm3btdx5T/utYtnFLobafJcg0p3wo6lXZGVsgCbmtd9jThfseUN3UuWxRJN4zShCaLvC6xVGoa
# data LXLZcjhUkaQsC0Rbe01epVSiybK/zqWgydK17js9+1DE3rzMsVDAHXhnCmMjptj2kpTvHpVb3Gwx
# data NnWLaNvgKV8ID3xCEjdwQqxXBGbDqXzgReWHCDvFM0LG0w32VWGtbplo7wXyo8C71RWHKniprsly
# data sk5Z4insvCbL0bq/9C6RfXgqPx+zGlfXoKf72NX34Ldf4thJ0K1AjJ/nsZCHwenuaGljXVHDYFHI
# data Q1HG1lC3ij8Tjzwwp8oqug0sNoV5uAv67Sl4fTR2Gd+RP/AgcxbVFR3IQS/Mp8lyolYk+Plc//4x
# data 3xo5v9qY9jrfsbK9WWrW4CVmDcGyzrxX4ruJ8oFHQsXfD+UtOq/E4Jhu84Z9eBR9Sa4yRVu0STPo
# data WzKVjeLbNoxgkLGp/evdgnDPDuvNf6yOZ758Gvb+WOzEal3bBhdJWiLz43x9aMfXccrruk+tLipR
# data gEgnhRfqGc8NmxQ6adQl6NYq7EvtzxxrD9rPaI1axF9IbMcnHvGNDE+cr76WuCG0l+695JLELaF+
# data WE2+VgOvuKH0pjWtyIMfPPiResxo7jKn6HTrmlXtucfk0uaa1ZNN5ueFyUyjuCZLdY3U2+saFyTu
# data 66JTDBLp6NXEvZkpzhis66kk59ubpFXLlHcqFYMqhPwnTVf0ddp9o02XX8HN818Yo0GLu5xWGF+Y
# data hF/J5/LTE11e4SqYovutnom09648kfIuyodXV4TevyzxDeeLvSD5mqxS+eALVhazq0EuvmCVqPwS
# data OUWA2i8mLvG9bnExGMOS/uqF3XrGTI/5L0F+sCmJN60bNS78IN6q7pt1u2RKX4luRhbrM1wrGvRQ
# data /17f/tr3+8q0bfu+onXr208bdqpv3z5ase8oQf+m1Xqe6mjWkFb4i/2ZX191QNrwmIFZQTw3WBHw
# data SOuKvU27K9HEfBXqpaHSS56w64qANshxRQ5JmPPjBn2jZ36P9Zz/DT2zcv1q9Czgvu6ifv27trfw
# data tvyI8BXFGuxKJX9uQB4v82X52Nm1r4YzZZRZLJKXyQZRHkbRi/WCfayVeLuXRZk5V9y4XTvqVOGG
# data 7rSjFxuZMlj7Xfd+uNOeG8jlj6lxFYvyh2Csw7K6lXbn+9zqz5v13BaZbzDGbDV5loiw7+th/Xwj
# data cfdAW1FmmWsp7t90w59glXST5st5yQaUrZFsEfHi3LF0hprEW6WFIaVdrKIQV5NIPKVUwbsI9q1N
# data A9fmVIPE43cd63ted09/JrTtJbZ1l0ku3W2Su+wwycU/Wtl4zv9HqyStQ8yfegn/u/4EbOCvkxg7
# data BaSAV1ygO3DUfXefzcVNltwaibfb07N3Wk0wTl6cIkHYgSYF37lYdYbO27vGZaF3dZLCQtkd9Jp2
# data bIDfa2O/KY4Iz1K3bcAFOK3Jkox2XK+NHcsjjdqReLeF5QuF5bNpq9JIUlxnCshSBZh0DfpOe6lH
# data 5vezUTzwgLWjCiVqvIRTf4HpD33Xp+f9A1139H8Y/Zt14oOuOJWpjMhoO++nmVz7/aTrG94HZwPJ
# data Zwrkc17H7acd3Bf8GR1X2HNrfmhpZWFXl4Dj132Ftwim5K5ximK9IrxrBNX6wCjxfljJfIb7uuyR
# data QRbZNX332tbjN6NtTIGmar3s4Eh7798YbL33NLF+1254hNv6zjQw5WXt8K09C7eGLrr+L90/tvYC
# data 92PlfHrToP/RMM7zfe8wdpy+mwBc+4FjSlDr24KOhnXiX+I/LabbqOxJDr+IvA/jz0ZRgezQTWuW
# data 5i0f2PGE7hFWdffX/QuzcXpJxB+r/XjSM8+ajhFSwaZXWOWM/JaHBol318qZ3hMCXqwgyw2NrtkD
# data 294O1uhiTWIpyikG8G0iPQWLPrXGdrKLbjVZTtcwxUuka0vIxnfFGNdjfNuBhLfpLHVHP4tiZTzJ
# data ROrtcWNXqIfWF6sfctdlFHwNrPmFMim/P/So4O+lCVaeUzzSr4u02fr56j3FbfnC5B2lqyKZ76rw
# data +bg9b42n13h65y2ANS7A2Dtdgw4OUvJK4QxaEuGx38tHwWdjrFuNmkgfnsrbSmtQ+mqlGOfqj3ZZ
# data Tam5pc/CKegv9xLWLFtN597Hxsxwm18xTy09pDN2hJ0tMHo2DBenRoxqYNyRBytS6VOQbHVwWdT9
# data FXGePrSy8cakyKSIQWHz1Unh2eoX87vlzVNPj0yMmK/ulJ8Nrnvez8aX2s9XJ0R0Rjwh8uW8BOR5
# data gY+PVOTFg+8CPi7yZ6NPr6mIdc0nyfn50Tvez8YeA3vli7XvY97gg6dEigvmqwtnsQBYnvuaAVH3
# data 2YBmC98cXEqzMhvF8APqjZKCtXrSQJLAFOwCpgzVufpw5Hkh5lmyUNFoOXqnyZJuLA616iQFnE+j
# data 5dEdprxb2Rs622i5D762sg8v8iHrq4XOVlV2FNbtnNDDafSAU8A4dCznQzuZ1ldaKUIrFXeo1H4j
# data 80kliwl+uGHA2Be/olKHDd/oKXe7UHurkfV7sVJcwFDrNPp74ZqH0FuMgfkq+RcwiidIlVxrsnxh
# data ECdKAu5pxQW+enGBvAS73/jS009ivLjGalb240/wMYCat+DvwHZ9D+oJWgg6FukzQK8CcwENfQ8I
# data SAVGA5nABuyxy0Aw+BRgIDATmAzs/xHn+ETGjgJf/EBn5T3o6EtRzH+h2qUhUR6CsZrrf7Vqxofw
# data 31s1IY2W7Ppdob1ueJe4YkaNFusdbj95tL5G5ku+Z6NlHWYmw8yCDCxRorynDQmV3uIKO5gXMonu
# data /D0XhUjQ6LDuYfd4MQu4cz3VLGH3sXZ39b5C/+Yo1vOm1Wvj7uKb1o5L/1JboRtyT/c8eeH2UI35
# data muaqdanqXslVa874GyVXjX6Z8sLeXXaYZG7Dum0drSzbyrsWTlS/yRd0eVuNta/fHfqDNTfklo5G
# data trye+f1gzVFd1d+0ntvxSH3N2MNva2iIeZ3GvXBgWMcyzo/5tcm/ZtXQ5zr3dmmYLwfr/ILfCweu
# data Gb0CO4S5l426mxMU8nD/RF+eE2ZfC8+447VGy9k7NilyimbLB81XI6U8vZGfUIkD2N23F13wFz+W
# data qLlen9yq114et0ANvX7TB/eARot3vYt3G9TfLtS/K9Qf0fyTUP83/fvaH4UX+T2qK0blroElk2uk
# data YrGu2TL3r3JjX648srPJjY026WejL6OXz3mjUnqpyyiT/kPojU/hLL/SA5EFobMbmHTkpZNCOzms
# data oOSKdWkRfRbaTnfFumb8tw80fp+F+lccCVeqh/L/gCVqtPjWlyPnEGwTaWCPXgej5IUL1QfCC7vN
# data U/9q7DExvltv9bZQZVl3rLQv30Nd0KUnasnrv7duHN9X32i5VFduzSn6Td9sudrUplDKi8PEuOf0
# data Ek5vpmT3PtGItIXY8Sn6rZG2kbuF0efXLet1XmNbrwqjUjWhhomY+XNNhfW0olcfdnebpsKoav9u
# data 1xiTSFSCszG9gYlWRfiXXTCqVMwvW60su4BWLgFStLRMMwwt79MsLUmOhOX7UMHvfCz2K3TtkN9o
# data uVKXGNlhz7thHTfQHl1aNw8rJGlIZI2WrLor1guqgFKsOdds8W+kzwEz7LlXrJo0WJNa9srbN66g
# data lw6HuIHloM2WA9YrGOOOZC6wHFSWj9qjRXnTcPeQjKb7R7Z6HOwpaaSUjxU+P4uFnzBW+PysUbj/
# data Nz/85iCdVI2WC/Vkp7LulFYHKwdc76aUXF/ysmdA76vDeOmt4ZFFDd1Fl0PEZk5c83L3PtvKXo36
# data NSQqoqDMxcy5ZKsxd4W4z6ayC/6YcaYI68gCFt5/99CYSNYP3hz8PGkPyNV6UXHeqh0fqO8TeT6k
# data Qj9FWa8LgTSG66nWV9USfqTADdd7FIp9CpInQcLx9R58aSnrNQTlPoufqM9NFvtwqkbLJKSz3ne1
# data gZFov818ddt8FUq0E/565LfdOoz39Omwxy230TKivh3u325bJL40Zy289wptiz/3o66HoHFb43vp
# data OdaRXX5tqifdx+kM/pyxLpyGdTzH1Gwb7N5WIBS4/T3H/jC6sp2g24AsYCLAI00B2glQgi//jmNn
# data gTQgEOgIbB/P2PhvOLYZNOVbjo0FVIAc6BHF2Jx/cuxWOccOlttsEr2hei4qLG4HD7/JcrxZ3pDo
# data JuXH8x6QVEzteL7CegUzrDUxheve0Xe7jbppvV3sipT7tRXWCtVjtevWEB9u4E3rlaILiLdtUMrh
# data 9+WF8AMiHuFeSmcie6cRd13SDGXEIv4NvhKeTKMlr1bs7ZI/pDIC99NG3EpdCseO9uIDdY2WxPrc
# data I364lV0yBgdOqBFxIu2fXadhX8BjCuzb7aWI6SaZLATnv4S3tU6WfEGdlPcStK8ztK+dXfti4OvL
# data cCJSD6vqSPeG1tteExotg+sv6jESxRu8u+ArNVou1p2HP0dyccPaTDvHsaGvMVbwOmMLznMsAvRS
# data GcdCQHePY2xJlojvYBYxmXaC/RME2FmFRJE2xuWY1I/DTrxt4vbS6bofN246WV/Aydpoya21vefY
# data 1n6k4sCD5e8vKYalraPPJhSPpN4dKjeG00zWRZDVajKJvd3yZZUytHSyNrHErQDndR3Z6Ct1Ilj1
# data NgVt0YJYmFXbB7lZPjz5RIomKIj2ptU9j769o+T/UoejRoVJ4q2qjD/kww+FD9xomVIr45Wlw5Ke
# data fXdHgZ1YltRoqTatgE8p0jZavqj7Vk/7OJAPF07BYBNTntYlhuMMQQvqOrG3PP9oZYovrfF3tcEl
# data 8oLbKP9FrThRFGDS7tbLC2gNHtW2yWVKsw6+X3Dg/jH0XZ/mnbiFeuTLsQ/V1qzhHfeMuruxQ9jD
# data At/Aml4iZVlXnu5oauNLBWpjt81qa/w2tIq+e+BUyaylU+V3LXtFVEm2Z7zwvSRRJWlCRN0Y+3cF
# data YGlMcqxWSF1YOBO+EYIVqKH1CxbWL6guRn9DG2RNH37VJeYX5hsUKS8gDybCJPOeVOnu1/bBhWy1
# data VT78BV+PwnCe5U9AXjpGMEY3EanuAWG6G9aNG9C7adHof+hoBOJKFcrI63h+ojVt+BGcwMcXBf01
# data Yzh9x6JkEdrLUgmvMe80ex2JL+QCFLqEws4ROx48mpAf2rVi2pZIby6gU8X0giKMvWvtytJO4Ure
# data U9CCRzW0W+SVXfd2EST3sYkdccFMLtUyP8st6vVftTSCf17j+fm/j8J9RGr/PzQ69w4n3E9WQZeT
# data IhkLwf5PiGBsI/iJ1vHDW25jv2JWY9c0WmpqNKN1uhOweYHytg1j3Ziv2qjwcymQQorZpkXCd8UG
# data LTpM36xIapefuM+Lb4v7duhfTHlceyCcZOqar+Rdt9LrIu6+T5hyL/Sw6Iu2Deo2k3nXgkfqNzBa
# data ZprMu+e+wY/laW7uhRqeBWzCXXqjdjJvSzXXMOVa3Q2jOwe9wt1jha4gPESQ4VmjZ+lN66TFZK8+
# data aBTxbaCXtKrrGul7L5m4U4XkYa3nV1olir/UV62e8KzUqqtW9yL3fFqjV7UhfN7oQB3t/vzQ/rA4
# data x41U9geruwKlGaX/YFVjlR+ZzoWd81CWxH9FPq4Ve0qlm/dUu7Ya50a6b6Uzx71ocjy13EWXKeRq
# data SzMEm981lvyG5U9bT4lA26ps9YT4JsvnjUz4bPXf8PkLMfLftZ1Q1rvmd/hwBRto/0+KaNm3T4zF
# data DUw+5hpJ/JqJ8+N811oTVV2/otcuFd+24YIc1sD0KdJEWMc5Wk6ZqWOvtKkcxYv8gnnOKv8HlWy0
# data fGOi3XLCNITeAQZPtCYOPxU6TRf011Ro6FQt1mxesPAy69IEeSiZeQNWjsF3eVuH1VORFhdpmJ8E
# data 2o9bjnwJ7pTbnwzDjCcnS/KGRlQmimHv2xWSVzDehw1zLcD8/ETQEdjAmjDvxfzrAeKrtEezTFv0
# data It51C/FnaxaPDuHvQwrJJpJ478g+gqUhiywxLcOaLKgRJ7YJEGklOO+XHWQ+41HLy3iigZMvvH/k
# data 4PxqlTCbRss4E3tl47Vi/pcq5isKwCj77tN1FvSUBXypDRfepDo1Id39M9j5kMhxwhl8HTbdiP1Q
# data BfwUztixsYwNRtofZzl2BSgHTgJfEEX+pTMc8wWtQbkg8NQerS7nC93naH3bmTilVNcRq9ShhLTi
# data mDaYRjgEcqw5pKfVcxW0ZDx06DA02/WaZ4PCo6NwqxZaM3PyX3Cztuq3n7ad0T5+xmLcetuI85dE
# data /mRljL6vJ74b1cEln74XJc+vhJS8ssYemYQZ+jWJsyTQgvtacSE3TJzfXeuypdHib/AslRaKG76X
# data uO2TwOa2bQiSsx7uAy8Y2VsXrPLx+QYXJilcgr90ShYZueAmpeQqfeaQJJwsflkfBLhoE4TvOz6x
# data 1N4hW35e7zfFP6BWFxv5Fe91kG2i7w9utDLBCx+ifVAqgz9ErU2tobtsmM61gXMtbfD0uFzBCu91
# data lQ088qBo4c+X3oyUDdZ3x15JLMzhrbK+Pa2i4Qu6X9MP5HvxbOvhrlzgYZQrvcQNPtkw32MJ2j+i
# data PdnwkUcx/k7x6KObmnWplPWr0jG/gWkVRobbDL2AdAgr0nruZ1s4YQRXsMoFOuK2GxJtLffQ6r9o
# data UHGuvddcZVvmdOUGH0cvyy9N7769++S0s/qTDe95RKKH9z0itKzfcd3JBqXHkaczGPkw/VCPcLGv
# data QrBHd43y0t3dd+p9n6bUGBdjxoU6cdAIH+q1yeAifI/0nUPibly+pFCULyqcYJW8J8qnc8hg4AqX
# data hLbT9ea74h7/xFJ9R8oHl06y9lGwPgvv/+PQWGuf3Nl6twbO7WSD2ON33UA912OWnvWYqb8Inb19
# data Ar7KGPh8QBcgkWeMB4ZHcj7DI+ar6W2GrMeBB9/O8qLXh7nbJslBz013PZDdXcn7wU9SGmS8IvGJ
# data JfsOfRd4ku7r0Lcvc3ygcN4/MjBllG7/W6TJvDYFaYNicBc2FD/QLBxOGhKk8CY71hbt0/2XPsn5
# data /Yk4S8pfLuGGKF6pq/gg4EXs7jkGpZred/0DbusC+K5Zi0vbNkjk9IJIVkAECVXoQjD7f90ZmNgt
# data iwVc013Sz+/zL+1HfS5qp/SR6iZndS1RDXXt8+1VbiA38Dd9L75GT5++pzax4LPYLWexp08e5ZgV
# data xx1988MtatTD5jkL1e6l9Nnk0dAevLJsEE/90Tcig63LQjldfLc7wuedr5/i2FsRtNOy1WuL8xNZ
# data wLm7mzWXrIqBIXc/GrU6NORurkZVesnq71fY9ciDVxaeM+do4A/6hvh34D9We/KyBi/pC7zswZo5
# data +/iD/NtW+UJPk4t7DD83cZTJhfvAKll40iusgYm54WbdmzViWSL8qrGGnrybL/P7nC/iv+DhM+Oc
# data G2H42chx71klr3xT8osxNIPlsy0MFlya12hRQUsKQkWFW0a5XWaFnU1yF+nWE3yYyc3tsFcnPryB
# data uXJB8kEhfW/q3q5xFQ/FyUkt7mksevDowzEP3aeK+Q2hfSu8x8kOeUd4+dC74wJ1tjoYXv8Ty293
# data XrS/MhYljoIMyutl3p0qX+X7gK+/48KrbDun9ExoG51n5Cj+i8T5mDU8KINX6RWsUrnVf2BbwU4E
# data 8pGQ5xuoV3GnTPgsadMxjsUDeyGbBWrG9oYxtgjoR6+GUfPVBx72/ajrx6wPM/97kdvBy1aDJ2nQ
# data OauqxN/uY7Y3SLx9r9H7LrQtcHKMj/3O+sTiWY/eBwzEGDT0f2Jzw8PniaX7na7jOD+UeFCUVo77
# data Lmm3rfSqukl/yA+I/OS9OvpyPvJ8tpn5ueYHYKx7615ESgB963rzE3i8KcJrMK15TglRhUGG3sv0
# data Uob5fM2xR0c4FgM6AlgA/qZ1adB89ZQY+t46e8T6HoDHk6WmUZpl6FuqRB8ncfu+oqFdJNHRqOk0
# data fX/RTevEoBMPzKk3reMnqnHmKbEzzfEfqW9a1RtpNVRH/lL/YvX/XMXvM7m57A51NUVwyrJe/Hwm
# data yu+KVk/UiQr/6BbOm73exAwP10lMbuxdpD+q32OSiL+1XlFJ9v1iVX34i1X5+S/WvhvYK99a/V8Q
# data 5Z+HHT1vleRKr5O1vlj2DqTPxty3fR/3DdZPer1USH+N0kfftJ4+8ljdBitaaR0+4Cdr8IAnlo/v
# data tBFW9ZbgdzLzukV6obbSr9KaJszunob1idEW80d5evVjfsP/EgVwA7eFfvN4MWet8OWZH2naSn4x
# data Vnjik+IHmxa+fDnEDZ7d+ZFKZdlIxRM1a/Dh3E0aEVO4m/7JXU7iBl6O1RllgR1MbuJQk6von+Cv
# data Q/+4gRfxt9nyUtMFemlOgm2K9oMMvPIZNL3jn2Puqt4c87B5QfBfomFLHrOh3dqE1bjB5w65d0Cz
# data 40FNmGqYyLRDnDGaa+C4E2UZfNzoPWVx/JpQJc6i2xUjRbsjXB5G+cm+Yq8seSwSRdX8mbFz7HnT
# data F35tYlwe3AuT7xU3RIvR7jnKOW9SDOwQI7rOIbdDTD9RwVgp6uIMgZ/m5YZSabZSRX75YyNjpKhP
# data teFPSVvyomomulArE2J+g/8UGTMh5hPMSpx/KDRGtxHce4J90mryXvPlB/AfQT8WDKCXZU4hUjRZ
# data wv6ik2bWQc7vW6T/ghOxsktoAxN9C265becI+phe22h59fEVyLLcGMMp+XJrzgDOr9y6BrJ9aKLv
# data Xl+x5o4iSt/WjnfNr26yjLFKhHNsxMFV1b1hFZ5Yguvzq6Nq3Px+smYOiKpxBc1CKz+RBugjR5c9
# data fOtQodfYMvHAQk/bOo/T3zCKjpjhDzF38YOT82Drur1rlbRxFS0K7X7jTWtflZc6J3RPmZyHrLqJ
# data 24dbJe7vhqnLuAfNoxYO+KEDJNL9NN20tNygdg2Sdpl6eEvulXr9tcmoe65rTugJ1L2Fmz19lira
# data 8MQSXyfaAr+9UjHgJV0wT58eLW32ujXy/vUDX4WOfHj1QCXWJUc9q+t7XqGm39N/QqzRMrD5J2Mw
# data XK+R96cdok/2ZKYcN9iR5j68C+/OU9tk4Vgt533tms0nEHt8q1MMWHi/5ICtjzeb91XdtBYXk5/8
# data WH1V3yeyz7j56j4RZHO7xsRBgm7XqB3s2VqmLLcGid2uKVRybW5VKO4y9PlUtDWxBOlLvCHxSfS5
# data VuUTy/U6pmgLe0mWNtUsESN/4NwqVjZINi7urSOFPlNgi04e55gXqAZ0TYWYyUBrYX8nHeaYG3Cl
# data hGPaVc3NTNPcnAKbfL+YYxNBewKHkb8VGHyIY+NHMCY6ZPM/Py1WlOqE3b1xwL1SLb25Gqd5PrG8
# data WceU0mtXkFpY+pLtHdTnirWAe2IJqeV8yq1FnC02tJY0aydXjpKNlqVNLnw77PltuGWcHbuSLw3P
# data UlMZqXfAtVP2T/H8K5n/JJxjQ7Rfh9O+Ufi9KXhW2sY9JazHm3wANMjN3ZNvb+VMB+HHRT9a9PhU
# data g6vHpKtnG9w8QszLNG/ViEXv61jfj3XM/4Vbsr29hc8kpflP6HsRfEUJ86ddEFhXZO/x+2vUX6IO
# data EnPbNjbLbyhu/FnqgRjnpUa6C5VrClAy75bb088vb+D+ryp6gvv/4tG/6l4ofDngyg0/XuIr/Ypa
# data bqqRKC/qlkRKt24NvaCT+lDaNdxwvtE+sXSslSTubGgjnhI6ZdQpfRFstoey7Pqux+7jX+vi/lgs
# data DjP9npGr3zN6nkksevnyCZOUSwJX8iA7ld6FJZd3lvrCZ+jId7jVvSQjIlv9jfHShP/B3puHRXFs
# data DeNVvc0CsqsIqGwqiiiLW9xmmBlaXBLEJTFkAwVFJIIsEdEEUJMYlwSYLMC4axJcEJfkXpck4J7c
# data xITRaIxL1GhEGGcclGEahuU71TN6k9yb+37v+/7x+57fQ9Vzpqqr6lSdOnXq1Knu6p4s8Y7ZeRzI
# data l6ukNZUqrxocjIIN9TiY9Cjd0cuSq2mTuSpl0BCRm4OhZ2vqFkxm9zC7yf0R2hzaToUUNBdUM5uI
# data 9C+vvi547T/WlAAWb261/RmbEnZn7dZ7hkrVEqClq3lhtdo3qQnhF8Q3jWqak6pniXe/Uz1mTiX3
# data 2b9/bUZsnqZOmBVVJ0xXo1Dlw2szpTXTg2zedQ11uXwT4raoPo+ufVhbiIYi87eFZPfDE0xh+qoL
# data DZeCuoYoH50r3GIctvzczWhI19dHx9K/Gx26gzwbmwA5p2CvmNVRxK/hyanyvLqniOQ4hQclQM8y
# data zPNQh/VAOwpJr3se7BoiPVLe/fG7N51fgez4/hw2mS4l+5t3G4gVTFfMbqToWXW7YvIMFD39whED
# data K1O2HI5KNVDS8pg8sKn588QqWQMj6AQjqBBH8CUYQYpSGW5nfV9f/Qg5vn5/U0nuwUybMzOiEebf
# data TQDVBIS89mE0AsLtVRjdG4/QPZiLv+7F6ArAFwDN4xB6CFAL8zAWrpUALgDz4ToB0qdBqIJwFMCP
# data UFentb+AYPwWVWumJjQyUvs4qMTxqJte0Dy2GodlNiHG+crEqdif8HgWPV4cpUsemvrahrpR4+vR
# data MPPVatVrBoTuX7kgTI8id9lHVpNRaajfYgxZvsU4eFHXEEndIBO3HEe21qMhj65tMQ5c3mE6u7y3
# data qTiBWAOu+l18V2jkNRQaCnn9H+dNIXkS/SBecpNo1a5Q03WwLjSwGwv2e+YNDdeUKp8OshXcMJ0/
# data 0zDl/TMN0547I4wvEjVLXLu18rDYZlRXaJv+ItDCAi3cIms9sVzG89fB/v89v89sdel8K+aB4vF3
# data x8YAf2p3gx0KsB1gfZXjmVxwxNPv7B8+9XViXY7bym8DW5xTs0DLUOAMoyUr4EWhUnwbyecA8peJ
# data eo7QWXdvOn+xITHoXAMVdFFYH8CWXhTWLGm3PnsPbNZ2toLj8w8di5Hq9xukVJJBRh+0fF2QDbsA
# data +VVYA4PQR0wZW9JhfdDFlq85sJ9/h/cy065ME+bsp6i6rKoOFMBVjuCPQVtb7x2tl021vx1Fxq1Y
# data pOd2/Sv8bXIGISwCO0N/RjyF0FyQj2IjGvs3E0qoMzrnFxtlU/ab1ORceVqdkSZnvBNuGCOmmD8n
# data J7lHmXakvb3/NdPttJ6m0/m5ppMJC0w784dMHWgKTlsM9ihddc6IE3CTN0M1OUteM0kSRpv4/A1G
# data Cup1zactpsxzRpRAW5qz95smpY02DcznTKfTDpgmQRkmf6nprYRRpgVp54x0wgYjS9oXzzqbHWed
# data S40obQDgsKZP8xeY3syfbfok/9f7OP+oKtuI8y8AVorp7bTnTG+lkfP1Maa38m8BZjLk/ayX7Dd/
# data Sc6FJ4+1nwO6MC3MyKzbs9/+pg99aGsq6KtlN4Txq7yqb6XeEMbsEDQyGzLbrKUPvp1C824BZPfT
# data BrP95YbjjnNz5IwFWdk199h+7BXkH7r/y/vMOvu+5ilIT214S/W6nmjyXo0oxKQ/OjWeJ3cbyG6o
# data nTw/D7mjr54q00qLO6zuNvJ8k+N78IsOvW8cuu59Y7quw8rZVvFr+R8bKGynZdqD3VNmBXDFhJZz
# data DcxR4KxugxGtgzWi4ePJuilFT+haprFZhQfkecYUkZbABnKv4HzDxlgUhAKJNkRBHdavO1HI9rqy
# data OE2Lf/INIXHliD43hBdLY0DLFmgE0Phn2raqDkSXXCE1knpssN9m+2Vc9do7mA+EFRLW9HscP+eI
# data 95NVjoVVLrXYBnvEohi6jvS9rGEJ7LzlVe3W9xtIPYOC7E/3qDblsddFK4E8Z2bI3I4gz4LPd+bF
# data oQF5k3Fggcbrg2UaieX7TFgL71Wqulqeria9uCnGJ1VLLN9l2qwfPqhUhV7xKmu3Prw3vp60OOce
# data aqqkexho2NoXpZMUeSexQ4dVJ08dwnvsg7UtqicvjaLPqQWps1pg/Ibwn6ss+pBU78Qhy3yWHKon
# data b8varJ2m1+u9yijYJXo0PDvZq4zw9OYDr/KfwEqxWS+ZfhKtmrvAAdL6wXtoWFdL+z7y7HqF7SfH
# data 7k1T95MQDPa2Sj/p6dc1k8STLShkwhU0MCYW9holeZpWDelDXDOfJeFRgKzJG6y8ifdGH1BMHsOT
# data Fl82gY6uGz/VPpNDguKaC2dUJH1iacuCffq8ChV6+H5h/9gIGJuJpv0W9Ap6+E6h8mHKXOXD+fOK
# data VWtqaH4YrPXapKSbMfxX9ZX8F/Whk/2DAsUVXQnW/5E62FsNlA9yJ9bRuB1N4UgWIv1ZHlql/2cb
# data n17+tF7mKxm845rExkVBGa7e8exLmfc6Rmgp1uwBW/JTjJ4bjdAbAH0BbpNvzwD8DeIbITz6if3Z
# data wqldGFUC9IW06RB+OBIh8z9olPwx2J0QnwFhIIQhEJp2YnR+BELQ65nfCN7h/tDPtx6QVWvSvrhm
# data ZTS5TjfR/PQjyrgAXjmFnHeVWK6BXFwBvs2qI/mNxvC7IF0z8+vJiFyvQwMP8gf40XylQUKxhknO
# data B2FHDSsMEnfTc1HAhT6sQU1vjAnXoyCbde2DdqtfB9lvchfcwPbiQOeuFO+gSCzmBYdjrl5Gww7V
# data oaBInpxTtlmzHkS3TJuJ+TJV5c8+sXBtJCNRphpT4833mQojlLFccxhaQollSR/Vwy7X8L3tXXwW
# data 1qXaCH8eDzgrfBFvs1LQJxSyRd9jSgAvsdzMzAdJyDJxPOnPSiMaVtB8tiqEPyuciv8y5cRv5F25
# data pTiH8L+tqytxB0Ydpq4uch5Vwsc/7Qy7PlihkM36rnHPqzOPPT35Iuz0ybun4UHnfbarAs5fFPYG
# data zD3i0+egRamQXga+Rp4Wvo644HMcSuxQuZ9X2ddb2AnCrLh/CTQmCs2q67ImgEW4uI6kzjWOfXrs
# data M69r3iAtSZmb0TwL+3+bVfngovA1zO/n9JeE8B2k3d0Gmt6hMl2A9JKn+BvC4cLdBhn3iUrQhNQM
# data 5KWGySiukXdKEOvc7isxOGElPwNoTzDKDAzoW5t1p4nUAxS6+2n2vHpa+FHpeQR6EPHCET9xx2qG
# data 0vwDRuxx5X3s3+/mReG7CPtpKrM6rvlD9UZVwwWPJ2XDHWVL73dZm9rtz1mYm3aOrblvP237Msju
# data le0Y+UHYAnK5GuLnz9IoB+KxANqp5IwyWVlcYR0MM1LrqiyFT6/aX8j/nFqictK/kE6FSvXLUA9I
# data pWGdoMg6ERdWf0PwPgga2R8NIPg2GOUZpi3GN9a68IN5XPylyk2PBiOzsXAyoiq7rL267NT9oZb3
# data rgoaf2oIa6PMOTDT4xqVtLRGrRnT6lbrVZPIH2ql0HmhLsJwZItx/nIctF348fh24RLeLlyG8AqE
# data 1yD8BcKbEP6KT0DZlcb85TeENSUA21o1bZqKmweFyxGAGXFQuALhJQivQXgZwl8gvALhTQivQfgr
# data hCTNXtvVel9nqlLdSKnJe3AyS2MWMhS5HDbV55M9/VcmNLbFhKZYTdIhZhPjM8hE3k2SjB1kChoS
# data 2UqNIzjkvbmDrVQ4B/GDrZwShR423Z0yyLQqAVKmHGyVKzmT2xTBdDfNbIpJ0JiS8jWmwITDpjNp
# data o0yf+HCmnQm86dcEYqHsrTGbkqGUOm2pqQisjTNgwbwFFswOsBVWAkggbTXAJ/kd0CZYoGPJijb4
# data iif5vep7cJhAjSN3E/rW4YgDlsJXJHqYxfFd1qni6jKyGgVcaciPxGW+3ryBov4B8Z8B0BBF8+vV
# data eCwe+Y1wP6CneAeiuH5SS1f2pXp26o/12L+3411Xx7+kjCZ7bTPovb8B5AAEAvjvxI7zywz/9n7v
# data I8jffg54VSoeh0Otl+nUaseT4abLakgDyjPun98L8/YS2BXjDlxqSI/0VNP6duu1zjMN6fiTqYGp
# data yzU/p6LBSvPmwm2pVxKfT94euyM1T8OnH1L9oK9rWBGRnOrbh5yIrIV4nSBEiG/5w47Ly6UoFeao
# data tNrPxUZ17jNg550xITU7+Y0x0rrRrZRzyBE8bGnd31vJp5mz696N7aPZqMrTFCVm6qGsJE+VF712
# data 8jLNcUHAt3xQCTJ3Ft4Q/E5kq9s1RO9i7TVhjvhFgfuFXv75k68Je4vK+Qp+unqrDUsOy+ji6Idr
# data wlVqumyrjXsjrvnrxO02HPCpDcXENZb4XmsoCGDfR1uQzWX6Zv5aw8oYqviawFAb+d4a5iOi/5+r
# data OyLeEVok7hr3Fn0lXqWKVwx1VLyaL+5yCgLs947miVcrY+aK3HSLJHcrPyjEQWcgPra+RFXQPKY6
# data sR5HTdK8DqNZXI+CSuvHtlLffmdbH0NG+7kYq57egiPeU3nq2fL1Kqo814Cx+wUcTs4sFPXTw94w
# data 1oClcOWCApphf4MG4Ei4kn9Sj/wf1TNbjqrG6O1Uq/5AtfIPVE/4A9XjHFSPFW2s9gBtTEHLnX0X
# data BLfAsUcugP5EFSctyqhDhpWuo89HitbFBWENOgn5dh3z/V1tDPcz3iIxqOVRGviVVNTbaRj0BxoG
# data /IGGwN/RcLzOH66+qL8krM4cfuQS1G6zxjaeEdZkXm9AbqL8xs39DfuX30U15NwBOeuUDHo1FmAE
# data wLVtGH0HcBggFmAswFCAfgC9AEq3gh4GeA0gFSARYCyACwACeLgFozsAmZ+7wKypstQ+vXq/8kB0
# data i5BVohojvhdS+zSzP/PLA2A1Wc8zVX6TI/mQPgM1vtOI3RXYuEITyn/cJKU+bnLGMYLzi+QrCWAt
# data vhojSNNt1vmNswVmPK2+ou9hQbNJnttIcqJxMKxQ28He/15P0mzWCsNgvssa0Hm2ftuaHcskwSiV
# data Ka4SvNw2CL3CT9Xz0I8QoNH6eW8+oZ8fz/HRLdbsHnyFigIKadi1eMeS91DywFqztK1WNeuHHyBn
# data JsUTPMqS+tt9K6XKxrdQ3MMujyoB+V+Rqxrf9FCalWiDQPsH8FekGwQKvYBTebW5P71BYPw3CGx4
# data e9AGgQvvsmZ1nQPd8xnhl6VwOgoqFKRjMieJZ42GvMOTHVKVpejpdft78U7aHpYiNd2USFPFvqmc
# data Nvg6YMx6H8p3hfbTI0vtdGl4u5VurT3wo8B4x4LN/VwrI57MWNnBaD5TIfPOwtt+h1TSK7CKY5Jv
# data FNwOkK9ilBVSZSggusU5EA2wWU80RvWntZSOthS+QOtkBlaySSW/OpLndH0TyYgVPe30ZJc1huyi
# data BBQSW3cV2iRXfVsLefL0nJF3WPkOqQExZMYPqQvts1k1/Cq5s5XlO5PHpW3e0bwbz2qZUkIzU4F5
# data 8nwqrIPVYY2TBpdf8VurmnCVSLRXHRo6SV9TLzHI6TF8Hx5r263Fwpoj4vNVi1sGU0frWMMUSqsy
# data Xutx5BNVBFiC3wrMGDxyS/0Y8X7TbgOS4rIOa2c7a5BTSg2loSM/VP1yfbrmKZHmhQLURUmPlPKX
# data 6mfxgLumlN9R3wp5DLSVAP07X0daY3RHm+Su2/R/q0cDgC80C1x6XmD9gVMz2bKTgjQktA9X4ZnI
# data 6mYnXs2jzbV0bahXDRWEg7SJpBVOdxny2LKX8jjd6UfR7Okmhu2b1G6dBDlzkpx0U4+wZX/gb1y7
# data Nfkwq2PGM1GMNkSLggZr7yBWN+R9rYALvc3Ylda7BYTAPuloFx1W0Bxe/fUj5Pn1o1pZuYbVhVTJ
# data DJNluryTj4roPgZaZj9VvAtirM5OnURbGyq+WSOPM1Nyb7NUisx3C2UBcY1T5MSifK9L3iTBHE/i
# data 73RJeDKScebelFcNEyQLkoM8bgYbZdroc4Lz/uUa2tKWTdlkUSGBzloIH8mAXqyV6JwDQvjaUGmN
# data AnZs87uwThawR3Bz8mwrfBQCY2mzvthVeHCP4OG031JcAAqjUBpA2ovvkpevE3o5kfjUrlUHpdpe
# data gXsEr3E4wFkXwq8T+oSiwG8F53HrBJ9Qm3VsF7nju7WQEnGjul5pK2xdJ/TWEW2ZW4fF1JAuSUDt
# data wXVCP98jTRT0owuvE7yd1gn9fXvpUUiWXhoIeaE3hMKBgwJkunwNZQnN8tEMMpsl0E4otOikYKE1
# data X0UPuVgf6qKBU8o+JN7WSQesEwJEapvFeKAYN3WuE4Kc4hrLA2Tm/tQ6wdf3m0ca93VCX6jPz5fw
# data 82UHdT93EpoxYAZD/5ya/Jxs1h86ybVMrOmbzrOP6Mh1gtxJAXQ7hR4FeSxonl49eBPWhWp0PGM4
# data Q+tilNcpHQok8rgKpHHQXXmTFBPs3Z2TeP82eUtfsHZ3DiDtynTeNVL/fI20hvOnLMuz+gX4aNbU
# data u0J7vZ0IX8Tx72QCisTRXyv2qZ+YurqzC+L9oZS/b0m9VHfI0lYwwvE+FZZtqkfDvri6V3X0KqVL
# data qN7PJ/sSau64XRBQGaV7JmaXgcO0pXZmZc3XvHNUD22Psk+b/GkV769AgytrlN6Y9+bbrAMfDO7H
# data 6A7XSCICeaVGo6ENt3Cb1ecBCnwmJm5PXOMp5keQZk8+7qPppfHvB2j9rk/XxW+URN2R/izdabjA
# data fGZBBUUPW4vQUPyovUjUZTNPCiiWxIietFkPdwbo1Gpv/sPfbgjvj3AuBfl96DVvkLZHy2HYnxTP
# data QAHe0Nfx97gK53JaV5qKS3u0xKo8S2nLipm4wi/KvVgO8u2inaL2C5ii9iq93uAZINfISqkmFwbr
# data XCq0KnurjHboNa3gNCZht6TU0+zmisyfrZbpeljenC0diYK1Qo9C3XIUKjXQTlBDJHnnjR40U6C2
# data ftxyP5s8PT/ZgAN9Emmoa8ezfqN2xCDzuVU+AlMcxaPAj27H7R4hyP0G5Mm3zEh9H+pa692z1EvA
# data Q5smH2xb+XCEwKUv08yQ4YdDp6MwsCgi/QbAHoWSlP6ajyOlpUxFqSAL8ZQom8YURWhC95QIhQNK
# data pJSZpvpkPp9ZkXklk7wZN7wqdI/rB24wkz0Fp8R3D4CeoJH5+aJI8S3UNut0Ezk5PVozEvY9sVJy
# data grpBjwJ3Z6ZlDskckIfCkDmjSKq7u8w//2QTTSflb1a6bilTliuBzvEtB2sPfnNwnKZ/Hh1JR+1W
# data jdbQAr3CU6BWSCBGQQyvcIUYXmG8yui8BMZ5i/FzOeEnbb5J72hKlCxXLY+uNahh9SyCvW57Bw2l
# data 8AqzSZlGWwzPDtf4jUIDvlQpzaqi6Zviyt1KUJjb5sH84ZqGvrMEl/ESLWuWsN+6cSBfTIR72QhB
# data OrTlRXeBHn/DuDHf433awAW5C1Q6Z6AHugO9TAldTtIqnsEWwwt7lG9opBPIXOUeeiV5l6Ah6FF4
# data 0fvPnIDVZNByt/A3NBlmiQvXMseZa0nl0HBpzWd8P1c/gcucKJH9KDHT0n746yZ/qbPhJ8nANmlL
# data zUsSs4RzKz+kHKZhNr3q07OcnsAZTrO7VLUPtSvxWGf9dcGv0FvAoTNAU69d+RJ/Dq4t93H+Hn4C
# data 53QRhZI7I3GNavqzmgOmBfn7AZCRyV/2l3l0/p9rfeUPtX75l5hUfutf5uH864Jb4UgehRU+jFjJ
# data NUklTLlbeIcUG37CTImLjU1ZXs/oYBTn9DS7sZI6F13ffnFmZxokdMCw6JfUNwSvbaG72zRyy8G0
# data ODNN9IoUVm7aU5Dtj+bDebdSV22b1cP0PEjfCKNbhZNNKrjqKEHmJmvqeupIU5eiQc+M/JtByt24
# data KNFlmF2loRqJtuyuW4UvzCxiU8j1kXy8KL1TTCQ2BmK8qeIu0Yx/d7xr2vWUrE3eSmqky+J5D1ip
# data JO0eutgYWNH5rsB7s9pm4ajNKvO1grs78lGoorl6n/fUHk1n8BByF97y+TyQlwwcCRLsJB8SrpFm
# data tug33XXV7TfNl895CY+U6sqUNuvO9k/uY/m+u7BPiyE7z8bBCPkAjAhBaMgghGYMRKg5GKFLAGVB
# data CP0SiJDHlt5Qs8dHrXm34qQlBbAv4J0nar5oPQiaLO9ku8bZ8Az+UHh42rXkC/Gcx9rCG8YLCVsA
# data JFve4m0wroC/SPLREmmvkhKVC19Z04tHhjPItfwXlzgzK41o7ZWIhtU+vFwY1zgwZCnvAmtI7xK6
# data TfqoUsOZXVnXMKXZt+i7Jn8XZ4NUxpR/zQe1uXS6NLmydJvzI8LBwoffFDLlsiapvDAsrvEKjPsV
# data DDNBzpTIbdIy9Ogk7DbrSls1MsO7Mpnl/MJyIwIOdplQ2t8ByNdSKmvMJh5iA/PRhN7lRC4+Bbor
# data NaPc9yjfUx0DiXUr/oqPESXsNrQlbZJyh1VxjZdYbLhE2uKYEs7Gvvm+vlf5DB80pMA6Yp+0HD8l
# data LcERBc3LqwfflTz0WiApXy3yA0ZqnaQkrnGOtDiG/zM/ZI/58Tnhx2DnJqkz3SZ7tEvkxZlHdK+4
# data xgv5bJObC5qwzyAnJ+sGSAzvuuxRPg368MKyzdA3DnL3GWT90ETIHUhoH2QalE9KkZk+kneG2UTK
# data kVRnmD2kVxugVzBzXBJhT/0L9OoXmDnQL4xh9hzQbzdIKdKrb6oe96pMX/MbGaMYoEsidS0HvSIJ
# data apNYPzXclUS09k7sWQ+93CNvk7ZVNkml6kY5Pbj+c0thxmc1cY2nXfbxLmaFPK7xGdnhmhvGyVNk
# data ZqWsEmKxU3YbZHKJyW33MMj/XiOYzqbJDTIMKT7e5XGN+/odNp3Nx9CTt0xvk7s/ZATzedOANM70
# data Vv4vRjdxDAXTHTF0riccGVTOOvhB8Oz9fjtfXt8HpHKfUjohSu1ZTzj8NOmJzLX8G5A0ImH7DHdd
# data Ilr7JY4hJQ0ubWyndIK60YVeUA+6a3k1YI5Tn/7NRec3omcFjnLRuuumw2rtNs9dK9cNipJro+5Q
# data kVNifK9cgBYtJmV+k8mtTaK/APyWRj2+NtbRAf6gC+QGstcKiaINRXibpSA+Whg6jTO8w+ERE+48
# data 9e68iXt271a4Of4ANQvmpEs4QocDkPhVvR51sHbnXmxAQVrV4RpPfneqPTzdgKNCExnd8Eq6/A2V
# data FlZexvL6TDpqp2ES42GWUjsMEtpJ41VDD0ADUMB0gTFgA+OMI+7G7K3Zy3sKXO17KlgJv23Sg6UQ
# data gYbcEMaXwPos2WKctvblOTCbdLKW1TKuqWvUISF4q3ONMkgSJNXSOjnY97Tl9TkSnbSJktKWkYt6
# data CfiVV49IdMRmk22mW8rGTpjqN2q5RqYlz5bl2pBbjI4OGMMDX+NAS4dQZn9KXtpmrXRwRV7xmC/x
# data wlC/Iyr1Faluo0p5ntGhITD+ctI3L5jBsWlkHfaUBFyUGU5RpeKXhnD+fNOnAG+nJfBOFrckJ8Ob
# data bKlD9slXkw4CEFn5QEVB2SZ9ZB4e7WRY6bSzPtFPKUVtcrPNKmvzNw2Ue8H+pxe0Mj8fWiGQdrEe
# data DblbN5ifA5abd9utemIjJIau1UNPm92WQM8TbVbntpWw337EfK5I64dQCEAgAKPrJbhNI3Sj8TBH
# data g088qqVPPEIenhqmIhnRBjVdKshDTjwqojw1m/otUi2K3t0Uy25U9gIbgtyLensVtJAYG/Ss4LeC
# data aeoag2wyM2pZEU7bGETrTnpLtL0E1/GScjqqv4bYcuYZfpG9wcog99hiV9E6SRmkxftFzPABLjfM
# data FHda6NErqyigvHhBL8F9vcQmG51+QF4RJFpdVEs7ZbM+2xYbBC3MDia/S081+cNem3JVmpNXeY/s
# data 0XRPOnyPRCvVftzkTUvK+vCxgS6wauY1uOiO8ZImb2cf/qqAEOzb3ZyapE63Y+gTnnyzfjAvLUvg
# data O61/E9gmb5zAVzaFoE5rtUC+F1PZFAzxXULw6NiRePx5/UxebnFL9OHpplhMRlYaSb6RpYJYiapF
# data Xxy1SmUWT2D7jargsW5qjMI6tRr2J4NuCMrbZGb6gXR2am4YTyfQlorpW4ynEvzCbxhPTYHYlOF7
# data bhhPjt0CAOEQRot1x1TokRPwKq45c65fefRDDQs8m+kXRfYLLg00j8twRR9tIaaakEpejMc6lcUj
# data CWhyFSUrpSs8ecoyYlaoRgo1wVjN9RuBx1E2ejatwxUGGJ91fj7aDDOmZ6r7aycGzVQHa1XwG6R9
# data A34DwdL31u6AuTEA9rxvzpRG+Wt3tLRn99JKdTtbnOficlnZTCF2/CnBHC7R2WPN4VLdDkv5PN/U
# data U4IAqY/j7ZA+U9CQshESR6w5Aso+PKUWy0Lq43h7hM3KtOHy6w2yIE8NtDTDm+8HdkhbKy7faUma
# data O4bsNlvlOnIVP3ecpq+W7FkMrQN00rKdMHp0y9BAqa5nMfIvHucJ9rtv8djK4nEe2kCdizZI56oN
# data 1rlpfXTukOOlHVjcR+dftrXlfmbv4p4gjW8shnWqlm66KfcALU5bChah1Fv8cUFAXmUzjK4JKPW4
# data 0I56likhRNhLDBnsKYYC9hDDdrhGqdJED/iNTRxYNn5MId8G87vzPk4bCPM9BTQBa/ok/1HMszDj
# data d0HOPQCjuLrTlsWLZxhdQDLM+R7GHmmFPG3JWATYaYCdDxZDwgDA5By12GsYbWLFWsrs3+0Ta/vN
# data UdvLiz2MztCPMfkzjE4JpLZXFj2mhdT2r/T8p9qeAdrkQFse0CYTaYv7X9A2EWiTAm0b02YYJSJt
# data ikXuNx8xIxXV1VMn9nxwcqK1iFL8uE6u+LKpj+Kn5PmKg74IcQD/8x4Mgx5w0IMv0jyMrNiD4f+L
# data HvSDHjDQg2vQA1rsQf//EXdnGCmgyQVqw1BbeyptcV0oOKja+Ceqvn9Sz17ILXbUc1Osp1eZMtLt
# data KbdxxUYst1lnCbJN7psrZ/Yus19PE9zgqlcZ+eKczRojuG/KE/PI1UThsJhDQ3wM4Lk68Mh1uODi
# data wKPgarDg6sAjV4GA17PMZ1NseM9ir7LYcK9iz7LYMZ7FHvDrUexb5jbGt9i9LETTf5N7sRuEPpvc
# data il3Fa9ficD5E4wJlzOEFzdH7vHWMBeXIK6gob20/Xd8tnrAu99H1hj0Fyu4DGkcaJYUZK42SaL11
# data HqEFzV9WYR2GdWRZEaXrYYmZQZV7RxLtii218TMEqZMaoFzVqufIWjLXqVyXCnrP00nL6l7I85G8
# data YZlb7azDUc5aHDqxubC605pQgw2rXC4jqsnZWVrsYljllMk3AVed4Xqakct/N8YMV9OMbL5NDJn8
# data B3ppOVkj6dGUYRW1RFNyJ87cX6q7I6voA2uDv4Rq+QL58ICVsATWBnKGqM4oAYvwk/wFpo/BWhyY
# data 38s0IH871PaR6jiMY4NeCmtobNTyOx9MrmyiUV0TksaZY6llmlhyJ7elHQeRNdAm9XgKdP+FzqN3
# data aPF88hbjmiE7LO3zmfJIfoclLcelZX3PHZYvUzlL8cL3od5LAExE7CjnkSCTPgykxo7fGgPxtKUm
# data 7DPaFJ3f00j7LDW9lUaeTPY0UkAjFr/UOMq0Le010600DHLZE2A+lDkOfVhqGiR+HfS40TWNlDtu
# data 7J1/Vj96FwreYpzv425k5HhEPOyymaHxICW4yR/HG2U+8aBR3Y2u+e5Gl7Xxxh5rR0HNr0ELS02J
# data QIV/fp5pgXyMadDaPFMtxAvXZoK0LzFtlY8y3ZO/ZqqEctK1o02x+YmmjyGtsuI107200WB3jzIl
# data rp1v+hiodKsYBByNBo33mikgbZTJP403nc6fZNoJ12/5kPgo0/y0JNNqn4EmnBZtdPXJNEl8MOiy
# data JNMOn2ijiw/QAJxYk59kWuWzwLQd6uoB6U75maZJ+eSLodFGef67eqY8XmCmeiVSluIsPfS9BHql
# data N3qnlYA+Gw2zkZwvo4yjIF0CcQ7iwRB3E2cqecqrMnrkV6iu6TcZn8n35K8beZAy7Dxq4xdNHq5q
# data qJmUm1hxUljvv8o4Mv+k0T2/oNmlGo9GYHd0WS3HQN7j/cqIReAd0WqVG9ffzWjuyvbTBGiUD7u8
# data ZuzpURbI99G0Wjvvd1rbv0Q1uRM+VfzABSvf6mk/g4YCyFOpsqfJs4+S/T0sv87uYYl49uMWZ/9W
# data 60RTFO+fSgcmpdIn/fm8ycugnof3yXn6DD0OpAJgd4Zs1vsdVIizngtqevbhi2iw5CqOUjWe8pKH
# data tug/sxQO9xSfcZU97S4+Kf7Mgl4ZxJMzLug5HEi+oWezftdxWHVfH+xDvrvPPmyeeUNYUdLDoklF
# data Aypbgie1alYJ0jko7HU9wR15wTsQgV3eajUbe1hKpvfYI9kdwaNSr/BAntZ2Wu+0/eR4m+/k9e0x
# data xy+jEOWjNYWVFvXc1tQTDcjtSGpJ4tiF9JDP9LSOqewDVt5HAgqpqttpkDOcQY7Jt4NarQPvn6mX
# data Bh+uJ88yr6QePHRBMOO45vwVF4Rm91B+q83ZxdmGb7Vaa40s78SPnExOsaz2DzykF9b4yw/pG4IC
# data ZvicsqCE8D6lMSE1pbyy5XBklffQKeR9KnLi2ctjgyqe10aPqMGBKNBmndqxMobRvF+DBuAB79SH
# data 8hfrA0mdDQM81qp+vowDL9ejoSv1/Z4m702Qb5EXNM+ubkwlz/Tjqy/aaVtyUWhOCuLJ02ls45a0
# data khM/LYejar0vNngFkefnxary6KHiKc3R9SjsLf3PDSsiPdUr9Uctha8UWAuqQ2FPoHaH/cBqjHav
# data wmg1wByAcAC/Vfbn/sHA+wvk/QD55MoLwKdhxhvC+tGzeD2/XHNO8Np6Dnh/Tgjfeq7Bdfc5wR9C
# data Dwj9IM0NQAqgAWC2yrQy3RWgX13n4OxS4Gw8Ctpqk2CJjXVvtXoYKbCX9xwiTy9G6ElPznvfAKub
# data 9IScDPaiV0J/7PzzrbI/L6lsf6GRoQP10pC++htCey9afH++1VpmiD2wSUgP7woN0G8SXg2nzXfp
# data X0N99b6VXdY3OmeKcunOn63HgT/X44qf6t0OkOfdsUduCF+Msn/Z/vlGmm7W47J79dIQM+C1Wd/o
# data IN+qa/z5hrCxl98+3yYpHWdmQDtvhX1EOC/XamCknbSt1gQDSHOv/W2FzUzgMg15Ky1Z1mqdDqnp
# data JFUgqeF8XOMc71arxkB6O6gOhXylR0OTxbfzk/RIN/WYR4UMWtCqDurdddEt1jxJxfWGKR9u9EYV
# data AXz8FrDry4pVSvOLq3Ux28i7AFJKp45RmhesJrvbCTfR0IliXeP05D34xauRDoVuqMPwu1Y/RYcD
# data XLRTwfqN1/XUgh29yddA05zWSTeMvy6EFxOJ7UG+d6AlXya93iCPxCXSMrpc5uNatkaFHpauQhUf
# data qgqa51cT2gua51ZzFXU+7dYyGzmN8kI1DsLaNb8esyCFomUW+XJYCg58nn9DQ+Z9nW1VTEHz5OrJ
# data G9FwpfmnlWhoQbOq+lxD30X9994QZqX0rQqENe4NTQSscHe67P8YEQCzndyzvNZFTt+FQo3hPYPE
# data /y5ps54XywRUB28h/zfQtzpo84cCKjzchF0VLb2gpLTngCr7tzDbrF+IZZ2qY/YO2v3BPRqtBvDn
# data bwj3vEhulZjbvi9E5xRa0CLsuyH86MUEDipbppGGt1ozG0nbxn2P8UBOvAY/qfk9EfcXwKn0Ct0d
# data wpPT+W3W1WLqhX10RekTrPVeYQ7Kc8XcU/uG6XpoJdBizb4w2J94922zTmnH0Nbf95Hx86rx8nf2
# data p/tuUXU179sXDnjj2icXE8xP911vCMWnGhC+IYz3inLUOkV8ItinaAT0QvmwZ1FUBV1KgcZus/Zv
# data t78r71TkBm14tx+2FCrYYkXLqn3+R5zHHTZogWOv7wutitk7cl8k/7ifrZPt9fbrInL0cdHj9ObJ
# data kY6+u4v9SNwXZ5bKR+mkYl+eF+sZ/YTLDY5abOJ5pSn7xmyWDCto4Z9w89fJTznobxRLPLVv7BbJ
# data 8IKWkdDHAZiUuDp5nKPEz2KJkH3jda7QUvC+cRXOpR55eIiipd++keWuJVLo3S7b6HJULO3rVtJm
# data 3WF7aiNX7A+pm214CMsrzTFFvQFTss8ryFNL5oWiGe+T6uL5HcCnVuvle0i3SqVosVZxYt6jqo+n
# data SCd+YqPmHjKcBx4ZqsgbJ/eqpIrPDT/B9e0qT510hHOZt4YxnKbbrItsUtg3U3w/vi/fhyd31eba
# data JDxp/2Xb6+KpJmKzVcasMGDnruZTVaipa/wXFpRR0/xVVb0NjZKWSUesVv2qJ5r+8yo0WFoTAzNm
# data fxXR9ztsmEFBoOujW60rGj+aQr4sAytL5CpVlgEj8m2u2z5JBopStpx2X6ci7+DUNGuraB1X4Rzl
# data qXUVbWikA41dKLfRj1y1bpDipnUOSlA7l7rohu9dNTmQl0aFaXvolmnCKqXjhmnbrAEivzOrwit8
# data hxS0pFcN1/XJR4MLmhdUPS+G86qWTo6o8hvrz4eD1A/h/aKGAxYnYs2uIiM8YY+cpwevglhBy7Qq
# data DBz5uY3MJr6KiWDGTijx5ieW0gGK3W3WOvE/YsZWKXUUjNCoKkVFSV7/wYqWiKrovXQkE6AoVVTC
# data mj9OCS0cFcsGV6l0zlDWvyq6wj1PCfT4VvWIZAOiS/159e4e41RQ8mOxpGuVZhMOK2hxqlKXR0yV
# data 59VJTyo9zZhm9ORNIlRFhU2scwtTtNj2DuGnVbZaE+/hoHht9NTpHzz+p5ZW69hGHIDARvJvGD+V
# data 4cnpI/t/2NzaG7MHsHZ5w/qoueez+1xDH7bPLn+4yhH1hn7v0/wuXq4DPevkpAP9yuTdIWdF5t91
# data Dvrirq/vXAOmgusn51FmCRWv/VbW00aNPP7oJD3lA+ewqVqF9cBectZO0VK1d7KkoHn33p9g3d6z
# data e/duf4T8V67EqBdAiQtCu4swGgShC0BHD4QWbcfoV2eEjgNUABQBpAHEAUwEGADwoxOkA6QDxJD/
# data QgVwAuhcgdEnMoRyASqWY7QSAA1VNC/aS+YMjD/o660rJ4DunrBIsU/QkO/3kudJMvHrJnP2Ru+2
# data X+MOwoHpezdNVu8OF2cw+daKonnSXo2O6Ar1XvWWMTA7fmjdCmvKeKh1+soYKDmCFzTRgH9LLB2+
# data l9/sBDpjqFgvmVUX20m9wXvH8KuntFn3t8ZsxLxcSXJ2tx6EtYfmC5p77g0UNYP73hVTlA9xAKVc
# data C23I95LZ+FErVcyImrG0NUHiURx80RXqb9/jNoiqIHPPuufkoxIPsy8Fa7ykVFJ+8pFrIImffPRM
# data kFxDmxmaibzgzWj78IL1KxMl6ozre273cdfK6p0HXRNPrD2nJ7ri/B5U/o7vLtDg5/bQZWhQm/X5
# data 1qNNUleGxzyrp8tceSa8zRrXyvAbVUth9nY1H9nDVWxX9ag4Gt3VfGjPTR+btVHUslV7svv0gh0s
# data Cn1J76mjDW8B9VGtNM9VuPv2qJhrkFDl4qzvai7bcx0szt5al7IOq4s4Iu/t6a3Do257+/G9dJOa
# data kGSz6ooe68byOAprad1MDa0N4p3uKMlTgFZcvkblWkdoz3lCe8Yektcu4PIile5Cl3XBMWkTA+0/
# data ElheKvLRJJB164U90iZn6a4mZxnBnyXibwDexO0hHFE0v1F9pZ7VfVwvJWMoEO13KkbRotzDbNpj
# data oJ0TYwZrFC1P7aE1OLLLuuGYPz8Wyh0XInhaPNNV2c7o/DSkP4OgHSztsq46Ru57J4i2wTP7uqy+
# data x1AN+Tdl28MuVChB6CWAUQCClfpKsAoAK2pcPqM/p3fPEBhfXCpYK0wU+dKVgd6fOcnls6WfM7xk
# data 85gj4hcjeHLaLVNJctAwS51gnf9ANgXz5DuggvWekXwvpLFOCvYJqec1E/lSu2A9+uBXmJ9rsP1/
# data Tcl/mhJ6JiCElABOjtDNEQ50hCMdIe0IOUfo5QhdHGEPRzjAEXo4whBHSDlCb0coc4RyR/jYDcge
# data njnv1bCM3JzM3Jxh5L/YUWZ60rKwrJQluSnZOchfJoeE3AVjk19dmJeShQakpyf7D8j1D/cPh4x/
# data YuYuTk7JyspdnD1sccrSf5uBHnyxHt0uXAuwDg0nf0U+fGnSopSlGVnJwzPmz184b2FS+it5C5My
# data khai4TmvZg5PzwsfFbY4KWfhaylhpCR6XMpfrD87B4gNm58xLzc7DOoA2vwhKdMfuuQPVOb620kl
# data kCxH5G/jc+3E2aMoI2vhgoWLHcGwAbmka7kobMn87JnTUFjYq0l5wITkhVnZcDEvY/H8hQtQGEQz
# data szJyMtCE1JyczOzHl/aC9nKLU+blhJH/nYf+O6oR/4U+LMOen7NwcW5KWFIOsCDlteGLc9PT0fDc
# data 7KzhcxcuHj4vNyv9CYftfciVo6yU7Fyo4El6fq7YI0f3HD9y9JjRpLmFixf8fgzSybCStrMy0u0X
# data v8vMWThvUQoM9B+GM2nevJTMnJRkkWF2hhI+iu3n/tuSMBnHozuHCxUoBH4HQ6AYi9IzcpMXp2Tb
# data +f74AiVnJQHj/znG2ZC4MGPxsIyli2EUSd1kuMOScx2EZqVkpi+zjzT0mnAm988S8LvrlPnzYQiy
# data /1WGHCI9jPAzPYdIS1IWEC5H6ZCLknKTF85NTxEpdcT/xGKx5yJSbiZKmgd1JuWkoNSlY8PR4oyc
# data hfOXvZaR/qSTYdDDaXPCR70yLW625pmYmTNfeSZuxtNosiYKvZqR8Rr5mY9ehVmAcrKSFqGcRanJ
# data cLkwCaUmp2eh7IzcxQhGcT60NzcdfrKTyU8+/MzLgJEcNYJczoMf6OiryQQ3c0QSSslOzib1zUc5
# data 8yEtB6QBJQNX0zOSklF6Uu7ieakoNWlxMkwkSF+cgkBgMrLsUrwgi4wCsAlqghT76IalJ0GpP1wB
# data G5OSl/0pLTs3MzODMBPSCfMyoMaU+ekLF6Tm/CHvtaT0hdDnlLB5QMbilPTs36dlL12YMy81LCs3
# data PYWkL01amONoDMibCzpgIVC+FIlJ/nbS/ZHYPGlsIUwkOy05UOJVlJybBcOesRiRzpP5QKRYHEgY
# data xfkLFy/MTkUNb69v2LS9vmI1+u1L7Z3DVSQGaSS4W7X+7jvrSPBb8QaQa+29r0pEucggf1wvdXbz
# data 8vbzDwkfo4yd/udLtyfROYmZhehJ1nS42vokV7yqRW7+4WK0eOv+2rqbCGn2IlR4DNp4XXwXI7xD
# data 81z4I2ZkuHm0d/jIr8YrRvSZqii695wi2HOe4uVV6YpvB+Yo3jEtU8z+4XXF1uMFiuWPhir+8ZOv
# data Im+9TDE97b74/MSvpXzinO0vTaysZCeO3x05wdGbl0Pullbdff+rENJX3cEVMG0bPvlwsGJFQ8V7
# data d76qceSuABhcv/LIipC7a0oGK0LufVK04u6qQ4N/K94LSSR/08eD7VMesMkVKfzbF4ViULx3sP8Q
# data 0Ax2dk4cFjoYmGu/Br6S6+D/L+h44WUg46V/RwzhL+Er4SfhI+Ef4RsnOqnc2UUcz4HDRozXjB2F
# data nEX3ZIinJVDEob8o/btkj14+kDxqIj8t+K9KM6KDDMghGYFDIkdN2/wkmSBANX6BIcNGjar9Z2mx
# data cL+Bw8ZoZs33cSQ7EKAmuRzodXFx8fDw8Pb27tevX0hICMSR9LEj3XFz8/Lygmw/P7/g4GDqsfPx
# data +WN9T6q01wfZ/v7+Q4YMIfX953ah3NChQyHl/5o+5nfuX4v26tULio4ZM+bP5cA9KWfvFlCpUqn+
# data TX1POg4lAgMDoR+EPu6x+0/EgYMMqOm/5h/3O/eXzCN231+3+0/m/edyf6DvcU//C/b9qdxfsu9f
# data 6/v37EMcy7J2kNBOYHxKJBJCMy2Vskgq45w5mUzGyZw5V6CScwV+O8s4zkOGINVZJjpnjvSAVAYJ
# data UAQsWUzRziwnkcmderi4eniyLMMAYIbGmOU4DDSJceIoiqZpMIb9weqdC3xYjT5DV1AwTse7sQ+1
# data hmqEvPnMZ+wffaTkjx79yQEBDMy0HgxQIZU59Xjy7lxN75iA2qM5a2stw7+tjftOevy9JcOOFyue
# data PQ55x31PfXD8QsLe4xc+P3m86+urxx+803z8nJU7wbR6nnDgKwBfCfhKwFcCfjTgRwN+NORFA340
# data 4EcDfjTgRwN+NOCrAF/lHROgunF5mKrowHhV+ndTVPyg51X3ahaonnv/NVWSfqUK6lS9GlWqqnGu
# data gNHbrlrrvFt1MuKgqnfGUVXnyRMqaE9VePCCasjUa6qVrXdU/l8aVRs/aFGVrexSXY1m1ECL+vXE
# data HuoJne7q1I97qS/P9lUvdPVXt+qD1SmbBqvfXTJMPfuZKHVF1Bi1KmCCOry3Sj255yR1lu80deng
# data eDX0QT3rpRfUZ1cmqvXVKeqX76Spn/PPVFfOy1WP35evhv6pM/euVKe8+Kb6kusa9dEza9XSog3q
# data v08sVtd2laqh7+qadWXqj5/VqU8Hb1b3btmq/vAfO9RPbf9E3bZilxr4oj42rlpd1f+geif3ufoj
# data 89/VK68fVb987kv1gNpaNfBMnbjvjPrrXd+oucrv1J67flA37j2vXnPoovq3Ly6rgZ/q73/6RT29
# data 4Za6oOOO+lmve+rzYQa1cbJJvT21SQ28Vv9QZVWP/7FNPaKjQ/38+0jzfCilKT9Ja3q+xGpgHDRf
# data aaWau+FyTcwPTpqfFvfQbHR11RQfcNN8NstDA2OkKdzcUzMwprfm0X1vTf0HPhqk9NOMN/TVVHzU
# data XwPjp2m/f+27L/ZuXL8i/cVp44f6Oa/cflw/1G/aepnDfdX5i+mNlzdtenVC1bnH8rI+Zc7ETXcn
# data K/YtODZx8LRA8v0QEUicpJE8UoaUJRiVq19QXD6SpLjuk60oOrpcEX3lDUXH1wWKlNYCxYauAkXn
# data 57TiyltNE6nsrRNzJo2d2Hf/8QlvfTtogte21PGRy7PGERuDrI3E5iC2B1kriS1CbBKydhIbhdgY
# data ZM0kNgexPcgaSmwRYpOQNZXYKHZ6/hVI3aROUhf6C0fqJnWSunh5UPSbg5Biw2akUPVKUK6bjxV5
# data J1hF9UFa+UIzrVAEuSt8W79UpD6UKPp+OEAxcv8HijFlPRSFpyYrxrXlKcaO66mYfOptxeYbzyoW
# data v9hfMXDZNYWpfKJiQu1QxcbxO5RkTiNUB/NPgDk8HeQ0QY0Kv1ajWnwKmcm55TYN2vpBDErdexqZ
# data f4lBY44COE1ClX3OorzSSXb8WsB3hjk+BfBfBvwqNVK6n4JdOuA3a1Ds2hh0+O+nUa0pBik/jkFd
# data 9CR02f8sGvEYvxLwvQFfA/hJAFrADziFMgF/630NMr8eg+6dOI1utsegNe/GoA9bedQ56Cw6WeLA
# data LwP8YMCfCLjzAHKA/ohTaDrg197WoOIFgH/uNNrP8AilAw0GHvUcfrYw+DH+mmj7//+NBtxkgBjA
# data V51C+3EMSvxZgzLjgf7Lp2EPyaPM0TGIus6jPqPOooRiB34h4GsAP9yB3wdg1ilUDPwrPKdBteOA
# data Z7dPo+9cePH/CO98zyNuwtnCee8BPqpFKBHwZwH+YAf9v6hQbQrwD8rerIH2BwL/jafRZx48Ur6t
# data QfdrefSz+mxh9LsO/OmAnwr4AYCbCFAM+EtPIX8Yu9r9MH7uMSjcCvzrCf1fr0KBh3i0YcrZwub1
# data DvxwwF8B+D6A+xKAG+jQN08hpUWD0FaoA+rRoDNojjePCpedQms/5lG/+LPojXUOfH/AXwP4noD7
# data nFq8BeP/7il084EGJW7QoMILGrSXOYP8fKD/zGk0tIxHa587i268A/hKwHcD/FLAd1LbZfDecaT8
# data 6BSqbQDcLIAqDfpOegaN94X+P3Mauazj0T9eOlvYe40DHwH+ZsBnADeWjMEJlLgV+g9jX8gDD9do
# data UJnzGXQY8Cs3nEbpK3h0fd5ZNOQtMn614veg0G7Ab4N+TwD8T06gwl1A/1XQYb2hjqka5Ox2Bm0E
# data /LrPT6Pp83j01cKzhb1W/w7/b4DfCPgRgP8j4B8E/v0I/PsGZFmqQf6eZ5AZ+l984zSqm8KjhRnQ
# data /yLAh00SqgX8EyfEcUdBgN95AimPAf53gP8UGU81OtUT6O8D8seeQe2RPLqWcxbJCyah/6Vzp+3e
# data zeEx9UeP8H/2uCuA9WAp9l/qcfj/Cj8Q+z+p4zGOO/VH7/Ynj/7kSR1014nObZ0lnf9TOqLoSDqI
# data CqI8sd1HUOEUTQVSAdgDagdGdN3qjGA92UDWnw1gAhgP8BT4x+38meYn7Tp8FNQXiSNxECQyXfM6
# data gzp/7fBgj3e4M+7Mf5fWos4lnTMZDTODGcDE0/F0T/DTGTXD0iw9goliZuNZOAaPxCo6mI6moikv
# data 8IRYJekjHU5HUBGUJ3h7/wLE/jFdMzs9O/Udj/v2L2PwZxr/NAYrO0cySZ2EoulPaFIzIxgW6FHR
# data Kno2FUPNArpmYg0GqmhCk5JmRIoiaE+giqYDsd0TeuiuHZ1zO6M7I0SuB3T+me9/Oc4Of7xzJj2S
# data PtCpoWfQA4AeO0+m455UT0oNfgR4llbSKiqYioIKo7GXODrhUAnbdaojqONE+7b2kvb/yfjgzqaO
# data Wx057CQ2hX2WzWZHs8msvmMUm8VkMYPA82wmK2EkzEDws9iZbCKTyIxkNewS2u6X4tfwApyLn8Pz
# data 8Wygujfdm57HzGWiO+KZnkxERxKdRPcCz4GfDhyegQdgNR6Bb7Xr24GzDq6G0yocjKOwEkc8GWu7
# data LLNdjzp2dMzsoDuOtx9s9xD56v+f5vCfxnop+xq7gH2Onc+SPuJOsZdMNjMafDL4WWwM9Gokm0Xb
# data /SCH5xmeyQSfC73qTfWmltASeh49CnpxoEODZ+Ckjnh6IDWQmksn0klUEjUAxqsX1YsCSQLJdu8g
# data 8jwCekT6KMoOFUmRORsB81WcrSA7TFc2zK0LHaUd2R0RHQEdHh32WftYdkg/EYP+Un6KOhcwucxz
# data zHwmh5nEPMuk0Cl0NvjRzGyG9IWMzSA6meZhnHrTEZ2E/kwswbPoGFpD3+qYS82lSB8SHbQnQe+I
# data JIpSKMreY7kjkhdMkfkZ5ZA9hugcIILrOm0d2TLCsqN5bnN0c0SzKIPg/6/lr+OOTW2jbQfbVrWp
# data 23Dbw9bzrQdbS1pXts5tVbUGtHq0Ngm/CieE7UJfrkhYIiQJ8cJJ7gQ3lPucixaOc35chODMBQju
# data wiFuHIeFg1yTdQp3yzqZ01tD2VD2AHhf8Ps5J24ht5PbwY3lPuCe57az29kh4Jvbo9qz2ruYTqaD
# data MTHtjJGxMTXMfeYcE93+Pf09fR18fPsN6hf8C36Af8BteDNushnor+hWegu9j75Kf0lX42tYYN5j
# data vmOSbPeYeFsBXUBXgb/CfMt8wWQwLXQL3YgbsBXX43dpC/0zvYl+hX6D/gd9jG6m4+jjbQr6EfWI
# data ukxvoPfixfghNZwqaTNTd/E3eCP9G32UOkr9RL9O36HuUOvpV+nb1G1KB/4IvZtuwv2xK/g91MvU
# data M9TX1CVqIjUMD8O/UjepW7gfdqEuUi9RZ6kV1I/UYWod9TS1i6qgzlDp+AKeQP2dOo/P4zCsx8vB
# data n6ZepMqpT6nxeDzOp5ZRn+HPcB3ugSvxWnwKT8N/w4vwC7gMv4Nr8VT8CU7DH+E1+GOcgD/Eb+M8
# data vBQ0wTbWhz3eImcPtDzFbmspaSllB7NFLavYMeySlqSW+JYSpoTpA76YlbGr2Vh2EBvdspJZyYSA
# data LwK/Fb+FU/H7WIvfxHNAfu2aJQdPwin4WTwaJ2MeZ7NZ7BJmCdMb/Gyin9h57CiWzOS57ECYzd60
# data 3RcyhYwUfBL4XuCJ7uLAH2j+d7pfxQSD/o8GfT8S9P4fdL64Bv1xjeW6UmwXW38URgifWaOst1u0
# data LTNbPFoeWvSWE5ZtFpjDYCX8QU+ROQH+sc6nOn5tP9G+vb2ofUl7Unt8e3R7RHtAu3s7bm+y3bKd
# data t33BZXAHbNtsr3D13BvcP7i93DGuxNbMxXGPOAW3gVvMPeSGc0W2Jq4/9w23kfuNO8rt4V7mfuJe
# data 5+5wz3Bfc+u529wl7lVuIneE03G/cru5Ydwtrh+3xHaRe4nrojqpB1QHZcImfINqp36gjNQvlI2q
# data wTX4PvU9dR0kvRob8Fcg2+dwK96C9+Gr+Ess4PfwdyDLm0GaC/AVXIW/xS3gGykzdQ+/iy34Z7wJ
# data X8Z3QSZvYhec1Bbf9jQb3RbRFtA2gQ1j3dv07N/Z5WxfFre9yFaya9lT7DT2b+witqn1JDue/ZTN
# data Z9PYW61DmaHMCfZz9ixegX/Eh/E6vAtX4DOYyO15kMrTIJflIIfOeD9+gT3OlrHvsH7sZ+xU9hP2
# data EPsRO44Zxyxj17AH2Y/ZUCaUSSB6gPFlnNgP2YXsTnYK+zabx+5gxzJjmQ+Y55ntzBBmG+PDxAtv
# data ManM+8xkRss8xUQLbzJzQCblINvFuJR5jVnADGb60H3oEkbGrGZiRf27ihkj6uCV9Eo6BHwReCJ/
# data k0T5SwHNnC2uNmR1Ibp4NmjjppZ5oi4eRRNtPJceCOvktpaZdCLmRF08EjT0DGoGNQB8PEW0cU9q
# data OqwsdnvAbgl4gS6OppTUY30cgcnqQmyC1e0t1lOW5uZs0MgB/32dLNoE+o42sPkOdAislS1gW9gM
# data tou2ewv7CtvMNDNx4BXgXcE/Ynd2DKftvhM0ZQe+gdtBX9pAnqpF+XkPB3Y8bDcx+nYDc4053t4I
# data +vIA2C17mZL235iroEnvU7jDiI34e3wd5Gsz3kdtAr37Fcjfl6Kk1eN/4I34J/yQMTNNdBPdHzzb
# data zthmtV1ozW4Nar0Nq0S2ECU0MA3Mt+wX7D32XfZn9g32GHuZ3cDeZRczi5lvwB9l97Avs6+zd5g7
# data zDPs1+x6Zj1zG/wl8K+yR9iitn7M08yStr8zSW0T6Yn0TcaFuci8xJxlVjA/MocZHd4N8lgBGrMH
# data 3sWcYdKZC8xp5kWmjq6jK5m1TDlzilnEfMqcpE/SJa3HaWe6qHUYNYz6lb5Ffy7qz4/wBPo8HUb3
# data pQ/REa16Sk8tA006jf4bPZ7Op09QJ6ih9Au0H11Lf0ZPpT+h0+hx1DiqSDhIhVIHKKJxfSlfaj/t
# data RH9IL6R30lPot+k8eiw1ltpBf0Bvp7ZTTRYf7pYFVkHLaxxZ57aB38rJOS33FPcmN4crZYlmHswu
# data 4Iq5EraE7QNexq3mYrnnuFXcGG4+t5ILYUPYHG4SV8QWsd7gpeALuRQuW7QTR7PPcslcFujiQeB5
# data bjaXCbqY6GXinxf1+FLQ5Lm4NxNtibAEWAaKetjdMpLBFqKBie6NBz0swfPwKNHmnYuJ/BO7+886
# data 2YvYUQzDRIoaOejJvkC0xX+nl+muk52rOlWdgZ10ZxfTxVxsT7HNbgtufV/wErJFTV3akt0S0RLY
# data QjQ0bnkyN4huBt9JP6A76Bt0O/0DbaNr6Gqqmmojaz21hXoPvEBb6QKqgGoBnwHeQr1CNVNxsHor
# data KLJu9wffRLvSxzu0YLV6dpjxwQ6TqFtBq4ItQSyHa/Q5utFhO3xHN9Cb6StgLXxLf0Hfo98VrYN6
# data 0TrQ247bDtoWsyW2jexvoswW2V5nRYlll9hus5fYV9mJIK86djc7jL3F9mMvsi+xZ9kV7I/sYXYd
# data uxcfA028Ad+kXKg60JnEnjgK8+cO/hU/ze5iK9gzbDp7gZ3AngfN/Fgvn2btern8iWZOanusmU+w
# data Q0EnE33bA3TvY50b33qIjW7dxk5lpjKfgPb+iF3GRrTKRB28BvwfdDDRv8xCZgp4orudMNGuxXib
# data kMfs+J0u9mGIHl76RBPvBAuD6OLHOphYEX/UvytFC4JYwt5MiZVo3SVMkXU0PZrOJnsZ0L2FWIqJ
# data ziUWMdHBxB7+p/btBTqZWL8aUQfbd2LbWsQ9GD2Cno5ZbNe69j3qX9n0RAb/XztX9HV2VwF2xBkH
# data PeR60jOzxTTaUdfj/GSAN3w6/8Fr4tDywJxlmSmBYwOTU+YGDg3MyLZHFyYthqvFSa+SrHlZGdnZ
# data YTkZGenzUpMWLg6bm5SdArmvpWSRoyRQYPRouEzKmpe6MCdlXk5uFkFKejV51IjA11G363bdrtt1
# data u27X7bpdt+t23a7bdbtu1+26Xbfrdt2u23W7btftul2363bdrtt1u27X7bpdt+t23a7bdbtu1+26
# data Xbfrdt2u23W7btftul2363bdrtt1u27X7bpdt+t23a7bdbtu1+26Xbfrdt2u23W7btftul2363b/
# data D7pvBiD0DkBVCUJ/BzgOcLTE/h0vN84e9neEwx2hwhFOhpD8Qc343vZvinmtR6gPhN+1Y+SL7N/8
# data 8gGog2s/x7WlsyvjM0BmIa6R279R1ozt3xZjJPZvm5HviPV00Ee+IdbegcXviNXS9m+ZuQNAk2iF
# data pz3e7GH/htkaAEhCUoB+jtDW1ZVB/p6xE8JZUKgLQlKnGcJYQG6D0Pm/wa877fhJPLZ3N/z/Gf7s
# data 3Pv+M86ARHb9zn0Nc+YHgEslDgHudt2u24nunxqTIvr4ifuv8K7DXJqkVo/1D9GIX4b0j4gcNmJY
# data eNjIwY4Yio6EYkkpSXMXIky+XsmODotGnFwSLcUySs54MJ7YC/fEvWlv3Af7UH44EKNh2anZOVk5
# data SXPRsMUZOSnDFizOHTY3d2F6ctjCZDRs4eKclKzM/9Pet4A1dWWN7pMECIEAKgoC0pCgjfJUUFG0
# data IsYjiBWrdMY6TiGGYCKBxCRa1Fax7XQ6fUzRdGaQdFpntP2p1kdqO1Oqlj5sx2lr/6S1M/hoZVo1
# data hISXlSaikLvWyUGPqZ2Z/373/t/338vRddZae62zn2uvvfaBsyFMqkZp0pDMyk21pk01AWw2BiTs
# data EZS3MeUgM6p1qBcgDDoz5qeFu1ldB3f8i5Qg0uPfxSWZ85ffm6mu01bWkUy1przKqKxRszWaX1ic
# data YVauZTmDUlWtXKsOZFWuNBqVmwJZDdOYHVOgUc/UUlmjVUHN9OaAiGSuMZlIpkpfU6OuNQfKVZrN
# data Ru2aDWa16b8yjrg2h5HAmZ5mKgCphOsTA1cyO+ao10gFYPwd7AHPLf0e1l/Uw5gAoYCTj4CFbLZs
# data HhsrICwTBmIIPrl19mgeuXXmKMYWCIKwH5aLZfjZcjEGQBBRt8rlsXAvwBCrh7EDwm5ye7l4rSaB
# data M1J5bCyC8GRQOzAWUbN6hWzsgoAxjYCNZ4b1atm6hrKxFULkHfpZy9EbXrNOhNyuh2Dm6MVMCIBA
# data f0tPyOLNHD2M5RCEdyi3njO+Sc8EwJP6Q70nA3qGR7EMGwvkVluG9Syc/GJsARDcodzfc+wv1hYA
# data yR309nP0cm0BMN9Br4UEzsTlszHrpzd+WC7ChwDRrB7GsvYf0XOw7UC906B3+sbtocDwM1+zfcxn
# data 48mLoBfPxsRce3Fy8sMY+MYgyHg/LNfD0Qu0miI6/g/H9wpLo8jA54EORSSFwh/oedn8slke9ZKD
# data 5i/FEpCXYTj9KdDLucM8v1W3wHUc9GKoO60P/zMulcaor1FnVKnNKs3/rTKy4ZqZnc3g7B/g6TnT
# data Zt5MC6RPzZ46M5dIsv87OmAD/oVsieT/13hm28IlNEXdslo+kTM23A/rSC76x+XMxAyB4QB/L4e9
# data cALjB5OKwFeyIGTn2/AcRn+QywEJFYBhOZ+zlg6vp+NZGXWHOXSsKACMT4kJyE8uBXgwAM+Am3ie
# data FygX5YxbKQUoZ4HNNJS7jlC3r/upHBlCUdGt8s0sDMvuu2SuvFNfhpLbfemPXagTy/YDni/evfsz
# data W8jOvLB7N5sXCeWnjW/fP/n3WTrtmiyI43Ta2g11GUpjjaYq06TPzOH6rH/H1xwTD4+riMHLlMN8
# data PPkNJwN853A+iP8zh5cC/ILjr3HCXCW367uD+F8H5Tc2SP7TIPmpIJ7Hu523BD3fH6SvC5J/FcRn
# data B/FzgnhVUH5JQeUvDtL/IIh/MIiPDMrv8yD5C0Hy2UF8DofHd0OlQfKtQbwwKP/UoPr/JEg/PYj3
# data Bz3/bZB8TxAfFmQPvwuSrw7inwzKPzlIvj1I/mwQnxbUnl1B8o+C8nsiiN8UxD8bxEcH5XcgiF8Q
# data pP/XIPnKIP6dIP6VIH53EH8jKH9jkPzLIPnFILksiJ8ZxN8XxMcF5XcySG4O7r8gORXEzw/i/xBk
# data H6FB+f09SD8xiK8K4i8F8eOC7EEeJCcmvapabSaw1VUZNhF1nVq1kVTpDepaTKpV1RiIQWtQE5W+
# data tlatAj3t2lqlDjSM1cSshS1sebmuDsIDM9lQC364mui0JjM8XFNdqTUSo1qp0+lVRLlGbzSTctj+
# data mkmNugYCKszdsAYyWas2G2AjXq3VQa6gW02qIMmEch3kYzCqzDp8xgSVLC9XG421+nJQU5pxP75G
# data W1tJKjcYppGNplqDETbzVcSgx5wMGyAPLAoaVaXS6U1qUgVsoGGQPxSkN0BlAvXbUKM0VTN9oDSp
# data sc3YtLU1UKAK/2xF+RosEquqrt0IapVQDWxbJdNipp/Y5zaYdGq1gVShEDTwD1tAJloobtas8o1V
# data JpWytooozXot3nTkIaWWaT2WDH1SxTahqpKpp1KlUhvMNysBD+gfUhuZqkBanbK8Sgtjod2sZloE
# data 2UADa/Qb1cyDJqYLsU4wQto1qnKM4czlNUptLamC+uuN5CGj1qzGumId19boa1mdclKpw1cglbpA
# data x1XqmOqUlzNvXsp1ldqNNfpKgrniejsDqUodktOQXKuCwpCbim9zynMyp5NFS4oLF5RPy8y9Sc28
# data SU2bRsqLy+4th05Vr0XjMZbdu0Cnr1WXKdfo1AHZHSU3d+/4D39i8IM/2sj+g9DsRyTcdOo2SeiP
# data PPHP/1FBeRPmD2Et4wX2hTi/75+0KQKjoAd5w3shiizkyGO1WjFGcVU35XySz7u1r4xj5AJiYNMe
# data 3fHbUIxUNrN84Hnezecx9sN3DZ+y2M7i0yxuY/F5Frez+CKLO1jsYXEvi6+y2MfiGywuUgbwMhbn
# data AR4LQekcxFDTAsQTCFEgvpuQJYiLIQ6oAF8FwV4MYgj+YhHDc/GIYXOfhBgWbwnicFi3EUO4JkcM
# data PZqOOBLiF8TQA7mIYbOfhxgWrTmIoYMKEEOgoEAMDrAI8RioB2IIOJchhiCsDPE4WK8QQ0NWI44n
# data pAIxBOKViBMI0SAGp6xDnARBP2LYPJsR30VIHWIY2IcRp8BeATEEio8jhsXoScQQWD+DeCIhDYgn
# data QayOGPqnETE47RcQT4b1EPEUQvYiTiOkGXE6Ia8hziDkMOJMQt5AnEXIW4ghqDuGeCoh7yKeRsgJ
# data xBApn0QMG5BPEU8H+0A8A+wDMSyObYjzwD4QzwL7QDwb7ANxPtgHYggSPYjngn0gvgfsA/E8sA/E
# data BWAfiHHxg/EeVwgWjHgBxGOIFTD+iBfC+COmYfwRL4LxR4x7KMQQXEoQl8D4I14C44/4Xhh/xLDf
# data yUYM+5pcxMsg/4IMVzxF3ML64x2C9oxLgvaXLkW1P9cu7H3nkhz3bR89903Ix898I79y7NIwLeHQ
# data 8Rw6hkMLOTTh0L6+W3Qvh+4Aum7RoHOYP8+RnebQn3LoExz6GId+g0O/xqH3cugXOPTzHPoZDv04
# data h36YQ5s5tI5DV3Lo1Ry6jEMv4dAKDj2HQ+dy6HQOncqhkzh0LIeO5NACDn2j9xZ9lUN7OPRFDn2e
# data Q5/m0J9y6BMc+hiHfoNDv8ah93LoFzj08xz6GQ79OId+mEObObSOQ1dy6NUcuoxDL+HQCg49h0Pn
# data cuh0Dp3KoZM4dGzv7bYr5MgISwvQ9v236F4O3cGh2zl0G4e2A51UQskNbwroLQoxLTyfsDihqE5h
# data XTle4/d+1sOTGI4v1cQVZ9ObFH7vlO7slpA+IbU7+XiHoYDqffj4KFaSfJuE9CpbI1lJTDeRn3Nw
# data n8p/m7Q+Az6jAGLuG+D75oDfCwGfGAm4tJdEAETxjq2jBW9Qb1zwxe8O2dOkgDS+8A1B0Sof7AW9
# data f+z2e5/paQf/UwR5xGa/dClW8tIlfvZz7TyJxUnI8m+T/VnUEr+/8yToKPD9SlFYSdjiOsUWxWbF
# data Y4V8e0jJFyv5tvhFhkWkdQjqcgPgFdCdg7/EUBReUqcIX7xFkZiwWXEmmnLvoYpjbn/mNOjbAerg
# data mSX4zJuiEtFizD2xrrolHDRlNmHJFkU89OJvu/zeVn9oCSXdokgwCI+/CM8VwXN58NxTQG8FOOEk
# data rQuSx/ioaNJiWHSXPOTMNjnfLpVT9tXy7xyUBMokvEAOFVh+ATwTA2NGIP+dXUQmqzjhonJijhve
# data DKEFmtiWD11EYTh+2kUq/N5Hu3aD1taudrg/3CXR+r11XRLa793YlUu7nIY3Q2kxHUtHtkhow3Ep
# data PZnOBtmqLn5y2Fm/d2k3XyNI+85e2uvP7nFet09QXExwOX1Q8qS6ifTdNJX76xY5TSb5vbHd6fHH
# data CoV2v9fXFeuj0vmaHN/obKsg/LSc9h33ez1dmDIuu0nwj9OXnAIfVeOEkaLkMW8Kl+S1UpKHwVYO
# data dxW1hJaEgv19y9jfr7spid+b2xVzPGpJwF5CYe3FGvu957sUSdiKr/1SOoSeCtSkLjm0AKVFSZHA
# data O/whtJSRxEMPpd2P0gxX7yLsoSg6jm6kt9OKI+2a+aDxjkd+9LRPsHsqvQy47K7elt2aWUC97jnZ
# data ItMso//qI9lQpgd78qwHe/JvHuzJ0x6sg91TrYmwUfnVFZRsf8Xxjt5f/oFO1dihn6Khbn7vE12h
# data dB6NIyGgnygc90WzbRYtB/6Gx2B7pTDqzIzE5vExPmpOZprQgaX2eg4P1PcWhPuOU5IbTiIZcEK9
# data 54fSB/of+7mkhUjEgKGU7fw6kua1a2le7z9uhNBE3ucQWONf4181LDjST0o7HRFWKv9If335pc/H
# data sLNR4wkFva/scYf4NJVSerV+Odarw1MPo65QoC2JivNAU+ATrPZ73+githADaoT6saz3YHQL/K1g
# data q89BLLMH4iKsV61UQO8+HEULDpEU1F3OWFdkV7U8oy2FpiaK+0aTA76YZX5vswdiTim2/NddguTk
# data c6W9QiHvt2K3MJTIYqWTab4lhz7lI/V+L88zFvgcWsLyA+5a6Swa8/1jl8SGeGcX2GSuhJYcxp6g
# data iBDmg1xKUgQgi+lKL6JS6qA9Gz0QucrvtU8uxtZv7ZIXV1RsUkg0OAcmFe9maWNXanE7S+u6pMUS
# data ZYCu6pIUV7B0RVdy8W6WXtWVVNzO0mVdCcWSNQF6aZdKU7HGZNujUdm+1aywybQLbCptjm2PVmb7
# data VjvGJlvHtxW1oGaHG+uK7XjbQyQxzDi3Q7x5AeAyQDdAH0A/wHV8eQB9HQoQOTlg/8MzVtw+PGP/
# data 6AnMWLPn1ow1HMf52gnW4ysFXyG/xy6tk8GclUwZsIdP8dkzpsgcMrq0lwonqeXJk2h9L1lc2isS
# data xvmo8uy57tfD0yLbvuzzZ4ukRLbPfWm935vk2V1Y2nlpi21+5NmWPhI9yiGBGXa8w/dc2hRhK+ZF
# data wtuce68LF6SPF14PzSlx80P/7qwsrHLToS5nKO104kpTZCN1eTYysernmS3U3LsynmklEvBx4CXO
# data ugNeYkyvkPAdGZmUvTzzioOa7gJfsUBDTUX/Fr30cc14xVbFHwrjz5B0YStYsfkPhVFtck0K9MMS
# data 98oWYYkQfMh3jA/RedCHjHZXEo9TXvFaheH414sCvuR9iPfzoDZimAkwh/3gLWUPJCkrviwjKUg7
# data yvIYfxpFj4LeRh8upb90Ef5UOh5sqbuzWkOkSYo0ja4i4X7DcUJMMC73Jo/1UaWRLbzD2Boj05rY
# data 7MSwsNN7+zL4VBr/THk6Zd+aLnCkMKPW6r/snCh71ifIFpZIwwW90QLq1S2KbLpp9bO+EAlfmvjz
# data Z32h4HmO+j93irOwviF0JC2EJ1e7U2geeJHjHXkFfu/+VpTF0tQc9DceP3jgeTktkcUBOdr+N61i
# data sApRWp9dmgarShrfsToFZ+JWf0od4s3+izCvp8FeJuqN0qtkPXrKMPA4/EeePiDuE4h4B7Pp+30C
# data 68c+siyNXgxPNLkFyWHn3ugn20Rn0c/i3F/rF8MTMCMX8Q8bFgn6KGEB+oLBNDoUnplP49OwCrnz
# data WM9c6sdeyO781sn4klIcjV8c3lRMHQJLEm1S5NE76KimRvorX8HhU+Cf/+Ki9vm9B/3SdctoalfD
# data In2xdN0mRcOiWhbXsFjH4moWr2OxtjiUjm7CfE/5hLv93l9B+dJ1mFMofRTsOdpu9RHJGltF8So6
# data oIN9txG0ZKDVCFqjrCZbYp3K9gD4yVFNRLZJwbP4vWqOxmhW4z7QGH1To4yjgT0lubFHu5guvDJ6
# data vZxuXLRo8R5t4RXp+s0K5PZop8HIFl65e33joregVkJ7I6w/aeBHCpn0+9ajDiUtSAlo86T33aTe
# data vEn9iaWINJelKKnqJrX+JrXpJvUlS41pWspSsU1ihpJA/eT0ZoXie70S08c2YT0yoB6JNyVpIBnb
# data hFzhlVEgoVLEMPMqXN9qMQfVuhCw+MZFcjoEPfZzpPVj2HcfArADjIW5KMX5CEAD3MfSqQBiAA/o
# data HI0O/C6G4c0J9DltKJ3Wsl97Ml+VJjhDydxKkorxC+86dbVaO0UrU1gKqTN82RVnuk2+Dm1NboM4
# data YKgaJNVKlxN9ws8Gifx7ezt4R2/pr+gGGlfGBfb8YqEUx/wnnR1H0TZzr588akweDfPJejS0TxiW
# data xaxx+1zzUkKYcdzrqjnSeKS5UN4qp08kzk6RMqnfuIjtRKIq+UZaQltFUtgMv/ep62GQvs7F07xN
# data /2P8OMgveuCx69N8iYSEjT2dkU+ljT7D5NxBtUvSPmojEn6gn+RfODC90pWn+Mwppz91nnIR8FeT
# data XHwNtYs0rfClZYt8VP59C087iCz//t/Y5jHzeqWryDY/EamN1yF6MZyEyJmSnHZiyoPX+5088JDX
# data nH9LJcQrC8y9R+kn6Rh6dvGB/omPlF591+j3EpcgmXeOB6UluMCHuqYvFhxaQJOGzYrSq5L1WKvF
# data Liqv4MpWWWOhEHwx7xyuaB+5xJAD1l1ejPmg3vmOkOTuc5OYVZjXEUpnt2A9DrtQpun4B8Q4EDd0
# data bKdLO9u3TCiaSuPa3eA6C97igk+3e0DxSAuOhbwjhPGa97hCFvzDMZ/p6Tc6iPw9+1nnl65QGTXF
# data 1Eco/rkdC7e4+VTE2cnabJq/w6Xh7biPhl6TfemiZH5vW0eG5m/g6wrrhWT+o0LSCu1/BqAKYAPT
# data F97SXeBxsg9/5Yr6pYCOsY6jieUpehT0cmbagP1Ptpy6ozYiGfL6et7qo6If6iP80ec+iCtYeHR+
# data 1LkSehp9H0QqzOiVQm+8PW3pVoXTifeLzomajKMqzba0xW0SaHH9QAgTb/52gPT5Z2sqEsAqSNp8
# data B7bxmYHmiiLATw50VKwE/PiATJNWodLIlVTOh67QX06sUFXI2js0xfSQ98Ee+VGN5j6gTveQo82a
# data qUCV9bS1ZGofgP4a8i7tkbdg/xwtFLYWLoy0Y9rGHsz1gQHMS64kVohfZXsqAjaXodnvpCxD3qs9
# data lJWnWe6TZT8F/ucQ9NmzUkJ+KQ3Yy4H+R3++/XBog5DOhXEd8s7uCaEboF9iXhvy6nr29iWFh+F4
# data bp5Cwwp9nwTKLOzJY8b9wQ4xPEsxZcnqRPnnXh+fJmhLWVw4wP/uXNjlL5MgNipidhXpHZ9AXx6m
# data w1NKfIIIasaQ19Oz8khYJvFRT191lPkiI8FOrlPyx2CVXg/jwD/3y8LNbop/4myZTwiyfdfCGsp8
# data AqBevhZmTagjU/5sJw1EesrF+5NgZ2hjmS82vcyXlOT3Cvz7nGGZzY7Tzu/9/sEceaCN9bS75MD3
# data F8WdS7coOsFL4P5UZBk/saNkq2Ib7CYjLE7Y5UVaPlgoPIfW2HC9/ihPIoYnsG0PwNws7XxaINoV
# data 0UeJ4ulw6NMnu/Na7Aujv1qiWKv5gob0iHZn5K7wxiHvw90SkPSDpErT54xg0oywe/Y47As7IbVC
# data M+S9DH38rdOdXHq1ff3GtGxa3jp+4hDshT9aLO731OVAT4+DNaSAJr+bB6Owuee9xcNp4v4nKsjv
# data hryGnuOcNAeTVtXTAmm6lM0KCY38gz1U3jp5U9s+Zv4WwMjd6D7cRyJCz4WmDHljeyS2lZD2eQ+R
# data /Mo5/RC2e/6ApAXTTvZQkm3OLRq+BNc5Ir/quK5pXHRUI7bka2Is4Q3yFrG1cVEMtKyq+7LTUjyN
# data pmAePdGzRTvKwk8WWfhnwxtHgYbbKe5/0wSRFq2TDnnlPbCPkB7waaD0J7rRkpZ2rzo4D56s6xE1
# data 1krR3mN64m2iRszrK6eoUQia9/QQeb/j8SW4Dj0M9pnUnUJHwzPxgHmAY7u3gg+EHumOaBDa+HUr
# data WrYsEaQ8rMD8hT0RViLHiDbCUnp1s6l6QZLFDCM9wSLdP9qS2z7aSqWImuLphApKuqoiqQlzJ/L0
# data r0SNUyAeRy4sOeVc6kFhaoiMPB8rpVJOuVKn54Dk+S7y/F2vjYWUHPBfMHZdAmkKUBNhpz7LJ4Hd
# data wYJk2LOVjv0CpZKeCdYJGpLxkX1eM/R4F7ZwXE+gj4Z78v2umU4KYsQHfFINRUc24HjE+kLpeFsk
# data SB/tOuuUaSCiS4lsuuCL3QGwfSdtL6Nk0ZZQ2SlXwlQ+3OP51xTzSnyKefduUYy1zCt5RHHKNY5s
# data UUQ1xFrehgiEZ28CDxBxNMoqeTVlH0k95ZqkiKyIrZA/T9IKej+tp6TpO4ks/YAQdm15dIZl0msQ
# data k16Tt2Q0JdhSNMw6eQ379WX/G05RyjLs4W4BLbQRGd8gkBbTmPJid3aLqE/Aj7IIbFTuH+n3nWHS
# data +YykoTseJGH8WEufMxxKwLQnuiuOivrC+WMtTtaX4x5wawohQxJCxgB+BKAaoBv4DoBvAC4AvNfr
# data 91+/C+J1gPfvIcSPv3QH9ELAQ8kBrIMoYBmNXm05U7aQP85yxKkpDmNTi9gaxVmanaqbqXPY1HjL
# data 753lxTFs6rRuOaTGEBz78Q0NzgeKw1lJKiMJB8mTXQkNjznLikWsJJ6RiIjfm3ItsWGjc+lNiYiV
# data DHnbu0JprbP4Zk2Huoh821XlIagtSO1d0Q2rnFGNfu9z14l83tXMQ9HWyc2PV7zrIopEG3gDJezm
# data Bnmp4r7GcPBqwvQDEusYi7hvr+ivPkH99Obqimjrhy7ejES4C/ISrB/6yG5YK5780CdpCLWMt4ZY
# data 4q0CS5yVbxln5VnGWilLrJVYopoirOG7wn4DsdaAW/u0LYmOtuYfxfF6fWgMWOMcTwrc8zzpz5P0
# data bVcvH7zbevFydstr2pNzVOnPt5JUKvWyk0q/aM+V8+wz8yh5WNsZ2BvJWmZZqdTwxsZFsC6lfulM
# data g5aQtC/s4L/WBFry0vVPnTwYt/4JhDgBzgDYAd4FsAH8cULAn4fQ80sO9Kc8csFH/rBFUVAaRQ8o
# data +JZtintK0LNDvH94i0JgmQMzPcSyf+Esxqe/4iPySnveYtGBsNdW0Bj7jIOYHf3kx57JsDoR2QkX
# data ydkD89d8gwetm+wXpIRCnD7kvegh8vmOKYs3K1QakjnPgW8hJheRHbNo9DsvuHEdft2N80I2hG91
# data Upio6Se+tHpcNfi4aoSj961157W8ujDmbC6sGZ8wa8ZhZ8gulKxxy0HSDxJ8e9XrFDCpP3ETudvx
# data 6kIXpKs0PMtFZyTU4ZgzEsp/x8mT/NX5GoSdMwBqkgh5COB3QL8IEAu0GCARwAL8zsRAv716WNwQ
# data tiOWhjg4XwIxUHiaz/5VcYRUwlheAfNWqaD30HZBXwQ/oS6JpnKG3zHkp2D7Rnvw/dRcB9LEI3AT
# data YbNbwJvLyJZ4wkBGehu2P15Iep/dTiViauKQsKEuqdlNqCHv2KHwBiH07AeDogZcFVsHRdbIBtxj
# data HS8WNWINKjzZLUeLIxl6lUdAL7OhvsAd3jiZicNgBXu7nj7hDDmiT3odx1p0P/0FvUUxynK45JQv
# data fvcWxWjLQRj1MZb8uqdb0OOR3r56zOObTiyxvRPrdL5TTv/N+XLpNsV5Z34K+udX3BENdUfeS0T6
# data /cGYhiHv+sFRu8KkYcD/yZ131DdhyKsZDKNj2NiRpJHet+vDGmeBvHcQW32kHnM+3Ik57ByEaBNK
# data a+6E1Qc0D9TfRVMz33SirNJN0Z84R+8KkSL3pNvQUgd5zx7k14XRWWnfOtDenmFy0Q+G0OecY3YJ
# data GU2ju55ubgljfIJscMh7bQijpWgmWnroXAFNTQK/1BnjjohY5G43hVrecZLMY46aYnya8X9gS284
# data As/zB9NTsGVT3MS2KCmPDqOp7Pw6tIfEV6N28HckvBq9g8h4O+L2PVgs7qsMP+WKyxH3VQhPucbn
# data bIIVJTEnj07aD/v4Bnyrd8oVK6N6Hxz4CjBPHnU+alceROvRu065qB2lxaixSUH1Lh3gybd5zYfi
# data raq0sPML0wqu6IxtraVXB9aMUcRbLvjid6D3Sjp0TfGAT8CMw/JOCuxpll3YRwnf6ouMvuIgk1Y4
# data S3sp0TInNQlGu/4IXeKcBaModIZZQ5tIejys82GWiD5/zpgFIsfclhyYLSJr2C4xjMXlG9cvT6G9
# data zkdaMiGVkgksoeDzIsHXhe0SWcWN6DP83kvXOkCrxxn/UsEVm+mlwm3exENf+VY34Duybd6xh1r6
# data 7oqe5x11KFYqg3X83c7x1rssE5oTrP9xRfdQsiXROsFyyiVplIJP6eiUdLabiPxEqxUi4NLOb42h
# data 1pOtY+hQS99lxpafq4M5yQO4kUDIFwAOFn4xjpCPx0N8DlAF8GIuIa2xhJyD9A/HBd7VJjE7Z1yz
# data f1UPe2XvXFp8pDr5ymrxFIldNCXZHpEx/sy84hBpNjP2ZZ1vtUyhJSnop+o6K2z8CdMV+wuFbVT2
# data kHd35+6+Sv6R/oFt5PPdyjwa38JOoP/u/FbzQcseDUnrt2eCfwjkk91J5F2OycxeJOtGCM2jT7sI
# data 5fd+PohWO811wSnOuHhGVixm9eNB/7wjtE/MXz++kX66MOTzMT4qTQLeJHzK9/aE4lBpAaMn6Iw/
# data En+TG3K128be5L53NdvGQEsCXK/LYIuBdTfAdbjybFHF8SwHe3X5yw6+7FslubsJYonBOEJWAjwN
# data sB5gHYAKfxcBoAxgWVzAJ1KyJ+kD/eN/Hpry7GEyMYx+lU6n99GjIF4kMqEFo6roMe+XjPvNFkWs
# data 5b2SU66I+yGesrxbEv4b9DOtJehz3oG7iLmLLcdLMPY6XvjulcH6gAeKfXQ0RsqMn4h6NMYq3EXl
# data RzVGp8VY5a18WYwl2krlJ6dFAxcK0ZzQuqe/fs3LJU2FT7ZivCfcsY/Zly3raLQ1F0cxvnFxh8b2
# data CksrOvJse1n6ng703+e3R1hNtt0w9+OZnoFRglTH9gioxeEBpD/ZHgkau25qnGA03t2OkeZLjMbb
# data 22OB3jUQwqwIR7ZP2o9770lk2SF5Qzwthh3Q7wfnBSJAF+wphPGtMDOFry4sAP9/134ySbLvrleT
# data KyT7kysm7U/UjLXEg2amH3vgqe2468EoIta1abFhf7xltDWwGhNLfOPkA2OsQ16eyww7ocdU4xkZ
# data saB0jHU8PHO1YxREMqTqYEWiLX4X7kJ/70PPvvz6Xfsk++MaRmsSNeE7RRas9eXtofT0/URywffk
# data DuruD1yEXFM0VsDK1fFBXKJl8v56eoJm+v4Ey89gxJIsJKOg94vt4v7PYI0nvVMfFfedDs9qmUuX
# data FRcxfTRxsM1F/qOIvq+Ymp5PL4c0YZ9QOOQtGVxGD3pf78mD++Geg4WXHdN/H/fNSt/EwweJaNdK
# data SDX2FLRUJx0tDDlLK4ya0Tsn0NT07stiRlbZk83I+CD7G7P2j2XSV3LSjdCii87c4pVQ5qB3yW2S
# data MTv/7sxiJffcJonY+bFzMiuZdpskcudxZyorSb1NErXzsDOZlcT3nDyKkhmMJHbnHphT5MZdxA++
# data yAXwPsAXAJPGEtIDfuk64IeAHwPzahTAJuA/H0PIYYAYSOcBfDKakPOQ3gLQDPAX4LdAejXAKoAS
# data gAu++sRADf7WvQzqFmc5WhgKdTBoBr1tPTENcdYHnRd8FazOie4iVieE1fmoJ7rBAxoKVuON7idb
# data 1iW9XRgF8rgG4U4D7L9XXafkwiZYO6k4a9a5sbSwYTo8Ecs+0dRtYPok4iz6+9w2WrFs3wR6vabQ
# data NzkmHGK5u0DXkxDQfby7wXbBd5HltnYbgGtjuY3dh1uoVKET8reEOCnZOAvPOaqBOH/qm7h7bgpa
# data zbqeUNg9Pbow3IFr1ICPlyqhxeCLxMwKge+MxY2RrfNSJsE++Nnrr7hF1DKwHdjrXqPoehqfab5e
# data APmYu8WNc1NwBg55N10XN65PGvJar8+8jDaZ3kPRGe0P+PLJLOS6cQ5qn8Do88jC7xzh7o8icLXN
# data u1bsm0EgjpgBnvzaJz4BSWgchP0RzAq7Pim/jqTNu/rAwYLMeVd/chBjpkFvZA/6hlP2QNR097UE
# data iJr+5psLkcWgdwhK+dr+y8Lzn9dDXJ1HCyFuGvL+xRdGY1z7ga+exhxP2S/4Do/PY/pqDezyP3Rc
# data 8O0dX8Dwq4A/7ngMeuMz7T7nT+nj0OfPvEomxb00oPgz5y2h4FzDwsQmo5vPv/esVoOeQH6NyBfZ
# data v4T1HH8SoGB+EkCmKOzFNM6r17rabCLrORu+QxK2ltBNTGpT9wOwmk1owDG5p6fg6ISmBB8vRnkk
# data a7LAvkoB0fKcrLQJjkfp5PaP6ctOl2aFbzaZYBn0PtHVYJtgFfVRotehL7NawC7iExhPHHWd3J20
# data 60sXX5YAdZp1PUPz2aWz2BqVy7mTHnA+RfucJGveVdeB6c2D3kF/HPR2Qxf0h7AOWi/qRrvg15VA
# data jnvrBCnbFNjju7vxXcY99AXf84zW9131dMDPkXTSO3o7zBw5eC3RaKsuhVg2K8ZYsT2ru/EtELnC
# data 2x4NPL+PH/EAjEHotbDk1LMXfMuE2MPFdMEV/2jMsxl2nwXfeerDIW4b9G7uDkuuv/KL+tLeSGHh
# data lRjDoPfFrgeYfftl31sQl0HE3/tFPZH3nrvgi4wX9x0Wjm3C8SOwaqbnZMIqcWzggu9qXAEd24S9
# data 8iZwnriopsCKfXAgwpoD8+V8XAIdSHl5IJJJsUNKejOmvDAwHfgTcVNY/nnI4a04LCmGyQVrP+T9
# data FaQ2x0UzKa/2H68e8tZDSmOckC1pE3ANceNYzgjc43GjWK56oA38Lr5d+gT2xoNej+ecj2QzP3Ev
# data fbf3xXqcXxl+7P853eXtxY5B2OWDVlcIHWPD1JOeC745YbwU7L0lXYLk6HOTIfWyh4Jd0aD3Gw+P
# data wV97eOm8r5BK6ObDLKdyB72x3QXp18Dmycz0V4vo93ykYYuipAL6a8YWxdMVo62fAO0BOkI5xlqi
# data BC+D6YDbAX+iJLKINTBPurZJjjmhP8L/CiNGpMU01ulz2LG2fp96aNC7rAt/jnzFPsGJKemHoL8q
# data w617r7zwU3HfXqGE3lIxynq0Ypz1eoXQmg95/gVy+YsrJOcvrrAcsFsfeos/1auYN4GnoYZEvsle
# data hJ7LQ6WOgrFKs8psX7niR+O8fve6HCSZHjHY8vNDBXROu0Da3CenmJ2OD99qPHCozUdiljNvzLb5
# data HqMxrfTQq/3H1mEvbx6iZEJ4QgJPfOwi+ZgLasw/dNZFnhJaVyzM/pyfiu2r68KSfG4sqXxoMsyg
# data qqFwoHvdIrh73D+79HY/Kf+ClmME9bNiehXTKzVMbgmH0K+GO1bRxcxby3xfPDOOS7tOO/e5I0QY
# data s11wYIqiCzQF/u/Vh/4C8TC2X7j7MVrYYl/0iHP6/jCM2yCel9Ax1lMuwYpI2E9EWHmWKOYdytgm
# data YsH3hHXX1mhHN6ykGxbZF2G/fea+oSXpIsdo2Bluu/rzQ8c470x+4mz9/v5D6a9d8AnGEhnuyQNv
# data JIa8Th9YRezYpsA+vRu4jtgAfRbodpY+DXQbS38GtJ2lTwJ9kqXfB/rd2Bg2py7g3oqNZrnLvipb
# data Tt0KWzbU84XBbPA9u2On0QHZG6D5PNgt3GM3KzBlP6Q8ExvLPrsXuHq2jAag61j6KaANLP040BqW
# data 3gp0BUvXAb2SpY1AL4uNYnP9vS/gIRSxCWw9DL5Ia/prmJZ7M63Khz5CHjuF5R/0oXV0dqJ1LBvc
# data 2ycng94oj8GGs68I+Ejglw6ivbR1ihqp1EHv6c7Ci3v7JARmhxrtqsD2cv9xtRyiiUKPBu4Fnnbn
# data lSKc4XPcoXQjeOaIlp6lW4HvcPOToyzis6Bf9XL/MXU2aMs9GIdM8nztdIKOxznTAdK1IK2MTqEk
# data g959btgja7BUKqUCsL0TuShPHdxFHgnchR5MF3jamN9/GfRK3ILkkHO8lEHv250SxvK/KMF9WGbF
# data FkV1hQPi1/0Vdri7K4gsTfndJbY2a1++8sL9WKN2N+Z93o1eDuZZp0EDe4LRg97jQ/U01tXuxlzf
# data vkFkEFvn7K94i/kZOtbqfff0Zuyh127AjgXKv9x5d/ug9y23nP7OiavZKV96vdiyp/+YajTE6jDb
# data lot3xcNzSZ2C5NCzg94YN/qfPjuVSrfPBKuffiBeg7mft8PsduM4bbsB+VQR6StXPCsm0AkVUY1E
# data ih7UALtHAeTQ2xn4TZiyFtRI1HzwXZiU37uNn7AgtpVKJeCFJh9YYHvlyqcrrJqAL8Ld6OZrUMNL
# data WFJB7zfbxdY9V15YdRbfQSqO9EtKw87wU1Nh/MvcuPrec6PBKd4lpZHuHNrGvD8Cj7Mhn/5LH5/6
# data OP43hdFtSFMM/fSZJBr3saIpXseaOtGUqw6eLKo9kCae4mTSLjpW1Ymn/MPRBPTXDgHs8b5NHA8+
# data KBpihp3Qy4/RoXSkRdQuSsG5VtW5nfbZHk+MSJe2QXwZ+lvws/jGocfxFew98+jxipqEWYop6Pdc
# data kdaPfYJllflhvpAGVRq5sq8e4xez6xUn5jSjU0BHyCecGbML9/6wi+jc3SJldv6D3oc7DTbehKnj
# data nyoUwc5/0Lu3M9IKe3/e67D3z2vlQ32wzHcckxTvODFufxfgVYDHADQAVQBKgJ9AzO6OJOQ/AZ4e
# data RUhWNCEvRxGSDfQZwJ0xhJwA+BPAEYCDAM0AewBeAHgJwMrSCPj7ANsB2iC/L1goB14EeYUC8ACE
# data LPaLYZ8BcE0c4L8HHBUO+w/AvQBeAAmkbwL4NcBBgBMAfwe4yIIT4FgEId+JoA0AqohAWWFRAfxX
# data IexfwDtXO8ZZP7CtL1kNPu/EH7Yooi2GkgHFFkWMRc9YSG0JvhGoZXb7NXCPs8ggpr3fwUSZHZFW
# data /J2Ged8/dvARm9C6v9B/9aODU+hZNM5/3iCuQxsPRlhnNKQpIiwYt1dcFjFxQoUrlM62kUShw5yE
# data +X3nOOpk/Jar10b6/LNifeHZ4rT41u10S19E9OgzEdL5NMrXuCpaigPU9fBd2yGandw85A0ZxDWn
# data soNk/t2BskkugeILiKQjt6+mfYrPnIEyJ7nqabktNFGcKWwT9lGCJqbEGKiJWJ53JnqXWIr8NFfd
# data UUGfmP+H8bt+8C4nZleoFEuSuGKOjGHpBFe7LZalY12HbWPBJpGOctXb4naFM7TQtcwWL72PRprn
# data kthwvh535CoecGIvCtle3Pa9/ODXlyKswiYZ9JalcN73koM4X7EvV9/An4q8f+CzS+HuTyLOwb7l
# data htfTg9HEfw7gLsbvtbaQ1qOhhHQAvAfwPsAHACdYeCIEf1fqoTcFdNiLeS2B30bEn58bCvB3n0hm
# data P3iqpzrCF1PQu5sVN7wvMvueTrtw31Sa2nnD294joNGPtXV84xwDtiiiKZoPNQtpCXw/gd9OcM9A
# data mC3RbzBL9FUS/KDOuElExCLmY7ANRuYjsFyCVPlanX6NUlfOHIjDTVDp1MraDYZAmlpp2sRRYVij
# data Gr/1u8X/8AGQ48d7txIMamOV3lgTSDHhJ4jlSoNBXVvJTcEP3cqVOh2Zz3xXN1sy0cSSGUuUtWs3
# data KNeqZ0s2azIWLE3frMlfPzc7c1a6upYh8ohJrcpQaTI2KGdLpIv0+rU6tWQB0yXS/I1zpVNzpkrT
# data JVImRbuhhpu2VG8uny8pNCprK5nkabnSW5ll1OjXaHVQ7LxsTqJBpzRjc6Con2prK/UPmaRkBUhp
# data 7PwMhdoEdVfXGMybOKn36ishG5XeaOIkrtCa1Uwzl6ur1Ea1kaFLjdq12lqGXKDXV2sDGvfqN2t1
# data OmXW9MxsiZwtVbK0TDI1OzM7XwIJM3LzJXUzcidL5hsMOvVP1WtKtOas6TkzM3NmSOQlRWX3LkmX
# data 6LTVaskitapaP5ntnSzohcxs/CdZoaxSGrXsI0RjNhtMs7OyyERT5kRdJXkIwsWlarNJpTSoJUVl
# data ZcskgcpJaOgfEcmcaAovW37/wvCbWKerRGaiSUSyzDWGLF1d9owMPX6Dqs6o2WDSqkilukq5QWcm
# data JiUYrp5pNQGr0GkDH49mrTPpa9MleFRTFvS4FugpWVNIFvRclsmky1KpjWZTlkqZgYS2Cp9SmzJV
# data RjPJyDDhh5OAzJCWgR+6ZmRoK3VqaEyWqioDmsR8yArcRFPGOqUx01xn5nDDwoAqfopKVqxYUr5g
# data 4fKycrp4yUICNjuX/fpzLtpFOZY3lxgDoziXBBozl6iYLpo7/HFuOX61ClNzLqlR1jFMgFqzCWo+
# data l2B7y6GHNs0lG0zqcqjJXFKp37AJukVfTWr1tWqi0ysr1ZXQGihcv6EWP/eFgieaJKgMKFCgae7E
# data zRskrMpcHAGYkBkB2WxwBuGSfLznQ+74uelcYlCaNUxVMmCOzSXqOoPWiDWaWJkxMceUMbFSMrFy
# data NvOfIJ1jknCT0BqysI1mda05Az+FnU20NZBTFtmorVTrs4hyQ6UWUBWoZBFmQDXmGt1tg61XmaGO
# data JrNRrawhWRtMxqw12tos9A7Q2sCd7V6gWGOBAYapxI41+zFuRgbb2RlsZ0MKNoz5FjpAMt0NNB7G
# data hVmra1UwOSEBBwBNdBPQtXo0BSCq1WqDUqfdqA7YKVOayqg3mQIk9ibJl4C5QEeTJSuzZ5QvuH/5
# data kvLC4qUky2DUg62qdVVZ6jo1yapUb8yq3QAOzqQ2Qn7TpjOGhOPD2lJgqFhzQmbYopBmjQpJ1q4C
# data 5O2mBXNVdMu8bnIBEwOzEHHMbCIIhy0NaZmEu4qIsHaSuRIpgWaY9UjNZbyCVES0ho25cK9V6TZU
# data wuw3gQ+oNQPW6B/KYL5dvlmx4WGAx4crwyQN8yolTl+mGKiKEQ2wNsBq1GDrRiSH14MfJP3rdQHq
# data eushzhqx+vZFYjW6/tW4JKyGNWH1zYUiOJ2zWLCiabmrpXcuhLN2/IjCrXVk9fBCEpTZHVeVH9G4
# data tcL8iMLwanOb+ObKw0kbXoE4ScMrEclYH5hiVdq1JAOGjOl8rtlI1qrNkoAHlqwoLlsoYaYvs2Ss
# data KIeZIfkZhAYw400/lzwsQQe9wcRVF+FX/CSQThYrawmtXkPuhZk432AEvIks3lALAEHChrWwkhpI
# data qcpMluo3EoVaRbKnTsvJnT5jZt6s+YULFAtp/H76r/5t/+55VnimDR6KszVh6GNaUUq2SNGZSWdL
# data K9VrpOlSvSlAapW1wOHRAcAHXIFZr9epNOBLM9YoTWqQsmcQgsLMmcAqjSoNtFBl3mDEh5Q1lTNy
# data pY+MnEQ5co1cI9fINXLh1TWakAMAZxYR8hXAPwAuAbgAugD6APoBrgEMAlB4nlxR4AwjPIME8UIW
# data 45kmkezZaXh82o17AufT4Xkj3LPg8dyRO50Ffz40cBbcp+xZ8Ed5dz4LnlQEzqpbybv9LPjKiAB9
# data TBQ4x6iZ3DoLHs+AJ+wZ8HNEt58B3xgeOAP+v3Rkd/kt8qR4BP5dCL60o8jN8/X+3zzJ+f/Q2c3/
# data m0c2/3ec1xz/L85rxvmMEBPyz89rxvmPcJT3z89rxvmK8Efyz89rxnmOUP8vzmtGf4HQ/C/Oa0b/
# data goB+B+XjfuS8ZvR/CP/qvObhObGb/8/Pa9aMCsDOjB/mxz2vGf0twr86r1kwLwB4ZlJwP3PPa+ae
# data U/rPzmtOLQrAvzqvGc8GRTD/yHnNw+cwM+eTLr3z+cp/5pzDjOvIpz+i9wHnzGE83wrPw8i+Q7l2
# data zjnMjE8vDTwYfA7zGe4ZxhXosOA/9cNyv+booU9bdt+d++Ui5xzmMtAru+/O4+Yit5+vjHr/zvnK
# data vwS9a+R/7vnKI9fINXKNXCPXyDVyjVwj18g1co1cI9fINXKNXCPXyDVyjVwj18g1co1c/93X/wLZ
# data 2U5bAJAGAA==
# LX06-MUSIC-PAYLOAD-END
