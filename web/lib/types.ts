export type Role = "admin" | "teacher" | "parent";
export type Level = "principal" | "vice_principal";
export type Me = {
  user_id: number;
  role: Role;
  full_name: string;
  email: string | null;
  level: Level | null;
  login_name: string;
  must_change_password: boolean;
  is_fixed: boolean;
};
export type School = { id: number; name: string; city: string; is_demo: boolean; logo_version: number };
export type ClassRow = {
  id: number;
  grade: number;
  section: string;
  class_teacher_id: number | null;
  class_teacher: string | null;
};
export type Student = {
  id: number;
  class_id: number;
  admission_no: string;
  roll_no: number;
  full_name: string;
};
export type Person = {
  id: number;
  full_name: string;
  email: string | null;
  login_name: string;
  role: Role;
  level: Level | null;
  is_active: boolean;
  must_change_password: boolean;
  is_fixed: boolean;
};
/** A student as the admin sees it, also when the ID is switched off. */
export type StudentRow = Student & { login_name: string; is_active: boolean };
export type IdUse = { staff_used: number; staff_limit: number; student_used: number; student_limit: number };
export type PersonKind = Role | "student";
export type IdSlip = { id: number; kind: PersonKind; full_name: string; login_name: string; starting_password: string | null };
export type ImportResult = {
  columns: string[];
  rows: { line: number; cells: string[]; error: string | null }[];
  problem: string | null;
  saved: boolean;
  slips: IdSlip[];
};
export type Subject = { id: number; code: string; name: string; department_id: number | null };
export type Department = { id: number; name: string; head_id: number | null };
export type ClassTeachers = {
  class_teacher: string | null;
  subjects: { subject_id: number; subject_name: string; teacher_id: number; teacher_name: string }[];
};
export type Period = { period: number; starts_at: string; ends_at: string };
export type Settings = { academic_year: string; week_days: number; logo_version: number; periods: Period[] };
export type SetupCounts = { classes: number; subjects: number; teachers: number; students: number; lessons: number };
export type Lesson = { class_id: number; subject_id: number; teacher_id: number; weekday: number; period: number };
export type Substitution = {
  id: number;
  day: string;
  period: number;
  class_id: number;
  subject_id: number;
  absent_id: number;
  substitute_id: number;
};
export type Change = { id: number; at: string; user_id: number; who: string; role: Role; kind: string; what: string };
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

/** What a server action gives back: the data, or a sentence that says what went wrong. */
export type Done<T = null> = { data: T; problem?: undefined } | { problem: string; data?: undefined };
