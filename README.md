# Post-Tracker

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Linux-555)
![Dependencies](https://img.shields.io/badge/dependencies-none-success)
![Frontend](https://img.shields.io/badge/Frontend-vanilla%20JS-F7DF1E?logo=javascript&logoColor=black)

Llevá registro de **cuándo podés volver a postear** en cada lugar (subreddit,
comunidad, foro, etc.) que tenga un cooldown. Post-Tracker te muestra, por cada
link, si ya está **listo** o **cuánto falta**, y marcás el posteo con un click.

Corre 100% en tu máquina. No publica nada en ninguna plataforma — solo trackea
tiempos. Un solo usuario, una sola máquina.

## Pre-requisitos 

Único requisito: **Python 3** (casi todas las Mac/Linux ya lo traen).

Guía paso a paso para usuarios no técnicos: ver **[INSTALL.md](INSTALL.md)**.

## Cómo se usa

**Mac:** doble click en `Post-Tracker.command`.

**Linux:** desde una terminal, `./start.sh` (o `python3 server.py`).

Se abre el navegador en la app. Ahí:

1. **+ Agregar** un item: nombre (opcional), URL y cooldown (número + unidad).
2. Cada item es una card con su estado:
   - 🟢 **Listo para postear**, o **Postear en: 3h 20m** con countdown vivo.
3. Cuando posteás, click en **Posteado** → arranca el timer. Para resetearlo,
   click en **No posteado**.
4. **Editar** o **Eliminar** desde la misma card.

Para cerrar: cerrá la ventana de terminal (o Ctrl-C). Tus datos quedan guardados.

---

## Detalles técnicos

App local: server Python que sirve una web minimalista. Stack deliberadamente
mínimo, sin dependencias.

### Stack y restricciones

- **Backend:** Python 3, **solo stdlib** (`http.server` + `json`). Sin
  frameworks, sin `pip install`.
- **Frontend:** un único `index.html` con JS vanilla. Sin React/Vue, sin build,
  sin npm. Dark mode (paleta Slate/Azul), botones caja con iconos SVG.
- **Persistencia:** un archivo JSON. Sin DB, sin ORM. Escritura atómica
  (`.tmp` + `os.replace`).
- **Sin auth, sin multiusuario, sin locks.** Single-writer (el server). Si el
  puerto ya está ocupado, no levanta una segunda instancia: abre el browser y sale.

### Modelo de datos

Archivo: **`data.json`**, junto a `server.py` (override con env
`POST_TRACKER_DATA`).

```json
{
  "version": 1,
  "items": [
    {
      "id": "string",
      "name": "string",          // opcional; si vacío, el front muestra el host
      "url": "string",
      "cooldown": 259200,        // segundos
      "last_post": 1718600000.0, // epoch UTC; null si nunca se posteó
      "history": [1718600000.0]  // epoch UTC de cada posteo
    }
  ]
}
```

Tiempos en **epoch UTC**; la conversión a hora local es solo display, en el
cliente. El estado (listo / falta) **no se persiste**: es derivado, se recalcula
en cada request desde `last_post + cooldown` vs `now`.

### API REST

JSON en todas las respuestas; errores con status HTTP correcto + `{"error": "..."}`.
`cooldown` siempre en **segundos**.

| Método | Ruta                        | Acción                                       |
|--------|-----------------------------|----------------------------------------------|
| GET    | `/`                         | Sirve `index.html`                           |
| GET    | `/api/items`                | Lista con campos derivados (ready, ready_at) |
| POST   | `/api/items`                | Crear: `{name?, url, cooldown}`              |
| PUT    | `/api/items/{id}`           | Editar parcial (no toca `last_post`)         |
| DELETE | `/api/items/{id}`           | Eliminar                                     |
| POST   | `/api/items/{id}/posted`    | Registrar posteo: `last_post = now`, push history |
| POST   | `/api/items/{id}/unpost`    | Resetear a listo: `last_post = null`, pop history |

El server normaliza URLs sin scheme (les agrega `https://`) para que el link no
se resuelva relativo a localhost.

### Configuración

- Puerto: default `8765`. Override con `--port` o env `PORT`.
- Data: env `POST_TRACKER_DATA`, default `data.json` junto a `server.py`.
- `--no-browser`: no abre el navegador al arrancar.
- `--verbose`: loguea cada request (debug). Por default, silencioso.

### Estructura de archivos

```
post-tracker/
├── server.py            # http.server + API + storage JSON (backend)
├── index.html           # UI completa (HTML + CSS + JS vanilla)
├── start.sh             # launcher Mac + Linux
├── Post-Tracker.command # doble-click en Mac
├── data.json            # datos (se crea solo; acá va de ejemplo)
├── INSTALL.md           # guía para usuario final
├── CLAUDE.md            # notas técnicas detalladas
└── README.md
```

### No-objetivos

Publicar/programar posts en plataformas reales · auth/multiusuario · base de
datos/ORM · frameworks o build step · sync entre máquinas (resolver afuera: git
del JSON, Syncthing) · notificaciones push.

### Convenciones

- Código directo y conciso, sin abstracción especulativa.
- Tiempos siempre UTC internamente; local solo al mostrar.
- Validar input en el server (url no vacío, cooldown > 0).
- Escritura de JSON siempre atómica.
