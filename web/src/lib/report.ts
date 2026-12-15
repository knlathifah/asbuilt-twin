import report from "../../public/data/run_report.json";

export type RunReport = {
  sources: string[];
  features_total: number;
  features_published: number;
  features_quarantined: number;
  error_rate: number;
  max_error_rate: number;
  passed: boolean;
  published_by_class: Record<string, number>;
  issues_by_rule: Record<string, number>;
  issues_by_severity: Partial<Record<"error" | "warning", number>>;
  layers: string[];
};

export const runReport = report as RunReport;

export const ruleLabels: Record<string, { label: string; detail: string }> = {
  missing_attribute: { label: "Missing attribute", detail: "A required block attribute is empty" },
  domain: { label: "Domain violation", detail: "Value outside the coded domain" },
  range: { label: "Range violation", detail: "Number outside the allowed range" },
  duplicate_id: { label: "Duplicate asset ID", detail: "Same ID on more than one asset" },
  outside_extent: { label: "Outside site", detail: "Block inserted far from the site, usually a base-point error" },
  dangle: { label: "Dangle", detail: "Pipe end touches nothing within 0.5 m" },
  unmapped_layer: { label: "Unmapped layer", detail: "CAD layer with no mapping rule, skipped" },
  type_mismatch: { label: "Type mismatch", detail: "Text where a number was expected" },
  geometry_type: { label: "Wrong geometry", detail: "Entity type does not fit the target layer" },
};
