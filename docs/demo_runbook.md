# GateForge OJ Stage 0 Demo Runbook

## Local setup

Copy `boards/ego1-artix7/board.example.yaml` to `boards/ego1-artix7/board.yaml` before the dry run. Replace the example cable filter and serial port with your device settings before using hardware. For the optional database, set `GATEFORGE_DB_PASSWORD` in the shell that starts Docker Compose. Use the same password, URL-encoded, in `GATEFORGE_DATABASE_URL`.


This runbook proves the full path for the UART Echo Smoke Test.

## 1. Create the Sample Submission

```powershell
Compress-Archive -Path problems\uart-echo-smoke\starter\* -DestinationPath samples\uart_echo_submission.zip -Force
```

## 2. Run Dry-Run CLI

```powershell
python -m workers.forgeflow.run --submission samples/uart_echo_submission.zip --problem problems/uart-echo-smoke --board boards/ego1-artix7 --mode dry-run
```

Expected result:

- `VALIDATING` accepts the zip.
- `SYNTHESIS`, `IMPLEMENTATION`, and `BITSTREAM` are mocked.
- A mock `.bit` file is written.
- A board lease is acquired and released.
- UART tests pass through the dry-run echo model.
- Final verdict is `ACCEPTED`.

Artifacts are written to `storage/submissions/<submission-id>/artifacts/`.

## 3. Exercise Failure Cases

Add one of these markers to a submitted HDL comment and re-run dry-run mode:

```verilog
// GATEFORGE_BUILD_ERROR
// GATEFORGE_BITSTREAM_FAIL
// GATEFORGE_WRONG_ANSWER
// GATEFORGE_UART_TIMEOUT
```

Expected verdicts:

- `GATEFORGE_BUILD_ERROR` -> `BUILD_ERROR`
- `GATEFORGE_BITSTREAM_FAIL` -> `BUILD_ERROR`
- `GATEFORGE_WRONG_ANSWER` -> `WRONG_ANSWER`
- `GATEFORGE_UART_TIMEOUT` -> `UART_TIMEOUT`

To test a security rejection, submit a zip containing `.tcl`, `.xdc`, `.sh`, `.bat`, `.ps1`, an absolute path, or a `../` member.

## 4. Start the Web Demo

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r apps/api/requirements.txt
$env:PYTHONPATH="$PWD;$PWD\apps\api"
uvicorn gateforge_api.main:app --reload --app-dir apps/api
```

In a second terminal:

```powershell
cd apps/web
npm install
npm run dev
```

Open `http://localhost:3000`.

Submit from the Monaco editor or upload `samples/uart_echo_submission.zip`. The page polls the API and renders the hardware pipeline, logs, artifacts, and UART transcript.

## 5. Redis-Backed Queue Mode

Start services:

```powershell
$env:GATEFORGE_DB_PASSWORD = Read-Host 'Database password' -MaskInput
docker compose up -d postgres redis
```

Configure:

```powershell
$env:GATEFORGE_DATABASE_URL="postgresql+psycopg://gateforge:$([uri]::EscapeDataString($env:GATEFORGE_DB_PASSWORD))@localhost:5432/gateforge"
$env:GATEFORGE_REDIS_URL="redis://localhost:6379/0"
$env:GATEFORGE_QUEUE_MODE="redis"
$env:PYTHONPATH="$PWD;$PWD\apps\api"
```

Run the API:

```powershell
uvicorn gateforge_api.main:app --reload --app-dir apps/api
```

Run the worker:

```powershell
python -m gateforge_api.worker
```

## 6. Real Hardware Mode

Before real mode:

1. Install Vivado on the worker host.
2. Confirm `vivado` is on `PATH`, or set `vivado.executable` in `boards/ego1-artix7/board.yaml`.
3. Start or expose `hw_server`.
4. Confirm the JTAG cable is visible.
5. Confirm the USB-UART COM port.
6. Confirm `boards/ego1-artix7/constraints.xdc` matches the exact board revision.

Then run:

```powershell
python -m workers.forgeflow.run --submission samples/uart_echo_submission.zip --problem problems/uart-echo-smoke --board boards/ego1-artix7 --mode real
```

Real mode invokes:

- `scripts/vivado/build.tcl`
- `scripts/vivado/program.tcl`
- `scripts/uart/uart_batch.py`

No user-provided Tcl or user-provided full XDC is executed.
