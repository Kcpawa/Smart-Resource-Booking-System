import client from "./client";

export const authApi = {
  login: (email, password) => client.post("/auth/login", { email, password }).then((r) => r.data),
  register: (data) => client.post("/auth/register", data).then((r) => r.data),
  logout: (refreshToken) => client.post("/auth/logout", { refresh_token: refreshToken }),
  me: () => client.get("/auth/me").then((r) => r.data),
};
