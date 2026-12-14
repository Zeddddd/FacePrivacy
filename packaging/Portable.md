# FacePrivacy · Windows x64 Portable

完整解压到可写目录，双击 FacePrivacy.exe。不要单独移动 EXE。首次启动联网获取三个模型和 FFmpeg，校验后保存在 models 文件夹。之后可以离线使用。使用 CPU 推理，视频编码自动尝试 NVENC。右上角可切换语言。无需安装 Python、FFmpeg 或 CUDA。

Extract the entire ZIP to a writable folder. Start FacePrivacy.exe. The first run downloads three models from GitHub and FFmpeg from the imageio-ffmpeg distribution on PyPI and checks their SHA-256 digests. Keep the models folder for offline use. The portable build uses CPU inference and tries NVENC encoding when supported. Switch languages at the top right.

Drop one portrait per person, then a video. Select Add view to extend one person's references. Fixed zones mask everyone inside. Exports retain audio. Detection and tracking can miss faces.

## Components

The MIT license applies to FacePrivacy. The runtime includes the Python embeddable distribution (runtime/LICENSE.txt), dynamically loaded Qt and PySide6 modules and other dependencies. See packages.txt, licenses, THIRD_PARTY_NOTICES.md and the individual package metadata in runtime/Lib/site-packages. Qt components are used under LGPLv3. You may replace compatible libraries and reverse engineer for debugging modifications. The application sources in src are editable.

Qt source archives: https://download.qt.io/archive/qt/ and https://download.qt.io/official_releases/QtForPython/
FFmpeg download: https://pypi.org/project/imageio-ffmpeg/0.6.0/
Runtime downloads are separate from this archive. The application does not upload your video or portraits.
