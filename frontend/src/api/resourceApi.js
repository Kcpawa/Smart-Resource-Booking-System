import client from "./client";
import { cleanParams } from "./params";

export const resourceApi = {
  list: (params = {}) => client.get("/resources", { params: cleanParams(params) }).then((r) => r.data),
  get: (id) => client.get(`/resources/${id}`).then((r) => r.data),
  create: (data) => client.post("/resources", data).then((r) => r.data),
  update: (id, data) => client.patch(`/resources/${id}`, data).then((r) => r.data),
  setStatus: (id, status) => client.patch(`/resources/${id}/status`, { status }).then((r) => r.data),
  remove: (id) => client.delete(`/resources/${id}`),
  /** Busy intervals between two Date/ISO values (max 31 days). */
  availability: (id, start, end) =>
    client
      .get(`/resources/${id}/availability`, {
        params: { start: new Date(start).toISOString(), end: new Date(end).toISOString() },
      })
      .then((r) => r.data),
};
