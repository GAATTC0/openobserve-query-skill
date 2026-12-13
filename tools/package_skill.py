"""使用假配置打包 OpenObserve Skill，并可安装到指定目录。"""

import argparse
import json
from pathlib import Path
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill/openobserve-query"
sys.path.insert(0, str(SKILL / "scripts"))
from openobserve_config import VERSION, example_config

CONFIG_PATH = Path("config/config.json")


def files():
    yield SKILL / "SKILL.md"
    yield SKILL / "licenses/LICENSE"
    yield SKILL / CONFIG_PATH
    for directory, suffixes in (("scripts", {".py", ".sh", ".ps1"}),
                                ("agents", {".yaml"}), ("assets", {".png", ".svg"})):
        for path in sorted((SKILL / directory).rglob("*")):
            if path.is_file() and path.suffix in suffixes and "__pycache__" not in path.parts:
                yield path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install-to", type=Path, help="安装目录；已存在的连接配置会保留")
    arguments = parser.parse_args()
    # 根 LICENSE 是唯一维护来源，发布时同步到 licenses/ 子目录。
    license_target = SKILL / "licenses/LICENSE"
    license_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "LICENSE", license_target)
    example = json.dumps(example_config(), ensure_ascii=False, indent=2) + "\n"
    selected = list(files())
    destination = ROOT / "dist" / f"openobserve-query-{VERSION}.zip"
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in selected:
            relative = path.relative_to(SKILL)
            name = "openobserve-query/" + relative.as_posix()
            if relative == CONFIG_PATH:
                archive.writestr(name, example.encode("utf-8"))
            else:
                archive.write(path, name)

    installed_to = None
    if arguments.install_to:
        install = arguments.install_to.expanduser().resolve()
        if install == SKILL.resolve():
            raise SystemExit("Install destination must differ from the source skill")
        config = install / CONFIG_PATH
        legacy = install / "config.json"
        if not config.exists() and legacy.is_file():
            data = json.loads(legacy.read_text(encoding="utf-8-sig"))
            if "environments" not in data:
                data = {"schemaVersion": 1, "environments": {"legacy": data}}
            config.parent.mkdir(parents=True, exist_ok=True)
            config.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        for path in selected:
            relative = path.relative_to(SKILL)
            target = install / relative
            if relative == CONFIG_PATH and target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if relative == CONFIG_PATH:
                target.write_bytes(example.encode("utf-8"))
            else:
                shutil.copyfile(path, target)
        installed_to = str(install)
    print(json.dumps({"archive": str(destination), "files": len(selected), "installedTo": installed_to}))


if __name__ == "__main__":
    main()
