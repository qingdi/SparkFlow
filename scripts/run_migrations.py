#!/usr/bin/env python3
"""统一迁移入口：按顺序执行所有 schema 迁移（使用 .env 中 DATABASE_URL）。

使用方式：在项目根目录执行
  python scripts/run_migrations.py

要求：已执行 scripts/setup_postgres.sql，DATABASE_URL 使用 sparkflow 用户，以便拥有表结构变更权限。
新增迁移：在 MIGRATIONS 中追加脚本路径，脚本需幂等（如用 IF NOT EXISTS）。
"""

import subprocess
import sys
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

# 按顺序执行的迁移脚本（相对于项目根，需幂等）
MIGRATIONS = [
    "scripts/migrate_add_product_version_history.py",
    "scripts/migrate_p0_tables.py",
]


def main():
    for path in MIGRATIONS:
        print(f"Running migration: {path}")
        r = subprocess.run([sys.executable, path], cwd=ROOT)
        if r.returncode != 0:
            print(f"Migration failed: {path}", file=sys.stderr)
            sys.exit(r.returncode)
    print("All migrations completed.")


if __name__ == "__main__":
    main()
