"use client";

import { useId } from "react";
import type { Category } from "@/lib/annual-rates";

export function FilterPicker({ title, options, selected, onChange, defaultLabel, help }: {
  title: string; options: Category[]; selected: number[];
  onChange: (selected: number[]) => void; defaultLabel: string; help: string;
}) {
  const helpId = useId();
  const selectionLabel = selected.length === 0 ? defaultLabel : selected.length === 1 ?
    options.find((item) => item.id === selected[0])!.label : `${selected.length} opciones elegidas`;
  return (
    <details className="filter-picker">
      <summary><span>{title}</span><span className="filter-count">{selectionLabel}</span></summary>
      <fieldset>
        <legend>{title}: elige una o varias opciones</legend>
        <p id={helpId}>{help}</p>
        <div className="filter-options">
          {options.map((item) => (
            <label key={item.id}>
              <input type="checkbox" value={item.id} checked={selected.includes(item.id)}
                onChange={() => onChange(selected.includes(item.id) ? selected.filter((id) => id !== item.id) : [...selected, item.id])}
                aria-describedby={helpId} />
              <span>{item.label}</span>
            </label>
          ))}
        </div>
        <button className="text-button" type="button" onClick={() => onChange([])}>Quitar selección</button>
      </fieldset>
    </details>
  );
}
