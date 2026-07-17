# Pytest-API-Framework · 系统架构设计

本文件记录框架的分层结构、关键约定与接口签名，作为实现与维护的参考。

---

## 1. 技术栈与选型理由

| 类别 | 选型 | 版本约束 | 为什么选 |
|------|------|----------|----------|
| 测试运行器 | **pytest** | >=7.4.0 | 事实标准，fixture 机制完美支撑 Token 注入与参数化 |
| HTTP 客户端 | **requests** | >=2.31.0 | 简洁稳定，返回值统一为 `requests.Response`，断言方便 |
| 数据格式 | **PyYAML** | >=6.0 | 测试数据写 YAML，数据驱动首选 |
| 报告 | **allure-pytest** | >=2.13.0 | 可视化报告 + `allure.step`/`allure.attach` |
| 数据库校验 | **pymysql** | >=1.1.0 | 预留 DB 校验能力 |
| Excel 数据源 | **openpyxl** | >=3.1.0 | 预留 Excel 数据驱动 |
| 并发执行 | **pytest-xdist** | >=3.3.0 | 预留并发（`-n`） |

> ⚠️ **allure 命令行工具不是 pip 包**：`allure-pytest` 只是 pytest 的"结果生成器"，真正 `allure serve/generate` 是 Java 写的命令行工具，需单独安装（见 README 第 5 节）。

## 2. 整体分层思想

按目录做**横向分层**，每一层只依赖下一层，确保"新增数据不改代码、改配置不改用例"：

```
config/   → 配置层：环境域名、DB 连接（与代码解耦，--env 切换）
common/   → 公共工具层：日志 / YAML / 随机造数 / DB / Excel（无业务）
api/      → 接口封装层：每个接口一个函数，入参(token,data) 返回 Response
testcases/→ 用例层：只做 parametrize + allure.step + 断言，不写请求细节
conftest.py→ 枢纽层：fixture 串联（日志/配置/Token 上下文）
```

**核心能力如何落地**：
- **数据驱动**：`data/*.yaml` 存数据，`testcases` 用 `@pytest.mark.parametrize("case", YamlUtil.load_yaml_cases(...))` 读取。
- **Token 全局提取**：`conftest.py` 的 `auth_token` fixture（scope=session）登录一次 → `TokenContext.set_token()` → 后续 booking 调用从上下文取 token 拼 header。
- **Allure 报告**：用例内 `allure.step()` 包关键步骤；断言失败 `allure.attach` 请求/响应。
- **Logging**：`common/log_util.py` 的 `LogUtil` 按天切割 → `logs/test_YYYYMMDD.log`，全模块统一 `from common.log_util import logger`。

## 3. 文件列表及相对路径

| 相对路径 | 职责 |
|----------|------|
| `config/__init__.py` | 包标识（空） |
| `config/config.yaml` | 多环境 base_url + DB 连接占位（默认 mock，预留 prod） |
| `config/config_manager.py` | `ConfigManager` 类：加载 yaml、按 env 取 base_url / db 配置 |
| `common/__init__.py` | 包标识（空） |
| `common/log_util.py` | `LogUtil` 类 + 模块级单例 `logger`（按天切割，控制台+文件） |
| `common/yaml_util.py` | `YamlUtil`：load_yaml / load_yaml_cases（数据驱动读数据） |
| `common/random_util.py` | `RandomUtil`：随机字符串/数字/造 booking 测试数据 |
| `common/db_util.py` | `DbUtil`：pymysql 封装（connect/query/execute/close） |
| `common/excel_util.py` | `ExcelUtil`：openpyxl 读 .xlsx → list[dict]（占位） |
| `common/token_context.py` | `TokenContext`：token 存储 + 有效性判断（被 conftest 持有） |
| `api/__init__.py` | 包标识（空） |
| `api/request_client.py` | `RequestClient`：封装 requests，自动拼 token 到 header |
| `api/auth_api.py` | `auth_login(client, username, password) -> Response` |
| `api/booking_api.py` | booking 增删改查 4 个函数 |
| `testcases/__init__.py` | 包标识（空） |
| `testcases/test_auth.py` | 登录用例（parametrize 多组凭证；示例数据驱动 + token 提取） |
| `testcases/test_booking.py` | booking CRUD 用例（parametrize 多组字段，Token fixture 串联） |
| `testcases/test_db_mock.py` | DbUtil 读库校验示例（无真实 DB 时用 mock 保跑通） |
| `data/auth.yaml` | 登录账号/密码（≥2 组，含 1 组有效 admin/password123） |
| `data/booking.yaml` | booking 字段（≥2 组，用于 CRUD 参数化） |
| `logs/.gitkeep` | 日志目录占位（运行时生成 test_YYYYMMDD.log） |
| `reports/.gitkeep` | Allure 结果目录占位（运行时生成） |
| `conftest.py` | 全局 fixture：config / logger / auth_token；注册 `--env` 选项 |
| `pytest.ini` | markers 注册、addopts（默认 --alluredir）、testpaths |
| `requirements.txt` | 依赖清单（>= 不锁小版本） |
| `README.md` | 项目说明 + 快速开始 + 技术 Q&A |
| `docs/system_design.md` | 本设计文档 |
| `docs/class-diagram.mermaid` | 类图 |
| `docs/sequence-diagram.mermaid` | 时序图 |
| `mock_server.py` | 本地零依赖 mock 服务（python mock_server.py 启动，运行 100% 稳定） |

