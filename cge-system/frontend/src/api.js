/**
 * Axios API client configured for the CGE backend.
 */

import axios from 'axios';

const api = axios.create({
    baseURL: 'http://localhost:8000/api',
    headers: { 'Content-Type': 'application/json' },
    timeout: 15000,
});

// ── Loans ──
export const createLoan = (data) => api.post('/loans/create', data);
export const getLoan = (loanId) => api.get(`/loans/${loanId}`);
export const getLoans = (params) => api.get('/loans', { params });

// ── Farmer Consent ──
export const createFarmerConsent = (loanId, data) =>
    api.post(`/loans/${loanId}/farmer-consent`, data);

// ── Manager Approvals ──
export const createApproval = (loanId, data) =>
    api.post(`/loans/${loanId}/approve`, data);
export const getApprovals = (loanId) =>
    api.get(`/loans/${loanId}/approvals`);

// ── Execution ──
export const executeLoan = (loanId) =>
    api.post(`/execute-loan?loan_id=${loanId}`);

// ── Audit ──
export const auditLoan = (loanId) => api.get(`/audit/${loanId}`);

// ── Blockchain ──
export const getBlockchain = () => api.get('/blockchain/chain');
export const verifyBlockchain = () => api.get('/blockchain/verify');

// ── Policy ──
export const getTierInfo = (amount) =>
    api.get('/policy/tier-info', { params: { amount } });

// ── Auth ──
export const loginUser = (user_id, password) =>
    api.post('/auth/login', { user_id, password });

// ── Fraud Prevention: Disbursement Consent (Type 1) ──
export const createDisbursementConsent = (loanId, data) =>
    api.post(`/loans/${loanId}/disbursement-consent`, data);

// ── Fraud Prevention: Farmer Declaration (Type 2) ──
export const createFarmerDeclaration = (data) =>
    api.post('/farmer-declaration', data);
export const getFarmerDeclaration = (declarationId) =>
    api.get(`/farmer-declaration/${declarationId}`);

//all methods to api instance for convenience
api.createLoan = (data) => api.post('/loans/create', data);
api.getLoan = (loanId) => api.get(`/loans/${loanId}`);
api.createFarmerConsent = (loanId, data) => api.post(`/loans/${loanId}/farmer-consent`, data);
api.createApproval = (loanId, data) => api.post(`/loans/${loanId}/approve`, data);
api.createDisbursementConsent = (loanId, data) => api.post(`/loans/${loanId}/disbursement-consent`, data);
api.createFarmerDeclaration = (data) => api.post('/farmer-declaration', data);
api.getFarmerDeclaration = (declarationId) => api.get(`/farmer-declaration/${declarationId}`);

export default api;
