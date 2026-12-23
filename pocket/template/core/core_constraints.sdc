#
# user core constraints
#
# put your clock groups in here as well as any net assignments
#

# clk_core_12288 (confirmed-tier core clock), clk_experiment (the
# fastest-clock probe, see core_top.v's header), and clk_psram
# (outclk_3, zeta_s1_scanout.v's PSRAM-domain clock -- crossed into
# clk_core_12288 via explicit synchronizers in that module, not
# implicit timing analysis) don't share a functional relationship with
# each other or with the board clocks, so every PLL output group is
# asynchronous to every other -- same reasoning build 2's
# core_constraints.sdc gave for its own clock groups.
set_clock_groups -asynchronous \
 -group { bridge_spiclk } \
 -group { clk_74a } \
 -group { clk_74b } \
 -group { ic|mp1|mf_pllbase_inst|altera_pll_i|general[0].gpll~PLL_OUTPUT_COUNTER|divclk } \
 -group { ic|mp1|mf_pllbase_inst|altera_pll_i|general[1].gpll~PLL_OUTPUT_COUNTER|divclk } \
 -group { ic|mp1|mf_pllbase_inst|altera_pll_i|general[2].gpll~PLL_OUTPUT_COUNTER|divclk } \
 -group { ic|mp1|mf_pllbase_inst|altera_pll_i|general[3].gpll~PLL_OUTPUT_COUNTER|divclk }


# -- the CRAM interface: constrained, not lucky (boot-11 lesson) ------------
# Chip clocks mirror the 51.84 MHz core clock at the pads. Outputs must
# reach the chip 4 ns before its edge (setup) and hold 2 ns after it;
# read data arrives up to 9 ns after the chip edge (CellularRAM-class
# numbers, conservative at this speed).
create_generated_clock -name cram0_clk \
 -source [get_pins {ic|mp1|mf_pllbase_inst|altera_pll_i|general[0].gpll~PLL_OUTPUT_COUNTER|divclk}] \
 [get_ports {cram0_clk}]
create_generated_clock -name cram1_clk \
 -source [get_pins {ic|mp1|mf_pllbase_inst|altera_pll_i|general[0].gpll~PLL_OUTPUT_COUNTER|divclk}] \
 [get_ports {cram1_clk}]
set_output_delay -clock cram0_clk -max 4.0 [get_ports {cram0_a[*] cram0_adv_n cram0_ce0_n cram0_we_n cram0_oe_n cram0_ub_n cram0_lb_n cram0_cre cram0_dq[*]}]
set_output_delay -clock cram0_clk -min -2.0 [get_ports {cram0_a[*] cram0_adv_n cram0_ce0_n cram0_we_n cram0_oe_n cram0_ub_n cram0_lb_n cram0_cre cram0_dq[*]}]
set_output_delay -clock cram1_clk -max 4.0 [get_ports {cram1_a[*] cram1_adv_n cram1_ce0_n cram1_we_n cram1_oe_n cram1_ub_n cram1_lb_n cram1_cre cram1_dq[*]}]
set_output_delay -clock cram1_clk -min -2.0 [get_ports {cram1_a[*] cram1_adv_n cram1_ce0_n cram1_we_n cram1_oe_n cram1_ub_n cram1_lb_n cram1_cre cram1_dq[*]}]
set_input_delay -clock cram0_clk -max 9.0 [get_ports {cram0_dq[*]}]
set_input_delay -clock cram0_clk -min 2.0 [get_ports {cram0_dq[*]}]
set_input_delay -clock cram1_clk -max 9.0 [get_ports {cram1_dq[*]}]
set_input_delay -clock cram1_clk -min 2.0 [get_ports {cram1_dq[*]}]


# -- the FAR memory (SDRAM): constrained, build 114 ----------------------------
# Builds 109-113 said nothing here: the analyser checked no path to or from
# dram_*, and every fit put the clock's inverter and the registers where it
# liked (silicon/zfar.v, "ON THE FALLING EDGE"). The chip's clock is the core
# clock inverted, out of a DDIO register at the pin (core_top.v, u_dram_clk).
# The part (AS4C32M16SB-7 class, CAS latency 2): commands and write data must
# be steady 1.5 ns before its edge and 0.8 ns after; read data is valid 6.0 ns
# after its edge at most, and held 2.5 ns after the next at least. 0.5 ns of
# board allowed each way. zfar samples the read on outclk_4 (general[4]),
# outclk_0 at 180 degrees -- related to the core clock, so it is in no
# asynchronous group above and the hop from dq_in to rdata is analysed.
create_generated_clock -name dram_clk -invert \
 -source [get_pins {ic|mp1|mf_pllbase_inst|altera_pll_i|general[0].gpll~PLL_OUTPUT_COUNTER|divclk}] \
 [get_ports {dram_clk}]
set_output_delay -clock dram_clk -max 2.0 [get_ports {dram_a[*] dram_ba[*] dram_ras_n dram_cas_n dram_we_n dram_dq[*]}]
set_output_delay -clock dram_clk -min -0.8 [get_ports {dram_a[*] dram_ba[*] dram_ras_n dram_cas_n dram_we_n dram_dq[*]}]
set_input_delay -clock dram_clk -max 6.5 [get_ports {dram_dq[*]}]
set_input_delay -clock dram_clk -min 2.5 [get_ports {dram_dq[*]}]


# -- THE HOLD MARGIN, ASKED FOR (2026-12-22) -----------------------------------
# infra/fit_ci.py refuses a fit whose hold slack is under 0.05 ns, and the
# fitter was never told: it aims at zero, and a full device landed at +0.009,
# +0.026, +0.040. The FITTER alone is asked for 0.06 more on the core clock;
# the timing analyser signs off on the true figure, as before.
if {$::quartus(nameofexecutable) eq "quartus_fit"} {
  derive_clock_uncertainty
  set_clock_uncertainty -add -hold 0.06 \
   -from {ic|mp1|mf_pllbase_inst|altera_pll_i|general[0].gpll~PLL_OUTPUT_COUNTER|divclk} \
   -to {ic|mp1|mf_pllbase_inst|altera_pll_i|general[0].gpll~PLL_OUTPUT_COUNTER|divclk}
}
