import {
  array,
  boolean,
  decodeJson,
  defineApp,
  defineProvider,
  json,
  mutation,
  number,
  object,
  query,
  router,
  secrets,
  string,
  type Infer,
  type Schema,
} from "apps";
import { always } from "apps/operations/approval";

const HOST = "pod153-mcp.thurstons.house";
const BASE = `https://${HOST}`;

const beeper = defineProvider({
  name: "Beeper on pod153",
  hosts: [HOST],
  auth: {
    token: secrets({
      label: "Cloudflare Access service token and Beeper Desktop API token",
      fields: object({
        cf_access_client_id: string({ minLength: 1 }),
        cf_access_client_secret: string({ minLength: 1 }),
        beeper_token: string({ minLength: 1 }),
      }),
    }),
  },
  async health({ account, fetch, signal }) {
    await decodeJson(
      await fetch(`${BASE}/v1/accounts`, { headers: headersFor(account.fields), signal }),
      array(object({ accountID: string() })),
    );
  },
});

type Fields = { cf_access_client_id: string; cf_access_client_secret: string; beeper_token: string };

function headersFor(fields: Fields): Record<string, string> {
  return {
    "CF-Access-Client-Id": fields.cf_access_client_id,
    "CF-Access-Client-Secret": fields.cf_access_client_secret,
    Authorization: `Bearer ${fields.beeper_token}`,
  };
}

// Beeper Desktop names only the networks Beeper hosts; a self-hosted bridge has no name of its own.
const SELF_HOSTED_NETWORKS: Record<string, string> = { "sh-imsgbus": "iMessage" };

const Account = object({
  accountID: string(),
  network: string().optional(),
  bridge: object({ id: string() }),
});

const User = object({
  id: string(),
  fullName: string().optional(),
  phoneNumber: string().optional(),
  email: string().optional(),
  username: string().optional(),
  isSelf: boolean().optional(),
});

const Chat = object({
  id: string(),
  accountID: string(),
  title: string(),
  type: string(),
  participants: object({ items: array(User), total: number().optional() }),
  lastActivity: string().optional(),
  unreadCount: number(),
  isArchived: boolean().optional(),
  isMuted: boolean().optional(),
  isPinned: boolean().optional(),
  isLowPriority: boolean().optional(),
  isReadOnly: boolean().optional(),
  // A merged chat is one person's chats across networks; its members never appear in a search.
  merge: object({ chatIDs: array(string()) }).optional(),
});

const Attachment = object({
  type: string(),
  mimeType: string().optional(),
  fileName: string().optional(),
  duration: number().optional(),
  isVoiceNote: boolean().optional(),
  isSticker: boolean().optional(),
  isGif: boolean().optional(),
  transcription: object({ transcription: string() }).optional(),
});

const Message = object({
  id: string(),
  chatID: string(),
  senderID: string(),
  senderName: string().optional(),
  timestamp: string(),
  type: string().optional(),
  text: string().optional(),
  isSender: boolean().optional(),
  isHidden: boolean().optional(),
  isDeleted: boolean().optional(),
  isUnread: boolean().optional(),
  editedTimestamp: string().optional(),
  linkedMessageID: string().optional(),
  attachments: array(Attachment).optional(),
  reactions: array(object({ reactionKey: string(), participantID: string() })).optional(),
  links: array(object({ url: string(), title: string().optional() })).optional(),
});

// Cursors are null on an empty page, which string() refuses.
const Page = <T>(item: Schema<T, boolean>) =>
  object({ items: array(item), hasMore: boolean(), oldestCursor: json(), newestCursor: json() });

type ChatValue = Infer<typeof Chat>;
type MessageValue = Infer<typeof Message>;

function cursor(value: unknown): string | null {
  return typeof value === "string" ? value : null;
}

const NetworkName = string({ description: "A network's name, such as iMessage or WhatsApp." }).optional();
const OlderCursor = string({ description: 'The "older" cursor from the previous page.' }).optional();

