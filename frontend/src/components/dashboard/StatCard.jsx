import Icon from "../common/Icon";

/** tone: primary | success | warning | neutral */
export default function StatCard({ label, value, icon, tone = "primary", hint, loading }) {
  return (
    <div className="stat-card">
      <div className="stat-card-header">
        <span className="stat-label">{label}</span>
        <span className={`stat-icon tone-${tone}`}>
          <Icon name={icon} size={18} />
        </span>
      </div>
      <span className="stat-value">{loading ? <span className="skeleton skeleton-number" /> : value}</span>
      {hint && <span className="stat-hint">{hint}</span>}
    </div>
  );
}
