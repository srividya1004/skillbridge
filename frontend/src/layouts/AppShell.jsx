import { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Award,
  BarChart3,
  Bell,
  BookOpen,
  Briefcase,
  Building2,
  Compass,
  FileSearch,
  FileText,
  LayoutDashboard,
  LogOut,
  Map,
  Menu,
  MessageSquare,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  ShieldCheck,
  Sparkles,
  Target,
  Users,
  X,
} from "lucide-react";
import BrandLogo from "../components/BrandLogo";
import FloatingAssistant from "../components/FloatingAssistant";
import ThemeToggle from "../components/ThemeToggle";
import { StatusBadge } from "../components/Status";
import { useAuth } from "../context/AuthContext";

const NAV_BY_ROLE = {
  job_seeker: [
    {
      group: "Overview",
      items: [
        { to: "/seeker", label: "Dashboard", icon: LayoutDashboard, end: true },
        { to: "/seeker/onboarding", label: "Profile & Goals", icon: Settings },
      ],
    },
    {
      group: "Career tools",
      items: [
        { to: "/seeker/resume", label: "Resume Analyzer", icon: FileText },
        { to: "/seeker/ats", label: "ATS Checker", icon: FileSearch },
        { to: "/seeker/jobs", label: "Job Explorer", icon: Compass },
        { to: "/seeker/gaps", label: "Skill Gap", icon: Target },
        { to: "/seeker/insights", label: "Company Insights", icon: BarChart3 },
      ],
    },
    {
      group: "Learning & growth",
      items: [
        { to: "/seeker/roadmap", label: "Roadmap", icon: Map },
        { to: "/seeker/learning", label: "Learning Hub", icon: BookOpen },
        { to: "/seeker/assessments", label: "Assessments", icon: Award },
        { to: "/seeker/applications", label: "Applications", icon: Briefcase },
        { to: "/notifications", label: "Notifications", icon: Bell },
      ],
    },
    {
      group: "Assistant",
      items: [{ to: "/seeker/assistant", label: "SkillBridge AI", icon: Sparkles }],
    },
  ],
  recruiter: [
    {
      group: "Recruiter workspace",
      items: [
        { to: "/recruiter", label: "Dashboard", icon: LayoutDashboard, end: true },
        { to: "/recruiter/jobs", label: "Manage Jobs", icon: Briefcase },
        { to: "/recruiter/talent", label: "Discover Talent", icon: Users },
        { to: "/recruiter/company", label: "Company Profile", icon: Building2 },
        { to: "/notifications", label: "Notifications", icon: Bell },
        { to: "/recruiter/assistant", label: "SkillBridge AI", icon: MessageSquare },
      ],
    },
  ],
  admin: [
    {
      group: "Administration",
      items: [
        { to: "/admin", label: "Overview", icon: LayoutDashboard, end: true },
        { to: "/admin/recruiters", label: "Recruiter Approvals", icon: ShieldCheck },
        { to: "/admin/users", label: "Users & Jobs", icon: Users },
        { to: "/admin/taxonomy", label: "Catalog & Audit", icon: Target },
        { to: "/notifications", label: "Notifications", icon: Bell },
        { to: "/admin/assistant", label: "SkillBridge AI", icon: Sparkles },
      ],
    },
  ],
};

export default function AppShell({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const groups = NAV_BY_ROLE[user?.role] || [];

  const handleLogout = async () => {
    await logout();
    navigate("/auth?mode=login");
  };

  const renderNav = (isMobile = false) => (
    <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4" aria-label="Sidebar navigation">
      {groups.map((grp) => (
        <div key={grp.group}>
          {(!collapsed || isMobile) && (
            <p className="mb-1.5 px-2.5 text-[11px] font-semibold uppercase tracking-wider text-[var(--sb-text-muted)]">
              {grp.group}
            </p>
          )}
          <div className="space-y-1">
            {grp.items.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={() => isMobile && setMobileOpen(false)}
                  className={({ isActive }) =>
                    `sb-transition flex items-center justify-between rounded-xl px-2.5 py-2 text-sm font-medium ${
                      isActive
                        ? "bg-[var(--sb-blue)]/14 text-[var(--sb-blue-accessible)] dark:text-[var(--sb-cyan)]"
                        : "text-[var(--sb-text-muted)] hover:bg-[var(--sb-surface-subtle)] hover:text-[var(--sb-text)]"
                    }`
                  }
                >
                  <span className="flex items-center gap-2.5 truncate">
                    <Icon className="h-4 w-4 shrink-0" />
                    {(!collapsed || isMobile) && <span className="truncate">{item.label}</span>}
                  </span>
                  {(!collapsed || isMobile) && item.pending && (
                    <span className="ml-2 rounded-md bg-[var(--sb-surface-subtle)] px-1.5 py-0.5 text-[10px] text-[var(--sb-text-muted)]">
                      Soon
                    </span>
                  )}
                </NavLink>
              );
            })}
          </div>
        </div>
      ))}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-[var(--sb-bg)] text-[var(--sb-text)]">
      {/* Desktop Sidebar */}
      <aside
        className={`sb-transition hidden border-r border-[var(--sb-border)] bg-[var(--sb-surface)] lg:flex lg:flex-col ${
          collapsed ? "w-18" : "w-68"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-[var(--sb-border)] px-3">
          {!collapsed && <BrandLogo size="sm" />}
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="sb-transition rounded-lg p-2 text-[var(--sb-text-muted)] hover:bg-[var(--sb-surface-subtle)] hover:text-[var(--sb-text)]"
          >
            {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
          </button>
        </div>
        {renderNav(false)}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/50 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 flex w-72 flex-col bg-[var(--sb-surface)] shadow-xl">
            <div className="flex h-16 items-center justify-between border-b border-[var(--sb-border)] px-4">
              <BrandLogo size="sm" />
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation menu"
                className="rounded-lg p-2 text-[var(--sb-text-muted)] hover:bg-[var(--sb-surface-subtle)]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderNav(true)}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sb-glass sticky top-0 z-30 flex h-16 items-center justify-between border-b border-[var(--sb-border)] px-4 sm:px-6 lg:px-10">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-lg p-2 text-[var(--sb-text)] hover:bg-[var(--sb-surface-subtle)] lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-sm font-semibold text-[var(--sb-text)]">{user?.name}</span>
            <StatusBadge tone="info">{user?.role?.replace("_", " ")}</StatusBadge>
          </div>

          <div className="flex items-center gap-2.5">
            <ThemeToggle />
            <button
              type="button"
              onClick={handleLogout}
              className="sb-transition inline-flex items-center gap-1.5 rounded-lg border border-[var(--sb-border)] bg-[var(--sb-surface)] px-3 py-1.5 text-sm font-medium text-[var(--sb-text)] hover:border-rose-400 hover:text-rose-500"
            >
              <LogOut className="h-4 w-4" />
              <span className="hidden sm:inline">Sign out</span>
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1380px] flex-1 p-4 sm:p-6 lg:px-10">{children}</main>
      </div>
      <FloatingAssistant />
    </div>
  );
}
