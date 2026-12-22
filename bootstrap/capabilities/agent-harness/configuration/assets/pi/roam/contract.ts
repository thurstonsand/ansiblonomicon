import {
  admin,
  bool,
  editor,
  method,
  obj,
  oneOf,
  opt,
  Server,
  str,
  viewer,
} from "@earendil-works/pi-roam/v1";
import { pilot } from "./plugin.ts";
import { REASONING_SUMMARY_VALUES, VERBOSITY_VALUES } from "./request.ts";

export const Codex = obj({
  fast: bool(),
  verbosity: oneOf(...VERBOSITY_VALUES),
  reasoningSummary: oneOf(...REASONING_SUMMARY_VALUES),
});

export const messages = pilot.messages({
  en: {
    title: "Codex",
    read: "Read",
    edit: "Edit",
    hidden: "Responses API requests use provider defaults.",
  },
});
const edit = { people: editor, agents: admin } as const;
export const CodexKind = pilot.thing("codex", {
  version: 1,
  override: true,
  make: { atLeast: edit },
  input: obj({ codex: opt(Codex) }),
  seed: { name: "Codex", input: {} },
  ticks: {
    read: { label: messages.message("read"), gives: ["codex"], atLeast: viewer },
    edit: { label: messages.message("edit"), gives: ["read", "save"], atLeast: edit },
  },
  state: { codex: Codex },
  methods: { save: method(Codex) },
});

export const Budget = pilot.remote("budget", {
  version: 1,
  params: {},
  hostAddress: () => Server(),
  admission: obj({}),
  state: {},
  methods: { budget: method(undefined, obj({ label: str(), detail: str() })) },
});
