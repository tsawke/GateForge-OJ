"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { Download, FileArchive, Layers, Play, RefreshCw, Upload } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";

import { LogViewer } from "@/components/LogViewer";
import { ModeToggle } from "@/components/ModeToggle";
import { PipelineTimeline } from "@/components/PipelineTimeline";
import { UartTranscript } from "@/components/UartTranscript";
import { Button } from "@/components/ui/button";
import { artifactUrl, getBootstrap, getProblemBootstrap, getSubmission, submitEditor, uploadZip } from "@/lib/api";
import type { Bootstrap, GateForgeFile, Submission } from "@/lib/types";

const HdlEditor = dynamic(() => import("@/components/HdlEditor").then((mod) => mod.HdlEditor), {
  ssr: false,
  loading: () => <div className="p-4 text-sm text-muted">Loading editor...</div>,
});

function fileLanguage(path: string) {
  if (path.endsWith(".sv") || path.endsWith(".v") || path.endsWith(".vh") || path.endsWith(".svh")) {
    return "verilog";
  }
  if (path.endsWith(".md")) return "markdown";
  return "plaintext";
}

function failedStage(submission: Submission | null) {
  const value = submission?.result?.failed_stage;
  return typeof value === "string" ? value : null;
}

export default function Home() {
  const [bootstrap, setBootstrap] = useState<Bootstrap | null>(null);
  const [files, setFiles] = useState<GateForgeFile[]>([]);
  const [activePath, setActivePath] = useState("uart_echo_top.v");
  const [mode, setMode] = useState<"dry-run" | "real">("dry-run");
  const [submission, setSubmission] = useState<Submission | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedExampleId, setSelectedExampleId] = useState("starter");
  const [logsCollapsed, setLogsCollapsed] = useState(false);
  const uploadRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    getBootstrap()
      .then((data) => {
        setBootstrap(data);
        setFiles(data.starter_files);
        setActivePath(
          data.starter_files.find((file) => file.path.endsWith(".v") || file.path.endsWith(".sv"))?.path ??
            data.starter_files[0]?.path ??
            "uart_echo_top.v"
        );
        setMode(data.default_mode === "real" ? "real" : "dry-run");
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  useEffect(() => {
    if (!submission || submission.verdict) return;
    const handle = window.setInterval(() => {
      getSubmission(submission.id)
        .then(setSubmission)
        .catch((err: Error) => setError(err.message));
    }, 1100);
    return () => window.clearInterval(handle);
  }, [submission]);

  const activeFile = useMemo(
    () => files.find((file) => file.path === activePath) ?? files[0],
    [activePath, files]
  );
  const terminal = submission?.verdict ?? null;

  function loadFiles(nextFiles: GateForgeFile[], nextMode?: "dry-run" | "real") {
    setFiles(nextFiles);
    setActivePath(nextFiles.find((file) => file.path.endsWith(".v") || file.path.endsWith(".sv"))?.path ?? nextFiles[0]?.path ?? "");
    setSubmission(null);
    setError(null);
    if (nextMode) setMode(nextMode);
  }

  async function loadProblem(problemId: string) {
    setPending(true);
    setError(null);
    try {
      const data = await getProblemBootstrap(problemId);
      setBootstrap(data);
      setSelectedExampleId("starter");
      loadFiles(data.starter_files, data.default_mode === "real" ? "real" : "dry-run");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Problem load failed");
    } finally {
      setPending(false);
    }
  }

  async function runEditorSubmission() {
    setPending(true);
    setError(null);
    try {
      const created = await submitEditor(files, mode, bootstrap?.problem.id);
      setSubmission(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submission failed");
    } finally {
      setPending(false);
    }
  }

  async function runUpload(file: File | undefined) {
    if (!file) return;
    setPending(true);
    setError(null);
    try {
      const created = await uploadZip(file, mode, bootstrap?.problem.id);
      setSubmission(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setPending(false);
      if (uploadRef.current) uploadRef.current.value = "";
    }
  }

  function updateActiveContent(value: string | undefined) {
    if (!activeFile) return;
    const next = value ?? "";
    setFiles((current) =>
      current.map((file) => (file.path === activeFile.path ? { ...file, content: next } : file))
    );
  }

  return (
    <main className="flex min-h-screen flex-col">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-border bg-panel/80 px-5 py-3 shadow-rail">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-lg font-semibold">GateForge OJ</h1>
            <span className="rounded-md border border-border px-2 py-1 text-xs text-muted">
              {bootstrap?.board.name ?? "Board profile"}
            </span>
            <span className="rounded-md border border-border px-2 py-1 text-xs text-muted">
              {bootstrap?.board.fpga_part ?? "FPGA part"}
            </span>
          </div>
          <p className="mt-1 truncate text-sm text-muted">
            {bootstrap ? `${bootstrap.course.title} / ${bootstrap.lab.title}` : "Loading course"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link
            href="/admin"
            className="inline-flex h-9 items-center justify-center rounded-md border border-border bg-white/[0.06] px-3 text-sm font-medium text-foreground transition hover:bg-white/10"
          >
            Admin
          </Link>
          <ModeToggle mode={mode} onModeChange={setMode} />
          <input
            ref={uploadRef}
            type="file"
            accept=".zip"
            className="hidden"
            onChange={(event) => void runUpload(event.target.files?.[0])}
          />
          <Button type="button" onClick={() => uploadRef.current?.click()} disabled={pending}>
            <Upload size={16} />
            Upload zip
          </Button>
          <Button type="button" variant="primary" onClick={() => void runEditorSubmission()} disabled={pending || files.length === 0}>
            {pending ? <RefreshCw size={16} className="animate-spin" /> : <Play size={16} />}
            Submit
          </Button>
        </div>
      </header>

      {error ? (
        <div className="border-b border-danger/40 bg-danger/[0.15] px-5 py-2 text-sm text-red-100">{error}</div>
      ) : null}

      <div className="flex min-h-0 flex-1 flex-col">
        <div className="grid min-h-0 flex-1 grid-cols-1 xl:grid-cols-[320px_minmax(420px,1fr)_420px]">
        <aside className="min-h-0 overflow-auto border-b border-border bg-panel xl:border-b-0 xl:border-r">
          <section className="border-b border-border p-4">
            <div className="text-xs uppercase text-muted">Problem</div>
            <h2 className="mt-1 text-base font-semibold">{bootstrap?.problem.title ?? "UART Echo Smoke Test"}</h2>
            <select
              value={bootstrap?.problem.id ?? ""}
              onChange={(event) => void loadProblem(event.target.value)}
              className="mt-3 h-9 w-full rounded-md border border-border bg-black/25 px-2 text-sm outline-none focus:border-accent"
              disabled={pending}
            >
              {bootstrap?.problems.map((problem) => (
                <option key={problem.id} value={problem.id}>
                  {problem.title}
                </option>
              ))}
            </select>
            <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
              <div className="rounded-md border border-border bg-black/20 p-2">
                <div className="text-xs text-muted">Top</div>
                <code>{bootstrap?.problem.top_module ?? "uart_echo_top"}</code>
              </div>
              <div className="rounded-md border border-border bg-black/20 p-2">
                <div className="text-xs text-muted">Boards</div>
                <code>{bootstrap?.board.device_count ?? 1}</code>
              </div>
            </div>
          </section>

          <section className="border-b border-border p-4">
            <div className="mb-2 flex items-center justify-between">
              <div className="text-xs uppercase text-muted">Examples</div>
              <Layers size={15} className="text-muted" />
            </div>
            <div className="space-y-1">
              <button
                type="button"
                onClick={() => {
                  setSelectedExampleId("starter");
                  loadFiles(bootstrap?.starter_files ?? [], "dry-run");
                }}
                className={`w-full rounded-md border px-3 py-2 text-left text-sm transition ${
                  selectedExampleId === "starter"
                    ? "border-accent bg-accent/[0.12] text-foreground"
                    : "border-transparent text-muted hover:border-border hover:bg-white/5"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate">Starter</span>
                  <span className="shrink-0 text-xs text-muted">ACCEPTED</span>
                </div>
              </button>
              {bootstrap?.examples.map((example) => (
                <button
                  key={example.id}
                  type="button"
                  onClick={() => {
                    setSelectedExampleId(example.id);
                    loadFiles(example.files, example.recommended_mode);
                  }}
                  className={`w-full rounded-md border px-3 py-2 text-left text-sm transition ${
                    selectedExampleId === example.id
                      ? "border-accent bg-accent/[0.12] text-foreground"
                      : "border-transparent text-muted hover:border-border hover:bg-white/5"
                  }`}
                  title={example.description}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate">{example.name}</span>
                    <span className="shrink-0 text-xs text-muted">{example.expected_verdict}</span>
                  </div>
                </button>
              ))}
            </div>
          </section>

          <section className="p-4">
            <div className="mb-2 flex items-center justify-between">
              <div className="text-xs uppercase text-muted">Files</div>
              <FileArchive size={15} className="text-muted" />
            </div>
            <div className="space-y-1">
              {files.map((file) => (
                <button
                  key={file.path}
                  type="button"
                  onClick={() => setActivePath(file.path)}
                  className={`w-full truncate rounded-md border px-3 py-2 text-left text-sm transition ${
                    activePath === file.path
                      ? "border-accent bg-accent/[0.12] text-foreground"
                      : "border-transparent text-muted hover:border-border hover:bg-white/5"
                  }`}
                >
                  {file.path}
                </button>
              ))}
            </div>
          </section>
        </aside>

        <section className="min-h-[520px] border-b border-border bg-[#101318] xl:border-b-0 xl:border-r">
          <div className="flex h-11 items-center justify-between border-b border-border bg-panel px-4">
            <div className="truncate font-mono text-sm text-slate-200">{activeFile?.path ?? "No file selected"}</div>
            <div className="text-xs text-muted">{mode === "dry-run" ? "mock hardware" : "real hardware"}</div>
          </div>
          <div className="h-[calc(100%-44px)] min-h-[476px]">
            {activeFile ? (
              <HdlEditor
                height="100%"
                theme="vs-dark"
                path={activeFile.path}
                language={fileLanguage(activeFile.path)}
                value={activeFile.content}
                onChange={updateActiveContent}
                options={{
                  minimap: { enabled: false },
                  fontSize: 13,
                  wordWrap: "on",
                  scrollBeyondLastLine: false,
                  automaticLayout: true
                }}
              />
            ) : (
              <div className="p-4 text-muted">No starter file loaded.</div>
            )}
          </div>
        </section>

        <aside className="min-h-0 overflow-auto bg-panel">
          <section className="border-b border-border p-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <div className="text-xs uppercase text-muted">Submission</div>
                <div className="mt-1 font-mono text-sm">{submission?.id ?? "not submitted"}</div>
              </div>
              <div
                className={`rounded-md border px-2 py-1 text-sm ${
                  terminal === "ACCEPTED"
                    ? "border-success/40 bg-success/[0.15] text-green-100"
                    : terminal
                      ? "border-danger/40 bg-danger/[0.15] text-red-100"
                      : "border-border bg-black/20 text-muted"
                }`}
              >
                {submission?.status ?? "IDLE"}
              </div>
            </div>
          </section>

          <section className="border-b border-border p-4">
            <PipelineTimeline
              stages={bootstrap?.stages ?? []}
              status={submission?.status ?? "QUEUED"}
              failedStage={failedStage(submission)}
            />
          </section>

          <section className="border-b border-border">
            <div className="flex items-center justify-between px-4 py-3">
              <div className="text-sm font-semibold">Artifacts</div>
              <Download size={15} className="text-muted" />
            </div>
            <div className="space-y-1 px-4 pb-4">
              {submission?.artifacts.length ? (
                submission.artifacts.map((artifact) => (
                  artifact.url ? (
                    <a
                      key={artifact.id}
                      href={artifactUrl(artifact.url)}
                      className="flex items-center justify-between rounded-md border border-border bg-black/20 px-3 py-2 text-sm hover:border-accent"
                    >
                      <span>{artifact.label}</span>
                      <span className="text-xs text-muted">{artifact.kind}</span>
                    </a>
                  ) : (
                    <div
                      key={artifact.id}
                      className="flex items-center justify-between rounded-md border border-border bg-black/20 px-3 py-2 text-sm text-muted"
                    >
                      <span>{artifact.label}</span>
                      <span className="text-xs">locked</span>
                    </div>
                  )
                ))
              ) : (
                <div className="text-sm text-muted">Artifacts appear after the worker starts.</div>
              )}
            </div>
          </section>

          <section className="border-b border-border">
            <div className="px-4 py-3 text-sm font-semibold">UART Transcript</div>
            <UartTranscript rows={submission?.uart_transcript ?? []} />
          </section>

        </aside>
        </div>
        <LogViewer
          logs={submission?.logs ?? []}
          collapsed={logsCollapsed}
          onCollapsedChange={setLogsCollapsed}
        />
      </div>
    </main>
  );
}
