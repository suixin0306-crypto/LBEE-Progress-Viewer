# LBEE 进度查看器

> Little Busters! English Edition（Steam）的已读文本进度 / 路线攻略查看器 · 作者 **Oya4me**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows-0078d4)

读取 Steam 存档里的**已读文本记录**（`data000.dat`），用原生窗口展示总进度、每条路线的进度、解锁提示与中文攻略要点，以及具体场景的分支锚点。

- ✅ 自动检测 Steam / 游戏 / 存档，无需选择文件
- ✅ 只读存档，**不修改任何游戏文件**
- ✅ 原生桌面窗口（tkinter），不用浏览器，不需要装 Python
- ✅ 自动识别 原版 / 补丁 v1.7.4 / v1.7.6 / v1.7.7
- ✅ 防剧透：未解锁内容需「库特」确认，临时查看 5 秒后恢复未读
- ✅ 自动刷新：每 2 秒检查存档，游戏里推进剧情后进度自动更新
- ✅ 安装器可选安装位置、桌面快捷方式、开机自启动

## 截图

![总览](screenshots/overview.png)

| 路线提示（点路线卡） | 线路提示合集 |
|---|---|
| ![路线](screenshots/route.png) | ![合集](screenshots/hints.png) |

![锚点](screenshots/anchors.png)

## 下载安装

到本仓库的 [Releases](../../releases) 下载 **v3.0** 的两个附件：

| 文件 | 用法 |
|---|---|
| `LBEE-Progress-Viewer-v3.0-setup.exe` | 双击 → 弹窗点「是」→ 自动安装到 `%LOCALAPPDATA%\LBEE进度查看器`、创建桌面快捷方式并启动 |
| `LBEE-Progress-Viewer-v3.0-portable.zip` | 免安装：解压后运行 `LBEE进度查看器\LBEE进度查看器.exe` |

> 程序未签名，Windows 可能提示「无法验证发布者 / 已保护你的电脑」→ 点「更多信息 → 仍要运行」即可。
> 卸载：删除 `%LOCALAPPDATA%\LBEE进度查看器` 文件夹和桌面快捷方式（不写注册表）。

详细图文说明见 [`使用教程.html`](使用教程.html)（安装包与 zip 内也各带一份）。

## 功能

- **总进度**：已读文本 / 总文本（109 个有文本场景；47 个 0 文本的战斗/演出脚本不计入）
- **12 条路线卡片**：铃、共通、佐佐美、RF（Refrain）、美鱼、佳奈多、小毬、来谷、库特、沙耶、叶留佳、其他/短篇（另有其他/番外）——各自的角色头像、已读率、进度条与专属配色
- **点击路线卡** → 显示该路线的**解锁提示 + 中文攻略要点**；可展开场景列表
- **点击场景** → 内嵌的**分支锚点**视图：7,511 条 `branches.txt` 锚点对齐到 LBEE 文本序号，中文台词、● 已读 / ○ 未读
- **线路提示合集**（总览页底部「线路提示」卡）→ 所有路线的解锁条件 + 攻略要点 + 中文攻略链接
- **防剧透**：未读场景显示「未解锁场景」，点击弹**库特的提醒**确认框；已读场景里的未读锚点点击确认后**临时显示 5 秒**自动恢复未读
- **自动识别**：`SCRIPT.PAK` 的 SHA256 → 原版 / v1.7.4 / v1.7.6 / v1.7.7；多个 Steam 账号取最新修改的 `data000.dat`

## 进度怎么算

| 项 | 说明 |
|---|---|
| 已读判定 | `steamapps/…/userdata/<id>/635940/remote/data000.dat` 的 kidoku 位图（按场景 `SEENxxxx` 记录，每条文本 1 bit） |
| 文本表 | 游戏 `files/SCRIPT.PAK` 的 `text_entries()`（`en` 是官方中文，`jp` 是日文） |
| 路线 | `branches.txt` 的章节标题（如 `[seen2513-RF线5月13日]`）；无标题的用中文首句 / 「场景 XXXX」 |
| 锚点 | `branches.txt` 的 `[@textid]` 经内容对齐 → LBEE 文本序号（`align_branches_final.tsv`） |
| 补丁场景 | 10 个被补丁改过的场景，旧位图按 `map_patched.json` 换算，**已读率为估算下限** |
| 攻略要点 | OCR 自 Oya4me 分享的《知识导图笔记》26 张图 → `mindmap_ocr.txt`，人工整理进 `route_guides.json` |

