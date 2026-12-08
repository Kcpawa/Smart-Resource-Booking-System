import { Link } from "react-router-dom";

import { formatDay, formatTimeRange } from "../../utils/dateUtils";
import Icon from "../common/Icon";
import StatusBadge from "../common/StatusBadge";

/** Compact list of the next bookings for the dashboard. */
export default function UpcomingBookings({ bookings, showUser }) {
  if (bookings.length === 0) {
    return (
      <div className="empty-state compact">
        <span className="empty-state-icon">
          <Icon name="calendar" size={24} />
        </span>
        <h3>No upcoming bookings</h3>
        <p>
          <Link to="/bookings/new">Book a resource</Link> and it will appear here.
        </p>
      </div>
    );
  }

  const now = new Date();
  return (
    <ul className="upcoming-list">
      {bookings.map((b) => {
        const start = new Date(b.start_time);
        const ongoing = start <= now;
        return (
          <li key={b.id} className="upcoming-item">
            <span className={`date-chip ${ongoing ? "live" : ""}`}>
              <span className="date-chip-month">
                {start.toLocaleDateString(undefined, { month: "short" })}
              </span>
              <span className="date-chip-day">{start.getDate()}</span>
            </span>
            <div className="upcoming-text">
              <span className="cell-title">
                {b.title}
                {ongoing && <span className="live-tag">In progress</span>}
              </span>
              <span className="cell-subtitle">
                {formatDay(b.start_time)} · {formatTimeRange(b.start_time, b.end_time)} · {b.resource.name}
                {showUser && ` · ${b.user.full_name}`}
              </span>
            </div>
            <StatusBadge status={b.status} />
          </li>
        );
      })}
    </ul>
  );
}
