import { useEffect, useRef, useState } from "react";

import { resourceTypeApi } from "../api/resourceTypeApi";
import Button from "../components/common/Button";
import ConfirmDialog from "../components/common/ConfirmDialog";
import ErrorMessage from "../components/common/ErrorMessage";
import Icon from "../components/common/Icon";
import Loader from "../components/common/Loader";
import Modal from "../components/common/Modal";
import ResourceTypeForm from "../components/resourceTypes/ResourceTypeForm";
import TypeIcon from "../components/resources/TypeIcon";
import useResourceTypes from "../hooks/useResourceTypes";
import { formatDate } from "../utils/dateUtils";

export default function ResourceTypesPage() {
  const { types, loading, error, reload } = useResourceTypes();
  const [editing, setEditing] = useState(null); // null = closed, {} = create, type = edit
  const [deleting, setDeleting] = useState(null);
  const [notice, setNotice] = useState(null);

  const noticeTimer = useRef(null);
  useEffect(() => () => clearTimeout(noticeTimer.current), []);
  const showNotice = (message) => {
    setNotice(message);
    clearTimeout(noticeTimer.current);
    noticeTimer.current = setTimeout(() => setNotice(null), 3500);
  };

  const handleSave = async (data) => {
    if (editing?.id) {
      await resourceTypeApi.update(editing.id, data);
      showNotice(`"${data.name}" updated.`);
    } else {
      await resourceTypeApi.create(data);
      showNotice(`"${data.name}" created.`);
    }
    setEditing(null);
    reload();
  };

  const handleDelete = async () => {
    await resourceTypeApi.remove(deleting.id);
    showNotice(`"${deleting.name}" deleted.`);
    reload();
  };

  return (
    <section>
      <div className="page-header">
        <div>
          <h1>Resource types</h1>
          <p className="page-subtitle">
            The categories offered when creating a resource, such as rooms or equipment.
          </p>
        </div>
        <Button icon="plus" onClick={() => setEditing({})}>
          New type
        </Button>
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
        ) : loading && types.length === 0 ? (
          <Loader label="Loading resource types..." />
        ) : types.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state-icon">
              <Icon name="shapes" size={26} />
            </span>
            <h3>No resource types yet</h3>
            <p>Create at least one type before adding resources.</p>
            <Button icon="plus" onClick={() => setEditing({})}>
              Create a type
            </Button>
          </div>
        ) : (
          <div className={`table-scroll ${loading ? "is-refreshing" : ""}`}>
            <table className="table">
              <thead>
                <tr>
                  <th>Type</th>
                  <th>Resources</th>
                  <th>Created</th>
                  <th className="align-right">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {types.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <div className="resource-cell">
                        <TypeIcon type={t} />
                        <span className="cell-title">{t.name}</span>
                      </div>
                    </td>
                    <td>
                      <span className="cell-with-icon">
                        <Icon name="building" size={15} />
                        {t.resource_count}
                      </span>
                    </td>
                    <td className="muted">{formatDate(t.created_at)}</td>
                    <td className="align-right">
                      <div className="row-actions">
                        <button
                          className="icon-button action-button"
                          onClick={() => setEditing(t)}
                          title={`Edit ${t.name}`}
                          aria-label={`Edit ${t.name}`}
                        >
                          <Icon name="edit" size={17} />
                        </button>
                        <button
                          className="icon-button action-button danger"
                          onClick={() => setDeleting(t)}
                          title={`Delete ${t.name}`}
                          aria-label={`Delete ${t.name}`}
                        >
                          <Icon name="trash" size={17} />
                        </button>
                      </div>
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
        title={editing?.id ? "Edit resource type" : "New resource type"}
        subtitle={editing?.id ? editing.name : "It will appear in the Type list when creating resources."}
        onClose={() => setEditing(null)}
      >
        {editing !== null && (
          <ResourceTypeForm
            key={editing.id ?? "new"}
            resourceType={editing.id ? editing : null}
            onSubmit={handleSave}
            onCancel={() => setEditing(null)}
          />
        )}
      </Modal>

      <ConfirmDialog
        open={deleting !== null}
        title="Delete resource type"
        message={
          deleting &&
          (deleting.resource_count
            ? `"${deleting.name}" is used by ${deleting.resource_count} resource(s). Change their type first, then delete it.`
            : `Delete "${deleting.name}"? This cannot be undone.`)
        }
        confirmLabel="Delete type"
        onConfirm={handleDelete}
        onClose={() => setDeleting(null)}
      />
    </section>
  );
}
