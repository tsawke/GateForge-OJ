# GateForge OJ Architecture

GateForge OJ Stage 0 is a feasibility-first vertical slice:

1. The web app creates a submission from a zip upload or editor files.
2. The FastAPI backend stores a submission record and enqueues work.
3. The worker validates and extracts the package.
4. The worker runs Vivado in server-controlled batch mode.
5. The hardware stage acquires an exclusive board lease.
6. Vivado hardware Tcl programs the board through `hw_server`.
7. The UART tester sends JSONL testcases and records a transcript.
8. The final verdict and artifacts are shown in the UI.

## Components

### `apps/web`

Next.js, React, Tailwind, Monaco Editor, and shadcn-style local primitives. The first screen is the actual judge workspace:

- course/lab/problem header
- zip upload
- online HDL editor
- dry-run/real-mode segmented control
- vertical hardware pipeline timeline
- searchable grouped logs
- UART transcript pairs
- artifact download list

### `apps/api`

FastAPI service with Stage 0 entities:

- `User`
- `Course`
- `Lab`
- `Problem`
- `BoardProfile`
- `BoardDevice`
- `Submission`
- `BuildJob`
- `HardwareJob`
- `Artifact`
- `Testcase`
- `Verdict`

The intended deployment uses PostgreSQL and Redis. Local development can use SQLite plus inline background tasks so the dry-run path works without infrastructure.

### `workers/forgeflow`

The build pipeline. It owns:

- package validation
- source selection
- Vivado build invocation
- stage event logs
- artifact manifest
- final verdict mapping

Dry-run mode mocks Vivado and hardware while preserving the same stages and artifacts.

### `workers/boardrunner`

The hardware side:

- board lease acquisition with expiry
- programming through server Tcl
- reset hook
- UART testcase execution

Hardware failures map to `HARDWARE_ERROR` or `PROGRAMMING_ERROR`, not `WRONG_ANSWER`.

### `packages/shared`

Shared configuration, status constants, YAML/JSON loading, security policy, testcase parsing, and event logging.

## Board Profiles

A board profile is a directory:

```text
boards/<profile-id>/
  board.yaml
  constraints.xdc
```

`board.yaml` must provide:

- `id`
- `name`
- `fpga_part`
- `xdc_path`
- `top_module_default`
- `vivado.executable`
- `vivado.hw_server_url`
- `devices[].id`
- `devices[].profile`
- `devices[].hw_server_url`
- `devices[].jtag_filter`
- `devices[].uart_port`
- `devices[].baudrate`
- optional `devices[].power_relay_id`

The XDC is server-owned. Student submissions cannot supply arbitrary full XDC files in Stage 0.

## Adding Another Board

1. Create `boards/<new-board-id>/board.yaml`.
2. Add a server-owned `constraints.xdc`.
3. Set `fpga_part`.
4. Add one or more `devices`.
5. Confirm the problem top module ports match the constraints.
6. Run dry-run mode first to validate queue/UI behavior.
7. Run real mode on one known-good sample.

No application code should hard-code the FPGA part, XDC path, UART port, or JTAG cable serial. Those values belong in the board profile.

## Register Monitoring Requirement

GateForge does not claim arbitrary internal register monitoring for all HDL designs. That is only possible when the design exposes a debug interface.

For CPU projects, add an explicit UART debug command protocol that can dump:

- architectural registers
- PC
- selected CSRs
- memory-mapped state
- selected custom signals

Advanced ILA/LTX workflows can be added later as board/problem-specific debugging features.
