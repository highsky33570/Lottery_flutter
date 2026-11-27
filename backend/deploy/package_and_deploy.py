"""
Build a no-source Linux binary on the target host, install it, wipe build tree.

Usage (from repo):
  pip install paramiko
  python backend/deploy/package_and_deploy.py --host 8.217.132.149 --user root --password "..."

Server ends up with ONLY:
  /opt/cn-lottery/cn-lottery-backend   (binary)
  /opt/cn-lottery/.env
  /opt/cn-lottery/data/
  /opt/cn-lottery/scrape/
  /etc/systemd/system/cn-lottery-backend.service
"""

from __future__ import annotations

import argparse
import io
import os
import secrets
import sys
import tarfile
import time
from pathlib import Path

try:
    import paramiko
except ImportError:
    print("Install paramiko first: pip install paramiko", file=sys.stderr)
    raise SystemExit(1)

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
FIXTURES_SRC = REPO / "app" / "assets" / "data"
REMOTE_BUILD = "/tmp/cn-lottery-build"
REMOTE_OPT = "/opt/cn-lottery"


def _add_tree(tar: tarfile.TarFile, src: Path, arcname: str, exclude_names: set[str] | None = None) -> None:
    exclude_names = exclude_names or set()
    for path in src.rglob("*"):
        if any(p in exclude_names for p in path.parts):
            continue
        if path.is_file():
            tar.add(path, arcname=f"{arcname}/{path.relative_to(src).as_posix()}")


def make_build_tarball() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        _add_tree(tar, BACKEND / "app", "app", exclude_names={".venv", "__pycache__", "data"})
        tar.add(BACKEND / "requirements.txt", arcname="requirements.txt")
        tar.add(BACKEND / "deploy" / "run_server.py", arcname="run_server.py")
        tar.add(BACKEND / "deploy" / "cn_lottery_backend.spec", arcname="cn_lottery_backend.spec")
        # Bundle Flutter fixtures for first-boot seed (no Crawl4AI needed for latest sync).
        for name in ("catalog.json", "latest.json", "history_bundle.json", "home_extras.json"):
            p = FIXTURES_SRC / name
            if p.exists():
                tar.add(p, arcname=f"fixtures/{name}")
    return buf.getvalue()


def ssh_connect(host: str, user: str, password: str, port: int = 22) -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(host, port=port, username=user, password=password, timeout=30)
    return client


def run(client: paramiko.SSHClient, cmd: str, timeout: int = 600) -> tuple[int, str, str]:
    print(f"$ {cmd}")
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", errors="replace")
    err = stderr.read().decode("utf-8", errors="replace")
    code = stdout.channel.recv_exit_status()
    if out.strip():
        print(out.rstrip())
    if err.strip():
        print(err.rstrip(), file=sys.stderr)
    return code, out, err


def sftp_write(client: paramiko.SSHClient, remote_path: str, data: bytes) -> None:
    sftp = client.open_sftp()
    with sftp.file(remote_path, "wb") as f:
        f.write(data)
    sftp.close()


