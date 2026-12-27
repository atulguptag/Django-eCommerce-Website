"""Create a private, portable PostgreSQL archive outside the running web service."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
from datetime import datetime, timezone

from psycopg.conninfo import conninfo_to_dict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path("backups"))
    args = parser.parse_args()
    url = os.environ.get("DATABASE_URL", "")
    if not url.startswith(("postgresql://", "postgres://")):
        parser.error("Set DATABASE_URL in the shell to the PostgreSQL database to back up.")
    conn = conninfo_to_dict(url)
    if not conn.get("dbname") or not conn.get("host"):
        parser.error("DATABASE_URL must specify the database and host.")

    # Keep passwords out of shell history and process arguments. Use libpq's
    # connection variables for the dump process, including any TLS CA path.
    env = {key: value for key, value in os.environ.items() if not key.startswith("PG")}
    env.pop("DATABASE_URL", None)
    for key in ("host", "port", "user", "password", "sslmode", "sslrootcert", "sslcert", "sslkey"):
        if key in conn:
            env["PG" + key.upper()] = conn[key]
    env["PGDATABASE"] = conn["dbname"]
    # TLS applies to TCP. A single local Unix socket never uses the network.
    if not (conn["host"].startswith("/") and "," not in conn["host"]):
        env.setdefault("PGSSLMODE", "require")
        if env["PGSSLMODE"] not in {"require", "verify-ca", "verify-full"}:
            parser.error("Network backups require TLS.")
    env["PGCONNECT_TIMEOUT"] = "15"

    args.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = args.directory / f"store-{timestamp}.dump"
    with tempfile.TemporaryDirectory(dir=args.directory) as temporary:
        archive = Path(temporary) / "database.dump"
        subprocess.run(["pg_dump", "--no-password", "--format=custom", "--file", archive],
                       env=env, check=True)
        archive.chmod(0o600)
        subprocess.run(["pg_restore", "--list", archive], check=True, stdout=subprocess.DEVNULL)
        archive.replace(output)
    print(output)


if __name__ == "__main__":
    main()
