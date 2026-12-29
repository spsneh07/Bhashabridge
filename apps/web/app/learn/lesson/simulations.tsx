"use client";

import { useState } from "react";
import { RotateCcw } from "lucide-react";
import type { Language } from "../api";
import { feedback } from "../check/feedback";
import "./simulations.css";

/**
 * Teaching-only osmosis practice model using distinct jars (M & N),
 * never reusing scored assessment jars (A/B, C/D, P/Q, X/Y).
 */
export function OsmosisSimulation({ language }: { language: Language }) {
  const { t } = feedback(language);
  const [left, setLeft] = useState(3);
  const [right, setRight] = useState(7);

  const direction = left < right ? "left-to-right" : left > right ? "right-to-left" : "equilibrium";
  const statusText =
    direction === "left-to-right"
      ? t(
          `Net water flow: Jar M → Jar N (toward higher sugar concentration, ${right}% > ${left}%).`,
          `शुद्ध पानी का बहाव: जार M → जार N (अधिक चीनी सांद्रता ${right}% > ${left}% की ओर)।`,
          `Net water flow: Jar M → Jar N (zyada sugar concentration ${right}% > ${left}% ki taraf).`,
        )
      : direction === "right-to-left"
        ? t(
            `Net water flow: Jar N → Jar M (toward higher sugar concentration, ${left}% > ${right}%).`,
            `शुद्ध पानी का बहाव: जार N → जार M (अधिक चीनी सांद्रता ${left}% > ${right}% की ओर)।`,
            `Net water flow: Jar N → Jar M (zyada sugar concentration ${left}% > ${right}% ki taraf).`,
          )
        : t(
            `Dynamic equilibrium: equal concentration (${left}% = ${right}%) — water crosses both ways equally with no net flow.`,
            `गतिक संतुलन: समान सांद्रता (${left}% = ${right}%) — पानी दोनों ओर बराबर जाता है, कोई शुद्ध बहाव नहीं।`,
            `Dynamic equilibrium: equal concentration (${left}% = ${right}%) — paani dono taraf barabar cross karta hai, net flow nahi.`,
          );

  // Exact 2 dots per 1% concentration across 0..10% (0..20 dots, 5x4 grid, no clamping).
  const leftDots = left * 2;
  const rightDots = right * 2;
  const dotCoords = (count: number, offsetX: number) =>
    Array.from({ length: count }, (_, i) => ({
      x: offsetX + 22 + (i % 5) * 26,
      y: 44 + Math.floor(i / 5) * 24,
    }));

  return (
    <section
      className="sim-card"
      data-testid="sim-osmosis"
      data-direction={direction}
      aria-label={t("Interactive osmosis practice model", "इंटरैक्टिव परासरण अभ्यास मॉडल", "Interactive osmosis practice model")}
    >
      <div className="sim-head">
        <div>
          <span className="sim-kicker">
            {t("Teaching-only simulation · Practice jars M & N", "केवल शिक्षण हेतु · अभ्यास जार M व N", "Teaching-only simulation · Practice jars M & N")}
          </span>
          <h3>{t("Explore concentration and net water flow", "सांद्रता और शुद्ध पानी बहाव देखें", "Concentration aur net water flow explore karein")}</h3>
        </div>
        <button
          type="button"
          className="sim-reset"
          onClick={() => {
            setLeft(3);
            setRight(7);
          }}
        >
          <RotateCcw size={14} aria-hidden="true" />
          {t("Reset", "रीसेट", "Reset")}
        </button>
      </div>

      <svg
        className="sim-svg"
        viewBox="0 0 380 176"
        role="img"
        aria-label={statusText}
      >
        <rect x="14" y="24" width="148" height="122" rx="12" fill="#e6f6f2" stroke="#087f78" strokeWidth="2" />
        <rect x="218" y="24" width="148" height="122" rx="12" fill="#e6f6f2" stroke="#087f78" strokeWidth="2" />
        {/* Membrane */}
        <line x1="190" y1="20" x2="190" y2="150" stroke="#142b45" strokeWidth="4" strokeDasharray="8 6" />
        <rect x="162" y="24" width="56" height="122" fill="#f3fbf9" opacity="0.65" />
        {/* Jar labels */}
        <text x="88" y="16" textAnchor="middle" fill="#10243b" fontSize="13" fontWeight="700">
          {t(`Jar M (${left}%)`, `जार M (${left}%)`, `Jar M (${left}%)`)}
        </text>
        <text x="292" y="16" textAnchor="middle" fill="#10243b" fontSize="13" fontWeight="700">
          {t(`Jar N (${right}%)`, `जार N (${right}%)`, `Jar N (${right}%)`)}
        </text>
        {/* Sugar solute dots (blocked by membrane) */}
        {dotCoords(leftDots, 14).map((p, idx) => (
          <circle key={`l-${idx}`} cx={p.x} cy={p.y} r="4.5" fill="#d98a1c" />
        ))}
        {dotCoords(rightDots, 218).map((p, idx) => (
          <circle key={`r-${idx}`} cx={p.x} cy={p.y} r="4.5" fill="#d98a1c" />
        ))}
        {/* Net water flow indicator */}
        {direction === "left-to-right" && (
          <g className="sim-flow-arrow">
            <line x1="158" y1="86" x2="216" y2="86" stroke="#075b53" strokeWidth="4" strokeLinecap="round" />
            <polygon points="222,86 208,77 208,95" fill="#075b53" />
          </g>
        )}
        {direction === "right-to-left" && (
          <g className="sim-flow-arrow">
            <line x1="222" y1="86" x2="164" y2="86" stroke="#075b53" strokeWidth="4" strokeLinecap="round" />
            <polygon points="158,86 172,77 172,95" fill="#075b53" />
          </g>
        )}
        {direction === "equilibrium" && (
          <g>
            <line x1="164" y1="78" x2="212" y2="78" stroke="#5b4ec4" strokeWidth="2.5" strokeLinecap="round" />
            <polygon points="216,78 208,73 208,83" fill="#5b4ec4" />
            <line x1="216" y1="94" x2="168" y2="94" stroke="#5b4ec4" strokeWidth="2.5" strokeLinecap="round" />
            <polygon points="164,94 172,89 172,99" fill="#5b4ec4" />
          </g>
        )}
        <text x="190" y="167" textAnchor="middle" fill="#42566b" fontSize="11" fontWeight="600">
          {t("Selectively permeable membrane (water only)", "चयनात्मक झिल्ली (केवल पानी)", "Selective membrane (sirf paani)")}
        </text>
      </svg>

      <div className="sim-controls">
        <label className="sim-slider">
          <span>{t(`Jar M sugar: ${left}%`, `जार M चीनी: ${left}%`, `Jar M sugar: ${left}%`)}</span>
          <input
            type="range"
            min={0}
            max={10}
            step={1}
            value={left}
            aria-label={t("Jar M sugar concentration", "जार M चीनी सांद्रता", "Jar M sugar concentration")}
            onChange={(e) => setLeft(Number(e.target.value))}
          />
        </label>
        <label className="sim-slider">
          <span>{t(`Jar N sugar: ${right}%`, `जार N चीनी: ${right}%`, `Jar N sugar: ${right}%`)}</span>
          <input
            type="range"
            min={0}
            max={10}
            step={1}
            value={right}
            aria-label={t("Jar N sugar concentration", "जार N चीनी सांद्रता", "Jar N sugar concentration")}
            onChange={(e) => setRight(Number(e.target.value))}
          />
        </label>
      </div>

      <div className="sim-presets" role="group" aria-label={t("Quick presets", "त्वरित विकल्प", "Quick presets")}>
        <button type="button" onClick={() => { setLeft(3); setRight(7); }}>M &lt; N</button>
        <button type="button" onClick={() => { setLeft(5); setRight(5); }}>
          {t("Equal (5% = 5%)", "बराबर (5% = 5%)", "Equal (5% = 5%)")}
        </button>
        <button type="button" onClick={() => { setLeft(9); setRight(3); }}>M &gt; N</button>
      </div>

      <p className="sim-status" aria-live="polite">{statusText}</p>
      <p className="sim-note">
        {t(
          "Simplified model: equal temperature and pressure, ideal dilute solutions, and a membrane permeable only to water. Orange dots represent blocked sugar solute.",
          "सरलीकृत मॉडल: समान तापमान और दाब, आदर्श तनु घोल, तथा केवल पानी को पार करने देने वाली झिल्ली। नारंगी बिंदु रुके हुए चीनी विलेय को दर्शाते हैं।",
          "Simplified model: equal temperature aur pressure, ideal dilute solutions, sirf water-permeable membrane. Orange dots blocked sugar solute hain.",
        )}
      </p>
    </section>
  );
}

