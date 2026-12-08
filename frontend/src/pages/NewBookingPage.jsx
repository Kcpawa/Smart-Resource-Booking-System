import { useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";

import { bookingApi } from "../api/bookingApi";
import BookingForm from "../components/bookings/BookingForm";
import { bookingPermissions } from "../components/bookings/BookingTable";
import Button from "../components/common/Button";
import ErrorMessage from "../components/common/ErrorMessage";
import Icon from "../components/common/Icon";
import Loader from "../components/common/Loader";
import StatusBadge from "../components/common/StatusBadge";
import { useAuth } from "../context/AuthContext";

/** Create a booking (/bookings/new?resource=ID) or modify one (/bookings/:id/edit). */
export default function NewBookingPage() {
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { isAdmin } = useAuth();
  const isEdit = Boolean(id);

  const [booking, setBooking] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [staleNotice, setStaleNotice] = useState(false);

  useEffect(() => {
    if (!isEdit) return undefined;
    let active = true;
    setLoadError(null);
    bookingApi
      .get(id)
      .then((b) => active && setBooking(b))
      .catch((err) => active && setLoadError(err));
    return () => {
      active = false;
    };
  }, [id, isEdit, reloadKey]);

  const goBack = () => navigate("/bookings");

  const handleSubmit = async (payload) => {
    try {
      const saved = isEdit ? await bookingApi.update(booking.id, payload) : await bookingApi.create(payload);
      const notice = isEdit
        ? `"${saved.title}" updated${saved.status === "PENDING" ? " and waiting for approval" : ""}.`
        : saved.status === "PENDING"
          ? `"${saved.title}" booked. It is pending until an administrator confirms it.`
          : `"${saved.title}" booked and confirmed.`;
      navigate("/bookings", { state: { notice } });
    } catch (err) {
      if (err.code === "CONCURRENT_MODIFICATION") {
        // Someone else changed it meanwhile: load the latest version into the form.
        setStaleNotice(true);
        setReloadKey((k) => k + 1);
        return;
      }
      throw err;
    }
  };

  const header = (
    <div className="page-header">
      <div>
        <Link to="/bookings" className="back-link">
          <Icon name="arrowRight" size={15} className="flip" /> Bookings
        </Link>
        <h1>{isEdit ? "Modify booking" : "New booking"}</h1>
        <p className="page-subtitle">
          {isEdit
            ? "Change the resource, time or details of your reservation."
            : "Choose a resource and a free time slot."}
          {!isEdit && !isAdmin && " Your request is pending until an administrator confirms it."}
        </p>
      </div>
      {booking && <StatusBadge status={booking.status} />}
    </div>
  );

  if (isEdit && loadError) {
    return (
      <section>
        {header}
        <ErrorMessage error={loadError} onRetry={() => setReloadKey((k) => k + 1)} />
      </section>
    );
  }
  if (isEdit && !booking) {
    return (
      <section>
        {header}
        <Loader label="Loading booking..." />
      </section>
    );
  }
  if (isEdit && !bookingPermissions(booking, isAdmin).canEdit) {
    return (
      <section>
        {header}
        <div className="card empty-state">
          <span className="empty-state-icon">
            <Icon name="ban" size={26} />
          </span>
          <h3>This booking can no longer be modified</h3>
          <p>Cancelled bookings and bookings that have already started cannot be changed.</p>
          <Button variant="secondary" onClick={goBack}>
            Back to bookings
          </Button>
        </div>
      </section>
    );
  }

  return (
    <section>
      {header}
      {staleNotice && (
        <div className="alert alert-info" role="status">
          <Icon name="info" />
          <span className="alert-text">
            This booking was changed by someone else while you were editing. The latest version is shown
            below: review it and save again.
          </span>
        </div>
      )}
      <BookingForm
        key={booking ? `${booking.id}-${booking.version}` : "new"}
        booking={booking}
        initialResourceId={searchParams.get("resource")}
        onSubmit={handleSubmit}
        onCancel={goBack}
      />
    </section>
  );
}
