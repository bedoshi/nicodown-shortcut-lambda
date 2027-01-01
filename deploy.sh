#!/bin/sh
# .env の TOKEN を読み込んで sam build / sam deploy を実行する。CloudShell で使う。
set -eu
cd "$(dirname "$0")"

if [ ! -f .env ]; then
  echo ".env がありません。.env.example をコピーして TOKEN を設定してください。" >&2
  exit 1
fi

set -a
. ./.env
set +a

if [ "${#TOKEN}" -lt 32 ]; then
  echo "TOKEN は32文字以上にしてください(openssl rand -hex 32)。" >&2
  exit 1
fi

sam build

if [ -f samconfig.toml ]; then
  sam deploy --parameter-overrides "Token=$TOKEN"
else
  sam deploy --guided --resolve-image-repos --parameter-overrides "Token=$TOKEN"
fi
