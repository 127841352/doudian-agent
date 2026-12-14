# doudian-agent（抖店 Agent 助理）

小卖家管抖店挺琐碎的：每天要看订单和售后、查商品有没有被下架、看千川里哪些品投不出去、被机审拒在哪个词上。想接 Agent（Claude Code、Codex、OpenClaw 等）帮忙管店，**但个人和小卖家基本申请不到抖店官方开放平台的 API**，走浏览器自动化又慢又容易撞风控。

这个项目做的事情很简单：**直接复用 macOS 上「抖店工作台」客户端的本地登录态**，把抖店后台和巨量千川的常用查询做成纯 HTTP 命令行工具，顺带整理好了已经实测可用的接口清单（抖店 120 个、千川 155 个）。

电脑上只要挂着抖店工作台，你或者你的 Agent 就能直接在终端查数据、排查投放问题，不用折腾浏览器登录，也不用写一堆脚本。

## 能帮小卖家做什么

- **查店铺日常数据**：拉取在售商品、订单列表、各状态订单数、售后待处理数、流量罗盘、店铺体验分和违规概况，存成 JSON 方便 Agent 直接读。
- **排查千川“商品不可投放”**：把抖店在售商品和千川侧状态、机审预审结果对一遍，直接告诉你哪个品被拒、拒在什么原因（比如价格描述违规 `1000622`），顺便标出因主体资质失效被强制下架的商品。
- **广告文案自检**：发计划前先跑一下千川文案检测接口，提前找出危险词和警示词。
- **查千川计划与账号数据**：查全域推广（乘方）计划列表、计划下绑定的商品，或者直接 GET/POST 调其他已收录的千川接口。
- **补救需要签名的页面接口**：千川里少数接口要求前端现算 `msToken`/`a_bogus`，在工作台里点开一下对应页面，立刻跑重放命令就能从客户端本地缓存里把带签名的请求捞出来取数。

## 怎么配合 Agent 用

装好之后，把仓库路径（或 [docs/API.md](docs/API.md)）给你的 Agent 看，平时就可以直接用大白话让它干活：

- “跑一下 `doudian-agent qc scan`，看看有哪些在售商品在千川投不了，列出具体原因。”
- “用 `doudian-agent crawl --core` 拉一下最新的订单和售后数据，汇总待发货和待处理售后。”
- “用 `doudian-agent qc text` 帮我测一下这几条推广文案有没有违禁词。”
- “参考 `docs/API.md`，帮我查一下店铺体验分和最近的违规记录。”

命令跑之前会自动检查登录态，如果工作台掉线了会直接报错提醒你重新登录，不会卡住，也不会乱发一堆失败请求。

## 安装

目前仅支持 **macOS**（需要从本机钥匙串读取抖店工作台客户端的 Cookie），要求 Python 3.10+。

使用前先确保本机已经打开并登录了「抖店工作台」桌面客户端。

```bash
git clone https://github.com/127841352/doudian-agent.git
cd doudian-agent
pip install .
```

装完后可以用 `doudian-agent`，也可以直接敲短命令 `doudian`（效果一样）。不想安装到环境里的话，装完依赖也能直接跑：

```bash
pip install -r requirements.txt
PYTHONPATH=src python3 -m doudian_agent --help
```

`shop_id` 和千川 `aavid` 都会在登录态有效时自动获取，一般不用手动配置。如果要改数据保存目录或手动指定店铺 ID，参考 [.env.example](.env.example) 建一个 `.env` 就行。

## 常用命令

### 1. 先检查登录态通不通

```bash
doudian-agent auth check
```

第一次跑的时候 macOS 会弹钥匙串授权框，点“允许”或“始终允许”就行。

### 2. 店铺数据抓取与接口巡检

```bash
# 只拉核心数据（商品、订单、售后、店铺信息），速度快，适合日常让 Agent 调
doudian-agent crawl --core

# 拉取全部已验证的抖店接口，按类目存到 data/<时间戳>/
doudian-agent crawl

# 全量重测接口可用性，更新目录，并把 7 天前的旧快照打包进 archive/
doudian-agent maintain

# 探测新的候选接口（每行一个路径）
doudian-agent probe candidates.txt --limit 40

# 尝试补全缺参接口
doudian-agent fix-params

# 重新生成接口清单 docs/API.md
doudian-agent docs
```

### 3. 千川投放排查与直连

