#!/bin/sh
set -eu
cp /run/secrets/irpf_htpasswd /etc/nginx/irpf_htpasswd
chmod 644 /etc/nginx/irpf_htpasswd
