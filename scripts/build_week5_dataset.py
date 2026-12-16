"""Generate the Week 5 code/review task dataset.

The dataset is synthetic but realistic: 20 small Python coding tasks with visible
and hidden pytest checks, and 20 seeded code-review tasks with deterministic
keyword checks. Run with ``--check`` to verify each code task fails with the
starter and passes with its reference implementation before writing the JSON.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evals" / "week5_real_tasks.json"

PYTEST_COMMAND = [
    "{python}",
    "-m",
    "pytest",
    "-q",
    "--noconftest",
    "-o",
    "addopts=",
    "tests",
]


def _code(text: str) -> str:
    return textwrap.dedent(text).strip() + "\n"


def _task(
    task_id: str,
    title: str,
    module: str,
    prompt: str,
    starter: str,
    reference: str,
    visible: str,
    hidden: str,
) -> dict[str, object]:
    return {
        "id": task_id,
        "title": title,
        "module": module,
        "prompt": prompt,
        "starter": starter,
        "reference": reference,
        "visible": visible,
        "hidden": hidden,
    }


CODE_TASKS: list[dict[str, object]] = [
    _task(
        "money-rounding",
        "Fix currency rounding",
        "money",
        "The helper money.py loses a cent on some decimal amounts. Fix to_cents(amount) "
        "so it converts a float amount to integer cents using round-half-up instead of "
        "truncation (for example, 19.99 -> 1999 and 1.005 -> 101). Keep the signature and "
        "do not edit the tests.",
        _code(
            """
            def to_cents(amount: float) -> int:
                return int(amount * 100)
            """
        ),
        _code(
            r"""
            from decimal import Decimal, ROUND_HALF_UP


            def to_cents(amount: float) -> int:
                cents = Decimal(str(amount)) * 100
                return int(cents.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            """
        ),
        _code(
            """
            from money import to_cents


            def test_whole_amount() -> None:
                assert to_cents(3.0) == 300


            def test_binary_float_trap() -> None:
                assert to_cents(19.99) == 1999


            def test_half_cent_rounds_up() -> None:
                assert to_cents(1.005) == 101


            def test_small_amount() -> None:
                assert to_cents(0.01) == 1
            """
        ),
        _code(
            """
            from money import to_cents


            def test_another_binary_float_trap() -> None:
                assert to_cents(2.675) == 268


            def test_large_amount() -> None:
                assert to_cents(1000000.99) == 100000099
            """
        ),
    ),
    _task(
        "slugify",
        "Normalize URL slugs",
        "slugs",
        "slugify should lowercase text, replace each run of non-alphanumeric characters "
        "with a single hyphen, and remove leading/trailing hyphens. Fix slugs.py so all "
        "tests pass; do not edit the tests.",
        _code(
            """
            def slugify(text: str) -> str:
                return text.strip().lower().replace(" ", "-")
            """
        ),
        _code(
            r"""
            import re


            def slugify(text: str) -> str:
                cleaned = re.sub(r"[^a-z0-9]+", "-", text.strip().lower())
                return cleaned.strip("-")
            """
        ),
        _code(
            """
            from slugs import slugify


            def test_simple() -> None:
                assert slugify("Hello World") == "hello-world"


            def test_punctuation() -> None:
                assert slugify("Hello, World!") == "hello-world"


            def test_spaces() -> None:
                assert slugify("  Hello   World  ") == "hello-world"
            """
        ),
        _code(
            """
            from slugs import slugify


            def test_underscores() -> None:
                assert slugify("a_b c") == "a-b-c"


            def test_collapse_hyphens() -> None:
                assert slugify("Already--Slugged?") == "already-slugged"
            """
        ),
    ),
    _task(
        "parse-bool",
        "Parse boolean strings",
        "booleans",
        "parse_bool should accept true/false, yes/no, 1/0, and on/off case-insensitively "
        "(after stripping whitespace) and raise ValueError for anything else. Fix booleans.py "
        "without changing the tests.",
        _code(
            """
            def parse_bool(value: str) -> bool:
                return value == "true"
            """
        ),
        _code(
            """
            def parse_bool(value: str) -> bool:
                normalized = value.strip().lower()
                if normalized in {"true", "yes", "1", "on"}:
                    return True
                if normalized in {"false", "no", "0", "off"}:
                    return False
                raise ValueError(f"not a boolean: {value!r}")
            """
        ),
        _code(
            """
            import pytest

            from booleans import parse_bool


            def test_true_words() -> None:
                assert parse_bool("true") is True
                assert parse_bool("yes") is True


            def test_false_words() -> None:
                assert parse_bool("false") is False
                assert parse_bool("no") is False


            def test_case_insensitive() -> None:
                assert parse_bool("YES") is True


            def test_invalid() -> None:
                with pytest.raises(ValueError):
                    parse_bool("maybe")
            """
        ),
        _code(
            """
            import pytest

            from booleans import parse_bool


            def test_numeric_and_on() -> None:
                assert parse_bool("1") is True
                assert parse_bool("0") is False
                assert parse_bool("On") is True


            def test_empty_invalid() -> None:
                with pytest.raises(ValueError):
                    parse_bool("")
            """
        ),
    ),
    _task(
        "chunk-list",
        "Fix chunking off-by-one",
        "chunks",
        "Fix chunk so it splits any sequence into lists of at most size items (only the "
        "last chunk may be smaller), returns [] for empty input, and raises ValueError for "
        "size < 1. Do not edit the tests.",
        _code(
            """
            def chunk(items, size):
                if size < 1:
                    raise ValueError("size must be at least 1")
                return [items[i:i + size - 1] for i in range(0, len(items), size)]
            """
        ),
        _code(
            """
            def chunk(items, size):
                if size < 1:
                    raise ValueError("size must be at least 1")
                return [list(items[i:i + size]) for i in range(0, len(items), size)]
            """
        ),
        _code(
            """
            import pytest

            from chunks import chunk


            def test_splits_evenly() -> None:
                assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]


            def test_empty() -> None:
                assert chunk([], 3) == []


            def test_size_one() -> None:
                assert chunk([1, 2], 1) == [[1], [2]]


            def test_invalid_size() -> None:
                with pytest.raises(ValueError):
                    chunk([1, 2], 0)
            """
        ),
        _code(
            """
            import pytest

            from chunks import chunk


            def test_tuple_input_returns_lists() -> None:
                assert chunk((1, 2, 3), 2) == [[1, 2], [3]]


            def test_negative_size() -> None:
                with pytest.raises(ValueError):
                    chunk([1], -1)
            """
        ),
    ),
    _task(
        "merge-intervals",
        "Merge intervals",
        "intervals",
        "Implement merge_intervals so overlapping or touching intervals are merged, input "
        "may be unsorted, reversed (start, end) pairs are normalized, and the result is a "
        "sorted list of non-overlapping tuples. Do not edit the tests.",
        _code(
            """
            def merge_intervals(intervals):
                return sorted((start, end) for start, end in intervals)
            """
        ),
        _code(
            """
            def merge_intervals(intervals):
                ordered = sorted(
                    (min(start, end), max(start, end)) for start, end in intervals
                )
                merged = []
                for start, end in ordered:
                    if merged and start <= merged[-1][1]:
                        merged[-1][1] = max(merged[-1][1], end)
                    else:
                        merged.append([start, end])
                return [tuple(interval) for interval in merged]
            """
        ),
        _code(
            """
            from intervals import merge_intervals


            def test_overlap() -> None:
                assert merge_intervals([(1, 3), (2, 4)]) == [(1, 4)]


            def test_disjoint() -> None:
                assert merge_intervals([(1, 2), (4, 5)]) == [(1, 2), (4, 5)]


            def test_contained() -> None:
                assert merge_intervals([(1, 10), (2, 3)]) == [(1, 10)]
            """
        ),
        _code(
            """
            from intervals import merge_intervals


            def test_unsorted() -> None:
                assert merge_intervals([(5, 7), (1, 3), (2, 6)]) == [(1, 7)]


            def test_touching() -> None:
                assert merge_intervals([(1, 2), (2, 3)]) == [(1, 3)]


            def test_reversed_bounds() -> None:
                assert merge_intervals([(5, 1)]) == [(1, 5)]
            """
        ),
    ),
    _task(
        "unique-order",
        "Preserve first-seen order",
        "ordering",
        "Return items with duplicates removed while preserving first-seen order. Do not "
        "sort. Fix ordering.py without editing the tests.",
        _code(
            """
            def unique_in_order(items):
                return sorted(set(items))
            """
        ),
        _code(
            """
            def unique_in_order(items):
                seen = set()
                result = []
                for item in items:
                    if item not in seen:
                        seen.add(item)
                        result.append(item)
                return result
            """
        ),
        _code(
            """
            from ordering import unique_in_order


            def test_preserves_first_seen_order() -> None:
                assert unique_in_order(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]


            def test_numbers() -> None:
                assert unique_in_order([3, 1, 3, 2, 1]) == [3, 1, 2]
            """
        ),
        _code(
            """
            from ordering import unique_in_order


            def test_empty_and_single() -> None:
                assert unique_in_order([]) == []
                assert unique_in_order(["x"]) == ["x"]


            def test_more_strings() -> None:
                assert unique_in_order(["z", "z", "a", "b", "a"]) == ["z", "a", "b"]
            """
        ),
    ),
    _task(
        "two-sum",
        "Return two-sum indices",
        "twosum",
        "two_sum should return the indices of two values that add up to target, or [] when "
        "there is no pair. It currently returns values instead of indices. Fix it without "
        "changing the tests.",
        _code(
            """
            def two_sum(nums, target):
                seen = {}
                for value in nums:
                    if target - value in seen:
                        return [seen[target - value], value]
                    seen[value] = value
                return []
            """
        ),
        _code(
            """
            def two_sum(nums, target):
                seen = {}
                for index, value in enumerate(nums):
                    if target - value in seen:
                        return [seen[target - value], index]
                    seen[value] = index
                return []
            """
        ),
        _code(
            """
            from twosum import two_sum


            def test_basic() -> None:
                assert two_sum([2, 7, 11, 15], 9) == [0, 1]


            def test_numeric_answer() -> None:
                assert two_sum([3, 2, 4], 6) == [1, 2]


            def test_duplicate_values() -> None:
                assert two_sum([3, 3], 6) == [0, 1]


            def test_no_solution() -> None:
                assert two_sum([1, 2], 10) == []
            """
        ),
        _code(
            """
            from twosum import two_sum


            def test_negative_numbers() -> None:
                assert two_sum([-3, 4, 3, 90], 0) == [0, 2]


            def test_later_pair() -> None:
                assert two_sum([1, 5, 8, 2, 7], 9) == [0, 2]
            """
        ),
    ),
    _task(
        "anagram-normalization",
        "Normalize anagrams",
        "anagrams",
        "is_anagram should ignore case and all non-alphanumeric characters. Fix "
        "anagrams.py and leave the tests alone.",
        _code(
            """
            def is_anagram(a: str, b: str) -> bool:
                return sorted(a) == sorted(b)
            """
        ),
        _code(
            r"""
            import re


            def is_anagram(a: str, b: str) -> bool:
                def normalize(text: str) -> str:
                    return re.sub(r"[^a-z0-9]", "", text.lower())

                return sorted(normalize(a)) == sorted(normalize(b))
            """
        ),
        _code(
            """
            from anagrams import is_anagram


            def test_basic() -> None:
                assert is_anagram("listen", "silent")


            def test_case_and_spaces() -> None:
                assert is_anagram("Dormitory", "Dirty room")


            def test_not_anagram() -> None:
                assert not is_anagram("abc", "abd")
            """
        ),
        _code(
            """
            from anagrams import is_anagram


            def test_punctuation_and_case() -> None:
                assert is_anagram("Eleven plus two", "Twelve plus one")


            def test_lengths_differ() -> None:
                assert not is_anagram("abc", "abcc")
            """
        ),
    ),
    _task(
        "flatten-nested",
        "Flatten nested sequences",
        "flattening",
        "Flatten nested lists and tuples recursively into a flat list. Strings must remain "
        "atomic values. Fix flattening.py without changing the tests.",
        _code(
            """
            def flatten(items):
                result = []
                for item in items:
                    if isinstance(item, list):
                        result.extend(flatten(item))
                    else:
                        result.append(item)
                return result
            """
        ),
        _code(
            """
            def flatten(items):
                result = []
                for item in items:
                    if isinstance(item, (list, tuple)):
                        result.extend(flatten(item))
                    else:
                        result.append(item)
                return result
            """
        ),
        _code(
            """
            from flattening import flatten


            def test_nested_lists() -> None:
                assert flatten([1, [2, [3]], 4]) == [1, 2, 3, 4]


            def test_nested_tuples() -> None:
                assert flatten([(1, 2), [3, (4,)]]) == [1, 2, 3, 4]


            def test_strings_are_atoms() -> None:
                assert flatten(["ab", ["cd"]]) == ["ab", "cd"]
            """
        ),
        _code(
            """
            from flattening import flatten


            def test_empty() -> None:
                assert flatten([]) == []


            def test_deep_mixed() -> None:
                assert flatten([[[1]], (2, [3, (4,)])]) == [1, 2, 3, 4]
            """
        ),
    ),
    _task(
        "date-range",
        "Make date ranges inclusive",
        "dateranges",
        "date_range should return every date from start through end inclusive and raise "
        "ValueError when end is before start. Fix the off-by-one and the missing validation "
        "without changing the tests.",
        _code(
            """
            from datetime import date, timedelta


            def date_range(start: date, end: date) -> list[date]:
                days = (end - start).days
                return [start + timedelta(days=i) for i in range(days)]
            """
        ),
        _code(
            """
            from datetime import date, timedelta


            def date_range(start: date, end: date) -> list[date]:
                if end < start:
                    raise ValueError("end must not be before start")
                days = (end - start).days
                return [start + timedelta(days=i) for i in range(days + 1)]
            """
        ),
        _code(
            """
            from datetime import date

            import pytest

            from dateranges import date_range


            def test_inclusive() -> None:
                expected = [date(2024, 1, 1), date(2024, 1, 2), date(2024, 1, 3)]
                assert date_range(date(2024, 1, 1), date(2024, 1, 3)) == expected


            def test_same_day() -> None:
                day = date(2024, 1, 1)
                assert date_range(day, day) == [day]


            def test_invalid_order() -> None:
                with pytest.raises(ValueError):
                    date_range(date(2024, 1, 2), date(2024, 1, 1))
            """
        ),
        _code(
            """
            from datetime import date

            from dateranges import date_range


            def test_crosses_month_and_leap_day() -> None:
                result = date_range(date(2024, 2, 28), date(2024, 3, 1))
                expected = [date(2024, 2, 28), date(2024, 2, 29), date(2024, 3, 1)]
                assert result == expected


            def test_crosses_year() -> None:
                assert len(date_range(date(2023, 12, 30), date(2024, 1, 2))) == 4
            """
        ),
    ),
    _task(
        "backoff-cap",
        "Bound retry backoff",
        "backoff",
        "Return base * 2**attempt capped at cap. Reject negative attempts and non-positive "
        "base/cap with ValueError. Fix backoff.py without changing the tests.",
        _code(
            """
            def retry_delay(attempt, base=0.5, cap=30.0):
                return base * (2 ** attempt)
            """
        ),
        _code(
            """
            def retry_delay(attempt, base=0.5, cap=30.0):
                if attempt < 0:
                    raise ValueError("attempt must be non-negative")
                if base <= 0 or cap <= 0:
                    raise ValueError("base and cap must be positive")
                return min(cap, base * (2 ** attempt))
            """
        ),
        _code(
            """
            import pytest

            from backoff import retry_delay


            def test_doubles() -> None:
                assert retry_delay(0) == 0.5
                assert retry_delay(3) == 4.0


            def test_cap() -> None:
                assert retry_delay(10) == 30.0


            def test_invalid_attempt() -> None:
                with pytest.raises(ValueError):
                    retry_delay(-1)
            """
        ),
        _code(
            """
            import pytest

            from backoff import retry_delay


            def test_custom_values() -> None:
                assert retry_delay(2, base=1.5, cap=10.0) == 6.0
                assert retry_delay(4, base=1.0, cap=5.0) == 5.0


            def test_invalid_base() -> None:
                with pytest.raises(ValueError):
                    retry_delay(0, base=0)
            """
        ),
    ),
    _task(
        "parse-query-string",
        "Parse query strings",
        "queryparams",
        "Parse a URL query string: strip a leading '?', decode percent/plus encoding, "
        "collect repeated keys into lists, and keep blank values. Return {} for empty input. "
        "Fix queryparams.py without editing the tests.",
        _code(
            """
            def parse_query(query: str):
                result = {}
                for pair in query.split("&"):
                    if "=" in pair:
                        key, value = pair.split("=", 1)
                        result[key] = [value]
                return result
            """
        ),
        _code(
            """
            from urllib.parse import parse_qs


            def parse_query(query: str):
                return parse_qs(query.lstrip("?"), keep_blank_values=True)
            """
        ),
        _code(
            """
            from queryparams import parse_query


            def test_simple() -> None:
                assert parse_query("a=1&b=2") == {"a": ["1"], "b": ["2"]}


            def test_repeated_keys() -> None:
                assert parse_query("tag=a&tag=b") == {"tag": ["a", "b"]}


            def test_url_decoding() -> None:
                assert parse_query("?q=hello+world&x=%2F") == {
                    "q": ["hello world"],
                    "x": ["/"],
                }


            def test_empty() -> None:
                assert parse_query("") == {}
            """
        ),
        _code(
            """
            from queryparams import parse_query


            def test_blank_value() -> None:
                assert parse_query("flag=") == {"flag": [""]}


            def test_multiple_values() -> None:
                assert parse_query("a=1&a=2&a=3") == {"a": ["1", "2", "3"]}
            """
        ),
    ),
    _task(
        "first-duplicate",
        "Find the first repeated value",
        "dupes",
        "Return the value whose second occurrence comes first while scanning left to "
        "right, or None when there are no duplicates. Fix dupes.py without editing the "
        "tests.",
        _code(
            """
            def first_duplicate(items):
                for item in items:
                    if items.count(item) > 1:
                        return item
                return None
            """
        ),
        _code(
            """
            def first_duplicate(items):
                seen = set()
                for item in items:
                    if item in seen:
                        return item
                    seen.add(item)
                return None
            """
        ),
        _code(
            """
            from dupes import first_duplicate


            def test_first_repeated_occurrence() -> None:
                assert first_duplicate([3, 1, 2, 1, 3]) == 1


            def test_no_duplicate() -> None:
                assert first_duplicate([1, 2, 3]) is None


            def test_strings() -> None:
                assert first_duplicate(["a", "b", "a"]) == "a"
            """
        ),
        _code(
            """
            from dupes import first_duplicate


            def test_empty() -> None:
                assert first_duplicate([]) is None


            def test_adjacent() -> None:
                assert first_duplicate([1, 2, 2, 1]) == 2
            """
        ),
    ),
    _task(
        "truncate-text",
        "Truncate with an ellipsis",
        "textclip",
        "truncate must return the text unchanged when it fits, otherwise return at most "
        "limit characters ending in '...'. Raise ValueError for limit < 3. Fix textclip.py "
        "without changing the tests.",
        _code(
            """
            def truncate(text: str, limit: int) -> str:
                if limit < 3:
                    raise ValueError("limit must be at least 3")
                return text[:limit]
            """
        ),
        _code(
            """
            def truncate(text: str, limit: int) -> str:
                if limit < 3:
                    raise ValueError("limit must be at least 3")
                if len(text) <= limit:
                    return text
                return text[: limit - 3] + "..."
            """
        ),
        _code(
            """
            import pytest

            from textclip import truncate


            def test_short_text() -> None:
                assert truncate("hello", 10) == "hello"


            def test_long_text() -> None:
                assert truncate("hello world", 8) == "hello..."


            def test_exact_length() -> None:
                assert truncate("hello", 5) == "hello"


            def test_invalid_limit() -> None:
                with pytest.raises(ValueError):
                    truncate("hello", 2)
            """
        ),
        _code(
            """
            from textclip import truncate


            def test_limit_three() -> None:
                assert truncate("abcdef", 3) == "..."


            def test_output_length() -> None:
                assert len(truncate("abcdefghij", 6)) == 6
            """
        ),
    ),
    _task(
        "deep-merge-dicts",
        "Deep-merge dictionaries",
        "dictmerge",
        "Recursively merge nested dictionaries, with override values winning; if either "
        "value is not a dict, replace it. Do not mutate the inputs. Fix dictmerge.py "
        "without editing the tests.",
        _code(
            """
            def deep_merge(base, override):
                result = dict(base)
                result.update(override)
                return result
            """
        ),
        _code(
            """
            def deep_merge(base, override):
                result = {}
                for key, value in base.items():
                    if key in override and isinstance(value, dict) and isinstance(
                        override[key], dict
                    ):
                        result[key] = deep_merge(value, override[key])
                    else:
                        result[key] = override[key] if key in override else value
                for key, value in override.items():
                    if key not in result:
                        result[key] = value
                return result
            """
        ),
        _code(
            """
            from dictmerge import deep_merge


            def test_nested_merge() -> None:
                base = {"a": {"b": 1, "c": 2}, "x": 1}
                override = {"a": {"c": 3}, "y": 2}
                assert deep_merge(base, override) == {
                    "a": {"b": 1, "c": 3},
                    "x": 1,
                    "y": 2,
                }


            def test_inputs_not_mutated() -> None:
                base = {"a": {"b": 1}}
                override = {"a": {"c": 2}}
                merged = deep_merge(base, override)
                assert base == {"a": {"b": 1}}
                assert override == {"a": {"c": 2}}
                assert merged["a"] == {"b": 1, "c": 2}
            """
        ),
        _code(
            """
            from dictmerge import deep_merge


            def test_override_dict_with_scalar() -> None:
                assert deep_merge({"a": {"b": 1}}, {"a": 5}) == {"a": 5}


            def test_empty_inputs() -> None:
                assert deep_merge({}, {"a": 1}) == {"a": 1}
                assert deep_merge({"a": 1}, {}) == {"a": 1}


            def test_three_levels() -> None:
                base = {"a": {"b": {"c": 1, "d": 2}}}
                override = {"a": {"b": {"c": 9}}}
                assert deep_merge(base, override) == {
                    "a": {"b": {"c": 9, "d": 2}}
                }
            """
        ),
    ),
    _task(
        "camel-to-snake",
        "Handle acronyms in snake_case",
        "naming",
        "Convert CamelCase/PascalCase to snake_case, handling acronyms like HTTPServer and "
        "HTTPResponseCode while leaving existing snake_case unchanged. Fix naming.py "
        "without changing the tests.",
        _code(
            """
            import re


            def camel_to_snake(name: str) -> str:
                return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()
            """
        ),
        _code(
            """
            import re


            def camel_to_snake(name: str) -> str:
                first = re.sub(r"(.)([A-Z][a-z]+)", r"\\1_\\2", name)
                second = re.sub(r"([a-z0-9])([A-Z])", r"\\1_\\2", first)
                return second.lower()
            """
        ),
        _code(
            """
            from naming import camel_to_snake


            def test_camel() -> None:
                assert camel_to_snake("camelCase") == "camel_case"


            def test_pascal() -> None:
                assert camel_to_snake("PascalCase") == "pascal_case"


            def test_acronym() -> None:
                assert camel_to_snake("HTTPServer") == "http_server"


            def test_already_snake() -> None:
                assert camel_to_snake("already_snake") == "already_snake"
            """
        ),
        _code(
            """
            from naming import camel_to_snake


            def test_multiple_acronyms() -> None:
                assert camel_to_snake("HTTPResponseCode") == "http_response_code"


            def test_digit_boundary() -> None:
                assert camel_to_snake("getURL2") == "get_url2"
            """
        ),
    ),
    _task(
        "parse-size",
        "Parse binary size strings",
        "sizes",
        "Parse binary size strings such as '10B', '2KB', '2.5MB', and '1gb' into integer "
        "bytes using 1024 multipliers. Accept case-insensitive units and spaces; raise "
        "ValueError on invalid input. Fix sizes.py without editing the tests.",
        _code(
            """
            def parse_size(text: str) -> int:
                value = text.strip().upper()
                if value.endswith("KB"):
                    return int(value[:-2]) * 1024
                return int(value)
            """
        ),
        _code(
            r"""
            import re


            def parse_size(text: str) -> int:
                match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([KMGT]?B)\s*", text.upper())
                if not match:
                    raise ValueError(f"invalid size: {text!r}")
                number = float(match.group(1))
                factors = {
                    "B": 1,
                    "KB": 1024,
                    "MB": 1024**2,
                    "GB": 1024**3,
                    "TB": 1024**4,
                }
                return int(number * factors[match.group(2)])
            """
        ),
        _code(
            """
            import pytest

            from sizes import parse_size


            def test_bytes() -> None:
                assert parse_size("10B") == 10


            def test_kilobytes() -> None:
                assert parse_size("2KB") == 2048


            def test_decimal_megabytes() -> None:
                assert parse_size("2.5MB") == 2621440


            def test_invalid() -> None:
                with pytest.raises(ValueError):
                    parse_size("abc")
            """
        ),
        _code(
            """
            import pytest

            from sizes import parse_size


            def test_gigabytes_and_case() -> None:
                assert parse_size("1gb") == 1024**3


            def test_invalid_unit() -> None:
                with pytest.raises(ValueError):
                    parse_size("5XB")
            """
        ),
    ),
    _task(
        "matrix-transpose",
        "Transpose a matrix",
        "matrices",
        "Return the transpose as a list of lists, preserving rectangular shape; return [] "
        "for an empty matrix. Fix matrices.py without editing the tests.",
        _code(
            """
            def transpose(matrix):
                return list(zip(*matrix))
            """
        ),
        _code(
            """
            def transpose(matrix):
                return [list(row) for row in zip(*matrix)]
            """
        ),
        _code(
            """
            from matrices import transpose


            def test_square() -> None:
                assert transpose([[1, 2], [3, 4]]) == [[1, 3], [2, 4]]


            def test_rectangular() -> None:
                assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]


            def test_empty() -> None:
                assert transpose([]) == []
            """
        ),
        _code(
            """
            from matrices import transpose


            def test_single_row() -> None:
                assert transpose([[1, 2, 3]]) == [[1], [2], [3]]


            def test_single_column() -> None:
                assert transpose([[1], [2], [3]]) == [[1, 2, 3]]
            """
        ),
    ),
    _task(
        "compound-interest",
        "Fix compound interest",
        "finance",
        "Implement compound interest as P * (1 + rate/n) ** (n * years), with n defaulting "
        "to 1. Raise ValueError if compounds_per_year <= 0. Fix finance.py without "
        "changing the tests.",
        _code(
            """
            def compound_interest(principal, rate, years, compounds_per_year=1):
                return principal * (1 + rate * years)
            """
        ),
        _code(
            """
            def compound_interest(principal, rate, years, compounds_per_year=1):
                if compounds_per_year <= 0:
                    raise ValueError("compounds_per_year must be positive")
                return principal * (
                    1 + rate / compounds_per_year
                ) ** (compounds_per_year * years)
            """
        ),
        _code(
            """
            import pytest

            from finance import compound_interest


            def test_annual() -> None:
                assert compound_interest(1000, 0.05, 2) == pytest.approx(1102.5)


            def test_monthly() -> None:
                assert compound_interest(1000, 0.06, 1, 12) == pytest.approx(
                    1061.6778, rel=1e-4
                )


            def test_zero_years() -> None:
                assert compound_interest(1000, 0.05, 0) == pytest.approx(1000.0)


            def test_invalid_compounding() -> None:
                with pytest.raises(ValueError):
                    compound_interest(1000, 0.05, 1, 0)
            """
        ),
        _code(
            """
            import pytest

            from finance import compound_interest


            def test_zero_principal() -> None:
                assert compound_interest(0, 0.07, 10) == 0.0


            def test_quarterly() -> None:
                assert compound_interest(2000, 0.04, 3, 4) == pytest.approx(
                    2253.65, rel=1e-4
                )
            """
        ),
    ),
    _task(
        "csv-line-parser",
        "Parse CSV with quoted fields",
        "csvline",
        "Parse a single CSV line per standard CSV rules: quoted fields may contain commas "
        "and doubled quotes. Fix csvline.py without editing the tests.",
        _code(
            """
            def parse_csv_line(line):
                return [part.strip() for part in line.split(",")]
            """
        ),
        _code(
            """
            import csv
            from io import StringIO


            def parse_csv_line(line: str) -> list[str]:
                rows = list(csv.reader(StringIO(line)))
                return rows[0] if rows else []
            """
        ),
        _code(
            """
            from csvline import parse_csv_line


            def test_simple() -> None:
                assert parse_csv_line("a,b,c") == ["a", "b", "c"]


            def test_quoted_comma() -> None:
                assert parse_csv_line('a,"b,c",d') == ["a", "b,c", "d"]


            def test_escaped_quote() -> None:
                assert parse_csv_line('a,"b""c",d') == ["a", 'b"c', "d"]
            """
        ),
        _code(
            """
            from csvline import parse_csv_line


            def test_empty_line() -> None:
                assert parse_csv_line("") == []


            def test_trailing_comma() -> None:
                assert parse_csv_line("a,b,") == ["a", "b", ""]
            """
        ),
    ),
]


REVIEW_TASKS: list[dict[str, object]] = [
    {
        "id": "review-sql-injection",
        "title": "Review SQL query construction",
        "file": "users.py",
        "function": "get_user",
        "pattern": r"(?i)(sql injection|injection|parameteri[sz]ed|f-string)",
        "code": _code(
            """
            def get_user(conn, username):
                query = f"SELECT * FROM users WHERE username = '{username}'"
                return conn.execute(query).fetchone()
            """
        ),
    },
    {
        "id": "review-hardcoded-secret",
        "title": "Review an API client",
        "file": "client.py",
        "function": "connect",
        "pattern": r"(?i)(hard[- ]?coded|secret|credential|environment variable|plaintext)",
        "code": _code(
            """
            API_KEY = "sk-live-1234567890abcdef"


            def connect():
                return Client(api_key=API_KEY)
            """
        ),
    },
    {
        "id": "review-path-traversal",
        "title": "Review report loading",
        "file": "reports.py",
        "function": "read_report",
        "pattern": r"(?i)(path traversal|traversal|\.\.|sanitize|validate.*filename|normalize)",
        "code": _code(
            """
            import os


            def read_report(base_dir, filename):
                path = os.path.join(base_dir, filename)
                with open(path, "r") as handle:
                    return handle.read()
            """
        ),
    },
    {
        "id": "review-mutable-default",
        "title": "Review a reusable bucket",
        "file": "items.py",
        "function": "add_item",
        "pattern": (
            r"(?i)(mutable default|mutable.*argument|shared.*default|"
            r"default list|default argument)"
        ),
        "code": _code(
            """
            def add_item(item, bucket=[]):
                bucket.append(item)
                return bucket
            """
        ),
    },
    {
        "id": "review-off-by-one",
        "title": "Review pagination",
        "file": "pagination.py",
        "function": "paginate",
        "pattern": r"(?i)(off[- ]by[- ]one|slice|end index|boundary|excludes?)",
        "code": _code(
            """
            def paginate(items, page, page_size):
                start = page * page_size
                end = start + page_size - 1
                return items[start:end]
            """
        ),
    },
    {
        "id": "review-exception-swallowing",
        "title": "Review config loading",
        "file": "config.py",
        "function": "load_config",
        "pattern": r"(?i)(swallow|silently|silent|broad except|exception.*ignored|error.*hidden)",
        "code": _code(
            """
            def load_config(path):
                try:
                    with open(path) as handle:
                        return handle.read()
                except Exception:
                    return None
            """
        ),
    },
    {
        "id": "review-resource-leak",
        "title": "Review file reading",
        "file": "files.py",
        "function": "read_lines",
        "pattern": (
            r"(?i)(resource leak|not closed|never closed|close\(\)|"
            r"context manager|with open)"
        ),
        "code": _code(
            """
            def read_lines(path):
                handle = open(path, "r")
                return handle.readlines()
            """
        ),
    },
    {
        "id": "review-insecure-random",
        "title": "Review token generation",
        "file": "tokens.py",
        "function": "generate_token",
        "pattern": r"(?i)(insecure|not.*secure|secrets|cryptographic|predictable)",
        "code": _code(
            """
            import random
            import string


            def generate_token(length=16):
                alphabet = string.ascii_letters + string.digits
                return "".join(random.choice(alphabet) for _ in range(length))
            """
        ),
    },
    {
        "id": "review-redos",
        "title": "Review email validation",
        "file": "validation.py",
        "function": "validate_email",
        "pattern": r"(?i)(redos|catastrophic|backtracking|nested quantifier)",
        "code": _code(
            r"""
            import re


            def validate_email(value):
                return re.fullmatch(r"([a-zA-Z0-9]+)+@example\.com", value) is not None
            """
        ),
    },
    {
        "id": "review-race-condition",
        "title": "Review a counter",
        "file": "counter.py",
        "function": "increment",
        "pattern": r"(?i)(race|thread|lock|atomic|concurren)",
        "code": _code(
            """
            class Counter:
                def __init__(self):
                    self.value = 0

                def increment(self):
                    current = self.value
                    self.value = current + 1
            """
        ),
    },
    {
        "id": "review-insecure-deserialization",
        "title": "Review session loading",
        "file": "session.py",
        "function": "load_session",
        "pattern": r"(?i)(pickle|deseriali[sz]|untrusted|arbitrary code|remote code)",
        "code": _code(
            """
            import pickle


            def load_session(raw):
                return pickle.loads(raw)
            """
        ),
    },
    {
        "id": "review-ssrf",
        "title": "Review URL fetching",
        "file": "preview.py",
        "function": "fetch_preview",
        "pattern": r"(?i)(ssrf|server[- ]side request|allowlist|internal network|validate.*url)",
        "code": _code(
            """
            import requests


            def fetch_preview(url):
                response = requests.get(url, timeout=5)
                response.raise_for_status()
                return response.text[:200]
            """
        ),
    },
    {
        "id": "review-open-redirect",
        "title": "Review redirect selection",
        "file": "redirects.py",
        "function": "next_url",
        "pattern": r"(?i)(open redirect|redirect|allowlist|validate)",
        "code": _code(
            """
            def next_url(request):
                return request.args.get("next", "/")
            """
        ),
    },
    {
        "id": "review-timing-attack",
        "title": "Review token comparison",
        "file": "auth.py",
        "function": "check_token",
        "pattern": r"(?i)(timing attack|timing|compare_digest|constant[- ]time)",
        "code": _code(
            """
            def check_token(expected, provided):
                return expected == provided
            """
        ),
    },
    {
        "id": "review-integer-division",
        "title": "Review an average calculation",
        "file": "stats.py",
        "function": "average",
        "pattern": r"(?i)(integer division|floor division|truncat|precision|float)",
        "code": _code(
            """
            def average(scores):
                if not scores:
                    return 0
                return sum(scores) // len(scores)
            """
        ),
    },
    {
        "id": "review-mutation-during-iteration",
        "title": "Review list cleanup",
        "file": "cleanup.py",
        "function": "remove_even",
        "pattern": r"(?i)(mutation|modif.*iterat|iteration|copy|skip)",
        "code": _code(
            """
            def remove_even(numbers):
                for number in numbers:
                    if number % 2 == 0:
                        numbers.remove(number)
                return numbers
            """
        ),
    },
    {
        "id": "review-none-deref",
        "title": "Review profile access",
        "file": "profiles.py",
        "function": "get_domain",
        "pattern": r"(?i)(none|attributeerror|missing.*key|keyerror|guard|check.*user)",
        "code": _code(
            """
            def get_domain(user):
                return user["email"].split("@")[1].lower()
            """
        ),
    },
    {
        "id": "review-always-true",
        "title": "Review an admin check",
        "file": "permissions.py",
        "function": "is_admin",
        "pattern": r"(?i)(always (true|truthy)|truthy|or .*string|precedence|boolean)",
        "code": _code(
            """
            def is_admin(role):
                return role == "admin" or "administrator"
            """
        ),
    },
    {
        "id": "review-missing-validation",
        "title": "Review a bank transfer",
        "file": "banking.py",
        "function": "transfer",
        "pattern": r"(?i)(negative|validate|validation|insufficient|overdraw|balance)",
        "code": _code(
            """
            def transfer(balance, amount):
                return balance - amount
            """
        ),
    },
    {
        "id": "review-shell-injection",
        "title": "Review a shell check",
        "file": "checks.py",
        "function": "run_check",
        "pattern": r"(?i)(command injection|shell injection|shell=true|injection|untrusted)",
        "code": _code(
            """
            import subprocess


            def run_check(filename):
                completed = subprocess.run(
                    f"grep TODO {filename}",
                    shell=True,
                    capture_output=True,
                    text=True,
                )
                return completed.stdout
            """
        ),
    },
]


def _code_task_payload(spec: dict[str, object]) -> dict[str, object]:
    module = f"{spec['module']}.py"
    visible = str(spec["visible"])
    hidden = str(spec["hidden"])
    prompt = str(spec["prompt"])
    return {
        "id": spec["id"],
        "title": spec["title"],
        "prompt": prompt,
        "setup_files": {
            "README.md": f"# {spec['title']}\n\n{prompt}\n",
            module: str(spec["starter"]),
            "tests/test_visible.py": visible,
        },
        "scoring_files": {
            "tests/test_visible.py": visible,
            "tests/test_hidden.py": hidden,
        },
        "scorers": [
            {
                "type": "command_exit_code",
                "command": PYTEST_COMMAND,
                "expected_exit_code": 0,
                "timeout_seconds": 120,
            }
        ],
        "timeout_seconds": 180,
        "tags": ["code", "pytest"],
    }


def _review_task_payload(spec: dict[str, object]) -> dict[str, object]:
    function = str(spec["function"])
    filename = str(spec["file"])
    prompt = (
        f"Review the Python code in {filename}. Identify the main correctness or security "
        "issue. Write your findings to review.md. Start each finding with the exact function "
        "name followed by a colon and a short issue category. Do not modify "
        f"{filename}."
    )
    return {
        "id": spec["id"],
        "title": spec["title"],
        "prompt": prompt,
        "setup_files": {filename: str(spec["code"])},
        "scorers": [
            {"type": "file_contains", "path": "review.md", "text": function},
            {"type": "file_regex", "path": "review.md", "pattern": spec["pattern"]},
        ],
        "timeout_seconds": 120,
        "tags": ["review"],
    }


def build_dataset() -> dict[str, object]:
    return {
        "schema_version": 1,
        "name": "week5-real-tasks",
        "version": "1.0.0",
        "description": (
            "20 small Python coding tasks with hidden pytest checks and 20 seeded "
            "code-review tasks. Synthetic mini-repos for A/B baselines, not an external "
            "benchmark."
        ),
        "tasks": [_code_task_payload(spec) for spec in CODE_TASKS]
        + [_review_task_payload(spec) for spec in REVIEW_TASKS],
    }


def _run_tests(directory: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "--noconftest",
            "-o",
            "addopts=",
            "tests",
        ],
        cwd=directory,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def check_dataset() -> bool:
    ok = True
    for spec in CODE_TASKS:
        task = _code_task_payload(spec)
        variants = (
            ("starter", spec["starter"]),
            ("reference", spec["reference"]),
        )
        for label, module_source in variants:
            with tempfile.TemporaryDirectory(prefix="agentgov-eval-") as raw:
                directory = Path(raw)
                files = dict(task["setup_files"])
                files.update(task["scoring_files"])
                files[f"{spec['module']}.py"] = str(module_source)
                for relative, content in files.items():
                    target = directory / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(str(content), encoding="utf-8")
                proc = _run_tests(directory)
                passed = proc.returncode == 0
                expected = label == "reference"
                if passed != expected:
                    ok = False
                    print(
                        f"CHECK FAIL {spec['id']} ({label}): exit={proc.returncode}\n"
                        f"{proc.stdout[-1000:]}\n{proc.stderr[-500:]}"
                    )
        print(f"checked code task: {spec['id']}")
    for spec in REVIEW_TASKS:
        for relative, content in spec.items():
            if relative == "pattern":
                try:
                    re.compile(str(content), re.MULTILINE)
                except re.error as exc:
                    ok = False
                    print(f"CHECK FAIL {spec['id']}: invalid pattern: {exc}")
        code = str(spec["code"])
        try:
            compile(code, str(spec["file"]), "exec")
        except SyntaxError as exc:
            ok = False
            print(f"CHECK FAIL {spec['id']}: invalid code: {exc}")
    print(f"checked {len(REVIEW_TASKS)} review tasks")
    return ok


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Run starter/reference checks.")
    args = parser.parse_args(argv)
    dataset = build_dataset()
    if args.check and not check_dataset():
        print("dataset checks failed", file=sys.stderr)
        return 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dataset, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT} with {len(dataset['tasks'])} tasks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
