#!/bin/bash
# Amazon Linux 2023. Encerramento de reserva se o cliente perder conexão.
set -eu
shutdown -h +12
install -d -m 755 /srv/lab
cat > /srv/lab/index.html <<'HTML'
<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<title>Laboratório EC2</title>
<style>body{font:1.3rem system-ui;margin:10%;color:#153952}b{color:#007451}</style>
<b>HTTP · ONLINE</b><h1>Servidor Linux na AWS</h1>
<p>Amazon EC2 · Amazon Linux 2023 · cloud-init · systemd</p>
<code>LAB_ID</code></html>
HTML
# Uma unidade temporária do systemd executada sem privilégios.
systemd-run --unit=lab-web --uid=nobody /usr/bin/python3 -m http.server 8080 --directory /srv/lab
for tentativa in {1..15}; do
  if curl -fsS http://127.0.0.1:8080/ | grep -q 'LAB_ID'; then
    echo 'HTTP local validado' > /dev/console
    exit 0
  fi
  sleep 1
done
exit 1
