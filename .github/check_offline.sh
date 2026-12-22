#!/bin/sh
# Installs, tests and runs the app on a machine whose network is cut off.
set -e
if curl --silent --max-time 5 https://pypi.org > /dev/null; then echo "The internet is still reachable."; exit 1; fi

./run.sh install
.venv/bin/python manage.py test

./run.sh > app.log 2>&1 &
for _ in $(seq 60); do curl --silent --output /dev/null http://localhost:8000/setup && break; sleep 0.5; done
.venv/bin/python .github/check_app.py app.log || { cat app.log; exit 1; }
