import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <section className="not-found">
      <span className="not-found-code">404</span>
      <h1>Page not found</h1>
      <p className="page-subtitle">The page you are looking for does not exist or has been moved.</p>
      <Link to="/" className="btn btn-primary btn-md">
        Back to dashboard
      </Link>
    </section>
  );
}
