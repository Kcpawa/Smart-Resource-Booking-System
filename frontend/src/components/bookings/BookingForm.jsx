import { useEffect, useMemo, useState } from "react";

import { resourceApi } from "../../api/resourceApi";
import { BOOKING_RULES } from "../../utils/constants";
import {
  addDays,
  atMinutes,
  formatDuration,
  formatLongDay,
  minutesLabel,
  minutesSinceDayStart,
  startOfDay,
  toDateInput,
} from "../../utils/dateUtils";
import { fieldErrorsFromApi, validateBooking } from "../../utils/validators";
import Button from "../common/Button";
import ErrorMessage from "../common/ErrorMessage";
import Icon from "../common/Icon";
import Loader from "../common/Loader";
import TimeSlotGrid from "./TimeSlotGrid";

const SLOT = BOOKING_RULES.SLOT_MINUTES;
const DAY = 24 * 60;
const TIME_OPTIONS = Array.from({ length: DAY / SLOT + 1 }, (_, i) => i * SLOT); // 00:00 ... 24:00

/** The next free-looking default: the upcoming whole hour, for one hour. */
function defaultTimes() {
  const now = new Date();
  const next = new Date(now);
  next.setMinutes(0, 0, 0);
  next.setHours(now.getHours() + 1);
  const date = toDateInput(next);
  const start = minutesSinceDayStart(startOfDay(date), next);
  return { date, start, end: Math.min(start + 60, DAY) };
}

function initialValues(booking, resourceId) {
  if (!booking) {
    return { resourceId: resourceId ? String(resourceId) : "", title: "", notes: "", ...defaultTimes() };
  }
  const date = toDateInput(booking.start_time);
  const dayStart = startOfDay(date);
  return {
    resourceId: String(booking.resource.id),
    title: booking.title,
    notes: booking.notes ?? "",
    date,
    start: minutesSinceDayStart(dayStart, booking.start_time),
    end: Math.min(minutesSinceDayStart(dayStart, booking.end_time), DAY),
  };
}

/**
 * Create / edit a booking. Shows the selected day's schedule for the chosen resource so
 * people can see free and booked slots before submitting.
 * `onSubmit(payload)` must return a promise; for edits the payload only holds changed fields.
 */
