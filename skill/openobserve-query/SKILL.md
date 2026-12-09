---
name: openobserve-query
description: 仅在查询独享版、私有云、FBN 环境，或目标域名为 fbntest.eshutong.com 时，使用 OpenObserve 查询日志和调用链。独立版、融合版、SaaS 版使用 SigNoz，不使用本技能；环境不明或版本与域名信息冲突时先询问用户。连接使用 config/config.json 中的具名环境，认证或地址失效时索取新值并更新对应环境。
---

# OpenObserve 日志与链路查询

## 适用范围

查询前先根据用户提供或当前任务已确认的版本、环境和目标域名选择平台：

| 版本或环境 | 查询平台 |
| --- | --- |
| 独享版、私有云、FBN | OpenObserve，使用本技能 |
| 目标域名为 fbntest.eshutong.com | OpenObserve，使用本技能 |
| 独立版、融合版、SaaS 版 | SigNoz，不使用本技能 |

“独享版”和“独立版”是不同版本，不能混用。只有明确满足上述 OpenObserve 条件时才执行本技能的查询；不能仅凭 trace_id、日志或链路查询需求、服务名，或笼统提到 OpenObserve 就认定适用。技能内已配置的 OpenObserve 服务器地址也不能作为目标业务环境的判断依据。

环境或版本不明确时，先询问用户属于哪个版本或环境，或请其提供目标域名。版本与域名指向不同平台时，先请用户确认本次要查询的实际环境，不自行设定优先级。确认是独立版、融合版或 SaaS 版后，使用可用的 SigNoz 工具或技能查询；缺少访问方式时向用户索取，不回退到 OpenObserve。

## 连接配置

连接配置位于本技能目录的 config/config.json，以 schemaVersion 和 environments 保存多个具名环境。源码和分发包只附带 example 假连接。首次查询发现没有真实环境时，先询问环境名称、OpenObserve URL、organization、email、password；可运行 python scripts/openobserve_client.py setup 安全提示填写（密码不回显），也可由 Agent 将用户提供的信息保存到配置。如果当前只有示例环境，写入用户提供的真实环境时同时删除示例配置；直接编辑文件时也遵循此规则。多个真实环境时先确认目标，再使用 --env 环境名。

完整分发技能目录，保留 SKILL.md、config/config.json、scripts/、assets/、agents/ 的相对结构。脚本基于自身路径查找配置，不依赖安装目录或特定 Agent。不要在输出中展示密码、Authorization 或完整配置。

## 执行入口

选择本机可用的入口，以技能根目录为工作目录；在其他目录调用时使用脚本的实际绝对路径。查询入口使用 Python 3.9 或更高版本及标准库；Windows PowerShell 原生入口可直接使用。

macOS 12 及以上，使用系统 Python 3：

```bash
python3 scripts/openobserve_client.py health --env prod
python3 scripts/openobserve_client.py streams --type logs --env prod
python3 scripts/openobserve_client.py search --type traces --sql 'SELECT * FROM fbn_server' --env prod
```

Windows PowerShell 5.1 或 PowerShell 7：

```powershell
powershell -NoProfile -File scripts/openobserve_windows.ps1 -Action Health
powershell -NoProfile -File scripts/openobserve_windows.ps1 -Action Request -Path '/api/default/streams?type=logs'
powershell -NoProfile -File scripts/openobserve_windows.ps1 -Action Request -Method POST -Path '/api/default/_search?type=traces' -BodyFile ./query.json
```

使用 PowerShell 7 时可将 powershell 换成 pwsh。已有 Python 3.9 或更高版本时，也可以使用便捷查询入口；macOS/Linux 通常使用 python3：

```powershell
python scripts/openobserve_client.py health --env prod
python scripts/openobserve_client.py organizations --env prod
python scripts/openobserve_client.py streams --type traces --env prod
python scripts/openobserve_client.py schema --stream fbn_server --type traces --env prod
python scripts/openobserve_client.py search --type logs --sql 'SELECT _timestamp FROM fbn_server ORDER BY _timestamp DESC' --minutes 15 --size 10 --env prod
```

search 支持 --org、--type logs|traces|metrics、--sql、--size。相对窗口用 --minutes；绝对窗口同时传 --start-time 和 --end-time，单位 Unix 微秒。不传时间参数时默认最近 15 分钟，查询前应向用户明确范围。原生入口与 Python 入口均直接使用同一个 config/config.json。

## 查询流程

1. 按“适用范围”确认本次环境应使用 OpenObserve，再明确用户给定的时间范围、服务、关键词或 trace_id；缺少影响平台选择或查询的信息时先询问用户。
2. 首次查询或连接异常时检查 health。通过 streams 确认数据流，通过 schema 确认字段；已确认的信息可以复用。服务不明确时逐步定位相关流，不默认认为 trace 都在 fbn_server。
3. 使用时间范围和精确字段过滤，先取 10 至 50 条相关记录；无结果时检查时间和过滤条件，不擅自扩大成全量扫描。
4. 在 traces 中按业务 trace_id 查询 Span，结合实际的 Span ID、父 Span ID、服务、耗时和状态恢复关系，再关联 logs 中相同业务 trace_id。响应顶层 trace_id 是查询自身信息，不是业务 trace_id。
5. 检查日志正文、结构化异常、Span events、上游地址和状态码。流式请求入口 HTTP 200 不等于业务成功；区分证据能够确认的直接原因和待确认的上游原因。

## HTTP 接口

认证使用 Authorization: Basic Base64(email:password)，由脚本内部生成。请求路径拼接在 base_url 后。

| 用途 | 请求 |
| --- | --- |
| 组织 | GET /api/organizations |
| 日志流 | GET /api/{org_id}/streams?type=logs |
| 链路流 | GET /api/{org_id}/streams?type=traces |
| 字段 | GET /api/{org_id}/streams/{stream_name}/schema?type=logs 或 type=traces |
| SQL | POST /api/{org_id}/_search?type=logs 或 type=traces |
| 最新链路 | GET /api/{org_id}/{stream_name}/traces/latest?start_time=...&end_time=...&from=0&size=10 |

原生 SQL 查询由 Agent 按已确认的时间和字段生成 UTF-8 query.json，包含 query.sql、query.start_time、query.end_time、query.from、query.size。时间使用 Unix 微秒，from 通常为 0，size 控制条数。查询文件不包含认证信息，返回 JSON 中 hits 是匹配记录。

现场接口以 /api-doc/openapi.json 和 /swagger/ 为准。该部署曾标注 0.15.0，尚未确认原生 MCP。只执行只读查询，不写日志、不创建数据流、不修改服务器配置、不删除数据。

## 配置失效处理

- authentication_failed / HTTP 401：停止使用旧值，向用户索取有效密码；用户说明账号也变更时一并获取新邮箱，然后修改对应环境的 password、email。不要猜密码或反复重试。
- endpoint_unreachable、连接超时或 health 返回异常内容：向用户索取正确 URL，修改对应环境的 base_url；组织或账号同时变化时一并确认。不要扫描端口或猜测其他主机。
- HTTP 403：说明查询权限不足，请用户提供有权限的账号，然后更新 email、password；不直接断言密码错误。
- HTTP 404 / http_404：先检查 health。health 正常时核对组织、数据流和路径；组织变化则更新 organization。health 也异常时按 URL 失效处理。
- 用户提供新值后，只修改对应环境的配置字段，保留其余设置。再次执行 health 和组织或数据流查询，验证成功后继续原任务；仍失败则反馈具体错误并请用户补充，不反复尝试失效配置。
