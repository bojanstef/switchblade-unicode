/**
 * Deterministic model-based test (`tear`) driving the compiled Blood WebAssembly plugin
 * (`plugin.wasm`) inside Switchblade's real `bwasm` + `plugin.host.PluginInstance` runtime
 * under strict production fuel (5M event / 2M view) and memory (16 MiB) budgets.
 */

import path from "node:path";
import { assert, choice, expect, g, generated, host, test, type Choice } from "@anomaly/tear/mbt";

const ROOT = path.resolve(import.meta.dir, "..");
const BRIDGE_BIN = path.join(ROOT, ".build/tear-host/tear_bridge");
const WASM_PATH = path.join(ROOT, "plugin.wasm");

type EffectWire =
  | { kind: "paste"; text: string; hide: boolean }
  | { kind: "copy"; text: string }
  | { kind: "toast"; message: string }
  | { kind: "store_dirty" }
  | { kind: "close_panel" }
  | { kind: "other" };

interface ItemWire {
  id: string;
  title: string;
  subtitle: string;
  accessory: string;
  has_detail: boolean;
  meta_count: number;
  action_ids: string[];
}

interface SectionWire {
  title: string;
  items: ItemWire[];
}

interface ViewWire {
  kind: string;
  error: string;
  show_detail: boolean;
  view_actions: string[];
  sections: SectionWire[];
}

interface KvWire {
  recents: string;
  favorites: string;
  common_only: string;
}

interface BridgeReply {
  ok: boolean;
  trapped: boolean;
  trap_reason: string;
  effects: EffectWire[];
  view: ViewWire | null;
  kv: KvWire;
}

/** Curated queries covering every search path: exact, prefix, typo, transposition, compound, hex, HTML, literal, shorthand, block, broad. */
const CURATED_QUERIES = [
  "",
  "arrow",
  "right arrow",
  "arr",
  "lambda",
  "cmd",
  "check",
  "emdash",
  "euro",
  "bitcoin",
  "infinity",
  "approx",
  "arow",
  "arorw",
  "infinty",
  "lmbda",
  "rght arw",
  "chekc",
  "dblarr",
  "rightarrow",
  "checkmark",
  "U+2192",
  "0x2318",
  "\\u03bb",
  "2192",
  "&#8594;",
  "&rarr;",
  "&mdash;",
  "rarr",
  "→",
  "⌘",
  "->",
  "!=",
  "<=",
  "---",
  "...",
  "braille",
  "box drawing",
  "chess",
  "currency",
  "greek",
  "hieroglyph",
  "heoglyph",
  "nbsp",
  "zwsp",
  "a",
  "sign",
  "zzznomatch",
] as const;

/** Queries whose #1 result MUST match a specific Unicode code point header in subtitle (`U+XXXX`). */
const EXACT_TOP1: Record<string, string> = {
  "U+2192": "U+2192",
  "0x2318": "U+2318",
  "\\u03bb": "U+03BB",
  "2192": "U+2192",
  "&#8594;": "U+2192",
  "&rarr;": "U+2192",
  "&mdash;": "U+2014",
  "→": "U+2192",
  "⌘": "U+2318",
  "->": "U+2192",
  "!=": "U+2260",
  "<=": "U+2264",
  "---": "U+2014",
  "...": "U+2026",
  cmd: "U+2318",
  lambda: "U+03BB",
  emdash: "U+2014",
  bitcoin: "U+20BF",
  euro: "U+20AC",
  infinity: "U+221E",
  infinty: "U+221E",
  lmbda: "U+03BB",
  nbsp: "U+00A0",
  zwsp: "U+200B",
};

type Act =
  | { op: "Query"; text: string }
  | { op: "Select"; id: string }
  | {
      op: "Action";
      id:
        | "paste"
        | "copy"
        | "copy_cp"
        | "copy_html"
        | "copy_utf16"
        | "copy_css"
        | "toggle_fav"
        | "toggle_scope"
        | "clear_recents";
      itemId: string;
    }
  | { op: "Reopen" };

interface Snap {
  query: string;
  selectedId: string;
  trapped: boolean;
  trapReason: string;
  view: ViewWire | null;
  kv: KvWire;
  flatItems: ItemWire[];
}

interface State {
  query: string;
  selectedId: string;
  favorites: number[];
  recents: number[];
  commonOnly: boolean;
}

function parseCpList(raw: string): number[] {
  if (!raw.trim()) return [];
  return raw
    .split(",")
    .map((s) => s.trim())
    .filter((s) => s.length > 0)
    .map((s) => Number(s));
}

