import Icon from "./Icon";

/**
 * variant: primary | secondary | danger | ghost
 * size: md | sm
 * icon: optional Icon name shown before the label
 */
export default function Button({
  variant = "primary",
  size = "md",
  type = "button",
  icon,
  loading = false,
  disabled = false,
  children,
  className = "",
  ...rest
}) {
  return (
    <button
      type={type}
      className={`btn btn-${variant} btn-${size} ${className}`.trim()}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...rest}
    >
      {loading ? (
        <span className="btn-spinner" aria-hidden="true" />
      ) : (
        icon && <Icon name={icon} size={size === "sm" ? 15 : 17} />
      )}
      {children}
    </button>
  );
}
