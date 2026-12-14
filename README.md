<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo.svg" width="320" alt="FacePrivacy">
  </picture>
</h1>

[简体中文](README.zh-CN.md) · [Setup](docs/installation.md) · [Privacy](PRIVACY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

FacePrivacy is a Windows desktop app for pixelating detected faces while keeping selected people visible. Choose **English** or **简体中文** in the top-right menu. The app remembers your choice on this device. Processing runs locally after setup.

![FacePrivacy input screen with synthetic avatars](docs/screenshots/demo-en.png)

The illustration shows the input controls. The avatars are generated placeholders, not recognition results.

## Start on Windows

1. Install 64-bit Python 3.12 with the Python launcher and add FFmpeg to PATH. See [installation](docs/installation.md) for GPU requirements.
2. Extract the complete project to a writable folder. Run `install.bat` with internet access, then `start.bat`. The installer creates an isolated environment and verifies three model downloads with SHA-256.
3. Drop one single-person portrait per person on the left and a video on the right. Select an existing person and use **Add view** or Shift-drop to add more views of that person. **Pick from video** lets you select a face directly from a video frame.
4. For a fixed camera, open **Edit zones** and draw rectangles. These areas are pixelated on every frame, even when a selected person enters.
5. Click **Start processing**. Use **Stop and save** to export the processed portion. Files appear beside the original with `_打码.mp4` or `_打码_部分.mp4` appended to its stem. Rename an existing complete export before running again.

## Trade-offs

Face recognition establishes identity. Face and body tracks can carry it through a brief turn. The default similarity threshold is 0.60. Lowering it increases the chance of exposing someone else. Reduce false matches by choosing better references. Disable tracking for independent frame decisions.

**Review the entire export before sharing.** Side views, small faces, occlusions, crossings and cuts can cause missed masks or mistaken exemptions. The first audio track remains audible. Prefer constant-frame-rate input and check audio sync on variable-frame-rate footage.

## Development

Run `python -m unittest discover -s tests` in the installed environment. Tests use synthetic data. To exercise the GUI use local, authorized sample files and never commit them.

Original application code is distributed under the [MIT License](LICENSE). Dependencies and model weights have their own terms. Review the [notices](THIRD_PARTY_NOTICES.md) before packaging.
