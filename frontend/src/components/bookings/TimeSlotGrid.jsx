import { useMemo } from "react";

import { minutesLabel, minutesSinceDayStart, startOfDay } from "../../utils/dateUtils";

const DAY_MINUTES = 24 * 60;

/**
 * One day of a resource split into slots: free, busy (someone else / your other bookings),
 * selected, or in the past. Click a free slot to start a selection, then click a later slot
 * to extend it (the range must not cross a busy slot).
 *
 * busy: BusySlot[] from the availability endpoint
 * selection: { start, end } in minutes after midnight, or null
 * ignoreBookingId: the booking being edited (its own slots count as free)
 */
export default function TimeSlotGrid({
  date,
  busy,
  slotMinutes,
  selection,
  onSelect,
  ignoreBookingId,
  showFullDay,
  disabled,
}) {
  const dayStart = useMemo(() => startOfDay(date), [date]);

  // For each slot: null if free, otherwise the busy interval covering it.
  const slots = useMemo(() => {
    const count = DAY_MINUTES / slotMinutes;
    const result = new Array(count).fill(null);
    for (const b of busy) {
      if (ignoreBookingId && b.booking_id === ignoreBookingId) continue;
      const from = Math.max(0, minutesSinceDayStart(dayStart, b.start_time));
      const to = Math.min(DAY_MINUTES, minutesSinceDayStart(dayStart, b.end_time));
      for (let m = from - (from % slotMinutes); m < to; m += slotMinutes) {
        if (m >= 0 && m < DAY_MINUTES) result[m / slotMinutes] = b;
      }
    }
    return result;
  }, [busy, dayStart, slotMinutes, ignoreBookingId]);

  const nowMinutes = minutesSinceDayStart(dayStart, new Date());
  const isPast = (m) => m < nowMinutes;
  const isFree = (m) => !slots[m / slotMinutes] && !isPast(m);
  const rangeFree = (from, to) => {
    for (let m = from; m < to; m += slotMinutes) if (!isFree(m)) return false;
    return true;
  };

  const handleClick = (m) => {
    if (disabled || !isFree(m)) return;
    // A click after the current selection extends it (if nothing is booked in between);
    // any other click starts a new one-slot selection.
    const extendTo = m + slotMinutes;
    if (selection && extendTo > selection.end && rangeFree(selection.start, extendTo)) {
      onSelect({ start: selection.start, end: extendTo });
    } else {
      onSelect({ start: m, end: extendTo });
    }
  };

  const firstHour = showFullDay ? 0 : 6;
  const lastHour = showFullDay ? 24 : 23;
  const hours = [];
  for (let h = firstHour; h < lastHour; h += 1) hours.push(h);

  return (
    <div className={`slot-grid ${disabled ? "is-disabled" : ""}`} role="grid" aria-label="Time slots">
      {hours.map((h) => (
        <div className="slot-row" role="row" key={h}>
          <span className="slot-hour">{minutesLabel(h * 60)}</span>
          {Array.from({ length: 60 / slotMinutes }, (_, i) => {
            const m = h * 60 + i * slotMinutes;
            const b = slots[m / slotMinutes];
            const selected = selection && m >= selection.start && m < selection.end;
            const state = selected
              ? "selected"
              : b
                ? b.is_mine
                  ? "mine"
                  : "busy"
                : isPast(m)
                  ? "past"
                  : "free";
            const label = `${minutesLabel(m)} – ${minutesLabel(m + slotMinutes)}: ${
              b
                ? b.title
                  ? `booked (${b.title})`
                  : "booked"
                : isPast(m)
                  ? "past"
                  : selected
                    ? "selected"
                    : "free"
            }`;
            return (
              <button
                type="button"
                role="gridcell"
                key={m}
                className={`slot slot-${state}`}
                onClick={() => handleClick(m)}
                disabled={disabled || (!selected && state !== "free")}
                title={b?.booked_by ? `${label} by ${b.booked_by}` : label}
                aria-label={label}
                aria-selected={selected || undefined}
              />
            );
          })}
        </div>
      ))}
    </div>
  );
}
