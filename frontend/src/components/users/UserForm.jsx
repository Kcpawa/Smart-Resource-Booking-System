import { useState } from "react";

import { fieldErrorsFromApi, validateUserForm } from "../../utils/validators";
import Button from "../common/Button";
import ErrorMessage from "../common/ErrorMessage";
import Toggle from "../common/Toggle";

// Backend field names -> form field names
const API_FIELDS = { full_name: "fullName", email: "email", password: "password", role_id: "roleId" };

const toFormValues = (user, defaultRoleId) => ({
  fullName: user?.full_name ?? "",
  email: user?.email ?? "",
  roleId: String(user?.role_id ?? defaultRoleId ?? ""),
  isActive: user?.is_active ?? true,
  password: "",
  confirmPassword: "",
});

/**
 * Create / edit a user. When editing yourself, role and active status are locked
 * (the backend enforces the same rule).
 */
export default function UserForm({ user, roles, isSelf = false, onSubmit, onCancel }) {
  const isCreate = !user;
  const defaultRoleId = roles.find((r) => r.name === "USER")?.id;
  const [values, setValues] = useState(() => toFormValues(user, defaultRoleId));
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const set = (name, value) => {
    setValues((v) => ({ ...v, [name]: value }));
    setErrors((errs) => ({ ...errs, [name]: undefined }));
  };
  const onInput = (name) => (e) => set(name, e.target.value);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);
    const clientErrors = validateUserForm(values, { isCreate });
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    const payload = {
      full_name: values.fullName.trim(),
      email: values.email.trim(),
      role_id: Number(values.roleId),
      is_active: values.isActive,
    };
    if (isCreate) payload.password = values.password;
    if (isSelf) {
      delete payload.role_id;
      delete payload.is_active;
    }

    setSubmitting(true);
    try {
      await onSubmit(payload);
    } catch (err) {
      if (err.code === "EMAIL_TAKEN") setErrors({ email: err.message });
      else if (err.code === "INVALID_ROLE") setErrors({ roleId: err.message });
      else {
        const apiErrors = Object.fromEntries(
          Object.entries(fieldErrorsFromApi(err)).map(([f, msg]) => [API_FIELDS[f] ?? f, msg])
        );
        if (Object.keys(apiErrors).length) setErrors(apiErrors);
        else setFormError(err);
      }
    } finally {
      setSubmitting(false);
    }
  };

  const field = (name, label, input, hint) => (
    <div className="form-field">
      <label htmlFor={`user-${name}`}>{label}</label>
      {input}
      {errors[name] ? (
        <span className="field-error">{errors[name]}</span>
      ) : (
        hint && <span className="field-hint">{hint}</span>
      )}
    </div>
  );

  const inputClass = (name) => `input ${errors[name] ? "input-invalid" : ""}`;

  return (
    <form onSubmit={handleSubmit} noValidate>
      <div className="form-row">
        {field(
          "fullName",
          "Full name *",
          <input
            id="user-fullName"
            className={inputClass("fullName")}
            value={values.fullName}
            onChange={onInput("fullName")}
            autoComplete="off"
            autoFocus
          />
        )}
        {field(
          "email",
          "Email *",
          <input
            id="user-email"
            type="email"
            className={inputClass("email")}
            value={values.email}
            onChange={onInput("email")}
            autoComplete="off"
          />
        )}
      </div>

      {field(
        "roleId",
        "Role *",
        <select
          id="user-roleId"
          className={inputClass("roleId")}
          value={values.roleId}
          onChange={onInput("roleId")}
          disabled={isSelf}
        >
          <option value="" disabled>
            Select a role
          </option>
          {roles.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name}
            </option>
          ))}
        </select>,
        isSelf
          ? "You cannot change your own role."
          : "ADMIN grants full access; other roles are regular users."
      )}

      {isCreate && (
        <div className="form-row">
          {field(
            "password",
            "Password *",
            <input
              id="user-password"
              type="password"
              className={inputClass("password")}
              value={values.password}
              onChange={onInput("password")}
              autoComplete="new-password"
            />,
            "8+ characters, a letter and a number."
          )}
          {field(
            "confirmPassword",
            "Confirm password *",
            <input
              id="user-confirmPassword"
              type="password"
              className={inputClass("confirmPassword")}
              value={values.confirmPassword}
              onChange={onInput("confirmPassword")}
              autoComplete="new-password"
            />
          )}
        </div>
      )}

      <Toggle
        id="user-isActive"
        checked={values.isActive}
        onChange={(checked) => set("isActive", checked)}
        disabled={isSelf}
        label="Active account"
        description={
          isSelf ? "You cannot disable your own account." : "Disabled users cannot sign in or use the app."
        }
      />

      <ErrorMessage error={formError} />

      <div className="form-actions">
        <Button variant="secondary" onClick={onCancel} disabled={submitting}>
          Cancel
        </Button>
        <Button type="submit" loading={submitting}>
          {isCreate ? "Create user" : "Save changes"}
        </Button>
      </div>
    </form>
  );
}
