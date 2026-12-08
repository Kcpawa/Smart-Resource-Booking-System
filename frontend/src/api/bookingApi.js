import client from "./client";
import { cleanParams } from "./params";

export const bookingApi = {
  list: (params = {}) => client.get("/bookings", { params: cleanParams(params) }).then((r) => r.data),
  get: (id) => client.get(`/bookings/${id}`).then((r) => r.data),
  create: (data) => client.post("/bookings", data).then((r) => r.data),
  /** `data.version` must be the version that was loaded (optimistic locking). */
  update: (id, data) => client.patch(`/bookings/${id}`, data).then((r) => r.data),
  cancel: (id, reason) =>
    client.post(`/bookings/${id}/cancel`, { reason: reason || null }).then((r) => r.data),
  confirm: (id) => client.post(`/bookings/${id}/confirm`).then((r) => r.data),
  history: (id) => client.get(`/bookings/${id}/history`).then((r) => r.data),
};
