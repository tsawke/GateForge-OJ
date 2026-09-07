# GateForge hardware inventory helper.
# Args:
#   0 hw_server_url

if {[llength $argv] != 1} {
    error "usage: list_hw.tcl <hw_server_url>"
}

set hw_server_url [lindex $argv 0]

open_hw_manager
connect_hw_server -url $hw_server_url

set targets [get_hw_targets *]
puts "GATEFORGE_HW_TARGET_COUNT=[llength $targets]"

foreach target $targets {
    puts "GATEFORGE_HW_TARGET=[get_property NAME $target]"
    if {[catch {open_hw_target $target} open_error]} {
        puts "GATEFORGE_HW_TARGET_OPEN_ERROR=$open_error"
        continue
    }
    set devices [get_hw_devices *]
    puts "GATEFORGE_HW_DEVICE_COUNT=[llength $devices]"
    foreach device $devices {
        set device_name [get_property NAME $device]
        set part_name "unknown"
        catch {set part_name [get_property PART $device]}
        puts "GATEFORGE_HW_DEVICE=$device_name PART=$part_name"
    }
    catch {close_hw_target $target}
}

disconnect_hw_server
close_hw_manager
