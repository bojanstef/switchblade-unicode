# Unicode Symbols for Switchblade

High-performance, 100% offline **Unicode 17.0** fuzzy search plugin written in **Blood** for [Switchblade](https://github.com/anomalyco/switchblade) (`schema = 2`, `plugin_abi = 1`). One `plugin.wasm` runs on macOS, Linux, and Windows.

## Install

Install directly from the latest GitHub Release (requires Switchblade **0.1.19+** for keyboard shortcuts and section headers):

```sh
switchblade ext install github:bojanstef/switchblade-unicode
```

On macOS, if `switchblade` is not on your `PATH`:

```sh
/Applications/Switchblade.app/Contents/MacOS/switchblade ext install github:bojanstef/switchblade-unicode
```

## Features

- **All 40,510 Unicode 17.0 characters** across 346 blocks, with a 5,811-character Common priority ranking and a `⌘D` scope toggle between All Unicode 17 and Common.
- **Zero-startup-parsing static index**: 2.34 MiB of packed `.rodata` tables (18,244-word sorted inverted index, 163,804 pre-ranked postings, 32-bit character presence masks, 2,004 HTML entities) compiled directly into `plugin.wasm`.
- **Sub-millisecond average search** inside Switchblade's fuel-metered `bwasm` interpreter (~0.9 ms avg query, ~0.04 ms direct lookups).
- **Rich query support**:
  - **Names & prefixes**: `arrow`, `right arrow`, `lambda`, `emdash`, `bitcoin`, `superscript 2`
  - **Typos, transpositions & abbreviations**: `arow`, `arorw`, `infinty`, `chekc`, `lmbda`, `rght arw`, `dblarr`, `heoglyph`
  - **Compound words without spaces**: `rightarrow`, `leftarrow`, `checkmark`, `leftrightarrow`
  - **Code points**: `U+2192`, `0x2318`, `\u03bb`, `2192`, `&#8594;`
  - **HTML entities**: `&rarr;`, `&mdash;`, `rarr`
  - **Literal characters**: paste `→`, `⌘`, `λ` to inspect its code point, UTF-8/UTF-16/CSS/HTML escapes, and block
  - **Operator shorthands**: `->`, `<-`, `<->`, `=>`, `<=>`, `!=`, `<=`, `>=`, `~=`, `+-`, `---`, `...`, `(c)`, `(r)`, `(tm)`
  - **Unicode blocks**: `braille`, `box drawing`, `chess`, `currency`, `greek`
- **Split Detail Pane**: displays the symbol, official & Unicode 1.0 names, code point, decimal, block, Unicode version, HTML entity, UTF-8 hex, UTF-16 escape (including surrogate pairs), CSS escape, mirrored counterpart, and aliases.
- **Inline Root Search**: type `u <query>`, `uni <query>`, `sym <query>`, `U+<hex>`, or `&<entity>;` directly in Switchblade Root search.
- **Persistent Favorites & Recents**: pinned favorites (`⌘P`) and recently used symbols persisted via `plugin.Store` and boosted in ranking.

## Keyboard Shortcuts

| Shortcut | Action |
| --- | --- |
| `↵` | Paste character into frontmost app |
| `⌘C` | Copy character to clipboard |
| `⇧⌘C` | Copy code point (`U+2192`) |
| `⇧⌘H` | Copy HTML entity (`&rarr;` / `&#8594;`) |
| `⇧⌘U` | Copy UTF-16 escape (`\u2192`) |
| `⌘P` | Pin / unpin favorite |
| `⌘D` | Toggle scope: All Unicode 17 (40,510) vs Common (5,811) |
| `⌘K` | All actions (CSS escape, UTF-8 hex, official name, clear recents) |

## Permissions

- `clipboard = "write"` — copy and paste characters and escapes
- `store = true` — persist favorites, recently used symbols, and scope toggle
- `notify = true` — confirmation toasts
- **No network access, no shell access, no secrets.**

## Build & Test from Source

Building requires `wasm-ld` (auto-detected from `PATH` or Rust's `rustup` toolchain) and a checkout of [`anomalyco/switchblade`](https://github.com/anomalyco/switchblade) with its pinned Blood toolchain (`./scripts/install-toolchain.sh`). Set `SWITCHBLADE_REPO` if the checkout is not at `../switchblade`.

```sh
# Build plugin.wasm from the checked-in Blood sources (including data.blood)
./scripts/build.sh

# Validate & install locally
switchblade ext install . --yes

# Run deterministic model-based tests with tear (drives real bwasm + plugin.host)
bun install
./scripts/test-tear.sh --runs 200

# Optional: regenerate data.blood from Unicode JSON datasets
python3 scripts/gen_data.py --assets-dir /path/to/unicode-json --out data.blood
```

## License

[MIT](LICENSE)
