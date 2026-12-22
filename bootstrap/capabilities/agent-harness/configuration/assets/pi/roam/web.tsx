import {
  type Context,
  defineFacet,
  idOf,
  lastName,
  type SessionId,
  type ThingId,
  Translations,
} from "@earendil-works/pi-roam/v1";
import { Vcs } from "@earendil-works/pi-roam/v1/vcs";
import {
  BuildIcon,
  Components,
  componentOf,
  type MakeProps,
  RowList,
  RowNote,
  thingPage,
  useAction,
  useHeld,
  useMakeState,
  useMe,
  useOverriddenStart,
  useThing,
  useThings,
} from "@earendil-works/pi-roam/v1/web";
import { PreferenceChoice } from "@earendil-works/pi-roam/v1/web/preferences";
import {
  type SessionLocation,
  useConversationLocation,
} from "@earendil-works/pi-roam/v1/web/sessions";
import {
  ComposerFooterView,
  type ComposerFooterViewProps,
} from "@earendil-works/pi-roam/v1/web/transcript";
import { type ComponentProps, isValidElement, useEffect, useEffectEvent, useState } from "react";
import { Budget, CodexKind, messages } from "./contract.ts";
import styles from "./footer.module.css";
import {
  type CodexSettings,
  DEFAULT_CODEX_SETTINGS,
  REASONING_SUMMARY_VALUES,
  VERBOSITY_VALUES,
} from "./request.ts";

export default defineFacet((_host, self) => {
  self.contribute(Translations, messages.translations);
  thingPage(self, CodexKind, {
    title: messages.message("title"),
    icon: BuildIcon,
    views: [],
    configuration: true,
    hiddenLine: messages.message("hidden"),
    make: { component: Make },
    settings: {
      read: ["codex"],
      component: ({ held, readOnly }) => {
        const save = held.can.edit?.save;
        return readOnly || !save ? (
          <RowNote>{summary(held.data.codex)}</RowNote>
        ) : (
          <Choices codex={held.data.codex} save={save} />
        );
      },
    },
  });
  self.contribute(Components, [componentOf(ComposerFooterView, PilotFooter, { replaces: true })]);
});

type Props = MakeProps<{ codex?: CodexSettings }>;
function Make(props: Props) {
  return props.overrides ? (
    <Override {...props} thing={props.overrides} />
  ) : (
    <Draft {...props} start={DEFAULT_CODEX_SETTINGS} />
  );
}
function Override({ thing, ...props }: Props & { thing: ThingId }) {
  const { start } = useOverriddenStart(
    CodexKind,
    props.workspace,
    thing,
    ["codex"],
    (data) => data.codex,
    DEFAULT_CODEX_SETTINGS,
  );
  return start ? <Draft {...props} start={start} /> : null;
}
function Draft({ start, blocked, onState, prefill }: Props & { start: CodexSettings }) {
  const [codex, set] = useState(prefill?.codex ?? start);
  useMakeState(onState, () => ({ kind: "ready", input: { codex } }), [codex]);
  return (
    <div inert={blocked}>
      <Choices codex={codex} save={async (next) => set(next)} />
    </div>
  );
}

function options<T extends string>(values: readonly T[]) {
  return values.map((value) => ({ value, label: value[0].toUpperCase() + value.slice(1) }));
}

