"""Fixed SVG vocabulary. No supplied markup, style, paths or URLs."""
from html import escape
import re
from typing import Literal

from pydantic import model_validator

from .models import Strict
from .questions import Circuit, Gradient, Motion, Reaction


class Membrane(Strict):
    kind: Literal["membrane"] = "membrane"
    scenario: Gradient
    destination: str

    @model_validator(mode="after")
    def verify(self):
        g = self.scenario
        pred = g.prediction()
        if (
            len(g.concentrations) != 2
            or any(not re.fullmatch(r"[A-Za-z0-9 _-]{1,20}", k) for k in g.concentrations)
            or pred is None
            or pred == "none"
            or self.destination != pred
            or self.destination not in g.concentrations
        ):
            raise ValueError("Unsupported membrane or direction")
        return self


class Tangent(Strict):
    kind: Literal["tangent"] = "tangent"
    scenario: Motion
    position: int
    velocity: int

    @model_validator(mode="after")
    def verify(self):
        s = self.scenario
        t = s.seconds
        expected_pos = s.a * t * t + s.b * t + s.c
        pred = s.prediction()
        if (
            (s.a == 0 and s.b == 0)
            or not 1 <= t <= 20
            or pred is None
            or self.position != expected_pos
            or self.velocity != int(pred)
        ):
            raise ValueError("Inconsistent point or slope")
        return self


class CircuitDiagram(Strict):
    kind: Literal["circuit"] = "circuit"
    scenario: Circuit

    @model_validator(mode="after")
    def verify(self):
        if self.scenario.prediction() is None:
            raise ValueError("Invalid or inconsistent Ohm's law circuit")
        return self


class StoichiometryDiagram(Strict):
    kind: Literal["stoichiometry"] = "stoichiometry"
    scenario: Reaction

    @model_validator(mode="after")
    def verify(self):
        if self.scenario.prediction() is None:
            raise ValueError("Invalid or unbalanced chemical reaction")
        return self


def label(x, y, text, font_size=19):
    return f'<text x="{x}" y="{y}" fill="#183550" font-size="{font_size}" font-family="Arial, sans-serif">{escape(text)}</text>'


def _display_side(raw: str) -> str:
    return " ".join(raw.replace("_", " ").split())


def _format_quadratic(a: int, b: int, c: int) -> str:
    parts = []
    if a == 1:
        parts.append("t²")
    elif a == -1:
        parts.append("−t²")
    elif a != 0:
        parts.append(f"{a}t²")
    if b != 0:
        sign = " + " if b > 0 else " − "
        mag = abs(b)
        term = "t" if mag == 1 else f"{mag}t"
        parts.append((sign if parts else ("" if b > 0 else "−")) + term)
    if c != 0 or not parts:
        sign = " + " if c > 0 else " − "
        parts.append((sign if parts else ("" if c >= 0 else "−")) + str(abs(c)))
    return "x(t) = " + "".join(parts)


def _format_derivative(a: int, b: int) -> str:
    parts = []
    if 2 * a == 1:
        parts.append("t")
    elif 2 * a == -1:
        parts.append("−t")
    elif a != 0:
        parts.append(f"{2 * a}t")
    if b != 0 or not parts:
        sign = " + " if b > 0 else " − "
        parts.append((sign if parts else ("" if b >= 0 else "−")) + str(abs(b)))
    return "dx/dt = " + "".join(parts)


