#!/bin/bash
# Generate self-signed CA and server certificate for development
# Certificate pinning: client trusts ONLY this CA

set -e
mkdir -p certs

echo "Generating CA private key..."
openssl genrsa -out certs/ca.key 4096

echo "Generating CA certificate..."
openssl req -new -x509 -days 365 -key certs/ca.key \
  -out certs/ca.crt \
  -subj "/C=GB/ST=England/O=SecureChat/CN=SecureChat-CA"

echo "Generating server private key..."
openssl genrsa -out certs/server.key 2048

echo "Generating server CSR..."
openssl req -new -key certs/server.key \
  -out certs/server.csr \
  -subj "/C=GB/ST=England/O=SecureChat/CN=localhost"

echo "Signing server certificate with CA..."
openssl x509 -req -days 365 \
  -in certs/server.csr \
  -CA certs/ca.crt -CAkey certs/ca.key -CAcreateserial \
  -out certs/server.crt

echo "Done! Certificates generated in ./certs/"
echo "  ca.crt    — distribute to clients (certificate pinning)"
echo "  server.crt + server.key — used by auth-service and relay-server"
