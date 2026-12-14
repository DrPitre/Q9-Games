# Third-party notices

The [root MIT license](LICENSE) applies to original Q9-Games contributions.
It does not grant rights to third-party code, stories, artwork, sound or
other resources downloaded, supplied locally or generated from upstream files.

## Interpreters

- **MojoZork** by Ryan C. Gordon. The [vendored source](interpreters/zmachine/vendor/mojozork.c)
  identifies the Q9 changes. Keep the [zlib notice](interpreters/zmachine/vendor/LICENSE.txt)
  with the source.
- **Tiny AGI**. The [build adapter](interpreters/agi/upstream.py) fetches
  [the pinned upstream source](https://github.com/r1sc/tiny_agi/tree/ed89e6554ad9d967e2ec62a59069a221b3cf5a4d).
  The upstream core and its [patch](interpreters/agi/core.patch) are covered
  by [GPLv3](interpreters/agi/COPYING). See the [AGI guide](interpreters/agi/README.md)
  for build details. Preserve the GPL terms and provide corresponding source
  when distributing the combined interpreter.

## Game content and libraries

- **Adventure Department** by Joakim Riedel (Monotio). The build downloads
  the game separately. Include [its MIT notice](games/dept/LICENSE) with it.
- **Walk** by James Delaney, **Pyramid Solitaire** by Zack C. Sessions
  (ColorSystems), and **Kalah and Pigeon Plague** by M. J. Knudsen use
  external sources. See the pinned inputs for [Walk](games/walk/upstream.py),
  [Solitaire](games/solitaire/upstream.py) and [Kalah](games/kalah/upstream.py).
  Keep their original credits and follow each game's distribution terms.
- **CGFX and WildBits** inputs come from external projects. See
  [the CGFX build](demo/cgfx.py) and [the WildBits importer](wildbits.py).
- **Raaka-Tu, Infocom stories and Sierra games** are separate from the
  original games in this repository. The [story manifest](games/manifest.json)
  and [Sierra manifest](games/sierra.json) identify inputs by revision and
  checksum. A checksum verifies identity only. Use and share game files
  only where you have permission.

Generated disk images and archives can include content from several projects.
Review the contents and applicable notices before distributing them.
