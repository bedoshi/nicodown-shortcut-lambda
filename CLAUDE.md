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
→ yt-dlp と ffmpeg で MP4 作成 → S3(約1日で削除)→ 10分有効の署名付き URL を返す。

- `app.py`: Lambda 本体
- `Dockerfile`: コンテナイメージ
- `template.yaml`: SAM テンプレート

## 状態
- 確認済み: リンク抽出、403/400 の応答(依存ライブラリを差し替えた模擬テスト)、fxtwitter API の応答形式。
- 未検証: sam build、AWS への配置、実際の動画取得、ショートカットの動作、AWS の IP がニコニコに拒否されないか。

## 次の手順
1. 大阪リージョン(ap-northeast-3)の CloudShell で、`.env.example` を `.env` にコピーし、`TOKEN` に `openssl rand -hex 32` の値を入れて `./deploy.sh`。
   `.env` は git に入れない(`.gitignore` 済み)。トークンをそれ以外のファイルに書かない。
2. ショートカット: URL の内容を取得(POST、ヘッダ x-token、JSON の url に入力)
   → 辞書の値 download → 値があれば取得して写真アルバムに保存、なければ応答を表示。
3. 短い動画で試す。

## 想定される問題
- 15分を超える動画は対象外。ショートカット側の時間切れもあり得る。
- 正しいトークンで 403 なら、関数の `lambda:InvokeFunction` 権限を確認する。
- CloudShell の容量不足で sam build が失敗する可能性がある。
