import Icon from "../common/Icon";
import StatusBadge from "../common/StatusBadge";
import TypeIcon from "./TypeIcon";

const COLUMNS = [
  { key: "name", label: "Resource" },
  { key: "location", label: "Location" },
  { key: "capacity", label: "Capacity" },
  { key: "status", label: "Status" },
];

function SortableHeader({ column, sort, onSort }) {
  const active = sort.sortBy === column.key;
  const nextOrder = active && sort.sortOrder === "asc" ? "desc" : "asc";
  const ariaSort = active ? (sort.sortOrder === "asc" ? "ascending" : "descending") : "none";
  return (
    <th aria-sort={ariaSort}>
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

function ActionButton({ icon, label, onClick, danger, busy }) {
  return (
    <button
      className={`icon-button action-button ${danger ? "danger" : ""}`}
      onClick={onClick}
      title={label}
      aria-label={label}
      disabled={busy}
    >
      {busy ? <span className="btn-spinner dark" aria-hidden="true" /> : <Icon name={icon} size={17} />}
    </button>
  );
}

/** Everyone can book active resources; `canManage` (admins) adds Edit / Enable-Disable / Delete. */
export default function ResourceTable({
  resources,
  sort,
  onSort,
  onEdit,
  onToggleStatus,
  onDelete,
  onBook,
  busyId,
  canManage = false,
}) {
  return (
    <div className="table-scroll">
      <table className="table">
        <thead>
          <tr>
            {COLUMNS.map((c) => (
              <SortableHeader key={c.key} column={c} sort={sort} onSort={onSort} />
            ))}
            <th className="align-right">
              <span className="sr-only">Actions</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {resources.map((r) => (
            <tr key={r.id} className={r.status !== "ACTIVE" ? "row-muted" : ""}>
              <td>
                <div className="resource-cell">
                  <TypeIcon type={r.type} />
                  <div className="resource-cell-text">
                    <span className="cell-title">{r.name}</span>
                    <span className="cell-subtitle">
                      {r.type.name}
                      {r.description && <> · {r.description}</>}
                    </span>
                  </div>
                </div>
              </td>
              <td>
                <span className="cell-with-icon">
                  <Icon name="mapPin" size={15} />
                  {r.location}
                </span>
              </td>
              <td>
                <span className="cell-with-icon">
                  <Icon name="users" size={15} />
                  {r.capacity}
                </span>
              </td>
              <td>
                <StatusBadge status={r.status} />
              </td>
              <td className="align-right">
                <div className="row-actions">
                  {r.status === "ACTIVE" && (
                    <button className="btn btn-secondary btn-sm book-button" onClick={() => onBook(r)}>
                      <Icon name="calendar" size={15} />
                      Book
                    </button>
                  )}
                  {canManage && (
                    <>
                      <ActionButton icon="edit" label={`Edit ${r.name}`} onClick={() => onEdit(r)} />
                      <ActionButton
                        icon="power"
                        label={r.status === "ACTIVE" ? `Disable ${r.name}` : `Enable ${r.name}`}
                        onClick={() => onToggleStatus(r)}
                        busy={busyId === r.id}
                      />
                      <ActionButton
                        icon="trash"
                        label={`Delete ${r.name}`}
                        onClick={() => onDelete(r)}
                        danger
                      />
                    </>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
