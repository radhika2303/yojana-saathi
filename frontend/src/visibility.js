// Should this question be shown, given the answers so far?
// Mirrors is_visible() in mvp/wizard_logic.py. Keep the two in sync.
export function isVisible(field, answers) {
  const rule = field.show_if;
  if (!rule) return true;

  const value = answers[rule.field];
  if (rule.in) return rule.in.includes(value);
  if (rule.not_in) return value === undefined || !rule.not_in.includes(value);
  if ("equals" in rule) return value === rule.equals;
  return true;
}