#!/usr/bin/env bash
# Tries everything on a simulated Debian computer, inside Docker: setup, start, backup, disaster and restore.
# Takes a few minutes, downloads about 1 GB, and leaves nothing behind.
set -euo pipefail
cd "$(dirname "$0")"
name=home-server-test
cleanup() { docker rm --force --volumes "$name" >/dev/null 2>&1 || true; }
trap cleanup EXIT
cleanup
run() { docker exec --interactive --user tester --workdir /home/tester/home "$name" bash -euo pipefail -s; }

echo "Preparing a computer"
docker build --quiet --tag "$name" - >/dev/null <<'IMAGE'
FROM debian:trixie
RUN apt-get update -qq && apt-get install -y -qq dnsutils openssh-server sudo systemd-sysv >/dev/null 2>&1 \
  && useradd --create-home --shell /bin/bash tester && echo 'tester ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/tester \
  && install -d -o tester /home/tester/.ssh /home/tester/home && echo 'ssh-ed25519 test' > /home/tester/.ssh/authorized_keys
CMD ["/sbin/init"]
IMAGE
docker run --detach --name "$name" --privileged --cgroupns=private --volume /var/lib/docker --tmpfs /run "$name" >/dev/null
sleep 3
tar --exclude .env --exclude .git -cf - . 2>/dev/null | docker exec --interactive --user tester "$name" tar -C /home/tester/home -xf - 2>/dev/null

echo "Setting it up"
run <<'STEP'
sudo ./setup.sh >/dev/null
sudo ./setup.sh >/dev/null # Must be safe to repeat.
sudo sed -i 's/^COMPOSE_PROFILES=.*/COMPOSE_PROFILES=dns,passwords,files,code/' .env
sudo ./start.sh >/tmp/start 2>&1 || { tail -20 /tmp/start; exit 1; }
sudo sshd -T | grep -q '^passwordauthentication no'
STEP

echo "Using its services"
cat > "${TMPDIR:-/tmp}/$name.sh" <<'TOOLS'
setting() { sudo grep "^$1=" .env | cut -d= -f2; }
ip="$(setting SERVER_IP)" login="owner:$(setting ADMIN_PASSWORD)"
get() { curl -sf --retry 20 --retry-delay 1 --retry-all-errors --cacert /tmp/home.crt --resolve "$1.home.arpa:443:$ip" "https://$1.home.arpa$2" "${@:3}"; }
curl -sf --retry 20 --retry-all-errors "http://$ip/home-server.crt" -o /tmp/home.crt
TOOLS
docker exec --interactive "$name" sh -c 'cat > /tools.sh' < "${TMPDIR:-/tmp}/$name.sh"
rm -f "${TMPDIR:-/tmp}/$name.sh"
run <<'STEP'
. /tools.sh
[ "$(dig +short photos.home.arpa "@$ip")" = "$ip" ]
curl -sf "http://$ip" | grep -q passwords.home.arpa
get passwords /alive >/dev/null
get files / >/dev/null
[ "$(curl -s -o /dev/null -w '%{http_code}' --cacert /tmp/home.crt --resolve "movies.home.arpa:443:$ip" https://movies.home.arpa)" = 502 ]
get code /api/v1/user/repos -u "$login" -H 'content-type: application/json' -d '{"name":"demo"}' >/dev/null
echo holiday > /srv/storage/files/note.txt
STEP

echo "Backing up, losing everything, and restoring"
run <<'STEP'
if sudo ./backup.sh >/dev/null 2>&1; then echo "A missing backup disk went unnoticed"; exit 1; fi
sudo mkdir -p /mnt/backup
sudo ./backup.sh --init >/dev/null
sudo ./backup.sh >/dev/null 2>&1
sudo ./health.sh
password="$(sudo grep ^ADMIN_PASSWORD= .env)"
sudo docker compose --profile '*' down 2>/dev/null
sudo rm -rf /srv/apps/* /srv/storage/files/* /srv/storage/.apps-copy
sudo sed -i 's/^ADMIN_PASSWORD=.*/ADMIN_PASSWORD=lost/' .env
echo yes | sudo ./restore.sh >/dev/null 2>&1
sudo ./start.sh >/dev/null 2>&1
. /tools.sh
[ "$(sudo grep ^ADMIN_PASSWORD= .env)" = "$password" ]
[ "$(cat /srv/storage/files/note.txt)" = holiday ]
get code /api/v1/repos/owner/demo -u "$login" >/dev/null

sudo docker compose stop vaultwarden 2>/dev/null
sudo ./health.sh | grep -q "vaultwarden isn't running"
STEP
echo "Everything works"
