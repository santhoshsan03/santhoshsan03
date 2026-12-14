#!/usr/bin/env python3
"""Generates assets/neural-header.svg: an animated neural network banner."""
import random
from pathlib import Path

NAME = "Santhosh B"
SUB = "AI &amp; ML Engineer · NLP · RAG · GenAI"
LINE = "B.E. AIML · Bengaluru · open to work"

random.seed(7)
W, H = 1200, 300
layers = [3, 5, 5, 2]
xs = [760, 880, 1000, 1120]

def ys(n):
    top, bot = 50, 250
    return [(top + bot) / 2] if n == 1 else [top + i * (bot - top) / (n - 1) for i in range(n)]

nodes = [[(xs[i], y) for y in ys(n)] for i, n in enumerate(layers)]
edges = [(a, b) for i in range(len(nodes) - 1) for a in nodes[i] for b in nodes[i + 1]]
pulses = random.sample(range(len(edges)), 16)

out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{NAME}, AI and ML Engineer">']
out.append("""<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b1220"/><stop offset="1" stop-color="#111a2e"/></linearGradient>
<radialGradient id="glow" cx="0.78" cy="0.5" r="0.45"><stop offset="0" stop-color="#38bdf8" stop-opacity="0.22"/><stop offset="1" stop-color="#38bdf8" stop-opacity="0"/></radialGradient>
</defs>
<style>
.pulse{stroke-dasharray:6 60;animation:flow 2.4s linear infinite}
@keyframes flow{to{stroke-dashoffset:-66}}
.n{animation:glow 3s ease-in-out infinite}
@keyframes glow{0%,100%{opacity:.55}50%{opacity:1}}
.cur{animation:blink 1.1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.sans{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif}
</style>""")
out.append(f'<rect width="{W}" height="{H}" rx="18" fill="url(#bg)"/><rect width="{W}" height="{H}" rx="18" fill="url(#glow)"/>')
out.append(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="18" fill="none" stroke="#1f2a44"/>')

for (x1, y1), (x2, y2) in edges:
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#38bdf8" stroke-opacity="0.16"/>')
for i in pulses:
    (x1, y1), (x2, y2) = edges[i]
    d = round(random.uniform(0, 2.4), 2)
    out.append(f'<line class="pulse" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#7dd3fc" stroke-width="2" stroke-linecap="round" style="animation-delay:-{d}s"/>')
for li, layer in enumerate(nodes):
    color = "#a78bfa" if li == len(nodes) - 1 else "#38bdf8"
    for (x, y) in layer:
        d = round(random.uniform(0, 3), 2)
        out.append(f'<circle class="n" cx="{x}" cy="{y}" r="8" fill="{color}" style="animation-delay:-{d}s"/>')

out.append('<text x="60" y="92" font-size="18" fill="#64748b">$ ./whoami</text>')
out.append(f'<text class="sans" x="60" y="172" font-size="68" font-weight="700" fill="#f8fafc">{NAME}</text>')
out.append(f'<text class="sans" x="62" y="216" font-size="23" fill="#7dd3fc">{SUB}</text>')
out.append(f'<text x="62" y="256" font-size="16" fill="#94a3b8">{LINE}</text>')
out.append('<rect class="cur" x="446" y="124" width="4" height="50" fill="#38bdf8"/>')
out.append('</svg>')

p = Path(__file__).resolve().parent.parent / "assets" / "neural-header.svg"
p.parent.mkdir(exist_ok=True)
p.write_text("\n".join(out), encoding="utf-8")
print("wrote", p)