export default defineApp({ app: { accounts: { beeper } } }, async ({ app }) => {
  const headers = headersFor(app.accounts.beeper.fields);

  type Call = { fetch: typeof fetch; signal: AbortSignal };
  async function api<T>(call: Call, path: string, schema: Schema<T, boolean>, init?: { method: string; body?: unknown }) {
    const response = await call.fetch(`${BASE}${path}`, {
      method: init?.method ?? "GET",
      headers: init?.body === undefined ? headers : { ...headers, "Content-Type": "application/json" },
      body: init?.body === undefined ? undefined : JSON.stringify(init.body),
      signal: call.signal,
    });
    return decodeJson(response, schema);
  }

  function path(...segments: string[]) {
    return segments.map(encodeURIComponent).join("/");
  }

  async function networks(call: Call) {
    const accounts = await api(call, "/v1/accounts", array(Account));
    return new Map(
      accounts.map((a) => [a.accountID, SELF_HOSTED_NETWORKS[a.bridge.id] ?? a.network ?? a.bridge.id]),
    );
  }

  async function accountIDs(call: Call, network: string) {
    const names = await networks(call);
    const ids = [...names].filter(([, name]) => name.toLowerCase() === network.toLowerCase()).map(([id]) => id);
    if (ids.length === 0) throw new Error(`No network named ${network}; networks: ${[...new Set(names.values())].join(", ")}`);
    return ids;
  }

  function person(user: Infer<typeof User>) {
    return {
      name: user.fullName ?? user.username ?? user.phoneNumber ?? user.email ?? user.id,
      ...(user.phoneNumber && { phone: user.phoneNumber }),
      ...(user.email && { email: user.email }),
      ...(user.username && { username: user.username }),
    };
  }

  function shapeChat(chat: ChatValue, names: Map<string, string>) {
    const others = chat.participants.items.filter((p) => !p.isSelf);
    return {
      id: chat.id,
      network: names.get(chat.accountID) ?? chat.accountID,
      title: chat.title,
      type: chat.type,
      ...(chat.type === "single" && others[0]
        ? { with: person(others[0]) }
        : {
            participants: others.map((p) => person(p).name),
            participant_count: chat.participants.total ?? chat.participants.items.length,
          }),
      last_activity: chat.lastActivity ?? null,
      unread: chat.unreadCount,
      ...(chat.isPinned && { pinned: true }),
      ...(chat.isMuted && { muted: true }),
      ...(chat.isLowPriority && { low_priority: true }),
      ...(chat.isArchived && { archived: true }),
      ...(chat.isReadOnly && { read_only: true }),
    };
  }

  // Beeper names only a chat's current participants, and gives anyone who has left as their Matrix id;
  // their Matrix profile still has their name.
  async function namesFor(call: Call, chats: readonly ChatValue[], messages: readonly MessageValue[]) {
    const names = new Map<string, string>(
      chats.flatMap((c) => c.participants.items.map((p) => [p.id, p.isSelf ? "me" : person(p).name] as const)),
    );
    const people = messages.flatMap((m) => [m.senderID, ...(m.reactions ?? []).map((r) => r.participantID)]);
    const unknown = [...new Set(people)].filter((id) => !names.has(id));
    await Promise.all(
      unknown.map(async (id) => {
        const response = await call.fetch(`${BASE}/_matrix/client/v3/profile/${encodeURIComponent(id)}`, {
          headers,
          signal: call.signal,
        });
        if (!response.ok) return;
        const profile = await decodeJson(response, object({ displayname: string().optional() }));
        if (profile.displayname) names.set(id, profile.displayname);
      }),
    );
    return names;
  }

  function shapeMessage(message: MessageValue, names: Map<string, string>) {
    return {
      id: message.id,
      from: message.isSender ? "me" : (names.get(message.senderID) ?? message.senderName ?? "unknown"),
      time: message.timestamp,
      ...(message.type && message.type !== "TEXT" && { type: message.type.toLowerCase() }),
      ...(message.text && { text: message.text }),
      ...(message.linkedMessageID && { reply_to: message.linkedMessageID }),
      ...(message.editedTimestamp && { edited: true }),
      ...(message.isDeleted && { deleted: true }),
      ...(message.isUnread && { unread: true }),
      ...(message.attachments?.length && {
        attachments: message.attachments.map((a, index) => ({
          index,
          kind: a.isVoiceNote ? "voice" : a.isSticker ? "sticker" : a.isGif ? "gif" : a.type,
          ...(a.fileName && { name: a.fileName }),
          ...(a.mimeType && { mime: a.mimeType }),
          ...(a.duration !== undefined && { seconds: a.duration }),
          ...(a.transcription && { transcription: a.transcription.transcription }),
        })),
      }),
      ...(message.reactions?.length && {
        reactions: message.reactions.map((r) => ({ emoji: r.reactionKey, by: names.get(r.participantID) ?? r.participantID })),
      }),
      ...(message.links?.length && {
        links: message.links.map((l) => ({ url: l.url, ...(l.title && { title: l.title }) })),
      }),
    };
  }

  // Tapbacks arrive as hidden events and show on the message they react to; membership changes
  // and other room notices carry no content type.
  function visible(message: MessageValue) {
    return !message.isHidden && message.type !== undefined;
  }

  async function chat(call: Call, id: string) {
    return api(call, `/v1/chats/${path(id)}`, Chat);
  }

  // A merged chat stands in for its members; list each member as the chat on its own network.
  async function expand(call: Call, chats: readonly ChatValue[]) {
    const expanded: ChatValue[] = [];
    for (const c of chats) {
      if (c.merge) expanded.push(...(await Promise.all(c.merge.chatIDs.map((id) => chat(call, id)))));
      else expanded.push(c);
    }
    return expanded;
  }

  // A page counts room notices too, so a chat's unread messages can reach back several pages.
  async function unreadMessages(call: Call, c: ChatValue) {
    const unread: MessageValue[] = [];
    let params = "";
    for (let pages = 0; pages < 5 && unread.length < c.unreadCount; pages++) {
      const page = await api(call, `/v1/chats/${path(c.id)}/messages${params}`, Page(Message));
      unread.push(...page.items.filter((m) => visible(m) && m.isUnread));
      const older = cursor(page.oldestCursor);
      if (!page.hasMore || !older) break;
      params = `?${new URLSearchParams({ cursor: older, direction: "before" })}`;
    }
    return unread.reverse();
  }

  const listChats = query(
    {
      description:
        "List chats, newest activity first. Without query, lists the inbox, which leaves out archived and low-priority chats. " +
        "A reaction counts as activity and shows on the message it reacts to.",
      input: object({
        query: string({ description: "A participant's name, or the chat's title with by_title." }).optional(),
        by_title: boolean().optional(),
        network: NetworkName,
        type: string({ description: '"single" or "group".' }).optional(),
        unread_only: boolean({ description: "Only chats with unread messages, each with those messages." }).optional(),
        include_low_priority: boolean().optional(),
        include_archived: boolean().optional(),
        limit: number({ description: "Default 20, max 100." }).optional(),
        older: OlderCursor,
      }),
    },
    async (call, input) => {
      const params = new URLSearchParams({ limit: String(Math.max(1, Math.min(input.limit ?? 20, 100))) });
      if (input.query) {
        params.set("query", input.query);
        params.set("scope", input.by_title ? "titles" : "participants");
      }
      if (input.type) params.set("type", input.type);
      if (input.unread_only) params.set("unreadOnly", "true");
      if (!input.include_low_priority && !input.include_archived && !input.query) params.set("inbox", "primary");
      if (input.older) {
        params.set("cursor", input.older);
        params.set("direction", "before");
      }
      if (input.network) for (const id of await accountIDs(call, input.network)) params.append("accountIDs", id);
      const [page, names] = await Promise.all([api(call, `/v1/chats/search?${params}`, Page(Chat)), networks(call)]);
      const chats = (await expand(call, page.items)).filter(
        (c) =>
          (!input.network || names.get(c.accountID)?.toLowerCase() === input.network.toLowerCase()) &&
          (!input.unread_only || c.unreadCount > 0) &&
          (input.include_archived || input.query || !c.isArchived) &&
          (input.include_low_priority || input.query || !c.isLowPriority),
      );
      const shaped = await Promise.all(
        chats.map(async (c) => {
          if (!input.unread_only) return shapeChat(c, names);
          const unread = await unreadMessages(call, c);
          const people = await namesFor(call, [c], unread);
          return { ...shapeChat(c, names), unread_messages: unread.map((m) => shapeMessage(m, people)) };
        }),
      );
      return { chats: shaped, older: page.hasMore ? cursor(page.oldestCursor) : null };
    },
  );

  const getMessages = query(
    {
      description:
        "Read a chat's latest messages, oldest to newest, with reactions, replies, attachments and voice note transcriptions.",
      input: object({ chat_id: string(), older: OlderCursor }),
    },
    async (call, input) => {
      const params = new URLSearchParams();
      if (input.older) {
        params.set("cursor", input.older);
        params.set("direction", "before");
      }
      const [c, page, names] = await Promise.all([
        chat(call, input.chat_id),
        api(call, `/v1/chats/${path(input.chat_id)}/messages?${params}`, Page(Message)),
        networks(call),
      ]);
      const messages = page.items.filter(visible).reverse();
      const people = await namesFor(call, [c], messages);
      return {
        chat: shapeChat(c, names),
        messages: messages.map((m) => shapeMessage(m, people)),
        older: page.hasMore ? cursor(page.oldestCursor) : null,
      };
    },
  );

  const searchMessages = query(
    {
      description: "Search messages across every chat, newest first.",
      input: object({
        query: string({
          description: "Matches all its words literally, so use the words the person would have written.",
        }).optional(),
        chat_id: string().optional(),
        network: NetworkName,
        from: string({ description: '"me" or "others".' }).optional(),
        after: string({ description: "An ISO 8601 time." }).optional(),
        before: string({ description: "An ISO 8601 time." }).optional(),
        media: array(string({ description: '"image", "video", "link", "file" or "any".' })).optional(),
        limit: number({ description: "Default and max 20." }).optional(),
        older: OlderCursor,
      }),
    },
    async (call, input) => {
      const params = new URLSearchParams({
        limit: String(Math.max(1, Math.min(input.limit ?? 20, 20))),
        excludeLowPriority: "false",
      });
      if (input.query) params.set("query", input.query);
      if (input.chat_id) params.append("chatIDs", input.chat_id);
      if (input.network) for (const id of await accountIDs(call, input.network)) params.append("accountIDs", id);
      if (input.from) params.set("sender", input.from);
      if (input.after) params.set("dateAfter", input.after);
      if (input.before) params.set("dateBefore", input.before);
      for (const m of input.media ?? []) params.append("mediaTypes", m);
      if (input.older) {
        params.set("cursor", input.older);
        params.set("direction", "before");
      }
      const [page, names] = await Promise.all([
        api(call, `/v1/messages/search?${params}`, object({ ...Page(Message).fields, chats: json() })),
        networks(call),
      ]);
      const chats = new Map<string, ChatValue>();
      for (const [id, raw] of Object.entries(page.chats as Record<string, unknown>)) chats.set(id, Chat.parse(raw));
      const messages = page.items.filter(visible);
      const people = await namesFor(call, [...chats.values()], messages);
      return {
        messages: messages.map((m) => {
          const c = chats.get(m.chatID);
          return { chat: c ? shapeChat(c, names) : { id: m.chatID }, ...shapeMessage(m, people) };
        }),
        older: page.hasMore ? cursor(page.oldestCursor) : null,
      };
    },
  );

  const getImage = query(
    {
      description:
        "See an image attachment, scaled to at most 1568 px and stripped of metadata. " +
        "For a video, returns its preview frame when the network sent one.",
      input: object({
        chat_id: string(),
        message_id: string(),
        index: number({ description: "The attachment's index in the message; default 0." }).optional(),
      }),
    },
    async (call, input) =>
      api(
        call,
        "/beeper/images",
        object({
          image: object({ type: string(), mimeType: string(), data: string() }),
          width: number(),
          height: number(),
        }),
        { method: "POST", body: { chat: input.chat_id, message: input.message_id, index: input.index ?? 0 } },
      ),
  );

  const uploadFile = mutation(
    {
      description:
        "Returns a one-use curl command; run it with the file's path to get an upload_id for send_message. " +
        "It expires in ten minutes and takes files up to 100 MB.",
      input: object({ filename: string({ minLength: 1 }) }),
    },
    async (call, input) => {
      const link = await api(call, "/beeper/upload-links", object({ token: string() }), {
        method: "POST",
        body: { name: input.filename },
      });
      return `curl -sS --fail-with-body -T <path to ${input.filename}> '${BASE}/transfers/${link.token}'`;
    },
  );

  // The contact lookup runs an exact search on the network for a phone number, email address or
  // @username, alongside a search of existing contacts by text.
  async function startChat(call: Call, network: string, to: string) {
    const accounts = await accountIDs(call, network);
    if (accounts.length > 1) throw new Error(`Thurston has ${accounts.length} ${network} accounts; open the chat in Beeper first.`);
    const [account] = accounts;
    const found = await api(
      call,
      `/v1/accounts/${path(account)}/contacts?${new URLSearchParams({ query: to })}`,
      object({ items: array(object({ ...User.fields, cannotMessage: boolean().optional() })) }),
    );
    const want = to.trim().toLowerCase().replace(/^@/, "");
    const digits = (s: string) => s.replace(/\D/g, "");
    const exact = found.items.filter(
      (u) =>
        u.email?.toLowerCase() === want ||
        u.username?.toLowerCase().replace(/^@/, "") === want ||
        (u.phoneNumber !== undefined && digits(want).length >= 7 && digits(u.phoneNumber).endsWith(digits(want))),
    );
    if (exact.length !== 1) {
      const names = found.items.map((u) => person(u).name).join(", ");
      throw new Error(`${network} found ${exact.length === 0 ? "no one" : "several people"} at ${to}${names ? ` (it found: ${names})` : ""}.`);
    }
    const [user] = exact;
    if (user.cannotMessage) throw new Error(`${network} can't start a chat with ${to}.`);
    const created = await api(call, "/v1/chats", object({ id: string() }), {
      method: "POST",
      body: { accountID: account, participantIDs: [user.id], type: "single" },
    });
    return created.id;
  }

  const sent = object({ chatID: string(), pendingMessageID: string() });

  const sendMessage = mutation(
    {
      description:
        "Send a message: text, a file, or both. It goes exactly where chat_id says, never to another network. " +
        "For someone with no chat on that network yet, give to and network instead of chat_id.",
      input: object({
        chat_id: string().optional(),
        to: string({ minLength: 1, description: "A phone number, email address or @username." }).optional(),
        network: NetworkName,
        text: string({ minLength: 1 }).optional(),
        upload_id: string({ minLength: 1, description: "From upload_file." }).optional(),
        reply_to_id: string().optional(),
      }),
      approval: always(),
    },
    async (call, input) => {
      if (!input.text && !input.upload_id) throw new Error("Send text, a file, or both.");
      if (!input.chat_id === !input.to) throw new Error("Give chat_id, or to with network.");
      if (input.to && !input.network) throw new Error("Give the network to reach them on.");
      const chatID = input.chat_id ?? (await startChat(call, input.network!, input.to!));
      const result = await api(call, `/v1/chats/${path(chatID)}/messages`, sent, {
        method: "POST",
        body: {
          ...(input.text && { text: input.text }),
          ...(input.upload_id && { attachment: { uploadID: input.upload_id } }),
          ...(input.reply_to_id && { replyToMessageID: input.reply_to_id }),
        },
      });
      return { chat_id: result.chatID, message_id: result.pendingMessageID };
    },
  );

  // send_message answers with a pending id, which deleting refuses; Beeper resolves either kind to the final id.
  async function messageID(call: Call, chatID: string, id: string) {
    return (await api(call, `/v1/chats/${path(chatID, "messages", id)}`, object({ id: string() }))).id;
  }

  const react = mutation(
    {
      description: "React to a message with an emoji, or take your reaction back.",
      input: object({ chat_id: string(), message_id: string(), emoji: string({ minLength: 1 }), remove: boolean().optional() }),
      approval: always(),
    },
    async (call, input) => {
      const id = await messageID(call, input.chat_id, input.message_id);
      const reactions = `/v1/chats/${path(input.chat_id, "messages", id, "reactions")}`;
      if (input.remove) {
        await call.fetch(`${BASE}${reactions}/${encodeURIComponent(input.emoji)}`, { method: "DELETE", headers, signal: call.signal }).then(ok);
      } else {
        await api(call, reactions, object({ success: boolean() }), { method: "POST", body: { reactionKey: input.emoji } });
      }
      return { ok: true };
    },
  );

  const editMessage = mutation(
    {
      description:
        "Replace the text of a message you sent, unless it has an attachment. Networks allow this only for a while after sending, and not every network.",
      input: object({ chat_id: string(), message_id: string(), text: string({ minLength: 1 }) }),
      approval: always(),
    },
    async (call, input) => {
      const id = await messageID(call, input.chat_id, input.message_id);
      await api(call, `/v1/chats/${path(input.chat_id, "messages", id)}`, object({ id: string() }), {
        method: "PUT",
        body: { text: input.text },
      });
      return { ok: true };
    },
  );

  const deleteMessage = mutation(
    {
      description: "Unsend a message you sent, for everyone. Networks allow this only for a while after sending, and not every network.",
      input: object({ chat_id: string(), message_id: string() }),
      approval: always(),
    },
    async (call, input) => {
      const id = await messageID(call, input.chat_id, input.message_id);
      await call
        .fetch(`${BASE}/v1/chats/${path(input.chat_id, "messages", id)}`, { method: "DELETE", headers, signal: call.signal })
        .then(ok);
      return { ok: true };
    },
  );

  const markRead = mutation(
    {
      description: "Mark a chat read, which the other people in it may see.",
      input: object({ chat_id: string() }),
      approval: always(),
    },
    async (call, input) => {
      await api(call, `/v1/chats/${path(input.chat_id)}/read`, object({ id: string() }), { method: "POST", body: {} });
      return { ok: true };
    },
  );

  return {
    tools: router(
      {
        list_chats: listChats,
        get_messages: getMessages,
        search_messages: searchMessages,
        get_image: getImage,
        upload_file: uploadFile,
        send_message: sendMessage,
        react,
        edit_message: editMessage,
        delete_message: deleteMessage,
        mark_read: markRead,
      },
      {
        title: "Beeper",
        description: "Read, search and send messages on every network Thurston uses, through Beeper.",
        instructions: INSTRUCTIONS,
      },
    ),
  };
});

async function ok(response: Response) {
  if (!response.ok) throw new Error(`Beeper answered ${response.status}: ${await response.text()}`);
}

const INSTRUCTIONS = `
Thurston's messages on iMessage, WhatsApp, Signal, Telegram, Google Chat, Google Voice, Facebook, Instagram and Beeper. A chat is one conversation on one network, so one person often has several chats.

Tools
- list_chats finds a chat by person or group name, and with unread_only, what is new along with the messages.
- get_messages reads a chat; search_messages finds words across chats.
- get_image shows an image or video attachment.
- send_message sends text, a file, or both, and starts a chat with someone who has none on that network; upload_file first uploads the file.
- react, edit_message, delete_message and mark_read act on a message or chat.

Choosing a chat
- When a name matches several people, ask which one rather than guessing.
- Reply in the chat of the message you are answering. Otherwise use the person's chat with the most recent activity, and switch networks only when asked.

Sending
- Every tool that sends or changes something asks Thurston to approve it. Say what you will send and where before calling.
`.trim();
