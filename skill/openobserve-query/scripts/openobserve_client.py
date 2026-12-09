"""OpenObserve 跨平台只读查询入口。"""

import argparse
import base64
import getpass
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from openobserve_config import ConfigError, ConfigStore


def request(base_url, path, credentials=None, body=None):
    headers = {"Content-Type": "application/json"}
    if credentials:
        token = base64.b64encode(f"{credentials[0]}:{credentials[1]}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = "Basic " + token
    payload = None if body is None else json.dumps(body).encode("utf-8")
    query = urllib.request.Request(base_url.rstrip("/") + path, data=payload, headers=headers)
    with urllib.request.urlopen(query, timeout=60) as response:
        return json.load(response)


def configure_environment(store, name=None):
    """在交互终端收集环境连接并写入当前安装副本，密码通过隐藏输入获取。"""
    name = name or input("环境名称: ").strip()
    values = {
        "base_url": input("OpenObserve URL: ").strip(),
        "organization": input("组织: ").strip(),
        "email": input("邮箱: ").strip(),
        "password": getpass.getpass("密码: "),
    }
    print(json.dumps(store.update(name, values), ensure_ascii=False, indent=2))
    return name


def main():
    parser = argparse.ArgumentParser(description="使用 config/config.json 中指定环境的连接信息查询 OpenObserve")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("environments", help="列出环境名称与完整性，不显示凭据")
    commands.add_parser("setup", help="按提示添加或更新一个环境")
    commands.add_parser("health", help="检查服务地址")
    commands.add_parser("organizations", help="列出可访问组织")
    streams = commands.add_parser("streams", help="列出数据流")
    streams.add_argument("--org")
    streams.add_argument("--type", choices=["logs", "traces", "metrics"], default="logs")
    schema = commands.add_parser("schema", help="查询数据流字段")
    schema.add_argument("--org")
    schema.add_argument("--stream", required=True)
    schema.add_argument("--type", choices=["logs", "traces", "metrics"], default="logs")
    search = commands.add_parser("search", help="执行只读 SQL 查询")
    search.add_argument("--org")
    search.add_argument("--type", choices=["logs", "traces", "metrics"], default="logs")
    search.add_argument("--sql", required=True)
    search.add_argument("--minutes", type=int, default=15)
    search.add_argument("--start-time", type=int, help="Unix 微秒，和 --end-time 配套提供")
    search.add_argument("--end-time", type=int, help="Unix 微秒，和 --start-time 配套提供")
    search.add_argument("--size", type=int, default=10)
    for command in commands.choices.values():
        command.add_argument("--env", help="查询环境名称；多个真实环境时必填")
    options = parser.parse_args()
    store = ConfigStore()

    if options.command == "environments":
        print(json.dumps(store.list(), ensure_ascii=False, indent=2))
        return
    if options.command == "setup":
        configure_environment(store, options.env)
        return
    try:
        _, config = store.select(options.env)
    except ConfigError as error:
        if error.result["error"] != "config_required" or not sys.stdin.isatty():
            raise
        print(error.result["message"])
        try:
            name = configure_environment(store, options.env)
        except EOFError:
            raise error from None
        _, config = store.select(name)

    if options.command == "health":
        result = request(config["base_url"], "/healthz")
    elif options.command == "organizations":
        result = request(config["base_url"], "/api/organizations", (config["email"], config["password"]))
    else:
        credentials = (config["email"], config["password"])
        organization = urllib.parse.quote(options.org or config["organization"], safe="")
        if options.command == "streams":
            path = f"/api/{organization}/streams?type={options.type}&fetchSchema=false"
            result = request(config["base_url"], path, credentials)
        elif options.command == "schema":
            stream = urllib.parse.quote(options.stream, safe="")
            result = request(config["base_url"], f"/api/{organization}/streams/{stream}/schema?type={options.type}", credentials)
        else:
            if (options.start_time is None) != (options.end_time is None):
                parser.error("--start-time 和 --end-time 必须配套提供")
            end_time = options.end_time if options.end_time is not None else time.time_ns() // 1000
            start_time = options.start_time if options.start_time is not None else end_time - options.minutes * 60 * 1000000
            body = {"query": {"sql": options.sql, "start_time": start_time,
                              "end_time": end_time, "from": 0, "size": options.size}}
            result = request(config["base_url"], f"/api/{organization}/_search?type={options.type}", credentials, body)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except ConfigError as error:
        print(json.dumps(error.result, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
    except (EOFError, KeyboardInterrupt):
        print(json.dumps({"error": "configuration_cancelled", "message": "连接信息尚未保存"}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
    except urllib.error.HTTPError as error:
        category = "authentication_failed" if error.code == 401 else "permission_denied" if error.code == 403 else "http_error"
        print(json.dumps({"error": category, "status": error.code}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError:
        print(json.dumps({"error": "endpoint_unreachable"}), file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError:
        print(json.dumps({"error": "invalid_json_response_or_config"}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    except OSError as error:
        print(json.dumps({"error": "local_or_connection_error", "message": str(error)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
