import type { BadgeVariant } from "../types/domain";

export function closureBadgeVariant(closureType: string, status: string): BadgeVariant {
  if (closureType === "FORCE_CLOSED") {
    return "red";
  }
  if (status === "OPEN") {
    return "amber";
  }
  return "emerald";
}

export function priorityBadgeVariant(priority: string): BadgeVariant {
  if (priority === "Critical") {
    return "red";
  }
  if (priority === "High") {
    return "amber";
  }
  return "emerald";
}

export function severityBadgeVariant(severity: string): BadgeVariant {
  if (severity === "Critical") {
    return "red";
  }
  if (severity === "High") {
    return "amber";
  }
  return "blue";
}
