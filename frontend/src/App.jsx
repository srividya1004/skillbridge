import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ErrorBoundary from "./components/ErrorBoundary";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import AtsCheckerPage from "./pages/AtsCheckerPage";
import AuthPage from "./pages/AuthPage";
import JobExplorerPage from "./pages/JobExplorerPage";
import LandingPage from "./pages/LandingPage";
import ResumeAnalyzerPage from "./pages/ResumeAnalyzerPage";
import {
  AdminDashboard,
  LegalPage,
  PendingFeaturePage,
  RecruiterDashboard,
  SeekerDashboard,
} from "./pages/RoleDashboards";
import SeekerOnboardingPage from "./pages/SeekerOnboardingPage";

function ProtectedRoute({ allowedRoles, children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--sb-bg)] text-sm text-[var(--sb-text-muted)]">
        Checking session...
      </div>
    );
  }
  if (!user) return <Navigate to="/auth?mode=login" replace />;
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    const fallback =
      user.role === "recruiter" ? "/recruiter" : user.role === "admin" ? "/admin" : "/seeker";
    return <Navigate to={fallback} replace />;
  }
  return children;
}

export default function App() {
  return (
    <ErrorBoundary>
      <ThemeProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/auth" element={<AuthPage />} />
              <Route path="/privacy" element={<LegalPage title="Privacy Policy" />} />
              <Route path="/terms" element={<LegalPage title="Terms of Use" />} />

              {/* Job Seeker */}
              <Route
                path="/seeker"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <SeekerDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/onboarding"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <SeekerOnboardingPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/resume"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <ResumeAnalyzerPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/ats"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <AtsCheckerPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/jobs"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <JobExplorerPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/*"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <PendingFeaturePage title="Career & Learning Module" />
                  </ProtectedRoute>
                }
              />

              {/* Recruiter */}
              <Route
                path="/recruiter"
                element={
                  <ProtectedRoute allowedRoles={["recruiter"]}>
                    <RecruiterDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/recruiter/*"
                element={
                  <ProtectedRoute allowedRoles={["recruiter"]}>
                    <PendingFeaturePage title="Recruiter Module" />
                  </ProtectedRoute>
                }
              />

              {/* Admin */}
              <Route
                path="/admin"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/*"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <PendingFeaturePage title="Admin Module" />
                  </ProtectedRoute>
                }
              />

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ThemeProvider>
    </ErrorBoundary>
  );
}
