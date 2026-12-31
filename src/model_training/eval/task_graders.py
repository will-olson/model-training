"""Offline graders for synthetic task packs and bundled worker evaluation.

SQL runs only against an ephemeral, query-only SQLite database with an
authorizer and an instruction budget. Formulae are interpreted, never eval'd.
"""

from __future__ import annotations

import ast
from collections import Counter
from fractions import Fraction
import json
import math
import re
import sqlite3

from .graders import canonical, strict_json_loads

TASK_METRICS = {"sql": "sql-query", "formula": "finance-formula", "grounded": "lecture-grounded"}
_SQL_TYPES = {"INTEGER", "REAL", "TEXT"}
_SQL_FUNCS = {
    "count", "sum", "min", "max", "avg", "lower", "upper", "coalesce",
    "abs", "length", "round", "substr", "trim",
}


def _object(text: str) -> dict:
    obj = strict_json_loads(text)
    if not isinstance(obj, dict):
        raise ValueError("Expected object")
    return obj


def _legacy_sql_fixture(fixture):
    if not isinstance(fixture, dict) or set(fixture) != {"table", "rows"}:
        return None
    table, rows = fixture["table"], fixture["rows"]
    if (not isinstance(table, str) or not table.isascii() or not table.isidentifier()
            or len(table) > 64 or table.casefold().startswith("sqlite_")
            or not isinstance(rows, list) or not 1 <= len(rows) <= 32):
        raise ValueError("Invalid SQL fixture")
    for row in rows:
        if (not isinstance(row, list) or len(row) != 3 or not isinstance(row[0], str)
                or len(row[0]) > 128 or any(type(v) is not int or abs(v) > 10**9 for v in row[1:])):
            raise ValueError("Invalid SQL fixture row")
    return {
        "tables": [{
            "name": table,
            "columns": [
                {"name": "item", "type": "TEXT"},
                {"name": "amount", "type": "INTEGER"},
                {"name": "quantity", "type": "INTEGER"},
            ],
            "rows": rows,
        }]
    }


def _public_sql_fixture(fixture):
    if not isinstance(fixture, dict) or set(fixture) != {"tables"}:
        raise ValueError("Invalid SQL fixture")
    tables = fixture["tables"]
    if not isinstance(tables, list) or not 1 <= len(tables) <= 4:
        raise ValueError("Invalid SQL fixture")
    names, normalized = set(), []
    for table in tables:
        if not isinstance(table, dict) or set(table) != {"name", "columns", "rows"}:
            raise ValueError("Invalid SQL fixture")
        name, columns, rows = table["name"], table["columns"], table["rows"]
        if (not isinstance(name, str) or not name.isascii() or not name.isidentifier()
                or len(name) > 64 or name.casefold().startswith("sqlite_")
                or name.casefold() in names
                or not isinstance(columns, list) or not 1 <= len(columns) <= 8
                or not isinstance(rows, list) or not 1 <= len(rows) <= 32):
            raise ValueError("Invalid SQL fixture")
        names.add(name.casefold())
        seen_columns = set()
        parsed_columns = []
        for column in columns:
            if (not isinstance(column, dict) or set(column) != {"name", "type"}
                    or not isinstance(column["name"], str) or not column["name"].isascii()
                    or not column["name"].isidentifier() or len(column["name"]) > 64
                    or column["name"].casefold() in seen_columns
                    or column["type"] not in _SQL_TYPES):
                raise ValueError("Invalid SQL fixture")
            seen_columns.add(column["name"].casefold())
            parsed_columns.append(column)
        parsed_rows = []
        for row in rows:
            if not isinstance(row, list) or len(row) != len(parsed_columns):
                raise ValueError("Invalid SQL fixture row")
            parsed = []
            for value, column in zip(row, parsed_columns):
                if column["type"] == "TEXT":
                    if not isinstance(value, str) or len(value) > 128:
                        raise ValueError("Invalid SQL fixture row")
                elif column["type"] == "INTEGER":
                    if type(value) is not int or abs(value) > 10**9:
                        raise ValueError("Invalid SQL fixture row")
                elif type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 10**9:
                    raise ValueError("Invalid SQL fixture row")
                parsed.append(value)
            parsed_rows.append(parsed)
        normalized.append({"name": name, "columns": parsed_columns, "rows": parsed_rows})
    return {"tables": normalized}


