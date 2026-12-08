// Enum values must match the backend (app/models/enums.py).

// Resource types are managed by admins (/admin/resource-types). These are the icons
// an admin can pick for a type; they must exist in components/common/Icon.jsx.
export const TYPE_ICON_CHOICES = [
  "door",
  "presentation",
  "monitor",
  "package",
  "building",
  "users",
  "car",
  "book",
  "camera",
  "coffee",
  "wrench",
  "key",
  "mapPin",
  "calendar",
  "shapes",
];

export const RESOURCE_STATUSES = [
  { value: "ACTIVE", label: "Active" },
  { value: "INACTIVE", label: "Disabled" },
  { value: "MAINTENANCE", label: "Maintenance" },
];

export const BOOKING_STATUSES = [
  { value: "PENDING", label: "Pending" },
  { value: "CONFIRMED", label: "Confirmed" },
  { value: "CANCELLED", label: "Cancelled" },
];

const toMap = (options, key) => Object.fromEntries(options.map((o) => [o.value, o[key]]));

export const RESOURCE_STATUS_LABELS = toMap(RESOURCE_STATUSES, "label");
export const BOOKING_STATUS_LABELS = toMap(BOOKING_STATUSES, "label");

export const DEFAULT_PAGE_SIZE = 10;

// Validation limits (mirror backend schemas).
export const LIMITS = {
  NAME_MAX: 120,
  LOCATION_MAX: 200,
  DESCRIPTION_MAX: 2000,
  CAPACITY_MIN: 1,
  CAPACITY_MAX: 10000,
};

export const BOOKING_ACTION_LABELS = {
  CREATED: "Booked",
  UPDATED: "Modified",
  STATUS_CHANGED: "Status changed",
  CANCELLED: "Cancelled",
};

// Booking rules (mirror backend settings in app/core/config.py).
export const BOOKING_RULES = {
  SLOT_MINUTES: 15,
  MIN_DURATION_MINUTES: 15,
  MAX_DURATION_HOURS: 12,
  MAX_ADVANCE_DAYS: 90,
  TITLE_MAX: 200,
  NOTES_MAX: 2000,
  REASON_MAX: 500,
};