## 4. 数据结构与接口（类图）

> 详见 `class-diagram.mermaid`。核心类与 API 函数签名如下：

### 4.1 common 层

```python
# common/log_util.py
class LogUtil:
    def __init__(self, name: str = "api_test", log_dir: str = "logs"): ...
    def get_logger(self) -> logging.Logger: ...
    def _init_handlers(self) -> None: ...   # FileHandler(TimedRotating,按天) + StreamHandler

logger: logging.Logger = LogUtil().get_logger()   # 模块级单例

# common/yaml_util.py
class YamlUtil:
    @staticmethod
    def load_yaml(path: str) -> dict: ...
    @staticmethod
    def load_yaml_cases(path: str) -> list: ...
    # 约定：yaml 顶层为 list，每项一个用例 dict；load_yaml_cases 直接返回该 list

# common/random_util.py
class RandomUtil:
    @staticmethod
    def random_string(length: int = 8) -> str: ...
    @staticmethod
    def random_int(min_v: int = 1, max_v: int = 9999) -> int: ...
    @staticmethod
    def random_booking_data() -> dict: ...   # 返回 {firstname,lastname,totalprice,depositpaid,bookingdates,additionalneeds}

# common/db_util.py
class DbUtil:
    def __init__(self, config: dict): ...   # config 含 host/port/user/password/db
    def connect(self) -> None: ...
    def query(self, sql: str, params: tuple = None) -> list: ...
    def execute(self, sql: str, params: tuple = None) -> int: ...
    def close(self) -> None: ...

# common/excel_util.py
class ExcelUtil:
    @staticmethod
    def read_excel(path: str, sheet_name: str = None) -> list: ...   # 首行作 key，返回 list[dict]

# common/token_context.py
class TokenContext:
    def __init__(self): self.token = None; self.expires_at = None
    def set_token(self, token: str, ttl: int = 3600) -> None: ...
    def get_token(self) -> str: ...
    def is_valid(self) -> bool: ...
```

### 4.2 config 层

```python
# config/config_manager.py
class ConfigManager:
    def __init__(self, env: str = "restful-booker"): ...
    def get_base_url(self) -> str: ...      # 例: http://127.0.0.1:5000
    def get_db_config(self) -> dict: ...    # 返回 {host,port,user,password,db}
    def get_env(self) -> str: ...
```

### 4.3 api 层

```python
# api/request_client.py
class RequestClient:
    def __init__(self, base_url: str, timeout: int = 10): ...
    def request(self, method: str, path: str, token: str = None,
                json: dict = None, params: dict = None, data=None) -> requests.Response: ...
    def get(self, path, token=None, **kw) -> requests.Response: ...
    def post(self, path, token=None, **kw) -> requests.Response: ...
    def put(self, path, token=None, **kw) -> requests.Response: ...
    def delete(self, path, token=None, **kw) -> requests.Response: ...

# api/auth_api.py
def auth_login(client: RequestClient, username: str, password: str) -> requests.Response: ...
#   POST /auth  body={"username":..,"password":..}

# api/booking_api.py
def create_booking(client: RequestClient, token: str, data: dict) -> requests.Response: ...
#   POST /booking
def get_booking(client: RequestClient, token: str, booking_id: int) -> requests.Response: ...
#   GET /booking/{id}
def update_booking(client: RequestClient, token: str, booking_id: int, data: dict) -> requests.Response: ...
#   PUT /booking/{id}
def delete_booking(client: RequestClient, token: str, booking_id: int) -> requests.Response: ...
#   DELETE /booking/{id}
```

> 关键约定：`api` 层所有函数**返回 `requests.Response`**，用例直接 `resp.status_code` / `resp.json()` 断言；`token` 统一作为入参，由 `RequestClient.request` 拼到 header（restful-booker 实际把 token 当作 cookie 名 `token`，`RequestClient` 在 `token` 非空时自动加 `Cookie: token=xxx`，对上层透明）。

## 5. 程序调用流程（时序图）

> 详见 `sequence-diagram.mermaid`，覆盖「运行 pytest → conftest 初始化日志/配置 → parametrize 读 YAML → 登录提取 token 入上下文 → fixture 注入 token → booking CRUD → allure.step 断言 → 写日志 → 生成 Allure 结果」。

