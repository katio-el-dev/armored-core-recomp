**English** | [Español](es/STATUS_AND_FAQ.md)

# Status and FAQ

## Verified in this cut

- Power-on, OpenBIOS (LLE), splash, intro, demo and title screen render on
  Linux x86-64.
- The same `generated/` C is reproducible byte-for-byte from the same dump.
- A clean clone from GitHub builds and runs with the pinned submodules.
- The boot EXE and disc digests match the USA retail revision.

## Not verified yet

- Deterministic frame parity against a reference emulator.
- Full gameplay (missions, menus, saves across sessions).
- Long sessions and performance under vsync.
- Gamepads and the `ENHANCED` profile.
- Windows, macOS, WSL and Steam Deck.

This is an early bring-up, not a finished port. Expect rough edges.

## Development

This project is developed with AI agents under human review and is under
active development. The verified list above is the current stable surface;
everything else may change without notice.

## FAQ

**Do I need a BIOS?**
No. OpenBIOS is staged and used by default. A retail BIOS is optional and
never distributed.

**Can I use an ISO?**
Yes, but it is normalized to MODE2/2352, ECC is zeroed and audio tracks are
lost. Use CHD or CUE+BIN for a faithful dump.

**Why does it compile?**
The recompiled game code is a derivative of your own disc. Distributing it
would be distributing the game's code. The build happens on your machine.

**Where are the saves?**
`build/saves/` by default. Use `--memcard-dir` for an isolated directory.

**Why is there no launcher?**
`run.sh` passes `--no-launcher` for a direct start. The framework's launcher
exists but is not part of the verified flow in this cut. You can launch
`build/Armored_Core_Recompiled --launcher` manually for settings.

**Should I use ENHANCED?**
No, unless you are testing. `REFERENCE` is the default and the verified
profile.

**What performance should I expect?**
No guarantee. Headless frame counts are not a gameplay metric, and parity is
pending.

**Can I share my build?**
No. `generated/` and the built binary contain a translation of the game;
share the source repo and let each user build from their own dump.

**How do I report a bug?**
Use the issue template. Include commit, submodules, OS, command, phase, exact
error and a reviewed run report. Never attach the disc, BIOS, saves or
`generated/`.
