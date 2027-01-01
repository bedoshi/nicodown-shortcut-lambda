# nicodown-shortcut-lambda

iPhone のショートカットから、ツイート本文にあるニコニコ動画を写真アプリに保存するための AWS Lambda です。自分の動画、または権利者の許可がある動画を、自分だけで使う前提です。

## このリポジトリの内容

| ファイル | 内容 |
| --- | --- |
| `app.py` | Lambda 本体。`x-token` で認証し、ツイート本文(fxtwitter API)からニコニコのリンクを抽出して、yt-dlp と ffmpeg で MP4 を作り、S3 に置いて署名付き URL(10分有効)を返す |
| `Dockerfile` | コンテナイメージ(Python 3.13、yt-dlp、ffmpeg) |
| `template.yaml` | SAM テンプレート(S3 バケット、Lambda 関数、関数 URL)。S3 のオブジェクトは1日で削除 |
| `deploy.sh` | `.env` の `TOKEN` を読み込んで `sam build` と `sam deploy` を実行する(CloudShell 用) |
| `.env.example` | `.env` のひな形。`.env` は git に入れない |
| `CLAUDE.md` | 引き継ぎメモ(経緯、構成、状態、次の手順) |

## 構成

ショートカット → Lambda 関数 URL → fxtwitter API → yt-dlp / ffmpeg → S3 → 署名付き URL

## 状態

リンク抽出と 403/400 の応答、fxtwitter API の応答形式は確認済みです。`sam build`、AWS への配置、実際の動画取得、ショートカットの動作は未検証です。

手順と想定される問題は `CLAUDE.md` を参照してください。
