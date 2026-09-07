export type GateForgeFile = {
  path: string;
  content: string;
};

export type Bootstrap = {
  course: { id: string; title: string };
  lab: { id: string; title: string };
  problem: {
    id: string;
    title: string;
    top_module: string;
    allowed_extensions: string[];
  };
  board: {
    id: string;
    name: string;
    fpga_part: string;
    device_count: number;
  };
  stages: string[];
  terminal_statuses: string[];
  problems: ProblemSummary[];
  starter_files: GateForgeFile[];
  examples: ProblemExample[];
  default_mode: "dry-run" | "real";
};

export type ProblemSummary = {
  id: string;
  title: string;
  top_module: string;
  board_profile_id: string;
  public_tests: number;
  hidden_tests: number;
};

export type ProblemExample = {
  id: string;
  name: string;
  expected_verdict: string;
  recommended_mode: "dry-run" | "real";
  description: string;
  files: GateForgeFile[];
};

export type LogEvent = {
  ts: string;
  stage: string;
  level: "info" | "error" | "warning";
  message: string;
  status?: string | null;
  verdict?: string | null;
};

export type Artifact = {
  id: string;
  label: string;
  kind: string;
  downloadable: boolean;
  url?: string | null;
};

export type UartTranscript = {
  case: string;
  direction: "host" | "device";
  data: string;
};

export type Submission = {
  id: string;
  problem_id: string;
  mode: "dry-run" | "real";
  status: string;
  verdict: string | null;
  score: number;
  created_at: string;
  updated_at: string;
  logs: LogEvent[];
  artifacts: Artifact[];
  uart_transcript: UartTranscript[];
  result: Record<string, unknown> | null;
};

export type AdminSubmissionSummary = {
  id: string;
  problem_id: string;
  mode: "dry-run" | "real";
  status: string;
  verdict: string | null;
  score: number;
  created_at: string;
  updated_at: string;
  log_count: number;
  artifact_count: number;
  storage_path: string;
};

export type AdminSubmissionDetail = Submission & {
  source_files: GateForgeFile[];
  uart_result: Record<string, unknown> | null;
  storage_path: string;
  source_archive_path: string;
};

export type UartTestcase = {
  name: string;
  send: string;
  expect: string;
  timeout_ms: number;
  retries: number;
};

export type ProblemTests = {
  problem_id: string;
  public_tests: UartTestcase[];
  hidden_tests: UartTestcase[];
  public_path: string;
  hidden_path: string;
};
