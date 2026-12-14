# Remote Trackpad

Controla el mouse y el teclado de este PC (Windows) desde el navegador de un teléfono o tablet. No hay que instalar ninguna app.

## Instalación (desde GitHub)

Requiere Windows y Python 3.

```
git clone https://github.com/MisterYorch/remote-trackpad.git
cd remote-trackpad
py -m pip install -r requirements.txt
py app\server.py --app
```

El `Remote Trackpad.exe` no está en el repositorio: es solo un lanzador sin consola. Para generarlo, usa el comando de compilación que hay al principio de `app\launcher\Launcher.cs`.

## Uso

### App de escritorio (recomendado)

1. Doble clic en **`Remote Trackpad.exe`** (en esta carpeta). Se abre su ventana.
2. Pulsa **Permitir desde el Wi-Fi** y escanea el QR con la cámara del teléfono.
3. Cerrar la ventana apaga todo. Si lo abres otra vez mientras está abierto, solo trae la ventana al frente.

Para tenerlo a mano, clic derecho sobre `Remote Trackpad.exe`:
- **Barra de tareas:** "Mostrar más opciones" → "Anclar a la barra de tareas".
- **Escritorio:** "Mostrar más opciones" → "Enviar a" → "Escritorio (crear acceso directo)".

Deja el `.exe` dentro de esta carpeta: usa los archivos de `app\`. Si mueves la carpeta entera, vuelve a anclarlo.

En la ventana ves quién está conectado y puedes **pausar**, **desconectar** un teléfono o **cambiar el enlace**. Al abrirla empieza siempre en "Solo este PC". Registro: `%LOCALAPPDATA%\RemoteTrackpad\app.log` (sin el token).

### Consola

`app\start.bat` abre el servidor en el Wi-Fi desde la consola (pide confirmación) y muestra el QR en `http://127.0.0.1:8765/qr`.

`py app\server.py` (sin opciones) escucha solo en `127.0.0.1`, para probar en el propio PC.

| Opción | Efecto |
|---|---|
| `--app` | Abre la ventana de escritorio (empieza en "Solo este PC") |
| `--lan` | Escucha en toda la red local (pide confirmación) |
| `--yes` | Omite la confirmación de `--lan` |
| `--new-token` | Genera un token nuevo y termina; los enlaces anteriores dejan de funcionar |
| `--relative` | Envía movimiento relativo puro, para juegos (Windows aplica su aceleración) |
| `--port N` | Cambia el puerto (por defecto 8765) |

Si el teléfono no carga la página: `app\firewall-setup.bat` como administrador, una vez.

## Gestos

- 1 dedo: mover el cursor (con aceleración ajustable).
- Toque: clic. Toque con 2 dedos: clic derecho. Toque con 3 dedos: clic medio.
- 2 dedos: scroll con inercia. Pellizco: zoom (Ctrl + rueda).
- Mantener pulsado: arrastrar. También puedes mantener **Izq** y mover con otro dedo.
- Deslizar 3 dedos: izquierda/derecha cambia de app (Alt+Tab), arriba abre la vista de tareas, abajo muestra el escritorio.
- Botón de teclado: abre o cierra el teclado del teléfono (también se cierra con el botón Atrás).
- Botón ⌘: teclas, atajos y multimedia, en pestañas. Atrás lo cierra.
- Barra de texto (actívala en Ajustes): para dictado y textos largos. Los textos de más de 24 caracteres se pegan vía portapapeles; esto reemplaza lo que tengas en el portapapeles del PC.

## Seguridad

- Por defecto solo escucha en `127.0.0.1`. Abrirlo a la red requiere pulsar **Permitir desde el Wi-Fi** en la app, o `--lan` con confirmación.
- La ventana de escritorio, `/app`, `/admin` y `/qr` solo responden a este PC (dirección y cabecera Host de loopback; `/admin` además pide una clave que cambia en cada arranque).
- Toda conexión necesita el token de `token.txt`, que se compara en tiempo constante.
- El token no se escribe cuando la salida va a un archivo de log.
- Si el token se filtra: `py server.py --new-token`.
- Al desconectarse el teléfono, el servidor suelta los botones del mouse. La página también los suelta si la app pasa a segundo plano.

## Limitaciones conocidas

- El Notepad de Windows 11 maneja mal la entrada sintética rápida y puede perder caracteres. Para textos largos usa la barra de texto (pega vía portapapeles). Otras apps (Tk, controles Win32) reciben todo correctamente.
- La escritura va a unos 60 caracteres por segundo a propósito, por compatibilidad.
- Sin HTTPS, el navegador no puede mantener la pantalla del teléfono encendida (Wake Lock).

## Pruebas

Todo dentro de `app\`. El lanzador se recompila con el comando que hay al principio de `app\launcher\Launcher.cs` (usa el compilador de C# que trae Windows).

`tests/kb_test.py` toma el teclado unos segundos. Solo escribe en su propia ventana, comprueba el foco antes de cada pulsación y aborta si no lo tiene. Hace un número fijo de intentos y nunca usa taskkill.

```
py tests\kb_test.py --i-understand --attempts 1
```

- `tests/unit_test.py`: lógica del servidor, sin enviar ninguna entrada real.
- `tests/admin_test.py PUERTO CLAVE`: protocolo de la ventana de escritorio contra un servidor local (`RT_TEST_ADMIN_KEY=CLAVE py server.py --port PUERTO`). No envía entrada.
- `tests/ui_check.py kbbug`: reproduce el fallo de Android "Atrás cierra el teclado y se vuelve a abrir". `ui_check.py shots DIR`: capturas de todos los estados.
- `tests/cdp_phone.py debugkb`: Chrome headless emulando un teléfono táctil, con la conexión simulada. No toca el PC.
- `tests/cdp_phone.py live URL`: demo real desde un "teléfono" emulado. Mueve el cursor y escribe; úsalo con `tests/receiver.py` abierto.
