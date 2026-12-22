"use client";
import { useState } from "react";
import { Languages, Brain, ArrowRight, FlaskConical } from "lucide-react";
export default function Example() {
  const [reverse, set] = useState(false);
  return (
    <article className="panel example">
      <div className="flex items-center justify-between">
        <b className="flex gap-2 items-center">
          <FlaskConical size={19} /> BridgeCheck
        </b>
        <small>Illustrative example</small>
      </div>
      <div className="switch">
        {["Language gap", "Concept gap"].map((label, i) => (
          <button
            key={label}
            aria-pressed={reverse === !!i}
            onClick={() => set(!!i)}
          >
            {label}
          </button>
        ))}
      </div>
      <svg
        viewBox="0 0 400 146"
        role="img"
        aria-label="One flatbread split into two equal pieces"
      >
        <rect width="400" height="146" rx="16" fill="#fff9ed" />
        {[0, 1].map((i) => (
          <g key={i} transform={i ? "translate(400 146) rotate(180)" : ""}>
            <path
              d="M195 15 a58 58 0 0 0 0 116 Z"
              fill="#ffcf7e"
              stroke="#b66924"
              strokeWidth="3"
            />
            {[165, 180, 158, 172, 184].map((x, j) => (
              <circle
                key={x}
                cx={x}
                cy={40 + j * 16}
                r={(j % 3) + 2}
                fill="#bf732f"
              />
            ))}
          </g>
        ))}
        <text x="42" y="78" fill="#142b45">
          Mira
        </text>
        <text x="310" y="78" fill="#142b45">
          Asha
        </text>
      </svg>
      <div aria-live="polite">
        <div className="axis">
          <Brain />
          <div>
            <strong>Concept</strong>
            <p lang="hi">
              {reverse
                ? "दोनों को एक-एक पूरी रोटी मिलेगी।"
                : "एक रोटी बराबर बाँटने पर दोनों को आधी मिलेगी।"}
            </p>
          </div>
        </div>
        <div className="axis">
          <Languages />
          <div>
            <strong>English term</strong>
            <p>{reverse ? "Half" : "Double"}</p>
          </div>
        </div>
        <div className="suggest">
          {reverse ? "Revisit equal sharing" : "Practice the English term"}{" "}
          <ArrowRight size={16} />{" "}
          <b>{reverse ? "PersonaClass" : "TermBridge"}</b>
        </div>
      </div>
    </article>
  );
}
