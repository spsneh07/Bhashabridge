"""Fixed SVG vocabulary. No supplied markup, style, paths or URLs."""
from html import escape
from typing import Literal

from pydantic import Field, model_validator

from .models import Strict
from .questions import Gradient, Motion


class Membrane(Strict):
    kind: Literal["membrane"] = "membrane"
    scenario: Gradient
    destination: Literal["A", "B"]

    @model_validator(mode="after")
    def verify(self):
        g = self.scenario
        if (set(g.concentrations) != {"A", "B"} or self.destination != g.prediction()
                or max(g.concentrations.values()) > 10):
            raise ValueError("Unsupported membrane or direction")
        return self


class Tangent(Strict):
    kind: Literal["tangent"] = "tangent"
    scenario: Motion
    position: int = Field(ge=0, le=25)
    velocity: int

    @model_validator(mode="after")
    def verify(self):
        s = self.scenario
        if ((s.a, s.b, s.c) != (1, 0, 0) or not 1 <= s.seconds <= 5
                or self.position != s.seconds**2 or self.velocity != int(s.prediction())):
            raise ValueError("Inconsistent point or slope")
        return self


def label(x, y, text):
    return f'<text x="{x}" y="{y}" fill="#183550" font-size="19" font-family="Arial, sans-serif">{escape(text)}</text>'


def draw(spec, language):
    lang = ("en", "hi", "hinglish").index(language)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 600 360">',
             '<rect width="600" height="360" fill="#f5fbff"/>']
    if isinstance(spec, Membrane):
        right = spec.destination == "B"
        alt = ("Equal pressure · only water passes", "समान दबाव · केवल पानी पार होता है",
               "Equal pressure · sirf paani paar hota hai")[lang]
        parts += [label(24, 30, alt),
                  '<rect x="38" y="80" width="524" height="190" fill="#daf1ff"/>',
                  '<path d="M300 80V270" stroke="#345075" stroke-width="7" stroke-dasharray="9 5"/>',
                  label(215, 294, ("Selective membrane", "चयनात्मक झिल्ली", "Selective membrane")[lang])]
        for side, x in (("A", 65), ("B", 340)):
            n = spec.scenario.concentrations[side]
            parts.append(label(x, 65, f"{side} · {n}% " + ("sugar", "चीनी", "sugar")[lang]))
            for i in range(8):
                parts.append(f'<circle cx="{x+53*(i%4)}" cy="{107+130*(i//4)}" r="7" fill="#087bb7"/>')
            for i in range(n):
                parts.append(f'<rect x="{x+40*(i%5)}" y="{127+77*(i//5)}" width="11" height="11" fill="#aa4e07"/>')
        parts += ['<path d="M210 172H390M370 157L390 172L370 187" stroke="#064e47" '
                  f'transform="rotate({0 if right else 180} 300 172)" stroke-width="5" fill="none"/>',
                  label(132, 158, ("Net water flow", "शुद्ध जल प्रवाह", "Net paani flow")[lang]),
                  label(32, 332, ("● Water    ■ Sugar (blocked)", "● पानी    ■ चीनी (रुकी हुई)",
                                  "● Paani    ■ Sugar (blocked)")[lang])]
        alt += " · " + ("A → B" if right else "B → A")
    elif isinstance(spec, Tangent):
        t = spec.scenario.seconds
        m = spec.velocity
        x, y = 60+80*t, 300-10*spec.position
        alt = ("Tangent slope", "स्पर्शरेखा की ढाल", "Tangent ki slope")[lang] + f" = {m} m/s"
        points = " ".join(f"{60+4*i},{300-i*i/40:.2f}" for i in range(101))
        lo, hi = t/2, min(5, (25+t*t)/m)
        parts += ['<path d="M60 40V300H510" stroke="#183550" fill="none"/>',
                  label(15, 28, "x (m)"), label(490, 323, "t (s)"),
                  label(96, 50, "x(t) = t²"), label(96, 76, alt),
                  f'<polyline points="{points}" stroke="#087bb7" stroke-width="4" fill="none"/>',
                  f'<line x1="{60+80*lo}" y1="300" x2="{60+80*hi}" y2="{300-10*(m*hi-t*t)}" stroke="#b44800" stroke-width="3"/>',
                  f'<circle cx="{x}" cy="{y}" r="6" fill="#183550"/>',
                  label(x+12, y+22, f"({t}, {spec.position})"),
                  label(80, 349, f"dx/dt = 2t     ·     x = {m}t − {t*t}  " + ("(tangent)", "(स्पर्शरेखा)", "(tangent)")[lang])]
        for i in range(6):
            parts += [label(55+80*i, 320, str(i)), label(26, 305-50*i, str(5*i))]
        alt += f" · x=t² · ({t}, {spec.position})"
    else:
        raise ValueError("Unknown diagram")
    return dict(spec=spec.model_dump(), alt=alt, svg="".join(parts)+"</svg>")
