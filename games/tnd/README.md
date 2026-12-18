# TEAR NOT DEMON

The flagship game of Zeta: a third-person brawler in a fogged, neon-Gothic city -- streets cut into sectors and
sealed between them, courtyards where the fights gather, locks that want keys, save points in quiet rooms -- and the
Forge, its arena of floors. It is built to the machine's limits and has driven most of the machine's generations.

![A street of the city](../../docs/images/tnd-street.png)

## Building it

The game is a generator: Python that writes the cart (`gen_tnd.py`, which runs `gen/00_setup.py` .. `gen/15_pages.py`
in one namespace), with the city's keys and save points in C (`c/citystate.c`, compiled by `zeta/zcc.py`). Its baked
assets -- his body's poses, the enemies', the title -- are in `ci/tnd-assets/`; lay them out once:

```sh
mkdir -p build assets && cp -r ci/tnd-assets/build/. build/ && cp -r ci/tnd-assets/assets/. assets/
```

Then either cart:

```sh
bash games/tnd/build_palace.sh build/dev/tnd-forge.zol                 # the Forge (the definitive palace: definitive.txt)
bash games/tnd/measure/build_city_card.sh build/dev/tnd-city.zol \
     "$(grep -v '^#' games/tnd/city-card.txt | tr '\n' ' ')"           # the city, as it is on the Pocket
./zeta-cli run build/dev/tnd-city.zol
```

The city card needs core 126 (its far-memory instructions) and a card with its HUD and music file beside it
(`build_city_card.sh` writes them; `./zeta-cli sd push` copies a staged card).

## Switches

Every change to the game is a switch (`TND_NAME=value`), off until it is chosen: the generator builds the same cart
byte for byte with a switch off. `definitive.txt` lists the Forge's chosen switches, `city-card.txt` the city's; the
generator's parts say what each one is and why, beside the code (`grep -n "TND_NAME" games/tnd/gen/*.py`).

## The folder

| | |
|---|---|
| `gen_tnd.py`, `gen/` | the generator, in sixteen parts run in order |
| `c/` | the game's C (the city's keys and save points) |
| `citysectors.py`, `citybox.py`, `city.py` | the city: its streets, sectors, regions, locks and keys |
| `hud_plates.py`, `hud_style.py`, `tutorial.py`, `kinds.py`, `world.py` | the HUD's lettering, the tutorial, the enemies' kinds, the world |
| `docs/` | the design: [TND-PORT.md](docs/TND-PORT.md) (the port, generation by generation), [TND-DIRECTION.md](docs/TND-DIRECTION.md) (the creative direction), [TND-TREE-OF-BLOOD.md](docs/TND-TREE-OF-BLOOD.md) (the canon), and the rest |
| `IMPRINTS.md` | what the player chose from his sessions, and where each came from |
| `measure/` | the instruments: profiles, sameness proofs, the city card's build |
| `tests/`, `tools/`, `experiments/` | the game's tests, its asset tools, and its recorded experiments (and rejections) |
| `LAYERS.md` | the retired layers 0-14 and their last carts |
