# Unicode Symbols for Switchblade

Offline Unicode 17.0 fuzzy search plugin written in Blood for [Switchblade](https://github.com/anomalyco/switchblade) (`schema = 2`, `plugin_abi = 1`). One `plugin.wasm` runs on macOS, Linux, and Windows.

## Install

Install from the latest GitHub release. Requires Switchblade 0.1.19 or newer for plugin keyboard shortcuts and section headers.

```sh
switchblade ext install github:bojanstef/switchblade-unicode
```

On macOS, if `switchblade` is not on your `PATH`, run the app binary directly:

```sh
/Applications/Switchblade.app/Contents/MacOS/switchblade ext install github:bojanstef/switchblade-unicode
```

## What it does

The plugin indexes all 40,510 Unicode 17.0 characters across 346 blocks, with a 5,811-character Common subset prioritized by default. Press `⌘D` to switch between All Unicode 17 and Common.

All lookup tables (2.34 MiB: 18,244 sorted words, 163,804 pre-ranked postings, 32-bit character masks, and 2,004 HTML entities) compile into `.rodata` inside `plugin.wasm`, so startup requires no parsing. Queries run inside Switchblade's fuel-metered `bwasm` interpreter at roughly 0.9 ms on average, and direct lookups take around 0.04 ms.

Supported queries:

- Names and prefixes: `arrow`, `right arrow`, `lambda`, `emdash`, `bitcoin`, `superscript 2`
- Typos, transpositions, and abbreviations: `arow`, `arorw`, `infinty`, `chekc`, `lmbda`, `rght arw`, `dblarr`, `heoglyph`
- Compound words without spaces: `rightarrow`, `leftarrow`, `checkmark`, `leftrightarrow`
- Code points: `U+2192`, `0x2318`, `\u03bb`, `2192`, `&#8594;`
- HTML entities: `&rarr;`, `&mdash;`, `rarr`
- Literal characters: paste `→`, `⌘`, or `λ` to inspect its code point, escapes, and block
- Operator shorthands: `->`, `<-`, `<->`, `=>`, `<=>`, `!=`, `<=`, `>=`, `~=`, `+-`, `---`, `...`, `(c)`, `(r)`, `(tm)`
- Unicode blocks: `braille`, `box drawing`, `chess`, `currency`, `greek`

The split detail pane shows the symbol, official and Unicode 1.0 names, code point, decimal value, block, Unicode version, HTML entity, UTF-8 hex, UTF-16 escape (including surrogate pairs), CSS escape, mirrored counterpart, and aliases.

You can also search inline from Switchblade Root by typing `u <query>`, `uni <query>`, `sym <query>`, `U+<hex>`, or `&<entity>;`. Pinned favorites (`⌘P`) and recently used characters save to `plugin.Store` and rank higher in future searches.

## Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| `↵` | Paste character into frontmost app |
| `⌘C` | Copy character to clipboard |
| `⇧⌘C` | Copy code point (`U+2192`) |
| `⇧⌘H` | Copy HTML entity (`&rarr;` or `&#8594;`) |
| `⇧⌘U` | Copy UTF-16 escape (`\u2192`) |
| `⌘P` | Pin or unpin favorite |
| `⌘D` | Toggle scope between All Unicode 17 (40,510) and Common (5,811) |
| `⌘K` | Open all actions (CSS escape, UTF-8 hex, official name, clear recents) |

## Permissions

The manifest requests three permissions, with no network or shell access:

- `clipboard = "write"`: copy and paste characters and escapes
- `store = true`: save favorites, recently used characters, and the active scope toggle
- `notify = true`: show confirmation toasts

## Build and test from source

Building requires `wasm-ld` (detected automatically from `PATH` or Rust's `rustup` toolchain) and a local checkout of [anomalyco/switchblade](https://github.com/anomalyco/switchblade) with its pinned Blood toolchain (`./scripts/install-toolchain.sh`). If that checkout is not at `../switchblade`, set `SWITCHBLADE_REPO`.

```sh
# Build plugin.wasm from the checked-in Blood sources (including data.blood)
./scripts/build.sh

# Validate and install locally
switchblade ext install . --yes

# Run deterministic model-based tests with tear (drives bwasm + plugin.host)
bun install
./scripts/test-tear.sh --runs 200

# Optional: regenerate data.blood from Unicode JSON datasets
python3 scripts/gen_data.py --assets-dir /path/to/unicode-json --out data.blood
```

## License

[MIT](LICENSE)
