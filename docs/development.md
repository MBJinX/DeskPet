# 继续开发 DeskPet

[返回下载说明](../README.md) · [原版 Classic 工程](classic.md)

## 开始

用 Git 克隆 `https://github.com/MBJinX/DeskPet.git`。新版工程从 [app](../app) 内的像素稿、动画代码和音效构建。无需其他网站、旧版合集、个人路径、API 密钥或 Git LFS。

建议使用 Python 3.11。依赖已固定在 [requirements.txt](../app/requirements.txt)。先在项目根目录创建虚拟环境。

**Windows x64** 需要 .NET Framework 4.8。构建脚本使用系统的 64 位 C# 编译器，优先选择 .NET Framework 4.8 的引用程序集。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app/requirements.txt
.\.venv\Scripts\python.exe app/make.py windows
```

**macOS** 需要 Apple 的命令行开发工具。构建脚本编译 arm64 和 x86_64，并为本地试用做临时签名。

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r app/requirements.txt
.venv/bin/python app/make.py mac
```

下面命令中的 `python` 表示以上虚拟环境中的解释器。首次构建要生成十万多帧，耗时取决于机器。内存紧张时可加 `--jobs 2`。

| 命令 | 结果 |
| --- | --- |
| `python app/make.py assets` | 从源稿完整生成图集、透明动画、关键帧和统计，校验动作首尾衔接。 |
| `python app/make.py windows` | 生成 `app/windows/JinxPet48.exe` 并打包到 `dist/DeskPet-Windows-x64.zip`。在 Windows 构建时会运行窗口自检。 |
| `python app/make.py mac` | 生成 `app/mac/build/金克丝桌宠.app` 并打包到 `dist/DeskPet-macOS-universal.zip`。 |
| `python app/make.py web` | 生成 `app/preview.html`、`app/preview-data/` 和 `dist/DeskPet-Offline.zip`。压缩包中的入口名是 `index.html`。 |
| `python app/make.py art` | 生成 `dist/DeskPet-Artwork.zip`，包含基本时间轴的 WebP、关键帧、图集和索引。 |

以上命令默认重建图集。只改了界面或刚做过一次完整构建时，加 `--reuse` 可复用当前图集，例如 `python app/make.py web --reuse`。修改引擎、原画或切换源码版本后请重新构建。Windows 和 Mac 的桌宠均可脱离源码目录运行。

## 修改入口

| 想改的内容 | 文件 |
| --- | --- |
| 偷看鼠标 | [glances.py](../app/engine/glances.py) 使用原来的头部、眼睛、肩膀和辫子骨骼生成 `app/glances/{skin}-{pose}.png`。每张图有 8 列 4 行，每帧 160 × 160 像素，前 16 帧看向画面左侧，后 16 帧看向右侧。每个方向播放 1.4 秒，起止帧与原姿势相同。 |
| 朋友串门 | [visits.json](../app/visits/visits.json) 记录来访造型、双方动作和道具。专属段按访客选择，通用段的 `visitor` 为 `*`。同目录放 32 × 32 透明 PNG。 |
| 角色及造型 | [collection.py](../app/engine/collection.py) 与 [build.py](../app/engine/build.py) 注册角色，分派动作，生成索引。 |
| Clove 外形和表情 | [原画](../app/engine/clove_art/clove.png)、[分层](../app/engine/cloveplates.py)、[五官](../app/engine/cloveface.py)、[四肢](../app/engine/clovebody.py)。原画是 160 × 160 索引色 PNG，保留颜色顺序、透明索引和 Prompt 元数据。 |
| Clove 动作 | [时间轴](../app/engine/clove.py)、[日常](../app/engine/cloveplay.py)、[行走](../app/engine/clovewalk.py)、[蝴蝶特效](../app/engine/clovemagic.py)。 |
| 待机、换装 | [affection.py](../app/engine/affection.py)、[linger.py](../app/engine/linger.py)、[dress.py](../app/engine/dress.py)、[motion.py](../app/engine/motion.py)。 |
| 网页互动 | [player.html](../app/view/player.html) 是模板。[switches.js](../app/view/switches.js) 处理打断、折返和收尾。[daily.js](../app/view/daily.js)、[flight.js](../app/view/flight.js)、[linger.js](../app/view/linger.js) 分别处理自由活动、巡游和停留时长。 |
| Windows | [Daily.cs](../app/windows/Daily.cs) 处理播放和两组独立计时器，Route.cs 定义姿势切换、动作分类与筛选，Desktop.cs 保存偏好。Library.xaml 与 Library.cs 负责面板，Check.cs 包含站坐与收藏回归测试。 |
| Mac | [Pet.swift](../app/mac/Pet.swift) 处理桌面窗口、播放和拖动，[Atlas.swift](../app/mac/Atlas.swift) 处理动作衔接。[Activity.swift](../app/mac/Activity.swift) 定义分类、偏好和独立的动作与姿势计时器，[ActionPanel.swift](../app/mac/ActionPanel.swift) 实现 SwiftUI 动作面板。新增造型时同步检查两端的菜单顺序、点击区域和动作清单。 |

`app/atlas/index.json` 中，`skins` 的每个角色有默认姿势 `home` 和动作表 `clips`。图集按 `cols` 从左至右、从上至下排列，每格 160 × 160。前 `frames` 格是基本时间轴，原速 48 帧每秒。过渡动作可以反向读，换装按照 `swaps` 的出发和目标方向正放。随机停留用 `linger.tracks` 的格号，离开托腮时可用 `smileLink` 接入微笑。网页里的跨屏巡游由播放器解释轨迹，单个透明动图只展示画框内的角色。

