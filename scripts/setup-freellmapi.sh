#!/usr/bin/env bash
# Runs FreeLLMAPI (https://github.com/tashfeenahmed/freellmapi, MIT) on this machine only.
# See docs/FREELLMAPI.md. Never pass guest or personal data through it.
#
# Usage: scripts/setup-freellmapi.sh [up|stop|status|env-only]
# Needs Docker; on Linux, Docker Engine 28 or later.
#   up        (default) fetch the pinned release, write .env, build and start on 127.0.0.1:3001
#   stop      stop the container (data and keys stay in the Docker volume)
#   status    show the container and ping the local API
#   env-only  only write the .env file (used by the tests)
#
# - Uses the official repository at a pinned tag, built from source: no `curl | bash`, no `:latest` image.
# - Binds to 127.0.0.1 only. The year-video ("Wrapped") upload is turned off.
# - Provider API keys are added in the dashboard, never in this repository.
set -euo pipefail
cd "$(dirname "$0")/.."

FREELLMAPI_REPO="https://github.com/tashfeenahmed/freellmapi.git"
FREELLMAPI_TAG="v0.16.70"
FREELLMAPI_COMMIT="2599abcc77b7188c3f2d9b050e54441d1c9a275b"  # what v0.16.70 points to; checked after fetch
DIR="${FREELLMAPI_DIR:-.freellmapi}"
CMD="${1:-up}"

write_env() {
  local env="$DIR/.env" old_umask
  old_umask="$(umask)"
  umask 077
  mkdir -p "$DIR"
  chmod 700 "$DIR"
  if [[ ! -f "$env" ]] || ! grep -qE '^ENCRYPTION_KEY=[0-9a-f]{64}$' "$env"; then
    local key
    key="$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')"
    if [[ -f "$env" ]]; then
      sed -i.bak '/^ENCRYPTION_KEY=/d' "$env" && rm -f "$env.bak"
    fi
    echo "ENCRYPTION_KEY=$key" >> "$env"
  fi
  # Enforce the agency's safe defaults on every run.
  local tmp="$env.tmp"
  grep -vE '^(HOST_BIND|WRAPPED_ENABLED|PORT)=' "$env" > "$tmp" || true
  {
    echo "PORT=3001"
    echo "HOST_BIND=127.0.0.1"
    echo "WRAPPED_ENABLED=false"
  } >> "$tmp"
  mv "$tmp" "$env"
  chmod 600 "$env"
  umask "$old_umask"
}

fetch_source() {
  if [[ -d "$DIR/src/.git" ]]; then
    git -C "$DIR/src" fetch -q --depth 1 origin "refs/tags/$FREELLMAPI_TAG:refs/tags/$FREELLMAPI_TAG"
    git -C "$DIR/src" -c advice.detachedHead=false checkout -q "$FREELLMAPI_TAG"
  else
    git -c advice.detachedHead=false clone -q --depth 1 --branch "$FREELLMAPI_TAG" "$FREELLMAPI_REPO" "$DIR/src"
  fi
  local head
  head="$(git -C "$DIR/src" rev-parse HEAD)"
  if [[ "$head" != "$FREELLMAPI_COMMIT" ]]; then
    echo "Tag $FREELLMAPI_TAG points to $head, expected $FREELLMAPI_COMMIT. Stopping: the tag may have been moved upstream." >&2
    exit 1
  fi
  install -m 600 "$DIR/.env" "$DIR/src/.env"
}

compose() {
  docker compose --project-directory "$DIR/src" -f "$DIR/src/docker-compose.yml" "$@"
}

case "$CMD" in
  env-only)
    write_env
    echo "Wrote $DIR/.env"
    ;;
  up)
    command -v docker >/dev/null || { echo "Docker is required: https://docs.docker.com/get-docker/" >&2; exit 1; }
    engine="$(docker version --format '{{.Server.Version}}' 2>/dev/null || true)"
    [[ "$engine" =~ ^[0-9]+\. ]] || { echo "Docker is installed but its engine is not running. Start Docker and try again." >&2; exit 1; }
    if [[ "$(uname -s)" == "Linux" && "${engine%%.*}" -lt 28 ]]; then
      echo "Docker Engine $engine: before 28.0, Linux lets other hosts on your network reach ports bound to 127.0.0.1. Upgrade Docker first." >&2
      exit 1
    fi
    write_env
    fetch_source
    # --build: run the pinned source, not whatever ghcr.io :latest is today.
    HOST_BIND=127.0.0.1 PORT=3001 compose up -d --build freellmapi
    echo "FreeLLMAPI $FREELLMAPI_TAG is starting on http://127.0.0.1:3001"
    echo "Open the dashboard NOW and create your account (until then any program on this machine could claim it)."
    echo "Then add provider keys there and copy the freellmapi- key."
    echo "Reminder: no guest names, phones, IDs or booking details through free tiers."
    ;;
  stop)
    compose stop
    ;;
  status)
    compose ps
    curl -fsS http://127.0.0.1:3001/api/ping && echo
    ;;
  *)
    echo "Usage: $0 [up|stop|status|env-only]" >&2
    exit 2
    ;;
esac
