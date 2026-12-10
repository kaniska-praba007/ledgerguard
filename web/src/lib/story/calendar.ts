import type { CalendarMarkKind, IsoDate, StorySnapshot } from "./types";

/** The date of one of the month's fixed marks (from the calendar data, never hard-coded). */
export function calendarDate(story: StorySnapshot, kind: CalendarMarkKind): IsoDate {
  const mark = story.calendar.marks.find((m) => m.kind === kind);
  if (!mark) throw new Error(`No ${kind} date in the ${story.calendar.period} calendar`);
  return mark.date;
}
