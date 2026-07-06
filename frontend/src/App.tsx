import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { App as AntApp, ConfigProvider } from "antd";
import { AuthProvider } from "./auth/AuthContext";
import { AdminRoute, ProtectedRoute } from "./auth/ProtectedRoute";
import AppLayout from "./layouts/AppLayout";
import ProjectLayout from "./layouts/ProjectLayout";
import LoginPage from "./pages/LoginPage";
import ChangePasswordPage from "./pages/ChangePasswordPage";
import UsersPage from "./pages/admin/UsersPage";
import LandingPage from "./pages/LandingPage";
import OverviewPage from "./pages/project/OverviewPage";
import ImpactedApplicationsPage from "./pages/project/ImpactedApplicationsPage";
import MeetingsPage from "./pages/project/MeetingsPage";
import RisksBlockersPage from "./pages/project/RisksBlockersPage";
import MilestonesPage from "./pages/project/MilestonesPage";
import StatusLogPage from "./pages/project/StatusLogPage";
import SolutionIntentsPage from "./pages/project/SolutionIntentsPage";
import ExecutiveUpdatePage from "./pages/project/ExecutiveUpdatePage";
import AuditTrailPage from "./pages/project/AuditTrailPage";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});

export default function App() {
  return (
    <ConfigProvider theme={{ token: { colorPrimary: "#1668dc" } }}>
      <AntApp>
        <QueryClientProvider client={queryClient}>
          <AuthProvider>
            <BrowserRouter>
              <Routes>
                <Route path="/login" element={<LoginPage />} />
                <Route path="/change-password" element={<ChangePasswordPage />} />
                <Route element={<ProtectedRoute />}>
                  <Route element={<AppLayout />}>
                    <Route index element={<LandingPage />} />
                    <Route element={<AdminRoute />}>
                      <Route path="/admin/users" element={<UsersPage />} />
                    </Route>
                    <Route path="/projects/:projectId" element={<ProjectLayout />}>
                      <Route path="overview" element={<OverviewPage />} />
                      <Route
                        path="impacted-applications"
                        element={<ImpactedApplicationsPage />}
                      />
                      <Route path="meetings" element={<MeetingsPage />} />
                      <Route path="solution-intents" element={<SolutionIntentsPage />} />
                      <Route path="risks" element={<RisksBlockersPage />} />
                      <Route path="milestones" element={<MilestonesPage />} />
                      <Route path="status-log" element={<StatusLogPage />} />
                      <Route path="executive" element={<ExecutiveUpdatePage />} />
                      <Route path="audit" element={<AuditTrailPage />} />
                    </Route>
                  </Route>
                </Route>
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </BrowserRouter>
          </AuthProvider>
        </QueryClientProvider>
      </AntApp>
    </ConfigProvider>
  );
}
