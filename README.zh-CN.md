# Galaxy Defense Automation

[English](README.md) | 简体中文

这是一个用 Python 编写的 Galaxy Defense 自动选卡工具。首个验证设备是运行 Android 16 的三星 Galaxy S23 Ultra。
本页是英文 README 的简体中文版。

## 第一阶段

脚本识别两种选卡界面，按卡片位置做选择。

- **三卡选择**：点击最左边的卡片一次，游戏自动回到战斗。
- **五卡抽取**：从五张背面卡中等概率抽一张。如果游戏提示再抽一次，就从剩余四张背面卡中等概率抽一张。
  抽取完成后，点击游戏中的“獲得”按钮，回到战斗。

战斗中或遇到无法识别的界面时，脚本等待下一次检查。

## 第二阶段：按优先级选择三卡

三卡选择时，按以下顺序从高到低选择卡片。

1. 紫卡
2. 组合技能卡（游戏标签“組合卡”）
3. 连锁技能卡（游戏标签“連鎖卡”）
4. 新武器卡（带有“新”标签）
5. 普通卡

如果多张卡并列最高优先级，选择其中最靠左的一张。

用项目虚拟环境运行 `scripts/preview_choice.py IMAGE` 可分析已有截图；用
`scripts/preview_choice.py --live` 可读取一次手机画面。两种模式均按从左到右的顺序报告类别，
只给出推荐，不执行点击。单步执行和自动轮询对当前画面使用同一套选卡规则；
带有“新”标签的卡片识别为新武器，优先级高于普通卡。任意卡位的类别不确定时，本轮不点击。

当手机停留在对局开始页面时，脚本识别“開始戰鬥”按钮，将当前状态标记为 `battle_ready`
并点击一次。点击后等待进入战斗，再开始处理卡片。

## 第三阶段：伤害偏好与挑战结算

第三阶段补充每日伤害偏好和挑战模式的失败退出。

每日规则通过可重复使用的命令参数设置，不需要为此修改脚本。例如当天是物理伤害加成、电系伤害降低时，在 macOS 上运行：

```sh
.venv/bin/python scripts/run_step.py --loop --prefer physical --avoid electric
```

支持的伤害类型为 `physical`、`energy`、`force-field`、`fire` 和 `electric`。
本地武器数据库已记录已解锁武器的英文名称及其伤害类型。在实现实时偏好选择前，可以先离线识别截图：

```sh
.venv/bin/python scripts/identify_weapons.py samples/battle_three_cards_1_en.png
```

脚本只读取带 New 标记的卡片标题，并与武器库精确匹配。技能卡不会因为标题中包含武器名称而被当成武器。新武器标题无法确认时输出 `unknown`。

`--prefer` 和 `--avoid` 接受五种伤害类型，以及 `drone`、`explosion`、`piercing`、`summon` 等武器特征，并且可以重复使用。新武器命中任一优先值时，它优先于紫卡及其他所有卡片；如果没有命中，其他新武器会降到普通卡之后，不会作为替代品被选中。避开值优先于优先值。

挑战失败页面已识别为 `battle_lost`，包括只有一个返回按钮的布局。连续两次确认后，`--stop-on-result` 会退出。挑战成功页面已识别为 `battle_won`，使用金色胜利标题和单个返回按钮。

## 第四阶段：关卡偏好

第四阶段在普通关和精英关的开局页面读取关卡编号，并套用作者维护的偏好。挑战模式继续只使用本次命令参数。

关卡规则保存在独立的本地文件中。`data/weapons.json` 仍然只记录武器数据。每条规则包含 `normal` 或 `elite`、关卡编号，以及可重复的 `prefer` 和 `avoid`。这些值沿用现有伤害类型和武器特征。相同编号在两种模式中可以有不同规则。文件为空时，行为与现在一致。

编号只在画面已经识别为 `battle_ready` 后读取，战斗中和选卡时不读取。每次回到开局页面都重新读取当前关卡，连续闯关不会沿用上一关的偏好。命令参数优先于关卡文件，因此可以临时套用每日加成。命中的新武器仍然优先于其他所有卡片；没有命中时，其他新武器降到普通卡之后。避开值优先于优先值。偏好不改变紫卡、组合卡和连锁卡的顺序。

