"use client";

import { useCallback, useEffect, useRef, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
type Job = { id: string; filename: string; status: "queued" | "processing" | "done" | "failed"; pages?: number; seconds?: number; error?: string; skipped?: string[] };
const styles = {
  queued: "bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-200",
  processing: "bg-indigo-100 text-indigo-700 dark:bg-indigo-900 dark:text-indigo-200",
  done: "bg-emerald-100 text-emerald-700 dark:bg-emerald-900 dark:text-emerald-200",
  failed: "bg-rose-100 text-rose-700 dark:bg-rose-900 dark:text-rose-200",
};

export default function Home() {
  const [dark, setDark] = useState(false);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const saved = localStorage.getItem("docflow-theme");
    setDark(saved === "dark" || (!saved && window.matchMedia("(prefers-color-scheme: dark)").matches));
  }, []);

  function toggleTheme() {
    const next = !dark;
    setDark(next);
    localStorage.setItem("docflow-theme", next ? "dark" : "light");
  }

  const loadJobs = useCallback(async () => {
    try {
      const response = await fetch(`${API}/jobs`);
      if (!response.ok) throw new Error("Unable to load jobs");
      const data: Job[] = await response.json();
      setJobs([...data].reverse());
    } catch {
      setError("Cannot reach DocFlow's backend. Check that uvicorn is running on port 8000.");
    }
  }, []);

  useEffect(() => { void loadJobs(); }, [loadJobs]);
  useEffect(() => {
    if (!jobs.some((j) => j.status === "queued" || j.status === "processing")) return;
    const timer = window.setInterval(() => void loadJobs(), 1500);
    return () => window.clearInterval(timer);
  }, [jobs, loadJobs]);

  async function uploadFiles(files: FileList | null) {
    if (!files?.length) return;
    setUploading(true);
    setError("");
    try {
      for (const file of Array.from(files)) {
        const body = new FormData();
        body.append("file", file);
        const response = await fetch(`${API}/upload`, { method: "POST", body });
        if (!response.ok) {
          const result = await response.json().catch(() => ({}));
          throw new Error(result.detail || `Upload failed: ${file.name}`);
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
      if (fileInput.current) fileInput.current.value = "";
      void loadJobs();
    }
  }

  const completed = jobs.filter((j) => j.status === "done");
  const pages = completed.reduce((total, job) => total + (job.pages ?? 0), 0);
  const average = completed.length ? `${(completed.reduce((total, job) => total + (job.seconds ?? 0), 0) / completed.length).toFixed(1)}s` : "—";

  return (
    <div className={dark ? "dark" : ""}>
      <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
        <header className="border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
            <div className="flex items-center gap-3"><span className="rounded-lg bg-indigo-600 px-3 py-2 font-bold text-white">D</span><span className="text-lg font-semibold">DocFlow</span></div>
            <div className="flex items-center gap-4">
              <button type="button" onClick={toggleTheme} aria-label={dark ? "Switch to light theme" : "Switch to dark theme"} aria-pressed={dark} className="rounded-full border border-slate-200 px-4 py-2 text-sm transition hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800">{dark ? "☀ Light" : "☾ Dark"}</button>
              <a className="text-sm text-slate-500 hover:text-indigo-600 dark:text-slate-300" href="https://github.com/AnushaH22/docflow" target="_blank" rel="noreferrer">GitHub ↗</a>
            </div>
          </div>
        </header>
        <main className="mx-auto max-w-5xl space-y-10 px-6 py-12">
          <section><h1 className="text-4xl font-semibold tracking-tight">Make every document searchable.</h1><p className="mt-3 max-w-xl text-slate-500 dark:text-slate-400">Upload scans, images, PDFs or ZIP bundles. Download a searchable PDF when processing is complete.</p></section>
          <section role="button" tabIndex={0} onClick={() => fileInput.current?.click()} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.current?.click(); } }} onDragOver={(e) => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(e) => { e.preventDefault(); setDragging(false); void uploadFiles(e.dataTransfer.files); }} className={`cursor-pointer rounded-2xl border-2 border-dashed bg-white px-8 py-16 text-center shadow-sm transition dark:bg-slate-900 ${dragging ? "border-indigo-500 bg-indigo-50 dark:bg-indigo-950" : "border-slate-300 hover:border-indigo-400 dark:border-slate-700"}`}>
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-indigo-50 text-2xl text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300">↑</div>
            <p className="mt-5 font-medium">{uploading ? "Uploading…" : dragging ? "Drop files to upload" : "Drop files here or click to browse"}</p>
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">PNG · JPG · TIFF · BMP · PDF · ZIP</p>
            <input ref={fileInput} type="file" multiple accept=".png,.jpg,.jpeg,.tif,.tiff,.bmp,.pdf,.zip" className="hidden" onChange={(e) => void uploadFiles(e.target.files)} />
          </section>
          {error && <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950 dark:text-rose-200">{error}</div>}
          <section className="grid gap-4 sm:grid-cols-3">{[{ label: "Documents", value: jobs.length }, { label: "Pages processed", value: pages }, { label: "Average time", value: average }].map((stat) => <div key={stat.label} className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900"><p className="text-sm text-slate-500 dark:text-slate-400">{stat.label}</p><p className="mt-2 text-3xl font-semibold">{stat.value}</p></div>)}</section>
          <section><h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">Recent jobs</h2>
            <div className="divide-y divide-slate-100 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:divide-slate-800 dark:border-slate-800 dark:bg-slate-900">
              {jobs.length === 0 && <p className="p-12 text-center text-slate-500 dark:text-slate-400">No documents yet. Your uploads will appear here.</p>}
              {jobs.map((job) => <div key={job.id} className="flex flex-wrap items-center gap-4 p-5 sm:flex-nowrap">
                <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-xs font-bold uppercase text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300">{job.filename.split(".").pop()?.slice(0, 4)}</div>
                <div className="min-w-0 flex-1"><p className="truncate font-medium">{job.filename}</p><p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{job.pages ?? "—"} pages · {job.seconds == null ? "—" : `${job.seconds}s`}</p>{job.error && <p className="mt-2 text-xs text-rose-600 dark:text-rose-400">{job.error}</p>}{!!job.skipped?.length && <p className="mt-2 text-xs text-amber-600 dark:text-amber-400">Skipped unsupported files: {job.skipped.join(", ")}</p>}</div>
                <span className={`rounded-full px-3 py-1 text-xs font-medium ${styles[job.status]}`}>{job.status === "done" ? "Ready" : job.status}</span>
                {job.status === "done" && <a className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-600 dark:bg-indigo-600 dark:hover:bg-indigo-500" href={`${API}/jobs/${job.id}/download`}>Download ↓</a>}
              </div>)}
            </div>
          </section>
          <footer className="text-center text-xs text-slate-400 dark:text-slate-500">Built with FastAPI, Tesseract and Next.js</footer>
        </main>
      </div>
    </div>
  );
}
