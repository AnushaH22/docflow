"use client";

import { useCallback, useEffect, useRef, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
const REPO_URL = "https://github.com/AnushaH22/docflow";

type Status = "queued" | "processing" | "done" | "failed";

type Job = {
  id: string;
  filename: string;
  status: Status;
  pages?: number;
  seconds?: number;
  error?: string;
  skipped?: string[];
  chunks_indexed?: number;
  index_status?: "ready" | "no_text" | "failed";
};

type Citation = { page: number; snippet: string; score: number };

type AskResult = {
  question: string;
  answer: string | null;
  page: number | null;
  citations: Citation[];
  message: string | null;
};

const STATUS_STYLES: Record<Status, string> = {
  queued: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  processing: "bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300",
  done: "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300",
  failed: "bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300",
};

/* ---------------- Ask panel ---------------- */

function AskPanel({ job, onClose }: { job: Job; onClose: () => void }) {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AskResult | null>(null);
  const [error, setError] = useState("");

  async function ask(e: React.FormEvent) {
    e.preventDefault();
    if (question.trim().length < 3) return;
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`${API}/jobs/${job.id}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: question.trim() }),
      });
      const body = await res.json();
      if (!res.ok) throw new Error(body.detail ?? "Something went wrong");
      setResult(body);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  const pdfUrl = `${API}/jobs/${job.id}/download?inline=1`;

  return (
    <div className="border-t border-slate-100 bg-slate-50 px-5 py-5 dark:border-slate-800 dark:bg-slate-950/50">
      <div className="mb-3 flex items-center justify-between">
        <p className="text-sm font-medium">Ask a question about this document</p>
        <button
          onClick={onClose}
          className="text-sm text-slate-400 hover:text-slate-700 dark:hover:text-slate-200"
          aria-label="Close"
        >
          ✕
        </button>
      </div>

      <form onSubmit={ask} className="flex gap-2">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. Which framework powers the backend?"
          className="flex-1 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100 dark:border-slate-700 dark:bg-slate-900 dark:focus:ring-indigo-950"
        />
        <button
          type="submit"
          disabled={loading || question.trim().length < 3}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-500 disabled:opacity-50"
        >
          {loading ? "Searching…" : "Ask"}
        </button>
      </form>

      {error && <p className="mt-3 text-sm text-rose-600 dark:text-rose-400">{error}</p>}

      {result && (
        <div className="mt-4 space-y-3">
          {result.answer ? (
            <div className="rounded-xl border border-indigo-200 bg-white p-4 dark:border-indigo-900 dark:bg-slate-900">
              <p className="text-xs font-semibold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
                Answer
              </p>
              <p className="mt-2 leading-relaxed">{result.answer}</p>
              {result.page != null && (
                <a
                  href={`${pdfUrl}#page=${result.page}`}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-3 inline-block rounded-md bg-indigo-50 px-2 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100 dark:bg-indigo-950 dark:text-indigo-300"
                >
                  Page {result.page} ↗
                </a>
              )}
            </div>
          ) : (
            <p className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
              {result.message ?? "No matching text found."} Try using words that appear in the document.
            </p>
          )}

          {result.citations.length > 1 && (
            <div>
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                Other matches
              </p>
              <ul className="space-y-2">
                {result.citations.slice(1).map((c, i) => (
                  <li
                    key={i}
                    className="rounded-lg border border-slate-200 bg-white p-3 text-sm dark:border-slate-800 dark:bg-slate-900"
                  >
                    <p className="text-slate-600 dark:text-slate-300">{c.snippet}</p>
                    <a
                      href={`${pdfUrl}#page=${c.page}`}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-2 inline-block text-xs text-indigo-600 hover:underline dark:text-indigo-400"
                    >
                      Page {c.page} ↗
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/* ---------------- Page ---------------- */

export default function Home() {
  const [dark, setDark] = useState(false);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [openAsk, setOpenAsk] = useState<string | null>(null);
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
      const res = await fetch(`${API}/jobs`);
      if (!res.ok) throw new Error();
      const data: Job[] = await res.json();
      setJobs([...data].reverse());
    } catch {
      setError("Can't reach the backend. Is uvicorn running on port 8000?");
    }
  }, []);

  useEffect(() => {
    void loadJobs();
  }, [loadJobs]);

  useEffect(() => {
    if (!jobs.some((j) => j.status === "queued" || j.status === "processing")) return;
    const t = window.setInterval(() => void loadJobs(), 1500);
    return () => window.clearInterval(t);
  }, [jobs, loadJobs]);

  async function uploadFiles(files: FileList | null) {
    if (!files?.length) return;
    setUploading(true);
    setError("");
    try {
      for (const file of Array.from(files)) {
        const body = new FormData();
        body.append("file", file);
        const res = await fetch(`${API}/upload`, { method: "POST", body });
        if (!res.ok) {
          const r = await res.json().catch(() => ({}));
          throw new Error(r.detail || `Upload failed: ${file.name}`);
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

  const done = jobs.filter((j) => j.status === "done");
  const pages = done.reduce((n, j) => n + (j.pages ?? 0), 0);
  const avg = done.length
    ? `${(done.reduce((n, j) => n + (j.seconds ?? 0), 0) / done.length).toFixed(1)}s`
    : "–";

  return (
    <div className={dark ? "dark" : ""}>
      <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
        <header className="border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
            <div className="flex items-center gap-3">
              <span className="rounded-lg bg-indigo-600 px-3 py-1.5 font-bold text-white">D</span>
              <span className="text-lg font-semibold">DocFlow</span>
            </div>
            <div className="flex items-center gap-4">
              <button
                type="button"
                onClick={toggleTheme}
                aria-label={dark ? "Switch to light theme" : "Switch to dark theme"}
                className="rounded-full border border-slate-200 px-4 py-1.5 text-sm transition hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
              >
                {dark ? "☀ Light" : "☾ Dark"}
              </button>
              <a
                href={REPO_URL}
                target="_blank"
                rel="noreferrer"
                className="text-sm text-slate-500 hover:text-indigo-600 dark:text-slate-300"
              >
                GitHub ↗
              </a>
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-5xl space-y-10 px-6 py-12">
          <section>
            <h1 className="text-4xl font-semibold tracking-tight">Make every document searchable.</h1>
            <p className="mt-3 max-w-xl text-slate-500 dark:text-slate-400">
              Upload scans, images, PDFs or ZIP bundles. Get a searchable PDF, then ask questions and
              jump straight to the page with the answer.
            </p>
          </section>

          <section
            role="button"
            tabIndex={0}
            onClick={() => fileInput.current?.click()}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                fileInput.current?.click();
              }
            }}
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              void uploadFiles(e.dataTransfer.files);
            }}
            className={`cursor-pointer rounded-2xl border-2 border-dashed bg-white px-8 py-14 text-center shadow-sm transition dark:bg-slate-900 ${
              dragging
                ? "border-indigo-500 bg-indigo-50 dark:bg-indigo-950"
                : "border-slate-300 hover:border-indigo-400 dark:border-slate-700"
            }`}
          >
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-indigo-50 text-2xl text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300">
              ↑
            </div>
            <p className="mt-5 font-medium">
              {uploading ? "Uploading…" : dragging ? "Drop files to upload" : "Drop files here or click to browse"}
            </p>
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">PNG · JPG · TIFF · BMP · PDF · ZIP</p>
            <input
              ref={fileInput}
              type="file"
              multiple
              accept=".png,.jpg,.jpeg,.tif,.tiff,.bmp,.pdf,.zip"
              className="hidden"
              onChange={(e) => void uploadFiles(e.target.files)}
            />
          </section>

          {error && (
            <div
              role="alert"
              className="flex justify-between rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950 dark:text-rose-200"
            >
              <span>{error}</span>
              <button onClick={() => setError("")} aria-label="Dismiss">
                ✕
              </button>
            </div>
          )}

          <section className="grid gap-4 sm:grid-cols-3">
            {[
              { label: "Documents", value: jobs.length },
              { label: "Pages processed", value: pages },
              { label: "Average time", value: avg },
            ].map((s) => (
              <div
                key={s.label}
                className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <p className="text-sm text-slate-500 dark:text-slate-400">{s.label}</p>
                <p className="mt-2 text-3xl font-semibold">{s.value}</p>
              </div>
            ))}
          </section>

          <section>
            <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Recent jobs
            </h2>
            <div className="divide-y divide-slate-100 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:divide-slate-800 dark:border-slate-800 dark:bg-slate-900">
              {jobs.length === 0 && (
                <p className="p-12 text-center text-slate-500 dark:text-slate-400">
                  No documents yet. Your uploads will appear here.
                </p>
              )}
              {jobs.map((job) => {
                // Show Ask for every finished job unless indexing explicitly found no text or failed
                const canAsk =
                  job.status === "done" &&
                  job.index_status !== "no_text" &&
                  job.index_status !== "failed";
                return (
                  <div key={job.id}>
                    <div className="flex flex-wrap items-center gap-4 p-5 sm:flex-nowrap">
                      <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-xs font-bold uppercase text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300">
                        {job.filename.split(".").pop()?.slice(0, 4)}
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium">{job.filename}</p>
                        <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                          {job.pages ?? "–"} pages · {job.seconds == null ? "–" : `${job.seconds}s`}
                          {job.index_status === "no_text" && " · no text found to search"}
                          {job.index_status === "failed" && " · search unavailable"}
                        </p>
                        {job.error && <p className="mt-2 text-xs text-rose-600 dark:text-rose-400">{job.error}</p>}
                        {!!job.skipped?.length && (
                          <p className="mt-2 text-xs text-amber-600 dark:text-amber-400">
                            Skipped unsupported files: {job.skipped.join(", ")}
                          </p>
                        )}
                      </div>
                      <span className={`rounded-full px-3 py-1 text-xs font-medium ${STATUS_STYLES[job.status]}`}>
                        {job.status === "done" ? "Ready" : job.status}
                      </span>
                      {canAsk && (
                        <button
                          onClick={() => setOpenAsk(openAsk === job.id ? null : job.id)}
                          className={`rounded-lg border px-4 py-2 text-sm font-medium transition ${
                            openAsk === job.id
                              ? "border-indigo-500 bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300"
                              : "border-slate-200 hover:border-indigo-400 dark:border-slate-700"
                          }`}
                        >
                          Ask
                        </button>
                      )}
                      {job.status === "done" && (
                        <a
                          href={`${API}/jobs/${job.id}/download`}
                          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-600 dark:bg-indigo-600 dark:hover:bg-indigo-500"
                        >
                          Download ↓
                        </a>
                      )}
                    </div>
                    {openAsk === job.id && <AskPanel job={job} onClose={() => setOpenAsk(null)} />}
                  </div>
                );
              })}
            </div>
          </section>

          <footer className="text-center text-xs text-slate-400 dark:text-slate-500">
            Built with FastAPI, Tesseract, scikit-learn and Next.js · Open source under MIT
          </footer>
        </main>
      </div>
    </div>
  );
}
