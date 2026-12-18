#!/bin/bash
# Install the deployment service. The live web root and timer are left alone.
set -euo pipefail
cd -- "$(dirname -- "$0")"
[[ $EUID == 0 ]] || { echo 'Run with sudo.' >&2; exit 1; }
for program in git python3 systemctl systemd-analyze useradd getent nginx curl cmp; do
    command -v "$program" >/dev/null || { echo "Missing $program" >&2; exit 1; }
done
[[ -d /run/systemd/system ]] || { echo "A systemd host is required." >&2; exit 1; }
/usr/bin/python3 -c 'import sys; sys.exit(sys.version_info < (3,9))' || { echo "Python 3.9+ is required." >&2; exit 1; }
# Check the existing server before staging anything. Never edit its active configuration.
nginx -t
if ! getent passwd anthony-site >/dev/null; then
    useradd --system --user-group --no-create-home --home-dir /var/lib/anthony-site --shell /usr/sbin/nologin anthony-site
elif [[ "$(getent passwd anthony-site | cut -d: -f6-7)" != "/var/lib/anthony-site:/usr/sbin/nologin" ]]; then
    echo "The account name anthony-site is already in use." >&2
    exit 1
fi
install -d -m 0755 /usr/local/lib/anthony-site
install -m 0644 sync.py /usr/local/lib/anthony-site/sync.py
install -m 0644 anthony-site.service anthony-site.timer /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/anthony-site.service /etc/systemd/system/anthony-site.timer
systemctl daemon-reload
systemctl start anthony-site.service
echo "Site staged in /var/lib/anthony-site/current. Check it before changing the existing document root."
echo "After the Nginx switch, run bash deploy/verify-live.sh from the checkout before enabling the timer."
