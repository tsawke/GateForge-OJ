## GateForge Stage 0 server-owned constraints for the UART Echo Smoke Test.
## Confirm these pins against your EGO-1 board revision before real-mode use.
## Student submissions cannot override this XDC in Stage 0.

set_property -dict { PACKAGE_PIN P17 IOSTANDARD LVCMOS33 } [get_ports { clk }]
create_clock -add -name sys_clk_pin -period 10.000 -waveform {0 5} [get_ports { clk }]

set_property -dict { PACKAGE_PIN P15 IOSTANDARD LVCMOS33 } [get_ports { rst_n }]

## USB-UART bridge pins. EGO-1 labels are from the USB bridge's perspective:
## UART_TX is host-to-FPGA, UART_RX is FPGA-to-host.
set_property -dict { PACKAGE_PIN N5 IOSTANDARD LVCMOS33 } [get_ports { uart_rx }]
set_property -dict { PACKAGE_PIN T4 IOSTANDARD LVCMOS33 } [get_ports { uart_tx }]
