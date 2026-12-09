# owl-rjlib

Effects from [rjlib](https://github.com/rjdj/rjlib), the RjDj library of Pure Data abstractions, adapted as
[OWL](https://www.rebeltech.org) patches: single effects, a few multi-fx chains and MIDI synths, with up to four knobs.

- `rjlib/`: the original library, unchanged (rjdj/rjlib master e74c696a, 2016-11-29): `rj/` (the abstractions),
  `pd/`, `README.txt`.
- `owl/`: OWL versions of four rjlib helpers, used in place of the originals:
  - `u_dispatch`: routes a `<name> <value>` parameter message, without rjlib's state saving (`u_sssad`).
  - `u_loader`: no presets or scene saving.
  - `c_xfade`: `line~` in place of `vline~`, which Heavy (hvcc) does not support.
  - `c_adsr`: the same, for the synths' envelopes.
- `patches/<Name>/`: one OWL patch per folder. `<Name>.pd` is the main patch, and every abstraction it uses is copied
  next to it, so a folder builds on its own.
- `tools/gen.py`, `tools/patches.json`: generate `patches/` (the chains, synths, parameter mappings and presets) from
  `rjlib/` and `owl/`.
- `STATUS.md`: each patch, its parameter mapping, and its build and device status.

## OWL patches

Each knob is an `@owl` receive named for what it does, with the parameter's range and a default,
`[r Cutoff @owl A @min 30 @max 120 @default 84]`, sent to the effect or synth as rjlib's `<name> <value>` message.
Mono effects run once per channel. The synths play MIDI notes (`[notein]`, one voice), and the push button steps
through presets from their help patches. Build a folder with OwlProgram:

    make PATCHSOURCE=patches/RjPhaser HEAVY=RjPhaser PATCHNAME=RjPhaser patch       # hvcc
    make PATCHSOURCE=patches/RjPhaser PDLANG=RjPhaser PATCHNAME=RjPhaser patch      # pdlang

The pdlang builds depend on the pdlang release, and OwlProgram's pdlang support (`feature/pdlang`; MIDI input for the synths: `feature/pdlang-midi-in`). They are
smaller and faster than the hvcc builds (`STATUS.md`).

## Licence

rjlib is GPL-3.0 (`LICENSE`, `rjlib/rj/LICENSE.txt`). Some abstractions, among them `u_dispatch`, `u_loader`,
`e_freqshift`, `e_phaser` and `e_pitchshift`, are under the BSD licence their files name (copyright Miller Puckette,
Reality Jockey Ltd. and others).
`u_sssad` is by Frank Barknecht, with Enrique Erne. The OWL versions in `owl/`, the patches and the tools are
GPL-3.0.
