import { useEffect, useState } from "react";

import { matchSchemes } from "../api.js";
import { SECTORS } from "../sectors.js";

export default function Results({ answers, fields, onEdit, onReset }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    matchSchemes(answers)
      .then((result) => { if (!cancelled) setData(result); })
      .catch((err) => { if (!cancelled) setError(err.message); });
    return () => { cancelled = true; };
  }, [answers]);

  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="sub">Finding your schemes...</p>;

  const count = data.eligible.length;

  return (
    <section>
      <div className="eyebrow">{String(Object.keys(fields).length ? "Results" : "")}</div>
      <h1 className="title">
        {count} {count === 1 ? "scheme matches" : "schemes match"} you
      </h1>
      <p className="sub">Based on your answers. Please confirm details on the official website before applying.</p>

      <div className="cards">
        {data.eligible.map((scheme) => {
          const sector = SECTORS[scheme.sector] ?? { label: scheme.sector, cls: "agri" };
          return (
            <article className="card" key={scheme.id}>
              <span className={`tag tag-${sector.cls}`}>{sector.label}</span>
              <h3>{scheme.name}</h3>
              <p>{scheme.benefit}</p>
              <div className="docs">
                {scheme.documents.map((doc) => (
                  <span key={doc}>{doc}</span>
                ))}
              </div>
              {scheme.extra_conditions.length > 0 && (
                <ul className="notes">
                  {scheme.extra_conditions.map((c) => (
                    <li key={c}>{c}</li>
                  ))}
                </ul>
              )}
              <a className="source" href={scheme.source_url} target="_blank" rel="noreferrer">
                Official source {"\u2192"}
              </a>
            </article>
          );
        })}
      </div>

      {count === 0 && <p className="sub">No confirmed matches yet. Go back and add more details.</p>}

      {data.need_info.length > 0 && (
        <details className="more">
          <summary>{data.need_info.length} more schemes need extra details</summary>
          <ul>
            {data.need_info.map((s) => (
              <li key={s.id}>
                {s.name}: needs {s.missing.map((f) => fields[f]?.label ?? f).join(", ")}
              </li>
            ))}
          </ul>
        </details>
      )}

      {data.not_eligible.length > 0 && (
        <details className="more">
          <summary>{data.not_eligible.length} schemes you do not qualify for</summary>
          <ul>
            {data.not_eligible.map((s) => (
              <li key={s.name}>
                {s.name}: {s.reasons.join("; ")}
              </li>
            ))}
          </ul>
        </details>
      )}

      <div className="nav">
        <button type="button" className="ghost" onClick={onEdit}>
          Edit answers
        </button>
        <button type="button" className="ghost" onClick={onReset}>
          Start over
        </button>
      </div>
    </section>
  );
}