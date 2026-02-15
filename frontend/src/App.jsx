import { useEffect, useMemo, useRef, useState } from "react";

const features = [
  { title: "Vehicle Detection", subtitle: "YOLO-based vehicle tracking", icon: "🚗" },
  { title: "Plate Reading", subtitle: "ANPR via OCR pipeline", icon: "🔎" },
  { title: "Red-Light Rule", subtitle: "Stop-line crossing logic", icon: "🚦" },
  { title: "Over-Speed Rule", subtitle: "Line-timing speed estimate", icon: "⚡" },
  { title: "Evidence Capture", subtitle: "Screenshot-backed cases", icon: "📸" },
];

const team = [
  { name: "Krishna", role: "System Architect" },
  { name: "Aditya Varshney", role: "Integration Engineer" },
  { name: "Alok Bhadauria", role: "ML Engineer" },
];

export default function App() {
  const [darkMode, setDarkMode] = useState(true);
  const [cameraState, setCameraState] = useState("idle");
  const [error, setError] = useState("");
  const [videoLabel, setVideoLabel] = useState("Waiting for feed...");
  const [uploadedUrl, setUploadedUrl] = useState("");
  const mediaStreamRef = useRef(null);
  const videoRef = useRef(null);

  useEffect(() => {
    document.body.dataset.theme = darkMode ? "dark" : "light";
  }, [darkMode]);

  useEffect(() => {
    return () => {
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      }
      if (uploadedUrl) {
        URL.revokeObjectURL(uploadedUrl);
      }
    };
  }, [uploadedUrl]);

  const badgeClass = useMemo(() => `status-badge ${cameraState}`, [cameraState]);

  const startCamera = async () => {
    setError("");
    try {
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
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraState("live");
      setVideoLabel("Live camera feed active");
    } catch (err) {
      setCameraState("error");
      setError("Camera access failed. Allow permissions and retry.");
      setVideoLabel("Feed unavailable");
    }
  };

  const stopCamera = () => {
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
      videoRef.current.pause();
    }
    setCameraState("idle");
    setVideoLabel("Feed stopped");
  };

  const onUploadVideo = (event) => {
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
      videoRef.current.play().catch(() => {});
    }
    setCameraState("upload");
    setVideoLabel(`Playing file: ${file.name}`);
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
          </div>

          <div className="feed-panel">
            <div className="feed-head">
              <strong>Live Feed Console</strong>
              <span className={badgeClass}>{cameraState}</span>
            </div>

            <video ref={videoRef} className="video-feed" autoPlay muted controls />
            <p className="video-label">{videoLabel}</p>
            {error ? <p className="error-text">{error}</p> : null}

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

      <footer>© 2026 Data Divers. All rights reserved.</footer>
    </div>
  );
}
