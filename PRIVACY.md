# Privacy / 隐私说明

The application processes images and video locally. It does not send media, face vectors or tracking results to a remote service. Setup contacts package indexes and GitHub release servers. Missing or corrupted models may trigger a new download. These requests expose normal network metadata such as the requesting IP address.

Only the interface language is saved in local application preferences. Reference embeddings, previews and tracks are held in process memory. The app creates temporary video files beside the source and writes the final MP4 there. Interruptions may leave temporary files. Operating-system caches, page files, backups and synced folders are outside the app's control.

The output retains the first audio track. Faces may be missed, tracking can transfer to another person, and a poor reference can incorrectly exempt others. A fixed region covers only the coordinates you draw. Check every scene, including reflections and cuts, before sharing. Use only media and reference images you are authorized to process.

Do not attach private footage, reference images, embeddings, local paths or unsanitized logs to issues. Use synthetic examples. Git ignore rules are a convenience and cannot prevent every accidental disclosure.

## 中文摘要

应用偏好设置仅保存界面语言。视频和人脸特征在本机处理。安装依赖、模型缺失或校验失败时会联网下载。程序在内存中保留参考特征和预览，临时视频与输出写入原视频所在目录。异常中断后请检查残留文件，避免把敏感素材放在自动同步目录。

本工具不能保证匿名。请仅处理有权使用的素材，发布前核对画面、字幕、反射、声音和身份误判。反馈问题请使用合成示例，勿上传原片、参考照、人脸向量或未脱敏日志。
