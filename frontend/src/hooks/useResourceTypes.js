import { useCallback, useEffect, useState } from "react";

import { resourceTypeApi } from "../api/resourceTypeApi";

/** All resource types (with resource counts), sorted by name. Small list: no pagination. */
export default function useResourceTypes() {
  const [types, setTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    resourceTypeApi
      .list()
      .then((result) => active && setTypes(result))
      .catch((err) => active && setError(err))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [reloadKey]);

  const reload = useCallback(() => setReloadKey((k) => k + 1), []);

  return { types, loading, error, reload };
}
