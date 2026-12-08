import { useEffect, useRef, useState } from "react";

import { userApi } from "../api/userApi";
import Button from "../components/common/Button";
import ConfirmDialog from "../components/common/ConfirmDialog";
import ErrorMessage from "../components/common/ErrorMessage";
import Icon from "../components/common/Icon";
import Loader from "../components/common/Loader";
import Modal from "../components/common/Modal";
import Pagination from "../components/common/Pagination";
import SearchFilterBar from "../components/common/SearchFilterBar";
import PasswordResetForm from "../components/users/PasswordResetForm";
import UserForm from "../components/users/UserForm";
import UserTable from "../components/users/UserTable";
import { useAuth } from "../context/AuthContext";
import useDebounce from "../hooks/useDebounce";
import useRoles from "../hooks/useRoles";
import useUsers from "../hooks/useUsers";
import { DEFAULT_PAGE_SIZE } from "../utils/constants";

const STATUS_OPTIONS = [
  { value: "true", label: "Active" },
  { value: "false", label: "Disabled" },
];
const EMPTY_FILTERS = { role_id: "", is_active: "" };

export default function UsersPage() {
  const { user: currentUser, refreshUser } = useAuth();
  const { roles } = useRoles();

  const [search, setSearch] = useState("");
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [sort, setSort] = useState({ sortBy: "full_name", sortOrder: "asc" });
  const [page, setPage] = useState(1);

  const [editing, setEditing] = useState(null); // null = closed, {} = create, user = edit
  const [resetting, setResetting] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const [busyId, setBusyId] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [notice, setNotice] = useState(null);

  const debouncedSearch = useDebounce(search.trim());
  const { data, loading, error, reload } = useUsers({
    search: debouncedSearch,
    ...filters,
    sort_by: sort.sortBy,
    sort_order: sort.sortOrder,
    page,
    page_size: DEFAULT_PAGE_SIZE,
  });

  const noticeTimer = useRef(null);
  useEffect(() => () => clearTimeout(noticeTimer.current), []);
  const showNotice = (message) => {
    setActionError(null);
    setNotice(message);
    clearTimeout(noticeTimer.current);
    noticeTimer.current = setTimeout(() => setNotice(null), 3500);
  };

  const filterDefs = [
    { name: "role_id", label: "Roles", options: roles.map((r) => ({ value: String(r.id), label: r.name })) },
    { name: "is_active", label: "Statuses", options: STATUS_OPTIONS },
  ];

  const resetQuery = () => {
    setSearch("");
    setFilters(EMPTY_FILTERS);
    setPage(1);
  };

  const handleSave = async (payload) => {
    if (editing?.id) {
      await userApi.update(editing.id, payload);
      if (editing.id === currentUser.id) await refreshUser();
      showNotice(`${payload.full_name} updated.`);
    } else {
      await userApi.create(payload);
      showNotice(`${payload.full_name} created.`);
    }
    setEditing(null);
    reload();
  };

  const handleResetPassword = async (password) => {
    await userApi.resetPassword(resetting.id, password);
    showNotice(`Password updated for ${resetting.full_name}.`);
    setResetting(null);
  };

  const handleToggleActive = async (u) => {
    setBusyId(u.id);
    setActionError(null);
    try {
      await userApi.update(u.id, { is_active: !u.is_active });
      showNotice(`${u.full_name} ${u.is_active ? "disabled" : "enabled"}.`);
      reload();
    } catch (err) {
      setActionError(err);
    } finally {
      setBusyId(null);
    }
  };

  const handleDelete = async () => {
    await userApi.remove(deleting.id);
    showNotice(`${deleting.full_name} deleted.`);
    if (data.items.length === 1 && page > 1) setPage(page - 1);
    else reload();
  };

  const hasQuery = Boolean(debouncedSearch || filters.role_id || filters.is_active);

  return (
    <section>
      <div className="page-header">
        <div>
          <h1>Users</h1>
          <p className="page-subtitle">Create accounts, assign roles and control access.</p>
        </div>
        <Button icon="plus" onClick={() => setEditing({})} disabled={!roles.length}>
          New user
        </Button>
      </div>

      {notice && (
        <div className="alert alert-success" role="status">
          <Icon name="checkCircle" />
          <span className="alert-text">{notice}</span>
        </div>
      )}
      <ErrorMessage error={actionError} />

      <div className="card">
        <SearchFilterBar
          search={search}
          onSearchChange={(v) => {
            setSearch(v);
            setPage(1);
          }}
          searchPlaceholder="Search by name or email..."
          filters={filterDefs}
          values={filters}
          onFilterChange={(name, value) => {
            setFilters((f) => ({ ...f, [name]: value }));
            setPage(1);
          }}
          onReset={resetQuery}
        />

        {error ? (
          <div className="card-section">
            <ErrorMessage error={error} onRetry={reload} />
          </div>
        ) : loading && data.items.length === 0 ? (
          <Loader label="Loading users..." />
        ) : data.items.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state-icon">
              <Icon name={hasQuery ? "search" : "users"} size={26} />
            </span>
            <h3>{hasQuery ? "No matching users" : "No users yet"}</h3>
            {hasQuery && (
              <Button variant="secondary" onClick={resetQuery}>
                Clear filters
              </Button>
            )}
          </div>
        ) : (
          <div className={loading ? "is-refreshing" : ""}>
            <UserTable
              users={data.items}
              currentUserId={currentUser.id}
              sort={sort}
              onSort={(sortBy, sortOrder) => {
                setSort({ sortBy, sortOrder });
                setPage(1);
              }}
              onEdit={setEditing}
              onResetPassword={setResetting}
              onToggleActive={handleToggleActive}
              onDelete={setDeleting}
              busyId={busyId}
            />
            <Pagination
              page={data.page}
              pages={data.pages}
              total={data.total}
              pageSize={DEFAULT_PAGE_SIZE}
              onChange={setPage}
            />
          </div>
        )}
      </div>

      <Modal
        open={editing !== null}
        title={editing?.id ? "Edit user" : "New user"}
        subtitle={editing?.id ? editing.email : "The user can sign in right away with this password."}
        onClose={() => setEditing(null)}
      >
        {editing !== null && (
          <UserForm
            key={editing.id ?? "new"}
            user={editing.id ? editing : null}
            roles={roles}
            isSelf={editing.id === currentUser.id}
            onSubmit={handleSave}
            onCancel={() => setEditing(null)}
          />
        )}
      </Modal>

      <Modal
        open={resetting !== null}
        title="Set new password"
        subtitle={resetting && `${resetting.full_name} · ${resetting.email}`}
        onClose={() => setResetting(null)}
      >
        {resetting && (
          <PasswordResetForm onSubmit={handleResetPassword} onCancel={() => setResetting(null)} />
        )}
      </Modal>

      <ConfirmDialog
        open={deleting !== null}
        title="Delete user"
        message={
          deleting &&
          `Delete ${deleting.full_name} (${deleting.email})? This cannot be undone. Users with bookings cannot be deleted. Disable them instead.`
        }
        confirmLabel="Delete user"
        onConfirm={handleDelete}
        onClose={() => setDeleting(null)}
      />
    </section>
  );
}
