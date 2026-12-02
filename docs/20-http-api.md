# HTTP API

```bash
python -m envforge serve --host 127.0.0.1 --port 8080
```

## 端点

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 健康检查 + 索引统计 + 时钟 |
| GET | `/v1/stats` | 环境账本、故障统计、平均延迟 |
| GET | `/metrics` | 账本 + 故障计数（Prometheus 风格的前身） |
| POST | `/v1/search` | `{"query": "...", "top_k": 10}` |
| POST | `/v1/fetch` | `{"url": "..."}` |
| POST | `/v1/advance` | `{"days": 30}`，推进时点（可带漂移） |

## 示例

```bash
curl -s localhost:8080/health | python -m json.tool

curl -s -X POST localhost:8080/v1/search \
  -H 'Content-Type: application/json' \
  -d '{"query": "液冷 PUE", "top_k": 5}'
```

返回结构与真实搜索 API 对齐（`position/url/title/snippet/published/score`），
方便把训练环境换成真实检索时只改 baseURL。

## 状态码语义

| 码 | 含义 |
|---|---|
| 200 | 成功 |
| 402 | 付费墙 |
| 404 | 页面不存在 / 路由不存在 |
| 429 | 限流（也应出现在 search 失败时）|
| 504 | 超时 |

故意保留这些状态码而不是统一 200 + `ok:false`：客户端代码才需要真的处理它们，
用 200 会把错误处理逻辑藏起来。

## 不做的事

- 无鉴权：内网训练组件，不是公网服务
- 无异步：训练侧本来就批量同步调用
- 无分页：SERP 最多 top_k 条，不需要翻页
- 无持久化：环境状态在内存，重启即重建（快照在磁盘上，可快速恢复）

## 用 urllib 客户端

```python
import json, urllib.request
data = json.dumps({"query": "液冷 PUE"}).encode()
req = urllib.request.Request("http://127.0.0.1:8080/v1/search", data=data,
                             headers={"Content-Type": "application/json"})
print(json.loads(urllib.request.urlopen(req).read()))
```
