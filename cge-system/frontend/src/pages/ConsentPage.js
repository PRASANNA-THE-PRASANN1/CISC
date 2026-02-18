/**
 * ConsentPage.js – Clerk-operated farmer consent workflow.
 * Bilingual (Hindi/English) with large fonts for farmer readability.
 * Sequential steps: Search Loan → Verify Account → Capture Photo → OTP Consent → Biometric.
 */

import React, { useState, useCallback, useRef } from 'react';
import {
    getLoan,
    createFarmerConsent,
    createDisbursementConsent,
} from '../api';

const STEPS = [
    { key: 'search', label: 'Search Loan / लोन खोजें' },
    { key: 'verify_account', label: 'Verify Account / खाता सत्यापित करें' },
    { key: 'photo', label: 'Capture Photo / फोटो लें' },
    { key: 'otp', label: 'OTP Consent / OTP सहमति' },
    { key: 'biometric', label: 'Biometric / बायोमेट्रिक' },
    { key: 'complete', label: 'Done / पूर्ण' },
];

export default function ConsentPage() {
    const [step, setStep] = useState(0);
    const [loanId, setLoanId] = useState('');
    const [loan, setLoan] = useState(null);
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const [accountNumber, setAccountNumber] = useState('');
    const [accountName, setAccountName] = useState('');
    const [ifscCode, setIfscCode] = useState('');
    const [disbursementDone, setDisbursementDone] = useState(false);

    const videoRef = useRef(null);
    const canvasRef = useRef(null);
    const [photoData, setPhotoData] = useState(null);
    const [cameraActive, setCameraActive] = useState(false);

    const [otp, setOtp] = useState('');
    const [otpRef, setOtpRef] = useState('');
    const [otpSent, setOtpSent] = useState(false);
    const [demoOtp, setDemoOtp] = useState('');

    const [fingerprintHash, setFingerprintHash] = useState('');
    const [biometricCaptured, setBiometricCaptured] = useState(false);

    const [consentResult, setConsentResult] = useState(null);

    const currentStep = STEPS[step];

    /* ── Styles ── */
    const s = {
        container: { maxWidth: 720, margin: '0 auto', animation: 'drift-up 0.5s ease-out' },
        glass: {
            background: 'rgba(14,14,36,0.55)', backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255,255,255,0.06)', borderRadius: 18, padding: '2rem',
        },
        title: {
            fontSize: '1.5rem', fontWeight: 600,
            background: 'linear-gradient(135deg, #64d8ff, #a78bfa)',
            WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
            marginBottom: '0.4rem', letterSpacing: '0.02em',
        },
        subtitle: { fontSize: '0.9rem', color: '#8b96a9', marginBottom: '1.5rem', fontWeight: 300 },
        stepBar: { display: 'flex', gap: 4, marginBottom: '1.2rem' },
        stepDot: (active, done) => ({
            flex: 1, height: 5, borderRadius: 3,
            background: done ? '#4ae3c0' : active ? '#818cf8' : 'rgba(255,255,255,0.06)',
            transition: 'all 0.5s', boxShadow: done ? '0 0 8px rgba(74,227,192,0.2)' : 'none',
        }),
        stepLabel: {
            textAlign: 'center', fontSize: '0.78rem', color: '#5b6578',
            marginBottom: '1.5rem', fontWeight: 300,
        },
        input: {
            width: '100%', padding: '14px 16px',
            border: '1px solid rgba(255,255,255,0.06)', borderRadius: 10,
            fontSize: '1rem', background: 'rgba(6,6,16,0.5)', color: '#e8edf5',
            fontFamily: "'Sora', sans-serif", fontWeight: 300,
            outline: 'none', boxSizing: 'border-box', marginBottom: '1rem',
            transition: 'border-color 0.3s',
        },
        btn: (color = '#818cf8') => ({
            padding: '14px 28px',
            background: `linear-gradient(135deg, ${color}, ${color}dd)`,
            color: '#fff', border: 'none', borderRadius: 12,
            fontSize: '1rem', fontWeight: 500, cursor: 'pointer',
            width: '100%', marginTop: 8,
            fontFamily: "'Sora', sans-serif",
            transition: 'all 0.4s cubic-bezier(0.23,1,0.32,1)',
            letterSpacing: '0.02em',
        }),
        error: {
            color: '#fca5a5', background: 'rgba(248,113,113,0.08)',
            border: '1px solid rgba(248,113,113,0.25)',
            padding: '12px 16px', borderRadius: 12, marginBottom: '1rem', fontSize: '0.88rem',
        },
        loanCard: {
            background: 'rgba(74,227,192,0.06)', border: '1px solid rgba(74,227,192,0.2)',
            borderRadius: 14, padding: '1.2rem', marginBottom: '1.5rem',
        },
        loanLabel: { fontSize: '1.4rem', fontWeight: 700, color: '#6ee7b7' },
        loanDetail: { fontSize: '1rem', color: '#c4cdd8', lineHeight: 2, fontWeight: 300 },
        badge: (color) => ({
            display: 'inline-block', padding: '4px 12px', borderRadius: 999,
            fontSize: '0.78rem', fontWeight: 600, color: '#fff', background: color, marginLeft: 8,
        }),
        successBox: {
            background: 'rgba(74,227,192,0.06)', border: '1px solid rgba(74,227,192,0.2)',
            borderRadius: 18, padding: '2rem', textAlign: 'center',
        },
    };

    /* ── Handlers ── */
    const searchLoan = useCallback(async () => {
        setError(''); setLoading(true);
        try {
            const res = await getLoan(loanId.trim());
            if (res.data.status !== 'pending_farmer_consent') {
                setError(`Loan status is "${res.data.status}" – consent not applicable.`);
                setLoading(false); return;
            }
            setLoan(res.data); setStep(1);
        } catch (e) { setError(e.response?.data?.detail || 'Loan not found'); }
        setLoading(false);
    }, [loanId]);

    const submitDisbursement = useCallback(async () => {
        setError(''); setLoading(true);
        try {
            await createDisbursementConsent(loan.loan_id, {
                account_number: accountNumber, account_holder_name: accountName, ifsc_code: ifscCode,
            });
            setDisbursementDone(true); setStep(2);
        } catch (e) {
            const msg = e.response?.data?.detail || 'Verification failed';
            if (typeof msg === 'string' && msg.includes('already exists')) {
                setDisbursementDone(true); setStep(2);
            } else { setError(typeof msg === 'string' ? msg : JSON.stringify(msg)); }
        }
        setLoading(false);
    }, [loan, accountNumber, accountName, ifscCode]);

    const startCamera = useCallback(async () => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ video: true });
            if (videoRef.current) { videoRef.current.srcObject = stream; videoRef.current.play(); setCameraActive(true); }
        } catch { setPhotoData('MOCK_PHOTO_BASE64_DATA'); setStep(3); }
    }, []);

    const capturePhoto = useCallback(() => {
        if (videoRef.current && canvasRef.current) {
            const ctx = canvasRef.current.getContext('2d');
            canvasRef.current.width = videoRef.current.videoWidth;
            canvasRef.current.height = videoRef.current.videoHeight;
            ctx.drawImage(videoRef.current, 0, 0);
            const data = canvasRef.current.toDataURL('image/jpeg', 0.8);
            setPhotoData(data);
            const tracks = videoRef.current.srcObject?.getTracks();
            tracks?.forEach((t) => t.stop());
            setCameraActive(false);
        } else { setPhotoData('MOCK_PHOTO_BASE64_DATA'); }
        setStep(3);
    }, []);

    const sendOtp = useCallback(async () => {
        setError(''); setLoading(true);
        try {
            const res = await fetch(`http://localhost:8000/api/identity/send-otp?mobile=${loan.farmer_mobile}`, { method: 'POST' });
            const data = await res.json();
            setOtpRef(data.otp_reference_id); setDemoOtp(data.demo_otp || ''); setOtpSent(true);
        } catch (e) { setError('Failed to send OTP'); }
        setLoading(false);
    }, [loan]);

    const captureBiometric = useCallback(async () => {
        setError(''); setLoading(true);
        try {
            const res = await fetch(`http://localhost:8000/api/identity/capture-biometric?farmer_id=${loan.farmer_id}`, { method: 'POST' });
            const data = await res.json();
            setFingerprintHash(data.fingerprint_hash); setBiometricCaptured(true);
        } catch { setError('Biometric capture failed'); }
        setLoading(false);
    }, [loan]);

    const submitConsent = useCallback(async () => {
        setError(''); setLoading(true);
        try {
            const res = await createFarmerConsent(loan.loan_id, {
                otp, bank_kyc_verified: true, otp_reference_id: otpRef,
                fingerprint_hash: fingerprintHash || null, live_photo_base64: photoData || null,
                gps_latitude: null, gps_longitude: null,
                device_fingerprint: navigator.userAgent, device_info: { browser: navigator.userAgent },
            });
            setConsentResult(res.data); setStep(5);
        } catch (e) { setError(e.response?.data?.detail || 'Consent submission failed'); }
        setLoading(false);
    }, [loan, otp, otpRef, fingerprintHash, photoData]);

    /* ── Render ── */
    return (
        <div style={s.container}>
            <div style={s.glass}>
                <h1 style={s.title}>🏦 Farmer Consent / किसान सहमति</h1>
                <p style={s.subtitle}>Clerk-operated consent workflow · क्लर्क संचालित सहमति प्रक्रिया</p>

                {/* Step progress */}
                <div style={s.stepBar}>
                    {STEPS.map((st, i) => (
                        <div key={st.key} style={s.stepDot(i === step, i < step)} />
                    ))}
                </div>
                <div style={s.stepLabel}>
                    Step {step + 1} of {STEPS.length}: <strong style={{ color: '#c4cdd8' }}>{currentStep.label}</strong>
                </div>

                {error && <div style={s.error}>⚠ {error}</div>}

                {/* STEP 0: Search */}
                {step === 0 && (
                    <div>
                        <label style={{ fontSize: '1rem', fontWeight: 500, display: 'block', marginBottom: 10, color: '#c4cdd8' }}>
                            Enter Loan ID / लोन आईडी दर्ज करें:
                        </label>
                        <input
                            style={s.input} placeholder="e.g. LN1707848123000"
                            value={loanId} onChange={(e) => setLoanId(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && searchLoan()}
                        />
                        <button style={s.btn()} onClick={searchLoan} disabled={loading || !loanId.trim()}>
                            {loading ? '🔄 Searching...' : '🔍 Search / खोजें'}
                        </button>
                    </div>
                )}

                {/* STEP 1: Verify Account */}
                {step === 1 && loan && (
                    <div>
                        <div style={s.loanCard}>
                            <div style={s.loanLabel}>
                                ₹{loan.amount?.toLocaleString('en-IN')}
                                <span style={s.badge('rgba(129,140,248,0.7)')}>{loan.approval_tier}</span>
                            </div>
                            <div style={s.loanDetail}>
                                <strong style={{ color: '#e8edf5' }}>किसान / Farmer:</strong> {loan.farmer_name} ({loan.farmer_id})<br />
                                <strong style={{ color: '#e8edf5' }}>मोबाइल / Mobile:</strong> {loan.farmer_mobile}<br />
                                <strong style={{ color: '#e8edf5' }}>उद्देश्य / Purpose:</strong> {loan.purpose}<br />
                                <strong style={{ color: '#e8edf5' }}>अवधि / Tenure:</strong> {loan.tenure_months} months at {loan.interest_rate}%
                            </div>
                        </div>

                        <h3 style={{ marginBottom: 12, color: '#c4cdd8', fontWeight: 500 }}>🏧 Disbursement Account / वितरण खाता</h3>
                        <input style={s.input} placeholder="Account Number / खाता संख्या" value={accountNumber} onChange={(e) => setAccountNumber(e.target.value)} />
                        <input style={s.input} placeholder="Account Holder Name / खाता धारक का नाम" value={accountName} onChange={(e) => setAccountName(e.target.value)} />
                        <input style={s.input} placeholder="IFSC Code / आईएफएससी कोड" value={ifscCode} onChange={(e) => setIfscCode(e.target.value)} />
                        <button style={s.btn('#4ae3c0')} onClick={submitDisbursement} disabled={loading || !accountNumber || !accountName || !ifscCode}>
                            {loading ? '🔄 Verifying...' : '✅ Verify & Proceed / सत्यापित करें'}
                        </button>
                    </div>
                )}

                {/* STEP 2: Photo Capture */}
                {step === 2 && (
                    <div>
                        <h3 style={{ marginBottom: 12, color: '#c4cdd8', fontWeight: 500 }}>📷 Live Photo Capture / लाइव फोटो लें</h3>
                        <p style={{ color: '#8b96a9', marginBottom: 16, fontSize: '0.92rem', fontWeight: 300 }}>
                            Take a current photo of the farmer as proof of presence.<br />
                            किसान की वर्तमान फोटो लें।
                        </p>
                        <video ref={videoRef} style={{ width: '100%', borderRadius: 12, display: cameraActive ? 'block' : 'none', marginBottom: 12, border: '1px solid rgba(255,255,255,0.06)' }} />
                        <canvas ref={canvasRef} style={{ display: 'none' }} />
                        {photoData && (
                            <div style={{ textAlign: 'center', marginBottom: 16 }}>
                                <span style={s.badge('#4ae3c0')}>✅ Photo Captured</span>
                            </div>
                        )}
                        {!cameraActive && !photoData && (
                            <button style={s.btn()} onClick={startCamera}>📷 Start Camera / कैमरा शुरू करें</button>
                        )}
                        {cameraActive && (
                            <button style={s.btn('#fbbf24')} onClick={capturePhoto}>📸 Capture Photo / फोटो लें</button>
                        )}
                        {photoData && (
                            <button style={s.btn('#4ae3c0')} onClick={() => setStep(3)}>➡️ Next: OTP / अगला: OTP</button>
                        )}
                    </div>
                )}

                {/* STEP 3: OTP */}
                {step === 3 && (
                    <div>
                        <h3 style={{ marginBottom: 12, color: '#c4cdd8', fontWeight: 500 }}>📱 OTP Consent / OTP सहमति</h3>
                        {loan && (
                            <div style={{ ...s.loanCard, background: 'rgba(251,191,36,0.06)', borderColor: 'rgba(251,191,36,0.2)', marginBottom: 20 }}>
                                <div style={{ fontSize: '1.15rem', fontWeight: 600, color: '#fbbf24' }}>
                                    ⚠️ Read to Farmer / किसान को पढ़ कर सुनाएं:
                                </div>
                                <div style={{ fontSize: '1.05rem', lineHeight: 2, marginTop: 8, color: '#c4cdd8' }}>
                                    "आपके नाम पर <strong style={{ color: '#e8edf5' }}>₹{loan.amount?.toLocaleString('en-IN')}</strong> का लोन<br />
                                    उद्देश्य: <strong style={{ color: '#e8edf5' }}>{loan.purpose}</strong><br />
                                    अवधि: <strong style={{ color: '#e8edf5' }}>{loan.tenure_months} महीने</strong><br />
                                    ब्याज दर: <strong style={{ color: '#e8edf5' }}>{loan.interest_rate}%</strong><br />
                                    क्या आप सहमत हैं? / Do you agree?"
                                </div>
                            </div>
                        )}
                        {!otpSent ? (
                            <button style={s.btn('#818cf8')} onClick={sendOtp} disabled={loading}>
                                {loading ? '🔄 Sending...' : '📱 Send OTP / OTP भेजें'}
                            </button>
                        ) : (
                            <div>
                                {demoOtp && (
                                    <div style={{
                                        background: 'rgba(129,140,248,0.08)', border: '1px solid rgba(129,140,248,0.2)',
                                        padding: '12px 16px', borderRadius: 12, marginBottom: 14,
                                        fontFamily: "'Space Mono', monospace", fontSize: '1rem', color: '#a78bfa',
                                    }}>
                                        🧪 Demo OTP: <strong style={{ color: '#e8edf5' }}>{demoOtp}</strong>
                                        <br /><small style={{ color: '#5b6578' }}>Ref: {otpRef}</small>
                                    </div>
                                )}
                                <input
                                    style={{ ...s.input, fontSize: '1.4rem', textAlign: 'center', letterSpacing: '0.5rem', color: '#64d8ff', fontFamily: "'Space Mono', monospace" }}
                                    placeholder="_ _ _ _ _ _" value={otp}
                                    onChange={(e) => setOtp(e.target.value.replace(/\D/g, '').slice(0, 6))}
                                    maxLength={6}
                                />
                                <button style={s.btn('#4ae3c0')} onClick={() => setStep(4)} disabled={otp.length < 4}>
                                    ✅ Proceed to Biometric / बायोमेट्रिक पर जाएं
                                </button>
                            </div>
                        )}
                    </div>
                )}

                {/* STEP 4: Biometric */}
                {step === 4 && (
                    <div>
                        <h3 style={{ marginBottom: 12, color: '#c4cdd8', fontWeight: 500 }}>🔐 Local Biometric / स्थानीय बायोमेट्रिक</h3>
                        <p style={{ color: '#8b96a9', marginBottom: 16, fontWeight: 300, fontSize: '0.92rem' }}>
                            Capture fingerprint as proof of physical presence.<br />
                            उपस्थिति के प्रमाण के रूप में फिंगरप्रिंट लें।<br />
                            <em style={{ fontSize: '0.82rem', color: '#5b6578' }}>(Stored locally only – NOT sent to UIDAI)</em>
                        </p>
                        {!biometricCaptured ? (
                            <button style={s.btn('#a78bfa')} onClick={captureBiometric} disabled={loading}>
                                {loading ? '🔄 Capturing...' : '🔐 Capture Fingerprint / फिंगरप्रिंट लें'}
                            </button>
                        ) : (
                            <div>
                                <div style={{
                                    background: 'rgba(167,139,250,0.08)', border: '1px solid rgba(167,139,250,0.2)',
                                    padding: '14px 16px', borderRadius: 12, marginBottom: 16, color: '#c4cdd8',
                                }}>
                                    ✅ Fingerprint captured<br />
                                    <small style={{ fontFamily: "'Space Mono', monospace", color: '#5b6578' }}>
                                        Hash: {fingerprintHash.slice(0, 24)}...
                                    </small>
                                </div>
                                <button style={s.btn('#4ae3c0')} onClick={submitConsent} disabled={loading}>
                                    {loading ? '🔄 Submitting...' : '✅ Submit Consent / सहमति जमा करें'}
                                </button>
                            </div>
                        )}
                        {!biometricCaptured && (
                            <button style={{ ...s.btn('#5b6578'), marginTop: 8 }} onClick={() => submitConsent()}>
                                ⏩ Skip Biometric (device unavailable)
                            </button>
                        )}
                    </div>
                )}

                {/* STEP 5: Complete */}
                {step === 5 && consentResult && (
                    <div style={s.successBox}>
                        <div style={{ fontSize: '3rem', marginBottom: 12 }}>✅</div>
                        <h2 style={{ color: '#6ee7b7', marginBottom: 8, fontWeight: 600 }}>
                            Consent Recorded / सहमति दर्ज
                        </h2>
                        <p style={{ fontSize: '1rem', color: '#8b96a9', fontWeight: 300 }}>
                            Farmer consent has been cryptographically recorded.<br />
                            किसान की सहमति क्रिप्टोग्राफिक रूप से दर्ज की गई है।
                        </p>
                        <div style={{
                            background: 'rgba(6,6,16,0.5)', borderRadius: 12, padding: '1rem', marginTop: 16,
                            textAlign: 'left', fontSize: '0.85rem', fontFamily: "'Space Mono', monospace",
                            color: '#64d8ff', border: '1px solid rgba(255,255,255,0.06)',
                        }}>
                            <strong style={{ color: '#c4cdd8' }}>Loan:</strong> {consentResult.loan_id}<br />
                            <strong style={{ color: '#c4cdd8' }}>Method:</strong> {consentResult.consent_method}<br />
                            <strong style={{ color: '#c4cdd8' }}>Hash:</strong> {consentResult.loan_hash?.slice(0, 24)}...<br />
                            <strong style={{ color: '#c4cdd8' }}>Bank KYC:</strong> {consentResult.bank_kyc_verified ? '✅' : '❌'}<br />
                            <strong style={{ color: '#c4cdd8' }}>Fingerprint:</strong> {consentResult.fingerprint_hash ? '✅' : 'Skipped'}<br />
                            <strong style={{ color: '#c4cdd8' }}>Photo:</strong> {consentResult.live_photo_hash ? '✅' : 'N/A'}<br />
                            <strong style={{ color: '#c4cdd8' }}>Time:</strong> {new Date(consentResult.consented_at).toLocaleString()}
                        </div>
                        <p style={{ marginTop: 16, fontSize: '0.88rem', color: '#64d8ff', fontWeight: 400 }}>
                            📱 Confirmation SMS sent to farmer's mobile.
                        </p>
                        <button style={{ ...s.btn('#818cf8'), marginTop: 12 }} onClick={() => window.location.reload()}>
                            🔄 New Consent / नई सहमति
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}
