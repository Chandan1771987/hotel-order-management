#!/bin/sh
# Saves every Python package the app needs on Linux, so run.sh can install without internet.
set -e
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python3}
mkdir -p vendor/wheels
for machine in ${MACHINES:-x86_64 aarch64}; do
  for version in ${VERSIONS:-3.10 3.11 3.12 3.13 3.14}; do
    "$PYTHON" -m pip download --quiet --only-binary=:all: --dest vendor/wheels --python-version "$version" \
      --platform "manylinux2014_$machine" --platform "manylinux_2_27_$machine" --platform "manylinux_2_28_$machine" \
      -r requirements.txt pip typing_extensions
  done
done
echo "Saved $(ls vendor/wheels | wc -l | tr -d ' ') packages in vendor/wheels."
