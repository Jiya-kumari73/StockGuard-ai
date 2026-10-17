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
  Info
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

  // Camera State
  const videoRef = useRef(null);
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

  // Camera handling
  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.play();
        setCameraActive(true);
      }
    } catch (err) {
      alert(`Could not start camera: ${err.message}`);
    }
  };

  const stopCamera = () => {
    if (videoRef.current && videoRef.current.srcObject) {
      const stream = videoRef.current.srcObject;
      stream.getTracks().forEach((track) => track.stop());
      videoRef.current.srcObject = null;
      setCameraActive(false);
    }
  };

  const capturePhoto = () => {
    if (!videoRef.current) return;
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth || 640;
    canvas.height = videoRef.current.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      setCapturedBlob(blob);
      setPreviewUrl(URL.createObjectURL(blob));
      stopCamera();
    }, 'image/jpeg', 0.9);
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setUploadedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
      setScanResult(null);
      setSyncSuccess('');
    }
  };

  const runAudit = async () => {
    setError('');
    setSyncSuccess('');
    setLoading(true);

    try {
      let result;
      if (inputMode === 'demo') {
        result = await api.vision.scanDemo(selectedDemo, confidence);
      } else if (inputMode === 'upload' && uploadedFile) {
        result = await api.vision.scanUpload(uploadedFile, confidence);
      } else if (inputMode === 'camera' && capturedBlob) {
        const file = new File([capturedBlob], 'webcam_shelf.jpg', { type: 'image/jpeg' });
        result = await api.vision.scanUpload(file, confidence);
      } else {
        throw new Error('Please select an image or capture a photo first.');
      }

      setScanResult(result);
    } catch (err) {
      setError(err.message || 'Vision audit failed');
    } finally {
      setLoading(false);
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
                onClick={() => { setInputMode('demo'); stopCamera(); }}
                className={`btn btn-sm ${inputMode === 'demo' ? 'btn-primary' : 'btn-outline'}`}
              >
                🚀 Demo Scenes
              </button>
              <button
                type="button"
                onClick={() => { setInputMode('upload'); stopCamera(); }}
                className={`btn btn-sm ${inputMode === 'upload' ? 'btn-primary' : 'btn-outline'}`}
              >
                📁 Upload Photo
              </button>
              <button
                type="button"
                onClick={() => { setInputMode('camera'); startCamera(); }}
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
                onChange={(e) => { setSelectedDemo(e.target.value); setScanResult(null); }}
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

        {/* Live Camera View if active */}
        {inputMode === 'camera' && cameraActive && (
          <div style={{ marginTop: '20px', textAlign: 'center' }}>
            <video ref={videoRef} style={{ width: '100%', maxWidth: '520px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }} />
            <div style={{ marginTop: '10px' }}>
              <button onClick={capturePhoto} className="btn btn-success">
                📸 Snapshot Shelf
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
                      {products.filter((p) => p.yolo_mapping).map((p) => {
                        const det = scanResult.counts_by_class[p.yolo_mapping.toLowerCase()] || 0;
                        const exp = p.expected_shelf_count;
                        const isShort = det < exp;
                        return (
                          <tr key={p.id}>
                            <td style={{ fontWeight: 700 }}>{p.name}</td>
                            <td><code>{p.yolo_mapping}</code></td>
                            <td style={{ fontWeight: 800, color: isShort ? 'var(--accent-rose)' : 'var(--accent-emerald)' }}>
                              {det} units
                            </td>
                            <td>{exp} units</td>
                            <td>
                              {isShort ? (
                                <span className="pill-tag pill-danger">
                                  Gap (-{exp - det})
                                </span>
                              ) : (
                                <span className="pill-tag pill-success">Fulfill OK</span>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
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
