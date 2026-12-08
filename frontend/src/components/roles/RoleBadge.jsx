import Icon from "../common/Icon";

/** Role pill: ADMIN is highlighted, USER neutral, custom roles tinted. */
export default function RoleBadge({ name }) {
  const variant = name === "ADMIN" ? "admin" : name === "USER" ? "user" : "custom";
  return (
    <span className={`role-badge role-badge-${variant}`}>
      {name === "ADMIN" && <Icon name="shield" size={13} />}
      {name}
    </span>
  );
}
