"""Tout le visuel de l'interface est ici : couleurs, polices, CSS.

Pour changer l'apparence, modifier PALETTE (ou les deux polices) ; rien d'autre à toucher.
"""

# Palette « skincare » : crème, rose poudré, sauge, sable.
PALETTE = {
    "bg": "#FBF6F1",          # fond crème
    "surface": "#FFFFFF",     # cartes
    "ink": "#3B2F2F",         # texte principal (cacao)
    "muted": "#8A7B74",       # texte secondaire
    "line": "#EFE4DA",        # bordures
    "blush": "#F3D9D6",       # rose poudré clair
    "rose": "#C97C83",        # rose profond (accent principal)
    "sage": "#DDE5D6",        # sauge claire
    "sage_deep": "#6F8466",   # sauge foncée (conforme)
    "sand": "#EFE2D2",        # sable
    "terracotta": "#B5674D",  # alerte douce (non conforme)
    "gold": "#C9A24B",        # couronne du gagnant
}

FONT_TITLE = "Fraunces"   # serif élégante, titres
FONT_BODY = "Inter"       # sans-serif lisible, texte

# Couleur des « affiches » de cartes, une par style de générateur.
STYLE_GRADIENTS = {
    "stratège croissance": ("#F6DCD8", "#E7AFA9"),   # rose
    "optimiseur de coûts": ("#E3EADF", "#B9C8B0"),   # sauge
    "stratège de marque": ("#F2E6D6", "#DDC3A3"),    # sable
}
DEFAULT_GRADIENT = ("#EFE4DA", "#D9C7B8")

# Échelle de Fitzpatrick : une pastille de teinte par phototype.
PHOTOTYPE_COLORS = {
    "I": "#F6E0D0", "II": "#EBC8A9", "III": "#D7A57F",
    "IV": "#B47F57", "V": "#8A5A3B", "VI": "#5A3A28",
}


def css() -> str:
    p = PALETTE
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family={FONT_TITLE}:opsz,wght@9..144,400;9..144,600&family={FONT_BODY}:wght@400;500;600&display=swap');

