import { shortDate } from "@/lib/dates";
import type { ToolUse } from "@/lib/types";

type Row = [label: string, value: string];
type Table = { head: string[]; rows: string[][] };
type View = { title: string; rows?: Row[]; table?: Table; list?: string[]; note?: string };

type Person = { name: string; class_name: string };
type Risk = { score: number; flagged: boolean; signals: string[]; note: string };

const SHOWN = 8;

/** Turns the raw record behind an answer into something a person can check. */
function view(use: ToolUse): View | null {
  if (use.status !== "found" || use.tool === "search_notices") return null;
  const data = use.result;
  const person = data.student as Person | undefined;
  const place = data.class as { class_name: string } | undefined;
  const who = person ? `${person.name}, ${person.class_name}` : `Class ${place?.class_name}`;
  switch (use.tool) {
    case "attendance":
      return {
        title: `Attendance · ${who}`,
        rows: [
          ["Attended", `${data.attended_percent}%`],
          ["Present", `${data.days_present} days`],
          ["Late", `${data.days_late} days`],
          ["Absent", `${data.days_absent} days`],
          ["School days", `${data.school_days}`],
          ["Period", `${shortDate(String(data.first_day))} to ${shortDate(String(data.last_day))}`],
        ],
      };
    case "results": {
      const rows = data.results as {
        exam: string;
        subject: string;
        marks: number;
        max_marks: number;
      }[];
      return {
        title: `Results · ${who}`,
        table: {
          head: ["Exam", "Subject", "Marks"],
          rows: rows.map((row) => [row.exam, row.subject, `${row.marks}/${row.max_marks}`]),
        },
      };
    }
    case "timetable": {
      const rows = data.lessons as Record<string, string>[];
      return {
        title: `Timetable · ${who}`,
        table: {
          head: ["Day", "Time", "Subject", "Teacher"],
          rows: rows.map((row) => [row.weekday, row.starts_at, row.subject, row.teacher].map(String)),
        },
      };
    }
    case "class_attendance": {
      const names = (key: string) =>
        (data[key] as { name: string }[]).map((one) => one.name).join(", ") || "Nobody";
      return {
        title: `Class register · ${who}`,
        rows: [
          ["Day", shortDate(String(data.day))],
          ["Absent", names("absent")],
          ["Late", names("late")],
        ],
      };
    }
    case "student_risk": {
      const risk = data as unknown as Risk;
      return {
        title: `Risk signals · ${who}`,
        rows: [
          ["Score", `${risk.score.toFixed(2)} of 1`],
          ["Flagged", risk.flagged ? "Yes" : "No"],
        ],
        list: risk.signals,
        note: risk.note,
      };
    }
    case "class_risk": {
      const rows = data.highest_first as { name: string; score: number; flagged: boolean }[];
      return {
        title: `Risk signals · ${who}`,
        table: {
          head: ["Student", "Score", "Flagged"],
          rows: rows.map((row) => [row.name, row.score.toFixed(2), row.flagged ? "Yes" : "No"]),
        },
        note: String(data.note),
      };
    }
    default:
      return null;
  }
}

function Rows({ table, from, to }: { table: Table; from: number; to?: number }) {
  return (
    <table className="w-full text-left text-sm">
      <thead className={from ? "sr-only" : ""}>
        <tr className="border-b border-edge">
          {table.head.map((name) => (
            <th key={name} scope="col" className="py-2 pr-3 font-medium text-soft">
              {name}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {table.rows.slice(from, to).map((row, at) => (
          <tr key={at} className="border-b border-rule">
            {row.map((cell, n) => (
              <td key={n} className={`py-2 pr-3 ${/^[\d.:]/.test(cell) ? "font-mono" : ""}`}>
                {cell}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function RecordCard({ use, open = false }: { use: ToolUse; open?: boolean }) {
  const found = view(use);
  if (!found) return null;
  const { title, rows, table, list, note } = found;
  return (
    <details open={open} className="border-y border-rule">
      <summary className="min-h-11 py-2.5 text-sm font-medium marker:text-edge">{title}</summary>
      <div className="pb-4">
        {rows && (
          <dl className="grid grid-cols-2 gap-x-6 sm:grid-cols-3">
            {rows.map(([label, value]) => (
              <div key={label} className="border-t border-rule py-2">
                <dt className="text-xs text-soft">{label}</dt>
                <dd className="mt-0.5 font-mono text-sm">{value}</dd>
              </div>
            ))}
          </dl>
        )}
        {table && <Rows table={table} from={0} to={SHOWN} />}
        {table && table.rows.length > SHOWN && (
          <details>
            <summary className="min-h-11 py-3 text-sm text-soft">
              Show the other {table.rows.length - SHOWN}
            </summary>
            <Rows table={table} from={SHOWN} />
          </details>
        )}
        {list && list.length > 0 && (
          <ul className="mt-3 list-disc space-y-1 pl-5 text-sm marker:text-brick">
            {list.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        )}
        {note && <p className="mt-3 text-sm text-soft">{note}</p>}
      </div>
    </details>
  );
}