export default function BookingForm({ booking, initialResourceId, onSubmit, onCancel }) {
  const isEdit = Boolean(booking);
  const [values, setValues] = useState(() => initialValues(booking, initialResourceId));
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [showFullDay, setShowFullDay] = useState(false);

  // ---------------------------------------------------------------- resources
  const [resources, setResources] = useState([]);
  const [resourcesError, setResourcesError] = useState(null);
  useEffect(() => {
    let active = true;
    resourceApi
      .list({ status: "ACTIVE", page_size: 100, sort_by: "name" })
      .then((page) => {
        if (!active) return;
        let items = page.items;
        // Keep the booked resource selectable when editing, even if it is no longer active.
        if (booking && !items.some((r) => r.id === booking.resource.id)) items = [booking.resource, ...items];
        setResources(items);
      })
      .catch((err) => active && setResourcesError(err));
    return () => {
      active = false;
    };
  }, [booking]);

  // ------------------------------------------------------------- availability
  const [availability, setAvailability] = useState(null);
  const [availabilityError, setAvailabilityError] = useState(null);
  const [availabilityKey, setAvailabilityKey] = useState(0);
  useEffect(() => {
    if (!values.resourceId || !values.date) return undefined;
    let active = true;
    const dayStart = startOfDay(values.date);
    setAvailability(null);
    setAvailabilityError(null);
    resourceApi
      .availability(values.resourceId, dayStart, addDays(dayStart, 1))
      .then((data) => active && setAvailability(data))
      .catch((err) => active && setAvailabilityError(err));
    return () => {
      active = false;
    };
  }, [values.resourceId, values.date, availabilityKey]);

  const selectedResource = resources.find((r) => String(r.id) === values.resourceId);

  // Conflict with something already booked? (Shown live; the server re-checks on submit.)
  const clash = useMemo(() => {
    if (!availability) return null;
    const start = atMinutes(values.date, values.start);
    const end = atMinutes(values.date, values.end);
    return availability.busy.find(
      (b) => b.booking_id !== booking?.id && new Date(b.start_time) < end && new Date(b.end_time) > start
    );
  }, [availability, values.date, values.start, values.end, booking]);

  // ------------------------------------------------------------------ editing
  const update = (patch) => {
    setValues((v) => ({ ...v, ...patch }));
    setErrors((errs) => {
      const next = { ...errs };
      Object.keys(patch).forEach((k) => delete next[k === "resourceId" ? "resource_id" : k]);
      if ("start" in patch || "end" in patch || "date" in patch) delete next.time;
      return next;
    });
  };

  const setStart = (start) => {
    // Keep the same duration when moving the start, clamped to the end of the day.
    const duration = Math.max(values.end - values.start, SLOT);
    update({ start, end: Math.min(start + duration, DAY) });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);
    const start = atMinutes(values.date, values.start);
    const end = atMinutes(values.date, values.end);

    const clientErrors = validateBooking(
      { resourceId: values.resourceId, title: values.title, notes: values.notes, start, end },
      BOOKING_RULES
    );
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    const full = {
      resource_id: Number(values.resourceId),
      title: values.title.trim(),
      notes: values.notes.trim() || null,
      start_time: start.toISOString(),
      end_time: end.toISOString(),
    };
    let payload = full;
    if (isEdit) {
      const same = (field) =>
        field.endsWith("_time")
          ? new Date(full[field]).getTime() === new Date(booking[field]).getTime()
          : field === "resource_id"
            ? full.resource_id === booking.resource.id
            : full[field] === (booking[field] ?? null);
      payload = Object.fromEntries(Object.entries(full).filter(([field]) => !same(field)));
      payload.version = booking.version;
    }

    setSubmitting(true);
    try {
      await onSubmit(payload);
    } catch (err) {
      if (
        err.code === "BOOKING_OVERLAP" ||
        err.code === "BOOKING_IN_PAST" ||
        err.code === "SLOT_MISALIGNED"
      ) {
        setErrors({ time: err.message });
        setAvailabilityKey((k) => k + 1);
      } else if (err.code === "INVALID_DURATION" || err.code === "BOOKING_TOO_FAR_AHEAD") {
        setErrors({ time: err.message });
      } else if (err.code === "RESOURCE_UNAVAILABLE" || err.code === "RESOURCE_NOT_FOUND") {
        setErrors({ resource_id: err.message });
      } else {
        const apiErrors = fieldErrorsFromApi(err);
        if (apiErrors.start_time || apiErrors.end_time)
          apiErrors.time = apiErrors.start_time ?? apiErrors.end_time;
        if (Object.keys(apiErrors).length) setErrors(apiErrors);
        else setFormError(err);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const today = toDateInput(new Date());
  const maxDate = toDateInput(addDays(new Date(), BOOKING_RULES.MAX_ADVANCE_DAYS));
  const endOptions = TIME_OPTIONS.filter(
    (m) => m > values.start && m - values.start <= BOOKING_RULES.MAX_DURATION_HOURS * 60
  );
  const durationIso = [atMinutes(values.date, values.start), atMinutes(values.date, values.end)];

  return (
    <form onSubmit={handleSubmit} noValidate className="booking-layout">
      {/* ----------------------------------------------------------- details */}
      <div className="card card-section booking-details">
        <h2 className="section-title">Details</h2>
        <ErrorMessage error={resourcesError} />

        <div className="form-field">
          <label htmlFor="booking-resource">Resource *</label>
          <select
            id="booking-resource"
            className={`input ${errors.resource_id ? "input-invalid" : ""}`}
            value={values.resourceId}
            onChange={(e) => update({ resourceId: e.target.value })}
          >
            <option value="">Select a resource...</option>
            {resources.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name} · {r.type.name} · {r.location}
              </option>
            ))}
          </select>
          {errors.resource_id && <span className="field-error">{errors.resource_id}</span>}
          {selectedResource && (
            <span className="field-hint">
              <Icon name="users" size={13} /> Capacity {selectedResource.capacity}
              {selectedResource.location && (
                <>
                  {" · "}
                  <Icon name="mapPin" size={13} /> {selectedResource.location}
                </>
              )}
            </span>
          )}
        </div>

        <div className="form-field">
          <label htmlFor="booking-title">Title *</label>
          <input
            id="booking-title"
            className={`input ${errors.title ? "input-invalid" : ""}`}
            value={values.title}
            onChange={(e) => update({ title: e.target.value })}
            maxLength={BOOKING_RULES.TITLE_MAX}
            placeholder="e.g. Sprint planning"
            autoFocus={!isEdit}
          />
          {errors.title && <span className="field-error">{errors.title}</span>}
        </div>

        <div className="form-field">
          <label htmlFor="booking-date">Date *</label>
          <input
            id="booking-date"
            type="date"
            className="input"
            value={values.date}
            min={today}
            max={maxDate}
            onChange={(e) => e.target.value && update({ date: e.target.value })}
          />
        </div>

        <div className="form-row">
          <div className="form-field">
            <label htmlFor="booking-start">Start *</label>
            <select
              id="booking-start"
              className={`input ${errors.time ? "input-invalid" : ""}`}
              value={values.start}
              onChange={(e) => setStart(Number(e.target.value))}
            >
              {TIME_OPTIONS.slice(0, -1).map((m) => (
                <option key={m} value={m}>
                  {minutesLabel(m)}
                </option>
              ))}
            </select>
          </div>
          <div className="form-field">
            <label htmlFor="booking-end">End *</label>
            <select
              id="booking-end"
              className={`input ${errors.time ? "input-invalid" : ""}`}
              value={values.end}
              onChange={(e) => update({ end: Number(e.target.value) })}
            >
              {endOptions.map((m) => (
                <option key={m} value={m}>
                  {m === DAY ? `${minutesLabel(0)} (next day)` : minutesLabel(m)}
                </option>
              ))}
            </select>
          </div>
        </div>
        {errors.time ? (
          <span className="field-error block">{errors.time}</span>
        ) : clash ? (
          <span className="field-error block">
            This overlaps an existing booking (
            {minutesLabel(minutesSinceDayStart(startOfDay(values.date), clash.start_time))}
            {" – "}
            {minutesLabel(minutesSinceDayStart(startOfDay(values.date), clash.end_time))}).
          </span>
        ) : (
          <span className="field-hint block">
            <Icon name="clock" size={13} /> {formatDuration(...durationIso)} on{" "}
            {formatLongDay(durationIso[0])}
          </span>
        )}

        <div className="form-field">
          <label htmlFor="booking-notes">Notes</label>
          <textarea
            id="booking-notes"
            className={`input ${errors.notes ? "input-invalid" : ""}`}
            rows={3}
            value={values.notes}
            onChange={(e) => update({ notes: e.target.value })}
            maxLength={BOOKING_RULES.NOTES_MAX}
            placeholder="Agenda, equipment needed, number of attendees..."
          />
          {errors.notes && <span className="field-error">{errors.notes}</span>}
        </div>

        {isEdit && booking.status === "CONFIRMED" && (
          <div className="alert alert-info">
            <Icon name="info" />
            <span className="alert-text">
              Changing the resource or time may send this booking back for approval.
            </span>
          </div>
        )}
        <ErrorMessage error={formError} />

        <div className="form-actions">
          <Button variant="secondary" onClick={onCancel} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" icon="check" loading={submitting} disabled={Boolean(clash)}>
            {isEdit ? "Save changes" : "Book now"}
          </Button>
        </div>
      </div>

      {/* ---------------------------------------------------------- schedule */}
      <div className="card card-section booking-schedule">
        <div className="schedule-header">
          <div>
            <h2 className="section-title">Schedule</h2>
            <p className="muted small">
              {selectedResource
                ? `${selectedResource.name} · ${formatLongDay(startOfDay(values.date))}`
                : "Pick a resource to see its schedule."}
            </p>
          </div>
          <div className="schedule-nav">
            <button
              type="button"
              className="icon-button"
              aria-label="Previous day"
              disabled={values.date <= today}
              onClick={() => update({ date: toDateInput(addDays(startOfDay(values.date), -1)) })}
            >
              <Icon name="arrowRight" className="flip" />
            </button>
            <button
              type="button"
              className="icon-button"
              aria-label="Next day"
              disabled={values.date >= maxDate}
              onClick={() => update({ date: toDateInput(addDays(startOfDay(values.date), 1)) })}
            >
              <Icon name="arrowRight" />
            </button>
          </div>
        </div>

        {!values.resourceId ? (
          <div className="empty-state compact">
            <span className="empty-state-icon">
              <Icon name="calendar" size={24} />
            </span>
            <p>Free and booked time slots will appear here.</p>
          </div>
        ) : availabilityError ? (
          <ErrorMessage error={availabilityError} onRetry={() => setAvailabilityKey((k) => k + 1)} />
        ) : !availability ? (
          <Loader label="Loading schedule..." />
        ) : (
          <>
            <div className="slot-legend">
              <span>
                <i className="slot slot-free" /> Free
              </span>
              <span>
                <i className="slot slot-busy" /> Booked
              </span>
              <span>
                <i className="slot slot-mine" /> Your bookings
              </span>
              <span>
                <i className="slot slot-selected" /> Selected
              </span>
              <label className="slot-toggle">
                <input
                  type="checkbox"
                  checked={showFullDay}
                  onChange={(e) => setShowFullDay(e.target.checked)}
                />
                Full day
              </label>
            </div>
            <TimeSlotGrid
              date={values.date}
              busy={availability.busy}
              slotMinutes={availability.slot_minutes}
              selection={{ start: values.start, end: values.end }}
              onSelect={({ start, end }) => update({ start, end })}
              ignoreBookingId={booking?.id}
              showFullDay={showFullDay}
            />
            <p className="muted small">
              Click a free slot to start, then click a later slot to extend the booking.
            </p>
          </>
        )}
      </div>
    </form>
  );
}
