# DeskPet · 金克丝与 Clove

**[下载 Windows x64 版](https://github.com/MBJinX/DeskPet/releases/latest/download/DeskPet-Windows-x64.zip)**　·　**[下载 Mac 版](https://github.com/MBJinX/DeskPet/releases/latest/download/DeskPet-macOS-universal.zip)**　·　[离线试玩](https://github.com/MBJinX/DeskPet/releases/latest/download/DeskPet-Offline.zip)　·　[全部版本](https://github.com/MBJinX/DeskPet/releases)

![Clove 待机、捧脸微笑和指尖停蝶](docs/clove.webp)

## 在 Windows 上打开

1. 下载上面的 **Windows x64 版**。需要 64 位 Windows 和 .NET Framework 4.8。程序自带图集、缩略图和音效，平时使用无需 Python、Git 或联网。
2. 如果旧版正在运行，先在托盘菜单里退出。右键新下载的 ZIP，选「全部解压」，放到一个固定的文件夹。
3. 双击 **JinxPet48.exe**。右键人物，进入「角色与造型」选择 Clove 或金克丝。按住 Shift 单击人物也能依次换装。

更新时把新版本解压到新目录，退出旧版后启动新版。位置和偏好保存在 `%LOCALAPPDATA%\PixelJinxPet\daily48.json`。找不到人物时单击系统托盘里的爱心。早期 Classic 的 `classic.json` 独立保留。

## 其他下载

| 用途 | 文件与打开方式 |
| --- | --- |
| Mac 桌宠 | [DeskPet-macOS-universal.zip](https://github.com/MBJinX/DeskPet/releases/latest/download/DeskPet-macOS-universal.zip) 解压后打开「金克丝桌宠.app」。支持 macOS 12 及以上的 Apple 芯片和 Intel 设备。 |
| 浏览器试玩 | [DeskPet-Offline.zip](https://github.com/MBJinX/DeskPet/releases/latest/download/DeskPet-Offline.zip) 完整解压，保留 `preview-data`，双击 `index.html`。打开 `Clove.html` 能对照原图慢放动作。 |
| 提取美术素材 | [DeskPet-Artwork.zip](https://github.com/MBJinX/DeskPet/releases/latest/download/DeskPet-Artwork.zip) 包含各造型的 PNG 图集、关键帧、透明 WebP 和 `atlas/index.json`。反向过渡通过倒放同一段实现。 |
| 检查文件 | [SHA256SUMS.txt](https://github.com/MBJinX/DeskPet/releases/latest/download/SHA256SUMS.txt) 列出四个 ZIP 的 SHA-256。Windows 可在下载目录执行 `Get-FileHash .\DeskPet-Windows-x64.zip`。 |

Windows 版未做发行签名，Mac 版使用本机临时签名，未经 Apple 公证。设备限制运行时可选离线试玩。GitHub 的 **Code → Download ZIP** 和 **Source code** 是开发源码，桌宠安装包在 [Releases](https://github.com/MBJinX/DeskPet/releases/latest)。

## 27.1.2 · 起身与落座

从盘腿、抱膝、侧坐或窗沿起身时，袖口跟着手腕走，裤腿随膝盖弯曲，鞋和辫子各自移动。修复了站起来时像有一条线从下往上刷过衣服的问题。

每套造型的 5 个姿势现在都能两两直接切换。抱膝时可以松开手直接站起来，也可以把双腿挪到一侧，或撑住窗沿坐上去。大头方块保留并脚坐。8 套造型共有 80 段双向过渡。

动作中途改点别的动作，她会从当前画面收势。每一帧都只显示一张原画，避免衣服、辫子和道具叠出重影。举炮、腾空时需要多一点时间放下道具或落地。坐到一半改点站立，她会从当前姿势折返。连续改选时按最后一次选择衔接。

让 Jinx 待在桌面一角，她会自己换姿势、做小动作。白天她有时会画画、玩纸飞机，深夜更容易选到看书、抱毯子这样安静的动作。想多看某一段，可以在动作面板点播或收藏。

她闲着时，把鼠标移到她左边或右边停一会儿，她会朝那边偷看一眼。大约三分钟没有跟她互动，她会找机会小睡。点她或拖动就能叫醒她。

想看两个人一起发呆，可以先选「卡片坐」或把她拖到窗口上沿，再邀请 Clove。两人坐在窗边，转头对视，晃晃脚。第一次站着请 Clove 来，她依然会带蝴蝶。[看看她们坐在窗边的样子](docs/window.webp)

平时偶尔会有另一位朋友过来。比如 Clove 带着蝴蝶来找蓝发 Jinx，或大头方块拉起手风琴，主人跟着敲鼓。两人同屏约十秒，客人离开后，原来的角色继续自由活动。8 套造型都能互相串门。

![Clove 来做客，蝴蝶从手指飞到 Jinx 头上](docs/visit.webp)

- 开启自主生活后，第一次随机来访通常要等 5～10 分钟，之后每隔约 20～40 分钟来一次。朋友会等角色闲下来。
- 桌面版右键人物，打开「自主生活」。Mac 在「请朋友来」点头像，Windows 选好客人后点「请朋友来」。取消「偶尔有朋友串门」就能单独关闭自动来访。
- 离线页在「自由活动」下方点「请朋友来」，点「先道别」或按 Esc 可以提前结束。
- 吹泡泡时可以点破飘出来的泡泡。桌面版里，拖她坐到窗口上沿，她会跟着窗口移动。关掉这个窗口，她会撑着降落伞落到屏幕底部。
- 这版保留动作、姿势、换装和收藏。收起了小游戏、工坊、金币与家具等功能，不会读取或改写旧的养成进度。顶部链接指向已发布的版本，可能与本地源码不同。

## 日常互动

Windows 和 Mac 共用一套动画，包含 8 套造型、893 条互动和 56 段换装，原速每秒 48 帧。每套造型都有盘腿坐、抱膝坐、并腿侧坐、卡片坐和各自的特色互动。大头方块还保留并脚坐。

- 点头顶、双击或长按试试不同反应。双手托腮时点脸颊，会眯起眼睛笑。
- 把角色拖到露出的窗口上沿或屏幕底部，给头顶留出空间，松手就能坐下。再拖到桌面空处可以恢复原姿势。
- 右键人物或系统托盘、菜单栏的爱心可打开动作面板。搜索或筛选动作，点星标为当前造型收藏。点「角色与造型」切换造型和姿势，点「自主生活」调整频率。面板在 12 秒无操作后收起，可勾选「固定面板」。Mac 按住 Option 右键人物可打开原有快捷菜单。[查看更多操作](docs/controls.txt)

![八套造型与代表动作](docs/lineup.png)

## 开发与构建

新版代码和可重建的输入素材在 [app](app)。首次开发建议用 Python 3.11。Windows x64 下，在 PowerShell 运行以下命令。

```powershell
git clone https://github.com/MBJinX/DeskPet.git
cd DeskPet
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app/requirements.txt
.\.venv\Scripts\python.exe app/make.py windows
```

程序输出到 `app/windows/JinxPet48.exe`，分发包在 `dist/`。以后可以在此目录运行 `git pull --ff-only` 同步代码，再运行构建命令。直接使用桌宠时只需更新对应的发布包。

[Mac 构建、动作修改和发版步骤](docs/development.md)　·　[Windows 构建与自检记录](https://github.com/MBJinX/DeskPet/actions/workflows/desktop.yml)　·　[早期 Classic 工程](docs/classic.md)
