import { NavLink, useNavigate } from "react-router-dom";

import { useAuth } from "../../context/AuthContext";
import { initials } from "../../utils/dateUtils";
import Icon from "../common/Icon";

const LINKS = [
  { to: "/", label: "Dashboard", icon: "dashboard", end: true },
  { to: "/bookings/new", label: "New booking", icon: "plus" },
  { to: "/bookings", label: "Bookings", icon: "calendar", end: true },
  { to: "/resources", label: "Resources", icon: "building" },
];

const ADMIN_LINKS = [
  { to: "/admin/users", label: "Users", icon: "users" },
  { to: "/admin/roles", label: "Roles", icon: "shield" },
  { to: "/admin/resource-types", label: "Resource types", icon: "shapes" },
];

function NavItem({ to, label, icon, end }) {
  return (
    <NavLink to={to} end={end} className={({ isActive }) => `sidebar-link ${isActive ? "active" : ""}`}>
      <Icon name={icon} />
      {label}
    </NavLink>
  );
}

export function BrandMark({ size = 36 }) {
  return (
    <span className="brand-mark" style={{ width: size, height: size }}>
      <Icon name="calendar" size={size * 0.55} strokeWidth={2.2} />
    </span>
  );
}

export default function Sidebar({ onClose }) {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <aside className="sidebar" aria-label="Main navigation">
      <div className="sidebar-brand">
        <BrandMark />
        <div className="sidebar-brand-text">
          <span className="sidebar-brand-name">SmartBook</span>
          <span className="sidebar-brand-tagline">Resource Booking</span>
        </div>
        <button className="icon-button sidebar-close" onClick={onClose} aria-label="Hide menu" title="Hide menu">
          <Icon name="close" />
        </button>
      </div>

      <nav className="sidebar-nav">
        <span className="sidebar-section">Menu</span>
        {LINKS.map((link) => (
          <NavItem key={link.to} {...link} />
        ))}
        {isAdmin && (
          <>
            <span className="sidebar-section">Administration</span>
            {ADMIN_LINKS.map((link) => (
              <NavItem key={link.to} {...link} />
            ))}
          </>
        )}
      </nav>

      {user && (
        <div className="sidebar-user">
          <span className="avatar">{initials(user.full_name)}</span>
          <div className="sidebar-user-info">
            <span className="sidebar-user-name" title={user.full_name}>
              {user.full_name}
            </span>
            <span className="sidebar-user-role">{isAdmin ? "Administrator" : "User"}</span>
          </div>
          <button className="icon-button" onClick={handleLogout} title="Log out" aria-label="Log out">
            <Icon name="logout" />
          </button>
        </div>
      )}
    </aside>
  );
}
