#!/bin/sh
# Doble click en Mac (Finder abre los .command en Terminal).
# Delega en start.sh, que hace todo el trabajo.
exec sh "$(dirname "$0")/start.sh"
