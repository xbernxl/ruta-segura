#!/usr/bin/env bash
set -euo pipefail

SERVER="${1:-xbernxxl@192.168.80.44}"
REMOTE_DIR="${2:-ruta-segura}"

echo "Enviando Ruta Segura (tar + ssh) hacia ${SERVER}:~/${REMOTE_DIR} ..."
tar \
  --exclude='node_modules' \
  --exclude='dist' \
  --exclude='.venv' \
  --exclude='__pycache__' \
  --exclude='.env' \
  -czf - -C /home/lino/Proyectos/ruta-segura . \
  | ssh "${SERVER}" "mkdir -p ~/${REMOTE_DIR} && tar -xzf - -C ~/${REMOTE_DIR}"

echo "Copia completada con éxito."
echo "Ahora entra por SSH y levanta los contenedores:"
echo "  ssh ${SERVER}"
echo "  cd ~/${REMOTE_DIR}"
echo "  docker compose -f docker-compose.prod.yml up -d --build"
