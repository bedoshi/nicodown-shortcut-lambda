import base64
import hmac
import json
import os
import re
import tempfile
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

import boto3
import yt_dlp
from botocore.config import Config

TWEET_URL = re.compile(
    r"https?://(?:(?:www\.|mobile\.)?(?:twitter|x|fxtwitter|fixupx)\.com)/\w+/status/(\d{2,20})"
)
NICO_URL = re.compile(
    r"https?://(?:(?:www\.|sp\.)?nicovideo\.jp/watch/|nico\.ms/)((?:sm|nm|so)\d+)"
)
TCO_URL = re.compile(r"https://t\.co/[A-Za-z0-9]+")
MAX_SECONDS = 900
LINK_SECONDS = 600
KEEP_SECONDS = 3600


class UserError(Exception):
    pass


def open_url(url):
    request = urllib.request.Request(url, headers={"User-Agent": "video-fetcher/1.0"})
    return urllib.request.urlopen(request, timeout=10)


def find_video_id(shared):
    """共有されたテキスト(ツイートURLまたはニコニコURL)から動画IDを返す。"""
    direct = NICO_URL.search(shared)
    if direct:
        return direct.group(1)

    tweet = TWEET_URL.search(shared)
    if not tweet:
        raise UserError("ツイートかニコニコ動画のURLを送ってください")

    with open_url(f"https://api.fxtwitter.com/2/status/{tweet.group(1)}") as response:
        status = json.load(response).get("status") or {}
    # 引用元やプロフィールは見ず、本文だけを対象にする
    body = json.dumps(
        [status.get("text"), status.get("raw_text")], ensure_ascii=False
    ).replace("\\/", "/")

    found = NICO_URL.search(body)
    if found:
        return found.group(1)

    for short in dict.fromkeys(TCO_URL.findall(body)):
        try:
            with open_url(short) as response:
                final = response.geturl()
        except OSError:
            continue
        host = urlsplit(final).hostname or ""
        found = NICO_URL.match(final)
        if found and host.endswith(("nicovideo.jp", "nico.ms")):
            return found.group(1)

    raise UserError("本文にニコニコ動画のリンクがありません")


def download(video_id, workdir):
    options = {
        # H.264 を優先し、なければ取れる形式にフォールバックして、MP4 にまとめる
        "format": "bv*[vcodec^=avc1]+ba/bv*+ba/b",
        "merge_output_format": "mp4",
        "postprocessors": [{"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"}],
        "outtmpl": os.path.join(workdir, "%(id)s.%(ext)s"),
        "ffmpeg_location": "/usr/local/bin/ffmpeg",
        "match_filter": yt_dlp.utils.match_filter_func(f"duration <= {MAX_SECONDS}"),
        "cachedir": False,
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([f"https://www.nicovideo.jp/watch/{video_id}"])
    files = [name for name in os.listdir(workdir) if name.endswith(".mp4")]
    if not files:
        raise UserError(f"保存できませんでした({MAX_SECONDS // 60}分を超える動画は対象外です)")
    return os.path.join(workdir, files[0])


def s3_client():
    region = os.environ["AWS_REGION"]
    return boto3.client(
        "s3",
        region_name=region,
        endpoint_url=f"https://s3.{region}.amazonaws.com",
        config=Config(signature_version="s3v4"),
    )


def delete_old_files(s3, bucket):
    """作成から KEEP_SECONDS 以上たったファイルを削除する。"""
    limit = datetime.now(timezone.utc) - timedelta(seconds=KEEP_SECONDS)
    old = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket):
        old += [{"Key": o["Key"]} for o in page.get("Contents", []) if o["LastModified"] < limit]
    for start in range(0, len(old), 1000):
        s3.delete_objects(Bucket=bucket, Delete={"Objects": old[start : start + 1000]})


def upload(path, video_id):
    bucket = os.environ["BUCKET"]
    s3 = s3_client()
    try:
        delete_old_files(s3, bucket)
    except Exception as error:  # 掃除の失敗で本処理を止めない
        print(f"cleanup failed: {error!r}")
    key = f"{uuid.uuid4().hex}/{video_id}.mp4"
    s3.upload_file(path, bucket, key, ExtraArgs={"ContentType": "video/mp4"})
    return s3.generate_presigned_url(
        "get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=LINK_SECONDS
    )


def reply(code, body):
    return {
        "statusCode": code,
        "headers": {"content-type": "application/json; charset=utf-8"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def handler(event, context):
    sent = (event.get("headers") or {}).get("x-token", "")
    if not hmac.compare_digest(sent.encode(), os.environ["TOKEN"].encode()):
        return reply(403, {"error": "forbidden"})
    try:
        raw = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw)
        video_id = find_video_id(str(json.loads(raw).get("url", "")))
        with tempfile.TemporaryDirectory() as workdir:
            link = upload(download(video_id, workdir), video_id)
        return reply(200, {"download": link})
    except UserError as error:
        return reply(400, {"error": str(error)})
    except Exception as error:
        print(repr(error))
        return reply(500, {"error": "取得に失敗しました。CloudWatch Logsを確認してください"})
