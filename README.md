# Pytest-API-Framework

> 一条 `pytest` 命令跑通 **Restful-booker「登录拿 Token → booking 增删改查」全链路**，
> 并产出 **Allure 可视化报告** + **按天切割日志** 的接口自动化测试框架。
> 面向接口自动化测试的轻量框架，注重代码可读性与中文注释。

---

## 一、背景

接口自动化是测试岗的高频技能。本项目用最主流的 `pytest + requests` 组合，
完整覆盖一条生产级接口测试链路，并重点体现 **4 大核心亮点**：

| 核心亮点 | 说明 | 落地位置 |
|------|------|----------|
| ① 数据驱动 | 测试数据写在 `data/*.yaml`，用例用 `@pytest.mark.parametrize` 读取，改数据不改代码 | `common/yaml_util.py` + `testcases/*.py` |
| ② Token 全局提取 | `conftest` 的 `auth_token`（session 级）登录一次，token 存入 `TokenContext` 注入用例 | `common/token_context.py` + `conftest.py` |
| ③ Allure 报告 | 关键步骤包 `allure.step`；断言失败 `allure.attach` 现场后 `raise` | `testcases/*.py` |
| ④ Logging | `LogUtil` 按天切割（`logs/test_YYYYMMDD.log`）+ 控制台 | `common/log_util.py` |

---

## 二、技术栈

| 类别 | 选型 | 说明 |
|------|------|------|
| 测试运行器 | pytest >= 7.4 | fixture 支撑 Token 注入与参数化 |
| HTTP 客户端 | requests >= 2.31 | 返回值统一为 `requests.Response` |
| 数据格式 | PyYAML >= 6.0 | 测试数据写 YAML，数据驱动首选 |
| 报告 | allure-pytest >= 2.13 | 可视化报告 + step/attach |
| 数据库校验 | pymysql >= 1.1 | 预留 DB 校验能力 |
| Excel 数据源 | openpyxl >= 3.1 | 预留 Excel 数据驱动 |
| 并发执行 | pytest-xdist >= 3.3 | 预留并发（`-n`） |

> ⚠️ **allure 命令行工具不是 pip 包**：`allure-pytest` 只生成结果，真正 `allure serve/generate`
> 是 Java 命令行工具，需单独安装（见第五节）。

---

## 三、目录结构

```
Pytest-API-Framework/
├── config/                 # 配置层：环境域名、DB 连接（与代码解耦，--env 切换）
│   ├── __init__.py
│   ├── config.yaml         # 多环境 base_url + DB 连接占位
│   └── config_manager.py   # ConfigManager：按 env 取 base_url / db 配置
├── common/                 # 公共工具层（无业务）
│   ├── log_util.py         # LogUtil：按天切割 + 控制台，模块级单例 logger
│   ├── yaml_util.py        # YamlUtil：load_yaml / load_yaml_cases（数据驱动）
│   ├── random_util.py      # RandomUtil：随机造数（string/int/booking）
│   ├── db_util.py          # DbUtil：pymysql 封装 connect/query/execute/close
│   ├── excel_util.py       # ExcelUtil：openpyxl 读 .xlsx（占位）
│   └── token_context.py    # TokenContext：token 存储 + 有效性判断
├── api/                    # 接口封装层：每个接口一个函数，返回 Response
│   ├── request_client.py   # RequestClient：封装 requests，自动拼 token 到 Cookie 头
│   ├── auth_api.py         # auth_login(client, username, password) -> Response
│   └── booking_api.py      # create/get/update/delete_booking(...) -> Response
├── testcases/              # 用例层：parametrize + allure.step + 断言
│   ├── test_auth.py        # 登录数据驱动（读 data/auth.yaml）
│   ├── test_booking.py     # booking CRUD 全链路（依赖 auth_token fixture）
│   └── test_db_mock.py     # mock 模拟读库校验示例
├── data/                   # 测试数据（YAML）
│   ├── auth.yaml           # ≥2 组账号密码
│   └── booking.yaml        # ≥2 组 booking 字段
├── logs/                   # 运行日志（运行时生成 test_YYYYMMDD.log）
├── reports/                # Allure 结果（运行时生成）
├── conftest.py             # 枢纽：--env / session fixture / auth_token
├── pytest.ini              # markers / addopts(--alluredir) / 日志
├── requirements.txt        # 依赖清单（>= 不锁小版本）
└── sanity_offline.py       # 离线自检脚本（不依赖网络）
```

---

## 四、如何运行

### 1. 准备环境（需要 Python 3.9+）

```bash
# 创建并激活虚拟环境（可选但推荐）
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 跑测试

```bash
# 默认环境（mock，本地零依赖），生成 Allure 结果到 ./reports
pytest testcases/ --alluredir=./reports

# 切换环境（对应 config.yaml 的 environments key）
pytest testcases/ --alluredir=./reports --env=prod

# 并发执行（每个 worker 独立 session/token）
pytest testcases/ --alluredir=./reports -n 4

# 只看冒烟用例
pytest testcases/ -m smoke
```

> 📌 默认 mock 环境**无需联网**；如需切换到 Restful-booker 靶场则需联网（公开 Heroku 服务，偶发 503/限流属正常）。

### 3. 看 Allure 报告（需单独装 allure 命令行）

```bash
# 安装 allure 命令行（任选其一）
brew install allure                 # macOS
scoop install allure                # Windows (scoop)
choco install allure                # Windows (choco)
npm install -g allure-commandline   # 通用（需 Node）

