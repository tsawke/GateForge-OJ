# GateForge server-controlled Vivado hardware programming template.
# Args:
#   0 hw_server_url
#   1 target_filter
#   2 bitstream_path
#   3 status_json_path

if {[llength $argv] != 4} {
    error "usage: program.tcl <hw_server_url> <target_filter> <bitstream_path> <status_json_path>"
}

set hw_server_url [lindex $argv 0]
set target_filter [lindex $argv 1]
set bitstream_path [lindex $argv 2]
set status_json_path [lindex $argv 3]

puts "GateForge program.tcl"
puts "hw_server: $hw_server_url"
puts "target_filter: $target_filter"
puts "bitstream: $bitstream_path"

open_hw_manager
connect_hw_server -url $hw_server_url

set targets [get_hw_targets]
if {$target_filter ne ""} {
    set targets [get_hw_targets *$target_filter*]
}
if {[llength $targets] == 0} {
    error "No hardware target matched filter '$target_filter'"
}

set target [lindex $targets 0]
open_hw_target $target

set devices [get_hw_devices]
if {[llength $devices] == 0} {
    error "No hardware device found on selected target"
}

set device [lindex $devices 0]
current_hw_device $device
refresh_hw_device $device
set_property PROGRAM.FILE $bitstream_path $device
program_hw_devices $device
refresh_hw_device $device

set done_status "unknown"
if {![catch {get_property REGISTER.IR.BIT5_DONE $device} done_value]} {
    set done_status $done_value
}

set fp [open $status_json_path w]
puts $fp "{\"programmed\": true, \"done\": \"$done_status\"}"
close $fp

puts "GateForge programming completed, DONE=$done_status"
