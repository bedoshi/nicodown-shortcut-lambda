# 引き継ぎメモ(2027-01-01 時点)

## 目的
iPhone に新しいアプリを入れず、ショートカットから、ツイート本文にあるニコニコ動画を写真アプリに保存する。
自分の動画、または権利者の許可がある動画を、自分だけで使う前提。

## 経緯
- YouTube も検討したが、今はニコニコのみ対応する(ユーザーの指示)。
- 自宅 PC をサーバーにする案ではなく、AWS Lambda を使う(ユーザーの指示)。
- 調べた範囲では、ニコニコの動画を返す公開 API は見つからなかった。cobalt はニコニコ非対応。

## 構成
ショートカット → Lambda 関数 URL(x-token で認証)→ api.fxtwitter.com/2/status/{id} で本文取得
→ yt-dlp と ffmpeg で MP4 作成 → S3 → 10分有効の署名付き URL を返す。
S3 のファイルは、呼び出しのたびに作成から1時間以上たったものを削除する(`KEEP_SECONDS`)。取りこぼしはライフサイクル(1日)で削除。
ライフサイクルは日単位が最小なので、1時間にはできない。

- `app.py`: Lambda 本体
- `Dockerfile`: コンテナイメージ
- `template.yaml`: SAM テンプレート
- `deploy.sh`、`.env.example`: CloudShell でのデプロイ用(`.env` の `TOKEN` を使う)
- `.github/workflows/deploy.yml`: GitHub Actions でのデプロイ(手動実行、OIDC で AWS に認証)
- `docs/`: デプロイ用 IAM ロールの信頼ポリシーと許可ポリシー(アカウント ID は `<ACCOUNT_ID>`)

## 状態
- 確認済み: リンク抽出、403/400 の応答(依存ライブラリを差し替えた模擬テスト)、fxtwitter API の応答形式。
- GitHub Actions: OIDC での AWS 認証は成功した。`sam deploy` は、コンパニオンスタック(`<スタック名>-<ID>-CompanionStack`)の `DescribeStacks` が `AccessDenied` で止まった。`docs/iam-deploy-policy.json` で許可済みだが、再実行の結果は未確認。
- 未検証: AWS への配置の完了、実際の動画取得、ショートカットの動作、AWS の IP がニコニコに拒否されないか。

## 次の手順
1. 大阪リージョン(ap-northeast-3)の CloudShell で、`.env.example` を `.env` にコピーし、`TOKEN` に `openssl rand -hex 32` の値を入れて `./deploy.sh`。
   `.env` は git に入れない(`.gitignore` 済み)。トークンをそれ以外のファイルに書かない。
2. ショートカット: URL の内容を取得(POST、ヘッダ x-token、JSON の url に入力)
   → 辞書の値 download → 値があれば取得して写真アルバムに保存、なければ応答を表示。
3. 短い動画で試す。

GitHub Actions でデプロイする場合(CloudShell の代わり):
- リージョンは大阪(`deploy.yml` の `AWS_REGION` = `ap-northeast-3`)。
- リポジトリの Repository secrets に `AWS_ROLE_ARN`(デプロイ用ロールの ARN)と `TOKEN` を登録する。
- ロールの信頼ポリシーと許可ポリシーは `docs/` を参照。`sub` の値は、`repo:<オーナー名>@<オーナーID>/<リポジトリ名>@<リポジトリID>:ref:refs/heads/main` の形式(名前に ID が付く)。`repo:bedoshi/...` では一致しない。
- Actions の「Deploy」を手動実行する。スタック名は `nicodown-shortcut-lambda`。

## 想定される問題
- 15分を超える動画は対象外。ショートカット側の時間切れもあり得る。
- 正しいトークンで 403 なら、関数の `lambda:InvokeFunction` 権限を確認する。
- デプロイ用ロールに権限が足りないと `AccessDenied` になる。メッセージに不足しているアクション名が出る。
- CloudShell の容量不足で sam build が失敗する可能性がある。
