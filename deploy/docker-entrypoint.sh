#!/usr/bin/env sh
# 可选入口：先建索引再起服务，适合无持久卷的场景
set -eu

CONFIG="${ENVFORGE_CONFIG:-configs/default.yaml}"
MODE="${ENVFORGE_MODE:-serve}"

if [ "${ENVFORGE_BUILD_INDEX:-1}" = "1" ]; then
  echo "[entrypoint] building index from ${CONFIG}"
  python -m envforge --config "${CONFIG}" build-index --out "${ENVFORGE_INDEX_DIR:-artifacts/index}"
fi

case "${MODE}" in
  serve)
    exec python -m envforge --config "${CONFIG}" serve --host 0.0.0.0 --port "${ENVFORGE_PORT:-8080}"
    ;;
  doctor)
    exec python -m envforge --config "${CONFIG}" doctor
    ;;
  bench)
    exec python -m envforge --config "${CONFIG}" bench --out /tmp/bench.json
    ;;
  *)
    exec "$@"
    ;;
esac
