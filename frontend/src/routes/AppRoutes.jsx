import { Route, Routes } from "react-router-dom";

import MainLayout from "../components/layout/MainLayout";
import BookingsPage from "../pages/BookingsPage";
import DashboardPage from "../pages/DashboardPage";
import LoginPage from "../pages/LoginPage";
import NewBookingPage from "../pages/NewBookingPage";
import NotFoundPage from "../pages/NotFoundPage";
import RegisterPage from "../pages/RegisterPage";
import ResourcesPage from "../pages/ResourcesPage";
import ResourceTypesPage from "../pages/ResourceTypesPage";
import RolesPage from "../pages/RolesPage";
import UsersPage from "../pages/UsersPage";
import { PublicOnly, RequireAdmin, RequireAuth } from "./guards";

export default function AppRoutes() {
  return (
    <Routes>
      <Route element={<PublicOnly />}>
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
      </Route>

      <Route element={<RequireAuth />}>
        <Route element={<MainLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="resources" element={<ResourcesPage />} />
          <Route path="bookings" element={<BookingsPage />} />
          <Route path="bookings/new" element={<NewBookingPage />} />
          <Route path="bookings/:id/edit" element={<NewBookingPage />} />
          <Route path="admin" element={<RequireAdmin />}>
            <Route path="users" element={<UsersPage />} />
            <Route path="roles" element={<RolesPage />} />
            <Route path="resource-types" element={<ResourceTypesPage />} />
          </Route>
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Route>
    </Routes>
  );
}
