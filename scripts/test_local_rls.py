"""Test SQL policies on disposable local PostgreSQL with a synthetic auth.uid.

This is not a Supabase integration test. It creates a temporary empty database
and does not connect to any configured or production server.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

from pgserver import PostgresServer, psql

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = """
create role anon nologin;
create role authenticated nologin;
create schema auth;
grant usage on schema auth to anon, authenticated;
create function auth.uid() returns uuid language sql stable as $$
  select (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub')::uuid
$$;
"""


def main() -> None:
    with TemporaryDirectory(prefix="dr-041-postgres-") as tmp:
        with PostgresServer(Path(tmp) / "db", cleanup_mode="stop") as server:
            uri = server.get_uri()
            psql([uri, "-v", "ON_ERROR_STOP=1", "-c", BOOTSTRAP])
            for path in (
                ROOT / "supabase/migrations/20261207000000_upload_ownership.sql",
                ROOT / "supabase/tests/upload_ownership.sql",
            ):
                psql([uri, "-v", "ON_ERROR_STOP=1", "-f", str(path)])
                print(f"Passed: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
