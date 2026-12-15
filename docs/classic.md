# Classic 历史工程

这里保留了原来 Windows 蓝发桌宠与个人主页精灵的独立副本。新版本在 [app](../app)，旧版代码和素材路径都保留原样。历史目录与新版的修改需要分别维护。

| 内容 | 位置 |
| --- | --- |
| Windows C#、WPF 交互和面板 | [tools/jinx-desktop](../tools/jinx-desktop) |
| 站姿、鼓脸和 Clove 原始像素稿 | [standing](../tools/jinx-desktop/standing) |
| 高清站姿与创作记录 | [masters](../local/jinx-desktop/standing/masters) |
| 坐姿、表情和移动工具 | [tools/jinx-sprite](../tools/jinx-sprite) |
| 网站精灵图和移动轨迹 | [images/sprites/cast](../images/sprites/cast)、[数据索引](../_data/jinx_cast.json)、[资源索引](../assets/jinx-cast.json) |
| 早期桌宠方案 | [研究记录](../local/jinx-desktop/桌宠方案调研.md) |

Classic 使用独立的 `%LOCALAPPDATA%\PixelJinxPet\classic.json` 配置。历史构建产物只在生成它们的电脑上保留。要重建蓝发测试版，在 Windows x64 安装 .NET Framework 4.8、Python 3 与 Pillow，在仓库根目录运行下面的命令。

```powershell
.\tools\jinx-desktop\build.ps1 -OutDir .\local\jinx-desktop\TestBuild -Test
python -B tools/jinx-sprite/verify.py
```

历史迁移检查曾通过 22 段、1,256 帧的图集检查。窗口透明角落点击测试需要已连接的交互桌面，断开会话时未通过。新版构建步骤见[开发说明](development.md)。
