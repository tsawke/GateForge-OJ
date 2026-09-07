// GATEFORGE_UART_TIMEOUT
module uart_echo_top(
    input wire clk,
    input wire rst_n,
    input wire uart_rx,
    output wire uart_tx
);
    assign uart_tx = 1'b1;
endmodule
