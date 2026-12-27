"""Validated, versionable improvement tasks and independent test data."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import keyword
from pathlib import Path
import re
from types import MappingProxyType
from typing import Mapping

from .expression import Expression, ExpressionError, FUNCTIONS, MAX_INPUT, Scalar, scalar


@dataclass(frozen=True)
class Case:
    inputs: Mapping[str, Scalar]
    expected: Scalar


@dataclass(frozen=True)
class Task:
    name: str
    description: str
    variables: tuple[str, ...]
    baseline: str
    training: tuple[Case, ...]
    validation: tuple[Case, ...]
    candidates: tuple[str, ...]
    digest: str

    @classmethod
    def from_dict(cls, data: dict) -> Task:
        if not isinstance(data, dict):
            raise ValueError("Task must be a JSON object")
        allowed = {"name", "description", "variables", "baseline", "training", "validation", "candidates"}
        if set(data) - allowed or not (allowed - {"candidates"}) <= set(data):
            raise ValueError("Task contains missing or unknown fields")
        name, description = data["name"], data["description"]
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 100:
            raise ValueError("Name must be 1–100 characters")
        if not isinstance(description, str) or not 1 <= len(description.strip()) <= 2000:
            raise ValueError("Description must be 1–2000 characters")
        raw_variables = data["variables"]
        if not isinstance(raw_variables, list) or not 1 <= len(raw_variables) <= 8:
            raise ValueError("Provide 1–8 input variables")
        if any(not isinstance(x, str) or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,31}", x)
               or keyword.iskeyword(x) or x in FUNCTIONS for x in raw_variables):
            raise ValueError("Variable names must be unique non-reserved identifiers")
        if len(set(raw_variables)) != len(raw_variables):
            raise ValueError("Duplicate variables")
        variables = tuple(raw_variables)
        baseline = Expression.parse(data["baseline"], variables).source
        seen = set()

        def cases(key: str) -> tuple[Case, ...]:
            rows = data[key]
            if not isinstance(rows, list) or not 1 <= len(rows) <= 200:
                raise ValueError(f"{key} must have 1–200 cases")
            result = []
            for row in rows:
                if not isinstance(row, dict) or set(row) != {"inputs", "expected"}:
                    raise ValueError(f"Invalid case in {key}")
                inputs = row["inputs"]
                if not isinstance(inputs, dict) or set(inputs) != set(variables):
                    raise ValueError("Case inputs must match variables")
                values = {v: scalar(inputs[v], MAX_INPUT) for v in variables}
                # Type tags distinguish true/false from 1/0.
                signature = tuple((type(values[v]).__name__, values[v]) for v in variables)
                if signature in seen:
                    raise ValueError("Training and validation must contain distinct input cases")
                seen.add(signature)
                result.append(Case(MappingProxyType(values), scalar(row["expected"])))
            return tuple(result)

        training, validation = cases("training"), cases("validation")
        candidates = data.get("candidates", [])
        if not isinstance(candidates, list) or len(candidates) > 20 or any(
                not isinstance(c, str) or not 1 <= len(c) <= 512 for c in candidates):
            raise ValueError("candidates must contain at most 20 expressions (1–512 chars)")
        digest = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"),
                                           ensure_ascii=True, allow_nan=False).encode()).hexdigest()
        return cls(name.strip(), description.strip(), variables, baseline, training,
                   validation, tuple(candidates), digest)


def load_task(path: Path) -> Task:
    with path.open("rb") as handle:
        raw = handle.read(128 * 1024 + 1)
    if len(raw) > 128 * 1024:
        raise ValueError("Task file exceeds 128 KiB")
    return Task.from_dict(json.loads(raw))
