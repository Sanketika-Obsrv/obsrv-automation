#!/bin/sh
# Registers the connectors in CONNECTOR_PACKAGES ("<file_name>=<url> ...") through command-api,
# which downloads each package itself, so no cloud storage is needed.
set -e
for pkg in $CONNECTOR_PACKAGES; do
  name="${pkg%%=*}"
  url="${pkg#*=}"
  echo "registering $name"
  curl -sf -X POST http://command-api:8000/connector/v1/register \
    -H 'Content-Type: application/json' \
    -d "{\"download_url\": \"$url\", \"file_name\": \"$name\"}"
  echo
done
