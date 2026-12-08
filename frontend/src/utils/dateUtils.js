// Times travel to/from the API as ISO strings in UTC; everything shown to people is local time.

const DATE_FORMAT = new Intl.DateTimeFormat(undefined, { day: "numeric", month: "short", year: "numeric" });
const DAY_FORMAT = new Intl.DateTimeFormat(undefined, { weekday: "short", day: "numeric", month: "short" });
const LONG_DAY_FORMAT = new Intl.DateTimeFormat(undefined, {
  weekday: "long",
  day: "numeric",
  month: "long",
  year: "numeric",
});
const TIME_FORMAT = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" });
const DATE_TIME_FORMAT = new Intl.DateTimeFormat(undefined, {
  day: "numeric",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

const MINUTES_PER_DAY = 24 * 60;

/** "8 Dec 2026" in the user's locale. */
export const formatDate = (iso) => (iso ? DATE_FORMAT.format(new Date(iso)) : "");

/** "Tue, 8 Dec". */
export const formatDay = (iso) => (iso ? DAY_FORMAT.format(new Date(iso)) : "");

/** "Tuesday, 8 December 2026". */
export const formatLongDay = (iso) => (iso ? LONG_DAY_FORMAT.format(new Date(iso)) : "");

/** "14:30" (or "2:30 PM", depending on locale). */
export const formatTime = (iso) => (iso ? TIME_FORMAT.format(new Date(iso)) : "");

/** "8 Dec 2026, 14:30". */
export const formatDateTime = (iso) => (iso ? DATE_TIME_FORMAT.format(new Date(iso)) : "");

/** "14:00 – 15:30", adding the end date when the booking runs past midnight. */
export function formatTimeRange(startIso, endIso) {
  const start = new Date(startIso);
  const end = new Date(endIso);
  const sameDay = minutesSinceDayStart(start, end) <= MINUTES_PER_DAY;
  return `${formatTime(start)} – ${sameDay ? formatTime(end) : formatDateTime(end)}`;
}

/** Duration as "1h 30m". */
export function formatDuration(startIso, endIso) {
  const minutes = Math.round((new Date(endIso) - new Date(startIso)) / 60000);
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return [h && `${h}h`, m && `${m}m`].filter(Boolean).join(" ") || "0m";
}

/** Local "YYYY-MM-DD" for <input type="date">. */
export function toDateInput(date) {
  const d = new Date(date);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

/** Local midnight of a "YYYY-MM-DD" string. */
export function startOfDay(dateInput) {
  const [y, m, d] = dateInput.split("-").map(Number);
  return new Date(y, m - 1, d);
}

/** Local Date for a day ("YYYY-MM-DD") plus minutes after midnight (1440 = next midnight). */
export const atMinutes = (dateInput, minutes) => {
  const day = startOfDay(dateInput);
  day.setMinutes(minutes);
  return day;
};

/** Minutes between the local midnight of `dayDate` and `date`. */
export function minutesSinceDayStart(dayDate, date) {
  const midnight = new Date(dayDate);
  midnight.setHours(0, 0, 0, 0);
  return Math.round((new Date(date) - midnight) / 60000);
}

/** "08:15" label for minutes after midnight. */
export function minutesLabel(minutes) {
  return formatTime(new Date(2000, 0, 1, 0, minutes));
}

export const addDays = (date, days) => {
  const d = new Date(date);
  d.setDate(d.getDate() + days);
  return d;
};

/** Initials for avatars: "Jane Doe" -> "JD". */
export const initials = (name = "") =>
  name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
