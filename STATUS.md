# Status

Builds: OwlProgram, `PLATFORM=OWL1` and `OWL3`, with hvcc 0.17.3 (Heavy) and with pdlang (999bda27, not yet
released). Sizes are the patch binaries in bytes. Device: an OWL Modular (OWL1, STM32F405, 168 MHz), each patch
loaded from RAM; CPU as the firmware reports it, and cycles per 32-sample block from a cycle counter around
`processAudio`. The OWL3 builds are not tried on a device yet.

## Single effects

| Patch | rjlib | A | B | C | D |
|---|---|---|---|---|---|
| RjFreqShifter | `e_freqshift` | shift -500..500 Hz | | | |
| RjPitchShifter | `e_pitchshift` | pitch -12..12 semitones | window 20..200 ms | | |
| RjDubDelay | `e_dubdel` (stereo) | beat 50..1500 ms (left delay) | right divisor 1..4 | feedback 0..1 | dry/wet |
| RjPhaser | `e_phaser` | rate 0.02..5 Hz | depth 0..1 | | |
| RjBitcrusher | `e_bitcrusher` | steps 2..128 | dry/wet | | |
| RjTremolo | `e_tremolo` | rate 0.5..20 Hz | dry/wet | | |
| RjStereoWidener | `e_stereowidener` (stereo) | width 0..1 | | | |
| RjSoftClip | `e_softclip` | drive 0..1 | dry/wet | | |
| RjResoLop | `e_reslop` | cutoff 50..8000 Hz | resonance 1..10 | dry/wet | |

## Multi-fx

| Patch | Chain | A | B | C | D |
|---|---|---|---|---|---|
| RjLoFi | `e_bitcrusher` → `e_reslop` → `e_softclip` | crush steps 2..128 | cutoff 50..8000 Hz | resonance 1..10 | drive 0..1 |
| RjShiftDelay | `e_freqshift` → `e_dubdel` | shift -500..500 Hz | beat 50..1500 ms | feedback 0..1 | dry/wet |
| RjPitchDelay | `e_pitchshift` → `e_dubdel` | pitch -12..12 semitones | beat 50..1500 ms | feedback 0..1 | dry/wet |
| RjModWide | `e_phaser` → `e_tremolo` → `e_stereowidener` | phaser rate 0.02..5 Hz | phaser depth | tremolo rate 0.5..20 Hz | width 0..1 |

Fixed settings sent at load: RjDubDelay `dell 1, bq 2, bpitch 83`; RjShiftDelay and RjPitchDelay `dell 1, delr 2,
bq 2, bpitch 83` (right delay half the beat); RjPitchDelay `size 100`; RjLoFi each stage `dry 0`; RjModWide tremolo
`dry 0.5`.

## Builds and device

| Patch | hvcc OWL1 | hvcc OWL3 | pdlang OWL1 | pdlang OWL3 | OWL1 hvcc: CPU, cycles | OWL1 pdlang: CPU, cycles |
|---|---|---|---|---|---|---|
| RjFreqShifter | 29,436 | 26,252 | 29,004 | 26,956 | 29%, 28,972 | 24%, 23,065 |
| RjPitchShifter | 49,772 | 46,076 | 36,292 | 33,012 | out of memory | out of memory |
| RjDubDelay | 52,260 | 48,260 | 23,684 | 21,252 | out of memory | out of memory |
| RjPhaser | 37,436 | 33,628 | 21,852 | 19,804 | 21%, 20,370 | 15%, 12,900 |
| RjBitcrusher | 42,332 | 38,588 | 28,148 | 24,604 | 22%, 20,774 | 16%, 13,995 |
| RjTremolo | 36,788 | 33,052 | 29,700 | 27,652 | 16%, 13,688 | 9%, 7,097 |
| RjStereoWidener | 24,116 | 21,412 | 19,340 | 17,420 | 6%, 3,804 | 5%, 2,461 |
| RjSoftClip | 47,668 | 43,460 | 24,268 | 21,924 | loads, no audio (CPU 0%) | 12%, 10,280 |
| RjResoLop | 46,748 | 43,084 | 31,740 | 29,484 | 30%, 29,901 | 15%, 13,480 |
| RjLoFi | 56,484 | 53,292 | 50,620 | 46,468 | loads, no audio (CPU 0%) | 35%, 36,309 |
| RjShiftDelay | 52,316 | 48,860 | 35,532 | 32,908 | out of memory | out of memory |
| RjPitchDelay | too large (1.2 KB over 64 KB) | 62,276 | 40,676 | 37,012 | - | out of memory |
| RjModWide | 47,804 | 44,452 | 32,484 | 30,244 | 32%, 32,597 | 22%, 21,063 |

Notes:

- **Out of memory on OWL1** (`Error 0x60 Err 04`): `e_dubdel` allocates two 6 s delay lines and `e_pitchshift` a 5 s
  one per channel, more than the OWL1's 1 MB of external RAM. They are meant for OWL2 / OWL3 devices; shorter
  delay lines would fit the OWL1.
- **hvcc RjSoftClip and RjLoFi** load but process no audio (CPU 0%, no error). Both use `e_softclip`, which fills a
  5000-point tanh table with an `[until]` loop at load; that is the likely cause, not yet confirmed.
- **hvcc RjPitchDelay on OWL1**: the binary overflows the OWL1's 64 KB patch RAM by 1,184 bytes; the OWL3 build fits.
- **Not yet checked by ear**: the parameter ranges come from reading each abstraction and its help patch, and the
  device tests had no audio input. Listen to each patch before publishing.
- **rjlib effects not adapted**: `e_apdist` (unclear parameter ranges); the synths (`s_*`, which need MIDI note
  handling); and the abstractions pdlang refused in a first screen of rjlib's 64 effect and synth abstractions (40,
  most on rjlib's state saving or run-time list messages), not yet tried with the `owl/` helpers or with hvcc.
