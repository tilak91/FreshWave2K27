import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { EventProvider } from './context/EventContext';
import { ToastProvider } from './context/ToastContext';
import ProtectedRoute from './components/layout/ProtectedRoute';
import { Spinner } from './components/common/Feedback';
import { ROLE_HOME, ROLES } from './utils/constants';

import LoginPage from './pages/LoginPage';
import NotFoundPage from './pages/NotFoundPage';
import UnauthorizedPage from './pages/UnauthorizedPage';

import AdminDashboard from './pages/admin/AdminDashboard';
import AdminStudents from './pages/admin/AdminStudents';
import AdminEntries from './pages/admin/AdminEntries';
import AdminStaff from './pages/admin/AdminStaff';
import AdminSettings from './pages/admin/AdminSettings';
import AdminAuditLogs from './pages/admin/AdminAuditLogs';

import OperatorDashboard from './pages/operator/OperatorDashboard';
import OperatorRegister from './pages/operator/OperatorRegister';
import OperatorStudents from './pages/operator/OperatorStudents';

import GateDashboard from './pages/gate/GateDashboard';
import GateHistory from './pages/gate/GateHistory';

function RootRedirect() {
  const { user, loading, isAuthenticated } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-obsidian-950">
        <Spinner label="Loading FreshWave 2026..." />
      </div>
    );
  }
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <Navigate to={ROLE_HOME[user.role] || '/login'} replace />;
}

export default function App() {
  return (
    <BrowserRouter>
      <EventProvider>
        <ToastProvider>
          <AuthProvider>
            <Routes>
              <Route path="/" element={<RootRedirect />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/unauthorized" element={<UnauthorizedPage />} />

              {/* Admin Routes */}
              <Route
                path="/admin"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.ADMIN]}>
                    <AdminDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/students"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.ADMIN]}>
                    <AdminStudents />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/entries"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.ADMIN]}>
                    <AdminEntries />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/staff"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.ADMIN]}>
                    <AdminStaff />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/settings"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.ADMIN]}>
                    <AdminSettings />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/audit"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.ADMIN]}>
                    <AdminAuditLogs />
                  </ProtectedRoute>
                }
              />

              {/* Registration Operator Routes */}
              <Route
                path="/operator"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.REGISTRATION_OPERATOR, ROLES.ADMIN]}>
                    <OperatorDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/operator/register"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.REGISTRATION_OPERATOR, ROLES.ADMIN]}>
                    <OperatorRegister />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/operator/students"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.REGISTRATION_OPERATOR, ROLES.ADMIN]}>
                    <OperatorStudents />
                  </ProtectedRoute>
                }
              />

              {/* Gate Staff Routes */}
              <Route
                path="/gate"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.GATE_STAFF]}>
                    <GateDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/gate/history"
                element={
                  <ProtectedRoute allowedRoles={[ROLES.GATE_STAFF]}>
                    <GateHistory />
                  </ProtectedRoute>
                }
              />

              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </AuthProvider>
        </ToastProvider>
      </EventProvider>
    </BrowserRouter>
  );
}
