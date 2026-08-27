"""
post_process.py - Traitement automatique du YAML généré par SquarelineToEsphome
Usage : python post_process.py panneau-cinema-lvgl.yaml
"""
import sys
import re

filename = sys.argv[1]
content = open(filename, 'r', encoding='utf-8').read()
content = content.replace('\r\n', '\n')  # normaliser fins de ligne

# ─── 1. Retirer lvgl: et dé-indenter de 2 espaces ───────────────────────────
content = content.replace('lvgl:\n', '', 1)
lines = content.split('\n')
content = '\n'.join(line[2:] if line.startswith('  ') else line for line in lines)

# ─── 2. Accents et textes ────────────────────────────────────────────────────
accents = {
    "TEMPERATURES": "TEMPÉRATURES",
    "LUMIERES": "LUMIÈRES",
    "Exterieur": "Extérieur",
    "Cinema": "Cinéma",
    "Lustre cinema": "Lustre cinéma",
    "Eteindre": "Éteindre",
    "Entree": "Entrée",
    "text: -- C": "text: -- °C",
    "text: -- HR": "text: --%",
}
for old, new in accents.items():
    content = content.replace(old, new)

# ─── 3. Polices ──────────────────────────────────────────────────────────────
fonts = {
    "text_font: montserrat_12": "text_font: font_12",
    "text_font: montserrat_14": "text_font: font_14",
    "text_font: montserrat_16": "text_font: font_16",
    "text_font: montserrat_18": "text_font: font_14",
    "text_font: montserrat_20": "text_font: font_20",
    "text_font: montserrat_24": "text_font: font_24",
    "text_font: montserrat_28": "text_font: font_24",
    "text_font: montserrat_32": "text_font: font_32",
    "text_font: montserrat_40": "text_font: font_icons_light",
    "text_font: montserrat_48": "text_font: font_120",
    "text_font: montserrat_80": "text_font: font_icons_light",
}
for old, new in fonts.items():
    content = content.replace(old, new)

# ─── 4. Opacités ─────────────────────────────────────────────────────────────
content = content.replace("bg_opa: 0.0", "bg_opa: 0%")
content = content.replace("bg_opa: 1.0", "bg_opa: 100%")
content = content.replace("text_opa: 1.0", "text_opa: 100%")

# ─── 5. Icône thermomètre T ──────────────────────────────────────────────────
content = content.replace(
    "          text_align: auto\n          text: T\n",
    "          text_font: font_icons\n          text: \"\U000F050F\"\n"
)

# ─── 6. Icônes lumières par widget ID ────────────────────────────────────────
icon_data = [
    ('LblIconLight1', '\U000F1793', None),          # chandelier - Grand Lustre
    ('LblIconLight2', '\U000F18DD', None),          # ceiling-light-multiple - Lustre cinéma
    ('LblIconLight3', '\U000F0769', None),          # wall-sconce-flat - Couloir
    ('LblIconLight4', '\U000F1054', None),          # outdoor-lamp - Extérieur
    ('LblIconLight5', '\U000F091D', None),          # ceiling-light - Niches
    ('LblIconLight6', '\U000F0425', '0xc44444'),   # power - Éteindre (rouge)
]

for widget_id, icon, color in icon_data:
    content = content.replace(f"          id: {widget_id}\n", f"          id: {widget_id}\n__MARK_{widget_id}__")

for widget_id, icon, color in icon_data:
    mark = f"__MARK_{widget_id}__"
    if mark not in content:
        continue
    idx = content.find(mark)
    block_end = content.find('\n      - label:\n', idx)
    if block_end == -1:
        block_end = len(content)
    block = content[idx:block_end]
    block = block.replace('          text: L\n', f'          text: "{icon}"\n')
    block = block.replace('          text: X\n', f'          text: "{icon}"\n')
    if color:
        block = block.replace("          text_color: '0x444466'\n", f"          text_color: '{color}'\n", 1)
    content = content[:idx] + block + content[block_end:]
    content = content.replace(mark, '')

# ─── 7. clickable + on_click sur chaque LblIconLight ─────────────────────────
actions = [
    ('LblLieuLight1', 'switch.toggle',           'switch.grand_lustre'),
    ('LblLieuLight2', 'light.toggle',            'light.suspensions_cinema'),
    ('LblLieuLight3', 'switch.toggle',           'switch.couloir_cinema'),
    ('LblLieuLight4', 'homeassistant.toggle',    'group.exterieur'),
    ('LblLieuLight5', 'homeassistant.toggle',    'group.niches'),
    ('LblLieuLight6', 'homeassistant.turn_off',  'group.toutes_les_lumieres'),
]

for lieu_id, action, entity in actions:
    old = (f"          recolor: false\n"
           f"      - label:\n"
           f"          id: {lieu_id}")
    new = (f"          recolor: false\n"
           f"          clickable: true\n"
           f"          on_click:\n"
           f"            then:\n"
           f"              - homeassistant.action:\n"
           f"                  action: {action}\n"
           f"                  data:\n"
           f"                    entity_id: {entity}\n"
           f"      - label:\n"
           f"          id: {lieu_id}")
    content = content.replace(old, new)

# ─── 8. Screen2 : clickable + on_click → Screen1 + bg_color sombre ───────────
idx = content.find('- id: Screen2\n')
if idx != -1:
    bg_idx = content.find("  bg_color:", idx)
    if bg_idx != -1:
        bg_end = content.find('\n', bg_idx)
        content = (content[:bg_idx] +
                   "  clickable: true\n"
                   "  on_click:\n"
                   "    then:\n"
                   "      - lvgl.page.show: Screen1\n"
                   "  bg_color: '0x080808'" +
                   content[bg_end:])

# ─── Écriture ─────────────────────────────────────────────────────────────────
open(filename, 'w', encoding='utf-8').write(content)
print(f"Post-traitement appliqué sur {filename}")