html, body, [class*="css"], .stApp, .stMarkdown, button, input {{
    font-family: '{FONT_BODY}', system-ui, sans-serif;
    color: {p['ink']};
}}
.stApp {{ background: {p['bg']}; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{ background: {p['surface']}; border-right: 1px solid {p['line']}; }}
.block-container {{ padding-top: 2rem; max-width: 1250px; }}
h1, h2, h3, .serif {{ font-family: '{FONT_TITLE}', Georgia, serif !important; font-weight: 600; color: {p['ink']}; }}

/* Bandeau d'accueil */
.hero {{
    background: linear-gradient(120deg, {p['blush']} 0%, {p['sand']} 55%, {p['sage']} 100%);
    border-radius: 28px; padding: 2.4rem 2.6rem; margin-bottom: 1.4rem; position: relative; overflow: hidden;
}}
.hero::after {{
    content: ""; position: absolute; right: -60px; top: -60px; width: 260px; height: 260px;
    border-radius: 50%; background: radial-gradient(circle, rgba(255,255,255,.75), rgba(255,255,255,0) 70%);
}}
.hero .eyebrow {{ letter-spacing: .18em; text-transform: uppercase; font-size: .72rem; color: {p['muted']}; }}
.hero h1 {{ font-size: 2.5rem; margin: .3rem 0 .4rem 0; line-height: 1.1; }}
.hero p {{ color: {p['ink']}; opacity: .8; max-width: 640px; margin: 0; }}

/* Bandeau de mode (mock / démo / réel) */
.mode {{ border-radius: 14px; padding: .65rem 1rem; margin-bottom: 1.2rem; font-size: .9rem; }}
.mode.mock {{ background: #FBE9E4; border: 1px solid #EBC3B6; color: {p['terracotta']}; }}
.mode.demo {{ background: {p['sand']}; border: 1px solid #E2CFB8; color: #7A5C3E; }}
.mode.real {{ background: {p['sage']}; border: 1px solid #C5D2BC; color: {p['sage_deep']}; }}

/* Rangée (un cas client) */
.rail-head {{ margin: 1.8rem 0 .7rem 0; }}
.rail-head .tag {{
    display: inline-block; font-size: .7rem; letter-spacing: .12em; text-transform: uppercase;
    color: {p['rose']}; background: {p['blush']}; border-radius: 999px; padding: .2rem .7rem; margin-bottom: .4rem;
}}
.rail-head h3 {{ font-size: 1.25rem; margin: 0; }}

/* Carte scénario */
.card {{
    background: {p['surface']}; border: 1px solid {p['line']}; border-radius: 22px; overflow: hidden;
    box-shadow: 0 6px 22px rgba(59,47,47,.06); transition: transform .18s ease, box-shadow .18s ease;
    height: 100%; display: flex; flex-direction: column;
}}
.card:hover {{ transform: translateY(-4px); box-shadow: 0 14px 34px rgba(59,47,47,.12); }}
.card.winner {{ border: 2px solid {p['gold']}; }}
.poster {{ padding: 1.1rem 1.2rem 1rem 1.2rem; min-height: 120px; position: relative; }}
.poster .style {{ font-size: .7rem; letter-spacing: .14em; text-transform: uppercase; color: {p['ink']}; opacity: .65; }}
.poster .title {{ font-family: '{FONT_TITLE}', Georgia, serif; font-size: 1.2rem; font-weight: 600; line-height: 1.2; margin-top: .35rem; }}
.crown {{
    display: inline-block; margin-bottom: .45rem; background: {p['surface']}; color: {p['gold']};
    border-radius: 999px; padding: .15rem .6rem; font-size: .75rem; font-weight: 600; box-shadow: 0 2px 8px rgba(0,0,0,.08);
}}
.card-body {{ padding: .9rem 1.2rem 1.1rem 1.2rem; font-size: .88rem; flex: 1; }}
.label {{ font-size: .68rem; letter-spacing: .12em; text-transform: uppercase; color: {p['muted']}; margin-top: .55rem; }}
.card-body ul {{ margin: .15rem 0 0 1rem; padding: 0; }}
.card-body li {{ margin: .1rem 0; }}
.fig {{ display: inline-block; background: {p['bg']}; border: 1px solid {p['line']}; border-radius: 10px;
        padding: .2rem .55rem; margin: .2rem .25rem 0 0; font-size: .8rem; }}
.fig b {{ font-weight: 600; }}
.hyp {{ color: {p['muted']}; font-size: .68rem; margin-left: .2rem; }}
.scores {{ display: flex; gap: .4rem; margin-top: .8rem; flex-wrap: wrap; }}
.chip {{ border-radius: 999px; padding: .2rem .65rem; font-size: .76rem; font-weight: 500; }}
.chip.score {{ background: {p['ink']}; color: #fff; }}
.chip.ok {{ background: {p['sage']}; color: {p['sage_deep']}; }}
.chip.ko {{ background: #F7DED6; color: {p['terracotta']}; }}
.chip.soft {{ background: {p['bg']}; color: {p['muted']}; border: 1px solid {p['line']}; }}
.ai-note {{ font-size: .68rem; color: {p['muted']}; margin-top: .6rem; }}

/* Carte de refus */
.refusal {{ background: {p['surface']}; border: 1px dashed #E2B9AA; border-radius: 22px; padding: 1.1rem 1.3rem; }}
.refusal .title {{ font-family: '{FONT_TITLE}', Georgia, serif; font-size: 1.05rem; color: {p['terracotta']}; }}

/* Détail : barres par phototype / âge */
.bar-row {{ display: flex; align-items: center; gap: .7rem; margin: .35rem 0; font-size: .85rem; }}
.swatch {{ width: 22px; height: 22px; border-radius: 50%; border: 1px solid rgba(0,0,0,.08); flex: none; }}
.bar-name {{ width: 92px; color: {p['muted']}; flex: none; }}
.bar-track {{ flex: 1; background: {p['line']}; border-radius: 999px; height: 12px; overflow: hidden; }}
.bar-fill {{ height: 100%; border-radius: 999px; background: linear-gradient(90deg, {p['blush']}, {p['rose']}); }}
.bar-val {{ width: 70px; text-align: right; font-variant-numeric: tabular-nums; flex: none; }}
.kpi-tile {{ background: {p['surface']}; border: 1px solid {p['line']}; border-radius: 18px; padding: .9rem 1rem; }}
.kpi-tile .v {{ font-family: '{FONT_TITLE}', Georgia, serif; font-size: 1.7rem; font-weight: 600; }}
.kpi-tile .k {{ font-size: .72rem; letter-spacing: .1em; text-transform: uppercase; color: {p['muted']}; }}

/* Boutons Streamlit */
.stButton > button {{
    border-radius: 999px; border: 1px solid {p['line']}; background: {p['surface']}; color: {p['ink']};
    font-weight: 500; width: 100%;
}}
.stButton > button:hover {{ border-color: {p['rose']}; color: {p['rose']}; }}
</style>
"""
