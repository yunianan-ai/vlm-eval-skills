#!/bin/sh
set -eu
for py in python3 python; do
    if "$py" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
        exec "$py" "$(dirname "$0")/install.py" "$@"
    fi
done
echo "Please install Python 3.9+" >&2
exit 1
