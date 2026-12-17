# 游戏更新后的适配检查

插件和安装包共用 [game_build.json](game_build.json) 中的 Steam 构建号、游戏主程序 SHA-256、12 个相对地址和场地编号。插件启动时检查主程序和三个入口。游戏进程内没有版本探测扫描，也不会从网络下载配置。

## 检查本地 Steam 版本

在 Windows 上用 Python 3.12 安装 requirements.txt 中的依赖。在项目根目录执行以下命令。若 Steam 注册表路径缺失，先将 TEKKEN8_DIR 指向 Steam 库内的 TEKKEN 8 文件夹。

~~~powershell
.\.venv\Scripts\python.exe check_game.py
~~~

检查工具只读取磁盘上的游戏文件。它对照幽灵战换人和再战的不同分支，确认失败路径跳过对手写入，交叉验证 VS 随机选场与选场界面调用同一个抽选函数，核对待选场地写入、开战配置读取、场地表及版本。检查通过仅代表静态结构符合预期。

## 更新版本配置

~~~powershell
.\.venv\Scripts\python.exe check_game.py --candidate
git diff --no-index -- game_build.json build/game_build.candidate.json
~~~

生成候选文件时不会修改现用配置、游戏目录或已发布的安装包。若报告有多个匹配、字段不一致、动作分支变化或场地表变化，请先复核对应的游戏逻辑。未完成全部检查时不产生候选文件。比较有差异时 git diff 会返回 1。

复核候选文件后，将确认的内容写入 game_build.json，并在 release_mod.py 中更新插件版本。同步 README 顶部的兼容版本。不要只更新哈希或取消校验。

~~~powershell
.\.venv\Scripts\python.exe check_game.py
.\.venv\Scripts\python.exe release_mod.py
.\.venv\Scripts\python.exe -m unittest -v test_game test_release
.\.venv\Scripts\python.exe setup\package_portable.py
.\.venv\Scripts\python.exe setup\package_msi.py
~~~

整合包需要项目根目录中的 UE4SS_v4.0.0.zip。安装器测试见 [MSI.md](setup/MSI.md)。用手动安装的测试环境时，先退出游戏并在游戏目录外备份现用插件，比较新旧插件包，只替换有更改的插件文件。保留其他 Mod 和 UE4SS 配置。

## 实机验收

1. 离线进入超级幽灵战，检查最新日志出现 ready，并确认首场仍使用手选场地。
2. 结算后确认另一名幽灵。核对屏幕上的对手与场地，以及 opponent_committed、stage_requested、configuration_applied。
3. 进入换人列表后取消，再战原对手。确认对手和场地不变，日志出现 rematch_unchanged。
4. 再换一名幽灵，确认仍能正常换场。只有日志和画面都吻合才记录为实机通过。

日志目录为 %LOCALAPPDATA%\GhostStageShuffle\Logs。若只有 unsupported_build，先核对加载的插件版本和当前 Steam 构建。
