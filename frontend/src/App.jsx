import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import ErrorBoundary from "./components/ErrorBoundary";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import AdminCatalogPage from "./pages/AdminCatalogPage";
import AdminRecruitersPage from "./pages/AdminRecruitersPage";
import AdminUsersJobsPage from "./pages/AdminUsersJobsPage";
import ApplicationsPage from "./pages/ApplicationsPage";
import AssistantPage from "./pages/AssistantPage";
import AssessmentsPage from "./pages/AssessmentsPage";
import AtsCheckerPage from "./pages/AtsCheckerPage";
import AuthPage from "./pages/AuthPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import ResetPasswordPage from "./pages/ResetPasswordPage";
import InsightsPage from "./pages/InsightsPage";
import JobExplorerPage from "./pages/JobExplorerPage";
import LandingPage from "./pages/LandingPage";
import LearningHubPage from "./pages/LearningHubPage";
import NotificationsPage from "./pages/NotificationsPage";
import RecruiterCompanyPage from "./pages/RecruiterCompanyPage";
import RecruiterJobsPage from "./pages/RecruiterJobsPage";
import RecruiterTalentPage from "./pages/RecruiterTalentPage";
import ResumeAnalyzerPage from "./pages/ResumeAnalyzerPage";
import RoadmapPage from "./pages/RoadmapPage";
import SkillGapPage from "./pages/SkillGapPage";
import PrivacyPolicyPage from "./pages/PrivacyPolicyPage";
import TermsPage from "./pages/TermsPage";
import {
  AdminDashboard,
  PendingFeaturePage,
  RecruiterDashboard,
  SeekerDashboard,
} from "./pages/RoleDashboards";
import SeekerOnboardingPage from "./pages/SeekerOnboardingPage";

function ProtectedRoute({ allowedRoles, children }) {
  const { user, loading, wakingUp } = useAuth();
  const location = useLocation();
  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-2 bg-[var(--sb-bg)] px-4 text-center text-sm text-[var(--sb-text-muted)]">
        <div className="h-5 w-5 animate-spin rounded-full border-2 border-[var(--sb-blue)] border-t-transparent" aria-hidden="true" />
        <p>{wakingUp ? "Waking up SkillBridge server (free-tier cold start can take 30–50 seconds)..." : "Checking session..."}</p>
      </div>
    );
  }
  if (!user) {
    const returnTo = `${location.pathname}${location.search}`;
    const target = returnTo && returnTo !== "/" ? `/auth?mode=login&next=${encodeURIComponent(returnTo)}` : "/auth?mode=login";
    return <Navigate to={target} replace />;
  }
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
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />
              <Route path="/privacy" element={<PrivacyPolicyPage />} />
              <Route path="/terms" element={<TermsPage />} />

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
                path="/seeker/gaps"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <SkillGapPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/insights"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <InsightsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/roadmap"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <RoadmapPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/learning"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <LearningHubPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/assessments"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <AssessmentsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/applications"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <ApplicationsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/seeker/assistant"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker"]}>
                    <AssistantPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/notifications"
                element={
                  <ProtectedRoute allowedRoles={["job_seeker", "recruiter", "admin"]}>
                    <NotificationsPage />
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
                path="/recruiter/company"
                element={
                  <ProtectedRoute allowedRoles={["recruiter"]}>
                    <RecruiterCompanyPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/recruiter/jobs"
                element={
                  <ProtectedRoute allowedRoles={["recruiter"]}>
                    <RecruiterJobsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/recruiter/talent"
                element={
                  <ProtectedRoute allowedRoles={["recruiter"]}>
                    <RecruiterTalentPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/recruiter/assistant"
                element={
                  <ProtectedRoute allowedRoles={["recruiter"]}>
                    <AssistantPage />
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
                path="/admin/recruiters"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminRecruitersPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/users"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminUsersJobsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/taxonomy"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AdminCatalogPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/assistant"
                element={
                  <ProtectedRoute allowedRoles={["admin"]}>
                    <AssistantPage />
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
