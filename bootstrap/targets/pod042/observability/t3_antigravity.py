"""Read native ACP request metadata following T3's antigravityUsageReader.ts."""

from collections.abc import Iterator
from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sqlite3

type Record = tuple[int, str, str, int, int, int, int, int]
type Key = tuple[int, bytes]


class _Message:
    """Decode only selected protobuf fields, skipping large unrelated payloads."""

    def __init__(self, data: bytes, *wanted: int) -> None:
        self.numbers: dict[int, int] = {}
        self.blobs: dict[int, list[bytes]] = {}
        pos = 0

        def varint() -> int:
            nonlocal pos
            value = 0
            for shift in range(0, 70, 7):
                byte = data[pos]
                pos += 1
                value |= (byte & 127) << shift
                if byte < 128:
                    return value
            raise ValueError("Invalid Antigravity varint")

        while pos < len(data):
            field, wire = divmod(varint(), 8)
            if wire == 0:
                value = varint()
                if field in wanted:
                    self.numbers.setdefault(field, value)
                continue
            if wire not in (1, 2, 5):
                raise ValueError("Invalid Antigravity wire type")
            size = varint() if wire == 2 else 8 if wire == 1 else 4
            if pos + size > len(data):
                raise ValueError("Truncated Antigravity metadata")
            if wire == 2 and field in wanted:
                self.blobs.setdefault(field, []).append(data[pos : pos + size])
            pos += size

    def blob(self, field: int) -> bytes:
        return self.blobs.get(field, [b""])[0]

    def seconds(self, field: int) -> int:
        return _Message(self.blob(field), 1).numbers.get(1, 0)


def _concrete(name: str) -> bool:
    return bool(
        re.match(r"^(gemini-\d|claude-(sonnet|opus|haiku)-\d|gpt-)", name)
        and not re.fullmatch(r"gemini-3-flash-(agent(-[ab])?|[ab])", name)
    )


def _model(message: _Message, fields: tuple[int, int]) -> str:
    fallback = ""
    for field in fields:
        name = message.blob(field).decode().strip().lower()
        name = re.sub(r"\s+", "-", re.sub(r"\s*\(([^)]*)\)$", r"-\1", name))
        if name.startswith("claude-"):
            name = re.sub(
                r"^claude-(\d+(?:\.\d+)?)-(sonnet|opus|haiku)", r"claude-\2-\1", name
            ).replace(".", "-")
        if _concrete(name):
            return name
        if not re.match(r"model[_-]", name):
            fallback = fallback or name
    return fallback


# T3's offline names for requests without a model label in any conversation.
_MODELS = {
    number: name
    for name, numbers in {
        "gemini-2.5-pro": (246,),
        "gemini-2.5-flash": (312,),
        "gemini-2.5-flash-thinking": (313, 329),
        "gemini-2.5-flash-lite": (330,),
        "claude-sonnet-4": (281, 282),
        "claude-opus-4": (290, 291),
        "claude-sonnet-4-5": (333, 334),
        "claude-haiku-4-5": (340, 341),
        "gpt-oss-120b-medium": (342,),
        "claude-opus-4-6": (1026,),
        "claude-sonnet-4-6": (1035,),
        "gemini-3.1-pro": (1016, 1036, 1037),
        "gemini-3-flash-preview": (1018, 1084, 1047),
        "gemini-3.5-flash-medium": (1020,),
        "gemini-3.1-flash-image": (1021,),
        "gemini-3.1-flash-lite": (1050,),
        "gemini-3.6-flash-high": (1071,),
        "gemini-3.6-flash-medium": (1072,),
        "gemini-3.6-flash-low": (1073,),
        "gemini-3.5-flash-high": (1132, 1133),
        "gemini-3.5-flash-extra-low": (1187,),
        "gemini-3.6-flash": (1196, 1266),
        "gemini-3.7-flash-high": (1298,),
        "gemini-3.7-flash-medium": (1299,),
        "gemini-3.7-flash-low": (1300,),
        "gemini-3.7-flash-tiered": (1301,),
        "gemini-3.8-flash-high": (1318,),
        "gemini-3.8-flash-medium": (1319,),
        "gemini-3.8-flash-low": (1320,),
        "gemini-3.8-flash-tiered": (1322,),
        "claude-opus-5-5": (1402,),
        "gemini-4-argon": (1417, 1418, 1419),
        "gemini-4-carbon": (1427, 1437),
        "gemini-4-hydrogen": (1525, 1526, 1527),
        "gemini-4-neon": (1532, 1533),
        "gemini-pro-orchestrator-neon": (1537,),
        "gemini-pro-orchestrator": (1667,),
        "gemini-4-hydrogen-orchestrator": (1669,),
        "gemini-pro-orchestrator-argon": (1681,),
    }.items()
    for number in numbers
}


