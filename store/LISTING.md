# Ficha de Padly en Microsoft Store

Textos para copiar en Partner Center → Padly → Start submission. Idioma de la ficha: español.

## Pricing and availability

- Markets: todos.
- Pricing: Free.
- Visibility: Public audience.

## Properties

- Category: Utilities & tools. Subcategory: none.
- Privacy policy URL: https://github.com/MisterYorch/padly/blob/main/PRIVACY.md
- Website: https://github.com/MisterYorch/padly
- Support contact info: https://github.com/MisterYorch/padly/issues
- Personal information: Yes (transmite lo que se escribe, solo por la red local).

## Age ratings

Tipo "All Other App Types" y "No" en todo: no hay violencia, contenido sexual, compras ni chat entre usuarios. Resultado: 3+.

## Packages

Sube `dist\Padly.msix`. Device family: Windows 10/11 Desktop.

## Store listing (Español)

Product name: Padly

Description:

```
Padly convierte tu teléfono en el trackpad y el teclado de tu PC con Windows.

Abre Padly en el PC, pulsa "Permitir desde el Wi-Fi" y escanea el código QR con la cámara del teléfono. El trackpad se abre en el navegador del teléfono: no hay que instalar ninguna app en él. Funciona con Android y iPhone.

Qué puedes hacer:
- Mover el cursor con un dedo y hacer clic con un toque.
- Clic derecho y scroll con dos dedos, zoom con un pellizco.
- Arrastrar ventanas y archivos.
- Cambiar de ventana con tres dedos.
- Escribir con el teclado del teléfono, usar atajos y controlar la música o los videos.

Útil para manejar el PC desde el sofá cuando lo tienes conectado a la TV, para presentaciones o cuando el mouse no está a mano.

Privacidad: Padly solo funciona dentro de tu red Wi-Fi. No envía nada a internet, no tiene cuentas ni publicidad. Cada conexión necesita un enlace secreto, y desde la ventana del PC ves quién está conectado, puedes pausar el control o desconectar un teléfono.

El teléfono y el PC tienen que estar en la misma red Wi-Fi.
```

What's new in this version:

```
Primera versión en Microsoft Store.
```

Product features (una por línea):

```
Usa el teléfono como trackpad del PC, sin instalar nada en el teléfono
Conexión con un código QR
Gestos de 1, 2 y 3 dedos: clic, scroll, zoom, arrastrar y cambio de ventana
Teclado del teléfono, atajos y controles de multimedia
Funciona solo en tu red Wi-Fi, sin enviar datos a internet
Pausa el control o desconecta teléfonos desde el PC
```

Screenshots (Desktop), en este orden:

1. `store\screenshot-1.png`: "Tu teléfono mueve el PC"
2. `store\screenshot-2.png`: "Seis gestos y ya lo manejas"
3. `store\screenshot-3.png`: "Ves quién está conectado"
4. `store\screenshot-4.png`: "También en horizontal"

Store logos: opcional. Si lo pide, usa `app\icon-512.png` (cuadrado 1:1).

Search terms (máximo 7):

```
trackpad
mouse remoto
control remoto PC
teclado remoto
touchpad
ratón inalámbrico
presentaciones
```

Copyright and trademark info: `© 2026 Jorge Stalin Ortega`

## Submission options → Notes for certification

Justificación de runFullTrust (máximo 500 caracteres):

```
Padly is a Win32 desktop app that lets the user control this PC's mouse and keyboard from their own phone over local Wi-Fi. runFullTrust is needed to inject input with the Windows SendInput API and to run a small local web server (TCP 8765) the phone's browser connects to; an AppContainer cannot do this. The server stays on localhost until the user enables Wi-Fi access on each launch, and every connection needs the secret token in the QR code. No data is sent to the internet.
```
