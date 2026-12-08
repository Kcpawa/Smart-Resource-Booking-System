import { BOOKING_STATUS_LABELS, RESOURCE_STATUS_LABELS } from "../../utils/constants";

const LABELS = { ...RESOURCE_STATUS_LABELS, ...BOOKING_STATUS_LABELS };

/** Colored pill for resource (ACTIVE/INACTIVE/MAINTENANCE) and booking (PENDING/CONFIRMED/CANCELLED) statuses. */
export default function StatusBadge({ status }) {
  return (
    <span className={`badge badge-${status.toLowerCase()}`}>
      <span className="badge-dot" aria-hidden="true" />
      {LABELS[status] ?? status}
    </span>
  );
}