def draw(spec, language):
    lang = ("en", "hi", "hinglish").index(language)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 600 360">',
        '<rect width="600" height="360" fill="#f5fbff"/>',
    ]
    if isinstance(spec, StoichiometryDiagram):
        rxn = spec.scenario
        alt = (
            "Balanced reaction · compare moles / coefficient",
            "संतुलित समीकरण · मोल / गुणांक की तुलना करें",
            "Balanced reaction · moles / coefficient compare karein",
        )[lang]
        max_m = max(rxn.moles_a, rxn.moles_b, 1.0)
        bar_a = max(24, int(round((rxn.moles_a / max_m) * 260)))
        bar_b = max(24, int(round((rxn.moles_b / max_m) * 260)))
        parts += [
            label(24, 30, alt),
            label(24, 62, rxn.equation, font_size=18),
            label(40, 128, f"{rxn.reactant_a} (coeff {rxn.coeff_a}): {rxn.moles_a:g} mol", font_size=16),
            f'<rect x="40" y="140" width="{bar_a}" height="32" rx="6" fill="#0d9488"/>',
            label(40, 218, f"{rxn.reactant_b} (coeff {rxn.coeff_b}): {rxn.moles_b:g} mol", font_size=16),
            f'<rect x="40" y="230" width="{bar_b}" height="32" rx="6" fill="#345075"/>',
            label(
                40,
                312,
                (
                    "Limiting reactant: ?",
                    "सीमांत अभिकारक: ?",
                    "Limiting reactant: ?",
                )[lang],
                font_size=18,
            ),
        ]
        parts.append("</svg>")
        return {"svg": "".join(parts), "alt": alt}
    if isinstance(spec, CircuitDiagram):
        c = spec.scenario
        alt = (
            "Simple circuit · constant temperature",
            "सरल परिपथ · स्थिर तापमान",
            "Simple circuit · constant temperature",
        )[lang]
        v_text = "?" if c.unknown == "voltage" else f"{c.voltage_v} V"
        r_text = "?" if c.unknown == "resistance" else f"{c.resistance_ohm} Ω"
        i_val = f"{c.current_a:g}"
        i_text = "?" if c.unknown == "current" else f"{i_val} A"
        parts += [
            label(24, 30, alt),
            label(24, 58, _display_side(c.circuit_label), font_size=16),
            # Closed rectangular circuit loop
            '<path d="M130 110 H470 V260 H130 Z" fill="none" stroke="#183550" stroke-width="5"/>',
            # Battery symbol on the left
            '<rect x="116" y="160" width="28" height="46" fill="#f5fbff"/>',
            '<line x1="106" y1="172" x2="154" y2="172" stroke="#0d9488" stroke-width="5"/>',
            '<line x1="116" y1="194" x2="144" y2="194" stroke="#0d9488" stroke-width="5"/>',
            label(44, 190, v_text, font_size=18),
            # Resistor zig-zag on top
            '<rect x="240" y="96" width="120" height="28" fill="#f5fbff"/>',
            '<path d="M240 110 L255 96 L270 124 L285 96 L300 124 L315 96 L330 124 L345 96 L360 110" '
            'fill="none" stroke="#183550" stroke-width="4" stroke-linejoin="round"/>',
            label(275, 84, r_text, font_size=18),
            # Current direction arrow along bottom
            '<polygon points="315,260 295,250 295,270" fill="#0d9488"/>'
            if c.voltage_v >= 0
            else '<polygon points="285,260 305,250 305,270" fill="#0d9488"/>',
            label(275, 300, f"I = {i_text}", font_size=18),
        ]
        parts.append("</svg>")
        return {"svg": "".join(parts), "alt": alt}
    if isinstance(spec, Membrane):
        sides = list(spec.scenario.concentrations.keys())
        left, right_side = sides[0], sides[1]
        right = spec.destination == right_side
        source_side = left if right else right_side
        alt = (
            "Equal pressure · only water passes",
            "समान दबाव · केवल पानी पार होता है",
            "Equal pressure · sirf paani paar hota hai",
        )[lang]
        parts += [
            label(24, 30, alt),
            '<rect x="38" y="80" width="524" height="190" fill="#daf1ff"/>',
            '<path d="M300 80V270" stroke="#345075" stroke-width="7" stroke-dasharray="9 5"/>',
            label(215, 294, ("Selective membrane", "चयनात्मक झिल्ली", "Selective membrane")[lang]),
        ]
        for side, x in ((left, 65), (right_side, 340)):
            n = spec.scenario.concentrations[side]
            heading = f"{_display_side(side)} · {n}% " + ("sugar", "चीनी", "sugar")[lang]
            fsize = 12 if len(heading) > 22 else 15 if len(heading) > 16 else 19
            parts.append(label(x, 65, heading, font_size=fsize))
            for i in range(8):
                parts.append(f'<circle cx="{x+53*(i%4)}" cy="{107+130*(i//4)}" r="7" fill="#087bb7"/>')
            squares = n if n <= 10 else max(1, min(10, round(n / 10)))
            for i in range(squares):
                parts.append(f'<rect x="{x+40*(i%5)}" y="{127+77*(i//5)}" width="11" height="11" fill="#aa4e07"/>')
        parts += [
            '<path d="M210 172H390M370 157L390 172L370 187" stroke="#064e47" '
            f'transform="rotate({0 if right else 180} 300 172)" stroke-width="5" fill="none"/>',
            label(132, 158, ("Net water flow", "शुद्ध जल प्रवाह", "Net paani flow")[lang]),
            label(
                32,
                332,
                ("● Water    ■ Sugar (blocked)", "● पानी    ■ चीनी (रुकी हुई)", "● Paani    ■ Sugar (blocked)")[lang],
            ),
        ]
        alt += f" · {_display_side(source_side)} → {_display_side(spec.destination)}"
    elif isinstance(spec, Tangent):
        s = spec.scenario
        t = s.seconds
        m = spec.velocity
        p = spec.position
        is_classic = (s.a, s.b, s.c) == (1, 0, 0) and 1 <= t <= 5
        eq_label = _format_quadratic(s.a, s.b, s.c)
        deriv_label = _format_derivative(s.a, s.b)
        alt = ("Tangent slope", "स्पर्शरेखा की ढाल", "Tangent ki slope")[lang] + f" = {m} m/s"
        intercept = p - m * t
        intercept_str = (
            f"− {abs(intercept)}" if intercept < 0 else f"+ {intercept}" if intercept > 0 else ""
        ).strip()
        tangent_eq = f"x = {m}t {intercept_str}".strip() if intercept_str else f"x = {m}t"
        if is_classic:
            x, y = 60 + 80 * t, 300 - 10 * p
            points = " ".join(f"{60+4*i},{300-i*i/40:.2f}" for i in range(101))
            lo, hi = t / 2, min(5, (25 + t * t) / m)
            parts += [
                '<path d="M60 40V300H510" stroke="#183550" fill="none"/>',
                label(15, 28, "x (m)"),
                label(490, 323, "t (s)"),
                label(96, 50, eq_label),
                label(96, 76, alt),
                f'<polyline points="{points}" stroke="#087bb7" stroke-width="4" fill="none"/>',
                f'<line x1="{60+80*lo}" y1="300" x2="{60+80*hi}" y2="{300-10*(m*hi-t*t)}" stroke="#b44800" stroke-width="3"/>',
                f'<circle cx="{x}" cy="{y}" r="6" fill="#183550"/>',
                label(x + 12, y + 22, f"({t}, {p})"),
                label(80, 349, f"{deriv_label}     ·     {tangent_eq}  " + ("(tangent)", "(स्पर्शरेखा)", "(tangent)")[lang]),
            ]
            for i in range(6):
                parts += [label(55 + 80 * i, 320, str(i)), label(26, 305 - 50 * i, str(5 * i))]
            alt += f" · x=t² · ({t}, {p})"
        else:
            t_max = max(5, t + 1)
            ys = [s.a * (k * t_max / 100) ** 2 + s.b * (k * t_max / 100) + s.c for k in range(101)]
            y_min = min(0, min(ys))
            y_max = max(1, max(ys))
            y_span = y_max - y_min

            def sx(tv):
                return 60 + 420 * (tv / t_max)

            def sy(yv):
                return 290 - 230 * ((yv - y_min) / y_span)

            pts = " ".join(f"{sx(k * t_max / 100):.1f},{sy(ys[k]):.1f}" for k in range(101))
            t_lo = max(0, t - t_max * 0.25)
            t_hi = min(t_max, t + t_max * 0.25)
            y_lo = max(y_min, min(y_max, p + m * (t_lo - t)))
            y_hi = max(y_min, min(y_max, p + m * (t_hi - t)))
            px, py = sx(t), sy(p)
            parts += [
                '<path d="M60 40V300H510" stroke="#183550" fill="none"/>',
                label(15, 28, "x (m)"),
                label(490, 323, "t (s)"),
                label(96, 50, eq_label),
                label(96, 76, alt),
                f'<polyline points="{pts}" stroke="#087bb7" stroke-width="4" fill="none"/>',
                f'<line x1="{sx(t_lo):.1f}" y1="{sy(y_lo):.1f}" x2="{sx(t_hi):.1f}" y2="{sy(y_hi):.1f}" stroke="#b44800" stroke-width="3"/>',
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="6" fill="#183550"/>',
                label(min(430, int(px) + 10), max(60, int(py) - 10), f"({t}, {p})"),
                label(60, 349, f"{deriv_label}  ·  {tangent_eq}  " + ("(tangent)", "(स्पर्शरेखा)", "(tangent)")[lang]),
                label(55, 320, "0"),
                label(470, 320, str(t_max)),
            ]
            alt += f" · {eq_label.replace(' ', '')} · ({t}, {p})"
    else:
        raise ValueError("Unknown diagram")
    return dict(spec=spec.model_dump(), alt=alt, svg="".join(parts) + "</svg>")
