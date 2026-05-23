export function titleCase(value: string): string {
  return value
    .replaceAll("_", " ")
    .replaceAll("-", " ")
    .replace(/\b\w/g, (match) => match.toUpperCase());
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "Unknown";
  return new Date(value).toLocaleString();
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "Unknown";
  return new Date(value).toLocaleDateString();
}

export function formatPercent(value: number | null | undefined): string {
  if (value == null) return "Unknown";
  return `${Math.round(value * 100)}%`;
}

export function confidenceLabel(value: number | null | undefined): string {
  if (value == null) return "Unknown";
  if (value >= 0.75) return "High";
  if (value >= 0.5) return "Medium";
  return "Low";
}

export function verdictTone(value: string | null | undefined):
  | "neutral"
  | "positive"
  | "warning"
  | "negative"
  | "info" {
  if (!value) return "neutral";
  if (["strong_fit", "worth_exploring", "ready_to_apply", "apply_now"].includes(value)) {
    return "positive";
  }
  if (["weak_fit", "needs_review", "resume_in_progress", "apply_with_reframing"].includes(value)) {
    return "warning";
  }
  if (["blocked", "skip", "archived"].includes(value)) {
    return "negative";
  }
  return "info";
}

export function compactText(value: string | null | undefined): string {
  return value ? value.replace(/[_-]/g, " ") : "Unknown";
}

export function queueStageLabel(value: string | null | undefined): string {
  if (!value) return "Review";
  const labels: Record<string, string> = {
    review: "Review",
    tailor: "Tailor",
    ready: "Ready",
    applied: "Applied",
    interviewing: "Interviewing",
    closed: "Closed"
  };
  return labels[value] ?? titleCase(value);
}
