import { useState } from "react";

import { normalizeRoleName, validateRoleName } from "../../utils/validators";
import Button from "../common/Button";
import ErrorMessage from "../common/ErrorMessage";

export default function RoleForm({ role, onSubmit, onCancel }) {
  const [name, setName] = useState(role?.name ?? "");
  const [error, setError] = useState();
  const [formError, setFormError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const preview = normalizeRoleName(name);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);
    const validation = validateRoleName(name);
    setError(validation);
    if (validation) return;

    setSubmitting(true);
    try {
      await onSubmit(preview);
    } catch (err) {
      if (err.code === "ROLE_NAME_TAKEN" || err.code === "VALIDATION_ERROR") {
        setError(err.code === "ROLE_NAME_TAKEN" ? err.message : err.details?.[0]?.message);
      } else {
        setFormError(err);
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} noValidate>
      <div className="form-field">
        <label htmlFor="role-name">Role name *</label>
        <input
          id="role-name"
          className={`input ${error ? "input-invalid" : ""}`}
          value={name}
          onChange={(e) => {
            setName(e.target.value);
            setError(undefined);
          }}
          placeholder="e.g. Manager, Front desk"
          maxLength={50}
          autoFocus
        />
        {error ? (
          <span className="field-error">{error}</span>
        ) : (
          <span className="field-hint">
            {preview ? (
              <>
                Saved as <code className="code-tag">{preview}</code>
              </>
            ) : (
              "Letters, numbers and underscores. Spaces become underscores."
            )}
          </span>
        )}
      </div>

      <ErrorMessage error={formError} />

      <div className="form-actions">
        <Button variant="secondary" onClick={onCancel} disabled={submitting}>
          Cancel
        </Button>
        <Button type="submit" loading={submitting}>
          {role ? "Save" : "Create role"}
        </Button>
      </div>
    </form>
  );
}
