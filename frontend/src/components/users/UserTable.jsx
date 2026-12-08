import { formatDate, initials } from "../../utils/dateUtils";
import Icon from "../common/Icon";
import StatusBadge from "../common/StatusBadge";
import RoleBadge from "../roles/RoleBadge";

const COLUMNS = [
  { key: "full_name", label: "User", sortable: true },
  { key: "role", label: "Role" },
  { key: "status", label: "Status" },
  { key: "created_at", label: "Joined", sortable: true },
];

function Header({ column, sort, onSort }) {
  if (!column.sortable) return <th>{column.label}</th>;
  const active = sort.sortBy === column.key;
  const nextOrder = active && sort.sortOrder === "asc" ? "desc" : "asc";
  return (
    <th aria-sort={active ? (sort.sortOrder === "asc" ? "ascending" : "descending") : "none"}>
      <button
        className={`sort-button ${active ? "active" : ""}`}
        onClick={() => onSort(column.key, nextOrder)}
      >
        {column.label}
        <span className="sort-indicator">{active ? (sort.sortOrder === "asc" ? "↑" : "↓") : "↕"}</span>
      </button>
    </th>
  );
}

function Action({ icon, label, onClick, danger, disabled, busy }) {
  return (
    <button
      className={`icon-button action-button ${danger ? "danger" : ""}`}
      onClick={onClick}
      title={label}
      aria-label={label}
      disabled={disabled || busy}
    >
      {busy ? <span className="btn-spinner dark" aria-hidden="true" /> : <Icon name={icon} size={17} />}
    </button>
  );
}

export default function UserTable({
  users,
  currentUserId,
  sort,
  onSort,
  onEdit,
  onResetPassword,
  onToggleActive,
  onDelete,
  busyId,
}) {
  return (
    <div className="table-scroll">
      <table className="table">
        <thead>
          <tr>
            {COLUMNS.map((c) => (
              <Header key={c.key} column={c} sort={sort} onSort={onSort} />
            ))}
            <th className="align-right">
              <span className="sr-only">Actions</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {users.map((u) => {
            const isSelf = u.id === currentUserId;
            return (
              <tr key={u.id} className={u.is_active ? "" : "row-muted"}>
                <td>
                  <div className="resource-cell">
                    <span className="avatar avatar-light">{initials(u.full_name)}</span>
                    <div className="resource-cell-text">
                      <span className="cell-title">
                        {u.full_name}
                        {isSelf && <span className="you-tag">You</span>}
                      </span>
                      <span className="cell-subtitle">{u.email}</span>
                    </div>
                  </div>
                </td>
                <td>
                  <RoleBadge name={u.role} />
                </td>
                <td>
                  <StatusBadge status={u.is_active ? "ACTIVE" : "INACTIVE"} />
                </td>
                <td className="muted">{formatDate(u.created_at)}</td>
                <td className="align-right">
                  <div className="row-actions">
                    <Action icon="edit" label={`Edit ${u.full_name}`} onClick={() => onEdit(u)} />
                    <Action
                      icon="key"
                      label={`Set password for ${u.full_name}`}
                      onClick={() => onResetPassword(u)}
                    />
                    <Action
                      icon="power"
                      label={
                        isSelf
                          ? "You cannot disable your own account"
                          : u.is_active
                            ? `Disable ${u.full_name}`
                            : `Enable ${u.full_name}`
                      }
                      onClick={() => onToggleActive(u)}
                      disabled={isSelf}
                      busy={busyId === u.id}
                    />
                    <Action
                      icon="trash"
                      label={isSelf ? "You cannot delete your own account" : `Delete ${u.full_name}`}
                      onClick={() => onDelete(u)}
                      disabled={isSelf}
                      danger
                    />
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
