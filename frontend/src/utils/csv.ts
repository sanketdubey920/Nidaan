const FORMULA_PREFIXES = ["=", "+", "-", "@", "\t", "\r"];

export function sanitizeCsvCell(value: string): string {
  const trimmed = value.trimStart();
  if (trimmed && FORMULA_PREFIXES.some((prefix) => trimmed.startsWith(prefix))) {
    return `'${value}`;
  }
  return value;
}

export function buildCsvContent(rows: Array<Record<string, unknown>>): string {
  if (rows.length === 0) return "";
  const headers = Object.keys(rows[0]);
  const formatCell = (raw: unknown): string => {
    const safe = sanitizeCsvCell(String(raw ?? ""));
    return `"${safe.replace(/"/g, '""')}"`;
  };
  return [
    headers.map((h) => formatCell(h)).join(","),
    ...rows.map((r) => headers.map((h) => formatCell(r[h])).join(",")),
  ].join("\n");
}

export function downloadCsvRows(
  filename: string,
  rows: Array<Record<string, unknown>>
): void {
  const csv = buildCsvContent(rows);
  if (!csv) return;
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