```bash
# 确认千川登录态
doudian-agent qc whoami

# 在售商品 × 千川投放状态 × 机审预审 × 资质失效下架 一次扫全
doudian-agent qc scan

# 查单个商品的千川机审预审结果
doudian-agent qc check 1234567890123456789

# 查商品在千川侧的投放状态（多个 ID 用逗号隔开）
doudian-agent qc products 1234567890123456789

# 查某条推广计划绑定了哪些商品
doudian-agent qc ad 9876543210

# 测广告文案违禁词 / 警示词
doudian-agent qc text "全网最低价限时抢购"

# 查全域推广（乘方）计划列表
doudian-agent qc summary --mar-goal 1 --start 2026-09-01

# 直接调任意千川 GET / POST 接口
doudian-agent qc get /ad/api/v1/account/user/info
doudian-agent qc post /ad/api/pmc/v1/config/center '{}'

# 探路：看某个千川接口存不存在、缺哪个字段
doudian-agent qc probe /ad/api/pmc/v1/uni-promotion/ad/list-summary

# 巡检已收录的千川 GET 接口
doudian-agent qc sweep
```

### 4. 客户端缓存重放（针对需要签名的接口）

如果某个千川页面接口裸调返回空内容，说明它要求前端现算 `msToken`/`a_bogus`：

1. 在抖店工作台里点开那个千川页面；
2. 几分钟内（签名过期前）在终端运行：

```bash
# 扫最近 5 分钟缓存并重放
doudian-agent qc replay

# 放宽到 15 分钟，只重放路径含 product 或 aweme 的请求
doudian-agent qc replay --minutes 15 --only product,aweme
```

结果会存在 `data/qc_replay/<时间戳>/` 下。

## Python 里直接调

```python
from doudian_agent import FxgClient, QianchuanClient
from doudian_agent.qianchuan import pre_audit_product, scan_products

fxg = FxgClient()
print(fxg.whoami())

qc = QianchuanClient(cookies=fxg.cookies)
print(qc.whoami())

# 查单个商品机审预审
print(pre_audit_product(qc, product_id="1234567890123456789", fxg_client=fxg))

# 扫全部在售商品
report = scan_products(fxg, qc)
print(f"共扫描 {len(report['rows'])} 个商品")
```

## 原理与目录

思路就是从 macOS 钥匙串拿到 `抖店工作台 Safe Storage` 密钥，把客户端的 `Cookies` 数据库拷贝到临时目录解密（读完即删，不在 `/tmp` 留文件），拿到 `.jinritemai.com` 的登录态后直接请求 `fxg.jinritemai.com` 和 `qianchuan.jinritemai.com`。

已验证的完整接口列表在 [docs/API.md](docs/API.md)。

```text
doudian-agent/
├── docs/API.md                # 整理好的抖店 + 千川接口清单
├── src/doudian_agent/
│   ├── auth.py                # 读钥匙串、解工作台 Cookie
│   ├── client.py              # 抖店 / 千川 HTTP 客户端
│   ├── cli.py                 # 命令行入口
│   ├── catalog/               # 内置接口目录（endpoints.json / qianchuan.json）
│   ├── doudian/               # 店铺抓取、巡检、探路
│   └── qianchuan/             # 千川直连、商品预审、缓存重放
└── tests/                     # 离线单测
```

## 几点说明

- 千川报 `40002` 一般是接口路径不对，不一定是风控；先跑 `doudian-agent qc whoami` 确认没掉登录。POST 请求必须传 JSON，不认 form 编码。
- 精选联盟（`buyin.jinritemai.com`）是独立登录体系，工作台 Cookie 不能直接通，目前没包含进来。
- 平台接口随时可能调整，隔阵子跑一下 `doudian-agent maintain` 和 `doudian-agent qc sweep` 就能知道哪些变了。
- `.gitignore` 已经默认排除了 `data/`、`auth/`、`logs/`、`.env` 和 `.db`，自己二开时注意别把店铺数据或 Cookie 推到公开仓库。
- 默认请求之间都留了间隔，别把 `--delay` 调得太激进，避免触发限流。

## 开发与测试

```bash
pip install -e ".[dev]"
pytest
```

## 写在最后

本来是自己管抖店、又申请不到抖店官方 API，写来偷懒用的，整理出来分享给同样在用 Agent 的小卖家。如果刚好帮到了你，顺手在右上角点个 **Star ⭐** 支持一下吧；还缺什么功能或接口，欢迎直接提 Issue 留言。

## 免责声明

本项目只用来做个人店铺的数据备份、日常排查和接 Agent 提效，和抖音电商、抖店、巨量千川官方没有关系。请遵守平台规则和法律法规，使用风险自行承担。

## License

[MIT](LICENSE)
