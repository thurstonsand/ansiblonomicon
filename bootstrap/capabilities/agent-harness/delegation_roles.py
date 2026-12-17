"""Resolve personal delegation roles for host instructions and Puck."""

from collections.abc import Iterator
from pathlib import Path

from catalogue import mapping
from render_amp_plugins import EFFORTS, text
import yaml


def roles(document: dict[str, object]) -> Iterator[tuple[str, dict[str, object], str]]:
    entries = mapping(document["delegation_roles"])
    if not entries:
        raise ValueError("Expected at least one delegation role")
    for name, entry in entries.items():
        role = mapping(entry)
        effort = text(role, "effort")
        if effort not in EFFORTS:
            raise ValueError(f"Unknown effort {effort!r} for {name}")
        yield name, role, effort


if __name__ == "__main__":
    document = mapping(
        yaml.safe_load(Path(__file__).with_name("models.yml").read_text())
    )
    models = mapping(document["models"])
    for name, role, effort in roles(document):
        provider, key = text(role, "model").split(".")
        version = text(mapping(mapping(models[provider])[key]), "version")
        print(
            f"| {version} | {name} | {effort} | {role['cost']} | "
            f"{role['intelligence']} | {role['taste']} | {role['notes']} |"
        )
