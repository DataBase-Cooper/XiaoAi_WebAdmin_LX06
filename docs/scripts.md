# 配套脚本和配置字段

以下清单按上传脚本的扩展声明生成。每个文件单独上传。按钮可能按登录状态或配置显示，表内也列出脚本与 Web88 交换状态使用的隐藏字段。密码、令牌和登录凭据不列出默认值。不要把旧版配置整份复制到不同声明的脚本。

- [aux_focus.sh](#aux_focus)
- [chatgpt_account.sh](#chatgpt_account)
- [deepseek_account.sh](#deepseek_account)
- [doubao_watch.sh](#doubao_watch)
- [grok_account.sh](#grok_account)
- [mcp_task_watch.sh](#mcp_task_watch)
- [memory_mcp.sh](#memory_mcp)
- [mijia_mcp.sh](#mijia_mcp)
- [news_mcp.sh](#news_mcp)
- [online_music_mcp.sh](#online_music_mcp)
- [open-door.sh](#open-door)
- [super_xiaoai_account.sh](#super_xiaoai_account)
- [xz_watch.sh](#xz_watch)

## aux_focus

**AUX** · [aux_focus.sh](../scripts/aux_focus.sh) · V20261217-rc164

打开后在对话或媒体任务期间请求音频优先权，空闲时归还 AUX。关闭后沿用原厂行为。外接有线音源与播放停止仍需要按硬件批次实测。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 对话、播放和脚本优先于 AUX | `aux_priority` | 勾选 |

**操作与接口**　读取配置（`load`）、保存配置（`save`）

## chatgpt_account

**ChatGPT · 账户与语音** · [chatgpt_account.sh](../scripts/chatgpt_account.sh) · V20261218-sh165

从登录入口开始授权，在受信任的本地页面完成回调，检查状态并获取模型后再测试。退出会影响下一轮调用。

登录账户 → 官网授权 → 粘贴回调地址 → 完成登录。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 授权回调地址（粘贴官网跳转后的完整地址） | `auth_callback` | 敏感输入，最多 2048 字节 |
| 对话模型 | `model` | 选择，最多 128 字节 |
| 测试问题 | `question` | 多行 |
| 小爱通道词（留空关闭） | `official_wake` | 文本 |
| 打断方式 | `MODEL_BARGE_ANY` | 选择，打断词 / 人声 |
| 打断词 | `MODEL_INTERRUPT` | 文本 |
| 结束词 | `MODEL_GOODBYE` | 文本 |
| 播报声音 | `MODEL_TTS_VOICE` | 选择，最多 96 字节 |
| 唤醒后问候语（每行一句，最多 5 句，随机播放） | `MODEL_GREETING` | 多行，最多 240 字节 |
| 预留换气时间 | `MODEL_PAUSE_MS` | 选择，0.4 秒 / 0.6 秒（推荐） / 0.8 秒 / 1 秒 / 1.5 秒 / 1.6 秒（原设置） / 2 秒 / 3 秒 / 4 秒 / 5 秒 / 8 秒 |
| 无交互退出时间（秒） | `MODEL_IDLE_SECONDS` | 数值，1 至 3600 |
| 最长会话时间（秒） | `MODEL_MAX_SECONDS` | 数值，1 至 86400 |
| 语音响应优化 | `MODEL_TTS_YIELD` | 选择 |
| 播报节奏 | `MODEL_SPEECH_FLOW` | 选择 |
| 识别调试日志（含说话内容） | `MODEL_TRACE_ASR` | 选择 |
| MCP 扩展 | `MODEL_MCP_SCRIPTS` | 多行 |
| MCP 脚本目录 | `MODEL_MCP_CATALOG` | 选择 |
| request | `request` | 多行，最多 8192 字节 |
| prompt | `prompt` | 多行，最多 2048 字节 |
| response | `response` | 多行，最多 8192 字节 |
| invocation | `invocation` | 多行，最多 64 字节 |
| status | `status` | 多行，最多 64 字节 |

**操作与接口**　登录账户（`login`）、完成登录（`complete-login`）、账户状态（`status`）、更新模型列表（`models`）、文字测试（`test`）、退出本地账户（`logout`）、读取当前配置（`load`）、保存配置（`save`）、extract（`extract`）、understand（`understand`）

## deepseek_account

**DeepSeek · 账户与语音** · [deepseek_account.sh](../scripts/deepseek_account.sh) · V20261218-sh165

按界面选择短信或账号登录，完成验证后可检查状态、测试文字问题、配置音色和工具。

说“小爱同学，深度思考”开始对话。保存后下次对话生效。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 邮箱或手机号 | `account` | 文本，最多 254 字节 |
| 短信验证码（6 位） | `sms_code` | 敏感输入，最多 6 字节 |
| DeepSeek 登录密码 | `password` | 敏感输入，最多 256 字节 |
| 手机国际区号（邮箱登录忽略） | `area_code` | 文本，最多 4 字节 |
| 测试问题 | `question` | 多行，最多 1800 字节 |
| 小爱通道词（留空关闭） | `official_wake` | 文本 |
| 模型（DeepSeek 官网自动匹配） | `MODEL_ID` | 选择，最多 128 字节 |
| 深度推理（等待更久） | `DS_THINKING` | 选择，最多 450 字节 |
| 打断方式 | `MODEL_BARGE_ANY` | 选择，最多 450 字节，打断词 / 人声 |
| 打断词 | `MODEL_INTERRUPT` | 文本，最多 450 字节 |
| 结束词 | `MODEL_GOODBYE` | 文本，最多 450 字节 |
| 播报声音 | `MODEL_TTS_VOICE` | 选择，最多 96 字节 |
| 唤醒后问候语（每行一句，最多 5 句，随机播放） | `MODEL_GREETING` | 多行，最多 240 字节 |
| 预留换气时间 | `MODEL_PAUSE_MS` | 选择，0.4 秒 / 0.6 秒（推荐） / 0.8 秒 / 1 秒 / 1.5 秒 / 1.6 秒（原设置） / 2 秒 / 3 秒 / 4 秒 / 5 秒 / 8 秒 |
| 无交互退出时间（秒） | `MODEL_IDLE_SECONDS` | 数值，最多 450 字节，1 至 3600 |
| 最长会话时间（秒） | `MODEL_MAX_SECONDS` | 数值，最多 450 字节，1 至 86400 |
| 语音响应优化 | `MODEL_TTS_YIELD` | 选择，最多 450 字节 |
| 识别调试日志（含说话内容） | `MODEL_TRACE_ASR` | 选择，最多 450 字节 |
| MCP 扩展 | `MODEL_MCP_SCRIPTS` | 多行 |
| MCP 脚本目录 | `MODEL_MCP_CATALOG` | 选择 |
| request | `request` | 多行，最多 8192 字节 |
| prompt | `prompt` | 多行，最多 2048 字节 |
| response | `response` | 多行，最多 8192 字节 |
| invocation | `invocation` | 多行，最多 64 字节 |
| status | `status` | 多行，最多 64 字节 |

**操作与接口**　发送验证码（`send_sms`）、验证码登录（`sms_login`）、密码登录（`login`）、检查登录（`status`）、文字测试（`test`）、打开官网（`website`）、退出本地账户（`logout`）、读取状态（`load`）、保存对话设置（`save`）、extract（`extract`）、understand（`understand`）

## doubao_watch

**豆包 · 对话设置** · [doubao_watch.sh](../scripts/doubao_watch.sh) · V20261218-sh165

配置本人有权使用的实时语音服务和音色，测试打断和回声保护。服务可能按用量收费。

多个词用逗号分隔。保存后下次对话生效。人声模式可能受环境声音影响。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 打断方式 | `DB_BARGE_ANY` | 选择，打断词 / 人声 |
| 打断音量门槛 | `DB_BARGE_RMS` | 数值，400 至 8000 |
| 回声保护 | `DB_ECHO_PROTECTION` | 选择，标准 / 增强 |
| 打断词 | `DB_INTERRUPT` | 文本 |
| 结束词 | `DB_GOODBYE` | 文本 |
| 小爱通道词（留空关闭） | `official_wake` | 文本 |
| 唤醒后问候语 | `DB_GREETING` | 文本，最多 450 字节 |
| MCP 扩展 | `DB_MCP_SCRIPTS` | 多行，最多 2048 字节 |
| 可用的 MCP 脚本 | `DB_MCP_CATALOG` | 选择，最多 64 字节 |
| 豆包 API Key（留空保留原值） | `DB_API_KEY` | 敏感输入，最多 512 字节 |
| 豆包连接地址 | `DB_ENDPOINT` | 文本，最多 768 字节 |
| 豆包音色 ID | `DB_VOICE` | 文本，最多 100 字节 |
| 角色与回复要求 | `DB_INSTRUCTIONS` | 多行，最多 600 字节 |
| 无交互退出时间（秒） | `DB_IDLE_SECONDS` | 数值，1 至 3600 |
| 最长会话时间（秒） | `DB_MAX_SECONDS` | 数值，1 至 86400 |
| 播放回复 | `DB_PLAYBACK` | 选择 |
| 回复音频格式 | `DB_AUDIO_FORMAT` | 选择，Opus（推荐） / PCM |
| 起播缓冲 | `DB_PLAYBACK_BUFFER_MS` | 数值，100 至 1000 |
| 唱歌能力 | `DB_ENABLE_MUSIC` | 选择 |
| 识别调试日志（含说话内容） | `DB_TRACE_ASR` | 选择 |

**操作与接口**　读取当前配置（`load`）、保存设置（`save`）、验证连接（`verify-key`）、重新生成问候（`regenerate-greeting`）

## grok_account

**Grok · 账户与语音** · [grok_account.sh](../scripts/grok_account.sh) · V20261218-sh165

先登录并读取可用模型，使用测试按钮检查会话。可分别配置语音、换气、问候与本地扩展。

选择模型后保存。多个词用逗号分隔。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 对话模型 | `model` | 选择，最多 128 字节 |
| 测试问题 | `question` | 多行 |
| 小爱通道词（留空关闭） | `official_wake` | 文本 |
| 打断方式 | `MODEL_BARGE_ANY` | 选择，打断词 / 人声 |
| 打断词 | `MODEL_INTERRUPT` | 文本 |
| 结束词 | `MODEL_GOODBYE` | 文本 |
| 播报声音 | `MODEL_TTS_VOICE` | 选择，最多 96 字节 |
| 唤醒后问候语（每行一句，最多 5 句，随机播放） | `MODEL_GREETING` | 多行，最多 240 字节 |
| 预留换气时间 | `MODEL_PAUSE_MS` | 选择，0.4 秒 / 0.6 秒（推荐） / 0.8 秒 / 1 秒 / 1.5 秒 / 1.6 秒（原设置） / 2 秒 / 3 秒 / 4 秒 / 5 秒 / 8 秒 |
| 无交互退出时间（秒） | `MODEL_IDLE_SECONDS` | 数值，1 至 3600 |
| 最长会话时间（秒） | `MODEL_MAX_SECONDS` | 数值，1 至 86400 |
| 语音响应优化 | `MODEL_TTS_YIELD` | 选择 |
| 播报节奏 | `MODEL_SPEECH_FLOW` | 选择 |
| 识别调试日志（含说话内容） | `MODEL_TRACE_ASR` | 选择 |
| MCP 扩展 | `MODEL_MCP_SCRIPTS` | 多行 |
| MCP 脚本目录 | `MODEL_MCP_CATALOG` | 选择 |
| request | `request` | 多行，最多 8192 字节 |
| prompt | `prompt` | 多行，最多 2048 字节 |
| response | `response` | 多行，最多 8192 字节 |
| invocation | `invocation` | 多行，最多 64 字节 |
| status | `status` | 多行，最多 64 字节 |

**操作与接口**　登录账户（`login`）、账户状态（`status`）、更新模型列表（`models`）、文字测试（`test`）、退出本地账户（`logout`）、读取当前配置（`load`）、保存配置（`save`）、extract（`extract`）、understand（`understand`）

## mcp_task_watch

**后台 MCP 任务** · [mcp_task_watch.sh](../scripts/mcp_task_watch.sh) · V20261217-rc164

只使用可信服务，给任务令牌最小权限。把工具名称与固定 JSON 预先写好，超时后先查任务是否已经执行，再决定是否重试。

先填写 MCP 服务地址、工具名称和 JSON 参数，按需填写访问令牌，再设置通道词并保存。例如将通道词设为「运行后台测试」，唤醒后就说「运行后台测试」。请完整说出已保存的口令。口令留空时不触发，语音不能改写任务参数。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 调用方式 | `mcp_route` | 选择，本地直连 / 云端 AI 判断 |
| 小爱通道词（留空关闭） | `official_command` | 文本，最多 240 字节 |
| MCP 服务地址 | `endpoint` | 文本，最多 512 字节 |
| 访问令牌（可选） | `token` | 敏感输入，最多 512 字节 |
| 工具名称 | `tool` | 文本，最多 96 字节 |
| 工具参数（JSON） | `arguments` | 文本，最多 1024 字节 |
| 最长执行时间（秒） | `timeout` | 数值，10 至 600 |

**操作与接口**　读取配置（`load`）、保存（`save`）

## memory_mcp

**共享记忆与提醒** · [memory_mcp.sh](../scripts/memory_mcp.sh) · V20261218-sh165

使用前请阅读[共享记忆说明](memory.md)。修改或删除前先确认本页内容，语音提醒单独管理。

留空可查全部。家居口令示例 “哪个房间太暗了” 对应 “打开这个房间的灯”。保存口令不会执行动作。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 关键词 | `keyword` | 文本，最多 96 字节 |
| 本页记录 | `entries` | 多行，最多 2048 字节 |
| 页面标记 | `cursor` | 文本，最多 160 字节 |
| 已有记录 | `has_rows` | 文本 |
| 列表类型 | `mode` | 文本 |
| 确认删除本页全部原记录 | `erase` | 勾选 |
| 确认新增或修改家居口令（仅支持已绑定的冲厕、灯或风扇） | `approve` | 勾选 |
| 允许已确认的家居口令 | `allow_home` | 勾选 |
| 用小爱语音朗读具体提醒事项（房间内可听见） | `speak_details` | 勾选 |

**操作与接口**　重新读取（`load`）、查询记忆（`find`）、查家居口令（`rules`）、上一页（`prev`）、下一页（`next`）、保存更改（`save`）

## mijia_mcp

**智能家居** · [mijia_mcp.sh](../scripts/mijia_mcp.sh) · V20261218-sh165

设置实际房间，选择本地直连或云端判断。自定义设备可以委托小爱执行、查询、交给已授权脚本或标记不支持。先用状态查询核实房间和设备。

先在米家绑定设备。控制时可说「打开客厅大灯」，查询可说「客厅大灯开着吗」，请换成家里的实际房间和设备名。定闹钟可说「明天早上七点叫醒我」，设提醒可说「五分钟后提醒我喝水」。自定义口令请在「自定义设备」里选择对应操作并保存。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 调用方式 | `mcp_route` | 选择，本地直连 / 云端 AI 判断 |
| 音箱所在房间（选填） | `speaker_room` | 文本，最多 96 字节 |
| 控制后结束对话（小智/豆包/超级小爱控制完成后自动退出，无需再说结束词） | `end_dialog_after_control` | 勾选 |
| 自定义设备 | `manual_devices` | 多行 |
| 设备动作脚本 | `device_scripts` | 选择 |

**操作与接口**　读取配置（`load`）、保存配置（`save`）

## news_mcp

**网络搜索** · [news_mcp.sh](../scripts/news_mcp.sh) · V20261217-rc164

时间、天气和新闻有不同的触发词。填写默认城市和缓存时间。指定视频平台时优先使用媒体脚本。

查天气可以说「查询北京天气预报」或「明天会下雨吗」，听新闻说「今天有什么新闻」，查时间说「现在几点」。不说城市时用下方默认城市。「播放」「我要听」「来一首」用于点歌，查天气请用「查询」或「播报」。使用小爱同学时请打开「小爱网络搜索」。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 调用方式 | `mcp_route` | 选择，本地直连 / 云端 AI 判断 |
| 天气默认城市 | `weather_city` | 文本，最多 64 字节 |
| 小爱网络搜索（打开小爱也会用该插件） | `official_news` | 勾选 |
| 缓存时间（秒） | `network_cache_seconds` | 数值，600 至 604800 |
| 通道词（MCP / 小爱共用） | `mcp_channel_words` | 多行，最多 760 字节 |

**操作与接口**　读取配置（`load`）、保存配置（`save`）

## online_music_mcp

**抖音/B站** · [online_music_mcp.sh](../scripts/online_music_mcp.sh) · V20261217-rc164

全局设置控制登录和切换。音乐、故事与视频各自有通道词和源优先级。不同类别的队列独立，播放器共享。清除已听记录会影响后续随机选择。

音乐 · 播放春天的故事／来点轻音乐<br>上一首、下一首、单曲循环、取消单曲循环<br>热门歌曲、流行歌曲、经典老歌、影视歌曲、儿歌<br>摇滚乐、民谣、古风歌曲、说唱、爵士乐、DJ舞曲<br>戏曲、红歌民歌、粤语歌曲、闽南语歌曲、英文歌曲、日韩歌曲<br>轻音乐、伤感情歌、治愈或励志、欢快或轻松、车载音乐、运动健身、广场舞<br><br>故事 · 讲小猪佩奇第3集／讲个睡前故事<br>下一集、再讲一遍、故事循环、取消故事循环<br>睡前故事、绘本故事、习惯养成、科普故事、动物故事、恐龙故事<br>童话故事、寓言故事、侦探冒险、成语故事、神话故事、民间故事<br>历史故事、诗词国学、西游记、三国故事、经典名著<br><br>搜索 · 抖音搜索新闻／B站播放航拍<br>视频搜索按优先级，指定平台不切换<br>首页倒序，播完停。<br>上一条、下一条、重播、单条循环、整页循环、取消循环<br><br>停播 · 不听了

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 调用方式 | `mcp_route` | 选择，本地直连 / 云端 AI 判断 |
| 抖音登录凭据（请用小爱-抖音登录工具） | `douyin_cookie` | 敏感输入，最多 2048 字节 |
| 下一条切换词 | `next_words` | 文本，最多 256 字节 |
| 命令后结束对话（小智/豆包/超级小爱） | `end_dialog_next` | 勾选 |
| 上一条切换词 | `previous_words` | 文本，最多 256 字节 |
| 命令后结束对话（小智/豆包/超级小爱） | `end_dialog_previous` | 勾选 |
| 结束播放词 | `stop_words` | 文本，最多 256 字节 |
| 命令后结束对话（小智/豆包/超级小爱） | `end_dialog_stop` | 勾选 |
| 单条循环词 | `single_words` | 文本，最多 256 字节 |
| 命令后结束对话（小智/豆包/超级小爱） | `end_dialog_single` | 勾选 |
| 取消单条循环词 | `cancel_single_words` | 文本，最多 256 字节 |
| 命令后结束对话（小智/豆包/超级小爱） | `end_dialog_cancel_single` | 勾选 |
| 音乐通道词（MCP / 小爱） | `mcp_channel_words` | 多行，最多 1536 字节 |
| 音乐源优先级 | `music_source_priority` | 选择，哔哩哔哩优先（抖音兜底） / 抖音优先（哔哩哔哩兜底） / 仅使用哔哩哔哩 / 仅使用抖音 |
| 音乐预检时长（秒） | `preflight_seconds` | 数值，1 至 5 |
| 小爱点歌（打开小爱也会用该插件） | `official_music` | 勾选 |
| 故事通道词（MCP / 小爱） | `official_command` | 多行，最多 1024 字节 |
| 故事源优先级 | `story_source_priority` | 选择，抖音优先（哔哩哔哩兜底） / 哔哩哔哩优先（抖音兜底） / 仅使用哔哩哔哩 / 仅使用抖音 |
| 故事预检时长（秒） | `story_preflight_seconds` | 数值，1 至 5 |
| 小爱讲故事（打开后小爱同学也会用该插件讲故事） | `official_story` | 勾选 |
| 跳过已听过的故事（随机点播跳过已听故事，指定故事名仍可重复点播） | `skip_played` | 勾选 |
| 搜索通道词（MCP / 小爱） | `video_channel_words` | 多行，最多 640 字节 |
| 搜索源优先级（仅视频搜索） | `video_source_priority` | 选择，哔哩哔哩优先（抖音兜底） / 抖音优先（哔哩哔哩兜底） / 仅使用哔哩哔哩 / 仅使用抖音 |

**操作与接口**　读取配置（`load`）、保存（`save`）、哔哩哔哩 App 扫码登录（`bilibili-login`）、退出哔哩哔哩登录（`bilibili-logout`）、检测抖音登录（`douyin-check`）、保存抖音凭据（`douyin-save-cookie`）、退出抖音登录（`douyin-logout`）、清空已听故事记录（`story-clear-played`）

## open-door

**门禁账户** · [open-door.sh](../scripts/open-door.sh) · V20261217-rc164

仅绑定本人有权操作的门禁。未配置的设备保持关闭。服务受理后仍须现场核实，勿将门禁设为普通记忆动作。

先填写门禁账户和登录设备标识，再填写对应门的设备标识并保存。小爱通道词例如「打开小区门」，请按实际配置使用。要通过米家调用，请在「自定义设备」中绑定对应的门禁动作。设备标识留空会关闭对应入口，指令发出后请现场确认门的状态。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 手机号 | `phone` | 文本，最多 20 字节 |
| 密码 | `password` | 敏感输入，最多 128 字节 |
| 小爱通道词（留空关闭） | `official_command` | 文本，最多 240 字节 |
| 登录设备标识（deviceId，小爱与 MCP 共用） | `mcp_client_id` | 文本，最多 96 字节 |
| 玻璃门设备标识（equipmentId，留空关闭） | `mcp_glass_id` | 文本，最多 96 字节 |
| 小区门设备标识（equipmentId，留空关闭） | `mcp_community_id` | 文本，最多 96 字节 |
| 设备类型标志（equipmentFlag，默认 2） | `equipment_flag` | 文本，最多 8 字节 |

**操作与接口**　读取配置（`load`）、保存（`save`）

## super_xiaoai_account

**超级小爱 · 账户与语音** · [super_xiaoai_account.sh](../scripts/super_xiaoai_account.sh) · V20261217-rc164

使用自己的小米账户完成登录，遇到二次验证时在本机输入验证码。通过文字测试检查新闻、天气与工具路由。

登录小米账号后可连续对话。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 小米账号（手机号 / 邮箱 / 小米 ID） | `account` | 文本，最多 254 字节 |
| 小米账号密码 | `password` | 敏感输入，最多 256 字节 |
| 短信 / 邮箱验证码（触发二次验证后填入） | `verify_code` | 敏感输入，最多 16 字节 |
| 小爱通道词（留空关闭） | `official_wake` | 文本 |
| 对话模型 | `MODEL_ID` | 选择，最多 128 字节 |
| 深度思考 | `SX_DEEP_THINKING` | 选择，最多 1 字节 |
| MCP 扩展 | `SX_MCP_SCRIPTS` | 多行，最多 2048 字节 |
| 可用的 MCP 脚本 | `SX_MCP_CATALOG` | 选择，最多 64 字节 |
| 打断词 | `MODEL_INTERRUPT` | 文本，最多 450 字节 |
| 结束词 | `MODEL_GOODBYE` | 文本，最多 450 字节 |
| 播报声音 | `MODEL_TTS_VOICE` | 选择，最多 96 字节 |
| 唤醒后问候语（每行一句，最多 5 句，随机播放） | `MODEL_GREETING` | 多行，最多 240 字节 |
| 预留换气时间 | `MODEL_PAUSE_MS` | 选择，0.4 秒 / 0.6 秒（推荐） / 0.8 秒 / 1 秒 / 1.5 秒 / 1.6 秒（原设置） / 2 秒 / 3 秒 / 4 秒 / 5 秒 / 8 秒 |
| 无交互退出时间（秒） | `MODEL_IDLE_SECONDS` | 数值，最多 450 字节，1 至 3600 |
| 最长会话时间（秒） | `MODEL_MAX_SECONDS` | 数值，最多 450 字节，1 至 86400 |
| 语音响应优化 | `MODEL_TTS_YIELD` | 选择，最多 450 字节 |
| 识别调试日志（含说话内容） | `MODEL_TRACE_ASR` | 选择，最多 450 字节 |
| 文字测试（支持测试天气/新闻/MCP） | `question` | 多行，最多 1800 字节 |
| request | `request` | 多行，最多 8192 字节 |
| prompt | `prompt` | 多行，最多 2048 字节 |
| response | `response` | 多行，最多 8192 字节 |
| invocation | `invocation` | 多行，最多 64 字节 |
| status | `status` | 多行，最多 64 字节 |

**操作与接口**　密码登录（`login`）、验证码登录（`verify_login`）、重发验证码（`resend_code`）、保存对话设置（`save`）、检查登录与额度（`status`）、文字测试（`test`）、退出本地账户（`logout`）、读取状态（`load`）、extract（`extract`）、understand（`understand`）

## xz_watch

**小智 · 对话设置** · [xz_watch.sh](../scripts/xz_watch.sh) · V20261218-sh165

连接服务后按需完成绑定。首次排查先看连接与绑定状态，再检查本机 MCP 清单和发声。问候语可重新生成并试听。

多个词用逗号分隔，保存后下次对话生效。问候留空由小智自然应答；修改问候或服务器音色后点击「重新生成问候」，可逐条试听。

| 设置 | 字段 | 类型和范围 |
| --- | --- | --- |
| 打断方式 | `XZ_BARGE_ANY` | 选择，打断词 / 人声 |
| 打断音量门槛 | `XZ_BARGE_RMS` | 数值，400 至 8000 |
| 打断词 | `XZ_INTERRUPT_TEXT` | 文本 |
| 结束词 | `XZ_GOODBYE_TEXT` | 文本 |
| 小爱通道词（留空关闭） | `official_wake` | 文本 |
| 预留换气时间 | `XZ_LISTEN_PAUSE_MS` | 选择，关闭（自动断句） / 1 秒 / 1.5 秒 / 2 秒 / 3 秒 / 4 秒 / 5 秒 / 8 秒 |
| 换气结束词 | `XZ_LISTEN_END_WORD` | 文本，最多 64 字节 |
| 旧版米家启用值 | `XZ_HOME_MCP` | 选择 |
| 旧版米家脚本 | `XZ_HOME_MCP_SCRIPT` | 选择，最多 80 字节 |
| MCP 扩展 | `XZ_MCP_SCRIPTS` | 多行 |
| 唤醒后问候语 | `XZ_WAKE_GREETINGS` | 多行，最多 1600 字节 |
| 可用的 MCP 脚本 | `XZ_MCP_CATALOG` | 选择，最多 64 字节 |
| 声音增益（0.00 dB 无增益） | `XZ_INPUT_GAIN_DB` | 数值，-12 至 12 |
| 连接令牌（留空保留原值） | `XZ_ACCESS_TOKEN` | 敏感输入，最多 512 字节 |
| 无交互退出时间（毫秒，0 禁用） | `XZ_IDLE_TIMEOUT_MS` | 数值，0 至 86400000 |
| 长任务连接保留（分钟，0 关闭） | `XZ_KEEPALIVE_MINUTES` | 数值，0 至 120 |
| MCP 自动查询 | `XZ_MCP_TASK_AUTO` | 选择 |
| 备用查询指令（可留空） | `XZ_MCP_TASK_QUERY` | 文本，最多 160 字节 |
| 最长会话时间（秒） | `XZ_MAX_SESSION_SECONDS` | 数值，1 至 86400 |
| 播放回复 | `XZ_PLAYBACK` | 选择 |
| 连接超时（毫秒） | `XZ_CONNECT_TIMEOUT_MS` | 数值，1000 至 60000 |
| 等待麦克风（毫秒） | `XZ_MIC_WAIT_MS` | 数值，0 至 120000 |
| 尾音保护（毫秒，0 关闭） | `XZ_PLAYBACK_TAIL_MUTE_MS` | 数值，0 至 5000 |
| 结束词后等待回复（毫秒） | `XZ_GOODBYE_WAIT_MS` | 数值，0 至 30000 |
| 结束回复关闭期限（毫秒） | `XZ_GOODBYE_CLOSE_MS` | 数值，500 至 30000 |
| 退出时播放收尾期限（毫秒） | `XZ_PLAYBACK_DRAIN_MS` | 数值，100 至 30000 |
| 旧版在线音乐 | `XZ_ONLINE_MUSIC` | 选择 |

**操作与接口**　读取当前配置（`load`）、保存配置（`save`）、检查绑定（`bind`）、重新生成问候（`xz-greeting-refresh`）、试听（`xz-greeting-preview`）
