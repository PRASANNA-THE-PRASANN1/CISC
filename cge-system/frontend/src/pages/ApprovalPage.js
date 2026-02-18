import React, { useState, useEffect, useCallback } from 'react';
import { getLoans, getLoan, getApprovals, createApproval, auditLoan } from '../api';
import api from '../api';

export default function ApprovalPage() {
    const [loans, setLoans] = useState([]);
    const [selectedLoan, setSelectedLoan] = useState(null);
    const [approvals, setApprovals] = useState(null);
    const [consentDetails, setConsentDetails] = useState(null);
    const [notifications, setNotifications] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [success, setSuccess] = useState('');
    const [approverForm, setApproverForm] = useState({
        approver_id: '', approver_name: '', approver_role: 'branch_manager', comments: '',
    });

    const fetchLoans = useCallback(async () => {
        try {
            const resp = await getLoans({});
            setLoans(resp.data.loans || resp.data || []);
        } catch { }
    }, []);

    useEffect(() => { fetchLoans(); }, [fetchLoans]);

    const selectLoan = async (loanId) => {
        setLoading(true);
        try {
            const [loanResp, appResp, auditResp, notifResp] = await Promise.all([
                getLoan(loanId), getApprovals(loanId), auditLoan(loanId), api.get(`/notifications/${loanId}`).catch(() => ({ data: {} })),
            ]);
            setSelectedLoan(loanResp.data);
            setApprovals(appResp.data);
            setConsentDetails(auditResp.data);
            setNotifications(notifResp.data);
        } catch { }
        setLoading(false);
    };

    const handleApprove = async () => {
        if (!selectedLoan) return;
        setLoading(true);
        setError('');
        setSuccess('');
        try {
            await createApproval(selectedLoan.loan_id, { ...approverForm });
            setSuccess('✅ Approval recorded successfully!');
            await selectLoan(selectedLoan.loan_id);
            fetchLoans();
        } catch (e) {
            const detail = e.response?.data?.detail;
            if (typeof detail === 'object') {
                setError(Array.isArray(detail) ? detail.map(d => d.msg || JSON.stringify(d)).join('; ') : JSON.stringify(detail));
            } else {
                setError(detail || 'Approval failed');
            }
        }
        setLoading(false);
    };

    /* ─ Styles ─ */
    const s = {
        container: {
            maxWidth: 920, margin: '0 auto',
            animation: 'drift-up 0.5s ease-out',
        },
        glass: {
            background: 'rgba(14, 14, 36, 0.55)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255,255,255,0.06)',
            borderRadius: 18, padding: '2rem',
        },
        title: {
            fontSize: '1.5rem', fontWeight: 600,
            background: 'linear-gradient(135deg, #64d8ff, #a78bfa)',
            WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
            marginBottom: '1.5rem', letterSpacing: '0.02em',
        },
        loanRow: (sel) => ({
            padding: '14px 18px', borderRadius: 14, marginBottom: 8, cursor: 'pointer',
            background: sel ? 'rgba(100,216,255,0.08)' : 'rgba(6,6,16,0.4)',
            border: sel ? '1px solid rgba(100,216,255,0.4)' : '1px solid rgba(255,255,255,0.06)',
            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
            transition: 'all 0.4s cubic-bezier(0.23,1,0.32,1)',
            boxShadow: sel ? '0 0 20px rgba(100,216,255,0.06)' : 'none',
        }),
        badge: (color) => ({
            display: 'inline-block', padding: '3px 12px', borderRadius: 999,
            fontSize: '0.72rem', fontWeight: 600, color: '#fff',
            background: color, letterSpacing: '0.04em',
        }),
        section: {
            marginTop: 24, paddingTop: 20,
            borderTop: '1px solid rgba(255,255,255,0.06)',
        },
        verifyGrid: {
            display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))',
            gap: 10, marginTop: 12,
        },
        verifyCard: (ok) => ({
            padding: '14px 12px', borderRadius: 14, textAlign: 'center',
            background: ok ? 'rgba(74,227,192,0.08)' : 'rgba(251,191,36,0.06)',
            border: `1px solid ${ok ? 'rgba(74,227,192,0.25)' : 'rgba(251,191,36,0.2)'}`,
            transition: 'all 0.3s',
        }),
        verifyIcon: { fontSize: '1.4rem', display: 'block', marginBottom: 4 },
        verifyLabel: { fontSize: '0.78rem', color: '#8b96a9', fontWeight: 500 },
        input: {
            width: '100%', padding: '12px 14px',
            border: '1px solid rgba(255,255,255,0.06)',
            borderRadius: 10, fontSize: '0.92rem',
            background: 'rgba(6,6,16,0.5)', color: '#e8edf5',
            fontFamily: "'Sora', sans-serif", fontWeight: 300,
            outline: 'none', marginBottom: 8, boxSizing: 'border-box',
            transition: 'border-color 0.3s',
        },
        label: {
            display: 'block', fontSize: '0.72rem', fontWeight: 500,
            color: '#8b96a9', marginTop: 10, marginBottom: 4,
            textTransform: 'uppercase', letterSpacing: '0.08em',
        },
        btn: (color = '#818cf8') => ({
            padding: '14px 28px',
            background: `linear-gradient(135deg, ${color}, ${color}dd)`,
            color: '#fff', border: 'none', borderRadius: 12,
            fontSize: '1rem', fontWeight: 500, cursor: 'pointer',
            width: '100%', marginTop: 16,
            fontFamily: "'Sora', sans-serif",
            transition: 'all 0.4s cubic-bezier(0.23,1,0.32,1)',
            letterSpacing: '0.02em',
        }),
        error: {
            color: '#fca5a5',
            background: 'rgba(248,113,113,0.08)',
            border: '1px solid rgba(248,113,113,0.25)',
            padding: '12px 16px', borderRadius: 12, marginBottom: '1rem',
            fontSize: '0.88rem',
        },
        success: {
            color: '#6ee7b7',
            background: 'rgba(74,227,192,0.08)',
            border: '1px solid rgba(74,227,192,0.25)',
            padding: '12px 16px', borderRadius: 12, marginBottom: '1rem',
            fontSize: '0.88rem',
        },
    };

    return (
        <div style={s.container}>
            <div style={s.glass}>
                <h1 style={s.title}>⚡ Loan Approval Queue</h1>

                {error && <div style={s.error}>⚠ {error}</div>}
                {success && <div style={s.success}>{success}</div>}

                {/* Loan List */}
                {loans.length === 0 && !loading && (
                    <p style={{ color: '#5b6578', textAlign: 'center', padding: 20, fontWeight: 300 }}>
                        No loans pending approval
                    </p>
                )}
                {loans.map((loan) => (
                    <div
                        key={loan.loan_id}
                        style={s.loanRow(selectedLoan?.loan_id === loan.loan_id)}
                        onClick={() => selectLoan(loan.loan_id)}
                    >
                        <div>
                            <strong style={{ color: '#e8edf5' }}>{loan.farmer_name}</strong>
                            <span style={{ color: '#8b96a9', fontSize: '0.85rem' }}> ({loan.farmer_id})</span>
                            <br />
                            <span style={{ color: '#5b6578', fontSize: '0.82rem', fontFamily: "'Space Mono', monospace" }}>
                                {loan.loan_id}
                            </span>
                            <span style={{ color: '#5b6578', fontSize: '0.82rem' }}> · {loan.purpose}</span>
                        </div>
                        <div style={{ textAlign: 'right' }}>
                            <strong style={{ fontSize: '1.05rem', color: '#e8edf5' }}>
                                ₹{loan.amount?.toLocaleString('en-IN')}
                            </strong>
                            <br />
                            <span style={s.badge('rgba(129,140,248,0.7)')}>{loan.approval_tier}</span>
                        </div>
                    </div>
                ))}

                {/* Selected Loan Details */}
                {selectedLoan && (
                    <div style={s.section}>
                        <h2 style={{ fontSize: '1.15rem', color: '#c4cdd8', fontWeight: 500, marginBottom: 12 }}>
                            📋 Loan Details: <span style={{ color: '#64d8ff', fontFamily: "'Space Mono', monospace", fontSize: '0.95rem' }}>{selectedLoan.loan_id}</span>
                        </h2>
                        <div style={{ lineHeight: 2, fontSize: '0.9rem', color: '#c4cdd8', fontWeight: 300 }}>
                            <strong style={{ color: '#e8edf5', fontWeight: 500 }}>Farmer:</strong> {selectedLoan.farmer_name} ({selectedLoan.farmer_id})<br />
                            <strong style={{ color: '#e8edf5', fontWeight: 500 }}>Amount:</strong> ₹{selectedLoan.amount?.toLocaleString('en-IN')}<br />
                            <strong style={{ color: '#e8edf5', fontWeight: 500 }}>Purpose:</strong> {selectedLoan.purpose}<br />
                            <strong style={{ color: '#e8edf5', fontWeight: 500 }}>Tenure:</strong> {selectedLoan.tenure_months} months at {selectedLoan.interest_rate}%<br />
                            <strong style={{ color: '#e8edf5', fontWeight: 500 }}>Hash:</strong>{' '}
                            <code style={{ fontSize: '0.75rem', color: '#64d8ff', background: 'rgba(100,216,255,0.06)', padding: '2px 6px', borderRadius: 4, fontFamily: "'Space Mono', monospace" }}>
                                {selectedLoan.loan_hash?.slice(0, 32)}...
                            </code>
                        </div>

                        {/* Farmer Consent Verification */}
                        <div style={{ ...s.section, marginTop: 16, paddingTop: 16 }}>
                            <h3 style={{ fontSize: '0.95rem', color: '#c4cdd8', fontWeight: 500, marginBottom: 4 }}>
                                🛡️ Farmer Consent Verification
                            </h3>
                            <div style={s.verifyGrid}>
                                {(() => {
                                    const checks = consentDetails?.checks || [];
                                    const idCheck = checks.find(c => c.check === 'Farmer Identity Verification');
                                    const detail = idCheck?.detail || {};
                                    const sigCheck = checks.find(c => c.check === 'Farmer Signature');
                                    const notifCheck = notifications?.verification || {};

                                    return (
                                        <>
                                            <div style={s.verifyCard(sigCheck?.status === 'valid')}>
                                                <span style={s.verifyIcon}>{sigCheck?.status === 'valid' ? '✅' : '⏳'}</span>
                                                <span style={s.verifyLabel}>Signature</span>
                                            </div>
                                            <div style={s.verifyCard(detail.bank_kyc_verified)}>
                                                <span style={s.verifyIcon}>{detail.bank_kyc_verified ? '✅' : '⏳'}</span>
                                                <span style={s.verifyLabel}>Bank KYC</span>
                                            </div>
                                            <div style={s.verifyCard(detail.otp_verified)}>
                                                <span style={s.verifyIcon}>{detail.otp_verified ? '✅' : '⏳'}</span>
                                                <span style={s.verifyLabel}>OTP</span>
                                            </div>
                                            <div style={s.verifyCard(detail.fingerprint_captured)}>
                                                <span style={s.verifyIcon}>{detail.fingerprint_captured ? '✅' : '⏳'}</span>
                                                <span style={s.verifyLabel}>Biometric</span>
                                            </div>
                                            <div style={s.verifyCard(notifCheck.all_sent)}>
                                                <span style={s.verifyIcon}>{notifCheck.all_sent ? '✅' : '⏳'}</span>
                                                <span style={s.verifyLabel}>SMS</span>
                                            </div>
                                        </>
                                    );
                                })()}
                            </div>
                        </div>

                        {/* Existing Approvals */}
                        {approvals && approvals.approvals?.length > 0 && (
                            <div style={{ marginTop: 16 }}>
                                <h3 style={{ fontSize: '0.95rem', color: '#c4cdd8', fontWeight: 500, marginBottom: 8 }}>📝 Existing Approvals</h3>
                                {approvals.approvals.map((a, i) => (
                                    <div key={i} style={{
                                        padding: '10px 14px', background: 'rgba(74,227,192,0.06)',
                                        border: '1px solid rgba(74,227,192,0.15)', borderRadius: 10,
                                        marginBottom: 6, fontSize: '0.85rem', color: '#c4cdd8',
                                    }}>
                                        ✅ <strong style={{ color: '#6ee7b7' }}>{a.approver_role?.replace('_', ' ')}</strong>: {a.approver_name} ({a.approver_id})
                                        {a.comments && <span style={{ color: '#5b6578' }}> – "{a.comments}"</span>}
                                    </div>
                                ))}
                            </div>
                        )}

                        {/* Missing Approvals */}
                        {approvals?.missing_approvals?.length > 0 && (
                            <div style={{ marginTop: 14 }}>
                                <h3 style={{ fontSize: '0.95rem', color: '#fbbf24', fontWeight: 500, marginBottom: 8 }}>⏳ Missing Approvals</h3>
                                {approvals.missing_approvals.map((item, i) => (
                                    <span key={i} style={{ ...s.badge('rgba(251,191,36,0.6)'), marginRight: 6 }}>
                                        {typeof item === 'object' ? item.role : item}
                                    </span>
                                ))}
                            </div>
                        )}

                        {/* Approval Form */}
                        {approvals?.missing_approvals?.length > 0 && (
                            <div style={{
                                marginTop: 20, padding: 22, borderRadius: 16,
                                background: 'rgba(6,6,16,0.4)', border: '1px solid rgba(255,255,255,0.06)',
                            }}>
                                <h3 style={{ fontSize: '0.95rem', color: '#a78bfa', marginBottom: 10, fontWeight: 500 }}>🖊️ Submit Approval</h3>

                                <label style={s.label}>Approver ID</label>
                                <input style={s.input} value={approverForm.approver_id} onChange={(e) => setApproverForm({ ...approverForm, approver_id: e.target.value })} placeholder="e.g. EMP101" />

                                <label style={s.label}>Approver Name</label>
                                <input style={s.input} value={approverForm.approver_name} onChange={(e) => setApproverForm({ ...approverForm, approver_name: e.target.value })} placeholder="e.g. Suresh Kumar" />

                                <label style={s.label}>Role</label>
                                <select style={s.input} value={approverForm.approver_role} onChange={(e) => setApproverForm({ ...approverForm, approver_role: e.target.value })}>
                                    <option value="branch_manager">Branch Manager</option>
                                    <option value="credit_manager">Credit Manager</option>
                                    <option value="ceo">CEO</option>
                                    <option value="board_member">Board Member</option>
                                </select>

                                <label style={s.label}>Comments (optional)</label>
                                <input style={s.input} value={approverForm.comments} onChange={(e) => setApproverForm({ ...approverForm, comments: e.target.value })} placeholder="Remarks..." />

                                <button style={s.btn('#4ae3c0')} onClick={handleApprove} disabled={loading || !approverForm.approver_id || !approverForm.approver_name}>
                                    {loading ? '🔄 Processing...' : '✅ Approve Loan'}
                                </button>
                            </div>
                        )}

                        {approvals?.approvals_complete && (
                            <div style={{
                                marginTop: 16, padding: 18, borderRadius: 14, textAlign: 'center',
                                background: 'rgba(74,227,192,0.06)', border: '1px solid rgba(74,227,192,0.2)',
                            }}>
                                <span style={{ fontSize: '2rem' }}>✅</span>
                                <h3 style={{ color: '#6ee7b7', marginTop: 4, fontWeight: 500, fontSize: '0.95rem' }}>
                                    All approvals complete – Ready for execution
                                </h3>
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
