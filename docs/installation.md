# Installation / 安装与排错

Tested on Windows x64 with Python 3.12. Use a new writable folder outside cloud sync for private files.

1. Install [Python](https://www.python.org/downloads/windows/) with the Windows launcher. Check `py -3.12 --version`. If [uv](https://docs.astral.sh/uv/) is available, the installer prefers it and can fetch Python if needed.
2. Install [FFmpeg](https://ffmpeg.org/download.html) with libx264 and AAC support. Confirm `ffmpeg -version` in a new terminal.
3. Run `install.bat` and then `start.bat`. No administrator privileges are needed for the project folder. The installer selects GPU mode if nvidia-smi, CUDA 12 runtime, cuBLAS 12 and cuDNN 9 DLLs are visible on PATH. It does not install NVIDIA drivers or libraries.
4. To override detection run `install.bat cpu` or `install.bat gpu`. Each mode has a separate environment and the last successful install determines the launcher mode. CUDA is used for inference when available. NVENC encoding is probed separately and can operate alongside CPU inference.
5. To test a CPU install run `.venv-cpu\Scripts\python.exe -m unittest discover -s tests`. Substitute `.venv-gpu` for GPU mode.

## 排错

- 提示找不到 FFmpeg 时，请把含 ffmpeg.exe 的目录加入 PATH，再重新打开终端。
- GPU 初始化异常时，先执行 `install.bat cpu`。请按 [ONNX Runtime 兼容表](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html) 核查 CUDA 12 和 cuDNN 9。安装脚本不会改动系统驱动。
- 模型默认下载到项目的 models 文件夹，也可以在安装和运行前设置同一个环境变量 FACEPRIVACY_MODELS。网络受限时，按 [下载清单](../src/model_manager.py) 手动下载并按字典键命名，重新运行安装脚本校验。不要跳过校验。
- 窗口无法启动时，在项目目录执行 `.venv-cpu\Scripts\python.exe src\gui.py` 查看错误。GPU 环境请替换为 `.venv-gpu`。反馈问题前请移除日志中的路径、文件名和人脸信息。

## Windows shortcut / Windows 快捷方式

Run `shortcut.bat` to create `FacePrivacy.lnk` beside the launcher. You can copy it to your desktop. Recreate the shortcut after moving the folder.

双击 `shortcut.bat`，在程序目录创建带图标的快捷方式，可自行复制到桌面。移动项目目录后请重新生成。
