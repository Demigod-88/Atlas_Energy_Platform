"""Apply the Atlas OLTP and observability DDL to the configured Postgres database."""

import psycopg

from scripts.runtime_config import REPO_ROOT, pg_kwargs


def main():
    sql = (REPO_ROOT / "pipelines" / "sql" / "oltp.sql").read_text(encoding="utf-8")
    with psycopg.connect(**pg_kwargs()) as conn:
        conn.execute(sql, prepare=False)
    print("Atlas schemas and tables are ready.")


if __name__ == "__main__":
    main()
