import { useCallback, useEffect, useState } from "react";

/**
 * Loads a page of items with `fetchPage(params)` and reloads whenever params change.
 * Responses from outdated requests are ignored, so fast typing never shows stale results.
 * `fetchPage` must be a stable function (e.g. an api module method).
 */
export default function usePagedList(fetchPage, params) {
  const [data, setData] = useState({ items: [], total: 0, page: 1, pages: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  const paramsKey = JSON.stringify(params);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    fetchPage(JSON.parse(paramsKey))
      .then((result) => active && setData(result))
      .catch((err) => active && setError(err))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [fetchPage, paramsKey, reloadKey]);

  const reload = useCallback(() => setReloadKey((k) => k + 1), []);

  return { data, loading, error, reload };
}
