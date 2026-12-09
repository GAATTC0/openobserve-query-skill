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
    for path in sorted(SKILL.rglob("*")):
        relative = path.relative_to(SKILL)
        if path.is_file() and "__pycache__" not in relative.parts and path.suffix not in {".pyc", ".tmp"}:
            yield path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install-to", type=Path, help="安装目录；已存在的连接配置会保留")
    arguments = parser.parse_args()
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
            config.parent.mkdir(parents=True, exist_ok=True)
            legacy.replace(config)
        for path in selected:
            relative = path.relative_to(SKILL)
            target = install / relative
            if relative == CONFIG_PATH and target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if relative == CONFIG_PATH:
                target.write_text(example, encoding="utf-8", newline="\n")
            else:
                shutil.copyfile(path, target)
        installed_to = str(install)
    print(json.dumps({"archive": str(destination), "files": len(selected), "installedTo": installed_to}))


if __name__ == "__main__":
    main()
