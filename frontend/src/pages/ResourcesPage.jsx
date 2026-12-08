import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { resourceApi } from "../api/resourceApi";
import Button from "../components/common/Button";
import ConfirmDialog from "../components/common/ConfirmDialog";
import ErrorMessage from "../components/common/ErrorMessage";
import Icon from "../components/common/Icon";
import Loader from "../components/common/Loader";
import Modal from "../components/common/Modal";
import Pagination from "../components/common/Pagination";
import SearchFilterBar from "../components/common/SearchFilterBar";
import ResourceForm from "../components/resources/ResourceForm";
import ResourceTable from "../components/resources/ResourceTable";
import { useAuth } from "../context/AuthContext";
import useDebounce from "../hooks/useDebounce";
import useResources from "../hooks/useResources";
import useResourceTypes from "../hooks/useResourceTypes";
import { DEFAULT_PAGE_SIZE, RESOURCE_STATUSES } from "../utils/constants";

const EMPTY_FILTERS = { type_id: "", status: "" };

export default function ResourcesPage() {
  const { isAdmin } = useAuth();
  const navigate = useNavigate();
  const { types, error: typesError } = useResourceTypes();
  const filterDefs = [
    { name: "type_id", label: "Types", options: types.map((t) => ({ value: String(t.id), label: t.name })) },
    { name: "status", label: "Statuses", options: RESOURCE_STATUSES },
  ];
  const [search, setSearch] = useState("");
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [sort, setSort] = useState({ sortBy: "name", sortOrder: "asc" });
  const [page, setPage] = useState(1);

  const [editing, setEditing] = useState(null); // null = closed, {} = create, resource = edit
  const [deleting, setDeleting] = useState(null);
  const [statusBusyId, setStatusBusyId] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [notice, setNotice] = useState(null);

  const debouncedSearch = useDebounce(search.trim());
  const { data, loading, error, reload } = useResources({
    search: debouncedSearch,
    ...filters,
    sort_by: sort.sortBy,
    sort_order: sort.sortOrder,
    page,
    page_size: DEFAULT_PAGE_SIZE,
  });

  // Any change to the query goes back to page 1.
  const updateSearch = (value) => {
    setSearch(value);
    setPage(1);
  };
  const updateFilter = (name, value) => {
    setFilters((f) => ({ ...f, [name]: value }));
    setPage(1);
  };
  const resetFilters = () => {
    setSearch("");
    setFilters(EMPTY_FILTERS);
    setPage(1);
  };
  const updateSort = (sortBy, sortOrder) => {
    setSort({ sortBy, sortOrder });
    setPage(1);
  };

  const noticeTimer = useRef(null);
  useEffect(() => () => clearTimeout(noticeTimer.current), []);
  const showNotice = (message) => {
    setActionError(null);
    setNotice(message);
    clearTimeout(noticeTimer.current);
    noticeTimer.current = setTimeout(() => setNotice(null), 3000);
  };

  const handleSave = async (payload) => {
    const isEdit = Boolean(editing?.id);
    if (isEdit) {
      const { status, ...details } = payload;
      await resourceApi.update(editing.id, details);
      if (status !== editing.status) await resourceApi.setStatus(editing.id, status);
    } else {
      await resourceApi.create(payload);
    }
    setEditing(null);
    showNotice(isEdit ? `"${payload.name}" updated.` : `"${payload.name}" created.`);
    reload();
  };

  const handleToggleStatus = async (resource) => {
    const next = resource.status === "ACTIVE" ? "INACTIVE" : "ACTIVE";
    setStatusBusyId(resource.id);
    setActionError(null);
    try {
      await resourceApi.setStatus(resource.id, next);
      showNotice(`"${resource.name}" ${next === "ACTIVE" ? "enabled" : "disabled"}.`);
      reload();
    } catch (err) {
      setActionError(err);
    } finally {
      setStatusBusyId(null);
    }
  };

  const handleDelete = async () => {
    await resourceApi.remove(deleting.id);
    showNotice(`"${deleting.name}" deleted.`);
    // If we removed the last item on this page, step back a page.
    if (data.items.length === 1 && page > 1) setPage(page - 1);
    else reload();
  };

  const hasQuery = Boolean(debouncedSearch || filters.type_id || filters.status);

  return (
    <section>
      <div className="page-header">
        <div>
          <h1>Resources</h1>
          <p className="page-subtitle">Meeting rooms, halls, workstations and other bookable facilities.</p>
        </div>
        {isAdmin && (
          <div className="header-actions">
            <Button variant="secondary" icon="shapes" onClick={() => navigate("/admin/resource-types")}>
              Manage types
            </Button>
            <Button icon="plus" onClick={() => setEditing({})}>
              New resource
            </Button>
          </div>
        )}
      </div>

      {notice && (
        <div className="alert alert-success" role="status">
          <Icon name="checkCircle" />
          <span className="alert-text">{notice}</span>
        </div>
      )}
      <ErrorMessage error={actionError} />
      <ErrorMessage error={typesError} />

      <div className="card">
        <SearchFilterBar
          search={search}
          onSearchChange={updateSearch}
          searchPlaceholder="Search name, location or description..."
          filters={filterDefs}
          values={filters}
          onFilterChange={updateFilter}
          onReset={resetFilters}
        />

        {error ? (
          <div className="card-section">
            <ErrorMessage error={error} onRetry={reload} />
          </div>
        ) : loading && data.items.length === 0 ? (
          <Loader label="Loading resources..." />
        ) : data.items.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state-icon">
              <Icon name={hasQuery ? "search" : "building"} size={26} />
            </span>
            {hasQuery ? (
              <>
                <h3>No matching resources</h3>
                <p>Try a different search term or clear the filters.</p>
                <Button variant="secondary" onClick={resetFilters}>
                  Clear filters
                </Button>
              </>
            ) : (
              <>
                <h3>No resources yet</h3>
                {isAdmin ? (
                  <>
                    <p>Add meeting rooms, halls or workstations so people can start booking.</p>
                    <Button icon="plus" onClick={() => setEditing({})}>
                      Create your first resource
                    </Button>
                  </>
                ) : (
                  <p>An administrator needs to add resources before they can be booked.</p>
                )}
              </>
            )}
          </div>
        ) : (
          <div className={loading ? "is-refreshing" : ""}>
            <ResourceTable
              resources={data.items}
              sort={sort}
              onSort={updateSort}
              onEdit={setEditing}
              onToggleStatus={handleToggleStatus}
              onDelete={setDeleting}
              onBook={(r) => navigate(`/bookings/new?resource=${r.id}`)}
              busyId={statusBusyId}
              canManage={isAdmin}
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
        title={editing?.id ? "Edit resource" : "New resource"}
        subtitle={editing?.id ? editing.name : "Add a room, hall, workstation or other facility."}
        onClose={() => setEditing(null)}
      >
        {editing !== null && (
          <ResourceForm
            key={editing.id ?? "new"}
            resource={editing.id ? editing : null}
            types={types}
            onSubmit={handleSave}
            onCancel={() => setEditing(null)}
          />
        )}
      </Modal>

      <ConfirmDialog
        open={deleting !== null}
        title="Delete resource"
        message={
          deleting &&
          `Delete "${deleting.name}"? This cannot be undone. Resources that have bookings cannot be deleted. Disable them instead.`
        }
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onClose={() => setDeleting(null)}
      />
    </section>
  );
}
