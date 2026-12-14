# Third-party notices

The root MIT license covers original FacePrivacy application code. This source distribution excludes third-party runtimes, upstream source trees, video codecs, model weights, and user media. Installation retrieves dependencies separately. No upstream endorsement is implied.

## Face analysis and tracking

- [UniFace](https://github.com/yakhyo/uniface) 4.4.1 by Yakhyokhuja Valikhujaev. [MIT text](licenses/UniFace-MIT.txt). The application uses its face detector, recognizer and BYTETracker interface. See also [ByteTrack](https://github.com/ifzhang/ByteTrack).
- [RetinaFace](https://github.com/yakhyo/retinaface-pytorch) MobileNetV2 and [MobileFace](https://github.com/yakhyo/face-recognition) MobileNetV2. UniFace lists both source projects as MIT and the selected weights as following their source terms. Review [UniFace licensing and training-data notes](https://github.com/yakhyo/uniface/blob/main/docs/license-attribution.md) before redistribution or commercial deployment.
- [YOLOX](https://github.com/Megvii-BaseDetection/YOLOX) by Megvii. The application uses the [YOLOX-Tiny ONNX release](https://github.com/Megvii-BaseDetection/YOLOX/releases/tag/0.1.1rc0). The upstream project uses [Apache-2.0](licenses/YOLOX-Apache-2.0.txt). Review the specific artifact terms for your use.

Exact asset URLs, local names and SHA-256 digests are in [model_manager.py](src/model_manager.py). Model licenses are separate from the application license.

## Runtime dependencies

- [NumPy](https://numpy.org/doc/stable/license.html) and [SciPy](https://github.com/scipy/scipy/blob/main/LICENSE.txt) use BSD-style terms.
- [OpenCV](https://opencv.org/license/) uses Apache-2.0 for current releases. See [opencv-python](https://github.com/opencv/opencv-python) for wheel-specific notices.
- [ONNX Runtime](https://github.com/microsoft/onnxruntime/blob/main/LICENSE) uses MIT.
- [Qt for Python / PySide6](https://doc.qt.io/qtforpython-6/licenses.html) is available under commercial and open-source terms including LGPLv3 and GPLv3. Review module-specific notices and [Qt obligations](https://www.qt.io/development/open-source-lgpl-obligations) before bundling.
- [FFmpeg](https://ffmpeg.org/legal.html) is invoked as an external program. Its license depends on the build. Builds with libx264 typically use GPL terms.
- Optional [CUDA](https://docs.nvidia.com/cuda/eula/index.html) and [cuDNN](https://docs.nvidia.com/deeplearning/cudnn/) are governed by NVIDIA terms.

Consult installed distributions for transitive dependency notices. Packaging a standalone binary requires a separate review.

## Portable edition

The Windows ZIP includes the Python embeddable distribution with its license, dynamically loaded Qt/PySide6 libraries and CPU dependencies. See packages.txt inside the archive for exact versions. LGPL and GPL texts are in licenses. Library replacement and reverse engineering for debugging modifications are permitted. Qt source archives are available from [Qt](https://download.qt.io/archive/qt/) and [Qt for Python](https://download.qt.io/official_releases/QtForPython/). On first use, the portable application retrieves a verified [imageio-ffmpeg wheel](https://pypi.org/project/imageio-ffmpeg/0.6.0/) and extracts its executable locally. The wheel and FFmpeg are not included in the distributed ZIP.
