# Deploy backend (no source on server)

Builds a **single Linux binary** with PyInstaller on the target host, installs it under `/opt/cn-lottery`, then **deletes the build tree**. The server keeps only:

```
/opt/cn-lottery/cn-lottery-backend   # binary
/opt/cn-lottery/.env                 # config
/opt/cn-lottery/data/                # sqlite
/opt/cn-lottery/scrape/              # sync cache
```

## Deploy (from this Ubuntu machine)

```bash
cd "/home/comet/Documents/Projects (1)/CN_lottery/backend"
python3 -m pip install --user paramiko
export DEPLOY_SSH_PASSWORD='<ssh-password>'
python3 deploy/package_and_deploy.py --host <SERVER_IP> --user root
```

Server keeps **binary only** under `/opt/cn-lottery` (not `/var/www`).

## Firewall

Open **TCP 8787** in the cloud security group (Aliyun / AWS / etc.). OS `ufw` alone is not enough if the cloud SG blocks the port.

## URLs

- API: `http://<ip>:8787/api/health`
- Admin: `http://<ip>:8787/admin/` (Basic auth from `.env`)

## Flutter

我的 → 接口地址 → `http://<ip>:8787` (and turn on 使用接口数据).
