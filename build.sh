#!/usr/bin/env bash
# Build script used by Render (or any similar PaaS) before the web service starts.
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
