/**
 * PhotoCapture.js
 * Live photo capture component using webcam.
 * Used during farmer consent to prevent signature forgery (Fraud Type 3).
 */
import React, { useRef, useState, useCallback, useEffect } from 'react';

export default function PhotoCapture({ onCapture, required = false }) {
    const videoRef = useRef(null);
    const canvasRef = useRef(null);
    const [stream, setStream] = useState(null);
    const [photo, setPhoto] = useState(null);
    const [error, setError] = useState('');
    const [cameraActive, setCameraActive] = useState(false);
    const [gpsLocation, setGpsLocation] = useState(null);

    // Get GPS location
    useEffect(() => {
        if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(
                (position) => {
                    setGpsLocation({
                        latitude: position.coords.latitude,
                        longitude: position.coords.longitude,
                    });
                },
                () => {
                    // GPS not available then mock 
                    setGpsLocation({ latitude: 19.0760, longitude: 72.8777 }); // Mumbai
                }
            );
        } else {
            setGpsLocation({ latitude: 19.0760, longitude: 72.8777 });
        }
    }, []);

    const startCamera = useCallback(async () => {
        try {
            setError('');
            const mediaStream = await navigator.mediaDevices.getUserMedia({
                video: { facingMode: 'user', width: 480, height: 360 },
            });
            setStream(mediaStream);
            if (videoRef.current) {
                videoRef.current.srcObject = mediaStream;
            }
            setCameraActive(true);
        } catch (err) {
            setError('Camera access denied. Please allow camera access for identity verification.');
            // mock photo option
            setCameraActive(false);
        }
    }, []);

    const stopCamera = useCallback(() => {
        if (stream) {
            stream.getTracks().forEach((track) => track.stop());
            setStream(null);
        }
        setCameraActive(false);
    }, [stream]);

    const capturePhoto = useCallback(() => {
        if (videoRef.current && canvasRef.current) {
            const canvas = canvasRef.current;
            const video = videoRef.current;
            canvas.width = video.videoWidth || 480;
            canvas.height = video.videoHeight || 360;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(video, 0, 0);

            //timestamp overlay
            ctx.fillStyle = 'rgba(0, 0, 0, 0.5)';
            ctx.fillRect(0, canvas.height - 30, canvas.width, 30);
            ctx.fillStyle = '#fff';
            ctx.font = '12px monospace';
            ctx.fillText(
                `${new Date().toISOString()} | GPS: ${gpsLocation?.latitude?.toFixed(4)}, ${gpsLocation?.longitude?.toFixed(4)}`,
                5,
                canvas.height - 10
            );

            const dataUrl = canvas.toDataURL('image/jpeg', 0.8);
            const base64 = dataUrl.split(',')[1];
            setPhoto(dataUrl);
            stopCamera();

            //device fingerprint
            const deviceFingerprint = JSON.stringify({
                userAgent: navigator.userAgent,
                platform: navigator.platform,
                language: navigator.language,
                screenRes: `${screen.width}x${screen.height}`,
                timestamp: new Date().toISOString(),
            });

            if (onCapture) {
                onCapture({
                    photoBase64: base64,
                    gpsLatitude: gpsLocation?.latitude,
                    gpsLongitude: gpsLocation?.longitude,
                    deviceFingerprint,
                });
            }
        }
    }, [gpsLocation, onCapture, stopCamera]);

    const useMockPhoto = () => {
        // For demo when camera is not available
        const mockBase64 = btoa('MOCK_PHOTO_DATA_FOR_DEMO');
        setPhoto(null); // No preview for mock
        const deviceFingerprint = JSON.stringify({
            userAgent: navigator.userAgent,
            platform: navigator.platform,
            language: navigator.language,
            screenRes: `${screen.width}x${screen.height}`,
            timestamp: new Date().toISOString(),
            mock: true,
        });

        if (onCapture) {
            onCapture({
                photoBase64: mockBase64,
                gpsLatitude: gpsLocation?.latitude || 19.076,
                gpsLongitude: gpsLocation?.longitude || 72.877,
                deviceFingerprint,
            });
        }
        setError('');
    };

    const retake = () => {
        setPhoto(null);
        if (onCapture) onCapture(null);
        startCamera();
    };

    return (
        <div className="card p-3 mb-3">
            <h6>📸 Live Photo Verification {required && <span className="text-danger">*</span>}</h6>
            <p style={{ fontSize: '0.85em', color: '#666' }}>
                A live photo is captured during consent to prevent identity fraud.
                The photo hash is stored as tamper-proof evidence.
            </p>

            {error && (
                <div className="alert alert-warning">
                    {error}
                    <button className="btn btn-sm btn-outline-secondary ms-2" onClick={useMockPhoto}>
                        Use Demo Mode (No Camera)
                    </button>
                </div>
            )}

            {!photo && !cameraActive && !error && (
                <button className="btn btn-outline-primary" onClick={startCamera}>
                    📷 Open Camera
                </button>
            )}

            {cameraActive && (
                <div>
                    <video
                        ref={videoRef}
                        autoPlay
                        playsInline
                        muted
                        style={{ width: '100%', maxWidth: 480, borderRadius: 8, border: '2px solid #007bff' }}
                    />
                    <div className="mt-2">
                        <button className="btn btn-success me-2" onClick={capturePhoto}>
                            📸 Capture Photo
                        </button>
                        <button className="btn btn-outline-secondary" onClick={stopCamera}>
                            Cancel
                        </button>
                    </div>
                </div>
            )}

            {photo && (
                <div>
                    <img
                        src={photo}
                        alt="Captured"
                        style={{ width: '100%', maxWidth: 480, borderRadius: 8, border: '2px solid #28a745' }}
                    />
                    <div className="mt-2">
                        <span className="badge bg-success me-2">✅ Photo Captured</span>
                        <button className="btn btn-sm btn-outline-primary" onClick={retake}>
                            🔄 Retake
                        </button>
                    </div>
                    {gpsLocation && (
                        <small className="text-muted d-block mt-1">
                            📍 GPS: {gpsLocation.latitude.toFixed(4)}, {gpsLocation.longitude.toFixed(4)}
                        </small>
                    )}
                </div>
            )}

            <canvas ref={canvasRef} style={{ display: 'none' }} />
        </div>
    );
}
