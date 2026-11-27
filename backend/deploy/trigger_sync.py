import os
import sys

import paramiko

password = os.environ["DEPLOY_SSH_PASSWORD"]
host = sys.argv[1] if len(sys.argv) > 1 else "8.217.132.149"
c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(host, username="root", password=password, timeout=30)
cmd = (
    "curl -fsS -u 'admin:CnL0ttery#2026Safe' -X POST "
    "http://127.0.0.1:8787/admin/scrape/run/latest -L -o /tmp/sync.out -w '%{http_code}\\n'; "
    "sleep 2; "
    "curl -fsS http://127.0.0.1:8787/api/health; echo; "
    "python3 - <<'PY'\n"
    "import json,urllib.request\n"
    "d=json.load(urllib.request.urlopen('http://127.0.0.1:8787/api/draws/latest'))\n"
    "print('items', len(d.get('items',[])))\n"
    "for code in ('FCSSQ','CJDLT','FC3D'):\n"
    "  i=next((x for x in d['items'] if x['code']==code), None)\n"
    "  print(code, i and i.get('series'), i and i.get('winTime'))\n"
    "PY"
)
_, o, e = c.exec_command(cmd, timeout=180)
print(o.read().decode())
print(e.read().decode(), file=sys.stderr)
c.close()
