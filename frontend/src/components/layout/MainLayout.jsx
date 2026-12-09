import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";

import Navbar from "./Navbar";
import Sidebar from "./Sidebar";

const COLLAPSED_KEY = "srb_sidebar_collapsed";
const MOBILE_QUERY = "(max-width: 860px)";

const isMobile = () => window.matchMedia(MOBILE_QUERY).matches;

export default function MainLayout() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem(COLLAPSED_KEY) === "1");
  const location = useLocation();

  // Close the mobile menu after navigating.
  useEffect(() => setMenuOpen(false), [location.pathname]);

  useEffect(() => {
    localStorage.setItem(COLLAPSED_KEY, collapsed ? "1" : "0");
  }, [collapsed]);

  const closeSidebar = () => (isMobile() ? setMenuOpen(false) : setCollapsed(true));
  const openSidebar = () => (isMobile() ? setMenuOpen(true) : setCollapsed(false));

  const shellClass = ["app-shell", menuOpen && "menu-open", collapsed && "sidebar-collapsed"]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={shellClass}>
      <Sidebar onClose={closeSidebar} />
      <div className="sidebar-overlay" onClick={() => setMenuOpen(false)} aria-hidden="true" />
      <div className="app-main">
        <Navbar onMenuClick={openSidebar} />
        <main className="app-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
