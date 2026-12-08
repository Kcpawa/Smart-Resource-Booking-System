import Icon from "../common/Icon";
import { BrandMark } from "./Sidebar";

/** Top bar shown on small screens only: opens the sidebar menu. */
export default function Navbar({ onMenuClick }) {
  return (
    <header className="topbar">
      <button className="icon-button" onClick={onMenuClick} aria-label="Open menu">
        <Icon name="menu" size={22} />
      </button>
      <div className="topbar-brand">
        <BrandMark size={28} />
        <span>SmartBook</span>
      </div>
    </header>
  );
}
