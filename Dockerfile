FROM public.ecr.aws/lambda/python:3.13

# ffmpeg は imageio-ffmpeg に同梱のバイナリを使う
RUN pip install --no-cache-dir "yt-dlp[default]" imageio-ffmpeg \
 && ln -s "$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" /usr/local/bin/ffmpeg \
 && ffmpeg -version

COPY app.py ${LAMBDA_TASK_ROOT}/

CMD ["app.handler"]
