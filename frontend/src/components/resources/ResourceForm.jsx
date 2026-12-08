import { useState } from "react";
import { Link } from "react-router-dom";

import { LIMITS, RESOURCE_STATUSES } from "../../utils/constants";
import { fieldErrorsFromApi, validateResource } from "../../utils/validators";
import Button from "../common/Button";
import ErrorMessage from "../common/ErrorMessage";

const EMPTY = {
  name: "",
  typeId: "",
  location: "",
  capacity: "",
  description: "",
  status: "ACTIVE",
};

const toFormValues = (resource) =>
  resource
    ? {
        name: resource.name,
        typeId: String(resource.type.id),
        location: resource.location,
        capacity: String(resource.capacity),
        description: resource.description ?? "",
        status: resource.status,
      }
    : EMPTY;

/**
 * Create / edit form. `types` is the admin-managed list of resource types.
 * `onSubmit(payload)` must return a promise; API errors are shown
 * next to the related field when possible, otherwise above the buttons.
 */
export default function ResourceForm({ resource, types, onSubmit, onCancel }) {
  const [values, setValues] = useState(() => {
    const initial = toFormValues(resource);
    // New resource: preselect the first type so the common case is one click shorter.
    return initial.typeId || !types.length ? initial : { ...initial, typeId: String(types[0].id) };
  });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const setField = (name) => (e) => {
    setValues((v) => ({ ...v, [name]: e.target.value }));
    setErrors((errs) => ({ ...errs, [name === "typeId" ? "type_id" : name]: undefined }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);

    const clientErrors = validateResource(values);
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    setSubmitting(true);
    try {
      await onSubmit({
        name: values.name.trim(),
        type_id: Number(values.typeId),
        location: values.location.trim(),
        capacity: Number(values.capacity),
        description: values.description.trim() || null,
        status: values.status,
      });
    } catch (err) {
      if (err.code === "RESOURCE_NAME_TAKEN") {
        setErrors({ name: err.message });
      } else if (err.code === "INVALID_RESOURCE_TYPE") {
        setErrors({ type_id: err.message });
      } else {
        const apiFieldErrors = fieldErrorsFromApi(err);
        if (Object.keys(apiFieldErrors).length) setErrors(apiFieldErrors);
        else setFormError(err);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const field = (name, label, input) => (
    <div className="form-field">
      <label htmlFor={`resource-${name}`}>{label}</label>
      {input}
      {errors[name] && <span className="field-error">{errors[name]}</span>}
    </div>
  );

  return (
    <form onSubmit={handleSubmit} noValidate>
      {field(
        "name",
        "Name *",
        <input
          id="resource-name"
          className={`input ${errors.name ? "input-invalid" : ""}`}
          value={values.name}
          onChange={setField("name")}
          maxLength={LIMITS.NAME_MAX}
          autoFocus
        />
      )}
      <div className="form-row">
        {field(
          "type_id",
          "Type *",
          <select
            id="resource-type_id"
            className={`input ${errors.type_id ? "input-invalid" : ""}`}
            value={values.typeId}
            onChange={setField("typeId")}
          >
            {!values.typeId && <option value="">Select a type...</option>}
            {types.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name}
              </option>
            ))}
          </select>
        )}
        {field(
          "capacity",
          "Capacity *",
          <input
            id="resource-capacity"
            type="number"
            min={LIMITS.CAPACITY_MIN}
            max={LIMITS.CAPACITY_MAX}
            step="1"
            className={`input ${errors.capacity ? "input-invalid" : ""}`}
            value={values.capacity}
            onChange={setField("capacity")}
          />
        )}
      </div>
      <div className="form-row">
        {field(
          "location",
          "Location *",
          <input
            id="resource-location"
            className={`input ${errors.location ? "input-invalid" : ""}`}
            value={values.location}
            onChange={setField("location")}
            maxLength={LIMITS.LOCATION_MAX}
            placeholder="e.g. Building A, Floor 2"
          />
        )}
        {field(
          "status",
          "Status",
          <select id="resource-status" className="input" value={values.status} onChange={setField("status")}>
            {RESOURCE_STATUSES.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        )}
      </div>
      {field(
        "description",
        "Description",
        <textarea
          id="resource-description"
          className="input"
          rows={3}
          value={values.description}
          onChange={setField("description")}
          maxLength={LIMITS.DESCRIPTION_MAX}
          placeholder="Equipment, notes..."
        />
      )}

      {types.length === 0 && (
        <div className="alert alert-info">
          <span className="alert-text">
            No resource types exist yet. <Link to="/admin/resource-types">Create a type</Link> first.
          </span>
        </div>
      )}
      <ErrorMessage error={formError} />

      <div className="form-actions">
        <Button variant="secondary" onClick={onCancel} disabled={submitting}>
          Cancel
        </Button>
        <Button type="submit" loading={submitting}>
          {resource ? "Save changes" : "Create resource"}
        </Button>
      </div>
    </form>
  );
}
