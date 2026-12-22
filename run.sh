#!/bin/sh
# Installs the app into .venv and starts it. Uses vendor/wheels instead of the internet when it is there.
set -e
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python3}

"$PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo "Python 3.10 or newer is needed."; exit 1; }

if [ ! -f .venv/ready ] || [ requirements.txt -nt .venv/ready ]; then
  pip_wheel=$(ls vendor/wheels/pip-*.whl 2>/dev/null | tail -n 1)
  if [ -n "$pip_wheel" ]; then
    "$PYTHON" -m venv --without-pip .venv
    .venv/bin/python "$pip_wheel/pip" install --quiet --no-index --find-links vendor/wheels -r requirements.txt
  else
    "$PYTHON" -m venv .venv
    .venv/bin/python -m pip install --quiet -r requirements.txt
  fi
  touch .venv/ready
fi

[ "$1" = "install" ] && exit 0

export DATA_DIR="${DATA_DIR:-$PWD/data}"
export ALLOWED_HOSTS="${ALLOWED_HOSTS:-localhost,127.0.0.1}"
mkdir -p "$DATA_DIR"
.venv/bin/python manage.py migrate --noinput
echo "Open http://localhost:${PORT:-8000}"
exec .venv/bin/gunicorn hotel.wsgi --bind "${HOST:-127.0.0.1}:${PORT:-8000}" --workers 2 --threads 4
