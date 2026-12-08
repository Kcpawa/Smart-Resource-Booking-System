import { useEffect, useState } from "react";

import { bookingApi } from "../../api/bookingApi";
import { BOOKING_ACTION_LABELS, BOOKING_STATUS_LABELS } from "../../utils/constants";
import { formatDateTime } from "../../utils/dateUtils";
import ErrorMessage from "../common/ErrorMessage";
import Icon from "../common/Icon";
import Loader from "../common/Loader";

const ACTION_ICONS = { CREATED: "plus", UPDATED: "edit", STATUS_CHANGED: "check", CANCELLED: "ban" };
const FIELD_LABELS = {
  resource_id: "Resource",
  title: "Title",
  notes: "Notes",
  start_time: "Start",
  end_time: "End",
};

function describe(field, value) {
  if (value === null || value === undefined || value === "") return "—";
  if (field.endsWith("_time")) return formatDateTime(value);
  if (field === "resource_id") return `#${value}`;
  return String(value);
}

/** Timeline of everything that happened to a booking. */
export default function BookingHistory({ bookingId }) {
  const [entries, setEntries] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    bookingApi
      .history(bookingId)
      .then((data) => active && setEntries(data))
      .catch((err) => active && setError(err));
    return () => {
      active = false;
    };
  }, [bookingId]);

  if (error) return <ErrorMessage error={error} />;
  if (!entries) return <Loader label="Loading history..." />;

  return (
    <ol className="timeline">
      {entries.map((h) => (
        <li key={h.id} className={`timeline-item action-${h.action.toLowerCase()}`}>
          <span className="timeline-icon">
            <Icon name={ACTION_ICONS[h.action] ?? "info"} size={14} />
          </span>
          <div className="timeline-body">
            <div className="timeline-title">
              <strong>{BOOKING_ACTION_LABELS[h.action] ?? h.action}</strong>
              {h.to_status && h.from_status !== h.to_status && (
                <span className="muted">
                  {h.from_status ? `${BOOKING_STATUS_LABELS[h.from_status]} → ` : ""}
                  {BOOKING_STATUS_LABELS[h.to_status]}
                </span>
              )}
            </div>
            <span className="timeline-meta">
              {formatDateTime(h.created_at)} · {h.changed_by?.full_name ?? "Deleted user"}
            </span>
            {h.changes && (
              <ul className="timeline-changes">
                {Object.entries(h.changes).map(([field, diff]) => (
                  <li key={field}>
                    <span className="muted">{FIELD_LABELS[field] ?? field}:</span> {describe(field, diff.old)}{" "}
                    <Icon name="arrowRight" size={12} /> {describe(field, diff.new)}
                  </li>
                ))}
              </ul>
            )}
            {h.note && <p className="timeline-note">"{h.note}"</p>}
          </div>
        </li>
      ))}
    </ol>
  );
}
