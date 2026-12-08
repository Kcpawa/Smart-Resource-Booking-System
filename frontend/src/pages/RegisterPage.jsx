import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import AuthLayout from "../components/auth/AuthLayout";
import Button from "../components/common/Button";
import ErrorMessage from "../components/common/ErrorMessage";
import { useAuth } from "../context/AuthContext";
import { fieldErrorsFromApi, validateRegistration } from "../utils/validators";

// Backend field names -> form field names
const API_FIELD_MAP = { full_name: "fullName", email: "email", password: "password" };

const FIELDS = [
  { name: "fullName", label: "Full name", type: "text", autoComplete: "name" },
  { name: "email", label: "Email", type: "email", autoComplete: "email" },
  {
    name: "password",
    label: "Password",
    type: "password",
    autoComplete: "new-password",
    hint: "At least 8 characters, with a letter and a number.",
  },
  { name: "confirmPassword", label: "Confirm password", type: "password", autoComplete: "new-password" },
];

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [values, setValues] = useState({ fullName: "", email: "", password: "", confirmPassword: "" });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const setField = (name) => (e) => {
    setValues((v) => ({ ...v, [name]: e.target.value }));
    setErrors((errs) => ({ ...errs, [name]: undefined }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setFormError(null);
    const clientErrors = validateRegistration(values);
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    setSubmitting(true);
    try {
      await register({
        full_name: values.fullName.trim(),
        email: values.email.trim(),
        password: values.password,
      });
      navigate("/login", { replace: true, state: { registeredEmail: values.email.trim() } });
    } catch (err) {
      if (err.code === "EMAIL_TAKEN") {
        setErrors({ email: err.message });
      } else {
        const apiErrors = fieldErrorsFromApi(err);
        const mapped = Object.fromEntries(
          Object.entries(apiErrors).map(([field, msg]) => [API_FIELD_MAP[field] ?? field, msg])
        );
        if (Object.keys(mapped).length) setErrors(mapped);
        else setFormError(err);
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout title="Create your account" subtitle="Start booking meeting rooms, halls and workstations.">
      <form onSubmit={handleSubmit} noValidate>
        <ErrorMessage error={formError} />

        {FIELDS.map((f, i) => (
          <div className="form-field" key={f.name}>
            <label htmlFor={`register-${f.name}`}>{f.label}</label>
            <input
              id={`register-${f.name}`}
              type={f.type}
              autoComplete={f.autoComplete}
              className={`input ${errors[f.name] ? "input-invalid" : ""}`}
              value={values[f.name]}
              onChange={setField(f.name)}
              autoFocus={i === 0}
            />
            {errors[f.name] ? (
              <span className="field-error">{errors[f.name]}</span>
            ) : (
              f.hint && <span className="field-hint">{f.hint}</span>
            )}
          </div>
        ))}

        <Button type="submit" loading={submitting} className="btn-block">
          Create account
        </Button>

        <p className="auth-switch">
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </form>
    </AuthLayout>
  );
}
