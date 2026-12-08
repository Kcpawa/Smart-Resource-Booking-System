import client from "./client";

export const roleApi = {
  list: () => client.get("/roles").then((r) => r.data),
  create: (name) => client.post("/roles", { name }).then((r) => r.data),
  rename: (id, name) => client.patch(`/roles/${id}`, { name }).then((r) => r.data),
  remove: (id) => client.delete(`/roles/${id}`),
};
