import { useState, useRef } from "react";
import RecordRTC from "recordrtc";

function App() {
  const [username, setUsername] = useState("");
  const [phrase, setPhrase] = useState("");
  const [message, setMessage] = useState("");
  const [audioURL, setAudioURL] = useState<string | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const recorderRef = useRef<RecordRTC | null>(null);

  // 🎙️ Start recording
  const startRecording = async () => {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const recorder = new RecordRTC(stream, {
      type: "audio",
      mimeType: "audio/webm;codecs=opus",
    });
    recorder.startRecording();
    recorderRef.current = recorder;
    setIsRecording(true);
    setMessage("🎙️ Recording...");
  };

  // ⏹️ Stop recording
  const stopRecording = async () => {
    const recorder = recorderRef.current;
    if (!recorder) return;
    await recorder.stopRecording(() => {
      const blob = recorder.getBlob();
      const blobURL = URL.createObjectURL(blob);
      setAudioURL(blobURL);
      setIsRecording(false);
      setMessage("✅ Recording complete!");
    });
  };

  // 🚀 Send to backend for register or verify
  const sendToBackend = async (endpoint: string) => {
    if (!username || !audioURL)
      return alert("Please enter username and record audio first!");

    const blob = await fetch(audioURL).then((r) => r.blob());
    const formData = new FormData();
    formData.append("username", username);
    formData.append("file", blob, "voice.webm");

    try {
      const res = await fetch(`http://127.0.0.1:8000/${endpoint}`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      setMessage(data.message);
    } catch (err) {
      setMessage("⚠️ Connection to backend failed");
      console.error(err);
    }
  };

  const getPhrase = async () => {
    const res = await fetch("http://127.0.0.1:8000/get_phrase");
    const data = await res.json();
    setPhrase(data.phrase);
  };

  // 🧹 Reset user voice data
  const resetUser = async () => {
    if (!username) return alert("Enter username first!");
    if (!window.confirm(`Delete all voice data for '${username}'?`)) return;

    try {
      const res = await fetch(`http://127.0.0.1:8000/reset_user/${username}`, {
        method: "DELETE",
      });

      const data = await res.json();
      alert(data.message);
    } catch (err) {
      console.error("Reset failed:", err);
      alert("⚠️ Could not connect to backend.");
    }
  };


  return (
    <div style={{ textAlign: "center", padding: "40px", fontFamily: "Arial" }}>
      <h1>🎤 Multi-User Voice Auth System</h1>

      <input
        type="text"
        placeholder="Enter username"
        value={username}
        onChange={(e) => setUsername(e.target.value)}
        style={{ padding: "10px", width: "250px", marginBottom: "20px" }}
      />

      <div>
        <button onClick={getPhrase}>Get 3-Word Phrase</button>
        <p>{phrase ? `Say this: "${phrase}"` : "Click to get phrase"}</p>
      </div>

      <div style={{ margin: "15px" }}>
        <button onClick={startRecording} disabled={isRecording}>
          Start Recording
        </button>
        <button onClick={stopRecording} disabled={!isRecording}>
          Stop Recording
        </button>

      </div>

      {audioURL && <audio src={audioURL} controls />}

      <div style={{ marginTop: "20px" }}>
        <button onClick={() => sendToBackend("register")}>Register</button>
        <button onClick={() => sendToBackend("verify")}>Verify</button>
        <button onClick={resetUser}>Reset User</button>

      </div>

      <p style={{ marginTop: "20px", fontSize: "18px" }}>{message}</p>
    </div>
  );
}

export default App;
