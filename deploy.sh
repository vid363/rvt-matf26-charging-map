#!/bin/bash

(docker compose down && docker compose up -d) || { echo "Docker compose failed" >&2; exit 1; };
./bin/npm install &&./bin/npm run deploy && ./bin/npm run invoke;
