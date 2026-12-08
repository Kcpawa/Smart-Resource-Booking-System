import client from "./client";
import { cleanParams } from "./params";

export const userApi = {
  list: (params = {}) => client.get("/users", { params: cleanParams(params) }).then((r) => r.data),
  create: (data) => client.post("/users", data).then((r) => r.data),
  update: (id, data) => client.patch(`/users/${id}`, data).then((r) => r.data),
  resetPassword: (id, password) => client.put(`/users/${id}/password`, { password }).then((r) => r.data),
  remove: (id) => client.delete(`/users/${id}`),
};
