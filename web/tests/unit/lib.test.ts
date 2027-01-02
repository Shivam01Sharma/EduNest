import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { shortDate } from "../../lib/dates.ts";
import { eventReader } from "../../lib/events.ts";
import { cut } from "../../lib/highlight.ts";
import { average, clock, minuteOf, minuteToday, readers, weekdayToday } from "../../lib/school.ts";

test("events survive being cut anywhere", () => {
  const stream = 'event: route\ndata: {"routes":["notices"]}\n\nevent: answer\ndata: {"text":"Haan. ₹50"}\n\n';
  for (let at = 0; at <= stream.length; at++) {
    const read = eventReader();
    const events = [...read(stream.slice(0, at)), ...read(stream.slice(at))];
    assert.deepEqual(events.map((event) => event.kind), ["route", "answer"]);
    assert.deepEqual(events[1]?.data, { text: "Haan. ₹50" });
  }
});

test("an unfinished event is not given back", () => {
  assert.deepEqual(eventReader()('event: answer\ndata: {"te'), []);
});

test("the sentence is cut by whole characters", () => {
  const body = "𝒜 note. Bring a cap. Thanks.";
  const source = { quote: "Bring a cap.", start: 8, end: 20 };
  assert.deepEqual(cut(body, source), { before: "𝒜 note. ", quote: "Bring a cap.", after: " Thanks." });
});

test("a changed notice is not highlighted", () => {
  assert.equal(cut("Something else now.", { quote: "Bring a cap.", start: 0, end: 12 }), null);
});

test("every saved quote is found in its notice", () => {
  const file = new URL("../../content/samples.json", import.meta.url);
  const { samples } = JSON.parse(readFileSync(file, "utf8"));
  for (const sample of samples) {
    for (const source of sample.sources) {
      const notice = sample.notices.find((one: { id: number }) => one.id === source.notice_id);
      assert.equal(cut(notice.body, source)?.quote, source.quote);
    }
  }
});

test("days are shown in Indian time", () => {
  assert.equal(shortDate("2026-12-31T19:00:00+00:00"), "1 Jan 2027");
  assert.equal(shortDate("2026-12-18"), "18 Dec 2026");
});

test("the weekday is the one in India", () => {
  assert.equal(weekdayToday(new Date("2027-01-03T19:00:00Z")), 1);
  assert.equal(weekdayToday(new Date("2027-01-03T12:00:00Z")), 7);
});

test("readers of a notice are named", () => {
  assert.equal(readers("all"), "Everyone");
  assert.equal(readers("parents", "9-A"), "Parents of 9-A");
});

test("the day's line uses the time of the schools", () => {
  assert.equal(minuteToday(new Date("2027-01-04T03:20:00Z")), 8 * 60 + 50);
  assert.equal(minuteToday(new Date("2027-01-03T18:30:00Z")), 0); // midnight, not 24:00
  assert.equal(minuteOf("13:05:00"), 785);
  assert.equal(clock("13:05:00"), "1:05");
});

test("an average leaves out what was not recorded", () => {
  assert.equal(average([80, null, 85.5]), 82.8);
  assert.equal(average([null]), null);
});
