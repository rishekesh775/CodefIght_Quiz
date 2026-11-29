#!/usr/bin/env bash
# Runs on every deploy (Render calls this as the build command).
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate
python manage.py seed

#!/usr/bin/env bash
# Exit on error
set -o errexit

# Install python packages
pip install -r requirements.txt

# Convert static files
python manage.py collectstatic --no-input

# Run database migrations
python manage.py migrate