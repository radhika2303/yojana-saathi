export function chipText(value, field) {
  if (field.kind === "number") {
    const formatted = Number(value).toLocaleString("en-IN");
    return `${field.chip_prefix ?? ""}${formatted}${field.chip_suffix ?? ""}`;
  }
  const option = field.options.find((o) => o.value === value);
  return option ? (option.chip ?? option.label) : String(value);
}