#!/bin/bash

# Always work from the project root, wherever the script is called from.
cd "$(dirname "$0")" || exit 1

WEB_URL="http://chargers-web-local.s3-website.localhost:4566/index.html"

usage() {
    cat <<USAGE
Usage: ./manage.sh <command>

  env up                      start MiniStack and StackDeck
  env down                    stop them (MiniStack loses all its data)
  env restart                 down, then up
  deploy                      deploy everything from serverless.yml and fill the tables
  upload                      upload web/ to the S3 bucket
  url                         print the API route and the page address
  invoke <function> [args]    run a Lambda, e.g. ./manage.sh invoke syncChargers
USAGE
}

env_up() {
    # --wait returns only when MiniStack is healthy, so a deploy right after it works.
    docker compose up -d --wait
}

show_url() {
    local route
    route=$(bin/npm run --silent url | tr -d '\r' | grep -m1 '/chargers$')

    if [[ -z "$route" ]]; then
        echo "API not found. Run: ./manage.sh deploy" >&2
        return 1
    fi

    # "GET http://<id>...:4566/chargers" -> the base address that the page expects in ?api=
    local api="${route#* }"
    echo "API:  $api"
    echo "Page: $WEB_URL?api=${api%/chargers}"
}

case "$1" in
    env)
        case "$2" in
            up) env_up ;;
            down) docker compose down ;;
            restart) docker compose down && env_up ;;
            *) echo "Invalid argument for env: '$2'" >&2; usage >&2; exit 1 ;;
        esac
        ;;
    # The sync fills both tables, so the map has data right after the first deploy.
    deploy) bin/npm run deploy && bin/npm run invoke -- syncChargers ;;
    upload) bin/npm run upload ;;
    url) show_url ;;
    invoke)
        if [[ -z "$2" ]]; then
            echo "Missing function name" >&2; usage >&2; exit 1
        fi
        bin/npm run invoke -- "${@:2}"
        ;;
    ""|help|-h|--help) usage ;;
    *) echo "Unknown command: '$1'" >&2; usage >&2; exit 1 ;;
esac
