import client from "./client";

export const resourceTypeApi = {
  list: () => client.get("/resource-types").then((r) => r.data),
  create: (data) => client.post("/resource-types", data).then((r) => r.data),
  update: (id, data) => client.patch(`/resource-types/${id}`, data).then((r) => r.data),
  remove: (id) => client.delete(`/resource-types/${id}`),
};
