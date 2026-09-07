# GateForge server-controlled Vivado build template.
# Args:
#   0 work_dir
#   1 sources_file, one absolute HDL source path per line
#   2 xdc_path, server-selected constraints
#   3 top_module
#   4 fpga_part
#   5 output_bitstream_path

if {[llength $argv] != 6} {
    error "usage: build.tcl <work_dir> <sources_file> <xdc_path> <top_module> <fpga_part> <output_bitstream_path>"
}

set work_dir [lindex $argv 0]
set sources_file [lindex $argv 1]
set xdc_path [lindex $argv 2]
set top_module [lindex $argv 3]
set fpga_part [lindex $argv 4]
set output_bitstream_path [lindex $argv 5]

file mkdir $work_dir
cd $work_dir

puts "GateForge build.tcl"
puts "Top module: $top_module"
puts "FPGA part: $fpga_part"
puts "Server XDC: $xdc_path"

create_project -in_memory -part $fpga_part gateforge_build

set fp [open $sources_file r]
set sources [split [read $fp] "\n"]
close $fp

foreach source $sources {
    set trimmed [string trim $source]
    if {$trimmed eq ""} {
        continue
    }
    puts "Reading HDL: $trimmed"
    read_verilog -sv $trimmed
}

read_xdc $xdc_path

synth_design -top $top_module -part $fpga_part
write_checkpoint -force synth.dcp

opt_design
place_design
route_design

report_utilization -file utilization.rpt
report_timing_summary -file timing_summary.rpt

write_bitstream -force $output_bitstream_path
puts "GateForge bitstream written: $output_bitstream_path"
