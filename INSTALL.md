# Cómo usar Post-Tracker

App para llevar registro de cuándo podés volver a postear en cada lugar.
Corre en tu propia computadora. No sube nada a internet.

## Lo único que necesitás: Python 3

Casi todas las Mac y Linux ya lo traen. Para verificar, abrí una terminal y
escribí:

```
python3 --version
```

- Si aparece algo como `Python 3.11.4` → listo, ya lo tenés.
- Si dice "command not found" → instalalo:
  - **Mac:** https://www.python.org/downloads/macos/ (descargá e instalá).
  - **Linux:** `sudo apt install python3` (Ubuntu/Debian) o
    `sudo dnf install python3` (Fedora).

## Arrancar la app

### Mac

Doble click en **`Post-Tracker.command`**.

- Se abre una ventana de terminal (es el "motor" de la app, dejala abierta).
- El navegador abre solo en la app.
- La **primera vez**, si Mac dice que no se puede abrir por seguridad:
  click derecho sobre `Post-Tracker.command` → **Abrir** → **Abrir**. Solo hay
  que hacerlo una vez.

### Linux

Desde una terminal, parate en la carpeta y corré:

```
./start.sh
```

(o `python3 server.py`). El navegador abre solo.

## Para cerrar la app

Cerrá la ventana de terminal (o apretá **Ctrl-C** dentro de ella). Eso apaga el
server. Tus datos quedan guardados.

## Notas

- Si hacés doble click dos veces, **no** abre dos copias: detecta que ya está
  corriendo y solo abre otra pestaña.
- Si el navegador no abrió solo, entrá a **http://localhost:8765**.
- Tus datos se guardan en `data.json`, en la misma carpeta de la app.