function extractSubtitleCp(subtitle: string): number | null {
  const m = /U\+([0-9A-F]{4,6})/.exec(subtitle);
  return m ? Number.parseInt(m[1], 16) : null;
}

function flattenView(view: ViewWire | null): ItemWire[] {
  if (!view) return [];
  const out: ItemWire[] = [];
  for (const sec of view.sections) {
    for (const it of sec.items) out.push(it);
  }
  return out;
}

/** Warm single-process JSON-lines client wrapping the compiled Blood `tear_bridge`. */
class WarmBridge {
  private proc: ReturnType<typeof Bun.spawn> | null = null;
  private reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  private decoder = new TextDecoder();
  private buf = "";

  private ensureStarted(): void {
    if (this.proc) return;
    this.proc = Bun.spawn([BRIDGE_BIN, WASM_PATH], {
      stdin: "pipe",
      stdout: "pipe",
      stderr: "inherit",
    });
    this.reader = (this.proc.stdout as ReadableStream<Uint8Array>).getReader();
  }

  async rpc(req: Record<string, unknown>): Promise<BridgeReply> {
    this.ensureStarted();
    const line = JSON.stringify(req) + "\n";
    const stdin = this.proc!.stdin as { write(s: string): number; flush?(): void };
    stdin.write(line);
    if (typeof stdin.flush === "function") stdin.flush();

    while (true) {
      const nl = this.buf.indexOf("\n");
      if (nl !== -1) {
        const raw = this.buf.slice(0, nl);
        this.buf = this.buf.slice(nl + 1);
        return JSON.parse(raw) as BridgeReply;
      }
      const chunk = await this.reader!.read();
      if (chunk.done) {
        throw new Error("tear_bridge exited unexpectedly before replying");
      }
      this.buf += this.decoder.decode(chunk.value, { stream: true });
    }
  }
}

const sharedBridge = new WarmBridge();

class UnicodePluginSession {
  private stepClock = 1_767_225_600_000;
  public snap: Snap = {
    query: "",
    selectedId: "",
    trapped: false,
    trapReason: "",
    view: null,
    kv: { recents: "", favorites: "", common_only: "" },
    flatItems: [],
  };

  async open(resetKv: boolean): Promise<BridgeReply> {
    this.stepClock += 100;
    const reply = await sharedBridge.rpc({
      op: "open",
      mode: "view",
      arg: "",
      reset_kv: resetKv,
      now_ms: this.stepClock,
    });
    this.snap = {
      query: "",
      selectedId: "",
      trapped: reply.trapped,
      trapReason: reply.trap_reason,
      view: reply.view,
      kv: reply.kv,
      flatItems: flattenView(reply.view),
    };
    return reply;
  }

  async apply(a: Act): Promise<BridgeReply> {
    this.stepClock += 100;
    let reply: BridgeReply;
    if (a.op === "Query") {
      reply = await sharedBridge.rpc({
        op: "query",
        text: a.text,
        composing: false,
        now_ms: this.stepClock,
      });
      this.snap = {
        query: a.text.trim(),
        selectedId: "",
        trapped: reply.trapped,
        trapReason: reply.trap_reason,
        view: reply.view,
        kv: reply.kv,
        flatItems: flattenView(reply.view),
      };
      return reply;
    }
    if (a.op === "Select") {
      reply = await sharedBridge.rpc({
        op: "select",
        id: a.id,
        now_ms: this.stepClock,
      });
      this.snap = {
        ...this.snap,
        selectedId: a.id,
        trapped: reply.trapped,
        trapReason: reply.trap_reason,
        view: reply.view,
        kv: reply.kv,
        flatItems: flattenView(reply.view),
      };
      return reply;
    }
    if (a.op === "Action") {
      reply = await sharedBridge.rpc({
        op: "action",
        id: a.id,
        item_id: a.itemId,
        now_ms: this.stepClock,
      });
      this.snap = {
        ...this.snap,
        trapped: reply.trapped,
        trapReason: reply.trap_reason,
        view: reply.view,
        kv: reply.kv,
        flatItems: flattenView(reply.view),
      };
      return reply;
    }
    // Reopen: close and re-spawn with persisted PluginKv (`reset_kv: false`).
    return this.open(false);
  }

  async close(): Promise<void> {
    await sharedBridge.rpc({ op: "close" });
  }
}

const pluginHost = host<UnicodePluginSession, Act, BridgeReply, Snap>({
  async open() {
    const sess = new UnicodePluginSession();
    await sess.open(true);
    return sess;
  },
  act: (sess, a) => sess.apply(a),
  observe: (sess) => sess.snap,
  close: (sess) => sess.close(),
});

