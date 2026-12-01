"""Paleta central do Cleanix (direção visual B — "CCleaner refinado").

As mesmas cores aparecem em ``styles.css`` como ``@define-color``; o teste
``tests/test_theme.py`` garante que os dois não divergem.
"""

COLORS = {
    'bg': '#12151c',
    'sidebar': '#0d1016',
    'card_top': '#1b202b',
    'card_bottom': '#171b24',
    'surface': '#222836',
    'track': '#262b36',
    'text': '#e9edf5',
    'text_muted': '#9aa3b5',
    'orange': '#ff7a2f',
    'orange_light': '#ffb37f',
    'green': '#2ad07a',
    'green_dark': '#1fae62',
    'on_green': '#04140b',
    'blue': '#4da3ff',
    'purple': '#b278ff',
    'amber': '#f5b13d',
    'red': '#ff5d5d',
    'teal': '#3be0c0',
    'pink': '#ff5f9e',
}

TONES = {
    'orange': COLORS['orange'],
    'green': COLORS['green'],
    'blue': COLORS['blue'],
    'purple': COLORS['purple'],
    'amber': COLORS['amber'],
    'red': COLORS['red'],
    'neutral': COLORS['text_muted'],
    'on': COLORS['text'],
    'active': COLORS['orange_light'],
}

CATEGORY_COLORS = (
    COLORS['blue'], COLORS['green'], COLORS['orange'], COLORS['purple'],
    COLORS['amber'], COLORS['red'], COLORS['teal'], COLORS['pink'],
)

# estado de saúde → (brilho externo, anel, centro)
HEALTH = {
    'ok': (COLORS['green_dark'], COLORS['green'], '#7cf0b0'),
    'warn': (COLORS['amber'], COLORS['amber'], '#ffd27f'),
    'bad': (COLORS['red'], COLORS['red'], '#ff8f8f'),
}


def hex_rgb(h):
    """Converte '#rrggbb' em (r, g, b) com componentes de 0 a 1."""
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
