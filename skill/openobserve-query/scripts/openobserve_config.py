"""安装副本的多环境配置、环境选择与凭据更新。"""

import json
import os
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

VERSION = "1.0.0"
SKILL_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = SKILL_ROOT / "config/config.json"
FIELDS = ("base_url", "organization", "email", "password")
MOCK_URL = "https://openobserve.example.invalid"
MOCK_EMAIL = "user@example.invalid"
MOCK_PASSWORD = "replace-with-your-password"


class ConfigError(ValueError):
    """携带可供 Agent 处理的配置错误与补充信息。"""

    def __init__(self, category, message, **details):
        self.result = {"error": category, "message": message, **details}
        super().__init__(message)


def example_config():
    """返回源码和分发包的假连接，不读取本机凭据。"""
    return {"schemaVersion": 1, "environments": {"example": {
        "base_url": MOCK_URL, "organization": "default",
        "email": MOCK_EMAIL, "password": MOCK_PASSWORD,
    }}}


class ConfigStore:
    """从当前安装目录读取配置，按环境合并更新并隐藏凭据。"""

    def __init__(self, path=CONFIG_PATH):
        self.path = Path(path)

    def read(self):
        """读取多环境配置；不存在时返回空集合，保留损坏文件供用户处理。"""
        if not self.path.exists():
            return {"schemaVersion": 1, "environments": {}}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
            if data.get("schemaVersion") != 1 or not isinstance(data.get("environments"), dict):
                raise ValueError()
            if not all(isinstance(entry, dict) for entry in data["environments"].values()):
                raise ValueError()
            return data
        except (ValueError, AttributeError) as error:
            raise ConfigError("config_invalid", "请确认 config/config.json 的多环境结构", path=str(self.path)) from error

    @staticmethod
    def missing(entry):
        """识别未填写字段和随包分发的假连接。"""
        missing = [field for field in FIELDS if not isinstance(entry.get(field), str) or not entry[field].strip()]
        for field, mock in (("base_url", MOCK_URL), ("email", MOCK_EMAIL), ("password", MOCK_PASSWORD)):
            if entry.get(field) == mock and field not in missing:
                missing.append(field)
        return missing

    @classmethod
    def summary(cls, name, entry):
        """返回环境名称和配置完整性，避免回显账号与密码。"""
        missing = cls.missing(entry)
        return {"name": name, "base_url": entry.get("base_url", ""),
                "organization": entry.get("organization", ""), "complete": not missing, "missing": missing}

    def list(self):
        """列出可供选择的环境摘要，不发起连接。"""
        return [self.summary(name, entry) for name, entry in self.read()["environments"].items()]

    def select(self, name=None):
        """选择显式环境或唯一真实环境；缺少配置时要求用户提供连接信息。"""
        environments = self.read()["environments"]
        if not name:
            candidates = {key: entry for key, entry in environments.items()
                          if entry != example_config()["environments"]["example"]}
            if not candidates:
                raise ConfigError("config_required", "请提供环境名称、OpenObserve URL、组织、邮箱和密码，并写入 config/config.json",
                                  path=str(self.path), required=list(FIELDS))
            if len(candidates) > 1:
                raise ConfigError("environment_required", "请确认本次查询环境，使用 --env 指定", environments=list(candidates))
            name = next(iter(candidates))
        if name not in environments:
            raise ConfigError("environment_not_found", "指定环境不存在，请确认环境名称或提供该环境的连接信息", environment=name)
        entry = environments[name]
        missing = self.missing(entry)
        if missing:
            raise ConfigError("config_required", "请提供该环境的真实连接信息并保存后重试", environment=name,
                              path=str(self.path), missing=missing)
        self.validate(entry)
        return name, entry

    @staticmethod
    def validate(entry):
        """校验完整连接；URL 可带路径前缀，凭据单独保存在邮箱和密码字段。"""
        if any(not isinstance(entry.get(field), str) or not entry[field].strip() for field in FIELDS):
            raise ConfigError("config_invalid", "base_url、organization、email、password 均需填写非空字符串")
        try:
            url = urlsplit(entry["base_url"])
        except ValueError as error:
            raise ConfigError("config_invalid", "base_url 需要有效的 HTTP(S) 地址") from error
        if url.scheme not in ("http", "https") or not url.netloc or url.username or url.password or url.query or url.fragment:
            raise ConfigError("config_invalid", "base_url 需要 HTTP(S) 地址，不能包含凭据、查询参数或片段")

    def update(self, name, patch):
        """按名称合并并原子保存环境；仅有示例时，真实连接写入会一并移除示例。"""
        if not name or not isinstance(patch, dict) or not patch or set(patch) - set(FIELDS):
            raise ConfigError("config_invalid", "请提供环境名称，配置输入只接受 base_url、organization、email、password")
        data = self.read()
        entry = {**data["environments"].get(name, {}), **patch}
        self.validate(entry)
        entry["base_url"] = entry["base_url"].rstrip("/")
        if data["environments"] == example_config()["environments"] and not self.missing(entry):
            data["environments"].clear()
        data["environments"][name] = entry
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=self.path.parent,
                                             prefix=".config-", suffix=".tmp", delete=False) as stream:
                temporary = stream.name
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            os.chmod(temporary, 0o600)
            os.replace(temporary, self.path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
        return self.summary(name, entry)
