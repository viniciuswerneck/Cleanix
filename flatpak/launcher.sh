#!/bin/sh
set -eu
export PYTHONPATH=/app/share${PYTHONPATH:+:$PYTHONPATH}
exec python3 -m cleanix.main "$@"
