# ClashSubConverter Lite

一个专用的轻量订阅转换服务，面向 mihomo 的 `proxy-providers` 使用场景。

功能范围：
- 提供 `GET /sub` HTTP 接口，兼容 `target=clash` 参数
- 拉取上游订阅并转换为 provider YAML（根节点 `proxies`）
- 支持你当前常见输入形态：
  - YAML 列表（每行 `- { ... }`）
  - YAML 对象（包含 `proxies`）
  - 以上两种的 base64/url-safe base64 变体
- 保留全部节点（不按名称过滤）
- 可选写文件落盘（用于备份或排障）
- 上游失败时可选回退最近一次成功结果

## 1. 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp config.example.yaml config.yaml
```

## 2. 配置

编辑 `config.yaml`：

```yaml
server:
  host: 0.0.0.0
  port: 25500

subscription:
  default_url: "https://your-domain/config?token=your-token"
  user_agent: "Clash-verge"
  timeout_seconds: 15
  retries: 2

output:
  write_to_file: false
  output_path: "./proxy-providers/airport.yaml"
  fallback_last_success: true

validation:
  drop_invalid_nodes: true
```

你也可以用环境变量覆盖：
- `CSC_CONFIG_FILE`
- `CSC_HOST`, `CSC_PORT`
- `CSC_DEFAULT_URL`, `CSC_USER_AGENT`, `CSC_TIMEOUT_SECONDS`, `CSC_RETRIES`
- `CSC_WRITE_TO_FILE`, `CSC_OUTPUT_PATH`, `CSC_FALLBACK_LAST_SUCCESS`
- `CSC_DROP_INVALID_NODES`

## 3. 启动

```bash
python run_server.py
```

## 3.1 Docker 启动（群晖推荐）

```bash
docker compose up -d --build
```

查看日志：

```bash
docker compose logs -f
```

停止服务：

```bash
docker compose down
```

启动后：
- 健康检查：`GET /health`
- 转换接口：`GET /sub?target=clash&url=<URL编码后的订阅地址>&list=true&insert=false`

说明：`list` 和 `insert` 参数会被接受但不会影响结果，只为兼容现有 mihomo URL 习惯。

## 4. mihomo 对接示例

`proxy-providers` 可配置为：

```yaml
proxy-providers:
  MyAirport:
    type: http
    url: "http://<converter-host>:25500/sub?target=clash&list=true&url=<URLENCODED_SUB_URL>&insert=false"
    interval: 43200
    path: ./proxy-providers/airport.yaml
    health-check:
      enable: true
      interval: 600
      url: http://www.gstatic.com/generate_204
```

如果你在 `config.yaml` 里设置了 `subscription.default_url`，也可以让 mihomo 使用更短 URL：

```txt
http://<converter-host>:25500/sub?target=clash&list=true&insert=false
```

推荐做法：把真实订阅地址放在服务端 `config.yaml` 的 `subscription.default_url`，避免在 mihomo URL 中暴露 token。

## 4.1 群晖部署建议

- 将项目目录放到群晖可持久化路径，例如 `/volume1/docker/clash-subconverter-lite`。
- 使用 compose 启动服务，映射端口 `25500`。
- 确保 mihomo 所在网络能访问该端口。
- 如需同时落盘 provider 文件，开启 `output.write_to_file: true`，并确认容器内 `/app/proxy-providers` 已挂载到持久化目录。

## 5. 返回头

`/sub` 响应会附带：
- `X-Subconverter-Node-Count`: 节点数量
- `X-Subconverter-Source`: 已脱敏的上游 URL
- `X-Subconverter-Used-Fallback`: 是否使用了最近成功结果回退
- `X-Subconverter-Warnings`: 解析/校验告警（存在时）

## 6. 注意事项

- 本项目是定制化轻实现，不追求全协议兼容 subconverter。
- 当前仅支持输出 `target=clash`。
- 对上游订阅中的敏感 query 参数（如 token）会做日志脱敏。

## 7. 运行测试

```bash
pip install -r requirements-dev.txt
pytest -q
```
