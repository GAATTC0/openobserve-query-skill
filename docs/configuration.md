# 配置与分发结构

## 多环境连接

每个安装副本仅从自身的 config/config.json 读取连接，不依赖当前工作目录。schemaVersion 为 1，environments 以用户指定的环境名称保存 base_url、organization、email、password。

- 一个真实环境：可以直接选用；example 假连接不参与选择。
- 多个真实环境：要求用户明确目标，使用查询命令的 --env 或 Windows 原生入口的 -Environment。
- 只有假连接或没有配置：返回 config_required；Agent 收集用户提供的连接并保存。Python 入口在交互终端会直接进入配置向导。
- 当前只有示例环境：写入完整真实连接时同时移除示例配置。直接编辑文件时也遵循此规则。
- 地址或认证失效：根据实际错误向用户索取新值，仅修改对应环境。

setup 入口通过隐藏输入收集密码。环境摘要仅展示名称、URL、组织和完整性，不输出邮箱、密码或认证请求头。

## 源码与安装副本

维护源码位于 skill/openobserve-query，安装副本位于目标 Agent 的 Skills 目录。真实连接保存在安装副本中，源码保留假连接。

Python 标准库负责跨平台便捷查询，Windows 另外保留 PowerShell 原生请求入口。macOS 的 shell 入口转发至 Python，使用相同的配置与参数。

## 分发与更新

tools/package_skill.py 根据源码版本生成 dist/openobserve-query-版本.zip。打包脚本重新生成假配置，避免把维护者的本机连接写入发布包；只收集入口、脚本、Agent 元数据和图标资源。

--install-to 指向目标 Skill 安装目录。已有 config/config.json 保持原样；旧版根目录 config.json 会迁移到新结构，原单环境连接命名为 legacy，并保留原文件。用户可在迁移后按实际用途调整名称。
