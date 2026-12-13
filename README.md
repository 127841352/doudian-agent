# doudian-agent（抖店 Agent 助理）

> 面向 AI Agent 与个人商家的 **抖店后台 + 巨量千川** 纯 HTTP 命令行助理与已实测接口目录（基于 macOS 抖店工作台本地登录态）。

无需浏览器自动化，无需手写签名，只需保持本机「抖店工作台」客户端处于登录状态，即可由人工或 AI Agent（Claude Code / Codex / OpenClaw / Skill / 自定义工作流）直接通过 CLI 或 Python SDK 拉取店铺数据、巡检接口健康度、查询千川投放计划与商品机审预审结果，或从客户端本地缓存提取新鲜签名 URL 重放取数。

---

## 核心特性

- **零额外登录 / 统一鉴权**：从 macOS Keychain 读取 `抖店工作台 Safe Storage` 密钥，在临时目录中解密 `Cookies` 数据库（用后即毁，不在 `/tmp` 残留明文或副本），同时兼容经典 Chromium `v10` 与新版 32 字节 `sha256(host_key)` 前缀格式。
- **抖店后台直连（`fxg.jinritemai.com`）**：内置 **146 个收录 / 120 个已实测可用** 接口目录（覆盖商品、订单、售后、物流、流量罗盘、营销、资金、店铺、客服、用户、治理等 12 个类目），支持全量/核心模式抓取、接口健康巡检、候选接口探测与旧快照自动归档。
- **巨量千川直连（`qianchuan.jinritemai.com`）**：内置 **155 个去重已验证** 千川接口；千川与抖店共用 `.jinritemai.com` 会话 Cookie，绝大多数接口可直接纯 HTTP GET/POST 调用。
- **千川商品投放与机审预审诊断**：内置商品投放状态查询、计划绑定商品查询、广告文案违禁词检测、商品机审预审（`async-check-product`）以及「抖店在售商品 × 千川投放/预审 + 主体资质失效下架」一键全量扫描。
- **客户端缓存签名重放**：针对少数强校验 `msToken`/`a_bogus` 的页面接口，直接从客户端 Electron 磁盘缓存（`Partitions/*/Cache/Cache_Data/*_0`）提取刚访问过的带签名 URL 并趁过期前重放。
- **开箱适配 AI Agent**：全部子命令支持无交互调用、前置登录态快速失败（Fail-Fast），零账号硬编码（自动解析 `shop_id` 与 `aavid`），配合内置的 [docs/API.md](docs/API.md) 接口文档即可让 AI 直接发现并调用接口。

---

## 工作原理

```text
macOS Keychain ("抖店工作台 Safe Storage")
        │  PBKDF2-HMAC-SHA1 (1003 rounds) → AES-128-CBC key
        ▼
~/Library/Application Support/抖店工作台/Cookies (SQLite)
        │  临时目录拷贝解密（进程结束自动销毁）
        ▼
.jinritemai.com 会话 Cookie
   ├──► https://fxg.jinritemai.com        (抖店后台抓取 / 巡检 / 探测)
   └──► https://qianchuan.jinritemai.com  (千川直连 / 机审预审 / 缓存签名重放)
```

---

## 环境要求与安装

- **操作系统**：macOS（Cookie 解密依赖 macOS Keychain `security` 工具与抖店工作台 macOS 客户端）
- **Python**：3.10+
- **前置条件**：已安装并登录「抖店工作台」桌面客户端

```bash
# 直接安装（内置接口目录随包安装，可在任意工作目录运行）
pip install .

# 或开发/可编辑模式安装
pip install -e .

# 或者仅安装依赖后直接以模块方式运行
pip install -r requirements.txt
PYTHONPATH=src python3 -m doudian_agent --help
```

安装后默认提供 `doudian-agent` 命令，并附带简写别名 `doudian`（两者完全等价）。如需自定义路径或覆盖默认 `shop_id` / `aavid`，可参考 [.env.example](.env.example) 创建 `.env`（多数情况下**无需配置**）。

---

## 快速上手（CLI）

### 1. 验证本地登录态

```bash
doudian-agent auth check
```

> 首次运行时，macOS 可能会弹出 Keychain 授权提示框，点击「允许」或「始终允许」即可。

### 2. 抖店后台抓取与接口巡检

```bash
# 仅抓取核心业务接口（商品/订单/售后/登录信息，耗时短）
doudian-agent crawl --core

# 抓取内置 endpoints.json 中全部已验证接口，按 12 个类目落盘到 data/<时间戳>/
doudian-agent crawl

# 全量接口健康巡检（自动校验登录态，更新目录，记录日志，并归档超过 7 天的旧快照）
doudian-agent maintain

# 探测新候选路径文件（每行一个路径）
doudian-agent probe candidates.txt --limit 40

# 对缺参接口尝试自动补全参数
doudian-agent fix-params

# 重新生成接口清单文档 docs/API.md
doudian-agent docs
```

### 3. 巨量千川直连与商品诊断

