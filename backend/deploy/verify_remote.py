import os
import sys

import paramiko

host = sys.argv[1] if len(sys.argv) > 1 else "8.217.132.149"
password = os.environ.get("DEPLOY_SSH_PASSWORD", "")
if not password:
    raise SystemExit("DEPLOY_SSH_PASSWORD required")

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(host, username="root", password=password, timeout=30)


def run(cmd: str) -> int:
    print("$", cmd)
    _, o, e = c.exec_command(cmd, timeout=180)
    out = o.read().decode("utf-8", errors="replace")
    err = e.read().decode("utf-8", errors="replace")
    if out:
        print(out.rstrip())
    if err:
        print(err.rstrip(), file=sys.stderr)
    return o.channel.recv_exit_status()


run("systemctl restart cn-lottery-backend")
run("sleep 4")
run("systemctl is-active cn-lottery-backend")
run("curl -fsS http://127.0.0.1:8787/api/health; echo")
run("find /opt/cn-lottery -maxdepth 3 -type f | sort")
run("find /opt/cn-lottery -name '*.py' | head")
run("if command -v ufw >/dev/null; then ufw allow 8787/tcp; ufw status; fi")
run("ss -lntp | grep 8787 || true")
c.close()
