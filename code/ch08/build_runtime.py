#!/usr/bin/env python3
"""build_runtime.py: hardened Python runtime packager for agent workers.

Usage:
    python build_runtime.py --base C:/Python312 --output C:/Dist/runtime
"""
import argparse
import importlib.metadata as md
import re
import shutil
import subprocess
from pathlib import Path

# Subsystems to prune for attack surface and size reduction
PRUNE_GLOBS = [
    "**/__pycache__",
    "**/idlelib",
    "**/tkinter",
    "**/turtledemo",
    "**/test",
    "**/tests",
    "**/Doc",
    "**/include",
    "**/libs",
    "**/tcl",
    "**/Scripts",
]

PRUNE_DLLS = {"_tkinter.pyd", "tcl86t.dll", "tk86t.dll"}

# The four packages the workers use, and every package they need, pinned to one version each
PINNED = {
    "anthropic": "0.86.0", "python-docx": "1.2.0", "openpyxl": "3.1.5", "pypdfium2": "5.8.0",
    "annotated-types": "0.7.0", "anyio": "4.12.1", "certifi": "2026.2.25", "distro": "1.9.0",
    "docstring-parser": "0.18.0", "et-xmlfile": "2.0.0", "h11": "0.16.0", "httpcore": "1.0.9",
    "httpx": "0.28.1", "idna": "3.11", "jiter": "0.14.0", "lxml": "6.0.2", "pydantic": "2.12.5",
    "pydantic-core": "2.41.5", "sniffio": "1.3.1", "typing-extensions": "4.15.0",
    "typing-inspection": "0.4.2",
}


def check_pins() -> None:
    """Stop if a pinned package is missing, has another version, or needs an unpinned package."""
    problems = []
    for name, version in PINNED.items():
        try:
            dist = md.distribution(name)
        except md.PackageNotFoundError:
            problems.append(f"{name}: not installed in the build environment")
            continue
        if dist.version != version:
            problems.append(f"{name}: found {dist.version}, pinned {version}")
        for req in dist.requires or []:
            if ";" in req:  # optional extras and platform markers are reviewed by hand
                continue
            need = re.match(r"[A-Za-z0-9._-]+", req).group().lower().replace("_", "-").replace(".", "-")
            if need not in PINNED:
                problems.append(f"{name} needs {need}, which is not pinned")
    if problems:
        raise SystemExit("Pinned packages do not match:\n  " + "\n  ".join(problems))

def assemble_hardened_runtime(base_py: Path, out_dir: Path) -> None:
    check_pins()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    print(f"[*] Copying base CPython from {base_py}...")
    shutil.copytree(base_py, out_dir, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "site-packages"))

    print("[*] Pruning high-risk GUI and developer subsystems...")
    for pattern in PRUNE_GLOBS:
        for path in out_dir.glob(pattern):
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                shutil.rmtree(path, ignore_errors=True)

    for dll in PRUNE_DLLS:
        target = out_dir / "DLLs" / dll
        if target.exists():
            target.unlink()

    print("[*] Copying pinned core dependencies from environment...")
    site_packages = out_dir / "Lib" / "site-packages"
    site_packages.mkdir(parents=True, exist_ok=True)

    for name in PINNED:
        dist = md.distribution(name)
        for file_path in dist.files or []:
            if "__pycache__" in file_path.parts or file_path.suffix == ".pyc":
                continue
            if ".." in file_path.parts:  # console scripts live outside site-packages
                continue
            src = Path(dist.locate_file(file_path))
            if src.is_file():
                dst = site_packages / file_path
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)

    print("[*] Precompiling bytecode using unchecked-hash mode...")
    compile_cmd = [
        str(out_dir / "python.exe"),
        "-I",
        "-m", "compileall",
        "-q",
        "-j", "0",
        "--invalidation-mode", "unchecked-hash",
        str(out_dir / "Lib"),
    ]
    subprocess.run(compile_cmd, check=True)

    print("[*] Hardened Agent Runtime assembled successfully.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True, help="Base Python installation directory")
    parser.add_argument("--output", type=Path, required=True, help="Output destination for hardened runtime")
    args = parser.parse_args()
    assemble_hardened_runtime(args.base, args.output)
