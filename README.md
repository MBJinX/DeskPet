# 金克丝桌宠

这是独立的 Windows 桌宠工程。桌宠开发、图稿和构建产物都在本目录。角色图集及其绘图工具是从个人网站复制来的独立副本，两边的修改不会自动同步。

## 打开已有版本

双击 [蓝发原版](local/jinx-desktop/Classic/JinxPet-Classic.exe)。再次打开会显示已运行的桌宠及其面板。右键桌宠可以切换站姿和坐姿、选择动作或退出。偏好和位置保存在 `%LOCALAPPDATA%\PixelJinxPet\classic.json`。

[使用说明](local/jinx-desktop/Classic/使用说明.txt) · [动作对照](local/jinx-desktop/Classic/Classic.gif) · [完整试用包](local/jinx-desktop/JinxPet-Classic.zip) · [平台调研](local/jinx-desktop/桌宠方案调研.md)

## 从哪里继续

| 目录 | 内容 |
| --- | --- |
| [tools/jinx-desktop](tools/jinx-desktop) | C# 与 WPF 源码。PetWindow.cs 负责交互，Panel.xaml 和 Panel.cs 负责面板，motions.py 处理站姿，build.ps1 编译程序。 |
| [tools/jinx-desktop/standing](tools/jinx-desktop/standing) | 桌宠站姿与鼓脸的 160 × 160 像素稿。 |
| [local/jinx-desktop/standing/masters](local/jinx-desktop/standing/masters) | 站姿高清原画和创作记录。 |
| [tools/jinx-sprite](tools/jinx-sprite) | 坐姿、表情和移动的像素绘图工具与原始小图。 |
| [images/sprites/cast](images/sprites/cast) | 本工程使用的精灵图和移动轨迹。两个角色索引位于 [数据目录](_data/jinx_cast.json) 和 [资源目录](assets/jinx-cast.json)。 |
| [local/jinx-desktop](local/jinx-desktop) | Classic 为蓝发试用版，build 存放生成的站姿图集，qa 存放测试记录，JinxPet 为早期原型。 |
| [local](local) 下的其他目录 | 角色选稿、换装、动作原稿、旧稿与预览存档。部分旧网页演示依赖当时的网站环境，桌宠构建无需运行它们。 |

当前先确认蓝发原版的手臂、表情与待机。另五套常规造型已有站姿原画，后续再扩展。大头方块版保留独立的并脚坐姿。

## 本地构建

在 Windows x64 上使用 .NET Framework 4.8、Python 3 和 Pillow。在本目录下打开 PowerShell，运行以下命令可单独构建测试版，保留现有 Classic 程序。

```powershell
.\tools\jinx-desktop\build.ps1 -OutDir .\local\jinx-desktop\TestBuild -Test
```

测试会刷新 build 和 qa。窗口点击测试需要连接中的交互桌面。要更新默认程序，先在面板中退出当前桌宠，再运行 `.\tools\jinx-desktop\build.ps1`。角色和移动图集可用 `python -B tools/jinx-sprite/verify.py` 独立检查。

2026 年 12 月 15 日的迁移检查中，独立编译生成的站姿图集、索引和图标与原版一致。原版和重编译版均通过 22 个片段、1,256 帧的检查。断开的 Windows 会话中，两版的透明角落点击测试均未通过，需在已连接的桌面复测。原版的历史检查记录保留在 [qa/checks.txt](local/jinx-desktop/qa/checks.txt)。
