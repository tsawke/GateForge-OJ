# GateForge OJ

## Local setup

Copy `boards/ego1-artix7/board.example.yaml` to `boards/ego1-artix7/board.yaml` before the dry run. Replace the example cable filter and serial port with your device settings before using hardware. For the optional database, set `GATEFORGE_DB_PASSWORD` in the shell that starts Docker Compose. Use the same password, URL-encoded, in `GATEFORGE_DATABASE_URL`.


GateForge OJ is a feasibility-first prototype for a hardware-aware online judge for Computer Organization and Digital Logic labs. Students submit HDL, the server runs a controlled Vivado batch flow, programs a configured FPGA board, runs UART batch tests, and returns a verdict.

Stage 0 focuses on proving the path end to end in both dry-run mode and real hardware mode.

## Repository Layout

```text
apps/
  web/                  # Next.js frontend
  api/                  # FastAPI backend
workers/
  forgeflow/            # Vivado build worker and CLI
  boardrunner/          # Board lease, programming, UART test runner
packages/
  shared/               # Shared schemas, config loading, security helpers
boards/
  ego1-artix7/          # Board profile and server-owned XDC
problems/
  uart-echo-smoke/      # Demo problem, tests, starter RTL
scripts/
  vivado/               # Server-controlled Tcl templates
  uart/                 # UART batch tester CLI
samples/
docs/
```

## Quick Dry-Run CLI

After cloning, create the sample zip:

```powershell
Compress-Archive -Path problems\uart-echo-smoke\starter\* -DestinationPath samples\uart_echo_submission.zip -Force
```

Then run the full dry-run pipeline:

```powershell
python -m workers.forgeflow.run --submission samples/uart_echo_submission.zip --problem problems/uart-echo-smoke --board boards/ego1-artix7 --mode dry-run
```

The worker validates the zip, creates a mocked bitstream, acquires a board lease, mocks programming, runs the UART testcase model, and writes artifacts under `storage/submissions/<submission-id>/`.

## Real Hardware CLI

Edit `boards/ego1-artix7/board.yaml` for your lab machine:

- `fpga_part`
- `xdc_path`
- `vivado.executable`
- `devices[0].hw_server_url`
- `devices[0].jtag_filter`
- `devices[0].uart_port`
- `devices[0].baudrate`

Then run:

```powershell
python -m workers.forgeflow.run --submission samples/uart_echo_submission.zip --problem problems/uart-echo-smoke --board boards/ego1-artix7 --mode real
```

Real mode calls only server-owned Tcl templates in `scripts/vivado/`; user Tcl and user XDC files are rejected for the demo.

## Web Demo

The API supports PostgreSQL/Redis for the intended deployment and has a local inline mode for development.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r apps/api/requirements.txt
$env:PYTHONPATH="$PWD;$PWD\apps\api"
uvicorn gateforge_api.main:app --reload --app-dir apps/api
```

In another shell:

```powershell
cd apps/web
npm install
npm run dev
```

Open `http://localhost:3000`.

For Redis-backed jobs, set `GATEFORGE_QUEUE_MODE=redis`, start Redis, run the API, and run:

```powershell
python -m gateforge_api.worker
```

## Docker Services

`docker-compose.yml` starts PostgreSQL and Redis for the Stage 0 stack. The default API database URL in `.env.example` targets the compose database.

## Stage 0 Scope

Implemented:

- One course/lab/problem: UART Echo Smoke Test
- One board profile: `ego1-artix7`
- Zip upload and online editor API
- Dry-run and real-mode CLI
- Server-controlled Vivado build/program Tcl
- Security validation for submission zips
- File-based board leases with expiry
- UART JSONL testcase format and transcript recording
- FastAPI endpoints for submissions, logs, artifacts, and SSE events
- Next.js UI with upload/editor, stage timeline, searchable logs, artifacts, and UART transcript view

Do not start Stage 1 product features until Stage 0 passes on the target lab machine.
