# Deploy to Ubuntu with Nginx

This guide uses the existing Nginx virtual host for [www.anthonyschurle.com](https://www.anthonyschurle.com/). It assumes Ubuntu with systemd, Python 3.9 or newer, and outbound HTTPS access to GitHub.

The VPS checks the public `main` branch about every two minutes. It needs no GitHub access token, incoming webhook, or server key in GitHub. A dedicated system account copies only the files listed in `sync.py`, validates the release, then switches the `current` symlink. If a check fails, the old release stays active. Only the locally installed deployment program runs on the server.

## 1. Stage the first release

Merge the reviewed branch into `main` when ready to publish. The original homepage lacks the new assets, so staging it will fail validation. Check for another deployment job that might overwrite your changes.

On the VPS, install missing prerequisites and clone the reviewed main branch.

```sh
sudo apt-get update
sudo apt-get install git python3 ca-certificates curl
git clone --depth=1 --branch main https://github.com/anthony-schurle/anthonyschurle.com.git ~/anthony-site-setup
cd ~/anthony-site-setup
python3 -B deploy/sync.py --check .
python3 -B -m unittest discover -s tests -v
```

Review the installer, service, timer and sync script. The installer checks the current Nginx configuration, creates a system account, verifies the systemd units and stages one release. It leaves the existing Nginx configuration in place. The timer starts disabled on a fresh installation.

```sh
sudo bash deploy/install.sh
sudo systemctl status anthony-site.service --no-pager
readlink -f /var/lib/anthony-site/current
cmp index.html /var/lib/anthony-site/current/index.html
cmp assets/CV.pdf /var/lib/anthony-site/current/assets/CV.pdf
sudo -u www-data test -r /var/lib/anthony-site/current/index.html
```

A successful oneshot service may show as inactive after exiting. Check for a successful exit status. Substitute the worker account if Nginx uses a different user. Resolve any failed checks before switching the site.

## 2. Point the existing HTTPS site at the staged files

Locate the active server block. On Ubuntu, the enabled file is often a link to a file under `/etc/nginx/sites-available/`.

```sh
sudo nginx -T 2>&1 | grep -E '^# configuration file|server_name|^[[:space:]]*root[[:space:]]'
```

Back up that file outside the enabled configuration directories. Record the old document root. In the HTTPS block serving `www.anthonyschurle.com`, replace the current static root and make sure the index includes `index.html`. A typical static setup uses these directives.

```nginx
root /var/lib/anthony-site/current;
index index.html;

location / {
    try_files $uri $uri/ =404;
}
```

Adapt the existing `location /` block if one exists. Keep the domain, TLS settings, redirects, and certificate renewal routes. Check for any more specific locations overriding the root for assets or styles. If the site currently proxies an application, review those routes before switching. Expose only `current`, keeping the cache and other releases outside the web root.

Test before reloading. The following command reloads only if Nginx accepts the configuration.

```sh
sudo nginx -t && sudo systemctl reload nginx
```

If the first switch fails, restore the backed-up virtual host, repeat the configuration test, and reload. Keep the timer disabled until the public site passes verification.

## 3. Verify the domain and enable automatic updates

From the checkout, run the following command. It compares the homepage, stylesheet, portrait, diagram icon, web fonts, and CV byte for byte with the staged release before starting the timer.

```sh
bash deploy/verify-live.sh && sudo systemctl enable --now anthony-site.timer
systemctl list-timers anthony-site.timer
```

If a CDN or proxy transforms files, review its cache and transformation settings before enabling updates. Check the page and open the CV on the domain. Later merges into `main` need no Nginx reload.

## Maintenance and rollback

Inspect the last run or trigger a manual check.

```sh
sudo journalctl -u anthony-site.service -n 40 --no-pager
sudo systemctl start anthony-site.service
```

After at least two successful releases, restore the previous revision and pause automatic updates.

```sh
sudo -u anthony-site /usr/bin/python3 -I /usr/local/lib/anthony-site/sync.py --rollback
bash deploy/verify-live.sh
```

Once a corrected revision is on `main`, resume automatic updates.

```sh
sudo -u anthony-site /usr/bin/python3 -I /usr/local/lib/anthony-site/sync.py --resume
bash deploy/verify-live.sh
```

Stop polling with `sudo systemctl disable --now anthony-site.timer`. The current site remains available. The service keeps the active revision, its predecessor and up to three older releases. To change the deployed file list or the installed service, review and reinstall the updated deployment files on the host. Limit who can push to `main` because changes there control the public site.

For reference, see [Ubuntu’s Nginx guide](https://ubuntu.com/server/docs/how-to/web-services/install-nginx/), [Nginx configuration tests](https://nginx.org/en/docs/switches.html) and [the Nginx root directive](https://nginx.org/en/docs/http/ngx_http_core_module.html#root).
