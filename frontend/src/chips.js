// Short text for the "Your answers" chips. Returns null when there is nothing to show.
export function chipText(value, field) {
  if (field.kind === "children") {
    return value.length ? `${value.length} ${value.length === 1 ? "child" : "children"}` : null;
  }
  if (field.kind === "number") {
    const formatted = Number(value).toLocaleString("en-IN");
    return `${field.chip_prefix ?? ""}${formatted}${field.chip_suffix ?? ""}`;
  }
  const option = field.options.find((o) => o.value === value);
  return option ? (option.chip ?? option.label) : String(value);
}