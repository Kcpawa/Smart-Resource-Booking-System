import { useState } from "react";

import { TYPE_ICON_CHOICES } from "../../utils/constants";
import { RESOURCE_TYPE_NAME_MAX, validateResourceTypeName } from "../../utils/validators";
import Button from "../common/Button";
import ErrorMessage from "../common/ErrorMessage";
import Icon from "../common/Icon";
import TypeIcon from "../resources/TypeIcon";

/** Create / edit a resource type: a display name plus an icon. */
export default function ResourceTypeForm({ resourceType, onSubmit, onCancel }) {
  const [name, setName] = useState(resourceType?.name ?? "");
  const [icon, setIcon] = useState(resourceType?.icon ?? "shapes");
  const [error, setError] = useState();
  const [formError, setFormError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);
    const validation = validateResourceTypeName(name);
    setError(validation);
    if (validation) return;

    setSubmitting(true);
    try {
      await onSubmit({ name: name.trim(), icon });
    } catch (err) {
      if (err.code === "RESOURCE_TYPE_NAME_TAKEN") setError(err.message);
      else if (err.code === "VALIDATION_ERROR") setError(err.details?.[0]?.message ?? err.message);
      else setFormError(err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} noValidate>
      <div className="form-field">
        <label htmlFor="type-name">Name *</label>
        <div className="type-name-row">
          <TypeIcon type={{ id: resourceType?.id ?? 1, icon }} />
          <input
            id="type-name"
            className={`input ${error ? "input-invalid" : ""}`}
            value={name}
            onChange={(e) => {
              setName(e.target.value);
              setError(undefined);
            }}
            placeholder="e.g. Parking Space, Lab, Projector"
            maxLength={RESOURCE_TYPE_NAME_MAX}
            autoFocus
          />
        </div>
        {error && <span className="field-error">{error}</span>}
      </div>

      <div className="form-field">
        <span className="label">Icon</span>
        <div className="icon-picker" role="radiogroup" aria-label="Icon">
          {TYPE_ICON_CHOICES.map((choice) => (
            <button
              key={choice}
              type="button"
              role="radio"
              aria-checked={icon === choice}
              aria-label={choice}
              title={choice}
              className={`icon-choice ${icon === choice ? "selected" : ""}`}
              onClick={() => setIcon(choice)}
            >
              <Icon name={choice} size={18} />
            </button>
          ))}
        </div>
      </div>

      <ErrorMessage error={formError} />

      <div className="form-actions">
        <Button variant="secondary" onClick={onCancel} disabled={submitting}>
          Cancel
        </Button>
        <Button type="submit" loading={submitting}>
          {resourceType ? "Save changes" : "Create type"}
        </Button>
      </div>
    </form>
  );
}
