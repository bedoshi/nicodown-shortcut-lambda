# nicodown-shortcut-lambda

iPhone のショートカットから、ツイート本文にあるニコニコ動画を写真アプリに保存するための AWS Lambda です。自分の動画、または権利者の許可がある動画を、自分だけで使う前提です。

## このリポジトリの内容

| ファイル | 内容 |
| --- | --- |
| `app.py` | Lambda 本体。`x-token` で認証し、ツイート本文(fxtwitter API)からニコニコのリンクを抽出して、yt-dlp と ffmpeg で MP4 を作り、S3 に置いて署名付き URL(10分有効)を返す。呼び出しのたびに、S3 の作成から1時間以上たったファイルを削除する |
| `Dockerfile` | コンテナイメージ(Python 3.13、yt-dlp、ffmpeg) |
| `template.yaml` | SAM テンプレート(S3 バケット、Lambda 関数、関数 URL)。S3 のオブジェクトは、取りこぼし対策として1日で削除 |
| `deploy.sh` | `.env` の `TOKEN` を読み込んで `sam build` と `sam deploy` を実行する(CloudShell 用) |
| `.env.example` | `.env` のひな形。`.env` は git に入れない |
| `.github/workflows/deploy.yml` | GitHub Actions でのデプロイ。手動実行のみ。OIDC で AWS に認証する |
| `docs/iam-trust-policy.json` | デプロイ用 IAM ロールの信頼ポリシー |
| `docs/iam-deploy-policy.json` | デプロイ用 IAM ロールの許可ポリシー |
| `CLAUDE.md` | 引き継ぎメモ(経緯、構成、状態、次の手順) |

## 構成

ショートカット → Lambda 関数 URL → fxtwitter API → yt-dlp / ffmpeg → S3 → 署名付き URL

## デプロイ

リージョンは大阪(`ap-northeast-3`)です。方法は2つあります。

- **CloudShell:** `.env.example` を `.env` にコピーして `TOKEN` を設定し、`./deploy.sh` を実行する。
- **GitHub Actions:** リポジトリの Secrets に `AWS_ROLE_ARN` と `TOKEN` を登録し、Actions の「Deploy」を手動実行する。

GitHub Actions 用の IAM ロールは、`docs/` の2つのポリシーで作ります。`<ACCOUNT_ID>` は自分の AWS アカウント ID に置き換えます。信頼ポリシーの `sub` には、オーナーとリポジトリの ID が付きます(`repo:<オーナー>@<ID>/<リポジトリ>@<ID>:ref:refs/heads/main`)。

## 状態

次の点は確認済みです。
- GitHub Actions での大阪リージョンへのデプロイ
- PowerShell から関数 URL を呼び出し、ツイート URL から MP4 を作って署名付き URL を返すところまで
- リンク抽出と 403/400 の応答、fxtwitter API の応答形式

未検証なのは、MP4 が写真アプリで再生できるか、ショートカットの動作、S3 の古いファイルの削除です。手順と想定される問題は `CLAUDE.md` を参照してください。
