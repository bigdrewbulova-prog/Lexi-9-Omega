# PCM-Ω1A EVT-3 KCU105 Vivado preflight
#
# Run from repository root:
#   vivado -mode batch -source hardware/pcm_omega1a/targets/kcu105/vivado_preflight.tcl
#
# This script performs out-of-context synthesis of the AXI-Lite control bridge.
# It does not create the PCIe IP or generate a board bitstream.

set part_name "xcku040-ffva1156-2-e"
set project_dir [file normalize "build/pcm_omega1a_kcu105_evt3"]
set report_dir [file join $project_dir "reports"]

file mkdir $report_dir

puts "PCM-OMEGA1A EVT-3: checking target part $part_name"
if {[llength [get_parts -quiet $part_name]] == 0} {
    error "Required KCU105 FPGA part is not available in this Vivado installation: $part_name"
}

create_project -force pcm_omega1a_kcu105_evt3 $project_dir -part $part_name
set_property target_language Verilog [current_project]

set source_files [list     [file normalize "hardware/pcm_omega1a/rtl/pcm_omega1a_regs.sv"]     [file normalize "hardware/pcm_omega1a/rtl/pcm_omega1a_axil_control.sv"] ]

foreach f $source_files {
    if {![file exists $f]} {
        error "Missing required source: $f"
    }
}

add_files -norecurse $source_files
set_property file_type SystemVerilog [get_files *.sv]
set_property top pcm_omega1a_axil_control [current_fileset]
update_compile_order -fileset sources_1

set xdma_defs [get_ipdefs -all -quiet xilinx.com:ip:xdma:*]
if {[llength $xdma_defs] == 0} {
    puts "WARNING: XDMA IP definition was not found. AXI-Lite wrapper synthesis will continue, but PCIe IP integration cannot start."
} else {
    puts "XDMA IP available: [lindex $xdma_defs end]"
}

synth_design -mode out_of_context -top pcm_omega1a_axil_control -part $part_name

report_utilization -file [file join $report_dir "axil_control_utilization.rpt"]
report_timing_summary -file [file join $report_dir "axil_control_timing_summary.rpt"]
write_checkpoint -force [file join $project_dir "pcm_omega1a_axil_control_synth.dcp"]

puts "PCM_OMEGA1A_KCU105_EVT3_PREFLIGHT PASS"
