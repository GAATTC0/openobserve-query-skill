# OpenObserve Query Skill

面向 OpenObserve 独享版、私有云和 FBN 环境，查询日志、链路、数据流及字段。Skill 操作边界和环境选择规则见 [SKILL.md](skill/openobserve-query/SKILL.md)。

## 安装

将仓库中的 `skill/openobserve-query/` 整个目录复制到 Agent 的 Skills 目录，并保留该目录名。更新脚本可将当前源码安装至本地目标目录：

```powershell
python tools/package_skill.py --install-to "$env:USERPROFILE/.codex/skills/openobserve-query"
```

## 环境配置

安装副本的连接配置保存在 `config/config.json`。仓库与分发包中的 `example` 环境是不可连接的假配置。首次运行时询问用户环境名称、OpenObserve URL、组织、邮箱和密码，然后运行配置向导：

```powershell
python scripts/openobserve_client.py setup
```

密码通过隐藏输入收集，配置存储在当前 Skill 安装副本。需要脚本无交互写入时，可直接编辑 environments 中具名环境的 `base_url`、`organization`、`email`、`password`。多个实际环境均需明确命名，查询时使用 `--env <环境名>`。

```json
{
  "schemaVersion": 1,
  "environments": {
    "example": {
      "base_url": "https://openobserve.example.invalid",
      "organization": "default",
      "email": "user@example.invalid",
      "password": "replace-with-your-password"
    }
  }
}
```

```powershell
python scripts/openobserve_client.py environments
python scripts/openobserve_client.py health --env prod
python scripts/openobserve_client.py streams --type logs --env prod
python scripts/openobserve_client.py search --type traces --sql 'SELECT _timestamp FROM fbn_server ORDER BY _timestamp DESC' --minutes 15 --size 10 --env prod
```

## 项目结构

```text
skill/openobserve-query/
├── SKILL.md
├── agents/openai.yaml
├── assets/
├── config/config.json       # 仅分发假连接
└── scripts/
    ├── openobserve_client.py
    ├── openobserve_config.py
    ├── openobserve_macos.sh
    └── openobserve_windows.ps1
tools/package_skill.py
docs/
```

Python 查询入口只使用标准库。分发和安装工具保留安装副本的现有配置，不将本机凭据复制进仓库或 ZIP。
