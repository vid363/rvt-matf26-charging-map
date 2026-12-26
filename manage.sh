#!/bin/bash

if [[ "$1" == "env" ]]; then
    if [[ "$2" == "up" ]]; then
        docker compose up -d;
        exit 0;
    elif [[ "$2" == "down" ]]; then
        docker compose down;
        exit 0;
    elif [[ "$1" == "deploy" ]]; then
        bin/npm run deploy;
        exit 0;
    else
        echo "Invalid argument for env" >&2;
    fi
        exit 1;
fi

# if [[ "$1" == "app" ]]; then
#     if [[ "$2" == "dep" ]]; then
#         bin/npm install;
#         exit 0;
#     elif [[ "$2" == "run" ]]; then
#         bin/npm run deploy;
#         exit 0;
#     else
#         echo "Uknown argument for app" >&2;
#         exit 1;
#     fi
# fi

echo "Uknown command" >&2;
exit 0;
