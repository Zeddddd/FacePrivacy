<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo.svg" width="320" alt="FacePrivacy">
  </picture>
</h1>

[English](README.md) · [安装与排错](docs/installation.md) · [隐私说明](PRIVACY.md) · [第三方许可](THIRD_PARTY_NOTICES.md)

保留指定人物，对视频中检测到的其他人脸打马赛克。支持多人、多角度参考照、人体辅助追踪和固定保护区。安装完成后可以离线处理。右上角可切换 **简体中文** 和 **English**，设置会保存在本机，下次启动时自动沿用。

![FacePrivacy 中文界面](docs/screenshots/demo.png)

## 快速开始

1. Windows 电脑需安装 64 位 Python 3.12 和 FFmpeg。把完整项目解压到可写文件夹，联网双击 `install.bat`，安装完成后双击 `start.bat`。
2. 左侧拖入单人照，每张默认新增一人。为同一人补充不同角度时，先选中人物，点击「补充角度」或按住 Shift 拖入。
3. 右侧拖入视频。点击「从视频补充」，拖动时间轴，点选同一人的脸并核对预览。换视频时会清除从旧视频选取的参考帧和保护区。
4. 固定机位下可点击「设置保护区」，框选一个或多个区域，拖动时间轴复查边界。框内全程打码，免打码人物进入也会被遮挡。机位移动后矩形不会跟着人物移动。
5. 点击「开始处理」。需要提前结束时点击「停止并保存」，等界面显示已保存再关闭。完整和部分文件分别以 `_打码.mp4` 和 `_打码_部分.mp4` 结尾，存放在原视频旁。若已存在同名完整输出，请先重命名。

## 如何减少误码

- 默认识别阈值为 0.60。优先补充清晰的斜侧脸，过低的阈值可能让其他人物露脸。
- 连续追踪会在短暂转头时沿用已确认身份。人体追踪还会参考人体位置和服装变化。多人交叉时可能出现身份误判。
- 小脸、遮挡和远景可能漏检。对必须遮住的固定区域使用保护区。参考照质量检查只能筛掉部分不可靠的照片。

应用原创代码采用 [MIT 许可](LICENSE)。模型和依赖按各自条款使用。

## Windows 免安装版

[便携版说明](packaging/Portable.md) · [构建流程](.github/workflows/windows-portable.yml)

解压完整 ZIP 后运行 `FacePrivacy.exe`。首次运行联网获取模型和 FFmpeg，后续可离线使用。便携版采用 CPU 识别，支持 NVENC 编码。需要 CUDA 人脸识别时可使用上方源码安装方式。