/**
 * Teaching-only derivative practice curve: f(t) = t^2 - 4t + 5
 * Distinct from scored assessment curves (t^2, 2t^2+3t, 2t^2+t, 3t^2).
 * Exact instantaneous slope: f'(t) = 2t - 4.
 */
export function DerivativeSimulation({ language }: { language: Language }) {
  const { t } = feedback(language);
  const [xVal, setXVal] = useState(2);

  const f = (x: number) => x * x - 4 * x + 5;
  const slope = 2 * xVal - 4;
  const yVal = f(xVal);
  const sign = slope < 0 ? "negative" : slope > 0 ? "positive" : "zero";

  const px = (x: number) => 42 + x * 78;
  const py = (y: number) => 148 - y * 22;

  const curvePoints = Array.from({ length: 41 }, (_, i) => {
    const x = i * 0.1;
    return `${px(x).toFixed(1)},${py(f(x)).toFixed(1)}`;
  }).join(" ");

  const x1 = Math.max(0, xVal - 0.9);
  const x2 = Math.min(4, xVal + 0.9);
  const y1 = yVal + slope * (x1 - xVal);
  const y2 = yVal + slope * (x2 - xVal);

  const statusText =
    sign === "negative"
      ? t(
          `At t = ${xVal}, position f(${xVal}) = ${yVal} m and instantaneous slope f'(${xVal}) = ${slope} m/s (negative — curve is falling).`,
          `t = ${xVal} पर स्थिति f(${xVal}) = ${yVal} m और तात्कालिक ढाल f'(${xVal}) = ${slope} m/s (ऋणात्मक — वक्र नीचे जा रहा है)।`,
          `t = ${xVal} par position f(${xVal}) = ${yVal} m aur instantaneous slope f'(${xVal}) = ${slope} m/s (negative — curve neeche ja raha hai).`,
        )
      : sign === "positive"
        ? t(
            `At t = ${xVal}, position f(${xVal}) = ${yVal} m and instantaneous slope f'(${xVal}) = +${slope} m/s (positive — curve is rising).`,
            `t = ${xVal} पर स्थिति f(${xVal}) = ${yVal} m और तात्कालिक ढाल f'(${xVal}) = +${slope} m/s (धनात्मक — वक्र ऊपर जा रहा है)।`,
            `t = ${xVal} par position f(${xVal}) = ${yVal} m aur instantaneous slope f'(${xVal}) = +${slope} m/s (positive — curve upar ja raha hai).`,
          )
        : t(
            `At t = ${xVal}, position f(${xVal}) = ${yVal} m and instantaneous slope f'(${xVal}) = 0 m/s (zero — flat tangent at the turning point).`,
            `t = ${xVal} पर स्थिति f(${xVal}) = ${yVal} m और तात्कालिक ढाल f'(${xVal}) = 0 m/s (शून्य — मोड़ बिंदु पर क्षैतिज स्पर्श रेखा)।`,
            `t = ${xVal} par position f(${xVal}) = ${yVal} m aur instantaneous slope f'(${xVal}) = 0 m/s (zero — turning point par flat tangent).`,
          );

  return (
    <section
      className="sim-card"
      data-testid="sim-derivative"
      data-slope-sign={sign}
      aria-label={t("Interactive derivative practice curve", "इंटरैक्टिव अवकलज अभ्यास वक्र", "Interactive derivative practice curve")}
    >
      <div className="sim-head">
        <div>
          <span className="sim-kicker">
            {t("Teaching-only simulation · Practice curve f(t) = t² − 4t + 5", "केवल शिक्षण हेतु · अभ्यास वक्र f(t) = t² − 4t + 5", "Teaching-only simulation · Practice curve f(t) = t² − 4t + 5")}
          </span>
          <h3>{t("Move the point to see exact tangent slope", "बिंदु खिसकाएँ और सटीक स्पर्श ढाल देखें", "Point move karein aur exact tangent slope dekhein")}</h3>
        </div>
        <button type="button" className="sim-reset" onClick={() => setXVal(2)}>
          <RotateCcw size={14} aria-hidden="true" />
          {t("Reset", "रीसेट", "Reset")}
        </button>
      </div>

      <svg className="sim-svg" viewBox="0 0 380 176" role="img" aria-label={statusText}>
        {/* Grid */}
        {[0, 1, 2, 3, 4].map((x) => (
          <line key={`gx-${x}`} x1={px(x)} y1={24} x2={px(x)} y2={148} stroke="#e3ecef" strokeWidth="1" />
        ))}
        {[1, 2, 3, 4, 5].map((y) => (
          <line key={`gy-${y}`} x1={42} y1={py(y)} x2={354} y2={py(y)} stroke="#e3ecef" strokeWidth="1" />
        ))}
        {/* Axes */}
        <line x1="42" y1="148" x2="360" y2="148" stroke="#10243b" strokeWidth="1.8" />
        <line x1="42" y1="148" x2="42" y2="18" stroke="#10243b" strokeWidth="1.8" />
        {[0, 1, 2, 3, 4].map((x) => (
          <text key={`lx-${x}`} x={px(x)} y={165} textAnchor="middle" fill="#42566b" fontSize="11">
            {x}
          </text>
        ))}
        <text x="198" y="175" textAnchor="middle" fill="#42566b" fontSize="11" fontWeight="600">
          t (s)
        </text>
        {/* Curve */}
        <polyline points={curvePoints} fill="none" stroke="#087f78" strokeWidth="3" strokeLinecap="round" />
        {/* Tangent line */}
        <line
          x1={px(x1)}
          y1={py(y1)}
          x2={px(x2)}
          y2={py(y2)}
          stroke={sign === "negative" ? "#c24130" : sign === "positive" ? "#075b53" : "#5b4ec4"}
          strokeWidth="2.8"
          strokeDasharray="6 4"
        />
        {/* Active point */}
        <circle cx={px(xVal)} cy={py(yVal)} r="6" fill="#10243b" stroke="#fff" strokeWidth="2" />
      </svg>

      <div className="sim-controls">
        <label className="sim-slider sim-slider-full">
          <span>{`t = ${xVal} s · f(${xVal}) = ${yVal} m · f'(${xVal}) = ${slope > 0 ? `+${slope}` : slope} m/s`}</span>
          <input
            type="range"
            min={0}
            max={4}
            step={0.5}
            value={xVal}
            aria-label={t("Time t on practice curve", "अभ्यास वक्र पर समय t", "Practice curve par time t")}
            onChange={(e) => setXVal(Number(e.target.value))}
          />
        </label>
      </div>

      <div className="sim-presets" role="group" aria-label={t("Slope examples", "ढाल उदाहरण", "Slope examples")}>
        <button type="button" onClick={() => setXVal(1)}>
          {t("Negative (t = 1)", "ऋणात्मक (t = 1)", "Negative (t = 1)")}
        </button>
        <button type="button" onClick={() => setXVal(2)}>
          {t("Zero (t = 2)", "शून्य (t = 2)", "Zero (t = 2)")}
        </button>
        <button type="button" onClick={() => setXVal(3)}>
          {t("Positive (t = 3)", "धनात्मक (t = 3)", "Positive (t = 3)")}
        </button>
      </div>

      <p className="sim-status" aria-live="polite">{statusText}</p>
      <p className="sim-note">
        {t(
          "Practice curve f(t) = t² − 4t + 5 has exact derivative f'(t) = 2t − 4. Notice position f(t) and instantaneous slope f'(t) are distinct quantities.",
          "अभ्यास वक्र f(t) = t² − 4t + 5 का सटीक अवकलज f'(t) = 2t − 4 है। स्थिति f(t) और तात्कालिक ढाल f'(t) अलग राशियाँ हैं।",
          "Practice curve f(t) = t² − 4t + 5 ka exact derivative f'(t) = 2t − 4 hai. Position f(t) aur slope f'(t) alag quantities hain.",
        )}
      </p>
    </section>
  );
}
