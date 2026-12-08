"use client";

import { useCallback, useEffect, useRef, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

type Job = {
  id: string;
  filename: string;
  status: "queued" | "processing" | "done" | "failed";
  pages?: number;
  seconds?: number;
  output_name?: string;
  error?: string;
  skipped?: string[];
};

const STATUS_STYLES: Record<Job["status"], string> = {
  queued: "bg-gray-100 text-gray-700",
  processing: "bg-blue-100 text-blue-700",
  done: "bg-green-100 text-green-700",
  failed: "bg-red-100 text-red-700",
};

export default function Home() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  const loadJobs = useCallback(async () => {
    try {
      const res = await fetch(`${API}/jobs`);
      const data: Job[] = await res.json();
      setJobs(data.reverse());
      setError("");
    } catch {
      setError("Can't reach the backend. Is uvicorn running?");
    }
  }, []);

  // Initial load
  useEffect(() => {
    loadJobs();
  }, [loadJobs]);

  // Poll only while something is still running
  useEffect(() => {
    const active = jobs.some(
      (j) => j.status === "queued" || j.status === "processing"
    );
    if (!active) return;
    const t = setInterval(loadJobs, 1500);
    return () => clearInterval(t);
  }, [jobs, loadJobs]);

  async function uploadFiles(files: FileList | null) {
    if (!files) return;
    for (const file of Array.from(files)) {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API}/upload`, { method: "POST", body: form });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        setError(body.detail ?? `Upload failed for ${file.name}`);
      }
    }
    loadJobs();
  }

  return (
    <main className="mx-auto max-w-4xl p-8">
      <h1 className="text-3xl font-bold">DocFlow</h1>
      <p className="mt-1 text-gray-500">
        Turn images and scanned PDFs into searchable PDFs.
      </p>

      <div
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          uploadFiles(e.dataTransfer.files);
        }}
        className={`mt-6 cursor-pointer rounded-xl border-2 border-dashed p-12 text-center transition ${
          dragging
            ? "border-blue-500 bg-blue-50"
            : "border-gray-300 hover:border-gray-400"
        }`}
      >
        <p className="font-medium">Drop files here or click to browse</p>
        <p className="mt-1 text-sm text-gray-500">PNG, JPG, TIFF, BMP, PDF, ZIP</p>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".png,.jpg,.jpeg,.tif,.tiff,.bmp,.pdf,.zip"
          className="hidden"
          onChange={(e) => uploadFiles(e.target.files)}
        />
      </div>

      {error && (
        <p className="mt-4 rounded bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}

      <table className="mt-8 w-full text-left text-sm">
        <thead className="border-b text-gray-500">
          <tr>
            <th className="py-2">File</th>
            <th>Status</th>
            <th>Pages</th>
            <th>Time</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {jobs.length === 0 && (
            <tr>
              <td colSpan={5} className="py-6 text-center text-gray-400">
                No jobs yet
              </td>
            </tr>
          )}
          {jobs.map((j) => (
            <tr key={j.id} className="border-b">
              <td className="py-3">
                {j.filename}
                {j.status === "failed" && j.error && (
                  <p className="mt-1 text-xs text-red-600">{j.error}</p>
                )}
                {j.skipped && j.skipped.length > 0 && (
                  <p className="mt-1 text-xs text-amber-600">
                    Skipped {j.skipped.length} unsupported file(s): {j.skipped.slice(0, 3).join(", ")}
                    {j.skipped.length > 3 ? "…" : ""}
                  </p>
                )}
              </td>
              <td>
                <span
                  className={`rounded-full px-2 py-1 text-xs font-medium ${STATUS_STYLES[j.status]}`}
                  title={j.error}
                >
                  {j.status}
                </span>
              </td>
              <td>{j.pages ?? "-"}</td>
              <td>{j.seconds != null ? `${j.seconds}s` : "-"}</td>
              <td className="text-right">
                {j.status === "done" && (
                  <a
                    href={`${API}/jobs/${j.id}/download`}
                    className="rounded bg-black px-3 py-1 text-white hover:bg-gray-800"
                  >
                    Download
                  </a>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
