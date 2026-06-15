import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import { ThemeProvider } from "@/contexts/ThemeContext";
import Landing from "@/pages/Landing";
import Pricing from "@/pages/Pricing";
import { Login, Signup, ForgotPassword, AuthCallback } from "@/pages/Auth";
import Dashboard from "@/pages/Dashboard";
import { ProjectsList, CreateProject, ProjectDetail, DeploymentDetail, DeploymentsHistory } from "@/pages/Projects";
import { ConnectedDomains, Marketplace, Purchased, DnsManager } from "@/pages/Domains";
import { Billing, BillingSuccess, Notifications, Settings } from "@/pages/Account";
import { AdminOverview, AdminUsers } from "@/pages/Admin";

function Protected({ children, adminOnly }) {
  const { user } = useAuth();
  if (user === undefined) return <div className="min-h-screen flex items-center justify-center text-muted-foreground text-sm">Loading...</div>;
  if (user === null) return <Navigate to="/login" replace />;
  if (adminOnly && user.role !== "admin") return <Navigate to="/dashboard" replace />;
  return children;
}

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/pricing" element={<Pricing />} />
            <Route path="/login" element={<Login />} />
            <Route path="/signup" element={<Signup />} />
            <Route path="/forgot" element={<ForgotPassword />} />
            <Route path="/auth/callback" element={<AuthCallback />} />
            <Route path="/dashboard" element={<Protected><Dashboard /></Protected>} />
            <Route path="/projects" element={<Protected><ProjectsList /></Protected>} />
            <Route path="/projects/new" element={<Protected><CreateProject /></Protected>} />
            <Route path="/projects/:id" element={<Protected><ProjectDetail /></Protected>} />
            <Route path="/deployments" element={<Protected><DeploymentsHistory /></Protected>} />
            <Route path="/deployments/:id" element={<Protected><DeploymentDetail /></Protected>} />
            <Route path="/domains" element={<Protected><ConnectedDomains /></Protected>} />
            <Route path="/marketplace" element={<Protected><Marketplace /></Protected>} />
            <Route path="/purchased" element={<Protected><Purchased /></Protected>} />
            <Route path="/dns" element={<Protected><DnsManager /></Protected>} />
            <Route path="/billing" element={<Protected><Billing /></Protected>} />
            <Route path="/billing/success" element={<Protected><BillingSuccess /></Protected>} />
            <Route path="/marketplace/success" element={<Protected><BillingSuccess /></Protected>} />
            <Route path="/notifications" element={<Protected><Notifications /></Protected>} />
            <Route path="/settings" element={<Protected><Settings /></Protected>} />
            <Route path="/admin" element={<Protected adminOnly><AdminOverview /></Protected>} />
            <Route path="/admin/users" element={<Protected adminOnly><AdminUsers /></Protected>} />
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </ThemeProvider>
  );
}
