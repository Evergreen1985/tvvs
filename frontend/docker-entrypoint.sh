#!/bin/sh
set -e

SSL_DIR=/etc/nginx/ssl

# Generate a self-signed cert if no real cert is mounted
if [ ! -f "$SSL_DIR/cert.pem" ] || [ ! -f "$SSL_DIR/key.pem" ]; then
    echo "[tvvs] No SSL certificate found at $SSL_DIR — generating self-signed cert..."
    mkdir -p "$SSL_DIR"
    openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
        -keyout "$SSL_DIR/key.pem" \
        -out "$SSL_DIR/cert.pem" \
        -subj "/C=US/ST=State/L=City/O=TVVS/CN=localhost" \
        2>/dev/null
    echo "[tvvs] Self-signed cert created. Replace with a real cert for production:"
    echo "       Mount your cert/key to $SSL_DIR/cert.pem and $SSL_DIR/key.pem"
fi

exec nginx -g "daemon off;"
