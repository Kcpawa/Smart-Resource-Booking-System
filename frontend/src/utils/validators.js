// Client-side validation gives instant feedback. The backend validates again
// and remains the source of truth.

import { LIMITS } from "./constants";

/** Returns an object of { field: message }; empty object means valid. */
export function validateResource(values) {
  const errors = {};
  const name = values.name.trim();
  const location = values.location.trim();
  const capacity = Number(values.capacity);

  if (!name) errors.name = "Name is required.";
  else if (name.length > LIMITS.NAME_MAX) errors.name = `Name must be at most ${LIMITS.NAME_MAX} characters.`;

  if (!values.typeId) errors.type_id = "Select a type.";

  if (!location) errors.location = "Location is required.";
  else if (location.length > LIMITS.LOCATION_MAX)
    errors.location = `Location must be at most ${LIMITS.LOCATION_MAX} characters.`;

  if (values.capacity === "" || values.capacity === null) errors.capacity = "Capacity is required.";
  else if (!Number.isInteger(capacity)) errors.capacity = "Capacity must be a whole number.";
  else if (capacity < LIMITS.CAPACITY_MIN || capacity > LIMITS.CAPACITY_MAX)
    errors.capacity = `Capacity must be between ${LIMITS.CAPACITY_MIN} and ${LIMITS.CAPACITY_MAX}.`;

  if (values.description.length > LIMITS.DESCRIPTION_MAX)
    errors.description = `Description must be at most ${LIMITS.DESCRIPTION_MAX} characters.`;

  return errors;
}

/**
 * Converts a backend VALIDATION_ERROR ({details: [{field, message}]}) into
 * { field: message } so errors can be shown next to the matching input.
 */
export function fieldErrorsFromApi(apiError) {
  if (apiError?.code !== "VALIDATION_ERROR" || !Array.isArray(apiError.details)) return {};
  return Object.fromEntries(apiError.details.map((d) => [d.field, d.message]));
}

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
export const PASSWORD_MIN_LENGTH = 8;

export function validateLogin({ email, password }) {
  const errors = {};
  if (!email.trim()) errors.email = "Email is required.";
  else if (!EMAIL_PATTERN.test(email.trim())) errors.email = "Enter a valid email address.";
  if (!password) errors.password = "Password is required.";
  return errors;
}

/** Mirrors backend rules: 8+ chars, at least one letter and one number, max 72 bytes. */
export function validateRegistration({ fullName, email, password, confirmPassword }) {
  const errors = validateLogin({ email, password });
  if (fullName.trim().length < 2) errors.fullName = "Enter your full name (at least 2 characters).";

  if (password) {
    const pwError = passwordError(password);
    if (pwError) errors.password = pwError;
  }
  if (confirmPassword !== password) errors.confirmPassword = "Passwords do not match.";
  return errors;
}

/** Mirrors backend password rules. Returns an error message or undefined. */
export function passwordError(password) {
  if (!password) return "Password is required.";
  if (password.length < PASSWORD_MIN_LENGTH)
    return `Password must be at least ${PASSWORD_MIN_LENGTH} characters.`;
  if (!/\p{L}/u.test(password) || !/\p{Nd}/u.test(password))
    return "Password must contain at least one letter and one number.";
  if (new TextEncoder().encode(password).length > 72) return "Password is too long.";
  return undefined;
}

/** Admin user form. Password fields are only validated when creating. */
export function validateUserForm(values, { isCreate }) {
  const errors = {};
  if (values.fullName.trim().length < 2) errors.fullName = "Enter a full name (at least 2 characters).";
  if (!values.email.trim()) errors.email = "Email is required.";
  else if (!EMAIL_PATTERN.test(values.email.trim())) errors.email = "Enter a valid email address.";
  if (!values.roleId) errors.roleId = "Select a role.";
  if (isCreate) {
    const pwError = passwordError(values.password);
    if (pwError) errors.password = pwError;
    if (values.confirmPassword !== values.password) errors.confirmPassword = "Passwords do not match.";
  }
  return errors;
}

/** Role names become codes: "front desk" -> "FRONT_DESK". */
export const normalizeRoleName = (name) =>
  name
    .trim()
    .replace(/[\s-]+/g, "_")
    .toUpperCase();

export const RESOURCE_TYPE_NAME_MAX = 60;

export function validateResourceTypeName(name) {
  const value = name.trim();
  if (value.length < 2) return "Name must be at least 2 characters.";
  if (value.length > RESOURCE_TYPE_NAME_MAX)
    return `Name must be at most ${RESOURCE_TYPE_NAME_MAX} characters.`;
  return undefined;
}

export function validateRoleName(name) {
  const normalized = normalizeRoleName(name);
  if (!normalized) return "Role name is required.";
  if (!/^[A-Z][A-Z0-9_]{1,49}$/.test(normalized))
    return "Use 2–50 letters, numbers or underscores, starting with a letter.";
  return undefined;
}

/** Client-side mirror of the backend booking rules. `start`/`end` are Date objects (or null). */
export function validateBooking({ resourceId, title, notes, start, end }, rules, { now = new Date() } = {}) {
  const errors = {};
  if (!resourceId) errors.resource_id = "Choose a resource.";
  if (!title.trim()) errors.title = "Title is required.";
  else if (title.trim().length > rules.TITLE_MAX) errors.title = `At most ${rules.TITLE_MAX} characters.`;
  if (notes.length > rules.NOTES_MAX) errors.notes = `At most ${rules.NOTES_MAX} characters.`;

  if (!start || !end) {
    errors.time = "Choose a start and end time.";
  } else if (end <= start) {
    errors.time = "End time must be after start time.";
  } else if (start < now) {
    errors.time = "The start time has already passed.";
  } else {
    const minutes = (end - start) / 60000;
    if (minutes < rules.MIN_DURATION_MINUTES || minutes > rules.MAX_DURATION_HOURS * 60) {
      errors.time = `A booking must last between ${rules.MIN_DURATION_MINUTES} minutes and ${rules.MAX_DURATION_HOURS} hours.`;
    }
  }
  return errors;
}
