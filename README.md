# Ghost Stage Shuffle

**TEKKEN 8 · Super Ghost Battle**　|　Windows x64　|　Steam Build `27234463`　|　v1.0.0-rc.2

[下载 MSI · Windows installer](https://github.com/Kyle2077/GhostStageShuffle/releases/download/v1.0.0-rc.2/GhostStageShuffle-1.0.0-rc.2-x64.msi)　·　[下载 ZIP · Portable](https://github.com/Kyle2077/GhostStageShuffle/releases/download/v1.0.0-rc.2/GhostStageShuffle-1.0.0-rc.2-Portable-x64.zip)

[发布说明与校验值 · Release notes and checksums](https://github.com/Kyle2077/GhostStageShuffle/releases/tag/v1.0.0-rc.2)　·　[游戏更新后的适配检查 · Compatibility checks](MAINTENANCE.md)

## 中文

首场照常选场。对战结束后，选择「与下个对手对战」并确认另一名幽灵，插件就会调用游戏的随机选场功能，排除上场的场地编号。取消换人、再战原对手或没有其他可用场地时，场地保持不变。无需快捷键或后台服务。

**从 RC1 升级**　先退出游戏。RC1 仅适配 Steam 构建 `26651490`。游戏更新到 `27234463` 后，请按原安装方式升级。

- **原来使用 MSI**　先在 Windows「已安装的应用」中卸载旧版 Ghost Stage Shuffle，再运行 RC2 MSI。
- **原来手动解压 ZIP**　从 RC2 免安装包中只替换下方的 DLL，保留现有 UE4SS、配置和其他 Mod。

`Polaris\Binaries\Win64\ue4ss\Mods\GhostStageShuffle\Scripts\GhostStageShuffle.dll`

**首次安装**　先退出游戏，任选一种安装方式。两个包都内置 UE4SS 4.0.0，无需另行下载。GitHub 的 `Source code` 和 `Code → Download ZIP` 提供源码。

- **MSI（推荐）**　双击安装包，检查自动填入的游戏目录。若路径为空或不正确，点击「浏览」选择包含 `TEKKEN 8.exe` 的文件夹，或直接输入路径。确认输入框显示正确目录后点击「安装」。路径为空时按钮不可用。MSI 未签名，Windows 可能显示未知发布者。
- **ZIP 免安装版**　适合尚未安装加载器的玩家。将包内的 `Polaris` 文件夹解压到上述游戏根目录，与原有 `Polaris` 合并。解压后应能找到 `Polaris\Binaries\Win64\dwmapi.dll`。已有其他 Mod 时，建议使用 MSI 检查冲突，避免覆盖加载器或配置。

安装后正常启动游戏，进入「超级幽灵战」。仅针对本地模式，建议离线使用。UE4SS 随游戏启动，插件不会检查 Steam 是否离线。游戏更新后若主程序与支持版本不匹配，插件会停用换场功能。

**卸载**　退出游戏。MSI 用户可在 Windows「已安装的应用」中卸载，或重新打开 MSI 进行修复或卸载。ZIP 用户请按下方清单移除插件，保留其他 Mod 共用的文件。

## English

Pick your first stage as usual. After a match, choose to fight the next opponent and confirm a different ghost. The mod asks the game to pick a random stage and excludes the previous stage ID. Rematching, canceling or finding no alternative leaves the stage unchanged. No hotkeys or background service are required.

**Upgrading from RC1** · Close the game first. RC1 supports Steam build `26651490` only. For build `27234463`, follow the instructions for your original installation.

- **MSI** · Uninstall the previous Ghost Stage Shuffle through Windows **Installed apps**, then run the RC2 MSI.
- **Portable ZIP** · From the RC2 ZIP, replace only the DLL below. Keep your existing UE4SS files, settings and other mods.

`Polaris\Binaries\Win64\ue4ss\Mods\GhostStageShuffle\Scripts\GhostStageShuffle.dll`

**First installation** · Close the game and choose one package. Both include UE4SS 4.0.0. GitHub’s `Source code` and `Code → Download ZIP` links are for developers.

- **MSI (recommended)**　Check the detected Steam folder. If it is blank or incorrect, click **Browse** to select the folder containing `TEKKEN 8.exe` or type the path. Confirm the displayed folder and click **Install**. The button stays disabled while the field is empty. The MSI is unsigned, so Windows may show an unknown publisher warning.
- **Portable ZIP**　For a clean installation, extract the archive’s `Polaris` folder into the game root, merging it with the existing folder. Check for `Polaris\Binaries\Win64\dwmapi.dll`. If you already use mods, use the MSI to check for conflicts and avoid overwriting your loader or settings.

Launch the game normally and enter **Super Ghost Battle**. This mod is intended for local play. Offline use is recommended. UE4SS loads at game startup and the mod does not check Steam’s online status. Stage switching disables itself if the game executable no longer matches the supported build.

**Uninstall**　Close the game. For MSI, use Windows **Installed apps** or reopen the installer to repair or remove the mod. For ZIP, follow the checklist below and keep files shared with other mods.

### ZIP 卸载清单 · Portable removal

在游戏目录的 `Polaris\Binaries\Win64` 下操作。 / Work inside `Polaris\Binaries\Win64` in the game folder.

1. 删除 `ue4ss\Mods\GhostStageShuffle` 文件夹。 / Remove the `ue4ss\Mods\GhostStageShuffle` folder.
2. 如保留 UE4SS，从 `ue4ss\Mods\mods.txt` 中仅删除 `GhostStageShuffle : 1` 这一行。 / If keeping UE4SS, remove only the `GhostStageShuffle : 1` entry from `ue4ss\Mods\mods.txt`.
3. 只有在本包首次安装加载器且没有其他 Mod 或自定义配置时，才移除 `dwmapi.dll` 和 `ue4ss` 文件夹。 / Remove `dwmapi.dll` and the `ue4ss` folder only if this ZIP installed them and you have no other mods or custom settings.

### 日志 · Logs

`%LOCALAPPDATA%\GhostStageShuffle\Logs`　·　`ready` 表示加载成功。 / Look for `ready` to confirm the plugin loaded.

[问题反馈 · Report an issue](https://github.com/Kyle2077/GhostStageShuffle/issues)　·　[UE4SS 4.0.0](https://github.com/UE4SS-RE/RE-UE4SS/releases/tag/v4.0.0)　·　[MinHook 1.3.4](https://github.com/TsudaKageyu/minhook/tree/v1.3.4)　·　[游戏许可协议 · Game EULA](https://store.steampowered.com/eula/1778820_eula_0)

## 从源码构建 · Build from source

使用 Windows x64 和 **Python 3.12 x64**。MSI 脚本使用该版本自带的 `msilib`。在仓库根目录运行以下 PowerShell 命令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe release_mod.py
.\.venv\Scripts\python.exe -m unittest -v test_game test_release
```

这一步生成插件 ZIP 并用模拟对局测试换场逻辑。编译器由固定版本的 `ziglang` 提供。检测到本地游戏时会额外核对 Steam 构建和换场流程，未安装游戏时使用仓库中的版本配置。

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

## 禁止 Anthropic 使用 / No use by Anthropic

**禁止 Anthropic, PBC（Claude 的开发公司）、其关联公司以及代表它们行事的任何个人或机构，以任何方式、为任何目的直接或间接使用本仓库中 Kyle2077 有权授权的原创内容，包括代码、文档、数据和素材。** 禁止的用途包括但不限于抓取、构建数据集、模型训练、微调、评测、推理、研究及产品开发，无论是否出于商业目的。

本声明不改变上游或第三方的许可条款，不撤销已有效授予的权利，也不限制适用法律允许的无需授权的使用。

**Anthropic, PBC (the developer of Claude), its affiliates and anyone acting on their behalf are prohibited from directly or indirectly using the covered material for any purpose.** This notice covers all original work in this repository that Kyle2077 has the right to license, including code, documentation, data and assets. Prohibited uses include scraping, dataset creation, model training, fine-tuning, evaluation, inference, research and product development, whether commercial or noncommercial.

This notice does not change upstream or third-party licenses, revoke rights already granted or restrict uses that applicable law permits without authorization.
