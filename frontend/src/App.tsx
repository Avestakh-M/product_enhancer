import { useCallback, useEffect, useRef, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:7860";
const POLL_INTERVAL_MS = 2000;
const POLL_TIMEOUT_MS = 5 * 60 * 1000;

type TaskStatus = {
  task_id?: string;
  status: string;
  error?: string | null;
};

async function readError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body?.detail === "string") return body.detail;
  } catch {
    /* پاسخ JSON نبود */
  }
  return `خطای سرور (${res.status})`;
}

export default function App() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<TaskStatus | null>(null);
  const [taskId, setTaskId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const pollRef = useRef<number | null>(null);

  const stopPolling = useCallback(() => {
    if (pollRef.current !== null) {
      window.clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }, []);

  // با بسته شدن کامپوننت، polling هم متوقف می‌شود
  useEffect(() => stopPolling, [stopPolling]);

  const handleUpload = async () => {
    if (!file) return;
    stopPolling();
    setLoading(true);
    setStatus(null);
    setTaskId(null);

    try {
      const formData = new FormData();
      formData.append("file", file);

      // ۱. ارسال عکس به بک‌اند
      const res = await fetch(`${API_URL}/api/upload`, { method: "POST", body: formData });
      if (!res.ok) throw new Error(await readError(res));
      const data = await res.json();
      setTaskId(data.task_id);

      // ۲. بررسی مداوم وضعیت پردازش، با سقف زمانی
      const startedAt = Date.now();
      const fail = (message: string) => {
        stopPolling();
        setStatus({ status: "failed", error: message });
        setLoading(false);
      };

      pollRef.current = window.setInterval(async () => {
        if (Date.now() - startedAt > POLL_TIMEOUT_MS) {
          fail("پردازش بیش از حد طول کشید. دوباره تلاش کنید.");
          return;
        }
        try {
          const statusRes = await fetch(`${API_URL}/api/status/${data.task_id}`);
          if (!statusRes.ok) throw new Error(await readError(statusRes));
          const statusData: TaskStatus = await statusRes.json();
          setStatus(statusData);
          if (statusData.status === "success" || statusData.status === "failed") {
            stopPolling();
            setLoading(false);
          }
        } catch (err) {
          fail(err instanceof Error ? err.message : "خطا در ارتباط با سرور");
        }
      }, POLL_INTERVAL_MS);
    } catch (error) {
      console.error(error);
      setStatus({ status: "failed", error: error instanceof Error ? error.message : "خطا در ارتباط با سرور" });
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: "800px", margin: "40px auto", fontFamily: "Tahoma, sans-serif", textAlign: "center", direction: "rtl", padding: "20px" }}>
      <h1 style={{ color: "#333", marginBottom: "10px" }}>Product Enhancer: استودیوی خودکار عکس محصول</h1>
      <p style={{ color: "#666", marginBottom: "30px" }}>تصویر محصول خود را آپلود کنید تا پس‌زمینه آن حذف و نور و رنگ آن اصلاح شود.</p>
      
      <div style={{ margin: "20px 0", padding: "30px", border: "2px dashed #007bff", borderRadius: "12px", backgroundColor: "#f8f9fa" }}>
        <input 
          type="file" 
          accept="image/*" 
          onChange={(e) => setFile(e.target.files ? e.target.files[0] : null)} 
          style={{ marginBottom: "20px", fontSize: "16px" }}
        />
        <br />
        <button 
          onClick={handleUpload} 
          disabled={!file || loading}
          style={{ 
            padding: "12px 40px", 
            cursor: file && !loading ? "pointer" : "not-allowed", 
            backgroundColor: file && !loading ? "#007bff" : "#ccc", 
            color: "white", 
            border: "none", 
            borderRadius: "8px", 
            fontSize: "16px",
            fontWeight: "bold",
            transition: "0.3s"
          }}
        >
          {loading ? "در حال پردازش..." : "آپلود و پردازش"}
        </button>
      </div>

      {status && (
        <div style={{ marginTop: "20px", padding: "20px", background: "#e9ecef", borderRadius: "12px" }}>
          <p style={{ fontSize: "18px", fontWeight: "bold" }}>
            وضعیت: <span style={{ color: status.status === "success" ? "green" : status.status === "failed" ? "red" : "orange" }}>
              {status.status === "pending" ? "در صف پردازش..." : status.status === "success" ? "پردازش با موفقیت انجام شد ✅" : status.status === "failed" ? "خطا در پردازش ❌" : status.status}
            </span>
          </p>
          
          {status.status === "failed" && status.error && (
            <p style={{ color: "#b00020", margin: "8px 0 0" }}>{status.error}</p>
          )}

          {status.status === "success" && taskId && (
            <div style={{ marginTop: "20px", display: "flex", flexDirection: "column", alignItems: "center" }}>
              <a 
                href={`${API_URL}/api/result/${taskId}`} 
                download 
                style={{ padding: "12px 30px", background: "#28a745", color: "white", textDecoration: "none", borderRadius: "8px", fontSize: "16px", fontWeight: "bold", marginBottom: "30px" }}
              >
                ⬇️ دانلود تصویر استانداردشده
              </a>
              
              <div style={{ display: "flex", gap: "30px", justifyContent: "center", flexWrap: "wrap" }}>
                <div style={{ textAlign: "center" }}>
                  <h4 style={{ marginBottom: "10px" }}>عکس اصلی</h4>
                  <img src={`${API_URL}/api/original/${taskId}`} alt="Original" style={{ width: "300px", borderRadius: "8px", border: "1px solid #ccc", boxShadow: "0 4px 8px rgba(0,0,0,0.1)" }} />
                </div>
                <div style={{ textAlign: "center" }}>
                  <h4 style={{ marginBottom: "10px" }}>عکس استانداردشده</h4>
                  <img src={`${API_URL}/api/result/${taskId}`} alt="Result" style={{ width: "300px", borderRadius: "8px", border: "2px solid #28a745", boxShadow: "0 4px 8px rgba(0,0,0,0.2)" }} />
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}