def sftp_put_text(client: paramiko.SSHClient, remote_path: str, text: str) -> None:
    sftp_write(client, remote_path, text.encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", required=True)
    parser.add_argument("--user", default="root")
    parser.add_argument("--password", default=os.environ.get("DEPLOY_SSH_PASSWORD", ""))
    parser.add_argument("--port", type=int, default=22)
    parser.add_argument("--admin-password", default="CnL0ttery#2026Safe")
    args = parser.parse_args()
    if not args.password:
        print("Missing --password or DEPLOY_SSH_PASSWORD", file=sys.stderr)
        return 2

    print("Packaging build context (source used only for remote compile)...")
    tarball = make_build_tarball()
    print(f"  tarball size: {len(tarball) / 1024:.1f} KB")

    print(f"Connecting to {args.user}@{args.host}...")
    client = ssh_connect(args.host, args.user, args.password, args.port)
    try:
        run(client, f"rm -rf {REMOTE_BUILD} && mkdir -p {REMOTE_BUILD}")
        print("Uploading build tarball...")
        sftp_write(client, f"{REMOTE_BUILD}/src.tar.gz", tarball)

        # Build tools + uv (pins Python 3.12; host may only have 3.14 which breaks pydantic pins)
        run(
            client,
            "export DEBIAN_FRONTEND=noninteractive; "
            "apt-get update -y && "
            "apt-get install -y curl ca-certificates binutils build-essential || true",
            timeout=900,
        )

        remote_script = f"""
set -e
cd {REMOTE_BUILD}
tar -xzf src.tar.gz

# Install uv and a 3.12 toolchain for a reproducible frozen binary
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi
export PATH="$HOME/.local/bin:$PATH"
uv python install 3.12
uv venv --python 3.12 .venv
. .venv/bin/activate
uv pip install -r requirements.txt pyinstaller
pyinstaller --clean --noconfirm cn_lottery_backend.spec
test -f dist/cn-lottery-backend
mkdir -p {REMOTE_OPT}/data {REMOTE_OPT}/scrape
cp -f dist/cn-lottery-backend {REMOTE_OPT}/cn-lottery-backend
chmod +x {REMOTE_OPT}/cn-lottery-backend
# wipe ALL build sources so the server keeps no project code
cd /
rm -rf {REMOTE_BUILD}
rm -f /tmp/cn_lottery_remote_build.sh
echo BUILD_OK
"""
        sftp_put_text(client, "/tmp/cn_lottery_remote_build.sh", remote_script)
        code, out, err = run(client, "bash /tmp/cn_lottery_remote_build.sh", timeout=1800)
        if code != 0 or "BUILD_OK" not in out:
            print("Remote build failed", file=sys.stderr)
            return 1

        env_text = f"""CNLOTTERY_HOST=0.0.0.0
CNLOTTERY_PORT=8787
CNLOTTERY_ADMIN_USERNAME=admin
CNLOTTERY_ADMIN_PASSWORD={args.admin_password}
CNLOTTERY_SCRAPE_ENABLED=true
CNLOTTERY_SCRAPE_INTERVAL_SECONDS=1
CNLOTTERY_FULL_CRAWL_INTERVAL_HOURS=0
CNLOTTERY_SCRAPE_ROOT=/opt/cn-lottery/scrape
CNLOTTERY_DATABASE_URL=sqlite:///./data/cn_lottery.db
CNLOTTERY_SESSION_SECRET={secrets.token_urlsafe(32)}
"""
        sftp_put_text(client, f"{REMOTE_OPT}/.env", env_text)

        unit = (BACKEND / "deploy" / "cn-lottery-backend.service").read_text(encoding="utf-8")
        sftp_put_text(client, "/etc/systemd/system/cn-lottery-backend.service", unit)

        code, _, _ = run(
            client,
            "systemctl daemon-reload && "
            "systemctl enable cn-lottery-backend && "
            "systemctl restart cn-lottery-backend && "
            "sleep 2 && "
            "systemctl is-active cn-lottery-backend && "
            "curl -fsS http://127.0.0.1:8787/api/health && echo && "
            # prove no source tree left
            "echo '--- server tree ---' && "
            "find /opt/cn-lottery -maxdepth 2 -type f | sort && "
            "test ! -d /tmp/cn-lottery-build && echo 'no build dir' && "
            "(! find /opt/cn-lottery -name '*.py' | grep -q .) && echo 'no .py under /opt/cn-lottery'",
            timeout=120,
        )
        if code != 0:
            run(client, "journalctl -u cn-lottery-backend -n 80 --no-pager")
            return 1

        print()
        print("Deploy OK")
        print(f"  Public API:  http://{args.host}:8787/api/health")
        print(f"  Admin:       http://{args.host}:8787/admin/")
        print(f"  Admin user:  admin")
        print(f"  Install dir: {REMOTE_OPT} (binary + .env + data only)")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
