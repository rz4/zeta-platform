# Where a frame's clocks and buses go

`probes.py OUT` copies `silicon/` and `zeta/` to OUT and adds simulation-only counters: `CPU` (clocks running, instructions,
clocks waiting for a program line, lines) from zvm, and `BUS` (each memory's busy clocks while the program runs, while it
paints, and otherwise) from zeta_top. Run any cart on the copy with ZETA_CLK=1 and stderr to a file, then
`bus_report.py NAME FILE SKIP`. Never synthesise the copy.
