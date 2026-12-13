# Ghost Stage Shuffle

《铁拳 8》超级幽灵战自动换场插件 · Windows x64 · Steam Build `26651490` · UE4SS `4.0.0`

在结算菜单选择「与下个对手对战」，确认另一名幽灵后，游戏会随机选择新场地。首战仍可自行选场。取消换人或再战原对手时保留原场地。无需快捷键和后台服务。

**English** · In TEKKEN 8 Super Ghost Battle, confirming a different ghost draws a new stage. Rematches and cancellations keep the current stage. Pick the opening arena as usual.

[中文插件说明](release/使用说明.md) · [English add-on guide](release/README.md) · [MSI build and tests](setup/MSI.md)

## 安装方式

下表列出构建生成的文件。GitHub 的 **Download ZIP** 下载的是源码。请退出游戏后选择一种安装方式。

| 文件名结尾 | 适合的环境 | 安装方法 |
| --- | --- | --- |
| `-x64.msi` | 希望使用 Windows 安装、修复和卸载功能 | 内置 UE4SS。打开后确认 Steam 游戏目录并安装。 |
| `-Portable-x64.zip` | 全新安装 | 内置 UE4SS。将压缩包中的 `Polaris` 合并到含 `TEKKEN 8.exe` 的游戏根目录。 |
| `-UE4SS.zip` | 已安装兼容的 UE4SS 4.0.0 | 仅复制插件，按[说明](release/使用说明.md)操作。 |

已有其他 Mod 时，请保留原有加载器、配置和 Mod 列表。免安装包会写入 `dwmapi.dll`、`UE4SS-settings.ini` 和 `mods.txt`，直接覆盖可能影响其他 Mod。

本项目针对本地超级幽灵战，建议离线使用。加载器会随游戏启动，插件不检查 Steam 的在线状态。游戏更新后若主程序哈希不匹配，插件将停用换场功能。日志保存在 `%LOCALAPPDATA%\GhostStageShuffle\Logs`。

## 从源码构建 · Build from source

使用 Windows x64 和 **Python 3.12 x64**。MSI 脚本使用该版本自带的 `msilib`。在仓库根目录运行以下 PowerShell 命令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe release_mod.py
.\.venv\Scripts\python.exe test_release.py -v
```

这一步生成插件 ZIP 并用模拟对局测试换场逻辑，无需游戏或 UE4SS 安装。编译器由固定版本的 `ziglang` 提供。

要构建内置加载器的 ZIP 和 MSI，请将 [UE4SS 4.0.0](https://github.com/UE4SS-RE/RE-UE4SS/releases/tag/v4.0.0) 的标准发行压缩包以 `UE4SS_v4.0.0.zip` 文件名放在仓库根目录。构建脚本会核对 `runtime.py` 中的 SHA-256。随后执行以下命令。

```powershell
.\.venv\Scripts\python.exe setup\package_portable.py
.\.venv\Scripts\python.exe setup\package_msi.py
```

生成的压缩包、安装包和校验文件都在 `dist`。可选的旧版 WinForms 安装器由 `setup\build.py` 构建。安装器集成测试需要本机具备匹配的游戏版本，请参阅 [MSI 测试说明](setup/MSI.md)。

## 代码结构

- `src/ghost.c` 处理对手确认、再战判断和随机选场。仅在同一对局的对手变更得到验证时请求换场。
- `ghost_common.h` 校验游戏版本并读取当前对局状态。
- `release/main.lua` 是 UE4SS 入口，`release/log.h` 记录本地事件。
- `src/fixture.c` 和 `test_release.py` 使用模拟数据验证插件。
- `setup/` 包含打包脚本、安装界面和集成测试。

## 第三方组件

非官方项目。请查阅[游戏许可协议](https://store.steampowered.com/eula/1778820_eula_0)。仓库内含 [MinHook 1.3.4 的 x64 源码和许可声明](vendor/minhook/LICENSE.txt)。制作整合包时会同时打包 UE4SS 许可声明。仓库不包含游戏文件、玩家存档或 UE4SS 二进制文件。
