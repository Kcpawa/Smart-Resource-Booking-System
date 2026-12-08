import { formatDay, formatDuration, formatTimeRange } from "../../utils/dateUtils";
import Icon from "../common/Icon";
import StatusBadge from "../common/StatusBadge";
import TypeIcon from "../resources/TypeIcon";

function ActionButton({ icon, label, onClick, tone, busy }) {
  return (
    <button
      className={`icon-button action-button ${tone ?? ""}`}
      onClick={onClick}
      title={label}
      aria-label={label}
      disabled={busy}
    >
      {busy ? <span className="btn-spinner dark" aria-hidden="true" /> : <Icon name={icon} size={17} />}
    </button>
  );
}

/** What can be done with a booking right now (the server enforces the same rules). */
export function bookingPermissions(booking, isAdmin, now = new Date()) {
  const active = booking.status !== "CANCELLED";
  const notStarted = new Date(booking.start_time) > now;
  const notEnded = new Date(booking.end_time) > now;
  return {
    canEdit: active && notStarted,
    canCancel: active && notEnded,
    canConfirm: isAdmin && booking.status === "PENDING" && notEnded,
  };
}

export default function BookingTable({
  bookings,
  showUser,
  isAdmin,
  busyId,
  onHistory,
  onEdit,
  onCancel,
  onConfirm,
}) {
  const now = new Date();
  return (
    <div className="table-scroll">
      <table className="table">
        <thead>
          <tr>
            <th>When</th>
            <th>Booking</th>
            <th>Resource</th>
            {showUser && <th>Booked by</th>}
            <th>Status</th>
            <th className="align-right">
              <span className="sr-only">Actions</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {bookings.map((b) => {
            const { canEdit, canCancel, canConfirm } = bookingPermissions(b, isAdmin, now);
            const ongoing =
              b.status !== "CANCELLED" && new Date(b.start_time) <= now && new Date(b.end_time) > now;
            return (
              <tr key={b.id} className={b.status === "CANCELLED" ? "row-muted" : ""}>
                <td>
                  <div className="when-cell">
                    <span className="cell-title">{formatDay(b.start_time)}</span>
                    <span className="cell-subtitle">
                      {formatTimeRange(b.start_time, b.end_time)} · {formatDuration(b.start_time, b.end_time)}
                    </span>
                  </div>
                </td>
                <td>
                  <span className="cell-title">{b.title}</span>
                  {ongoing && <span className="live-tag">In progress</span>}
                  {b.status === "CANCELLED" && b.cancellation_reason && (
                    <span className="cell-subtitle block">Reason: {b.cancellation_reason}</span>
                  )}
                </td>
                <td>
                  <div className="resource-cell">
                    <TypeIcon type={b.resource.type} size={16} />
                    <div className="resource-cell-text">
                      <span className="cell-title">{b.resource.name}</span>
                      <span className="cell-subtitle">{b.resource.location}</span>
                    </div>
                  </div>
                </td>
                {showUser && (
                  <td>
                    <span className="cell-title">{b.user.full_name}</span>
                    <span className="cell-subtitle block">{b.user.email}</span>
                  </td>
                )}
                <td>
                  <StatusBadge status={b.status} />
                </td>
                <td className="align-right">
                  <div className="row-actions">
                    {canConfirm && (
                      <ActionButton
                        icon="check"
                        label={`Confirm ${b.title}`}
                        tone="success"
                        onClick={() => onConfirm(b)}
                        busy={busyId === b.id}
                      />
                    )}
                    {canEdit && (
                      <ActionButton icon="edit" label={`Modify ${b.title}`} onClick={() => onEdit(b)} />
                    )}
                    {canCancel && (
                      <ActionButton
                        icon="ban"
                        label={`Cancel ${b.title}`}
                        tone="danger"
                        onClick={() => onCancel(b)}
                      />
                    )}
                    <ActionButton icon="clock" label={`History of ${b.title}`} onClick={() => onHistory(b)} />
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
