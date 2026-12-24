import React, { useState, useEffect, useRef } from 'react';
import {
  Camera,
  Upload,
  Play,
  CheckCircle,
  AlertTriangle,
  RefreshCw,
  Sliders,
  History,
  Layers,
  Sparkles,
  Info,
  RotateCcw
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';

export default function ShelfScannerPage() {
  const { user } = useAuth();

  const [inputMode, setInputMode] = useState('demo'); // 'demo', 'upload', 'camera'
  const [samples, setSamples] = useState([]);
  const [selectedDemo, setSelectedDemo] = useState('beverages');
  const [confidence, setConfidence] = useState(0.25);
  const [uploadedFile, setUploadedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);

  // Scan Isolation & Race-Condition Lock
  const currentScanIdRef = useRef(0);

  // Camera State
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [cameraActive, setCameraActive] = useState(false);
  const [capturedBlob, setCapturedBlob] = useState(null);

  // Inference Results
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [scanResult, setScanResult] = useState(null);

  // Sync State
  const [syncing, setSyncing] = useState(false);
  const [syncSuccess, setSyncSuccess] = useState('');

  // Audit Logs
  const [audits, setAudits] = useState([]);
  const [products, setProducts] = useState([]);

  useEffect(() => {
    async function init() {
      try {
        const [samplesData, auditsData, prodsData] = await Promise.all([
          api.vision.getSamples(),
          api.vision.getAudits(),
          api.products.list()
        ]);
        setSamples(samplesData);
        setAudits(auditsData);
        setProducts(prodsData);
      } catch (err) {
        console.error('Failed to load vision metadata:', err);
      }
    }
    init();
  }, []);

  // Stop camera tracks cleanly
  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
  };

  // Start webcam feed with graceful fallbacks and error handling
  const startCamera = async () => {
    setError('');

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setError('Webcam is not supported in this browser environment or requires HTTPS/localhost.');
      return;
    }

    stopCamera();

    try {
      let stream;
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: 'environment' } }
        });
      } catch (e) {
        stream = await navigator.mediaDevices.getUserMedia({ video: true });
      }

      streamRef.current = stream;
      setCameraActive(true);

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.play().catch(() => {});
      }
    } catch (err) {
      let msg = `Could not access camera: ${err.message}`;
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        msg = 'Camera permission was denied. Please allow camera access in your browser settings.';
      } else if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
        msg = 'No camera device detected on your hardware.';
      } else if (err.name === 'NotReadableError' || err.name === 'TrackStartError') {
        msg = 'Camera is currently in use by another tab or application.';
      }
      setError(msg);
      setCameraActive(false);
    }
  };

  // Keep videoRef synced with streamRef when component updates
  useEffect(() => {
    if (cameraActive && videoRef.current && streamRef.current && videoRef.current.srcObject !== streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
      videoRef.current.play().catch(() => {});
    }
  }, [cameraActive, inputMode, capturedBlob]);

  // Clean up camera stream tracks when unmounting
  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  // Mode switching with scan isolation and state reset
  const switchMode = (mode) => {
    currentScanIdRef.current += 1;
    if (mode !== 'camera') {
      stopCamera();
    }
    setInputMode(mode);
    setScanResult(null);
    setError('');
    setSyncSuccess('');
    if (mode === 'camera' && !capturedBlob) {
      startCamera();
    }
  };

  // Snapshot frame from webcam
  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video || !video.videoWidth || !video.videoHeight) {
      setError('Webcam video feed is not ready. Please wait a moment.');
      return;
    }

    try {
      const canvas = document.createElement('canvas');
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

      canvas.toBlob((blob) => {
        if (!blob) {
          setError('Failed to capture frame from webcam.');
          return;
        }
        currentScanIdRef.current += 1;
        setCapturedBlob(blob);
        if (previewUrl && previewUrl.startsWith('blob:')) {
          URL.revokeObjectURL(previewUrl);
        }
        setPreviewUrl(URL.createObjectURL(blob));
        stopCamera();
        setScanResult(null);
        setError('');
      }, 'image/jpeg', 0.92);
    } catch (err) {
      setError(`Failed to snapshot camera frame: ${err.message}`);
    }
  };

  // Retake webcam snapshot
  const retakePhoto = () => {
    currentScanIdRef.current += 1;
    setCapturedBlob(null);
    if (previewUrl && previewUrl.startsWith('blob:')) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
    }
    setScanResult(null);
    setError('');
    startCamera();
  };

  // File change handler with validation and isolation
  const handleFileChange = (e) => {
    currentScanIdRef.current += 1;
    setError('');
    setSyncSuccess('');
    const file = e.target.files && e.target.files[0];
    if (!file) return;

    const allowedMime = ['image/jpeg', 'image/png', 'image/webp', 'image/jpg'];
    const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
    const allowedExts = ['.jpg', '.jpeg', '.png', '.webp'];

    if (!allowedMime.includes(file.type) && !allowedExts.includes(ext)) {
      setError('Unsupported image format. Please select a JPG, JPEG, PNG, or WEBP shelf image.');
      setUploadedFile(null);
      if (previewUrl && previewUrl.startsWith('blob:')) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
      return;
    }

    if (file.size > 15 * 1024 * 1024) {
      setError('File size exceeds 15MB limit. Please upload a compressed shelf image.');
      setUploadedFile(null);
      if (previewUrl && previewUrl.startsWith('blob:')) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
      return;
    }

    if (file.size === 0) {
      setError('Selected file is empty. Please select a valid shelf image.');
      setUploadedFile(null);
      if (previewUrl && previewUrl.startsWith('blob:')) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
      return;
    }

    if (previewUrl && previewUrl.startsWith('blob:')) {
      URL.revokeObjectURL(previewUrl);
    }
    setUploadedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setScanResult(null);
  };

  // Audit execution with request tracking and isolation
  const runAudit = async () => {
    if (loading) return; // Prevent duplicate clicks
    const thisScanId = ++currentScanIdRef.current;
    setError('');
    setSyncSuccess('');
    setScanResult(null); // Clear previous results immediately
    setLoading(true);

    try {
      let result;
      if (inputMode === 'demo') {
        if (!selectedDemo) {
          throw new Error('Please select a retail demo scene.');
        }
        result = await api.vision.scanDemo(selectedDemo, confidence);
      } else if (inputMode === 'upload') {
        if (!uploadedFile) {
          throw new Error('Please select a shelf image file to upload first.');
        }
        result = await api.vision.scanUpload(uploadedFile, confidence);
      } else if (inputMode === 'camera') {
        if (!capturedBlob) {
          throw new Error('Please snapshot a shelf image from the webcam first.');
        }
        const file = new File([capturedBlob], 'webcam_shelf.jpg', { type: 'image/jpeg' });
        result = await api.vision.scanUpload(file, confidence);
      } else {
        throw new Error('Invalid input mode selected.');
      }

      // Drop stale results if user started another scan while waiting
      if (currentScanIdRef.current !== thisScanId) {
        return;
      }

      setScanResult(result);
    } catch (err) {
      if (currentScanIdRef.current === thisScanId) {
        setError(err.message || 'Vision audit failed');
      }
    } finally {
      if (currentScanIdRef.current === thisScanId) {
        setLoading(false);
      }
    }
  };

  const handleSyncToDb = async () => {
    if (!scanResult || !scanResult.counts_by_class) return;
    setSyncing(true);
    setSyncSuccess('');
    try {
      const res = await api.vision.syncDetections(
        scanResult.counts_by_class,
        scanResult.shelf_name || 'Shelf Bay'
      );
      setSyncSuccess(`Synced! Total detected: ${res.total_detected}, Discrepancies: ${res.discrepancies}, Fulfillment: ${res.fulfillment_score}%`);
      const [updatedAudits, updatedProds] = await Promise.all([
        api.vision.getAudits(),
        api.products.list()
      ]);
      setAudits(updatedAudits);
      setProducts(updatedProds);
    } catch (err) {
      alert(`Sync failed: ${err.message}`);
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div>
      {/* Top Banner */}
      <div className="card" style={{ padding: '20px 24px', marginBottom: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '14px' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Camera size={22} style={{ color: 'var(--accent-cyan)' }} />
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Computer Vision Shelf Scanner (YOLOv8)</h2>
            </div>
            <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '4px' }}>
              Detect and count retail facings, inspect out-of-stock gaps, compare against expected planogram stock, and sync counts into the database.
            </p>
          </div>
          <span className="pill-tag pill-success">Model: YOLOv8n Active</span>
        </div>
      </div>

      {/* Control Panel Card */}
      <div className="card">
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '20px', alignItems: 'center' }}>
          {/* Input Source Selector */}
          <div>
            <label className="form-label">Shelf Imagery Source</label>
            <div style={{ display: 'flex', gap: '8px' }}>
              <button
                type="button"
                onClick={() => switchMode('demo')}
                className={`btn btn-sm ${inputMode === 'demo' ? 'btn-primary' : 'btn-outline'}`}
              >
                🚀 Demo Scenes
              </button>
              <button
                type="button"
                onClick={() => switchMode('upload')}
                className={`btn btn-sm ${inputMode === 'upload' ? 'btn-primary' : 'btn-outline'}`}
              >
                📁 Upload Photo
              </button>
              <button
                type="button"
                onClick={() => switchMode('camera')}
                className={`btn btn-sm ${inputMode === 'camera' ? 'btn-primary' : 'btn-outline'}`}
              >
                📷 Live Webcam
              </button>
            </div>
          </div>

          {/* Source Controls */}
          {inputMode === 'demo' && (
            <div>
              <label className="form-label">Preloaded Retail Scenario</label>
              <select
                className="form-control"
                value={selectedDemo}
                onChange={(e) => {
                  currentScanIdRef.current += 1;
                  setSelectedDemo(e.target.value);
                  setScanResult(null);
                  setError('');
                  setSyncSuccess('');
                }}
              >
                {samples.map((s) => (
                  <option key={s.key} value={s.key}>{s.name} ({s.section})</option>
                ))}
              </select>
            </div>
          )}

          {inputMode === 'upload' && (
            <div>
              <label className="form-label">Select Shelf Image File</label>
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={handleFileChange}
                className="form-control"
              />
            </div>
          )}

          {/* Confidence Slider */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
              <label className="form-label" style={{ marginBottom: 0 }}>Confidence Threshold</label>
              <span style={{ fontSize: '0.82rem', fontWeight: 800, color: 'var(--accent-cyan)' }}>
                {Math.round(confidence * 100)}%
              </span>
            </div>
            <input
              type="range"
              min="0.10"
              max="0.90"
              step="0.05"
              value={confidence}
              onChange={(e) => setConfidence(parseFloat(e.target.value))}
              style={{ width: '100%', accentColor: 'var(--accent-cyan)' }}
            />
          </div>

          {/* Run Action */}
          <div>
            <label className="form-label" style={{ visibility: 'hidden' }}>Action</label>
            <button
              onClick={runAudit}
              disabled={loading}
              className="btn btn-primary btn-block"
            >
              {loading ? (
                <>
                  <RefreshCw className="animate-spin" size={16} />
                  <span>Analyzing Shelf...</span>
                </>
              ) : (
                <>
                  <Play size={16} />
                  <span>Execute YOLO Vision Audit</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Demo Scene Preview Thumbnail & Details */}
        {inputMode === 'demo' && (
          <div style={{ marginTop: '18px', display: 'flex', gap: '16px', alignItems: 'center', flexWrap: 'wrap', background: 'rgba(30, 41, 59, 0.4)', padding: '12px 16px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
            <img
              src={api.vision.getSampleImageUrl(selectedDemo)}
              alt="Demo Shelf Scenario"
              style={{ width: '120px', height: '80px', objectFit: 'cover', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}
              onError={(e) => { e.target.style.display = 'none'; }}
            />
            <div>
              <div style={{ fontWeight: 700, fontSize: '0.92rem' }}>
                {samples.find(s => s.key === selectedDemo)?.name || selectedDemo}
              </div>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.82rem', marginTop: '2px', marginBottom: '6px' }}>
                {samples.find(s => s.key === selectedDemo)?.description || 'Preloaded retail shelf image ready for YOLOv8 neural analysis.'}
              </p>
              <span className="pill-tag pill-info" style={{ fontSize: '0.72rem' }}>
                {samples.find(s => s.key === selectedDemo)?.section || 'Aisle Scenario'}
              </span>
            </div>
          </div>
        )}

        {/* Uploaded Image Preview */}
        {inputMode === 'upload' && previewUrl && (
          <div style={{ marginTop: '18px', textAlign: 'center', background: 'rgba(30, 41, 59, 0.4)', padding: '12px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: '8px' }}>
              Selected Shelf Image: <strong style={{ color: 'var(--text-main)' }}>{uploadedFile?.name}</strong> ({(uploadedFile?.size / 1024).toFixed(1)} KB)
            </p>
            <img
              src={previewUrl}
              alt="Uploaded Shelf Preview"
              style={{ maxWidth: '100%', maxHeight: '280px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', objectFit: 'contain' }}
            />
          </div>
        )}

        {/* Live Camera Feed */}
        {inputMode === 'camera' && !capturedBlob && (
          <div style={{ marginTop: '20px', textAlign: 'center' }}>
            <video
              ref={videoRef}
              autoPlay
              playsInline
              muted
              style={{ width: '100%', maxWidth: '520px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)', background: '#000' }}
            />
            <div style={{ marginTop: '12px', display: 'flex', gap: '10px', justifyContent: 'center' }}>
              <button type="button" onClick={capturePhoto} className="btn btn-success">
                📸 Snapshot Shelf
              </button>
              {cameraActive ? (
                <button type="button" onClick={stopCamera} className="btn btn-outline btn-sm">
                  ⏹️ Turn Off Camera
                </button>
              ) : (
                <button type="button" onClick={startCamera} className="btn btn-primary btn-sm">
                  ▶️ Turn On Camera
                </button>
              )}
            </div>
          </div>
        )}

        {/* Captured Camera Snapshot Preview */}
        {inputMode === 'camera' && capturedBlob && previewUrl && (
          <div style={{ marginTop: '20px', textAlign: 'center', background: 'rgba(30, 41, 59, 0.4)', padding: '12px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: '8px' }}>
              Webcam Snapshot Captured (Ready for YOLO Analysis)
            </p>
            <img
              src={previewUrl}
              alt="Webcam Snapshot"
              style={{ width: '100%', maxWidth: '520px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}
            />
            <div style={{ marginTop: '10px' }}>
              <button type="button" onClick={retakePhoto} className="btn btn-outline btn-sm">
                <RotateCcw size={14} style={{ marginRight: '6px' }} />
                Retake Snapshot
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Error / Success Notifications */}
      {error && (
        <div className="card" style={{ borderColor: 'var(--accent-rose)', color: 'var(--accent-rose)' }}>
          ⚠️ {error}
        </div>
      )}

      {syncSuccess && (
        <div className="card" style={{ borderColor: 'var(--accent-emerald)', color: 'var(--accent-emerald)' }}>
          ✅ {syncSuccess}
        </div>
      )}

      {/* Results View */}
      {scanResult && (
        <div>
          {/* Metadata Bar */}
          <div className="card" style={{ padding: '14px 20px', marginBottom: '20px' }}>
            <div style={{ display: 'flex', gap: '14px', alignItems: 'center', flexWrap: 'wrap', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', gap: '10px', alignItems: 'center', flexWrap: 'wrap' }}>
                <span className="pill-tag pill-info">Source: {scanResult.shelf_name}</span>
                <span className="pill-tag pill-success">Detected: {scanResult.total_items} items</span>
                <span className="pill-tag pill-warning">Speed: {scanResult.inference_ms} ms</span>
                <span style={{ fontSize: '0.78rem', color: 'var(--text-dim)' }}>{scanResult.timestamp}</span>
              </div>

              <button
                onClick={handleSyncToDb}
                disabled={syncing}
                className="btn btn-success btn-sm"
              >
                {syncing ? 'Syncing...' : '💾 Sync Detections to Database'}
              </button>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '24px' }}>
            {/* Annotated Image */}
            <div className="card">
              <div className="card-title">
                <span>🎯 Annotated Detections (Bounding Boxes)</span>
              </div>
              {scanResult.annotated_image_base64 ? (
                <img
                  src={`data:image/jpeg;base64,${scanResult.annotated_image_base64}`}
                  alt="YOLO Detections"
                  style={{ width: '100%', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}
                />
              ) : (
                <div style={{ color: 'var(--text-dim)', textAlign: 'center', padding: '30px 0' }}>
                  No annotated image available.
                </div>
              )}
            </div>

            {/* Class Breakdown & Planogram Discrepancy Matrix */}
            <div>
              {/* Detected Classes */}
              <div className="card">
                <div className="card-title">
                  <span>📊 Detected Retail Classes</span>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(110px, 1fr))', gap: '10px' }}>
                  {Object.entries(scanResult.counts_by_class || {}).map(([cls, count]) => (
                    <div key={cls} style={{ background: 'rgba(30, 41, 59, 0.5)', padding: '10px', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
                      <div style={{ fontSize: '0.75rem', textTransform: 'capitalize', color: 'var(--text-muted)' }}>{cls}</div>
                      <div style={{ fontSize: '1.3rem', fontWeight: 800, color: 'var(--accent-cyan)' }}>{count}</div>
                    </div>
                  ))}
                  {Object.keys(scanResult.counts_by_class || {}).length === 0 && (
                    <div style={{ color: 'var(--text-dim)', fontSize: '0.85rem' }}>No retail objects recognized.</div>
                  )}
                </div>
              </div>

              {/* Planogram Discrepancy Matrix */}
              <div className="card">
                <div className="card-title">
                  <span>🚨 Shelf Planogram Discrepancy Matrix</span>
                </div>
                <div className="table-responsive">
                  <table className="custom-table" style={{ fontSize: '0.82rem' }}>
                    <thead>
                      <tr>
                        <th>Product</th>
                        <th>YOLO Class</th>
                        <th>Facing Detected</th>
                        <th>Expected Planogram</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {scanResult.planogram_matrix && scanResult.planogram_matrix.length > 0 ? (
                        scanResult.planogram_matrix.map((row, idx) => {
                          const isGap = row.status.includes('GAP');
                          const isMatch = row.status === 'MATCH';
                          const isSurplus = row.status.includes('SURPLUS');
                          return (
                            <tr key={`${row.yolo_class}-${idx}`}>
                              <td style={{ fontWeight: 700 }}>{row.product_name}</td>
                              <td><code>{row.yolo_class}</code></td>
                              <td style={{ fontWeight: 800, color: isGap ? 'var(--accent-rose)' : isMatch ? 'var(--accent-emerald)' : 'var(--accent-cyan)' }}>
                                {row.detected_count} units
                              </td>
                              <td>{row.expected_count > 0 ? `${row.expected_count} units` : 'N/A'}</td>
                              <td>
                                {isMatch ? (
                                  <span className="pill-tag pill-success">Fulfill OK</span>
                                ) : isGap ? (
                                  <span className="pill-tag pill-danger">{row.status}</span>
                                ) : isSurplus ? (
                                  <span className="pill-tag pill-warning">{row.status}</span>
                                ) : (
                                  <span className="pill-tag pill-info">{row.status}</span>
                                )}
                              </td>
                            </tr>
                          );
                        })
                      ) : (
                        <tr>
                          <td colSpan="5" style={{ textAlign: 'center', color: 'var(--text-dim)', padding: '20px' }}>
                            No planogram records matched this shelf bay.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>

          {/* Detections Breakdown (Confidence & Bounding Boxes) */}
          {scanResult.detections && scanResult.detections.length > 0 && (
            <div className="card" style={{ marginTop: '24px' }}>
              <div className="card-title">
                <span>🔍 Object Detections & Confidence Details ({scanResult.detections.length})</span>
              </div>
              <div className="table-responsive" style={{ maxHeight: '280px', overflowY: 'auto' }}>
                <table className="custom-table" style={{ fontSize: '0.82rem' }}>
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Class Label</th>
                      <th>Confidence</th>
                      <th>Bounding Box [X1, Y1, X2, Y2]</th>
                    </tr>
                  </thead>
                  <tbody>
                    {scanResult.detections.map((det) => (
                      <tr key={det.id}>
                        <td>{det.id}</td>
                        <td style={{ fontWeight: 700, textTransform: 'capitalize' }}>{det.class_name}</td>
                        <td style={{ fontWeight: 800, color: 'var(--accent-cyan)' }}>
                          {det.confidence_pct || `${Math.round(det.confidence * 100)}%`}
                        </td>
                        <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.75rem', color: 'var(--text-dim)' }}>
                          [{det.bbox.join(', ')}]
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Historical Audit Logs */}
      {audits.length > 0 && (
        <div className="card" style={{ marginTop: '24px' }}>
          <div className="card-title">
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <History size={18} style={{ color: 'var(--accent-indigo)' }} />
              <span>Historical AI Shelf Audits ({audits.length})</span>
            </div>
          </div>

          <div className="table-responsive">
            <table className="custom-table">
              <thead>
                <tr>
                  <th>Audit Timestamp</th>
                  <th>Shelf Location</th>
                  <th>Total Objects Detected</th>
                  <th>Gaps / Discrepancies</th>
                  <th>Fulfillment Score</th>
                  <th>Audit Notes</th>
                </tr>
              </thead>
              <tbody>
                {audits.map((a) => (
                  <tr key={a.id}>
                    <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.78rem', color: 'var(--text-dim)' }}>
                      {a.created_at ? new Date(a.created_at).toLocaleString() : 'N/A'}
                    </td>
                    <td style={{ fontWeight: 700 }}>{a.shelf_location}</td>
                    <td style={{ fontWeight: 800, color: 'var(--accent-cyan)' }}>{a.total_detected} units</td>
                    <td>
                      <span className={`pill-tag ${a.discrepancy_count > 0 ? 'pill-warning' : 'pill-success'}`}>
                        {a.discrepancy_count} Discrepancies
                      </span>
                    </td>
                    <td style={{ fontWeight: 800, color: 'var(--accent-emerald)' }}>
                      {a.fulfillment_score}%
                    </td>
                    <td style={{ fontSize: '0.84rem' }}>{a.notes}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
