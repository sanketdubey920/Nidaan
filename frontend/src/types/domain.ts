export type BadgeVariant = "emerald" | "amber" | "red" | "slate" | "blue";

export interface ComplaintItem {
  complaint_id: string;
  department: string;
  district: string;
  category: string;
  submission_date: string;
  status: string;
  closure_type: string;
  location: string;
  text: string;
}

export interface RelatedComplaintPreview {
  complaint_id: string;
  submission_date: string;
  status: string;
  text: string;
}

export interface ComplaintDetail {
  complaint_id: string;
  description: string;
  category: string;
  department: string;
  district: string;
  location: string;
  submission_date: string;
  resolution_date: string | null;
  status: string;
  closure_type: string;
  closure_remarks: string;
  related_complaints: RelatedComplaintPreview[];
}

export interface IssueCaseRow {
  issue_id: string;
  title: string;
  department: string;
  district: string;
  location: string;
  related_complaints: number;
  distinct_complainants: number;
  priority: string;
  priority_score: number;
  status: string;
  symptom_loop: boolean;
  created_date: string;
}

export interface IssueCaseSummary {
  total: number;
  high_priority: number;
  under_investigation: number;
  resolved: number;
}

export interface IssueCaseResponse {
  summary: IssueCaseSummary;
  items: IssueCaseRow[];
}

export interface AlertItem {
  id: number;
  title: string;
  severity: string;
  location: string;
  department: string;
  service_category: string;
  complaint_increase_pct: number;
  related_issue_id: string | null;
  status: string;
  acknowledged_by: string | null;
  detection_date: string;
}
