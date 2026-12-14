"""Build a Windows x64 portable folder from a clean, dedicated package directory."""

import argparse
import hashlib
import importlib.metadata
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EMBED_SHA = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"
QT_MODULES = {"Core", "Gui", "Widgets", "Svg", "SvgWidgets"}


def ignore(folder, names):
    path = Path(folder)
    skip = {
        n
        for n in names
        if n in {"__pycache__", ".git", "bin", "Scripts", "tests", "test"}
        or n.endswith((".pyc", ".pyo"))
    }
    if path.name == "datasets" and path.parent.name == "onnxruntime":
        skip.update(n for n in names if n.endswith(".onnx"))
    if path.name == "data" and path.parent.name == "skimage":
        skip.update(n for n in names if not n.endswith(".py"))
    if path.name == "PySide6":
        for n in names:
            if n.endswith(".pyd") and n[2:-4] not in QT_MODULES:
                skip.add(n)
            if n.startswith("Qt6") and n.endswith(".dll") and n[3:-4] not in QT_MODULES:
                skip.add(n)
            if n in {
                "qml",
                "examples",
                "include",
                "typesystems",
                "lib",
                "glue",
                "scripts",
                "translations-old",
                "metatypes",
            } or n.endswith((".exe", ".pdb", ".lib")):
                skip.add(n)
    if path.parent.name == "PySide6" and path.name == "translations":
        skip.update(set(names) - {"qtbase_zh_CN.qm"})
    if path.parent.name == "PySide6" and path.name == "plugins":
        skip.update(set(names) - {"platforms", "imageformats", "styles", "iconengines"})
    return skip


def build(deps, archive, dst):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != EMBED_SHA:
        raise ValueError("Unexpected Python archive")
    dst.mkdir(parents=True, exist_ok=False)
    runtime = dst / "runtime"
    with zipfile.ZipFile(archive) as z:
        z.extractall(runtime)
    (runtime / "python312._pth").write_text(
        "python312.zip\n.\nLib/site-packages\n../src\n", encoding="ascii"
    )
    site = runtime / "Lib/site-packages"
    shutil.copytree(deps, site, ignore=ignore)
    for folder in ["assets", "src", "licenses"]:
        shutil.copytree(ROOT / folder, dst / folder, ignore=ignore)
    for file in ["PRIVACY.md", "LICENSE", "THIRD_PARTY_NOTICES.md"]:
        shutil.copyfile(ROOT / file, dst / file)
    shutil.copyfile(ROOT / "packaging/Portable.md", dst / "README.md")
    packages = sorted(
        f"{d.name}=={d.version}"
        for d in importlib.metadata.distributions(path=[str(site)])
    )
    (dst / "packages.txt").write_text("\n".join(packages) + "\n", encoding="utf8")
    compiler = (
        Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    )
    subprocess.run(
        [
            str(compiler),
            "/nologo",
            "/target:winexe",
            "/platform:x64",
            "/optimize+",
            "/win32icon:" + str(dst / "assets/FacePrivacy.ico"),
            "/out:" + str(dst / "FacePrivacy.exe"),
            str(ROOT / "packaging/Launcher.cs"),
        ],
        check=True,
    )
    for p in dst.rglob("*"):
        if (
            p.suffix.lower()
            in {".mp4", ".avi", ".mov", ".mkv", ".onnx", ".pyc", ".lnk"}
            or p.name == "direct_url.json"
        ):
            raise ValueError("Unexpected file: " + str(p))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ["deps", "archive", "dst"]:
        parser.add_argument(key, type=Path)
    build(**vars(parser.parse_args()))
