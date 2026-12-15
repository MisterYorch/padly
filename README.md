<p align="center"><img src="docs/banner.png" alt="Padly: usa tu teléfono como trackpad y teclado de tu PC" width="100%"></p>

# Padly

Usa tu teléfono como **trackpad y teclado** de tu PC con Windows, por Wi-Fi. En el teléfono no hay que instalar nada: funciona en el navegador.

## ⬇️ Descargar

### [**Descargar Padly.exe**](https://github.com/MisterYorch/padly/releases/latest/download/Padly.exe)

Es **un solo archivo**: no hay que instalar nada ni descomprimir carpetas. Necesitas:

- Windows 10 u 11.
- El teléfono (Android o iPhone) conectado al **mismo Wi-Fi** que el PC.

Todas las versiones están en [Releases](https://github.com/MisterYorch/padly/releases).

## Cómo se usa

| 1. Abre el programa | 2. Escanea el QR |
|---|---|
| <img src="docs/desktop-start.png" width="300" alt="Ventana de Padly al abrirla"> | <img src="docs/desktop-connected.png" width="300" alt="Ventana con el código QR y un teléfono conectado"> |

1. **Abre `Padly.exe`** con doble clic. Se abre su ventana.
   > La primera vez, Windows puede mostrar **"Windows protegió su PC"** porque el programa no tiene firma digital de pago. Pulsa **Más información → Ejecutar de todas formas**.
2. Pulsa **Permitir desde el Wi-Fi**. Si Windows muestra un aviso del **Firewall**, pulsa **Permitir acceso**.
3. **Escanea el código QR** con la cámara del teléfono y abre el enlace. Listo: tu teléfono ya es un trackpad.

Para cerrar el trackpad, cierra la ventana. Si quieres tenerlo a mano, clic derecho sobre el `.exe` → **Anclar a la barra de tareas** (o crea un acceso directo en el escritorio).

### Padly como app en el teléfono

Después de escanear el QR una vez, puedes dejar Padly en tu teléfono como si fuera una app, con su ícono y a pantalla completa:

- **Android (Chrome):** menú ⋮ → **Agregar a la pantalla principal** (o **Instalar app**).
- **iPhone (Safari):** botón Compartir → **Agregar a inicio**.

La próxima vez solo abre Padly en el PC y toca el ícono en el teléfono.

<p align="center"><img src="docs/phone.png" width="260" alt="Pantalla del trackpad en el teléfono"></p>

## Gestos

| Gesto | Acción |
|---|---|
| Mover 1 dedo | Mueve el cursor |
| Tocar | Clic |
| Tocar con 2 dedos | Clic derecho |
| Tocar con 3 dedos | Clic central |
| Deslizar 2 dedos | Desplazar (scroll) |
| Pellizcar | Zoom (Ctrl + rueda) |
| Mantener pulsado y mover | Arrastrar |
| Deslizar 3 dedos ← → | Cambiar de app (Alt+Tab) |
| Deslizar 3 dedos ↑ / ↓ | Vista de tareas / mostrar el escritorio |

Abajo tienes los botones **Izquierdo** y **Derecho**, el botón de **teclado** (usa el teclado del teléfono) y el botón **⌘** con teclas especiales, atajos (copiar, pegar, deshacer…) y controles de multimedia.

## Problemas frecuentes

**El teléfono no abre la página.**
- Comprueba que el teléfono esté en el mismo Wi-Fi que el PC, no en datos móviles.
- Si tu Wi-Fi está marcado como red **pública** en Windows, cámbialo a **privada**: *Configuración → Red e Internet → Wi-Fi → (tu red) → Tipo de perfil de red → Privada*.
- Si cerraste el aviso del Firewall sin permitir, busca *"Permitir una aplicación a través del Firewall de Windows"* y activa **Padly**.

**El antivirus avisa del programa.** Es un falso positivo frecuente en programas hechos con Python y PyInstaller. El código está aquí a la vista. Si prefieres, puedes [compilarlo tú mismo](#para-desarrolladores).

**La ventana no se abre.** Padly usa Microsoft Edge (viene con Windows) o Google Chrome para mostrar su ventana.

## Seguridad

- Al abrirse, solo escucha en el propio PC. Para que el teléfono se conecte tienes que pulsar **Permitir desde el Wi-Fi** cada vez.
- Cada conexión necesita un enlace secreto (el del QR). Con **Cambiar el enlace** invalidas todos los anteriores.
- En la ventana ves quién está conectado y puedes **pausar** el control o **desconectar** un teléfono.
- Mientras esté abierto al Wi-Fi, cualquiera de tu red que tenga el QR puede controlar el PC. Desactívalo cuando termines.
- No envía nada a internet: todo ocurre dentro de tu red local.

## Limitaciones conocidas

- El Bloc de notas de Windows 11 puede perder letras cuando se escribe muy rápido. Para textos largos, activa la barra de texto en Ajustes: pega el texto de una vez (usa el portapapeles del PC).
- Sin HTTPS, el navegador no puede mantener encendida la pantalla del teléfono.

---

## Para desarrolladores

Requiere Windows y Python 3.

```
git clone https://github.com/MisterYorch/padly.git
cd padly
py -m pip install -r requirements.txt
py app\server.py --app
```

### Compilar el .exe

```
py -m pip install -r requirements.txt pyinstaller
py tools\build_exe.py
```

Sale en `dist\Padly.exe`. El paquete de Microsoft Store se arma después con `py tools\build_msix.py RUTA\makeappx.exe` y sale en `dist\Padly.msix`. Los íconos se generan desde `app\icon.svg` con `py tools\build_icons.py`. Las imágenes de este README se generan con `py tools\screens.py`. Ambos usan Chrome en modo headless.

### Opciones de línea de comandos

`py app\server.py` sin opciones escucha solo en `127.0.0.1`, para probar en el propio PC.

| Opción | Efecto |
|---|---|
| `--app` | Abre la ventana de escritorio (empieza en "Solo este PC"). Es lo que hace el `.exe` con doble clic |
| `--lan` | Escucha en toda la red local (pide confirmación) |
| `--yes` | Omite la confirmación de `--lan` |
| `--new-token` | Genera un enlace nuevo y termina; los anteriores dejan de funcionar |
| `--relative` | Envía movimiento relativo puro, para juegos |
| `--port N` | Cambia el puerto (por defecto 8765) |

Al ejecutar desde el código, el token está en `app\token.txt`. Con el `.exe`, el token, el registro y el perfil de la ventana están en `%LOCALAPPDATA%\Padly\`. `app\launcher\Launcher.cs` es un lanzador sin consola para la versión con Python instalado.

### Pruebas

Todas se ejecutan dentro de `app\`.

- `tests/unit_test.py`: lógica del servidor, sin enviar ninguna entrada real.
- `tests/admin_test.py PUERTO CLAVE`: protocolo de la ventana de escritorio contra un servidor local (`RT_TEST_ADMIN_KEY=CLAVE py server.py --port PUERTO`). No envía entrada.
- `tests/ui_check.py kbbug`: reproduce el fallo de Android "Atrás cierra el teclado y se vuelve a abrir". `ui_check.py shots DIR` toma capturas de todos los estados.
- `tests/cdp_phone.py debugkb`: Chrome headless emulando un teléfono táctil, con la conexión simulada. No toca el PC.
- `tests/cdp_phone.py live URL`: demo real desde un "teléfono" emulado. Mueve el cursor y escribe; úsalo con `tests/receiver.py` abierto.
- `tests/kb_test.py --i-understand --attempts 1`: toma el teclado unos segundos. Solo escribe en su propia ventana, comprueba el foco antes de cada pulsación y aborta si no lo tiene.

## Privacidad

Padly no recoge ni envía datos a internet. Detalles en [PRIVACY.md](PRIVACY.md).

## Licencia

[MIT](LICENSE) © Jorge Stalin Ortega
