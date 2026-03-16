# 🗄️ SparkFlow 数据库设置指南

本指南说明如何初始化 PostgreSQL（库与权限由项目定义），以及如何运行迁移。Redis、ChromaDB 仅需连接串，无建库脚本。

## 一、PostgreSQL：项目定义的权限与流程

### 1. 初始化（仅需执行一次，用超级用户）

使用 **PostgreSQL 超级用户**（如 `postgres` 或本机管理员）执行项目提供的 SQL，创建库和专用用户，**后续建表与迁移均由该用户完成，避免权限问题**。

```bash
# 示例：用 postgres 执行（按你本机实际超级用户调整）
psql -U postgres -f scripts/setup_postgres.sql
```

脚本会：

- 创建用户 `sparkflow`，密码 `sparkflow_password`（生产环境请在 SQL 或执行前改密码）
- 创建数据库 `sparkflow`，owner 为 `sparkflow`

- 若库已存在且 owner 不是 `sparkflow`，可先改 owner：`ALTER DATABASE sparkflow OWNER TO sparkflow;`（用超级用户执行）。
- 若要**完全删掉旧库、用新 psql 从头来**：**backend/.env 里的 sparkflow 账号没有权限删库**，必须用**当前库的 owner 或 PostgreSQL 超级用户**执行一次，例如（按你本机实际用户名改 `-U`）：
  ```bash
  psql -U postgres -c "DROP DATABASE IF EXISTS sparkflow;"
  psql -U postgres -f scripts/setup_postgres.sql
  ```
  若你本机库的 owner 是 `houziqiang`，则用：`psql -U houziqiang -c "DROP DATABASE IF EXISTS sparkflow;"` 再执行 `setup_postgres.sql`。

### 2. 配置 backend/.env

在 **backend/.env** 中配置（与迁移、应用共用）：

```
DATABASE_URL=postgresql+asyncpg://sparkflow:sparkflow_password@localhost:5432/sparkflow
```

### 3. 运行迁移（表结构变更由项目维护）

在项目根目录执行，按顺序应用所有 schema 迁移（如加列、加表）：

```bash
python scripts/run_migrations.py
```

新增迁移时，在 `scripts/run_migrations.py` 的 `MIGRATIONS` 列表里追加脚本路径即可，迁移脚本需幂等（例如使用 `IF NOT EXISTS`）。

### 4. 启动应用

```bash
python -m backend.main
```

应用启动时会执行 `Base.metadata.create_all`，创建尚未存在的表；表与后续迁移均由 `sparkflow` 拥有，无需再换账号。

---

## 二、Redis

在 **backend/.env** 中配置即可，无需建库脚本：

```
REDIS_URL=redis://localhost:6379
```

---

## 三、ChromaDB 与本地数据目录

ChromaDB 与情报 JSON、上传文件等均落在 **本地数据目录** 下（默认 `data/`），应用启动时会自动创建。

- **生成位置**：由 **进程启动时的当前工作目录（cwd）** 决定。在项目根执行 `python -m backend.main` 时，目录为 `<项目根>/data/`；部署时若通过 systemd/进程管理器启动，则取决于配置的 `WorkingDirectory` 或等价设置。
- **自定义路径**：在 `backend/.env` 中设置 `DATA_DIR` 可覆盖默认。例如部署时设为绝对路径：`DATA_DIR=/var/lib/sparkflow`，则 ChromaDB 为 `/var/lib/sparkflow/chromadb/`，情报为 `/var/lib/sparkflow/intelligence/` 等。不配置则使用默认 `data`（相对 cwd）。

---

## 四、验证

- **PostgreSQL**：`psql -U sparkflow -d sparkflow -h localhost -c "\dt"`
- **Redis**：`redis-cli PING`（应返回 PONG）
- **应用**：启动后日志中应出现 `All databases initialized successfully`

---

## 五、常见问题

- **连接被拒绝**：确认 PostgreSQL/Redis 已启动，主机与端口正确。
- **迁移报错 must be owner**：说明当前 `DATABASE_URL` 对应用户不是表 owner。请确保已按「一」执行 `setup_postgres.sql`，且 **backend/.env** 使用 `sparkflow` 用户。