要点复述：
1. `pytest` 启动 → `conftest` 用 `pytest_addoption` 注册 `--env`，实例化 `ConfigManager` 与 `LogUtil`。
2. `auth_token` fixture（scope=session）调用 `auth_login` → 从 `resp.json()["token"]` 提取 → `TokenContext.set_token()`。
3. `test_booking.py` 用 `parametrize` 读 `data/booking.yaml`，每组参数走 create→get→update→delete 全链路，`allure.step` 包裹每一步。
4. 断言失败 → `allure.attach` 附请求体/响应体；所有请求/断言经 `logger` 写入 `logs/test_YYYYMMDD.log`。
5. 运行结束 `reports/` 产出 Allure 结果，用户 `allure serve ./reports` 看 HTML。

## 6. 依赖包列表（requirements.txt）

```
pytest>=7.4.0
requests>=2.31.0
PyYAML>=6.0
allure-pytest>=2.13.0
pymysql>=1.1.0
openpyxl>=3.1.0
pytest-xdist>=3.3.0
```

**allure 命令行工具安装（必须单独装，非 pip）**：
- macOS：`brew install allure`
- Windows：`scoop install allure` 或 `choco install allure`
- 通用（需 Node）：`npm install -g allure-commandline`
- 验证：`allure --version`
然后才能 `allure serve ./reports` / `allure generate ./reports -o ./reports/html --clean`。

## 7. 共享知识（跨文件约定）

1. **响应对象**：`api` 层一律返回 `requests.Response`；用例只 `resp.status_code` / `resp.json()` 断言，不关心实现。
2. **Token 上下文**：`TokenContext` 在 `conftest` 中以 fixture（scope=session）实例化并返回；`api` 函数统一接收 `token: str` 入参，`RequestClient` 负责把 token 拼到请求（restful-booker 用 `Cookie: token=xxx`）。
3. **日志**：所有模块统一 `from common.log_util import logger`，**禁止**各自 `logging.getLogger` 新建；每条请求与断言都 `logger.info/error`。
4. **YAML 读取**：统一 `from common.yaml_util import YamlUtil` → `YamlUtil.load_yaml_cases("data/xxx.yaml")`。
5. **数据驱动写法**：`@pytest.mark.parametrize("case", YamlUtil.load_yaml_cases("data/booking.yaml"))`，用例入参 `case` 即一条数据 dict。
6. **路径约定**：所有相对路径以**项目根目录**（`Pytest-API-Framework/`）为基准；`conftest` 运行时确保 `os.getcwd()` 或加 `sys.path` 使 `api`/`common`/`config` 可 import。
7. **Allure 步骤粒度**：登录、发请求、断言各一个 `allure.step`；失败在 `except` 中 `allure.attach(name="request", body=...)` + `allure.attach(name="response", body=...)` 后 `raise`。
8. **多环境**：`conftest` 注册 `--env`（默认 `mock`），`ConfigManager(env).get_base_url()` 提供域名。
9. **并发安全**：`auth_token` fixture `scope=session`，pytest-xdist 下每个 worker 独立 session/独立 TokenContext，互不冲突；README 说明 `-n 4` 用法。

## 8. 任务依赖图（Mermaid）

```mermaid
graph TD
    T1[T1 项目基建] --> T2[T2 配置层]
    T1 --> T3[T3 公共工具]
    T1 --> T6[T6 测试数据]
    T1 --> T9[T9 CI骨架]
    T2 --> T4[T4 API封装]
    T3 --> T4
    T2 --> T5[T5 conftest]
    T3 --> T5
    T4 --> T5
    T4 --> T7[T7 测试用例]
    T5 --> T7
    T6 --> T7
    T7 --> T8[T8 README]
    T7 --> T10[T10 跑通验证]
    T8 --> T10
```

## 9. 待明确事项 / 注意事项

1. **Restful-booker 在线可用性**：靶场为公开 Heroku 服务，偶发 503/限流。验证时若遇网络失败，属环境偶发，非代码问题；README 注明"需联网 + 靶场可用"。本地运行默认走 `mock` 环境，离线 100% 稳定。
2. **allure 报告前置**：用户本机须单独装 allure 命令行（见第 6 节），否则只能得到 `reports/` 原始结果、无法看 HTML。
3. **数据库校验**：靶场无公开 DB，`test_db_mock.py` 采用"若 `config` 配了可达 DB 则真连查询，否则用 `unittest.mock` 模拟 `DbUtil.query` 返回样例行并断言校验逻辑"的方案，**保证无 DB 也能跑通**；README 说明如何指向真实库。
4. **token 传递形态**：restful-booker 的 `/booking` 写操作把 token 作为名为 `token` 的 cookie。`RequestClient` 在收到非空 `token` 时统一加 `Cookie: token=<token>`，对用例透明；若该靶场改版，仅改 `RequestClient` 一处。
5. **Python 版本**：基于 3.9+，`requirements.txt` 用 `>=` 不锁小版本。
6. **并发与顺序**：booking CRUD 同组内 create→get→update→delete 有强顺序依赖，xdist 仅在不同参数组/不同用例间并行，单组内步骤保持串行（默认同文件内串行，满足不冲突要求）。
