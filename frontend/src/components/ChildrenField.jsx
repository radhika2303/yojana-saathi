const GENDERS = [
  { value: "female", label: "Girl" },
  { value: "male", label: "Boy" },
];

export default function ChildrenField({ value = [], onChange, max = 6 }) {
  function update(index, patch) {
    onChange(value.map((child, i) => (i === index ? { ...child, ...patch } : child)));
  }

  function remove(index) {
    const next = value.filter((_, i) => i !== index);
    onChange(next.length ? next : undefined);
  }

  return (
    <div className="children">
      {value.map((child, index) => (
        <div className="child-row" key={index}>
          <div className="pills" role="group" aria-label={`Child ${index + 1} gender`}>
            {GENDERS.map((g) => (
              <button
                type="button"
                key={g.value}
                className={`pill ${child.gender === g.value ? "on" : ""}`}
                aria-pressed={child.gender === g.value}
                onClick={() => update(index, { gender: child.gender === g.value ? undefined : g.value })}
              >
                {g.label}
              </button>
            ))}
          </div>
          <input
            className="input age"
            type="number"
            inputMode="numeric"
            min={0}
            max={17}
            placeholder="Age"
            aria-label={`Child ${index + 1} age`}
            value={child.age ?? ""}
            onChange={(e) => update(index, { age: e.target.value === "" ? undefined : Number(e.target.value) })}
          />
          <button type="button" className="remove" onClick={() => remove(index)}>
            Remove
          </button>
        </div>
      ))}

      {value.length < max && (
        <button type="button" className="add-child" onClick={() => onChange([...value, {}])}>
          + Add a child
        </button>
      )}
    </div>
  );
}