@dataclass
class _Request:
    role: str
    timestamp: int
    time_quality: int
    model_id: int
    model: str
    keys: set[Key]
    totals: list[int]
    model_quality: int = 0

    def merge(self, other: "_Request") -> None:
        self.keys.update(other.keys)
        if other.model_quality > self.model_quality:
            self.model, self.model_quality = other.model, other.model_quality
        if (other.time_quality, -other.timestamp) > (
            self.time_quality,
            -self.timestamp,
        ):
            self.timestamp, self.time_quality = other.timestamp, other.time_quality
        self.totals = list(map(max, self.totals, other.totals))


def _read(
    db: sqlite3.Connection, path: Path, roles: dict[str, str], models: dict[int, str]
) -> Iterator[_Request]:
    db.execute("BEGIN")
    tables = {
        row[0]
        for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    role = roles.get(path.stem, "unclassified")
    trajectory = 0
    if "trajectory_metadata_blob" in tables:
        for (blob,) in db.execute("SELECT data FROM trajectory_metadata_blob"):
            meta = _Message(blob, 2, 5, 6)
            trajectory = trajectory or meta.seconds(2)
            # Native children carry their parent/root IDs, not a T3 thread row.
            if role == "unclassified" and any(
                roles.get(meta.blob(field).decode()) in ("main", "subagent")
                for field in (5, 6)
            ):
                role = "subagent"
    fallback = trajectory or int(path.stat().st_mtime)
    generations: dict[int, tuple[int, str]] = {}
    # Learn generation labels first, but prefer steps on equal model quality.
    deferred: list[_Request] = []
    for table, column in (("gen_metadata", "data"), ("steps", "metadata")):
        if table not in tables:
            continue
        for idx, data in db.execute(
            f"SELECT idx, {column} FROM {table} WHERE {column} IS NOT NULL ORDER BY rowid"
        ):
            if table == "steps":
                row = _Message(data, 1, 8, 9, 24, 28)
                model = _Message(row.blob(24), 1, 8, 12)
                name = _model(model, (12, 8))
                number = model.numbers.get(1, 0)
                timestamp = row.seconds(8) or row.seconds(1)
                primary, retries = 9, 28
            else:
                row = _Message(_Message(data, 1).blob(1), 3, 4, 9, 17, 19, 21)
                name = _model(row, (19, 21))
                number = row.numbers.get(3, 0)
                timestamp = _Message(row.blob(9), 4).seconds(4)
                primary, retries = 4, 17
            number = number or _Message(row.blob(primary), 1).numbers.get(1, 0)
            if table == "gen_metadata":
                generations[idx] = number, name
            if number and _concrete(name):
                previous = models.setdefault(number, name)
                suffix = r"-(extra-low|low|medium|high|tiered|control|thinking|agent|orchestrator|trial|n|r)$"
                if previous != name and re.sub(suffix, "", previous) != re.sub(
                    suffix, "", name
                ):
                    models[number] = ""

            usages = [row.blob(primary)]
            usages.extend(
                _Message(retry, 2).blob(2) for retry in row.blobs.get(retries, [])
            )
            for raw in usages:
                if not raw:
                    continue
                usage = _Message(raw, 1, 2, 3, 4, 5, 7, 9, 10, 11, 12)
                counts = usage.numbers
                reasoning = counts.get(9, 0)
                output = max(counts.get(3, 0), reasoning + counts.get(10, 0))
                totals = [
                    counts.get(2, 0),
                    counts.get(5, 0),
                    counts.get(4, 0),
                    output,
                    reasoning,
                ]
                if not any(totals):
                    continue
                model_id = counts.get(1, 0) or number
                label = name if model_id == number else ""
                if not label and table == "steps":
                    gen_id, gen_name = generations.get(idx, (0, ""))
                    if not model_id or gen_id == model_id:
                        label = gen_name
                keys = {
                    (k, value) for k in (11, 12, 7) if (value := usage.blob(k).strip())
                }
                request = _Request(
                    role,
                    timestamp or fallback,
                    2 if timestamp else int(bool(trajectory)),
                    model_id,
                    label,
                    keys,
                    totals,
                )
                if table == "steps":
                    yield request
                else:
                    deferred.append(request)
    yield from deferred


def _retained(
    userdata: Path, roles: dict[str, str], models: dict[int, str]
) -> Iterator[_Request]:
    # Deleted conversations remain in T3's usage history, without trajectory links.
    cache = userdata / "usage-antigravity-cache-v1.json"
    if not cache.exists():
        return
    doc = json.loads(cache.read_bytes())
    if doc["version"] not in (3, 4):
        raise ValueError("unsupported Antigravity cache version")
    strings = doc["strings"]
    for name, entry in doc["databases"].items():
        path = Path(name)
        if not path.is_relative_to(userdata / "providers/antigravity") or path.exists():
            continue
        for number, index in entry.get("m", []):
            models.setdefault(number, strings[index] if index is not None else "")
        for row in entry.get("c", []):
            raw = row[12]
            if raw and isinstance(raw[0], int):
                keys = {
                    (field, raw[1].encode())
                    for bit, field in enumerate((11, 12, 7))
                    if raw[0] & (1 << bit)
                }
            else:
                keys = {
                    (int(field), value.encode())
                    for _, field, value in (key.split(":", 2) for key in raw)
                }
            yield _Request(
                roles.get(path.stem, "unclassified"),
                int(row[0] // 1000),
                row[11],
                row[9],
                strings[row[1]],
                keys,
                row[3:8],
            )


def records(userdata: Path, roles: dict[str, str]) -> Iterator[Record]:
    """Yield one record per request across this T3 home's private ACP databases."""
    models: dict[int, str] = {}
    requests: list[_Request] = []
    for path in sorted(
        userdata.glob("providers/antigravity/*/antigravity-acp/conversations/*.db")
    ):
        with closing(
            sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)
        ) as db:
            requests.extend(_read(db, path, roles, models))
    requests.extend(_retained(userdata, roles, models))

    # A generation, step or retry can repeat the same request under overlapping
    # IDs. Keep the first owner, best label/time, and maxima, never sum copies.
    owners: dict[Key, int] = {}
    groups: dict[int, _Request] = {}
    for index, request in enumerate(requests):
        if _concrete(request.model):
            request.model_quality = 4
        elif learned := models.get(request.model_id):
            request.model, request.model_quality = learned, 3
        elif request.model_id not in models and request.model_id in _MODELS:
            request.model, request.model_quality = _MODELS[request.model_id], 2
        elif request.model:
            request.model_quality = 1
        else:
            request.model = (
                f"antigravity-model-{request.model_id}"
                if request.model_id
                else "antigravity-unknown"
            )
        matches = sorted({owners[key] for key in request.keys if key in owners})
        if matches:
            index = matches[0]
            first = groups[index]
            for other in matches[1:]:
                first.merge(groups.pop(other))
            first.merge(request)
        else:
            groups[index] = request
        for key in groups[index].keys:
            owners[key] = index

    for request in groups.values():
        uncached, cached, created, output, reasoning = request.totals
        yield (
            request.timestamp,
            request.model,
            request.role,
            uncached,
            cached,
            created,
            output,
            reasoning,
        )
