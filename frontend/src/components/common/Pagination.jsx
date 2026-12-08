export default function Pagination({ page, pages, total, pageSize, onChange }) {
  const from = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const to = Math.min(page * pageSize, total);

  return (
    <div className="pagination">
      <span className="muted">
        Showing <strong>{from}</strong>–<strong>{to}</strong> of <strong>{total}</strong>
      </span>
      {pages > 1 && (
        <div className="pagination-buttons">
          <button
            className="btn btn-secondary btn-sm"
            disabled={page <= 1}
            onClick={() => onChange(page - 1)}
          >
            Previous
          </button>
          <span className="pagination-page">
            {page} / {pages}
          </span>
          <button
            className="btn btn-secondary btn-sm"
            disabled={page >= pages}
            onClick={() => onChange(page + 1)}
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
