"""
vision/download_real_deck.py
----------------------------
Descarga los assets vectoriales (SVG) originales de bet365, 
los convierte a PNG y los renombra al formato del bot (RankSuit.png).
"""

import os
import requests
from svglib.svglib import svg2rlg
from reportlab.graphics import renderPM

# La URL base que sacamos de la pestaña Network
BASE_URL = "https://update-bap.p365play.com/poker/web/26.1.1.47_3/resources/images/cards-classic-assets/"
# Apunta directo a tu carpeta de templates/cards
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates", "cards")

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

# Mapeo de la logica de nombres de bet365 a la de nuestro bot
suits = ['c', 'd', 'h', 's']
ranks_map = {
    '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7', '8': '8', '9': '9',
    't': 'T', '10': 'T',  # Probamos 't' y '10' por si el servidor usa uno u otro
    'j': 'J', 'q': 'Q', 'k': 'K', 'a': 'A'
}

def download_and_convert():
    print(f"=== Iniciando descarga desde el servidor de bet365 ===")
    
    for suit in suits:
        for rank_b365, rank_bot in ranks_map.items():
            bot_filename = f"{rank_bot}{suit}.png"
            png_path = os.path.join(OUTPUT_DIR, bot_filename)
            
            # Si el '10' ya se descargo usando 't', saltamos
            if os.path.exists(png_path) and rank_bot == 'T':
                continue
                
            url = f"{BASE_URL}{suit}{rank_b365}.svg"
            svg_path = os.path.join(OUTPUT_DIR, "temp.svg")
            
            response = requests.get(url)
            
            # Si encuentra la carta, la descarga y procesa
            if response.status_code == 200:
                with open(svg_path, 'wb') as f:
                    f.write(response.content)
                
                # Convertir de SVG a PNG
                drawing = svg2rlg(svg_path)
                renderPM.drawToFile(drawing, png_path, fmt="PNG")
                
                print(f"✅ Guardado: {bot_filename} (desde {suit}{rank_b365}.svg)")

    # Limpiar el archivo temporal
    if os.path.exists(os.path.join(OUTPUT_DIR, "temp.svg")):
        os.remove(os.path.join(OUTPUT_DIR, "temp.svg"))
        
    print("\n¡Mazo real descargado y convertido con éxito! Ya podes correr tu bot.")

if __name__ == "__main__":
    download_and_convert()