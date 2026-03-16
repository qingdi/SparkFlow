-- SparkFlow PostgreSQL 初始化
-- 请用超级用户执行一次，例如: psql -U postgres -f scripts/setup_postgres.sql
-- 执行后：库与表均由 sparkflow 拥有，应用与迁移统一使用 .env 中 DATABASE_URL（用户 sparkflow）。

-- 1. 创建应用专用用户（不存在则创建）
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'sparkflow') THEN
    CREATE ROLE sparkflow WITH LOGIN PASSWORD 'sparkflow_password';
    RAISE NOTICE 'Created user sparkflow';
  ELSE
    RAISE NOTICE 'User sparkflow already exists';
  END IF;
END
$$;

-- 2. 创建数据库（需当前连接到 postgres 等已有库；若已存在则忽略错误）
CREATE DATABASE sparkflow OWNER sparkflow;

-- 若库已存在且 owner 不是 sparkflow，请用超级用户执行：
-- ALTER DATABASE sparkflow OWNER TO sparkflow;
