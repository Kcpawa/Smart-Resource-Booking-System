import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { getHealth } from "../api/client";
import { dashboardApi } from "../api/dashboardApi";
import ErrorMessage from "../components/common/ErrorMessage";
import Icon from "../components/common/Icon";
import Loader from "../components/common/Loader";
import StatCard from "../components/dashboard/StatCard";
import UpcomingBookings from "../components/dashboard/UpcomingBookings";
import { useAuth } from "../context/AuthContext";

const greeting = () => {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
};

function QuickAction({ to, icon, tone, title, text }) {
  return (
    <Link to={to} className="quick-action">
      <span className={`quick-action-icon tone-${tone}`}>
        <Icon name={icon} />
      </span>
      <span className="quick-action-text">
        <strong>{title}</strong>
        <span>{text}</span>
      </span>
      <Icon name="arrowRight" className="quick-action-arrow" />
    </Link>
  );
}

export default function DashboardPage() {
  const { user, isAdmin } = useAuth();
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState(null);
  const [health, setHealth] = useState("checking");
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setError(null);
    dashboardApi
      .summary()
      .then((s) => active && setSummary(s))
      .catch((err) => active && setError(err));
    getHealth()
      .then(() => active && setHealth("ok"))
      .catch(() => active && setHealth("down"));
    return () => {
      active = false;
    };
  }, [reloadKey]);

  const firstName = user?.full_name.split(" ")[0];
  const loading = !summary && !error;
  const r = summary?.resources;
  const b = summary?.bookings;
  const mine = !isAdmin;

  return (
    <section>
      <div className="page-header">
        <div>
          <h1>
            {greeting()}, {firstName}
          </h1>
          <p className="page-subtitle">
            {isAdmin ? "Overview of resources and all bookings." : "Overview of resources and your bookings."}
          </p>
        </div>
        <span className={`health-pill health-${health}`}>
          <span className="health-dot" />
          {health === "ok"
            ? "All systems operational"
            : health === "down"
              ? "Server unavailable"
              : "Checking..."}
        </span>
      </div>

      <ErrorMessage error={error} onRetry={() => setReloadKey((k) => k + 1)} />

      <h2 className="section-heading">Resources</h2>
      <div className="stat-grid">
        <StatCard label="Total resources" value={r?.total} icon="building" tone="primary" loading={loading} />
        <StatCard
          label="Available now"
          value={r?.available_now}
          icon="checkCircle"
          tone="success"
          hint={r ? `${r.active} active, not in use right now` : "Active and free right now"}
          loading={loading}
        />
        <StatCard
          label="Booked now"
          value={r?.booked_now}
          icon="clock"
          tone="warning"
          hint="In use at this moment"
          loading={loading}
        />
        <StatCard
          label="Unavailable"
          value={r ? r.inactive + r.maintenance : undefined}
          icon="ban"
          tone="neutral"
          hint={r ? `${r.inactive} disabled · ${r.maintenance} in maintenance` : "Disabled or in maintenance"}
          loading={loading}
        />
      </div>

      <h2 className="section-heading">{mine ? "My bookings" : "Bookings"}</h2>
      <div className="stat-grid">
        <StatCard
          label="Upcoming"
          value={b?.upcoming}
          icon="calendar"
          tone="primary"
          hint="Not finished yet"
          loading={loading}
        />
        <StatCard
          label="Today"
          value={b?.today}
          icon="clock"
          tone="success"
          hint="Scheduled for today"
          loading={loading}
        />
        <StatCard
          label="Pending approval"
          value={b?.pending}
          icon="info"
          tone="warning"
          hint={isAdmin ? "Waiting for you to confirm" : "Waiting for an administrator"}
          loading={loading}
        />
        <StatCard
          label="All time"
          value={b?.total}
          icon="dashboard"
          tone="neutral"
          hint="Including history"
          loading={loading}
        />
      </div>

      <div className="dashboard-grid">
        <div className="card">
          <div className="card-header">
            <h2>Upcoming bookings</h2>
            <Link to="/bookings" className="link-button">
              View all
            </Link>
          </div>
          {loading ? (
            <Loader label="Loading bookings..." />
          ) : (
            <UpcomingBookings bookings={summary?.upcoming_bookings ?? []} showUser={isAdmin} />
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <h2>Quick actions</h2>
          </div>
          <div className="quick-actions">
            <QuickAction
              to="/bookings/new"
              icon="plus"
              tone="primary"
              title="New booking"
              text="Reserve a free time slot"
            />
            <QuickAction
              to="/bookings"
              icon="calendar"
              tone="success"
              title={isAdmin ? "Manage bookings" : "My bookings"}
              text={isAdmin ? "Confirm, modify or cancel" : "Modify, cancel or view history"}
            />
            <QuickAction
              to="/resources"
              icon="search"
              tone="warning"
              title="Browse resources"
              text="Find a room, hall or workstation"
            />
          </div>
        </div>
      </div>
    </section>
  );
}