关卡号无法识别或文件中没有该关时，脚本照常开始战斗，不猜测偏好，也不停止。第四阶段不选择关卡、不操作关卡地图、不计算伤害或卡片收益，也不把挑战关写入关卡文件。

已保存的普通关和精英关开局截图可以识别模式与关卡编号。在接入实时偏好前，可以先离线识别：

```sh
.venv/bin/python scripts/identify_stage.py samples/battle_ready_normal_15_en.png
```

标题和当前选中的模式一致时，输出 `normal 15` 或 `elite 8`。其他画面，包括挑战模式，输出 `unknown`。此命令不点击。

`--loop` 每次遇到新的开局页面时读取 `data/stages.json`。普通 14 关优先
`physical`、`fire` 和 `energy`，避开 `electric`。空规则不改变选卡优先级。
命令参数会在本次运行中替换关卡规则。需要在开局页面开始轮询，第一轮选卡前才能知道该关规则。
挑战模式不会命中这个文件。

## 第五阶段：运行记录

第一步记录一局战斗的关键路径，不改变选卡优先级，也不新增退出条件。

终端不再显示轮询心跳和重复等待。保留的内容包括开局、实际生效的偏好、每次三卡选择、每次五卡抽取和点击获得，以及战斗结果或手动停止。同一次战斗的这些事件写入一个日志文件。

连续两次识别到购买体力弹窗时立即退出，不依赖 `--stop-on-result`。脚本记录 `Result: stamina_shortage`，并且不点击弹窗。该退出已通过真机验证。

日志文件放在 `logs/`。该目录由 Git 忽略，也不保存截图，因此不会记录玩家名称或资源数量。
下一次开局会创建另一个日志文件。

选卡使用固定的 10 分档：命中的新武器为 50，紫卡 40，组合卡 30，连锁卡 20，普通卡 10。
未命中的新武器为 0，避开的武器为 -100。`--minor` 在当前分档内加 1 分，不能进入下一档。
分数相同仍选择最左边。现有 `prefer` 作为整体优先项，因此当前关卡行为不变。技能卡内容暂不计分。

## 第六阶段 - 手机端独立运行

**草案，待作者审核。** 交付可安装的 APK，在运行 Android 16 的三星 Galaxy S23 Ultra 上日常使用时无需电脑、
USB 数据线，也无需开启 USB 调试或无线调试。仓库根目录直接作为 Android 工程根目录。基本交互和验收边界见
[阶段 6 交互说明](docs/phase-6-interaction.zh-CN.md)。

应用使用用户控制的常驻悬浮球和调试小窗。一次“开始”只从待开始页面运行一局；结算、停止、体力不足、切出游戏或锁屏
都会结束自动运行。三卡选择、五卡抽取、武器与关卡偏好、结果识别和运行记录继续保留，四卡抽取暂缓。

## 项目状态

第一阶段已通过真机验证。第二阶段仍在进行中。作者已在目标设备上使用优先级选卡完成一局战斗。
组合技能卡已通过截图回放验证，实际选中该类卡片的真机结果仍待确认。新武器识别和自动开始对局已接入，待真机验收。
第三阶段已完成。第四阶段已完成。关卡识别和关卡偏好已通过真机测试，包括连续闯关和精英关。命令覆盖仅离线验证。第五阶段已完成。关键路径记录、体力不足退出和选卡评分已通过真机验证。
第六阶段的交互说明已整理，尚未开始实现。

## 截取一张游戏画面

在 macOS 上安装 Python 3.7 或更高版本和 Android SDK Platform-Tools。在手机上启用 USB 调试，通过 USB
连接电脑，解锁手机并允许调试。如果使用 Android Studio 默认的 SDK 安装位置，在当前 zsh 终端中执行：

```sh
export PATH="$HOME/Library/Android/sdk/platform-tools:$PATH"
```

