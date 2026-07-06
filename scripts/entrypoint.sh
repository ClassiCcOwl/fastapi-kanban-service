#!/bin/bash
set -e

# Run prestart script
/app/scripts/prestart.sh

# Execute the main command
exec "$@"