import Icon from "./Icon";

/**
 * Generic search box + dropdown filters.
 * filters: [{ name, label, options: [{value, label}] }]
 * children: extra controls (e.g. a date picker); `extraActive` marks them as filtering.
 */
export default function SearchFilterBar({
  search,
  onSearchChange,
  searchPlaceholder,
  filters,
  values,
  onFilterChange,
  onReset,
  children,
  extraActive = false,
}) {
  const hasActiveFilters = search || extraActive || filters.some((f) => values[f.name]);

  return (
    <div className="filter-bar">
      <div className="search-input">
        <Icon name="search" />
        <input
          type="search"
          className="input"
          placeholder={searchPlaceholder}
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
          aria-label="Search"
        />
      </div>
      {filters.map((filter) => (
        <select
          key={filter.name}
          className="input filter-select"
          value={values[filter.name]}
          onChange={(e) => onFilterChange(filter.name, e.target.value)}
          aria-label={filter.label}
        >
          <option value="">All {filter.label.toLowerCase()}</option>
          {filter.options.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
      ))}
      {children}
      {hasActiveFilters && (
        <button className="btn btn-ghost btn-sm" onClick={onReset}>
          <Icon name="close" size={15} />
          Clear
        </button>
      )}
    </div>
  );
}