def validated_context(metric: str, text: str) -> dict:
    """Validate bounded, dataset-supplied execution fixtures before running a grader."""
    context = _object(text)
    if metric == "sql":
        if set(context) != {"fixtures"} or not isinstance(context["fixtures"], list) or not 2 <= len(context["fixtures"]) <= 8:
            raise ValueError("SQL requires two to eight fixtures")
        fixtures, encodings, kind = [], [], None
        for fixture in context["fixtures"]:
            legacy = _legacy_sql_fixture(fixture) if isinstance(fixture, dict) and set(fixture) == {"table", "rows"} else None
            current = "legacy" if legacy is not None else "tables"
            if kind is None:
                kind = current
            elif kind != current:
                raise ValueError("SQL fixtures must use one schema format")
            normalized = legacy if legacy is not None else _public_sql_fixture(fixture)
            fixtures.append(normalized if kind == "tables" else fixture)
            encodings.append(json.dumps(normalized, separators=(",", ":"), ensure_ascii=True, sort_keys=True))
        if len(set(encodings)) != len(encodings):
            raise ValueError("SQL fixtures must use distinct rows")
        if kind == "legacy":
            tables = {fixture["table"] for fixture in context["fixtures"]}
            if len(tables) != 1:
                raise ValueError("SQL fixtures must use one table and distinct rows")
    elif metric == "formula":
        if set(context) != {"cases"} or not isinstance(context["cases"], list) or not 2 <= len(context["cases"]) <= 8:
            raise ValueError("Formula requires two to eight cases")
        names, cases = None, []
        for case in context["cases"]:
            if (not isinstance(case, dict) or not 1 <= len(case) <= 16
                    or any(not isinstance(k, str) or not k.isascii() or not k.isidentifier() or len(k) > 64
                           for k in case)
                    or any(type(v) not in (int, float) or abs(v) > 10**9 or not math.isfinite(v)
                           for v in case.values())):
                raise ValueError("Invalid formula fixture")
            if names is not None and set(case) != names:
                raise ValueError("Formula cases must use the same variables")
            names = set(case)
            cases.append(json.dumps(case, sort_keys=True, separators=(",", ":")))
        if len(set(cases)) != len(cases):
            raise ValueError("Formula cases must be distinct")
    elif metric == "grounded":
        if set(context) != {"excerpt", "citation", "kind", "required_terms"}:
            raise ValueError("Grounded metric requires excerpt, citation, kind and required terms")
        excerpt, citation = context["excerpt"], context["citation"]
        terms = context["required_terms"]
        if (not isinstance(excerpt, str) or not excerpt.strip() or len(excerpt) > 6000
                or not isinstance(citation, str) or not citation.strip() or len(citation) > 200
                or context["kind"] not in ("check", "advisor")
                or not isinstance(terms, list) or len(terms) > 16
                or any(not isinstance(term, str) or not term.strip() or len(term) > 100 for term in terms)
                or len({term.casefold() for term in terms}) != len(terms)):
            raise ValueError("Invalid grounded metric context")
    else:
        raise ValueError("Unknown executable metric")
    return context


def _normalized_sql_fixture(fixture):
    if set(fixture) == {"table", "rows"}:
        return _legacy_sql_fixture(fixture)
    return _public_sql_fixture(fixture)


def _sqlite_query(query: str, identifiers=()) -> str:
    names = {name.casefold() for name in identifiers}

    def replace(match):
        inner = match.group(1)
        if inner.casefold() in names:
            return '"' + inner.replace('"', '""') + '"'
        return "'" + inner.replace("'", "''") + "'"

    return re.sub(r'"([^"]*)"', replace, query)


def _sql_result(query: str, fixture: dict):
    if not isinstance(query, str) or len(query) > 4096:
        raise ValueError("Invalid query")
    normalized = _normalized_sql_fixture(fixture)
    tables = {table["name"] for table in normalized["tables"]}
    identifiers = set(tables)
    for table in normalized["tables"]:
        identifiers.update(column["name"] for column in table["columns"])
    con = sqlite3.connect(":memory:")
    try:
        for table in normalized["tables"]:
            columns = ", ".join(f'"{column["name"]}" {column["type"]}' for column in table["columns"])
            con.execute(f'CREATE TABLE "{table["name"]}" ({columns})')
            marks = ", ".join("?" for _ in table["columns"])
            con.executemany(f'INSERT INTO "{table["name"]}" VALUES ({marks})', table["rows"])
        con.execute("PRAGMA query_only=ON")
        allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}

        def authorize(action, arg1, arg2, database, _source):
            if action not in allowed:
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_READ and (arg1 not in tables or database != "main"):
                return sqlite3.SQLITE_DENY
            if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() not in _SQL_FUNCS:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        con.set_authorizer(authorize)
        con.set_progress_handler(lambda: 1, 20000)
        cursor = con.execute(_sqlite_query(query, identifiers))
        rows = cursor.fetchmany(101)
        if len(rows) > 100:
            raise ValueError("Too many result rows")
        return Counter(tuple(row) for row in rows)
    finally:
        con.close()


