import { useEffect, useMemo, useRef, useState } from "react";

const features = [
  { title: "Vehicle Detection", subtitle: "YOLO-based vehicle tracking", icon: "VD" },
  { title: "Plate Reading", subtitle: "ANPR via OCR pipeline", icon: "PR" },
  { title: "Red-Light Rule", subtitle: "Stop-line crossing logic", icon: "RL" },
  { title: "Over-Speed Rule", subtitle: "Line-timing speed estimate", icon: "OS" },
  { title: "Evidence Capture", subtitle: "Screenshot-backed cases", icon: "EC" },
];

const team = [
  { name: "Krishna", role: "System Architect" },
  { name: "Aditya Varshney", role: "Integration Engineer" },
  { name: "Alok Bhadauria", role: "ML Engineer" },
];

const ANALYZE_INTERVAL_MS = 1200;

export default function App() {
  const apiBaseUrl = useMemo(
    () => (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, ""),
    [],
  );

  const [darkMode, setDarkMode] = useState(true);
  const [cameraState, setCameraState] = useState("idle");
  const [error, setError] = useState("");
  const [videoLabel, setVideoLabel] = useState("Waiting for feed...");
  const [uploadedUrl, setUploadedUrl] = useState("");
  const [cases, setCases] = useState([]);
  const [stats, setStats] = useState({
    apiStatus: "checking",
    pipeline: "unknown",
    signalState: "unknown",
    vehicleCount: 0,
    newCaseCount: 0,
    lastUpdate: "never",
  });

  const mediaStreamRef = useRef(null);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const analyzeTimerRef = useRef(null);
  const inFlightRef = useRef(false);
  const cameraStateRef = useRef("idle");

  useEffect(() => {
    document.body.dataset.theme = darkMode ? "dark" : "light";
  }, [darkMode]);

  useEffect(() => {
    cameraStateRef.current = cameraState;
  }, [cameraState]);

  useEffect(() => {
    loadHealth();
    loadRecentCases();
    const healthTimer = window.setInterval(loadHealth, 20000);
    return () => window.clearInterval(healthTimer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    return () => {
      stopAnalyzeLoop();
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      }
      if (uploadedUrl) {
        URL.revokeObjectURL(uploadedUrl);
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [uploadedUrl]);

  const badgeClass = useMemo(() => `status-badge ${cameraState}`, [cameraState]);

  const toAbsoluteEvidenceUrl = (relativeUrl) => {
    if (!relativeUrl) return "";
    try {
      return new URL(relativeUrl, apiBaseUrl).toString();
    } catch {
      return relativeUrl;
    }
  };

  const normalizeCase = (raw) => ({
    ...raw,
    evidenceUrl: toAbsoluteEvidenceUrl(raw.screenshot_url),
  });

  const mergeNewCases = (incoming) => {
    if (!incoming.length) return;
    setCases((prev) => {
      const map = new Map(prev.map((item) => [item.case_id, item]));
      for (const item of incoming) {
        map.set(item.case_id, item);
      }
      return Array.from(map.values())
        .sort((a, b) => (a.timestamp < b.timestamp ? 1 : -1))
        .slice(0, 30);
    });
  };

  const loadHealth = async () => {
    try {
      const response = await fetch(`${apiBaseUrl}/api/health`);
      if (!response.ok) throw new Error("Health endpoint not reachable");
      const payload = await response.json();
      setStats((prev) => ({
        ...prev,
        apiStatus: "online",
        pipeline: payload.pipeline || "unknown",
      }));
    } catch {
      setStats((prev) => ({ ...prev, apiStatus: "offline" }));
    }
  };

  const loadRecentCases = async () => {
    try {
      const response = await fetch(`${apiBaseUrl}/api/cases?limit=20`);
      if (!response.ok) return;
      const payload = await response.json();
      const normalized = (payload.cases || []).map(normalizeCase);
      setCases(normalized);
    } catch {
      // Keep UI usable if backend is not up yet.
    }
  };

  const startAnalyzeLoop = () => {
    stopAnalyzeLoop();
    analyzeTimerRef.current = window.setInterval(() => {
      analyzeCurrentFrame();
    }, ANALYZE_INTERVAL_MS);
  };

  const stopAnalyzeLoop = () => {
    if (analyzeTimerRef.current) {
      window.clearInterval(analyzeTimerRef.current);
      analyzeTimerRef.current = null;
    }
  };

  const frameToDataUrl = () => {
    const video = videoRef.current;
    if (!video || video.readyState < 2) return "";

    const width = video.videoWidth;
    const height = video.videoHeight;
    if (!width || !height) return "";

    if (!canvasRef.current) {
      canvasRef.current = document.createElement("canvas");
    }
    canvasRef.current.width = width;
    canvasRef.current.height = height;
    const ctx = canvasRef.current.getContext("2d");
    if (!ctx) return "";

    ctx.drawImage(video, 0, 0, width, height);
    return canvasRef.current.toDataURL("image/jpeg", 0.72);
  };

  const analyzeCurrentFrame = async () => {
    if (inFlightRef.current || cameraStateRef.current === "idle") return;

    const image = frameToDataUrl();
    if (!image) return;

    inFlightRef.current = true;
    try {
      const response = await fetch(`${apiBaseUrl}/api/analyze-frame`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image }),
      });
      if (!response.ok) {
        const errorPayload = await response.json().catch(() => ({}));
        throw new Error(errorPayload.message || "Frame analysis failed");
      }

      const payload = await response.json();
      const normalizedNew = (payload.new_cases || []).map(normalizeCase);
      mergeNewCases(normalizedNew);

      setStats((prev) => ({
        ...prev,
        signalState: payload.signal_state || "unknown",
        vehicleCount: payload.vehicle_count || 0,
        newCaseCount: payload.new_case_count || 0,
        lastUpdate: new Date().toLocaleTimeString(),
      }));
      setError("");
    } catch (err) {
      setError(err.message || "Unable to analyze frame");
      setStats((prev) => ({ ...prev, apiStatus: "offline" }));
    } finally {
      inFlightRef.current = false;
    }
  };

  const startCamera = async () => {
    setError("");
    try {
      stopCamera();
      if (uploadedUrl) {
        URL.revokeObjectURL(uploadedUrl);
        setUploadedUrl("");
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      });
      mediaStreamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.src = "";
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraState("live");
      cameraStateRef.current = "live";
      setVideoLabel("Live camera feed active");
      startAnalyzeLoop();
    } catch {
      setCameraState("error");
      setError("Camera access failed. Allow permissions and retry.");
      setVideoLabel("Feed unavailable");
    }
  };

  const stopCamera = () => {
    stopAnalyzeLoop();

    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
      videoRef.current.src = "";
      videoRef.current.pause();
    }
    setCameraState("idle");
    cameraStateRef.current = "idle";
    setVideoLabel("Feed stopped");
    setStats((prev) => ({ ...prev, newCaseCount: 0 }));
  };

  const onUploadVideo = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setError("");
    stopCamera();

    const objectUrl = URL.createObjectURL(file);
    if (uploadedUrl) URL.revokeObjectURL(uploadedUrl);
    setUploadedUrl(objectUrl);

    if (videoRef.current) {
      videoRef.current.srcObject = null;
      videoRef.current.src = objectUrl;
      await videoRef.current.play().catch(() => {});
    }
    setCameraState("upload");
    cameraStateRef.current = "upload";
    setVideoLabel(`Playing file: ${file.name}`);
    startAnalyzeLoop();
  };

  return (
    <div className="site-shell">
      <header className="topbar">
        <h1>We are Data Diver</h1>
        <nav>
          <a href="#home">Home</a>
          <a href="#features">Features</a>
          <a href="#about">About</a>
          <button onClick={() => setDarkMode((v) => !v)}>
            {darkMode ? "Light Mode" : "Dark Mode"}
          </button>
        </nav>
      </header>

      <main>
        <section id="home" className="hero">
          <div className="hero-copy">
            <p className="eyebrow">Empowering Real-Time Video Analysis</p>
            <h2>Traffic Violation AI Platform</h2>
            <p>
              Live feed intake, vehicle and plate detection, automatic violation case creation,
              and screenshot evidence for transparency.
            </p>
            <p className="api-line">API: {apiBaseUrl}</p>
          </div>

          <div className="feed-panel">
            <div className="feed-head">
              <strong>Live Feed Console</strong>
              <span className={badgeClass}>{cameraState}</span>
            </div>

            <video ref={videoRef} className="video-feed" autoPlay muted controls />
            <p className="video-label">{videoLabel}</p>
            {error ? <p className="error-text">{error}</p> : null}

            <div className="metrics-grid">
              <div>
                <span className="metric-label">API</span>
                <strong>{stats.apiStatus}</strong>
              </div>
              <div>
                <span className="metric-label">Pipeline</span>
                <strong>{stats.pipeline}</strong>
              </div>
              <div>
                <span className="metric-label">Signal</span>
                <strong>{stats.signalState}</strong>
              </div>
              <div>
                <span className="metric-label">Vehicles</span>
                <strong>{stats.vehicleCount}</strong>
              </div>
              <div>
                <span className="metric-label">New Cases</span>
                <strong>{stats.newCaseCount}</strong>
              </div>
              <div>
                <span className="metric-label">Last Update</span>
                <strong>{stats.lastUpdate}</strong>
              </div>
            </div>

            <div className="feed-actions">
              <button onClick={startCamera}>Start Camera</button>
              <button onClick={stopCamera} className="ghost">
                Stop
              </button>
              <label className="upload-btn">
                Upload Video
                <input type="file" accept="video/*" onChange={onUploadVideo} />
              </label>
            </div>
          </div>
        </section>

        <section className="section">
          <h3>Recent Violation Cases</h3>
          {!cases.length ? (
            <p className="empty-state">
              No cases yet. Start camera or upload a traffic video to begin analysis.
            </p>
          ) : (
            <div className="cases-grid">
              {cases.map((item) => (
                <article key={item.case_id} className="case-card">
                  <div className="case-head">
                    <strong>{item.violation_type}</strong>
                    <span>{item.vehicle_no || "UNKNOWN"}</span>
                  </div>
                  <p>{new Date(item.timestamp).toLocaleString()}</p>
                  <p>Location: {item.location || "N/A"}</p>
                  <p>Confidence: {Number(item.confidence || 0).toFixed(2)}</p>
                  {item.evidenceUrl ? (
                    <a href={item.evidenceUrl} target="_blank" rel="noreferrer">
                      View Evidence
                    </a>
                  ) : (
                    <span>No evidence image</span>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>

        <section id="features" className="section">
          <h3>Our Features</h3>
          <div className="feature-grid">
            {features.map((item) => (
              <article key={item.title} className="feature-card">
                <div className="icon">{item.icon}</div>
                <h4>{item.title}</h4>
                <p>{item.subtitle}</p>
              </article>
            ))}
          </div>
        </section>

        <section id="about" className="section">
          <h3>About Us</h3>
          <div className="team-grid">
            {team.map((member) => (
              <article key={member.name} className="team-card">
                <div className="avatar">{member.name.charAt(0)}</div>
                <h4>{member.name}</h4>
                <p>{member.role}</p>
              </article>
            ))}
          </div>
        </section>
      </main>

      <footer>(c) 2026 Data Divers. All rights reserved.</footer>
    </div>
  );
}
