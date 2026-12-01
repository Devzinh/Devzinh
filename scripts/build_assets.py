"""Gera os SVGs do README (visual escuro, minimalista).

As fontes são embutidas como subconjuntos WOFF2, porque um SVG carregado
via <img> no GitHub não consegue buscar fontes externas.

    pip install fonttools brotli pillow
    python scripts/build_assets.py

Requer Inter (Inter-Medium/SemiBold/ExtraBold.otf) e JetBrains Mono
(JetBrainsMono-Regular/Bold.ttf), ambas OFL:
    https://github.com/rsms/inter/releases
    https://github.com/JetBrains/JetBrainsMono/releases
Os padrões são os caminhos dos pacotes Debian/Ubuntu (fonts-inter,
fonts-jetbrains-mono); em outro sistema, aponte INTER_DIR e JETBRAINS_DIR
para as pastas com esses arquivos.
"""

import base64
import io
import os
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
MASCOT = OUT / "devzinh-mascot.png"

INTER_DIR = Path(os.environ.get("INTER_DIR", "/usr/share/fonts/opentype/inter"))
JB_DIR = Path(os.environ.get("JETBRAINS_DIR", "/usr/share/fonts/truetype/jetbrains-mono"))

FONTS = {
    "sans-500": (INTER_DIR / "Inter-Medium.otf", "Inter", 500),
    "sans-600": (INTER_DIR / "Inter-SemiBold.otf", "Inter", 600),
    "sans-800": (INTER_DIR / "Inter-ExtraBold.otf", "Inter", 800),
    "mono-400": (JB_DIR / "JetBrainsMono-Regular.ttf", "JB", 400),
    "mono-700": (JB_DIR / "JetBrainsMono-Bold.ttf", "JB", 700),
}
FALLBACK = {
    "Inter": "'Segoe UI',-apple-system,Helvetica,Arial,sans-serif",
    "JB": "ui-monospace,SFMono-Regular,Consolas,Menlo,monospace",
}

THEMES = {
    "dark": dict(
        panel="#0F141C", panel2="#151C27", border="#242D3B", grid="#1C2431",
        text="#E8EDF4", muted="#8D99AB", faint="#5A6577",
        orange="#FF8A1F", orange_soft="#FF8A1F", cyan="#2CD3EA", cream="#F7E3C8", green="#3FD17A",
        glow_op="0.22", shadow="#000000", shadow_op="0.45",
    ),
}

_metrics = {}


def font(key):
    if key not in _metrics:
        tt = TTFont(FONTS[key][0])
        _metrics[key] = (tt.getBestCmap(), tt["hmtx"].metrics, tt["head"].unitsPerEm)
    return _metrics[key]


def width(text, key, size):
    cmap, hmtx, upm = font(key)
    return sum(hmtx[cmap[ord(c)]][0] for c in text if ord(c) in cmap) * size / upm


class Svg:
    def __init__(self, w, h, theme, title):
        self.w, self.h, self.t, self.title = w, h, THEMES[theme], title
        self.parts, self.css, self.chars = [], [], {}

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, key, size, fill, anchor="start", extra=""):
        self.chars.setdefault(key, set()).update(s)
        fam, wt = FONTS[key][1], FONTS[key][2]
        self.add(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam},{FALLBACK[fam]}" '
            f'font-weight="{wt}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" {extra}>{escape(s)}</text>'
        )

    def _font_css(self):
        out = []
        for key, chars in self.chars.items():
            path, fam, wt = FONTS[key]
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.layout_features = ["kern", "liga", "calt"]
            opts.name_IDs = []
            opts.notdef_outline = True
            tt = subset.load_font(str(path), opts)
            sub = subset.Subsetter(opts)
            sub.populate(text="".join(sorted(chars)) + " ")
            sub.subset(tt)
            buf = io.BytesIO()
            subset.save_font(tt, buf, opts)
            b64 = base64.b64encode(buf.getvalue()).decode()
            out.append(
                f"@font-face{{font-family:{fam};font-weight:{wt};"
                f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
            )
        return "".join(out)

    def render(self):
        css = self._font_css() + "".join(self.css)
        css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.title)}">'
            f"<title>{escape(self.title)}</title><style>{css}</style>"
            + "".join(self.parts)
            + "</svg>"
        )