## 验证动作切换

每种造型的任意两个姿势共用一段可倒放的过渡。新增姿势时，需要补齐它与现有姿势之间的连接。卡片坐的支撑面按起点、终点和播放方向显示。

[seated.py](../app/engine/seated.py) 用肩、肘、腕、胯、膝和脚踝控制地面坐姿。[stance.py](../app/engine/stance.py) 在屈膝初段把原画服饰固定到同一套关节上，鞋底保持刚性，手腕移开时露出正在运动的辫子。卡片坐使用 [perch.py](../app/engine/home/perch.py) 的双脚落地和屈膝轨迹。不要按纵坐标逐行覆盖静止图，倒放时会看到一条扫过全身的边界。

动作和待机使用 [release.py](../app/engine/release.py) 生成的 `releaseNext` 收势。表按图集格号索引，包括随机停留的额外格。播放时从最后显示的格号开始，沿表走到第 0 格或第 `frames - 1` 格，再接入新动作。两个端点都与静息原画一致。每次只画一格，连续改选只替换目标。

生成器比较缩小后的预乘 RGBA 图像，允许在相近的姿态间略过重复动作，并保留每条原始时间轴的正放和倒放路线。改过算法后可以用 `python app/engine/build.py --skip` 为已有图集重算索引。改动原画后需要重新生成对应图集。

- `python app/verify.py` 检查全部姿势对、两端是否有逐行替换静止画面的痕迹、过渡内的服装颜色变化、每个片段两端的原画和相邻帧。它还检查每个收势格号是否有效、最终能否到达静息原画。出现误差时可按报错中的文件和帧号查看图集。转身、道具和换装特效本身会大幅改变画面，普通动作的服装色差检查只针对开始和结束的接缝。
- `node --test app/view/*.test.cjs` 检查打断、反向播放、窗沿和日常互动。
- 安装 Playwright 和 Chrome 后，运行 `node app/view/switches.browser.cjs app/preview.html --all`，在离线页里逐套造型检查快速改选、动作打断、换装、打盹和来访。省略 `--all` 可先跑代表动作。

## 验证日常反应和朋友串门

`python app/verify.py` 检查所有不同造型的搭配。每一对都要能播放各自的动作，客人的专属动作不要求其他造型拥有。图片清单和文件名须对应，动作用原始图集的 ID。构建时，Mac 复制到应用资源，Windows 嵌入程序集，离线网页把配置和小图放在页面里。

在仓库根目录运行 `node --test app/view/visits.test.cjs app/view/quiet.test.cjs`，检查来访间隔、角色轮换、边缘站位、泡泡、昼夜偏好、偷看和小睡。Mac 的 `--ui-check` 可依次填入动作图集、常规来访预览、自主生活面板和偷看小睡与窗边合坐四个 PNG 路径。Windows 版在 Windows 上运行 `JinxPet48.exe --check`。

鼠标从外侧进入并停留 350 毫秒才偷看，冷却 25 秒。自动动作不重置 180 秒的小睡计时，后续小睡相隔 8～12 分钟。窗沿使用 `motion=still` 的独立故事，两人的目光在镜像和反向布局时仍应相向。坐过窗沿后第一次站立邀请 Clove，仍应看到蝴蝶。

验收先用原版邀请 Clove，再以 Clove 邀请其他造型。检查来访时主人没有换装，客人不会挡住拖动和点击。分别测试靠近屏幕左右边缘、坐在窗沿、暂停、隐藏、主动换装、取消串门和来访后恢复自由活动。关闭随机串门后，原来的动作和姿势计时应继续。

## 验证与同步

- `python app/verify.py` 检查原图还原、格子尺寸、站坐衔接、停留轨迹和造型间的换装方向。
- Windows 可在解压目录运行 `(Start-Process .\JinxPet48.exe -ArgumentList '--check' -PassThru -Wait).ExitCode`。程序会短暂显示窗口并逐个加载角色菜单和动作，退出码 0 表示通过。此模式不读取也不改写保存的偏好。
- Mac 可运行 `app/mac/build/金克丝桌宠.app/Contents/MacOS/JinxPet --check`。使用同一路径运行 `--ui-check` 检查右键打开面板、搜索、按造型收藏、姿势切换、窗口吸附和 AppKit 渲染。追加一个 PNG 文件路径可保存渲染预览。自检使用临时状态，不会改写日常设置。
- 拉取另一台电脑的提交前，先保存本机改动，再在对应分支使用 `git pull --ff-only`。Git 跟踪输入素材、代码和文档。生成的图集、应用、网页、分发包和历次本地归档均由 .gitignore 排除。请单独备份历史归档，避免执行会删除忽略文件的清理命令。
- 新版发布时从同一提交生成四个 ZIP。在 `dist` 里执行 `shasum -a 256 DeskPet-*.zip > SHA256SUMS.txt`，将四个包和清单一起上传至对应版本的 GitHub Release。保留现有包名，首页链接会指向最新正式版。
- [Windows 工作流](../.github/workflows/desktop.yml) 在主分支的应用代码变化时从源码构建，在正式发布时下载并校验 Windows ZIP。手动运行时可填已发布的版本号，例如 `v22.0.0`，留空则测试源码。点击、拖动、多屏位置和缩放体验仍建议在实际桌面复核。
