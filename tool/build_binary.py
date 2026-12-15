#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import pathlib
import subprocess
import sys
import venv


ROOT = pathlib.Path(__file__).resolve().parents[1]
VENV_DIR = ROOT / ".venv"


def venv_python() -> pathlib.Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def run(args: list[str], *, quiet: bool = False, env: dict[str, str] | None = None) -> None:
    subprocess.run(
        args,
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL if quiet else None,
        check=True,
    )


def create_venv_if_needed(python: pathlib.Path) -> None:
    if python.exists():
        return
    venv.EnvBuilder(with_pip=True).create(VENV_DIR)


def build_output_name(base_name: str) -> str:
    if os.name == "nt" and not base_name.lower().endswith(".exe"):
        return f"{base_name}.exe"
    return base_name


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--name",
        default="opentool-server-modbus",
        help="Output executable base name. .exe is appended on Windows when missing.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    build_name = build_output_name(str(args.name))

    python = venv_python()
    create_venv_if_needed(python)

    run([str(python), "-m", "pip", "install", "pyinstaller"], quiet=True)
    run([str(python), "-m", "pip", "install", "-e", "."], quiet=True)

    pyinstaller_env = os.environ.copy()
    pyinstaller_env["PYINSTALLER_CONFIG_DIR"] = str(ROOT / ".pyinstaller")
    add_data = os.pathsep.join(
        ["src/opentool_server_modbus/modbus_tool.json", "opentool_server_modbus"]
    )
    pack_mode = "--onedir" if sys.platform == "darwin" else "--onefile"
    run(
        [
            str(python),
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            pack_mode,
            "--name",
            build_name,
            "--paths",
            "src",
            "--collect-submodules",
            "opentool_python",
            "--collect-submodules",
            "pymodbus",
            "--add-data",
            add_data,
            "src/entrypoint.py",
        ],
        env=pyinstaller_env,
    )

    if sys.platform == "darwin":
        print(f"Built: dist/{build_name}/ (onedir)")
    else:
        print(f"Built: dist/{build_name}")


if __name__ == "__main__":
    main()
