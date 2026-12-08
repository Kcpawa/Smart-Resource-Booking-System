import { useState } from "react";

import { fieldErrorsFromApi, passwordError } from "../../utils/validators";
import Button from "../common/Button";
import ErrorMessage from "../common/ErrorMessage";

export default function PasswordResetForm({ onSubmit, onCancel }) {
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);
    const next = {};
    const pwError = passwordError(password);
    if (pwError) next.password = pwError;
    if (confirm !== password) next.confirm = "Passwords do not match.";
    setErrors(next);
    if (Object.keys(next).length) return;

    setSubmitting(true);
    try {
      await onSubmit(password);
    } catch (err) {
      const apiErrors = fieldErrorsFromApi(err);
      if (apiErrors.password) setErrors({ password: apiErrors.password });
      else setFormError(err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} noValidate>
      <div className="form-field">
        <label htmlFor="reset-password">New password</label>
        <input
          id="reset-password"
          type="password"
          className={`input ${errors.password ? "input-invalid" : ""}`}
          value={password}
          onChange={(e) => {
            setPassword(e.target.value);
            setErrors((x) => ({ ...x, password: undefined }));
          }}
          autoComplete="new-password"
          autoFocus
        />
        {errors.password ? (
          <span className="field-error">{errors.password}</span>
        ) : (
          <span className="field-hint">8+ characters, a letter and a number.</span>
        )}
      </div>
      <div className="form-field">
        <label htmlFor="reset-confirm">Confirm new password</label>
        <input
          id="reset-confirm"
          type="password"
          className={`input ${errors.confirm ? "input-invalid" : ""}`}
          value={confirm}
          onChange={(e) => {
            setConfirm(e.target.value);
            setErrors((x) => ({ ...x, confirm: undefined }));
          }}
          autoComplete="new-password"
        />
        {errors.confirm && <span className="field-error">{errors.confirm}</span>}
      </div>

      <ErrorMessage error={formError} />

      <div className="form-actions">
        <Button variant="secondary" onClick={onCancel} disabled={submitting}>
          Cancel
        </Button>
        <Button type="submit" icon="key" loading={submitting}>
          Set password
        </Button>
      </div>
    </form>
  );
}