def _formula(expression: str, variables: dict) -> Fraction:
    if not isinstance(expression, str) or len(expression) > 256:
        raise ValueError("Invalid formula")
    tree = ast.parse(expression, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 40:
        raise ValueError("Formula too complex")

    def evaluate(node, depth=0):
        if depth > 12:
            raise ValueError("Formula too deep")
        if isinstance(node, ast.Expression):
            return evaluate(node.body, depth + 1)
        if isinstance(node, ast.Name) and node.id in variables:
            value = variables[node.id]
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError("Invalid variable")
            return Fraction(str(value))
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if not math.isfinite(node.value):
                raise ValueError("Invalid number")
            return Fraction(str(node.value))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = evaluate(node.operand, depth + 1)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            a, b = evaluate(node.left, depth + 1), evaluate(node.right, depth + 1)
            if isinstance(node.op, ast.Add):
                value = a + b
            elif isinstance(node.op, ast.Sub):
                value = a - b
            elif isinstance(node.op, ast.Mult):
                value = a * b
            else:
                value = a / b
            if value.numerator.bit_length() > 256 or value.denominator.bit_length() > 256:
                raise ValueError("Formula magnitude exceeded")
            return value
        raise ValueError("Disallowed formula")

    return evaluate(tree)


def grade(task: str, prediction: str, target: str, context: dict | None = None) -> bool:
    """Score an answer using validated dataset fixtures, never model-provided context."""
    try:
        actual, expected = _object(prediction), _object(target)
        if task == "sql-query":
            context = validated_context("sql", json.dumps(context, allow_nan=False))
            return (
                set(actual) == set(expected) == {"sql"}
                and all(
                    _sql_result(actual["sql"], fixture) == _sql_result(expected["sql"], fixture)
                    for fixture in context["fixtures"]
                )
                and bool(context["fixtures"])
            )
        if task == "finance-formula":
            context = validated_context("formula", json.dumps(context, allow_nan=False))
            return (
                set(actual) == set(expected) == {"formula"}
                and all(
                    _formula(actual["formula"], variables) == _formula(expected["formula"], variables)
                    for variables in context["cases"]
                )
                and bool(context["cases"])
            )
        if task == "lecture-grounded":
            context = validated_context("grounded", json.dumps(context, ensure_ascii=False, allow_nan=False))
            kind, excerpt, citation = context["kind"], context["excerpt"], context["citation"]
            if kind == "check":
                fields = {"verdict", "quote", "citation"}
                if (set(actual) != fields or set(expected) != fields
                        or expected["verdict"] not in ("supported", "contradicted", "not_covered")
                        or actual["verdict"] != expected["verdict"]):
                    return False
            else:
                fields = {"answer", "quote", "citation"}
                if (set(actual) != fields or set(expected) != fields
                        or not isinstance(actual["answer"], str) or not actual["answer"].strip()
                        or not isinstance(expected["answer"], str) or not expected["answer"].strip()
                        or any(term.casefold() not in actual["answer"].casefold()
                               for term in context["required_terms"])):
                    return False
            if actual["citation"] != citation or expected["citation"] != citation:
                return False
            if not isinstance(expected["quote"], str) or not isinstance(actual["quote"], str):
                return False
            if kind == "check" and ((expected["verdict"] == "not_covered") != (not expected["quote"])):
                return False
            if not expected["quote"]:
                # An empty quote alone does not establish abstention. Exact
                # reference matching is conservative and may reject valid
                # paraphrases; semantic review is still required.
                if kind == "advisor":
                    return not actual["quote"] and actual["answer"].strip() == expected["answer"].strip()
                return not actual["quote"]
            return (8 <= len(expected["quote"]) <= 1024 and expected["quote"] in excerpt
                    and 8 <= len(actual["quote"]) <= 1024 and actual["quote"] in excerpt)
        if task not in {"api-request", "tool-router", "workflow-plan", "clause-extract", "doc-to-json"}:
            raise ValueError("Unknown task")
        return canonical(actual) == canonical(expected)
    except (ValueError, TypeError, KeyError, SyntaxError, RecursionError, ZeroDivisionError,
            OverflowError, sqlite3.Error):
        return False
