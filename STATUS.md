# Status

Builds: OwlProgram, `PLATFORM=OWL1` and `OWL3`, with hvcc 0.17.3 (Heavy) and with pdlang (999bda27, not yet
released; OwlProgram's pdlang support with MIDI input, see below). Sizes are the patch binaries in bytes. Device:
an OWL Modular (OWL1, STM32F405, 168 MHz), each patch loaded from RAM; CPU as the firmware reports it, and cycles per
32-sample block from a cycle counter around `processAudio`. The OWL3 builds and the synths are not tried on a
device yet.

Every parameter is an `@owl` receive with the effect's range and a default, `[r Cutoff @owl A @min 30 @max 120
@default 84]`, so the OWL shows its name. Mix is 0 for dry to 1 for wet (rjlib's `dry`, reversed). Cutoff knobs are
in MIDI notes through `[mtof]`: 30..120 is 46 Hz to 8.4 kHz.

## Effects

| Patch | rjlib | A | B | C | D |
|---|---|---|---|---|---|
| RjFreqShifter | `e_freqshift` | Shift -500..500 Hz | | | |
| RjPitchShifter | `e_pitchshift` | Pitch -12..12 semitones | Window 20..200 ms | | |
| RjDubDelay | `e_dubdel` (stereo) | Time 50..1500 ms (left delay) | Ratio 1..4 (right delay: Time / Ratio) | Feedback 0..1 | Mix |
| RjPhaser | `e_phaser` | Rate 0.02..5 Hz | Depth 0..1 | | |
| RjBitcrusher | `e_bitcrusher` | Steps 2..128 | Mix | | |
| RjTremolo | `e_tremolo` | Rate 0.5..20 Hz | Depth 0..1 | | |
| RjStereoWidener | `e_stereowidener` (stereo) | Width 0..1 | | | |
| RjSoftClip | `e_softclip` | Drive 0..1 | Mix | | |
| RjResoLop | `e_reslop` | Cutoff 46 Hz..8.4 kHz | Resonance 1..10 | Mix | |
| RjLoFi | `e_bitcrusher` → `e_reslop` → `e_softclip` | Steps 2..128 | Cutoff 46 Hz..8.4 kHz | Resonance 1..10 | Drive 0..1 |
| RjShiftDelay | `e_freqshift` → `e_dubdel` | Shift -500..500 Hz | Time 50..1500 ms | Feedback 0..1 | Mix |
| RjPitchDelay | `e_pitchshift` → `e_dubdel` | Pitch -12..12 semitones | Time 50..1500 ms | Feedback 0..1 | Mix |
| RjModWide | `e_phaser` → `e_tremolo` → `e_stereowidener` | Rate (phaser) 0.02..5 Hz | Depth (phaser) | Tremolo 0.5..20 Hz | Width 0..1 |

Fixed settings sent at load: RjDubDelay `dell 1, bq 2, bpitch 83`; RjShiftDelay and RjPitchDelay `dell 1, delr 2,
bq 2, bpitch 83` (right delay half the beat); RjPitchDelay `size 100`; RjLoFi each stage `dry 0`; RjModWide tremolo
`dry 0.5`.

## Synths

MIDI notes go through `[poly 1 1]` (one voice, last note priority) to the synth's note inlet. The knobs are the
synth's own controls, 0..1 like all of them; their defaults are the first preset's. Push steps through the
presets, from the synth's help patch; the knobs keep their values over a preset change.

| Patch | rjlib (by ajf) | A | B | C | D | Presets (Push) |
|---|---|---|---|---|---|---|
| RjPad | `s_spad`, saw pad | Cutoff | Resonance | Envelope (filter) | Release | floppybass, sweeppad, acid, stringypad, solo |
| RjJuno | `s_ejun`, Juno / Jupiter voice | Cutoff | Resonance | Envelope (filter) | Release | orchy, raveybrass, shortbass, pwmchorus, screamerpad, moogybass |
| RjChip | `s_chip`, chip tune | Bright | Wave | Glide | Release | fatbass, portsaw, reedy1, pure, piano, organ1, oboe |
| RjCZ | `s_czz`, phase distortion / sync | Filter | Detune | Sync | Release | BASSIC, FB-String-Brass1, Gentle-Sync, RoughSync-Bass, Full-Square-Lead, Slow-Hollow |
| RjHarmonic | `s_cwc`, harmonic mix | Filter | Sweep | Vibrato | Release | basic, dinosaur, cheesyorgan, cellosynth, leader, walkingbass, synpluck, accordian |
| RjStrings | `s_hstr`, strings | Formant | Detune | Vibrato | Release | string1, string2, lowstring, tremstring |
| RjNoise | `s_noiz`, sound effects | Filter | Resonance | LFO | Chaos | helicopter, classic-wind-rain, phasesweep, shot, thundery, steamtrain, rain, ping, metal, clap |
| RjShaper | `s_wsb`, waveshaping | Shape | Bright | Ratio (FM) | Release | pluck, techno-kick, synthbass, littlesaw, obxbass, clarinet, horns, stringy |

## Builds and device

| Patch | hvcc OWL1 | hvcc OWL3 | pdlang OWL1 | pdlang OWL3 | OWL1 hvcc: CPU, cycles | OWL1 pdlang: CPU, cycles |
|---|---|---|---|---|---|---|
| RjFreqShifter | 29,564 | 26,124 | 29,572 | 27,524 | 29%, 28,876 | 24%, 23,185 |
| RjPitchShifter | 50,212 | 45,940 | 36,916 | 33,508 | out of memory | out of memory |
| RjDubDelay | 52,052 | 48,116 | 24,052 | 21,620 | out of memory | out of memory |
| RjPhaser | 35,636 | 31,764 | 22,340 | 20,228 | 21%, 20,370 * | 15%, 12,900 * |
| RjBitcrusher | 43,028 | 39,284 | 28,508 | 25,164 | 22%, 20,625 | 15%, 13,792 |
| RjTremolo | 34,924 | 31,188 | 30,260 | 28,148 | 16%, 13,688 * | 9%, 7,097 * |
| RjStereoWidener | 23,980 | 21,284 | 19,900 | 17,980 | 6%, 3,804 * | 5%, 2,461 * |
| RjSoftClip | 47,532 | 43,316 | 24,764 | 22,356 | loads, no audio (CPU 0%) * | 12%, 10,280 * |
| RjResoLop | 48,268 | 44,612 | 32,812 | 30,492 | 30%, 29,901 * | 15%, 13,480 * |
| RjLoFi | 56,980 | 53,540 | 50,988 | 46,836 | loads, no audio (CPU 0%) | 36%, 36,183 |
| RjShiftDelay | 52,428 | 48,652 | 35,900 | 33,148 | out of memory * | out of memory * |
| RjPitchDelay | 63,620 | 62,068 | 40,980 | 37,180 | out of memory * | out of memory * |
| RjModWide | 47,404 | 44,052 | 32,908 | 30,412 | 31%, 31,507 | 22%, 21,221 |
| RjPad | too large (22.6 KB over) | 82,524 | refused (1) | refused (1) | - | - |
| RjJuno | refused (`switch~`) | refused (`switch~`) | refused (2, 3) | refused (2, 3) | - | - |
| RjChip | too large (48.5 KB over) | 107,172 | refused (1) | refused (1) | - | - |
| RjCZ | refused (`switch~`) | refused (`switch~`) | refused (2, 3) | refused (2, 3) | - | - |
| RjHarmonic | refused (`switch~`) | refused (`switch~`) | refused (3) | refused (3) | - | - |
| RjStrings | too large | 110,964 | refused (1) | refused (1) | - | - |
| RjNoise | refused (`switch~`) | refused (`switch~`) | refused (4) | refused (4) | - | - |
| RjShaper | too large | 94,052 | refused (1) | refused (1) | - | - |

\* measured with the earlier version of the patch, with `[r Channel-A]` parameters; the rows measured with both
versions agree within 3%. The OWL1 run stopped after RjModWide: the device stopped answering and needs a power
cycle.

Notes:

- **Out of memory on OWL1** (`Error 0x60 Err 04`): `e_dubdel` allocates two 6 s delay lines and `e_pitchshift` a 5 s
  one per channel, more than the OWL1's 1 MB of external RAM. They are meant for OWL2 / OWL3 devices; shorter
  delay lines would fit the OWL1.
- **hvcc RjSoftClip and RjLoFi** load but process no audio (CPU 0%, no error). Both use `e_softclip`, which fills a
  5000-point tanh table with an `[until]` loop at load; that is the likely cause, not yet confirmed.
- **The synths in hvcc** fit the OWL3 only (82 to 111 KB): the four without `switch~`. hvcc has no `switch~`, which
  `s_ejun`, `s_czz`, `s_cwc` and `s_noiz` (or the `s_blsaw`, `s_blsquare`, `s_pinknoise` they use) switch their
  sub-patches off with.
- **The synths in pdlang** are refused for four reasons, each reduced to a few-object vanilla patch:
  1. a run-time phase message into a `phasor~` whose frequency is a signal (the synths' LFOs, reset at each note);
  2. a message into `phasor~` / `osc~` inside a `switch~` canvas;
  3. `s~` / `tabwrite~` inside a `switch~` canvas;
  4. a `[pipe]` into the `switch~` of a canvas that holds state (`s_pinknoise`).
- **MIDI input in pdlang builds**: OwlProgram's pdlang wrapper (`PdlangPatch`) had none; it now sends notes,
  controllers, pitch bend, aftertouch and program changes to `[notein]` .. `[pgmin]`, with hvcc's values
  (OwlProgram branch `feature/pdlang-midi-in`, not yet tested on a device).
- **Not yet checked by ear**: the parameter ranges come from reading each abstraction and its help patch, and the
  device tests had no audio input. Listen to each patch before publishing.
- **rjlib effects not adapted**: `e_apdist` (unclear parameter ranges); the synths `s_fm4`, `s_fmoscil`, `s_rhodey`
  (named controls, not 0..1 ones), `s_guitar` (unfinished, a comment in it says) and `s_drumelectro` (`c_ead`, which needs
  `vline~`); the sample players and oscillators; and the abstractions pdlang refused in a first screen of rjlib's 64
  effect and synth abstractions, not yet tried with the `owl/` helpers or with hvcc.
