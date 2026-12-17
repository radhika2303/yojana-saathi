import ChildrenField from "./ChildrenField.jsx";

export default function Field({ name, field, value, onChange }) {
  const id = `field-${name}`;

  return (
    <div className="field">
      <label className="label" htmlFor={field.kind === "number" || field.kind === "select" ? id : undefined}>
        {field.label}
      </label>
      {field.help && <p className="help">{field.help}</p>}

      {field.kind === "number" && (
        <input
          id={id}
          className="input"
          type="number"
          inputMode="numeric"
          min={field.min}
          max={field.max}
          placeholder={field.placeholder}
          value={value ?? ""}
          onChange={(e) => onChange(e.target.value === "" ? undefined : Number(e.target.value))}
        />
      )}

      {field.kind === "select" && (
        <select
          id={id}
          className="input"
          value={value ?? ""}
          onChange={(e) => onChange(e.target.value || undefined)}
        >
          <option value="">Select</option>
          {field.options.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
      )}

      {field.kind === "choice" && (
        <div className="pills" role="group" aria-label={field.label}>
          {field.options.map((o) => (
            <button
              type="button"
              key={String(o.value)}
              className={`pill ${value === o.value ? "on" : ""}`}
              aria-pressed={value === o.value}
              onClick={() => onChange(value === o.value ? undefined : o.value)}
            >
              {o.label}
            </button>
          ))}
        </div>
      )}

      {field.kind === "children" && <ChildrenField value={value} onChange={onChange} max={field.max} />}
    </div>
  );
}