function Choices({
  codex,
  save,
}: {
  codex: CodexSettings;
  save: (next: CodexSettings, ctx: Context) => Promise<unknown>;
}) {
  return (
    <RowList>
      <PreferenceChoice<string>
        label="Service tier"
        description="Priority may cost more. Changes apply to the next request."
        value={codex.fast ? "priority" : "standard"}
        options={options(["standard", "priority"])}
        onPick={async (tier, ctx) => {
          await save({ ...codex, fast: tier === "priority" }, ctx);
        }}
      />
      <PreferenceChoice<typeof codex.verbosity>
        label="Verbosity"
        description="How much detail to include in the answer."
        value={codex.verbosity}
        options={options(VERBOSITY_VALUES)}
        onPick={async (verbosity, ctx) => {
          await save({ ...codex, verbosity }, ctx);
        }}
      />
      <PreferenceChoice<typeof codex.reasoningSummary>
        label="Reasoning summary"
        description="For requests that use reasoning."
        value={codex.reasoningSummary}
        options={options(REASONING_SUMMARY_VALUES)}
        onPick={async (reasoningSummary, ctx) => {
          await save({ ...codex, reasoningSummary }, ctx);
        }}
      />
    </RowList>
  );
}

function summary({ fast, verbosity, reasoningSummary }: CodexSettings) {
  return `${fast ? "priority" : "standard"} · ${verbosity} detail · summary ${reasoningSummary}`;
}
function CodexStatus({ session }: { session: SessionId }) {
  const list = useThings(session, { kind: CodexKind });
  const row = list.kind === "ready" ? list.rows.findLast((item) => !item.hidden) : undefined;
  const hold = useThing(CodexKind, session, row && idOf(CodexKind, row), ["codex"]);
  if (hold.kind !== "ready") return null;
  const codex = hold.held.data.codex;
  return (
    <span className={styles.codex} title={summary(codex)}>
      Codex{codex.fast ? " ⚡" : ""}
    </span>
  );
}

type Location = ComponentProps<typeof SessionLocation>;

function PilotFooter(props: ComposerFooterViewProps) {
  const { BuiltIn, location } = props;
  // The footer token passes the conversation on its SessionLocation element.
  if (!isValidElement<Location>(location) || !location.props.session) return <BuiltIn {...props} />;
  const { session, conversation } = location.props;
  return (
    <BuiltIn
      {...props}
      figures={
        <>
          {props.figures}
          <span className={styles.figures}>
            <Workspace session={session} conversation={conversation} />
            <CodexStatus session={session} />
            <Spend />
          </span>
        </>
      }
    />
  );
}

function Spend() {
  const me = useMe();
  const hold = useHeld(Budget, me?.kind === "person" && me.owner ? {} : undefined, []);
  const held = hold.kind === "ready" ? hold.held : undefined;
  const action = useAction(held);
  const [budget, setBudget] = useState<{ label: string; detail: string }>();
  const refresh = useEffectEvent(async () => {
    if (!held) return;
    const result = await action.overlap((ctx) => held.plain.budget(ctx));
    if (result.kind === "done") setBudget(result.value);
  });
  useEffect(() => {
    if (!held) return;
    void refresh();
    const timer = setInterval(refresh, 300000);
    return () => clearInterval(timer);
  }, [held?.plain]);
  return held && budget?.label ? (
    <span title={budget.detail}>
      <span className={styles.label}>Budget </span>
      {budget.label}
    </span>
  ) : null;
}

function Workspace({ session, conversation }: Location) {
  const location = useConversationLocation(session, conversation);
  const at = location.kind === "ready" ? location.chosen : null;
  const hold = useHeld(Vcs, { session }, []);
  const held = hold.kind === "ready" ? hold.held : undefined;
  const action = useAction(held);
  const [branch, setBranch] = useState("");
  const refresh = useEffectEvent(async () => {
    if (!held || !at) return;
    const result = await action.overlap((ctx) => held.plain.stack({ at }, ctx));
    setBranch(
      result.kind === "done" && result.value.kind === "repository" ? result.value.stack.branch : "",
    );
  });
  useEffect(() => {
    if (!held || !at) return;
    void refresh();
    const timer = setInterval(refresh, 30000);
    return () => clearInterval(timer);
  }, [held?.plain, at]);
  return (
    at && (
      <span className={styles.branch} title={branch ? `${at.folder} / ${branch}` : at.folder}>
        {branch || lastName(at.folder) || at.folder}
      </span>
    )
  );
}
