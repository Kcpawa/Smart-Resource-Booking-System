import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import AuthLayout from "../components/auth/AuthLayout";
import Button from "../components/common/Button";
import ErrorMessage from "../components/common/ErrorMessage";
import Icon from "../components/common/Icon";
import { useAuth } from "../context/AuthContext";
import { validateLogin } from "../utils/validators";

export default function LoginPage() {
  const { login, sessionExpired } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from?.pathname ?? "/";
  // Set by the register page after a successful sign-up.
  const registeredEmail = location.state?.registeredEmail;

  const [values, setValues] = useState({ email: registeredEmail ?? "", password: "" });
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
    const clientErrors = validateLogin(values);
    setErrors(clientErrors);
    if (Object.keys(clientErrors).length) return;

    setSubmitting(true);
    try {
      await login(values.email.trim(), values.password);
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setFormError(err);
      setValues((v) => ({ ...v, password: "" }));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout title="Welcome back" subtitle="Sign in to book and manage resources.">
      <form onSubmit={handleSubmit} noValidate>
        {registeredEmail && !formError && (
          <div className="alert alert-success" role="status">
            <Icon name="checkCircle" />
            <span className="alert-text">Your account has been created. Please sign in.</span>
          </div>
        )}
        {sessionExpired && (
          <div className="alert alert-info" role="status">
            <Icon name="info" />
            <span className="alert-text">Your session has expired. Please sign in again.</span>
          </div>
        )}
        <ErrorMessage error={formError} />

        <div className="form-field">
          <label htmlFor="login-email">Email</label>
          <input
            id="login-email"
            type="email"
            autoComplete="email"
            className={`input ${errors.email ? "input-invalid" : ""}`}
            value={values.email}
            onChange={setField("email")}
            autoFocus={!registeredEmail}
          />
          {errors.email && <span className="field-error">{errors.email}</span>}
        </div>

        <div className="form-field">
          <label htmlFor="login-password">Password</label>
          <input
            id="login-password"
            type="password"
            autoComplete="current-password"
            className={`input ${errors.password ? "input-invalid" : ""}`}
            value={values.password}
            onChange={setField("password")}
            autoFocus={Boolean(registeredEmail)}
          />
          {errors.password && <span className="field-error">{errors.password}</span>}
        </div>

        <Button type="submit" loading={submitting} className="btn-block">
          Sign in
        </Button>

        <p className="auth-switch">
          No account yet? <Link to="/register">Create one</Link>
        </p>
      </form>
    </AuthLayout>
  );
}
