# Poker RTA (asistente de mesa - modo estudio/play money)

Asistente de poker con vision artificial. Lee la mesa, arma el contexto
de la mano y sugiere una accion consultando tablas de rangos en JSON.

## Estructura

```
poker_rta/
├── core/
│   ├── hand_translator.py   # cartas -> notacion ("AKs", "TT", etc)
│   ├── range_parser.py      # parser de rangos con soporte '+'
│   ├── decision_engine.py   # maquina de estados + router (el cerebro)
│   ├── pot_odds.py          # calculo de equity requerida
│   └── position_calc.py     # dealer button -> posicion relativa
├── vision/
│   ├── screen_capture.py    # captura con mss, throttled a 1-2 FPS
│   ├── template_matcher.py  # cv2.matchTemplate para cartas y dealer button
│   ├── ocr_reader.py        # pytesseract para leer estado de rivales
│   └── calibration_tool.py  # herramienta interactiva de calibracion
├── ranges/
│   ├── rfi.json             # rangos de apertura por posicion
│   ├── vs_raise.json        # rangos de 3bet/call vs un raise previo
│   └── call_allin.json      # rangos de call vs shove
├── config/
│   └── regions.json         # (se genera con calibration_tool) coordenadas de pantalla
└── main.py                  # loop principal
```

## Instalacion

```bash
pip install -r requirements.txt
```

Ademas necesitas tener instalado el binario de **Tesseract-OCR** en el
sistema (no alcanza con el paquete de Python):

- Windows: https://github.com/UB-Mannheim/tesseract/wiki
- Linux: `sudo apt install tesseract-ocr tesseract-ocr-spa`
- Mac: `brew install tesseract tesseract-lang`

## Paso 1: Calibrar tu resolucion/cliente

Este proyecto NO viene con templates de cartas ni coordenadas de pantalla
porque dependen 100% de tu resolucion y tu cliente especifico. Antes de
correr nada:

```bash
python -m vision.calibration_tool
```

Esto abre tu captura de pantalla y te deja dibujar rectangulos con el
mouse sobre:
- `hero_card_1`, `hero_card_2`
- `board_slot_1` ... `board_slot_5`
- `dealer_button`
- `villain_UTG_status`, `villain_MP_status`, `villain_CO_status`,
  `villain_SB_status`, `villain_BB_status`

Se guarda todo en `config/regions.json`.

## Paso 2: Generar templates de cartas

Recorta manualmente (con cualquier editor de imagenes, o el mismo
`calibration_tool` adaptado) cada carta visible en tu cliente y guardala
en `templates/cards/` con el nombre `<Rank><Suit>.png`, ejemplo:

```
templates/cards/Ah.png   # As de corazones
templates/cards/Tc.png   # Diez de treboles
templates/cards/2s.png   # Dos de picas
```

Y el icono del dealer button en `templates/ui/dealer_button.png`.

## Paso 3: Correr el asistente

```bash
python main.py
```

Vas a ver un log continuo por consola tipo:

```
[PREFLOP] - Hero en BTN con [AKs] - Villano en MP AUMENTA -> ACCION RECOMENDADA: [3-Bet a 9bb]
[FLOP] - Villano en MP PASA -> ACCION RECOMENDADA: [Apostar 33% del pozo]
```

## Ajustar los rangos

Los archivos en `ranges/*.json` son 100% editables a mano. Soportan el
operador `+`:

```json
{
  "BTN": ["22+", "A2s+", "K9s+", "76s", "ATo+"]
}
```

`"ATs+"` se expande automaticamente a `ATs, AJs, AQs, AKs`.
`"77+"` se expande a `77, 88, 99, TT, JJ, QQ, KK, AA`.

## Fase 2 (pendiente): Overlay grafico

`main.py` ya publica cada recomendacion tanto por `print()` como en una
`queue.Queue()` (`event_queue`). Una futura UI (Tkinter/PyQt, ventana
transparente superpuesta) puede importar esa cola y consumir los
mensajes sin tocar el resto del codigo.

## Notas honestas sobre las limitaciones actuales

- El mapeo de "posicion del dealer button (x,y)" a "seat index fijo"
  esta como placeholder en `main.py` (`dealer_seat = 0`). Hay que
  definir en `calibration_tool` los 6 centros de asiento fijos y
  comparar distancias al detectar el boton.
- El modulo postflop (`decide_postflop`) es deliberadamente simple
  (no evalua fuerza de mano real en flop/turn/river, solo reacciona a
  fold/check/raise/allin de los rivales). Ampliarlo requiere un
  evaluador de manos (ej `treys` o `deuces`) para comparar contra el
  board.
- El threshold de `matchTemplate` (0.85) y el `--psm 7` de tesseract
  van a necesitar ajuste fino con tus templates reales.
