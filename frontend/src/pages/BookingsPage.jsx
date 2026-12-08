import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { bookingApi } from "../api/bookingApi";
import { resourceApi } from "../api/resourceApi";
import BookingHistory from "../components/bookings/BookingHistory";
import BookingTable from "../components/bookings/BookingTable";
import CancelBookingDialog from "../components/bookings/CancelBookingDialog";
import Button from "../components/common/Button";
import ErrorMessage from "../components/common/ErrorMessage";
import Icon from "../components/common/Icon";
import Loader from "../components/common/Loader";
import Modal from "../components/common/Modal";
import Pagination from "../components/common/Pagination";
import SearchFilterBar from "../components/common/SearchFilterBar";
import { useAuth } from "../context/AuthContext";
import useBookings from "../hooks/useBookings";
import useDebounce from "../hooks/useDebounce";
import { BOOKING_STATUSES, DEFAULT_PAGE_SIZE } from "../utils/constants";
import { addDays, formatDay, formatTimeRange, startOfDay } from "../utils/dateUtils";

// Upcoming: soonest first. Past (history): most recent first.
const TABS = [
  { value: "upcoming", label: "Upcoming", sortOrder: "asc" },
  { value: "past", label: "History", sortOrder: "desc" },
  { value: "all", label: "All", sortOrder: "desc" },
];
const EMPTY_FILTERS = { status: "", resource_id: "" };

