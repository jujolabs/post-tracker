#!/bin/sh
# Post-Tracker launcher (Mac + Linux).
# El server corre en esta ventana: cerrala o apretá Ctrl-C para apagarlo.

# Pararse en la carpeta de este script (asi encuentra server.py)
cd "$(dirname "$0")" || exit 1

if ! command -v python3 >/dev/null 2>&1; then
  echo ""
  echo "  Python 3 no está instalado."
  echo ""
  echo "  Mac:   instalalo desde https://www.python.org/downloads/macos/"
  echo "  Linux: usá tu gestor de paquetes, por ej:"
  echo "           sudo apt install python3      (Debian/Ubuntu)"
  echo "           sudo dnf install python3      (Fedora)"
  echo ""
  echo "  Instalá Python y volvé a abrir Post-Tracker."
  echo ""
  printf "  (Apretá Enter para cerrar) "
  read _dummy
  exit 1
fi

echo "Post-Tracker corriendo. Para apagarlo: cerrá esta ventana o Ctrl-C."
exec python3 server.py