```bash
# 验证千川登录态并输出 adv_id
doudian-agent qc whoami

# 任意接口 GET / JSON POST 直连
doudian-agent qc get /ad/api/v1/account/user/info
doudian-agent qc post /ad/api/pmc/v1/config/center '{}'

# 探测某个千川接口是否存在 / 缺少哪个必填字段
doudian-agent qc probe /ad/api/pmc/v1/uni-promotion/ad/list-summary

# 获取全域推广（乘方）计划列表
doudian-agent qc summary --mar-goal 1 --start 2026-09-01

# 巡检内置 qianchuan.json 中全部 GET 接口
doudian-agent qc sweep

# 查询指定商品在千川侧的投放状态（支持逗号分隔多个 ID）
doudian-agent qc products 1234567890123456789

# 查询千川计划详情及绑定商品
doudian-agent qc ad 9876543210

# 广告文案合规检测（绝对化用语 / 违禁词）
doudian-agent qc text "全网最低价限时抢购"

# 单商品千川机审预审（排查“不可投放”具体原因与 reason_code）
doudian-agent qc check 1234567890123456789

# 抖店在售商品 × 千川状态 × 机审预审 × 资质失效下架 一键全量扫描
doudian-agent qc scan
```

### 4. 客户端缓存提取签名 URL 并重放

针对需要页面 JS 计算 `msToken` / `a_bogus` 的少数接口（裸调常返回 HTTP 200 空体）：

1. 在抖店工作台客户端里打开对应的千川页面；
2. 趁签名未过期（通常几分钟内），立刻执行：

```bash
# 扫描最近 5 分钟缓存并重放全部千川 API 请求
doudian-agent qc replay

# 放宽到最近 15 分钟，且只重放 URL 含 product 或 aweme 的接口
doudian-agent qc replay --minutes 15 --only product,aweme
```

重放结果将保存至 `data/qc_replay/<时间戳>/`。

---

## Python API 示例

```python
from doudian_agent import FxgClient, QianchuanClient
from doudian_agent.qianchuan import pre_audit_product, scan_products

fxg = FxgClient()
ok, shop = fxg.whoami()
print("当前店铺:", ok, shop)

qc = QianchuanClient(cookies=fxg.cookies)
ok_qc, adv = qc.whoami()
print("当前千川账户:", ok_qc, adv)

# 单商品机审预审
audit = pre_audit_product(qc, product_id="1234567890123456789", fxg_client=fxg)
print(audit)

# 全量扫描抖店在售商品与千川预审状态
report = scan_products(fxg, qc)
print(f"扫描完成，共 {len(report['rows'])} 个商品")
```

---

## 目录结构

```text
doudian-agent/
├── README.md
├── LICENSE                        # MIT License
├── pyproject.toml                 # 打包配置与 `doudian-agent` / `doudian` CLI 入口
├── requirements.txt
├── .env.example                   # 可选环境变量示例
├── .github/workflows/ci.yml       # GitHub Actions 测试与打包验证
├── docs/
│   └── API.md                     # 由内置 catalog 自动生成的完整接口清单
├── scripts/
│   └── gen_api_md.py              # 文档生成脚本
├── src/doudian_agent/
│   ├── auth.py                    # macOS Keychain + Chromium v10 Cookie 解密
│   ├── client.py                  # FxgClient / QianchuanClient 统一 HTTP 客户端
│   ├── config.py                  # 路径与环境变量配置
│   ├── docs_gen.py                # docs/API.md 渲染器
│   ├── cli.py                     # 统一命令行入口
│   ├── catalog/
│   │   ├── endpoints.json         # 抖店后台接口目录（146 收录 / 120 可用）
│   │   └── qianchuan.json         # 千川广告接口目录（155 去重，含核心接口备注）
│   ├── doudian/                   # 抖店抓取、巡检、探测与参数修复
│   └── qianchuan/                 # 千川直连、商品诊断与客户端缓存重放
└── tests/                         # 离线单元测试（不依赖本机真实登录态）
```

完整接口清单见 [docs/API.md](docs/API.md)。

---

## 已知边界与踩坑说明

- **千川错误码语义**：
  - `40002`（路径权限校验失败）通常表示**接口路径不存在**，不一定是风控拦截；请先用 `doudian-agent qc whoami` 确认会话是否过期（客户端被强制下线也会导致鉴权失败）。
  - 返回 `Field "X" is required` 说明接口存在，只是缺少对应参数；千川 POST 仅接受 `application/json`，不接受 form 编码。
- **精选联盟（`buyin.jinritemai.com`）**：使用独立登录体系，抖店工作台 Cookie 无法直接复用到联盟业务接口，暂未纳入本工具。
- **接口变动**：平台内部接口路径与字段会随版本迭代调整，建议定期运行 `doudian-agent maintain` 与 `doudian-agent qc sweep` 校验可用性。

---

## 运行测试

```bash
pip install -e ".[dev]"
pytest
```

---

## 安全提示与免责声明

1. **请勿泄露凭证与经营数据**：本仓库的 `.gitignore` 已默认忽略 `auth/`、`data/`、`archive/`、`logs/`、`.env` 与 `*.db`。如二次开发，请确保不要把真实 Cookie、订单/客户数据或店铺快照提交到公开仓库。
2. **合理控制频率**：工具默认内置了请求间隔（`--delay`），请勿调小间隔进行高频并发抓取，以免触发平台限流或账号异常。
3. **免责声明**：本项目仅用于个人店铺数据备份、自研效率工具 / AI Agent 集成及技术学习研究，与抖音电商、抖店、巨量千川官方无任何关联。使用本项目所产生的一切风险与后果由使用者自行承担，请遵守相关平台服务协议与法律法规。

## License

[MIT](LICENSE)
