import { chipText } from "../chips.js";

export default function Panel({ config, mode, step, onStep, profile }) {
  const total = config.steps.length;

  const chips = Object.entries(profile)
    .filter(([name]) => config.fields[name])
    .map(([name, value]) => [name, chipText(value, config.fields[name])])
    .filter(([, text]) => text);

  return (
    <aside className="panel">
      <div className="logo">
        Yojana <b>Saathi</b>
      </div>

      {mode === "form" ? (
        <>
          <p className="tagline">Find the schemes made for you.</p>
          <ol className="steps">
            {config.steps.map((s, i) => (
              <li key={s.key}>
                <button
                  type="button"
                  className={`stp ${i < step ? "done" : i === step ? "act" : ""}`}
                  onClick={() => onStep(i)}
                >
                  <span className="dot">{i < step ? "\u2713" : i + 1}</span>
                  {s.title}
                </button>
              </li>
            ))}
            <li>
              <button type="button" className={`stp ${step >= total ? "act" : ""}`} onClick={() => onStep(total)}>
                <span className="dot">{"\u2605"}</span>
                Results
              </button>
            </li>
          </ol>
        </>
      ) : (
        <p className="tagline">Chat in Hindi, Hinglish or English.</p>
      )}

      <div className="answers">
        <div className="ph">{mode === "form" ? "Your answers" : "What I understood"}</div>
        <div className="chips">
          {chips.length === 0 && <span>Nothing yet</span>}
          {chips.map(([name, text]) => (
            <span key={name}>{text}</span>
          ))}
        </div>
      </div>
    </aside>
  );
}