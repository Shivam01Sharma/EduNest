export type Role = "admin" | "teacher" | "parent";
export type Me = { user_id: number; role: Role; full_name: string; email: string };
export type School = { id: number; name: string; city: string; is_demo: boolean };
export type ClassRow = { id: number; grade: number; section: string };
export type Student = {
  id: number;
  class_id: number;
  admission_no: string;
  roll_no: number;
  full_name: string;
};
export type Person = { id: number; full_name: string; email: string; role: Role; is_active: boolean };
export type Subject = { id: number; name: string };
export type Assignment = { teacher_id: number; class_id: number; subject_id: number };
export type ParentLink = { parent_id: number; student_id: number };
export type Mark = { student_id: number; day: string; status: "present" | "late" | "absent" };
export type Attendance = {
  summary: { present: number; late: number; absent: number; attended_percent: number | null };
  records: Mark[];
};
export type Result = {
  subject_id: number;
  exam_name: string;
  exam_date: string;
  marks: number;
  max_marks: number;
};
export type Slot = {
  subject_name: string;
  teacher_name: string;
  weekday: number;
  period: number;
  starts_at: string;
  ends_at: string;
};
export type Audience = "all" | "teachers" | "parents";
export type FullNotice = {
  id: number;
  title: string;
  body: string;
  audience: Audience;
  class_id: number | null;
  published_on: string;
  replaces_id: number | null;
};
export type IndexStatus = { notice_id: number; parts: number; replaced_by: number | null };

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

export type WallNotice = {
  title: string;
  published_on: string;
  sentences: { text: string; differs: boolean }[];
};
export type WallAnswer = { question: string; home: WallNotice | null; other: WallNotice | null };
export type WallAttack = { key: string; title: string; idea: string; layer: "API" | "Database" };
export type Wall = {
  home: School;
  other: School;
  questions: { key: string; text: string }[];
  attacks: WallAttack[];
};
export type WallResult = {
  key: string;
  blocked: boolean;
  asked_by: string;
  sent: string;
  status: number | null;
  reply: string;
  meaning: string;
  control: { asked_by: string; result: string };
};
