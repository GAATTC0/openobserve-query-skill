<div align="center">

![OpenObserve Query Skill 封面：面向 Agent 的 OpenObserve 日志与调用链排障工具](docs/images/cover.png)

# OpenObserve Query Skill

**面向 Agent 的 OpenObserve 查询 Skill，帮助快速定位日志与调用链问题。**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](#运行要求)
[![Platforms](https://img.shields.io/badge/Platforms-Windows%20%7C%20Linux%20%7C%20macOS-0F766E)](#核心优势)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue)](LICENSE)

安装一个 Skill · 多环境管理 · 查询日志与 Trace · 结构化分析

[项目介绍](#项目介绍) · [核心优势](#核心优势) · [安装到-agent](#安装到-agent) · [环境配置](#环境配置) · [更新与分发](#更新与分发)

</div>

---

## 项目介绍

OpenObserve Query Skill 面向 OpenObserve 独享版、私有云和 FBN 环境，将日志、Trace、数据流与字段查询封装为本地 Python CLI。Agent 根据问题选择环境、查询证据并整理调查结论。

本 Skill 仅用于 OpenObserve 独享版、私有云、FBN，或目标域名为 `fbntest.eshutong.com` 的环境。独立版、融合版和 SaaS 版请使用 SigNoz；环境版本或域名信息不明、彼此冲突时，先向用户确认。

## 核心优势

| 优势 | 带来的便利 |
| --- | --- |
| **安装简单** | 将 Skill 放进 Agent 的 Skills 目录即可使用 |
| **无需 MCP 服务** | Agent 直接调用本地脚本查询 OpenObserve API |
| **跨平台分发** | Windows、Linux、macOS 共用 Python 源码和 ZIP 包 |
| **多环境集中管理** | work、test、prod 等具名环境存放在同一配置文件 |
| **按需加载指引** | 查询参数和排障建议由 Agent 按任务读取 |
| **安全保存凭据** | 密码通过隐藏输入收集，查询结果不回显密码 |

## 查询能力

| 能力 | 适用场景 |
| --- | --- |
| 日志搜索 | 按 SQL 与时间窗口查找错误和业务记录 |
| Trace 搜索 | 定位调用链、异常请求和慢请求 |
| Stream 浏览 | 查看可查询的日志、Trace 等数据流 |
| 字段发现 | 检查字段结构，辅助构造查询 |
| 连接检查 | 验证指定环境的 OpenObserve 连接 |

具体命令和参数见 Skill 内的指引与脚本帮助。

## 安装到 Agent

### 由 Agent 完成安装

> 请从 https://github.com/GAATTC0/openobserve-query-skill/releases/latest 下载最新的 Skill 安装包（openobserve-query-版本号.zip），将解压后的 openobserve-query 目录安装到你的 Skills 目录，并检查运行环境。

安装目录应保留 `openobserve-query/` 这一层。各 Agent 的 Skills 目录和加载方式以自身约定为准。

### 手动安装

**方式一：命令安装（推荐）**

```bash
npx skills add GAATTC0/openobserve-query-skill
```

按提示选择目标 Agent，Skill 会自动装入对应 Skills 目录。命令安装取仓库最新版。

**方式二：下载 Release 压缩包**

前往[最新 Release](https://github.com/GAATTC0/openobserve-query-skill/releases/latest)，下载 `openobserve-query-<版本号>.zip` 并解压，将 `openobserve-query/` 目录放入目标 Agent 的 Skills 目录。压缩包为正式发布版。

## 架构设计

![OpenObserve Query Skill 架构：Agent 读取 Skill 指引，通过本地 Python CLI 与配置访问 OpenObserve API](docs/images/architecture.png)

Agent 按需读取指引并调用本地 Python CLI；CLI 从当前安装副本读取具名环境配置，再访问 OpenObserve API。

## 环境配置

配置文件固定为：

```text
<Skills 目录>/openobserve-query/config/config.json
```

仓库和发布包附带 `example` 假环境。首次使用时，如果配置中只有这个示例，Agent 应先向用户收集环境名称、OpenObserve URL、组织、邮箱和密码，再保存真实环境。写入完整真实环境的同时会移除示例环境。可使用配置向导：

```powershell
python scripts/openobserve_client.py setup
```

也可以在配置文件中直接维护多个具名环境：

```json
{
  "schemaVersion": 1,
  "environments": {
    "work": {
      "base_url": "https://openobserve.example.com",
      "organization": "default",
      "email": "user@example.com",
      "password": "<password>"
    }
  }
}
```

密码通过配置向导隐藏输入。多个真实环境同时存在时，查询需要由使用者明确选择目标环境；不会按配置顺序或域名推测。

## 运行要求

| 项目 | 要求 |
| --- | --- |
| Python | 3.11 或更高版本 |
| 运行依赖 | Python 标准库 |
| 网络 | 可访问目标 OpenObserve 实例 |
| 认证 | OpenObserve URL、组织、邮箱和密码 |
| Agent 能力 | 支持本地 Skill，并能执行 Python 命令 |

## 更新与分发

仓库提供 `tools/package_skill.py`，用于生成 `dist/openobserve-query-<版本>.zip`，或将当前源码安装到本地目标目录：

```powershell
python tools/package_skill.py --install-to "$env:USERPROFILE/.codex/skills/openobserve-query"
```

安装更新会保留本地配置。仓库与 ZIP 只包含假连接，不会分发本机凭据。

## 项目结构

```text
skill/openobserve-query/
├── SKILL.md                 Agent 入口与任务路由
├── config/config.json       默认假配置，安装后填写真实环境
├── scripts/                 查询与配置向导
└── agents/ assets/          Agent 元信息与资源
tools/package_skill.py       打包与本地安装工具
docs/                        配置和维护说明、项目图片
```

查询边界和操作说明见 [SKILL.md](skill/openobserve-query/SKILL.md)，配置格式见[配置说明](docs/configuration.md)。

## 兼容范围与许可

本项目面向 OpenObserve 独享版、私有云和 FBN 环境。查询能力以目标实例实际开放的 API 和数据为准。

本项目使用 [Apache License 2.0](LICENSE)。
