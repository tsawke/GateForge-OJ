# GateForge OJ Stage 0 Security Model

The Stage 0 worker treats every student archive as untrusted input.

## Submission Package Rules

The worker rejects:

- zip path traversal
- absolute archive paths
- empty archives
- oversized compressed archives
- oversized uncompressed archives
- oversized individual files
- unknown file extensions
- `.tcl`
- `.xdc`
- shell and batch scripts
- executables and dynamic libraries

Allowed extensions for the UART Echo Smoke Test are configured in `problem.yaml`.

## Vivado Boundary

GateForge replaces the manual Vivado GUI workflow for standardized course builds. It does not replace Vivado as the synthesis and implementation engine.

All Vivado interaction goes through server-controlled shell/Tcl templates:

- `scripts/vivado/build.tcl`
- `scripts/vivado/program.tcl`

The build Tcl receives only server-selected values:

- HDL source manifest
- server-owned XDC
- top module
- FPGA part
- output bitstream path

User-provided Tcl is never executed. User-provided full XDC files are rejected in Stage 0.

## Board Isolation

Each hardware job must acquire an exclusive board lease. Leases have expiry metadata so a crashed job does not hold the board forever. The worker releases the board in a `finally` block after programming or UART testing.

Hardware failures produce hardware verdicts:

- `HARDWARE_ERROR`
- `PROGRAMMING_ERROR`
- `UART_TIMEOUT`

They should not be counted as a student wrong answer unless the UART response is present and incorrect.

## Logs

The worker writes raw logs to disk and safe logs for the UI. Safe logs remove ANSI control sequences, redact simple token/password patterns, and replace the run directory with `$RUN_DIR`.

The UI highlights Vivado errors and critical warnings without exposing arbitrary server paths where possible.

## Timeouts

Stage 0 applies explicit timeouts around:

- Vivado build
- Vivado programming
- UART batch testing
- board lease waiting

Production deployments should add OS-level sandboxing, process isolation, storage quotas, and per-course retention policies before accepting real student traffic.
