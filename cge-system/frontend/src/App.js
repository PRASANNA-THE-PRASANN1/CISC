import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link, Navigate, useLocation } from 'react-router-dom';
import { AuthProvider, useAuth, ROLE_NAV, ROLE_LABELS, ROLE_LANDING } from './AuthContext';
import LoginPage from './pages/LoginPage';
import LoanCreatePage from './pages/LoanCreatePage';
import ConsentPage from './pages/ConsentPage';
import ApprovalPage from './pages/ApprovalPage';
import AuditPage from './pages/AuditPage';
import FarmerDeclarationPage from './pages/FarmerDeclarationPage';
import './index.css';

function ProtectedRoute({ children, allowedRoles }) {
    const { user, isAuthenticated, loading } = useAuth();
    if (loading) return null;
    if (!isAuthenticated) return <Navigate to="/login" replace />;
    if (allowedRoles && !allowedRoles.includes(user.role)) {
        return <Navigate to={ROLE_LANDING[user.role] || '/login'} replace />;
    }
    return children;
}

function AppNavbar() {
    const { user, logout, isAuthenticated } = useAuth();
    const location = useLocation();
    if (!isAuthenticated) return null;

    const navItems = ROLE_NAV[user.role] || [];

    return (
        <nav className="navbar">
            <span className="navbar-brand">
                <span className="brand-icon">🔐</span> CGE System
            </span>

            <ul className="navbar-links">
                {navItems.map((item) => (
                    <li key={item.path}>
                        <Link
                            to={item.path}
                            className={location.pathname === item.path ? 'active' : ''}
                        >
                            {item.label}
                        </Link>
                    </li>
                ))}
            </ul>

            <div className="navbar-user">
                <div className="user-badge">
                    <span className="user-avatar">
                        {user.name.charAt(0).toUpperCase()}
                    </span>
                    <div className="user-info">
                        <span className="user-name">{user.name}</span>
                        <span className="user-role">{ROLE_LABELS[user.role]}</span>
                    </div>
                </div>
                <button className="btn-logout" onClick={logout}>
                    ⏻ Logout
                </button>
            </div>
        </nav>
    );
}

function AppRoutes() {
    const { isAuthenticated, user, loading } = useAuth();

    if (loading) return null;

    return (
        <Routes>
            <Route
                path="/login"
                element={
                    isAuthenticated
                        ? <Navigate to={ROLE_LANDING[user.role] || '/'} replace />
                        : <LoginPage />
                }
            />

            <Route
                path="/loan/create"
                element={
                    <ProtectedRoute allowedRoles={['clerk']}>
                        <LoanCreatePage />
                    </ProtectedRoute>
                }
            />

            <Route
                path="/loan/consent"
                element={
                    <ProtectedRoute allowedRoles={['farmer']}>
                        <ConsentPage />
                    </ProtectedRoute>
                }
            />
            <Route
                path="/loan/consent/:loanId"
                element={
                    <ProtectedRoute allowedRoles={['farmer']}>
                        <ConsentPage />
                    </ProtectedRoute>
                }
            />

            <Route
                path="/farmer/declaration"
                element={
                    <ProtectedRoute allowedRoles={['farmer']}>
                        <FarmerDeclarationPage />
                    </ProtectedRoute>
                }
            />

            <Route
                path="/approval"
                element={
                    <ProtectedRoute allowedRoles={['branch_manager', 'credit_manager', 'ceo', 'board_member']}>
                        <ApprovalPage />
                    </ProtectedRoute>
                }
            />

            <Route
                path="/audit"
                element={
                    <ProtectedRoute allowedRoles={['branch_manager', 'credit_manager', 'ceo', 'board_member', 'auditor']}>
                        <AuditPage />
                    </ProtectedRoute>
                }
            />

            {/* Default: go to login or role landing */}
            <Route
                path="*"
                element={
                    isAuthenticated
                        ? <Navigate to={ROLE_LANDING[user.role] || '/login'} replace />
                        : <Navigate to="/login" replace />
                }
            />
        </Routes>
    );
}

export default function App() {
    return (
        <Router>
            <AuthProvider>
                <div className="app-container">
                    <AppNavbar />
                    <main className="page">
                        <AppRoutes />
                    </main>
                </div>
            </AuthProvider>
        </Router>
    );
}