export default test<Act, State, { plugin: typeof pluginHost }>({
  id: "unicode-symbols-wasm",
  description: "Blood Unicode 17 WASM plugin under strict bwasm fuel limits, fuzzy search, selection, and KV persistence",
  maxSteps: 16,
  hosts: { plugin: pluginHost },

  state: () => ({
    query: "",
    selectedId: "",
    favorites: [],
    recents: [],
    commonOnly: false,
  }),

  choices(w): Choice<Act>[] {
    const snap = w.snapshots.plugin;
    const out: Choice<Act>[] = [
      generated("curated_query", g.object({ op: "Query", text: g.element(CURATED_QUERIES) }), 6),
      generated(
        "fuzz_ascii_query",
        g.object({ op: "Query", text: g.asciiPrintable({ minLen: 1, maxLen: 20 }) }),
        2,
      ),
      generated(
        "fuzz_unicode_query",
        g.object({ op: "Query", text: g.string({ minLen: 1, maxLen: 14, charset: "unicode" }) }),
        1,
      ),
      choice<Act>({ op: "Action", id: "toggle_scope", itemId: "" }, 2),
      choice<Act>({ op: "Reopen" }, 2),
    ];

    if (snap.flatItems.length > 0) {
      const first = snap.flatItems[0];
      const alt = snap.flatItems[Math.min(2, snap.flatItems.length - 1)];
      if (snap.flatItems.length > 1) {
        out.push(choice<Act>({ op: "Select", id: alt.id }, 3));
      }
      const activeId = snap.selectedId && snap.flatItems.some((it) => it.id === snap.selectedId)
        ? snap.selectedId
        : first.id;
      out.push(choice<Act>({ op: "Action", id: "paste", itemId: activeId }, 3));
      out.push(choice<Act>({ op: "Action", id: "copy", itemId: activeId }, 2));
      out.push(choice<Act>({ op: "Action", id: "copy_cp", itemId: activeId }, 1));
      out.push(choice<Act>({ op: "Action", id: "copy_html", itemId: activeId }, 1));
      out.push(choice<Act>({ op: "Action", id: "copy_utf16", itemId: activeId }, 1));
      out.push(choice<Act>({ op: "Action", id: "copy_css", itemId: activeId }, 1));
      out.push(choice<Act>({ op: "Action", id: "toggle_fav", itemId: activeId }, 3));
    }

    if (w.state.recents.length > 0) {
      out.push(choice<Act>({ op: "Action", id: "clear_recents", itemId: "" }, 1));
    }

    return out;
  },

  act(w, a) {
    const snap = w.snapshots.plugin;
    if (a.op === "Query") {
      w.state.query = a.text.trim();
      w.state.selectedId = "";
    } else if (a.op === "Select") {
      w.state.selectedId = a.id;
    } else if (a.op === "Reopen") {
      w.state.query = "";
      w.state.selectedId = "";
    } else if (a.op === "Action") {
      if (a.id === "toggle_scope") {
        w.state.commonOnly = !w.state.commonOnly;
      } else if (a.id === "clear_recents") {
        w.state.recents = [];
      } else {
        const target = snap.flatItems.find((it) => it.id === a.itemId);
        const cp = target ? extractSubtitleCp(target.subtitle) : null;
        if (cp !== null) {
          if (a.id === "paste" || a.id === "copy") {
            w.state.recents = [cp, ...w.state.recents.filter((c) => c !== cp)].slice(0, 16);
          } else if (a.id === "toggle_fav") {
            if (w.state.favorites.includes(cp)) {
              w.state.favorites = w.state.favorites.filter((c) => c !== cp);
            } else {
              w.state.favorites = [cp, ...w.state.favorites.filter((c) => c !== cp)].slice(0, 48);
            }
          }
        }
      }
    }
    w.hosts.plugin.send(a);
  },

  reply(_w, sent, rawReply) {
    const reply = rawReply as BridgeReply;
    assert(!reply.trapped, "no-trap", `WASM trapped: ${reply.trap_reason}`);
    assert(reply.ok, "reply-ok", `bridge error: ${reply.trap_reason}`);

    const a = sent.action;
    if (a.op === "Action") {
      if (a.id === "paste") {
        const pasteEff = reply.effects.find((e) => e.kind === "paste");
        assert(
          pasteEff !== undefined && pasteEff.kind === "paste" && pasteEff.text.length > 0,
          "paste-emits-clip",
          "paste action must emit non-empty ClipPaste effect",
        );
      } else if (
        a.id === "copy" ||
        a.id === "copy_cp" ||
        a.id === "copy_html" ||
        a.id === "copy_utf16" ||
        a.id === "copy_css"
      ) {
        const copyEff = reply.effects.find((e) => e.kind === "copy");
        assert(
          copyEff !== undefined && copyEff.kind === "copy" && copyEff.text.length > 0,
          "copy-emits-clip",
          `${a.id} action must emit non-empty ClipWrite effect`,
        );
        if (a.id === "copy_cp" && copyEff && copyEff.kind === "copy") {
          assert(copyEff.text.startsWith("U+"), "copy-cp-format", `bad codepoint: ${copyEff.text}`);
        }
        if (a.id === "copy_utf16" && copyEff && copyEff.kind === "copy") {
          assert(copyEff.text.startsWith("\\u"), "copy-utf16-format", `bad utf16: ${copyEff.text}`);
        }
        if (a.id === "copy_css" && copyEff && copyEff.kind === "copy") {
          assert(copyEff.text.startsWith("\\"), "copy-css-format", `bad css: ${copyEff.text}`);
        }
      }
    }
  },

  check(w) {
    const snap = w.snapshots.plugin;
    assert(!snap.trapped, "no-trap-snapshot", `WASM trapped: ${snap.trapReason}`);
    assert(snap.view !== null, "view-present", "rendered view must not be null");
    const view = snap.view!;
    expect(view.error, "no-plugin-error").toEqual("");
    expect(view.show_detail, "split-detail-enabled").toEqual(true);

    // 1. Every displayed item ID is unique across all sections (no duplicates across Favorites/Recents/Popular or hits).
    const seenIds = new Set<string>();
    let detailedCount = 0;
    let detailedId = "";
    for (const it of snap.flatItems) {
      assert(!seenIds.has(it.id), "unique-item-ids", `duplicate item id ${it.id} (${it.title})`);
      seenIds.add(it.id);
      assert(it.title.length > 0, "non-empty-title", `empty title for id ${it.id}`);
      assert(it.subtitle.includes("U+"), "subtitle-has-codepoint", `missing U+ in subtitle: ${it.subtitle}`);
      if (it.has_detail) {
        detailedCount += 1;
        detailedId = it.id;
        assert(it.meta_count >= 6, "detail-has-metadata", `selected item ${it.id} only has ${it.meta_count} meta rows`);
        assert(it.action_ids.length >= 9, "detail-has-full-actions", `selected item ${it.id} missing actions`);
      } else {
        expect(it.meta_count, "unselected-no-metadata").toEqual(0);
      }
    }

    // 2. Lazy split-pane detail invariant: exactly 1 selected row carries heavy detail/metadata/actions.
    if (snap.flatItems.length > 0) {
      expect(detailedCount, "exactly-one-detailed-row").toEqual(1);
      const expectedActive =
        w.state.selectedId && seenIds.has(w.state.selectedId)
          ? w.state.selectedId
          : snap.flatItems[0].id;
      expect(detailedId, "active-row-owns-detail").toEqual(expectedActive);
    }

    // 3. Exact lookup accuracy: deterministic #1 rank for direct code points, entities, shorthands, literals, and curated aliases.
    const expectedCp = EXACT_TOP1[w.state.query];
    if (expectedCp) {
      assert(
        snap.flatItems.length > 0 && snap.flatItems[0].subtitle.includes(expectedCp),
        "exact-top1-accuracy",
        `query "${w.state.query}" expected #1=${expectedCp}, got ${snap.flatItems[0]?.subtitle ?? "<empty>"}`,
      );
    }

    // 4. Scope toggle reflected accurately in persisted KV and section header.
    const kvCommonOnly = snap.kv.common_only === "1";
    expect(kvCommonOnly, "kv-common-only-matches").toEqual(w.state.commonOnly);
    if (view.sections.length > 0) {
      const lastHeader = view.sections[view.sections.length - 1].title;
      if (lastHeader.includes("·")) {
        const expectedTag = w.state.commonOnly ? "Common · 5,811" : "Unicode 17 · 40,510";
        assert(
          lastHeader.includes(expectedTag),
          "scope-header-matches",
          `expected header "${lastHeader}" to include "${expectedTag}"`,
        );
      }
    }

    // 5. Persisted KV favorites & recents match model state (including across Reopen).
    const kvFavs = parseCpList(snap.kv.favorites);
    const kvRecs = parseCpList(snap.kv.recents);
    expect(kvFavs, "kv-favorites-match").toEqual(w.state.favorites);
    expect(kvRecs, "kv-recents-match").toEqual(w.state.recents);
    expect(new Set(kvFavs).size, "kv-favorites-unique").toEqual(kvFavs.length);
    expect(new Set(kvRecs).size, "kv-recents-unique").toEqual(kvRecs.length);
  },
});
