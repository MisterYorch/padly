# Padly: design contract

Shared by the phone page (`index.html`) and the desktop window (`desktop.html`).

**Idea.** The PC has two pointers everybody knows: the arrow and the hand that appears over a link. The logo is that hand, whole, and its palm is a phone: what points on the screen is what you hold. The same hand tells the state of the window.

- **Audience:** one person controlling their own Windows PC from the couch, phone in one hand, often in the dark, looking at the TV and not at the phone.
- **Phone:** the pad is the product and takes all spare space. Keys and settings are sheets. The drawn gesture lesson leaves after three touches and comes back from Ajustes.
- **Desktop:** connect a phone and always see who controls the PC, with pause and disconnect one click away, all inside 460x820 without scrolling.

## Colours

| Name | Value | Use |
|---|---|---|
| Ink | `#191638` | text, outline of the hand, pad |
| White | `#ffffff` | the hand, the fingers in the lesson |
| Pink | `#f4568f` | the phone's screen, the touch, pause |
| Sky | `#bfe3ff` | the PC window; pressed state on the phone |
| Deep sky | `#93caf2` | secondary buttons |
| Plum | `#5e1b45` | the phone page around the pad (never bright at night) |

## Rules

- Type: National Park 400 and 700 (SIL OFL 1.1, subset, embedded, `licenses/NationalPark-OFL.txt`).
- Radii: 26/22 screens, 14/16 buttons, 12 keys. The capsule is only for fingers.
- An outline only on the hand, never on panels. No shadows, no glow, no gradients.
- States: open hand with the QR (waiting), hand with phone (connected), closed fist with bars (paused), folded finger (no server).
- Icon: one `icon.svg`; under 28 px it switches by itself to a simpler drawing with a heavier outline.
- QR: black on white, at least 4 modules of white on every side, at least 200 px.
- Phone in landscape: keys beside the pad, Izquierdo and Derecho always visible, one per thumb.
- Text contrast AA. Touch targets 44 px. Nothing animates under a moving finger. `prefers-reduced-motion` respected.
