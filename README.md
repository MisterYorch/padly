<img src="docs/banner.png" alt="Padly" width="100%">

# Padly

Padly convierte tu teléfono en el trackpad y el teclado de tu PC con Windows. Se conectan por Wi-Fi y en el teléfono no se instala nada: el trackpad se abre en el navegador al escanear un código QR.

## Descargar

[Padly.exe](https://github.com/MisterYorch/padly/releases/latest/download/Padly.exe) (Windows 10 y 11). Es un solo archivo, no necesita instalación. Las versiones anteriores están en [Releases](https://github.com/MisterYorch/padly/releases).

El teléfono, Android o iPhone, tiene que estar en el mismo Wi-Fi que el PC.

## Cómo se usa

1. Abre `Padly.exe`.
2. Pulsa "Permitir desde el Wi-Fi". Si Windows pregunta por el Firewall, elige "Permitir acceso".
3. Escanea el QR con la cámara del teléfono.

Para apagarlo, cierra la ventana. Para tenerlo a mano, haz clic derecho sobre el archivo y elige "Anclar a la barra de tareas".

La primera vez, Windows puede mostrar "Windows protegió su PC", porque Padly no tiene una firma digital de pago. Para abrirlo, pulsa "Más información" y luego "Ejecutar de todas formas".

| Con el código | Con un teléfono conectado |
|---|---|
| <img src="docs/desktop-qr.png" width="300" alt="Ventana de Padly con el código QR"> | <img src="docs/desktop-connected.png" width="300" alt="Ventana de Padly con un teléfono conectado"> |

### En el teléfono

Después de escanear el QR puedes guardar Padly en la pantalla de inicio para abrirlo como una app, a pantalla completa:

- Android (Chrome): menú ⋮ → "Agregar a la pantalla principal".
- iPhone (Safari): Compartir → "Agregar a inicio".

Si el PC cambia de dirección IP o cambias el enlace, escanea el QR otra vez.

| La primera vez | Con las teclas |
|---|---|
| <img src="docs/phone.png" width="260" alt="El trackpad en el teléfono con los gestos dibujados"> | <img src="docs/phone-keys.png" width="260" alt="El trackpad con el panel de teclas abierto"> |

Los gestos dibujados desaparecen al usar el pad. Para verlos otra vez: Ajustes → "Mostrar los gestos en el pad".

## Gestos

| Gesto | Acción |
|---|---|
| Mover 1 dedo | Mover el cursor |
| Tocar | Clic |
| Tocar con 2 dedos | Clic derecho |
| Tocar con 3 dedos | Clic central |
| Deslizar 2 dedos | Desplazar |
| Pellizcar | Zoom (Ctrl + rueda) |
| Mantener pulsado y mover | Arrastrar |
| Deslizar 3 dedos a los lados | Cambiar de app (Alt+Tab) |
| Deslizar 3 dedos arriba / abajo | Vista de tareas / escritorio |

La barra inferior tiene los botones izquierdo y derecho, el teclado del teléfono y un panel con teclas especiales, atajos y controles de multimedia.

## Problemas frecuentes

El teléfono no abre la página:
- Revisa que el teléfono esté en el mismo Wi-Fi que el PC y no en datos móviles.
- Si Windows tiene tu Wi-Fi como red pública, cámbiala a privada en Configuración → Red e Internet → Wi-Fi → tu red → Tipo de perfil de red.
- Si cerraste el aviso del Firewall sin permitir, busca "Permitir una aplicación a través del Firewall de Windows" y activa Padly.

El antivirus marca el archivo: pasa a veces con programas empaquetados con PyInstaller. El código está en este repositorio y puedes [compilarlo tú mismo](#compilar).

La ventana no se abre: Padly muestra su ventana con Microsoft Edge, que viene con Windows, o con Google Chrome.

## Seguridad

- Al abrirse, Padly solo escucha en el propio PC. El teléfono puede conectarse únicamente después de pulsar "Permitir desde el Wi-Fi", y hay que pulsarlo en cada inicio.
- Cada conexión necesita el enlace secreto del QR. "Cambiar el enlace" invalida todos los anteriores.
- La ventana muestra los teléfonos conectados y permite pausar el control o desconectarlos.
- Mientras está abierto al Wi-Fi, cualquiera en tu red que tenga el QR puede controlar el PC.
- No envía nada a internet. Ver [PRIVACY.md](PRIVACY.md).

## Limitaciones

- El Bloc de notas de Windows 11 puede perder letras si se escribe muy rápido. Para textos largos, activa la barra de texto en Ajustes, que pega el texto de una vez por el portapapeles.
- Sin HTTPS, el navegador no puede evitar que se apague la pantalla del teléfono.

## Desarrollo

Requiere Windows y Python 3.

```
git clone https://github.com/MisterYorch/padly.git
cd padly
py -m pip install -r requirements.txt
py app\server.py --app
```

### Compilar

```
py -m pip install -r requirements.txt pyinstaller
py tools\build_exe.py
```

El programa sale en `dist\Padly.exe`. Otros scripts de `tools\`:

- `build_msix.py RUTA\makeappx.exe`: paquete de Microsoft Store en `dist\Padly.msix`.
- `build_icons.py`: íconos a partir de `app\icon.svg`.
- `screens.py`: las imágenes de este README y las capturas de la Store.

Las reglas de diseño están en [app/DESIGN.md](app/DESIGN.md).

### Opciones de línea de comandos

`py app\server.py` sin opciones escucha solo en `127.0.0.1`.

| Opción | Efecto |
|---|---|
| `--app` | Abre la ventana de escritorio (lo que hace el `.exe` con doble clic) |
| `--lan` | Escucha en toda la red local (pide confirmación) |
| `--yes` | Omite la confirmación de `--lan` |
| `--new-token` | Genera un enlace nuevo y termina |
| `--relative` | Movimiento relativo puro, para juegos |
| `--port N` | Puerto (por defecto 8765) |

Desde el código, el token está en `app\token.txt`. Con el `.exe`, el token, el registro y el perfil de la ventana están en `%LOCALAPPDATA%\Padly\`.

### Pruebas

Se ejecutan dentro de `app\`.

- `tests/unit_test.py`: lógica del servidor, sin enviar entrada real.
- `tests/admin_test.py PUERTO CLAVE`: protocolo de la ventana de escritorio contra un servidor local (`RT_TEST_ADMIN_KEY=CLAVE py server.py --port PUERTO`).
- `tests/ui_check.py kbbug` y `ui_check.py shots DIR`: fallo del teclado de Android y capturas de todos los estados.
- `tests/cdp_phone.py debugkb`: Chrome headless emulando un teléfono, con la conexión simulada.
- `tests/cdp_phone.py live URL`: mueve el cursor y escribe desde un teléfono emulado; úsalo con `tests/receiver.py` abierto.
- `tests/kb_test.py --i-understand --attempts 1`: toma el teclado unos segundos y solo escribe en su propia ventana.

## Licencia

[MIT](LICENSE). Jorge Stalin Ortega. La tipografía National Park se usa bajo la [SIL Open Font License 1.1](licenses/NationalPark-OFL.txt).
