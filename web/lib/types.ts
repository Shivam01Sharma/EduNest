export type Role = "admin" | "teacher" | "parent";
export type Me = { user_id: number; role: Role; full_name: string; email: string };
export type School = { id: number; name: string; city: string; is_demo: boolean };
export type ClassRow = { id: number; grade: number; section: string };
export type Student = { id: number; class_id: number; roll_no: number; full_name: string };

export type Notice = { id: number; title: string; body: string };
export type Source = {
  notice_id: number;
  title: string;
  published_on: string;
  quote: string;
  start: number;
  end: number;
};

export type Route = "notices" | "records" | "risk" | "clarify" | "refuse";
export type Outcome = "answer" | "not_found" | "clarify" | "refuse";
export type ToolUse = {
  tool: string;
  status: string;
  args: Record<string, unknown>;
  result: Record<string, unknown>;
};
export type SavedMessage = {
  question: string;
  answer: string;
  outcome: Outcome;
  created_at: string;
};

export type Trend = {
  points: { label: string; percent: number | null }[];
  direction: "rising" | "steady" | "falling" | null;
  change: number | null;
};
export type BellStudent = {
  student_id: number;
  full_name: string;
  roll_no: number;
  class_name: string;
  score: number;
  reasons: string[];
  absent_last_day: boolean;
  attendance: Trend;
  marks: Trend;
};
export type Bell = {
  classes: string[];
  students_scored: number;
  last_school_day: string | null;
  note: string | null;
  data_label: string | null;
  model_version: string | null;
  students: BellStudent[];
};
