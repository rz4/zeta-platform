# A model larger than the machine's memories (experimental, 2026-12-22)

The player's kit "Zeta virtual geometry", ported onto exp/gen5-127b. One object-list entry whose mesh word is
`0xA7 | pages | yaw table | first slot` draws a model that lies in the far memory in 1,024-word pages. zseq reads a page
into one bank of the cart-mesh store's vertex RAM while it draws from the other; each page's header says which bands it
reaches, so the rest are passed over. `ZETA_VIRTUAL` at the head of zseq.v.

OBSERVED on this trimmed front end, simulated silicon: eleven frames of the kit's four scenes, the same pixels as its own
pictures; clocks 901,145-904,468 (10,368 textured faces, all seen), 656,897 (lit), 608,974 (14,400 flat),
706,910-800,677 (a closed shell of 10,240, turning). Ordinary carts unchanged.

NOT YET: the law does not know it (zeta/gpu.py), so nothing here is witnessed; ONE object and nothing else on the list, no
plates; no loader from the cart; a wrong mask omits geometry silently. This branch is to price it in the fitter.