在手机上打开游戏，在仓库根目录执行以下命令。先确认设备列表中手机的状态为 `device`，再截图。

```sh
adb devices -l
python3 scripts/capture_screen.py battle.png
```

用 macOS 的“预览”打开 `battle.png`，确认游戏画面完整、方向正确、文字清晰。切换游戏画面后，
换一个文件名再截一张。每次调用保存一张原始 PNG，已有文件会保留。
要验证连接失败时的行为，可以断开 USB，用新的文件名运行脚本。预期脚本以非零状态码退出，且没有生成截图。

## 离线识别截图

在仓库根目录创建虚拟环境、安装依赖，然后分析一张已保存的竖屏截图。把示例中的 `battle_three_cards.png`
替换成自己的截图路径。识别器依据 S23 Ultra 上观察到的竖屏布局判断状态。

macOS（zsh）：

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/detect_screen.py battle_three_cards.png
```

Windows（PowerShell）：

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\detect_screen.py battle_three_cards.png
```

| 终端输出 | 游戏画面 |
| --- | --- |
| `three_cards` | 三张正面朝上的升级卡，等待选择 |
| `battle_ready` | 关卡选择页，可点击“開始戰鬥” |
| `five_cards` | 五张背面朝上的卡，等待抽取 |
| `five_cards_draw_again` | 已翻开第一张，游戏提示再抽一次 |
| `five_cards_claim` | 抽取已完成，金色“獲得”按钮可见 |
| `battle_won` | 挑战完成，显示奖励和伤害统计 |
| `battle_lost` | 挑战失败，显示奖励和伤害统计 |
| `wait` | 正在战斗，或当前画面无法识别 |

## 在手机上执行一步

通过 USB 连接手机并打开游戏。在前面创建的 Python 环境中，先预览当前画面对应的动作，再执行一步。
macOS（zsh）命令如下。

```sh
.venv/bin/python scripts/run_step.py --dry-run
.venv/bin/python scripts/run_step.py
```

在 Windows PowerShell 中使用 `.\.venv\Scripts\python.exe scripts\run_step.py`，参数相同。
每次调用都会重新截图。可以在三卡页执行一步，观察日志推荐的卡是否被选中、战斗是否恢复。回到战斗后再执行一次，
预期输出 `wait: no tap`。在五卡页，每运行一次执行一个动作，依次完成首抽、按提示追加抽取和领取。

## 战斗中持续轮询

打开游戏后，在 macOS 上运行 `.venv/bin/python scripts/run_step.py --loop`；
在 Windows PowerShell 中运行 `.\.venv\Scripts\python.exe scripts\run_step.py --loop`。按 `Ctrl+C` 停止轮询。

### 轮询选项

| 参数 | 默认值 | 用法 |
| --- | --- | --- |
| `--interval SECONDS` | `2` | 设置每轮检查完成后的等待秒数。`--loop --interval 1` 表示每轮结束后等待 1 秒。 |
| `--dry-run` | 关闭 | `--loop --dry-run` 在终端预览每轮判断和计划点击的位置。 |
| `--stop-on-result` | 关闭 | `--loop --stop-on-result` 在确认一局的胜负后退出脚本。 |

连续两次检查得到相同的胜负结果时，脚本确认本局结束，并为这次结算打印一次 `Result: battle_won` 或
`Result: battle_lost`。默认继续轮询，你可以手动开始下一局。启用 `--stop-on-result` 后，Python 进程正常退出，
手机停留在结算页。预览模式也遵循相同的退出规则。

每一轮识别到三张卡的类别后，脚本都会点击一次优先级最高的卡，因此也能处理连续升级。五卡页则在进入新的选卡状态时执行一次
对应动作。如果之后连续三轮仍检测到同一状态，脚本会提示检查手机并继续观察。连续两轮返回 `wait` 后，
再次出现相同的五卡状态时可以重新触发动作。截图或点击出错时，轮询停止。

## 仓库信息

- [Agent 协作说明](AGENTS.md)
- [Apache License 2.0](LICENSE)