export default function BookingsPage() {
  const { isAdmin } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [tab, setTab] = useState("upcoming");
  const [search, setSearch] = useState("");
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [day, setDay] = useState("");
  const [page, setPage] = useState(1);

  const [cancelling, setCancelling] = useState(null);
  const [historyOf, setHistoryOf] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [notice, setNotice] = useState(null);

  // Resource options for the filter.
  const [resourceOptions, setResourceOptions] = useState([]);
  useEffect(() => {
    resourceApi
      .list({ page_size: 100, sort_by: "name" })
      .then((p) => setResourceOptions(p.items.map((r) => ({ value: String(r.id), label: r.name }))))
      .catch(() => setResourceOptions([]));
  }, []);

  const debouncedSearch = useDebounce(search.trim());
  const sortOrder = TABS.find((t) => t.value === tab).sortOrder;
  const { data, loading, error, reload } = useBookings({
    scope: tab,
    search: debouncedSearch,
    ...filters,
    start_from: day ? startOfDay(day).toISOString() : "",
    start_to: day ? addDays(startOfDay(day), 1).toISOString() : "",
    sort_by: "start_time",
    sort_order: sortOrder,
    page,
    page_size: DEFAULT_PAGE_SIZE,
  });

  // ------------------------------------------------------------- notices
  const noticeTimer = useRef(null);
  const showNotice = (message) => {
    setActionError(null);
    setNotice(message);
    clearTimeout(noticeTimer.current);
    noticeTimer.current = setTimeout(() => setNotice(null), 3500);
  };
  useEffect(() => {
    // A notice handed over by the booking form (e.g. "Booking created").
    if (location.state?.notice) {
      showNotice(location.state.notice);
      navigate(location.pathname, { replace: true, state: null });
    }
    return () => clearTimeout(noticeTimer.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // -------------------------------------------------------------- filters
  const resetPage =
    (fn) =>
    (...args) => {
      fn(...args);
      setPage(1);
    };
  const changeTab = resetPage(setTab);
  const updateSearch = resetPage(setSearch);
  const updateDay = resetPage(setDay);
  const updateFilter = resetPage((name, value) => setFilters((f) => ({ ...f, [name]: value })));
  const resetFilters = resetPage(() => {
    setSearch("");
    setFilters(EMPTY_FILTERS);
    setDay("");
  });

  // -------------------------------------------------------------- actions
  const handleConfirm = async (booking) => {
    setBusyId(booking.id);
    setActionError(null);
    try {
      await bookingApi.confirm(booking.id);
      showNotice(`"${booking.title}" confirmed.`);
      reload();
    } catch (err) {
      setActionError(err);
    } finally {
      setBusyId(null);
    }
  };

  const handleCancel = async (reason) => {
    await bookingApi.cancel(cancelling.id, reason);
    showNotice(`"${cancelling.title}" cancelled.`);
    setCancelling(null);
    reload();
  };

  const filterDefs = [
    { name: "status", label: "Statuses", options: BOOKING_STATUSES },
    { name: "resource_id", label: "Resources", options: resourceOptions },
  ];
  const hasQuery = Boolean(debouncedSearch || filters.status || filters.resource_id || day);

  return (
    <section>
      <div className="page-header">
        <div>
          <h1>{isAdmin ? "Bookings" : "My bookings"}</h1>
          <p className="page-subtitle">
            {isAdmin
              ? "All reservations across resources. Confirm pending requests and manage changes."
              : "Your reservations: modify or cancel upcoming ones and review past bookings."}
          </p>
        </div>
        <Button icon="plus" onClick={() => navigate("/bookings/new")}>
          New booking
        </Button>
      </div>

      {notice && (
        <div className="alert alert-success" role="status">
          <Icon name="checkCircle" />
          <span className="alert-text">{notice}</span>
        </div>
      )}
      <ErrorMessage error={actionError} />

      <div className="tabs" role="tablist">
        {TABS.map((t) => (
          <button
            key={t.value}
            role="tab"
            aria-selected={tab === t.value}
            className={`tab ${tab === t.value ? "active" : ""}`}
            onClick={() => changeTab(t.value)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="card">
        <SearchFilterBar
          search={search}
          onSearchChange={updateSearch}
          searchPlaceholder={isAdmin ? "Search title, resource or person..." : "Search title or resource..."}
          filters={filterDefs}
          values={filters}
          onFilterChange={updateFilter}
          onReset={resetFilters}
          extraActive={Boolean(day)}
        >
          <input
            type="date"
            className="input filter-select"
            value={day}
            onChange={(e) => updateDay(e.target.value)}
            aria-label="Date"
          />
        </SearchFilterBar>

        {error ? (
          <div className="card-section">
            <ErrorMessage error={error} onRetry={reload} />
          </div>
        ) : loading && data.items.length === 0 ? (
          <Loader label="Loading bookings..." />
        ) : data.items.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state-icon">
              <Icon name={hasQuery ? "search" : "calendar"} size={26} />
            </span>
            {hasQuery ? (
              <>
                <h3>No matching bookings</h3>
                <p>Try a different search term or clear the filters.</p>
                <Button variant="secondary" onClick={resetFilters}>
                  Clear filters
                </Button>
              </>
            ) : tab === "past" ? (
              <>
                <h3>No booking history yet</h3>
                <p>Bookings that have ended will be listed here.</p>
              </>
            ) : (
              <>
                <h3>No upcoming bookings</h3>
                <p>
                  Reserve a room, hall or workstation in a few clicks.{" "}
                  <Link to="/resources">Browse resources</Link>
                </p>
                <Button icon="plus" onClick={() => navigate("/bookings/new")}>
                  Make a booking
                </Button>
              </>
            )}
          </div>
        ) : (
          <div className={loading ? "is-refreshing" : ""}>
            <BookingTable
              bookings={data.items}
              showUser={isAdmin}
              isAdmin={isAdmin}
              busyId={busyId}
              onHistory={setHistoryOf}
              onEdit={(b) => navigate(`/bookings/${b.id}/edit`)}
              onCancel={setCancelling}
              onConfirm={handleConfirm}
            />
            <Pagination
              page={data.page}
              pages={data.pages}
              total={data.total}
              pageSize={DEFAULT_PAGE_SIZE}
              onChange={setPage}
            />
          </div>
        )}
      </div>

      {cancelling && (
        <CancelBookingDialog
          booking={cancelling}
          onConfirm={handleCancel}
          onClose={() => setCancelling(null)}
        />
      )}

      <Modal
        open={historyOf !== null}
        title="Booking history"
        subtitle={
          historyOf &&
          `${historyOf.title} · ${historyOf.resource.name}, ${formatDay(historyOf.start_time)} ${formatTimeRange(
            historyOf.start_time,
            historyOf.end_time
          )}`
        }
        onClose={() => setHistoryOf(null)}
      >
        {historyOf && <BookingHistory bookingId={historyOf.id} />}
      </Modal>
    </section>
  );
}
