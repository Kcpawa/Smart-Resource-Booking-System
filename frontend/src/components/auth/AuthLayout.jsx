import Icon from "../common/Icon";
import { BrandMark } from "../layout/Sidebar";

const FEATURES = [
  { icon: "building", text: "Meeting rooms, halls and workstations in one place" },
  { icon: "clock", text: "See free time slots at a glance" },
  { icon: "shield", text: "No double bookings, guaranteed by the system" },
];

/** Split screen: brand panel on the left, form on the right (stacked on mobile). */
export default function AuthLayout({ title, subtitle, children }) {
  return (
    <div className="auth-page">
      <aside className="auth-brand">
        <div className="auth-brand-top">
          <BrandMark size={40} />
          <span className="auth-brand-name">SmartBook</span>
        </div>
        <div className="auth-brand-body">
          <h2>Book shared resources without the back-and-forth.</h2>
          <ul className="auth-features">
            {FEATURES.map((f) => (
              <li key={f.icon}>
                <span className="auth-feature-icon">
                  <Icon name={f.icon} size={18} />
                </span>
                {f.text}
              </li>
            ))}
          </ul>
        </div>
        <span className="auth-brand-footer">Smart Resource Booking System</span>
      </aside>

      <main className="auth-main">
        <div className="auth-card">
          <div className="auth-card-header">
            <h1>{title}</h1>
            <p className="page-subtitle">{subtitle}</p>
          </div>
          {children}
        </div>
      </main>
    </div>
  );
}
