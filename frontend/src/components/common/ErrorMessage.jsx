import Icon from "./Icon";

/** Shows a normalized API error ({ message }) or a plain string. Renders nothing if empty. */
export default function ErrorMessage({ error, onRetry }) {
  if (!error) return null;
  const message = typeof error === "string" ? error : error.message;

  return (
    <div className="alert alert-error" role="alert">
      <Icon name="alert" />
      <span className="alert-text">{message}</span>
      {onRetry && (
        <button className="link-button" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  );
}
