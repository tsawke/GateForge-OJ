# UART Echo Smoke Test

Implement `uart_echo_top` with these ports:

```verilog
module uart_echo_top(
    input wire clk,
    input wire rst_n,
    input wire uart_rx,
    output wire uart_tx
);
```

The Stage 0 smoke design can wire `uart_rx` directly to `uart_tx`. The server supplies the board constraints.
