import { useEffect, useRef } from "react";
import katex from "katex";
import "katex/dist/katex.min.css";

const formulas = new Set([
  String.raw`x(t)=t^2,\quad \frac{dx}{dt}=2t`,
  String.raw`v(3)=2(3)=+6\,\mathrm{m/s}`,
]);
export default function Equation({ math }: { math: string }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (box.current && formulas.has(math))
      katex.render(math, box.current, {
        displayMode: true,
        trust: false,
        strict: "error",
        maxExpand: 50,
        maxSize: 8,
        throwOnError: false,
      });
  }, [math]);
  return <div className="formula" ref={box} />;
}