## 仓库结构

```
lbee_gui.py                 主程序（tkinter Canvas 自绘界面）
lbee_progress.py            核心：数据读取 + 已读统计
lbee_launcher.py            自动检测 Steam / 游戏 / 存档
align_branches_final.tsv    branches.txt 7,511 条锚点 → LBEE 文本序号
map_patched.json            10 个补丁场景：补丁前 → 补丁后文本序号
route_map.json              场景 → 路线
scene_titles.json           场景中文标题 + 首句
route_guides.json           路线解锁提示 + 中文攻略要点
route_hints.json            解锁提示备份
mindmap_ocr.txt             《知识导图笔记》OCR 原文
chars/                      角色头像（VNDB）—— 大图 88×106 + 行内小图 row_*
app.ico                     程序图标
使用教程.html               图文使用教程
installer.cs                安装包源码（C#）
gen_html.py / gen_titles.py / fix_align.py / align_branches*.py / reclassify.py  数据生成脚本
screenshots/                README 用截图
```

## 从源码运行

需要 Windows + Python 3.11+（带 tkinter），以及原 `lbee-hcg` 工程的 `lbee` 包（`from lbee import pak, seen`）：

```powershell
python lbee_gui.py            # 自动找 Steam → 存档 → 显示窗口
```

数据文件都在同目录。`lbee_progress.py` 也可单独跑（`--save` / `--script` 可手动指定）：

```powershell
python lbee_progress.py --top 200
```

重新打包（PyInstaller onedir + 图标）：

```powershell
pyinstaller --noconfirm --onedir --windowed --icon app.ico --name LBEE进度查看器 ^
  --add-data "lbee_progress.py;." --add-data "lbee_launcher.py;." --add-data "gen_html.py;." ^
  --add-data "align_branches_final.tsv;." --add-data "map_patched.json;." --add-data "route_map.json;." ^
  --add-data "scene_titles.json;." --add-data "route_hints.json;." --add-data "route_guides.json;." ^
  --add-data "mindmap_ocr.txt;." --add-data "app.ico;." --add-data "chars;chars" ^
  --add-data "<lbee-hcg>\lbee;lbee" lbee_gui.py
```

安装包由 `installer.cs`（.NET Framework csc）编译，内嵌 app.zip（以 `app.zip` 为资源名），解压到 `%LOCALAPPDATA%\LBEE进度查看器` 并创建桌面快捷方式。

## 已知限制

- 只读 `data000.dat`（已读汇总），**不读** 存档槽 `data001…data056`
- 补丁改过的 10 个场景已读率为**估算下限**（旧位图只覆盖补丁前文本）
- 仅支持 Windows 10/11（tkinter + .NET Framework 4.8）
- 攻略要点 OCR 自图片，可能有个别错字；以原文攻略为准
- 未签名程序，可能触发 SmartScreen 提示

## 致谢与版权

- 分支数据：`branches.txt`（LBEX全剧情分支V1.0）
- 角色头像：[VNDB](https://vndb.org/v5/chars)（版权归原作者 / Key）
- 攻略要点：Oya4me 分享的《知识导图笔记》，以及 [Steam 中文攻略](https://steamcommunity.com/sharedfiles/filedetails/?id=3127423271)、[B站攻略](https://www.bilibili.com/read/mobile?id=25202521)
- 《Little Busters!》版权归 Key / Visual Arts / Prototype 所有；本工具为同人学习交流用，**不含游戏本体**，游戏请支持正版。

代码以 MIT 许可发布，详见 [LICENSE](LICENSE)。