def mascot_uri(box=None, height=800):
    im = Image.open(MASCOT).convert("RGBA")
    if box:
        im = im.crop(box)
    w = round(im.width * height / im.height)
    im = im.resize((w, height), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=88, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def panel(s, rx=22):
    t = s.t
    s.add(
        f'<defs><pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1.2" fill="{t["grid"]}"/></pattern>'
        f'<clipPath id="clip"><rect width="{s.w}" height="{s.h}" rx="{rx}"/></clipPath></defs>'
        f'<rect x="0.5" y="0.5" width="{s.w-1}" height="{s.h-1}" rx="{rx}" fill="{t["panel"]}" '
        f'stroke="{t["border"]}"/>'
        f'<rect width="{s.w}" height="{s.h}" rx="{rx}" fill="url(#dots)" opacity="0.9"/>'
    )


# ---------------------------------------------------------------- header

def header(theme):
    s = Svg(1200, 300, theme, "Rony Gabriel: NOC, Suporte Técnico, Redes e Infraestrutura")
    t = s.t
    panel(s, rx=16)

    # barra de janela de terminal
    for i, c in enumerate(["#FF5F57", "#FEBC2E", "#28C840"]):
        s.add(f'<circle cx="{32 + i*22}" cy="24" r="6" fill="{c}" fill-opacity="0.85"/>')
    s.text(600, 29, "rony@devzinh: ~", "mono-400", 13, t["faint"], anchor="middle")
    s.add(f'<line x1="0" y1="48" x2="1200" y2="48" stroke="{t["border"]}"/>')

    x = 64
    s.text(x, 104, "$", "mono-700", 18, t["orange"])
    s.text(x + 22, 104, "whoami", "mono-400", 18, t["muted"])
    s.text(x - 3, 168, "Rony Gabriel", "sans-800", 64, t["text"], extra='letter-spacing="-2"')
    s.text(x, 206, "NOC · Suporte Técnico · Redes · Infraestrutura", "sans-500", 22, t["muted"])

    s.text(x, 260, "$", "mono-700", 16, t["orange"])
    s.text(x + 20, 260, "status", "mono-400", 16, t["muted"])
    sx = x + 20 + width("status ", "mono-400", 16) + 12
    s.add(f'<circle class="live" cx="{sx:.1f}" cy="254" r="5" fill="{t["green"]}"/>')
    status = "disponível · Rio de Janeiro ou remoto"
    s.text(sx + 14, 260, status, "mono-400", 16, t["text"])
    cx = sx + 14 + width(status, "mono-400", 16) + 8
    s.add(f'<rect class="cursor" x="{cx:.1f}" y="245" width="9" height="19" fill="{t["orange"]}"/>')
    s.css.append(
        ".live{animation:live 2s ease-in-out infinite}"
        "@keyframes live{0%,100%{opacity:1}50%{opacity:.35}}"
        ".cursor{animation:blink 1s step-end infinite}@keyframes blink{50%{opacity:0}}"
    )

    # sinal de monitoramento (decorativo, sem valores)
    pts = [0, 0, 1, 0, 0, 2, 0, 1, 0, 0, 6, -5, 0, 1, 0, 0, 1, 0, 0, 0, 2, 0, 1, 0]
    x0, x1, base = 760, 1144, 168
    step = (x1 - x0) / (len(pts) - 1)
    d = "M" + " L".join(f"{x0 + i*step:.1f} {base - v*9:.1f}" for i, v in enumerate(pts))
    s.add(f'<line x1="{x0}" y1="{base}" x2="{x1}" y2="{base}" stroke="{t["grid"]}" stroke-width="1"/>')
    s.add(
        f'<path class="pulse" d="{d}" fill="none" stroke="{t["cyan"]}" stroke-width="2" '
        f'stroke-linejoin="round" pathLength="100" stroke-dasharray="100"/>'
    )
    s.text(x1, 230, "monitorar · diagnosticar · escalar · resolver", "mono-400", 13, t["faint"], anchor="end")
    s.css.append(
        ".pulse{animation:pulse 4s linear infinite}"
        "@keyframes pulse{0%{stroke-dashoffset:100;opacity:1}70%{stroke-dashoffset:0;opacity:1}"
        "100%{stroke-dashoffset:0;opacity:0}}"
    )
    return s


# ------------------------------------------------------------ project cards

def card(theme, num, name, desc, stack, title, private=False):
    s = Svg(588, 250, theme, title)
    t = s.t
    panel(s, rx=16)
    s.add(f'<rect x="40" y="40" width="28" height="3" rx="1.5" fill="{t["orange"]}"/>')
    s.text(80, 46, num, "mono-700", 14, t["orange"], extra='letter-spacing="2"')
    if private:
        s.text(548, 46, "privado", "mono-400", 13, t["faint"], anchor="end")
    else:
        s.text(548, 46, "→", "mono-400", 18, t["cyan"], anchor="end")
    s.text(40, 104, name, "sans-800", 34, t["text"], extra='letter-spacing="-1"')
    for i, line in enumerate(desc):
        s.text(40, 144 + i * 26, line, "sans-500", 17, t["muted"])
    s.text(40, 214, "  ·  ".join(stack), "mono-400", 14, t["faint"])
    return s


CARDS = {
    "card-ghosttrace": ("01", "GhostTrace",
        ["Análise forense local de persistência, execução", "e vestígios de software no Windows."],
        ["C#", ".NET", "Windows", "forense"]),
    "card-sessionbridge": ("02", "SessionBridge",
        ["Integra clientes de IA a sessões persistentes", "de navegador, com você no login."],
        ["Python", "Playwright", "MCP"]),
    "card-dns-switcher": ("03", "DNS Switcher",
        ["Testa resolvedores DNS, compara a latência", "e configura o DNS da rede no Windows."],
        ["Rust", "Windows", "DNS"]),
    "card-radar-leaks": ("04", "Radar-Leaks",
        ["Monitora exposição de segredos em repositórios", "públicos, com dados sensíveis mascarados."],
        ["React", "Node.js", "Supabase"], True),
}


# ---------------------------------------------------------------- footer

def footer(theme):
    s = Svg(1200, 160, theme, "Obrigado pela visita")
    t = s.t
    panel(s, rx=16)
    s.add('<g clip-path="url(#clip)">')
    s.add(f'<g class="peek"><image href="{mascot_uri(box=(150, 0, 870, 640), height=360)}" '
          f'x="930" y="34" width="203" height="180"/></g>')
    s.add("</g>")
    s.css.append(
        ".peek{animation:peek 1.1s cubic-bezier(.2,.9,.3,1.2) .2s both}"
        "@keyframes peek{from{transform:translateY(140px)}to{transform:none}}"
    )
    s.text(64, 66, "$ exit 0", "mono-700", 18, t["cyan"])
    s.text(64, 108, "Obrigado pela visita.", "sans-800", 32, t["text"], extra='letter-spacing="-1"')
    s.text(64, 136, "Rony Gabriel · Devzinh", "sans-500", 16, t["muted"])
    return s


def main():
    theme = "dark"
    builds = {"header": header, "footer": footer}
    for name, (num, title, desc, stack, *priv) in CARDS.items():
        builds[name] = (lambda n=num, ti=title, de=desc, st=stack, pv=bool(priv):
                        lambda th: card(th, n, ti, de, st, f"{ti}: {' '.join(de)}", pv))()
    for name, fn in builds.items():
        path = OUT / f"{name}.svg"
        path.write_text(fn(theme).render(), encoding="utf-8")
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
