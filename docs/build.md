# 源码、测试和构建

## 如何选择源码

主目录保留音箱端开发工作树的相对结构，包括当时尚未打进量产系统的客户端改动。需要参考 RC164 系统界面时，在独立副本中将 [profiles/rc164](../profiles/rc164/) 下的文件按相对路径覆盖到仓库根目录。涉及守护、市场客户端、Web88、训练接口、路由检查与 OTA 构建，共 8 个文件。开发客户端的报修和脚本市场依赖未公开的服务，RC164 页面未启用它们。

顶层 [scripts](../scripts/) 是可上传的标准脚本。7 个脚本更新到 V20261218-sh165，其他 6 个沿用 V20261217-rc164。它们是兼容系统上的脚本更新，不代表新的固件版本。部分脚本内带 ARM 程序或压缩资源，编辑后要重新构建并校验。修改逻辑应从源码模板开始。

| 目标 | 在 kws/lx06-installer 下查看 |
| --- | --- |
| 电脑安装器和登录辅助 | 根目录 Go 文件、web/index.html、cmd/、third_party/go-webview2 |
| 服务启动、SSH 与守护 | hooks/init.d、hooks/ssh*.sh、hooks/robust/keeper.c、scripts/build_keeper.sh |
| 音箱 Web 服务 | hooks/webd/webd.c、index.html、各 .inc 接口、scripts/wake_models/build_webd.py |
| 唤醒和路由 | hooks/wakeword/openwakeword-detect.c、hooks/xiaoai/official-router.c、scripts/build_listen_window.sh、scripts/build_official_router.sh |
| 助手与音频 | runtime/dialogue-core、runtime/model-adapter/build_accounts.py、runtime/doubao、../scratch/xz-client-rewrite/scripts/build-armhf.sh |
| 记忆库 | runtime/memory/memory.c、store.h、manager.h、memory_mcp.sh.in、pack.py 和 stage.py |
| 媒体、米家和网络 | runtime/model-adapter 下的源脚本、build_combined_media.py、build_network_search_mcp.py，以及 runtime/music-provider |
| OTA | hooks/upgrade/ota-policy.h、ota-transaction.h、ota-verify.c、scripts/wake_models/build_ota.py |

## 验证下载与局部测试

建议在 Linux 或 WSL 下使用 Git 获取代码，关闭自动换行转换。仓库根的清单列出除清单自身以外的每个发布文件。先执行以下检查。

```sh
sha256sum -c SHA256SUMS.txt
for f in scripts/*.sh; do sh -n "$f" || exit 1; done
cd kws/lx06-installer
go test .
python3 -B tests/test_memory_mcp.py
python3 -B tests/test_mijia_mcp.py
python3 -B -m unittest discover -s tests -p test_account_mcp_routes.py
```

需要对应 go.mod 的 Go 工具链、Python 3、POSIX shell、主机 C 编译器及测试所需 SQLite 开发库等。安装器根包在 Windows 下检查，脚本和记忆测试在 Debian 下检查。主机测试以模拟设备和临时库运行，不能验证扬声器出声、真实设备灯态、网络服务可用性或闪存写入。其他目录的集成测试可能需要实机，执行前先阅读源码。

## ARM 运行环境

音箱运行 ARMv7 hard-float，需要与设备 glibc 2.25 和运行库兼容的交叉工具链。以记忆程序为例，准备自己的 sysroot，在安装器源码根目录执行下列命令。脚本会从 sysroot 读取 libsqlite3、libc 和 libgcc，并使用交叉工具链的启动文件。

```sh
export LX06_SYSROOT=/path/to/your/armhf-sysroot
sh runtime/memory/build.sh build/memory memory
arm-linux-gnueabihf-readelf -V build/memory/memory
```

打包前还要核对目标固件的动态链接器、符号版本、依赖和脚本调用协议。stage.py 需要基线脚本、输出目录、重编的小智和豆包程序。旧版本构建入口中有历史路径和配套材料要求，不能把不同版本的组件随意混装。

## 整机边界

- 不提供原厂分区、私有库、OEM sysroot、设备专用材料、云端服务、签名私钥、SSH 主机私钥、登录态、用户录音、训练数据、私人配置或历史构建产物。仓库中的验证公钥只用于验证。部分历史安装辅助程序需另行构建其嵌入文件。
- 设备初始密码替换为占位文本，SSH 基础镜像构建入口有显式停止保护。配置独立的强密码、匹配的口令校验值、设备专属主机密钥和可信签名链后才能准备镜像。不要将占位值或示例作为生产密码，不要复用其他设备的主机私钥。
- 线刷系统、写入 SSH 配置后的镜像以及 OTA 内的 root.squashfs 都应逐个核验 SquashFS v4、XZ、131072 字节压缩块。38 MiB 槽保留两个 128 KiB 擦除块，系统镜像上限为 39,583,744 字节。增强线刷系统与 OTA 系统还需比较 SHA-256。整包压缩大小不能代替槽大小检查。
- 升级策略涉及设备型号、活动槽、启动槽、DATA 布局、安全模式、健康窗口、闪存几何和坏块。还需检查旧版升级、空间不足、断流和错误包拒绝。源码测试没有替代这些整机验收。
- 构建前检查版本脚本是否依赖外部输入或会写入设备。此仓库可以查阅、修改和测试独立模块，不能仅凭公开文件复现已签名整机发行包。

## 第三方组件

保留组件自带的版权和许可文件，包括 [Edge TTS](../kws/lx06-installer/runtime/model-adapter/edge-tts/)、[Dropbear](../kws/lx06-installer/hooks/unified/dropbear-2017.75/)、[WebView2 绑定及加载器](../kws/lx06-installer/third_party/go-webview2/) 和 [libfvad](../kws/lx06-installer/runtime/dialogue-core/vendor/libfvad/)。Edge TTS 由兼容固件内置，无需单独安装。重新分发前需核查对应组件的许可、源码与重新链接要求。仓库没有为全部代码另行指定统一许可。
