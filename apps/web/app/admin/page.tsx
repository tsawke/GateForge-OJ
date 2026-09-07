"use client";

import Link from "next/link";
import { FileCode2, RefreshCw, Save, Shield, TerminalSquare } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { LogViewer } from "@/components/LogViewer";
import { Button } from "@/components/ui/button";
import {
  getAdminSubmission,
  getAdminSubmissions,
  getProblems,
  getProblemTests,
  saveProblemTests,
} from "@/lib/api";
import type {
  AdminSubmissionDetail,
  AdminSubmissionSummary,
  ProblemSummary,
  ProblemTests,
  UartTestcase,
} from "@/lib/types";

const blankTest: UartTestcase = {
  name: "new case",
  send: "ping",
  expect: "ping",
  timeout_ms: 1000,
  retries: 1,
};

function verdictClass(verdict: string | null) {
  if (verdict === "ACCEPTED") return "border-success/40 bg-success/[0.15] text-green-100";
  if (verdict) return "border-danger/40 bg-danger/[0.15] text-red-100";
  return "border-border bg-black/20 text-muted";
}

export default function AdminPage() {
  const [problems, setProblems] = useState<ProblemSummary[]>([]);
  const [selectedProblemId, setSelectedProblemId] = useState("");
  const [tests, setTests] = useState<ProblemTests | null>(null);
  const [submissions, setSubmissions] = useState<AdminSubmissionSummary[]>([]);
  const [selectedSubmissionId, setSelectedSubmissionId] = useState("");
  const [detail, setDetail] = useState<AdminSubmissionDetail | null>(null);
  const [sourcePath, setSourcePath] = useState("");
  const [logsCollapsed, setLogsCollapsed] = useState(true);
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    void refreshAll();
  }, []);

  useEffect(() => {
    if (selectedSubmissionId) void loadSubmission(selectedSubmissionId);
  }, [selectedSubmissionId]);

  useEffect(() => {
    if (selectedProblemId) void loadTests(selectedProblemId);
  }, [selectedProblemId]);

  const selectedSource = useMemo(
    () => detail?.source_files.find((file) => file.path === sourcePath) ?? detail?.source_files[0],
    [detail, sourcePath]
  );

  async function refreshAll() {
    setPending(true);
    setMessage(null);
    try {
      const [problemData, submissionData] = await Promise.all([getProblems(), getAdminSubmissions()]);
      setProblems(problemData.problems);
      setSubmissions(submissionData.submissions);
      const nextProblem = selectedProblemId || problemData.problems[0]?.id || "";
      setSelectedProblemId(nextProblem);
      const nextSubmission = selectedSubmissionId || submissionData.submissions[0]?.id || "";
      setSelectedSubmissionId(nextSubmission);
      if (nextProblem) await loadTests(nextProblem);
      if (nextSubmission) await loadSubmission(nextSubmission);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Refresh failed");
    } finally {
      setPending(false);
    }
  }

  async function loadSubmission(id: string) {
    try {
      const loaded = await getAdminSubmission(id);
      setDetail(loaded);
      setSourcePath(loaded.source_files[0]?.path ?? "");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Submission load failed");
    }
  }

  async function loadTests(problemId: string) {
    try {
      setTests(await getProblemTests(problemId));
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Tests load failed");
    }
  }

  async function saveTests() {
    if (!tests) return;
    setPending(true);
    setMessage(null);
    try {
      const saved = await saveProblemTests(tests.problem_id, {
        public_tests: tests.public_tests,
        hidden_tests: tests.hidden_tests,
      });
      setTests(saved);
      setMessage("Saved batch tests");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Save failed");
    } finally {
      setPending(false);
    }
  }

  function updateTest(group: "public_tests" | "hidden_tests", index: number, patch: Partial<UartTestcase>) {
    setTests((current) => {
      if (!current) return current;
      return {
        ...current,
        [group]: current[group].map((test, itemIndex) => (itemIndex === index ? { ...test, ...patch } : test)),
      };
    });
  }

  function addTest(group: "public_tests" | "hidden_tests") {
    setTests((current) => (current ? { ...current, [group]: [...current[group], { ...blankTest }] } : current));
  }

  function removeTest(group: "public_tests" | "hidden_tests", index: number) {
    setTests((current) =>
      current ? { ...current, [group]: current[group].filter((_, itemIndex) => itemIndex !== index) } : current
    );
  }

  return (
    <main className="flex min-h-screen flex-col bg-background text-foreground">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-border bg-panel/80 px-5 py-3">
        <div className="flex items-center gap-3">
          <Shield size={20} className="text-accent" />
          <div>
            <h1 className="text-lg font-semibold">GateForge Admin</h1>
            <p className="text-sm text-muted">Submissions, source archives, verdicts, and batch tests</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button type="button" onClick={() => void refreshAll()} disabled={pending}>
            <RefreshCw size={16} className={pending ? "animate-spin" : ""} />
            Refresh
          </Button>
          <Link
            href="/"
            className="inline-flex h-9 items-center justify-center rounded-md border border-border bg-white/[0.06] px-3 text-sm font-medium hover:bg-white/10"
          >
            User
          </Link>
        </div>
      </header>

      {message ? <div className="border-b border-border px-5 py-2 text-sm text-muted">{message}</div> : null}

      <div className="grid min-h-0 flex-1 grid-cols-1 xl:grid-cols-[360px_minmax(480px,1fr)_430px]">
        <aside className="min-h-0 overflow-auto border-r border-border bg-panel">
          <div className="flex items-center justify-between border-b border-border px-4 py-3">
            <div className="text-sm font-semibold">All Submissions</div>
            <span className="text-xs text-muted">{submissions.length}</span>
          </div>
          <div className="divide-y divide-border">
            {submissions.map((submission) => (
              <button
                key={submission.id}
                type="button"
                onClick={() => setSelectedSubmissionId(submission.id)}
                className={`w-full px-4 py-3 text-left text-sm transition hover:bg-white/5 ${
                  selectedSubmissionId === submission.id ? "bg-accent/[0.10]" : ""
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <code className="truncate">{submission.id}</code>
                  <span className={`shrink-0 rounded-md border px-2 py-0.5 text-xs ${verdictClass(submission.verdict)}`}>
                    {submission.verdict ?? submission.status}
                  </span>
                </div>
                <div className="mt-1 flex items-center justify-between gap-2 text-xs text-muted">
                  <span>{submission.problem_id}</span>
                  <span>{submission.mode}</span>
                </div>
              </button>
            ))}
          </div>
        </aside>

        <section className="flex min-h-0 flex-col">
          <div className="grid grid-cols-2 gap-px border-b border-border bg-border text-sm md:grid-cols-4">
            <div className="bg-panel p-3">
              <div className="text-xs text-muted">Status</div>
              <div>{detail?.status ?? "-"}</div>
            </div>
            <div className="bg-panel p-3">
              <div className="text-xs text-muted">Verdict</div>
              <div>{detail?.verdict ?? "-"}</div>
            </div>
            <div className="bg-panel p-3">
              <div className="text-xs text-muted">Problem</div>
              <div>{detail?.problem_id ?? "-"}</div>
            </div>
            <div className="bg-panel p-3">
              <div className="text-xs text-muted">Mode</div>
              <div>{detail?.mode ?? "-"}</div>
            </div>
          </div>

          <div className="grid min-h-0 flex-1 grid-rows-[minmax(180px,1fr)_220px]">
            <section className="min-h-0 overflow-auto">
              <div className="flex items-center justify-between border-b border-border px-4 py-3">
                <div className="flex items-center gap-2 text-sm font-semibold">
                  <FileCode2 size={16} className="text-accent" />
                  Source
                </div>
                <select
                  value={selectedSource?.path ?? ""}
                  onChange={(event) => setSourcePath(event.target.value)}
                  className="h-8 max-w-72 rounded-md border border-border bg-black/25 px-2 text-sm outline-none"
                >
                  {detail?.source_files.map((file) => (
                    <option key={file.path} value={file.path}>
                      {file.path}
                    </option>
                  ))}
                </select>
              </div>
              <pre className="scrollbar-thin min-h-full overflow-auto bg-[#101318] p-4 font-mono text-xs text-slate-100">
                {selectedSource?.content ?? "No source loaded."}
              </pre>
            </section>

            <section className="min-h-0 overflow-auto border-t border-border">
              <div className="flex items-center gap-2 border-b border-border px-4 py-3 text-sm font-semibold">
                <TerminalSquare size={16} className="text-accent" />
                UART Transcript
              </div>
              <div className="divide-y divide-border bg-black/20 font-mono text-xs">
                {detail?.uart_transcript.length ? (
                  detail.uart_transcript.map((row, index) => (
                    <div key={`${row.case}-${index}`} className="grid grid-cols-[120px_80px_1fr] gap-3 px-4 py-2">
                      <span className="truncate text-muted">{row.case}</span>
                      <span className={row.direction === "host" ? "text-warning" : "text-success"}>{row.direction}</span>
                      <span>{row.data}</span>
                    </div>
                  ))
                ) : (
                  <div className="px-4 py-3 text-muted">No UART transcript.</div>
                )}
              </div>
            </section>
          </div>
          <LogViewer logs={detail?.logs ?? []} collapsed={logsCollapsed} onCollapsedChange={setLogsCollapsed} />
        </section>

        <aside className="min-h-0 overflow-auto border-l border-border bg-panel">
          <div className="flex items-center justify-between border-b border-border px-4 py-3">
            <div className="text-sm font-semibold">Batch Tests</div>
            <Button type="button" onClick={() => void saveTests()} disabled={pending || !tests}>
              <Save size={16} />
              Save
            </Button>
          </div>
          <div className="border-b border-border p-4">
            <select
              value={selectedProblemId}
              onChange={(event) => setSelectedProblemId(event.target.value)}
              className="h-9 w-full rounded-md border border-border bg-black/25 px-2 text-sm outline-none"
            >
              {problems.map((problem) => (
                <option key={problem.id} value={problem.id}>
                  {problem.title}
                </option>
              ))}
            </select>
          </div>
          {tests ? (
            <div className="space-y-5 p-4">
              <TestEditor
                title="Public"
                tests={tests.public_tests}
                onAdd={() => addTest("public_tests")}
                onRemove={(index) => removeTest("public_tests", index)}
                onChange={(index, patch) => updateTest("public_tests", index, patch)}
              />
              <TestEditor
                title="Hidden"
                tests={tests.hidden_tests}
                onAdd={() => addTest("hidden_tests")}
                onRemove={(index) => removeTest("hidden_tests", index)}
                onChange={(index, patch) => updateTest("hidden_tests", index, patch)}
              />
            </div>
          ) : (
            <div className="p-4 text-sm text-muted">No problem selected.</div>
          )}
        </aside>
      </div>
    </main>
  );
}

function TestEditor({
  title,
  tests,
  onAdd,
  onRemove,
  onChange,
}: {
  title: string;
  tests: UartTestcase[];
  onAdd: () => void;
  onRemove: (index: number) => void;
  onChange: (index: number, patch: Partial<UartTestcase>) => void;
}) {
  return (
    <section>
      <div className="mb-2 flex items-center justify-between">
        <div className="text-xs uppercase text-muted">{title}</div>
        <Button type="button" variant="ghost" className="h-7 px-2" onClick={onAdd}>
          Add
        </Button>
      </div>
      <div className="space-y-2">
        {tests.map((test, index) => (
          <div key={`${title}-${index}`} className="rounded-md border border-border bg-black/20 p-2">
            <div className="mb-2 flex items-center justify-between gap-2">
              <input
                value={test.name}
                onChange={(event) => onChange(index, { name: event.target.value })}
                className="h-8 min-w-0 flex-1 rounded-md border border-border bg-black/25 px-2 text-sm outline-none"
              />
              <Button type="button" variant="ghost" className="h-8 px-2" onClick={() => onRemove(index)}>
                Remove
              </Button>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <input
                value={test.send}
                onChange={(event) => onChange(index, { send: event.target.value })}
                className="h-8 rounded-md border border-border bg-black/25 px-2 font-mono text-sm outline-none"
                placeholder="send"
              />
              <input
                value={test.expect}
                onChange={(event) => onChange(index, { expect: event.target.value })}
                className="h-8 rounded-md border border-border bg-black/25 px-2 font-mono text-sm outline-none"
                placeholder="expect"
              />
              <input
                type="number"
                value={test.timeout_ms}
                onChange={(event) => onChange(index, { timeout_ms: Number(event.target.value) })}
                className="h-8 rounded-md border border-border bg-black/25 px-2 text-sm outline-none"
                min={100}
              />
              <input
                type="number"
                value={test.retries}
                onChange={(event) => onChange(index, { retries: Number(event.target.value) })}
                className="h-8 rounded-md border border-border bg-black/25 px-2 text-sm outline-none"
                min={0}
              />
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
