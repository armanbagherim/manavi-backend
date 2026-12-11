ARG BASE_IMAGE=docker.arvancloud.ir/tiangolo/uwsgi-nginx:python3.10
FROM ${BASE_IMAGE}

ENV NGINX_MAX_UPLOAD 300m
ENV LISTEN_PORT 8000
ENV UWSGI_CHEAPER 4
ENV UWSGI_PROCESSES 32
ENV NGINX_WORKER_PROCESSES 2
ENV UWSGI_INI /app/uwsgi.ini
COPY custom-nginx.conf /etc/nginx/conf.d/custom.conf
WORKDIR /app


COPY requirements.txt /app/
RUN unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY no_proxy NO_PROXY \
    && pip install -i https://mirror-pypi.runflare.com/simple -r requirements.txt

COPY prestart.sh /app/prestart.sh
COPY uwsgi.ini /app/uwsgi.ini

COPY . /app
