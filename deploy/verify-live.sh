#!/bin/bash
# Compare the HTTPS responses with a single, stable snapshot of the staged release.
set -euo pipefail
current=/var/lib/anthony-site/current
release="$(readlink -e "$current")"
host=www.anthonyschurle.com
verify_asset() {
    local url_path="$1" file="$2"
    if ! curl --fail --silent --show-error --max-time 25 --connect-timeout 8 \
        -H 'Cache-Control: no-cache' "https://$host/$url_path" | cmp - "$release/$file"; then
        echo "Could not verify /$url_path against $release/$file" >&2
        return 1
    fi
    echo "Verified /$url_path"
}
verify_asset "" index.html
for asset in styles/style.css assets/anthony-schurle.jpg assets/mark.svg assets/CV.pdf \
    assets/fonts/DMSans_400Regular.ttf assets/fonts/DMSans_700Bold.ttf assets/fonts/Lora_400Regular.ttf; do
    verify_asset "$asset" "$asset"
done
[[ "$(readlink -e "$current")" == "$release" ]] || { echo 'Release changed during verification. Recheck.' >&2; exit 1; }
echo "Nginx content verified against $release"