# 启动本地服务查看 HTML 报告
allure serve ./reports
# 或生成静态站点
allure generate ./reports -o ./reports/html --clean
```

> 📷 运行 `allure serve ./reports` 后可查看 HTML 报告，含用例通过率、step 明细、
> 以及失败用例的 attach 请求/响应体，方便快速定位问题。

### 4. 离线自检（不依赖网络）

```bash
python sanity_offline.py
```

验证：① YamlUtil 读 `data/auth.yaml` 拿到 ≥2 组；② LogUtil 写入 `logs/`；
③ TokenContext set/get/is_valid；④ DbUtil 在 mock 下 query 返回桩数据。

---

## 四·5、本地运行（离线稳定）

为了本地运行 100% 稳定、不依赖外网，框架内置了一个**零依赖本地 mock 服务**
（`mock_server.py`，仅用 Python 标准库）。`pytest` 现在默认 `--env=mock` 跑本地，
全部用例绿；真实 Restful-booker 靶场作为可选 smoke 靶场通过 `--env restful-booker` 联网使用。

### 启动方式（两个终端）

```bash
# 终端 1：启动本地 mock 服务（默认 http://127.0.0.1:5000）
python mock_server.py

# 终端 2：直接 pytest（默认 mock 环境，全部用例绿）+ 生成 Allure 结果
pytest
# 等价于 pytest --env=mock --alluredir=./reports -v
```

### 其他常用命令

```bash
# 可选：真实靶场 smoke（需联网，受 Restful-booker 可用性影响）
pytest --env restful-booker

# 看 Allure 报告（需单独安装 allure 命令行，见上方说明）
allure serve ./reports
```

### 说明

- **Token 自动处理**：`RequestClient` 在 token 非空时自动加 `Cookie: token=<token>`，
  mock 服务据此鉴权；登录 / 预订用例与真实靶场走完全相同的代码路径，零改动。
- **100% 稳定**：mock 服务为内存实现，数据存于进程内 `BOOKINGS`，不连库、不联网，
  本地运行不再受靶场限流 / 宕机影响。
- **Allure 报告**：默认 `--alluredir=./reports` 已开启，运行后 `allure serve ./reports`
  即可查看带 step / attach 的可视化报告。

---

## 五、设计思路（核心约定）

1. **响应对象**：`api` 层一律返回 `requests.Response`，用例只断言 `status_code` / `json()`。
2. **Token 透明传递**：`api` 函数统一收 `token: str`；`RequestClient` 在 token 非空时自动加
   `Cookie: token=<token>`（restful-booker 的鉴权形态），用例无需关心细节。
3. **日志统一**：所有模块统一 `from common.log_util import logger`，禁止各自新建 logger。
4. **YAML 统一**：数据驱动统一 `YamlUtil.load_yaml_cases("data/xxx.yaml")`。
5. **Allure 粒度**：登录、发请求、断言各一个 `allure.step`；失败在 `except` 中 `allure.attach` 后 `raise`。
6. **多环境**：`conftest` 注册 `--env`（默认 `mock`），`ConfigManager` 读对应段。
7. **并发安全**：`auth_token` fixture `scope=session`，xdist 下每 worker 独立，互不冲突。

---

## 六、技术 Q&A（设计要点）

**Q1：为什么用 fixture 管理 token，而不是在每个用例里登录？**
> fixture（scope=session）登录一次、全局共享，避免重复登录拖慢用例；token 存入 `TokenContext`
> 上下文，解耦登录逻辑与业务用例，符合"配置/数据/代码"分离原则。

**Q2：数据驱动怎么实现的？新增一条用例要改代码吗？**
> 用例用 `@pytest.mark.parametrize("case", YamlUtil.load_yaml_cases("data/xxx.yaml"))`，
> 数据全在 YAML。新增用例只需在 YAML 加一组，零代码改动。

**Q3：token 是怎么自动带上的？换鉴权方式（如 Bearer）要改很多地方吗？**
> `RequestClient.request` 在 `token` 非空时自动加 `Cookie: token=<token>`。换鉴权只需改
> 这一处（如改成 `Authorization: Bearer <token>`），上层用例完全不动。

**Q4：断言失败了怎么排查？**
> 每个断言包在 `allure.step` 中；失败时在 `except` 里 `allure.attach` 请求体 + 响应体再 `raise`，
> 报告里能直接看到失败现场；同时 `logs/test_YYYYMMDD.log` 有完整请求/响应流水。

**Q5：日志为什么按天切割？**
> 长时间运行会产生大量日志，按天（`TimedRotatingFileHandler`, when="midnight"）切割便于归档与排查，
> 保留最近 30 天，避免单文件过大。

**Q6：pytest-xdist 并发会冲突吗？**
> 不会。`auth_token` 是 session 级 fixture，xdist 下每个 worker 有独立 session、独立 TokenContext，
> 各自登录一次，互不干扰；同组内 create→get→update→delete 保持串行，保证顺序正确。

**Q7：数据库校验为什么用 mock？**
> 靶场无公开 DB。用 `unittest.mock` 模拟 `DbUtil.query` 返回桩数据，示例"操作后读库校验"的断言逻辑；
> 真实项目把 mock 换成真实 `DbUtil(config)` 连库即可，断言代码完全复用。

---

## 七、已知限制 / 后续可扩展

- 靶场为公开服务，稳定性依赖外网；生产可指向自有服务。
- allure HTML 报告需本机单独安装 allure 命令行（非 pip 包）。
- Excel 数据驱动、并发能力已预留接口与说明，可按需扩展。
