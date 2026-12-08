"use client";

import { useEffect, useId, useRef, useState } from "react";
import type { PointerEvent } from "react";
import { lineSegments } from "@/lib/annual-rates";
import { chartScale, axisLabel, annotationIndex } from "@/lib/annual-chart";
import type { PlottedSeries, ChartUnit, MethodologyAnnotation } from "@/lib/annual-chart";

type Props = {
  series: PlottedSeries[];
  years: number[];
  year: number;
  onYearChange: (year: number) => void;
  highlightedId: string | null;
  description: string;
  title: string;
  axisTitle: string;
  axisDescription: string;
  unit: ChartUnit;
  annotation?: MethodologyAnnotation;
};

export function LineMarker({ x, y, shape, size = 4 }: { x: number; y: number; shape: number; size?: number }) {
  if (shape === 1) return <rect x={x - size} y={y - size} width={size * 2} height={size * 2} />;
  if (shape === 2) return <path d={`M${x},${y - size - 1} L${x + size + 1},${y + size} L${x - size - 1},${y + size} Z`} />;
  return <circle cx={x} cy={y} r={size} />;
}

export function AnnualChart({ series, years, year, onYearChange, highlightedId, description, title, axisTitle, axisDescription, unit, annotation }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(840);
  const titleId = useId();
  const descriptionId = useId();
  useEffect(() => {
    const element = container.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => {
      setWidth(Math.max(260, Math.round(entry.contentRect.width)));
    });
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const height = 350;
  const left = unit === "percent" ? 48 : unit === "count" || unit === "per100000" || unit === "change" ? 96 : unit === "euros" ? 88 : 76;
  const right = width - 16;
  const top = 34;
  const bottom = height - 36;
  const { ceiling, ticks, floor = 0 } = chartScale(series.flatMap((item) => item.values), unit);
  const x = (index: number) => left + index * (right - left) / (years.length - 1);
  const y = (value: number) => bottom - (value - floor) / (ceiling - floor) * (bottom - top);
  const activeIndex = years.indexOf(year);
  const baseIndex = annotationIndex(years, annotation);

  function inspectYear(event: PointerEvent<SVGSVGElement>) {
    const bounds = event.currentTarget.getBoundingClientRect();
    const position = (event.clientX - bounds.left) / bounds.width * width;
    if (position < left || position > right) return;
    const index = Math.min(years.length - 1, Math.max(0,
      Math.round((position - left) / (right - left) * (years.length - 1))));
    onYearChange(years[index]);
  }

  // Keep the references supplied by each dashboard visible while highlighting.
  const drawOrder = [...series].sort((a, b) => {
    const priority = (item: PlottedSeries) => item.id === highlightedId ? 2 : item.isReference ? 1 : 0;
    return priority(a) - priority(b);
  });

  return (
    <div ref={container} className="chart-frame">
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-labelledby={`${titleId} ${descriptionId}`}
        onPointerMove={(event) => { if (event.pointerType === "mouse") inspectYear(event); }}
        onPointerDown={inspectYear}>
        <title id={titleId}>{`${title} anual, ${years[0]}–${years.at(-1)}`}</title>
        <desc id={descriptionId}>
          {description}. {series.map((item) => item.label).join(", ")}.
          Eje horizontal: años. Eje vertical: {axisDescription}, {floor < 0 ? "con valores negativos y una referencia en cero" : "desde cero"}.
          Usa el selector de año y la tabla para consultar los valores exactos.
        </desc>
        <g aria-hidden="true">
          <text className="chart-unit" x={left} y={16}>{axisTitle}</text>
          {ticks.map((tick) => (
            <g key={tick}>
              <line x1={left} x2={right} y1={y(tick)} y2={y(tick)} className="chart-gridline" />
              {tick === 0 && floor < 0 && <line x1={left} x2={right} y1={y(0)} y2={y(0)} stroke="currentColor" strokeWidth={1.5} />}
              <text x={left - 10} y={y(tick) + 4} textAnchor="end" className="chart-tick">{axisLabel(tick, unit)}</text>
            </g>
          ))}
          {years.map((item, index) => (width >= 560 || index % 2 === 0 || index === years.length - 1) && (
            <text key={item} x={x(index)} y={bottom + 25} textAnchor="middle" className="chart-tick">{item}</text>
          ))}
          {baseIndex > 0 && <line x1={x(baseIndex - 0.5)} x2={x(baseIndex - 0.5)} y1={top} y2={bottom} className="chart-base-line" />}
          <line x1={x(activeIndex)} x2={x(activeIndex)} y1={top} y2={bottom} className="chart-cursor" />
          {drawOrder.map((item) => {
            const style = item.style;
            const prominent = highlightedId === null || item.id === highlightedId || item.isReference;
            return (
              <g key={item.id} opacity={prominent ? 1 : 0.2}>
                {lineSegments(item.values, item.breakBefore).map((segment) => (
                  <polyline key={segment[0].index} fill="none" stroke={style.color}
                    strokeWidth={item.id === highlightedId ? 4.5 : item.isReference ? 3.5 : 3.2}
                    strokeDasharray={style.dash} strokeLinejoin="round" strokeLinecap="round"
                    points={segment.map((point) => `${x(point.index)},${y(point.value)}`).join(" ")} />
                ))}
                <g fill={style.color} stroke="white" strokeWidth={1}>
                  {item.values.map((value, index) => value !== null && (
                    <LineMarker key={years[index]} x={x(index)} y={y(value)} shape={style.marker}
                      size={index === activeIndex ? 5.5 : 3.5} />
                  ))}
                </g>
              </g>
            );
          })}
        </g>
      </svg>
    </div>
  );
}
