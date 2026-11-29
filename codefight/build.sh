#!/usr/bin/env bash
# Runs on every deploy (Render calls this as the build command).
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate
python manage.py seed
