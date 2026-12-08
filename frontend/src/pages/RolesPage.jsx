import { useEffect, useRef, useState } from "react";

import { roleApi } from "../api/roleApi";
import Button from "../components/common/Button";
import ConfirmDialog from "../components/common/ConfirmDialog";
import ErrorMessage from "../components/common/ErrorMessage";
import Icon from "../components/common/Icon";
import Loader from "../components/common/Loader";
import Modal from "../components/common/Modal";
import RoleBadge from "../components/roles/RoleBadge";
import RoleForm from "../components/roles/RoleForm";
import useRoles from "../hooks/useRoles";
import { formatDate } from "../utils/dateUtils";

export default function RolesPage() {
  const { roles, loading, error, reload } = useRoles();
  const [editing, setEditing] = useState(null); // null = closed, {} = create, role = rename
  const [deleting, setDeleting] = useState(null);
  const [notice, setNotice] = useState(null);

  const noticeTimer = useRef(null);
  useEffect(() => () => clearTimeout(noticeTimer.current), []);
  const showNotice = (message) => {
    setNotice(message);
    clearTimeout(noticeTimer.current);
    noticeTimer.current = setTimeout(() => setNotice(null), 3500);
  };

  const handleSave = async (name) => {
    if (editing?.id) {
      await roleApi.rename(editing.id, name);
      showNotice(`Role renamed to ${name}.`);
    } else {
      await roleApi.create(name);
      showNotice(`Role ${name} created.`);
    }
    setEditing(null);
    reload();
  };

  const handleDelete = async () => {
    await roleApi.remove(deleting.id);
    showNotice(`Role ${deleting.name} deleted.`);
    reload();
  };

  return (
    <section>
      <div className="page-header">
        <div>
          <h1>Roles</h1>
          <p className="page-subtitle">Define the roles you can assign to users.</p>
        </div>
        <Button icon="plus" onClick={() => setEditing({})}>
          New role
        </Button>
      </div>

      <div className="alert alert-info">
        <Icon name="info" />
        <span className="alert-text">
          <strong>ADMIN</strong> has full access to manage resources, users and roles. Every other role has
          standard user access. Built-in roles cannot be renamed or deleted.
        </span>
      </div>

      {notice && (
        <div className="alert alert-success" role="status">
          <Icon name="checkCircle" />
          <span className="alert-text">{notice}</span>
        </div>
      )}

      <div className="card">
        {error ? (
          <div className="card-section">
            <ErrorMessage error={error} onRetry={reload} />
          </div>
        ) : loading && roles.length === 0 ? (
          <Loader label="Loading roles..." />
        ) : (
          <div className={`table-scroll ${loading ? "is-refreshing" : ""}`}>
            <table className="table">
              <thead>
                <tr>
                  <th>Role</th>
                  <th>Type</th>
                  <th>Users</th>
                  <th>Created</th>
                  <th className="align-right">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {roles.map((role) => (
                  <tr key={role.id}>
                    <td>
                      <RoleBadge name={role.name} />
                    </td>
                    <td className="muted">{role.is_system ? "Built-in" : "Custom"}</td>
                    <td>
                      <span className="cell-with-icon">
                        <Icon name="users" size={15} />
                        {role.user_count}
                      </span>
                    </td>
                    <td className="muted">{formatDate(role.created_at)}</td>
                    <td className="align-right">
                      {role.is_system ? (
                        <span className="lock-note">
                          <Icon name="shield" size={14} />
                          Protected
                        </span>
                      ) : (
                        <div className="row-actions">
                          <button
                            className="icon-button action-button"
                            onClick={() => setEditing(role)}
                            title={`Rename ${role.name}`}
                            aria-label={`Rename ${role.name}`}
                          >
                            <Icon name="edit" size={17} />
                          </button>
                          <button
                            className="icon-button action-button danger"
                            onClick={() => setDeleting(role)}
                            title={`Delete ${role.name}`}
                            aria-label={`Delete ${role.name}`}
                          >
                            <Icon name="trash" size={17} />
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal
        open={editing !== null}
        title={editing?.id ? "Rename role" : "New role"}
        subtitle={editing?.id ? editing.name : "Custom roles have standard user access."}
        onClose={() => setEditing(null)}
      >
        {editing !== null && (
          <RoleForm
            key={editing.id ?? "new"}
            role={editing.id ? editing : null}
            onSubmit={handleSave}
            onCancel={() => setEditing(null)}
          />
        )}
      </Modal>

      <ConfirmDialog
        open={deleting !== null}
        title="Delete role"
        message={
          deleting &&
          (deleting.user_count
            ? `${deleting.name} is assigned to ${deleting.user_count} user(s). Reassign them first, then delete the role.`
            : `Delete the ${deleting.name} role? This cannot be undone.`)
        }
        confirmLabel="Delete role"
        onConfirm={handleDelete}
        onClose={() => setDeleting(null)}
      />
    </section>
  );
}
