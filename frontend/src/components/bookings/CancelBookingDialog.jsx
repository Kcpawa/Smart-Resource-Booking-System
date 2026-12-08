import { useState } from "react";

import { BOOKING_RULES } from "../../utils/constants";
import { formatDay, formatTimeRange } from "../../utils/dateUtils";
import Button from "../common/Button";
import ErrorMessage from "../common/ErrorMessage";
import Modal from "../common/Modal";

/** Asks for an optional reason, then cancels via `onConfirm(reason)`. */
export default function CancelBookingDialog({ booking, onConfirm, onClose }) {
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      await onConfirm(reason.trim());
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };

  return (
    <Modal
      open
      title="Cancel booking"
      subtitle={`${booking.title} · ${booking.resource.name}, ${formatDay(booking.start_time)} ${formatTimeRange(
        booking.start_time,
        booking.end_time
      )}`}
      onClose={onClose}
      busy={busy}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={busy}>
            Keep booking
          </Button>
          <Button variant="danger" icon="ban" onClick={submit} loading={busy}>
            Cancel booking
          </Button>
        </>
      }
    >
      <p>The time slot will be released for others. This cannot be undone.</p>
      <div className="form-field">
        <label htmlFor="cancel-reason">Reason (optional)</label>
        <textarea
          id="cancel-reason"
          className="input"
          rows={3}
          maxLength={BOOKING_RULES.REASON_MAX}
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          autoFocus
        />
      </div>
      <ErrorMessage error={error} />
    </Modal>
  );
}
