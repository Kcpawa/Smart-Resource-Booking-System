/** Accessible on/off switch built on a native checkbox. */
export default function Toggle({ id, checked, onChange, label, description, disabled = false }) {
  return (
    <label className={`toggle ${disabled ? "toggle-disabled" : ""}`} htmlFor={id}>
      <input
        id={id}
        type="checkbox"
        role="switch"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        disabled={disabled}
      />
      <span className="toggle-track" aria-hidden="true">
        <span className="toggle-thumb" />
      </span>
      <span className="toggle-text">
        <span className="toggle-label">{label}</span>
        {description && <span className="toggle-description">{description}</span>}
      </span>
    </label>
  );
}
