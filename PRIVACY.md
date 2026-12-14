# Privacy / 隐私说明

The application processes images and video locally. It does not send media, face vectors or tracking results to a remote service. Setup contacts package indexes and GitHub release servers. Missing or corrupted models may trigger a new download. These requests expose normal network metadata such as the requesting IP address.

Only the interface language is saved in local application preferences. Reference embeddings, previews and tracks are held in process memory. The app creates temporary video files beside the source and writes the final MP4 there. Interruptions may leave temporary files. Operating-system caches, page files, backups and synced folders are outside the app's control.

The output retains the first audio track. Faces may be missed, tracking can transfer to another person, and a poor reference can incorrectly exempt others. A fixed region covers only the coordinates you draw. Use only media and reference images you are authorized to process.

Do not attach private footage, reference images, embeddings, local paths or unsanitized logs to issues.

## 中文摘要

应用偏好设置仅保存界面语言。视频和人脸特征在本机处理。安装依赖、模型缺失或校验失败时会联网下载。程序在内存中保留参考特征和预览，临时视频与输出写入原视频所在目录。异常中断后请检查残留文件，避免把敏感素材放在自动同步目录。

导出视频保留第一条音轨。人脸检测和追踪可能出现漏检或误判，固定保护区只覆盖所选范围。请勿在公开反馈中附上私人视频、参考照、人脸特征或未脱敏日志。

The portable build downloads its encoder from PyPI and models from GitHub into the local models folder on first use. No footage or portraits are included in these requests.

便携版首次启动时从 PyPI 和 GitHub 下载编码工具和模型，保存在本地 models 目录。下载请求不含视频或人脸照片。
