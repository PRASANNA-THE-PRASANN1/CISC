import React, { useState } from 'react';
import { auditLoan, executeLoan, verifyBlockchain } from '../api';
import VerificationBadge from '../components/VerificationBadge';

export default function AuditPage() {
    const [loanId, setLoanId] = useState('');
    const [report, setReport] = useState(null);
    const [chainStatus, setChainStatus] = useState(null);
    const [loading, setLoading] = useState(false);
    const [executing, setExecuting] = useState(false);
    const [error, setError] = useState('');
    const [execResult, setExecResult] = useState(null);

    const handleAudit = async (e) => {
        e.preventDefault();
        if (!loanId.trim()) return;
        setLoading(true);
        setError('');
        setReport(null);
        setExecResult(null);
        try {
            const res = await auditLoan(loanId.trim());
            setReport(res.data);
        } catch (err) {
            setError(err.response?.data?.detail || 'Audit failed');
        } finally {
            setLoading(false);
        }
    };

    const handleExecute = async () => {
        setExecuting(true);
        setError('');
        try {
            const res = await executeLoan(loanId.trim());
            setExecResult(res.data);
            // Re-audit after execution
            const auditRes = await auditLoan(loanId.trim());
            setReport(auditRes.data);
        } catch (err) {
            setError(err.response?.data?.detail || 'Execution failed');
        } finally {
            setExecuting(false);
        }
    };

    const handleVerifyChain = async () => {
        try {
            const res = await verifyBlockchain();
            setChainStatus(res.data);
        } catch {
            setChainStatus({ is_valid: false, error: 'Failed to verify chain' });
        }
    };

    return (
        <div className="page-container">
            <h1 className="page-title">🔍 Audit & Verification Portal</h1>
            <p className="page-desc">Verify loan integrity, detect tampering, and manage blockchain anchoring.</p>

            {/* Search */}
            <form onSubmit={handleAudit} className="search-bar">
                <input
                    value={loanId}
                    onChange={(e) => setLoanId(e.target.value)}
                    placeholder="Enter Loan ID to audit"
                    className="search-input"
                />
                <button type="submit" className="btn btn-primary" disabled={loading}>
                    {loading ? '⏳' : '🔍 Audit Loan'}
                </button>
                <button type="button" onClick={handleVerifyChain} className="btn btn-outline">
                    ⛓ Verify Chain
                </button>
            </form>

            {error && <div className="alert alert-error">{error}</div>}

            {/* Chain verification result */}
            {chainStatus && (
                <div className={`alert ${chainStatus.is_valid ? 'alert-success' : 'alert-error'}`}>
                    <h4>⛓ Blockchain Integrity</h4>
                    <p><strong>Status:</strong> {chainStatus.is_valid ? '✅ Valid' : '❌ Compromised'}</p>
                    <p><strong>Chain Length:</strong> {chainStatus.chain_length} blocks</p>
                    <p><strong>Last Block:</strong> <code>{chainStatus.last_block_hash?.slice(0, 16)}...</code></p>
                </div>
            )}

            {/* Audit Report */}
            {report && (
                <div className="audit-report">
                    <div className="audit-header">
                        <h2>Verification Report</h2>
                        <VerificationBadge status={report.overall_status === 'AUTHENTIC' ? 'valid' : 'invalid'} />
                    </div>

                    {/* Overall status */}
                    <div className={`overall-verdict ${report.overall_status === 'AUTHENTIC' ? 'verdict-valid' : 'verdict-invalid'}`}>
                        <span className="verdict-icon">{report.overall_status === 'AUTHENTIC' ? '✅' : '🚨'}</span>
                        <span className="verdict-text">{report.overall_status}</span>
                    </div>

                    {/* Loan summary */}
                    <div className="audit-loan-summary">
                        <h3>📄 Loan Summary</h3>
                        <div className="detail-grid">
                            <div className="detail-item">
                                <span className="detail-label">Farmer</span>
                                <span className="detail-value">{report.loan.farmer_name}</span>
                            </div>
                            <div className="detail-item">
                                <span className="detail-label">Amount</span>
                                <span className="detail-value">₹{report.loan.amount?.toLocaleString('en-IN')}</span>
                            </div>
                            <div className="detail-item">
                                <span className="detail-label">Status</span>
                                <span className={`status-badge status-${report.loan.status}`}>
                                    {report.loan.status?.replace(/_/g, ' ')}
                                </span>
                            </div>
                            <div className="detail-item">
                                <span className="detail-label">Tier</span>
                                <span className="detail-value">{report.loan.approval_tier?.toUpperCase()}</span>
                            </div>
                        </div>
                        <div className="hash-display compact">
                            <span className="hash-header">🔑 Loan Hash</span>
                            <code className="hash-code">{report.loan.loan_hash}</code>
                        </div>
                    </div>

                    {/* Verification checks */}
                    <div className="audit-checks">
                        <h3>🔒 Verification Checks</h3>
                        {report.checks?.map((check, i) => (
                            <div key={i} className={`check-row check-${check.status}`}>
                                <div className="check-icon">
                                    {check.status === 'valid' ? '✅' : check.status === 'missing' || check.status === 'not_anchored' ? '⏳' : '❌'}
                                </div>
                                <div className="check-content">
                                    <strong>{check.check}</strong>
                                    <span className="check-detail">
                                        {typeof check.detail === 'object' ? JSON.stringify(check.detail, null, 1) : check.detail}
                                    </span>
                                </div>
                                <VerificationBadge status={check.status} />
                            </div>
                        ))}
                    </div>

                    {/* Execute button */}
                    {report.loan.status === 'ready_for_execution' && !execResult && (
                        <div className="execution-section">
                            <h3>🚀 Execution</h3>
                            <p>All checks passed. This loan can be executed and anchored on the blockchain.</p>
                            <button
                                className="btn btn-execute btn-lg"
                                onClick={handleExecute}
                                disabled={executing}
                            >
                                {executing ? '⏳ Executing...' : '🔗 Execute & Anchor on Blockchain'}
                            </button>
                        </div>
                    )}

                    {/* Execution result */}
                    {execResult && (
                        <div className="alert alert-success">
                            <h3>🎉 Loan Executed & Anchored!</h3>
                            <p><strong>Block Number:</strong> {execResult.blockchain_anchor?.block_number}</p>
                            <p><strong>Transaction Hash:</strong> <code>{execResult.blockchain_anchor?.transaction_hash}</code></p>
                            <p><strong>Consent Hash:</strong> <code>{execResult.blockchain_anchor?.consent_hash}</code></p>
                        </div>
                    )}

                    <p className="audit-timestamp">Verified at: {report.verified_at}</p>
                </div>
            )}
        </div>
    );
}
