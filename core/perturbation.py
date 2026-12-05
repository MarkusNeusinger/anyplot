"""The perturbation smoke run's pure parts: perturbed tables and the mutated source.

The static checker (`core/adaptability.py`) tests proxies; the smoke run tests the
property itself (docs/concepts/adaptable-code.md, "Perturbation smoke run"): it
replaces the `# Data` block with other tables, rewrites the column constants through
their role comments, and runs the whole file. This module builds the tables from the
sample `df` and the source text for each run; the runner that executes the file in
the plotting environment, checks the PNGs on the canvas and looks for stale labels is
the pipeline's (PR 2).

`perturbations(df, columns, roles, shape)` returns, for a table, in this order:

* `renamed`: every column renamed, one of them with spaces, a unit and a dot
  (`"Value no. 1 (k EUR)"`), and every categorical column's values renamed
  (`"Group 1"`, ...). `renames` maps each old column name to its new one, so columns no
  spec role names (`# role: extra`) follow too; `retired` lists the old category values,
  so the runner can find a text artist that still shows one, and `labels` the new ones.
* `more_categories` and `fewer_categories`: one more value in every categorical column
  (the rows of its last value copied under a new label, numbers scaled by 1.1), and one
  fewer (the rows of its last value dropped), both within eight values and at least one;
  left out for a table without categorical columns. A colour-driving role whose group
  count the spec fixes (`fixed_group_count`: a split violin's two halves) keeps its groups.

Categorical columns that share most of their values (an edge list's source and target, a
`source_group` beside a `target_group`, a level beside the level a transition goes to) hold
one set of values (`value_domains`). `renamed` gives such columns one mapping and
`more_categories` one new value, counted against the eight over their union, and `more_rows`
keeps the values of every column that shares the colour-driving column's set, so a link
still joins the same two groups and a group still has one colour.
* `single_group`: only the rows of the colour-driving role's first value, when the spec
  allows a single group (`single_group_allowed`).
* `fewer_rows`: per value of the colour-driving role (or overall), the first
  `max(2, ceil(n / 10))` rows.
* `more_rows`: ten copies; copy k continues every numeric column past the sample's range
  (k times the range plus one step), every datetime column past its last date, and
  suffixes the values of the categorical columns. The colour-driving role's column keeps
  its values, numeric codes included (groups 0 and 1 stay two groups).
* `scaled`: every numeric column times 1,000 plus 100,000, except a column with one value
  in every row while another numeric column varies: a value repeated on every row is a
  parameter of the plot (a sample rate, a bin count, a period), and scaling it tests the
  size of the computation instead of the data's range (a mel spectrogram with 128,100
  filter banks took 15 GB of memory).
* `missing_number` and `missing_nullable`: the sample in the dtypes the agent's loader
  hands a table over in (`agents/anyplot/code/loader.py`, `PANDAS_DTYPES`: text becomes
  `string`, integers `Int64`, floats `float64`, booleans `boolean`; datetimes stay as they
  are), with one missing cell per column of a kind: `NaN` in every `float64` column, and
  `<NA>` in every `Int64`, `boolean` and `string` column. The i-th such column gets its
  missing cell in row `(len(df) // 2 + i) % len(df)`, so no row is entirely missing. No
  other dtype is perturbed (datetimes in particular are not). Each is left out when the cast
  table has no column of its kind. `missing_nullable` is `advisory` (open decision O2 of
  the PR 2 contract): whether the convention allows `.astype(float)` on a drawn nullable
  integer column, or the loader changes, is still open, so its failure is reported but does
  not fail the run.

A matrix (`df` a labeled square DataFrame) gets `renamed` (index and columns), `more`
and `fewer` (one label added or dropped on both axes) and `scaled`, and no missing-value
perturbation: the loader reads one flat `data.csv` into a table, never a labeled square
matrix, so a matrix never meets the loader's dtypes (and the agent serves tables only in
phase 1). Generated and excluded specs have no table to perturb, and network specs are
deferred: their block may bind a `nodes` table beside the edge list, whose identifiers
must follow the perturbed endpoints, which comes with network eligibility (networks are
not eligible for the agent in phase 1).

`smoke_source(source, perturbation, data_path)` is the source to run: the block replaced
by a `pandas.read_pickle` of the table and every column constant renamed through
`perturbation.renames`.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from pandas.api.extensions import ExtensionDtype

from core.adaptability import replace_block, rewrite_columns
from core.spec_roles import DataRole, Shape


MAX_GROUPS = 8
"""The palette's eight positions: no perturbation takes a categorical column past them."""
ROW_FACTOR = 10
SCALE = 1_000
SHIFT = 100_000
NEW_LABEL = "Added"
SHARED_VALUES = 0.5
"""Two categorical columns hold one set of values when they share at least this share of the smaller one's values."""
_SINGLE_GROUP_WORDS = ("binary", "two ", "pair", "split", "both", "left/right", "versus", " vs")
LOADER_NUMBER = "float64"
LOADER_NULLABLE = ("Int64", "boolean", "string")
"""The dtypes of `agents/anyplot/code/loader.py` `PANDAS_DTYPES`: number, then integer, boolean and text."""


@dataclass(frozen=True)
class Perturbation:
    """One table to run the file on: the column each role binds in it, the column renames, the retired labels."""

    name: str
    description: str
    df: pd.DataFrame
    columns: dict[str, str | list[str]]
    retired: frozenset[str] = field(default_factory=frozenset)
    renames: dict[str, str] = field(default_factory=dict)
    """Old column name -> new one, for every renamed column (spec roles and extras alike)."""
    labels: frozenset[str] = field(default_factory=frozenset)
    """The category values this table introduces in place of the `retired` ones (`renamed`)."""
    advisory: bool = False
    """A failure on this table is reported but does not fail the smoke run (`missing_nullable`)."""


def fixed_group_count(roles: Sequence[DataRole], color_role: str | None) -> bool:
    """The spec fixes how many groups its colour-driving role has.

    A boolean role, or one whose description says so ("binary", "two", "pair", "split", "both",
    "versus"): a split violin or a two-sample comparison needs exactly its two groups.
    """
    role = next((role for role in roles if role.name == color_role), None)
    if role is None:
        return False
    if "boolean" in role.kinds:
        return True
    text = f" {role.description.lower()} "
    return any(word in text for word in _SINGLE_GROUP_WORDS)


def single_group_allowed(roles: Sequence[DataRole], shape: Shape, color_role: str | None) -> bool:
    """The single-group perturbation runs on a table whose colour-driving role can hold one value."""
    return shape == "table" and color_role is not None and not fixed_group_count(roles, color_role)


def perturbations(
    df: pd.DataFrame,
    columns: Mapping[str, str | Sequence[str]],
    roles: Sequence[DataRole],
    shape: Shape,
    color_role: str | None = None,
) -> list[Perturbation]:
    """The perturbed tables for the sample `df`, whose role columns `columns` names (role -> column).

    Empty for a generated, excluded or network spec (the module docstring says why networks wait).
    """
    if shape in ("generated", "excluded", "network"):
        return []
    if shape == "matrix":
        return _matrix_perturbations(df, columns)
    role_columns: dict[str, str | list[str]] = {
        role: name if isinstance(name, str) else list(name) for role, name in columns.items()
    }
    color_value = role_columns.get(color_role) if color_role else None
    color_column = color_value if isinstance(color_value, str) else None
    categorical = [name for name in df.columns if _is_categorical(df[name])]
    domains = value_domains(df, categorical)
    fixed = color_column if color_column is not None and fixed_group_count(roles, color_role) else None
    varied = [name for name in categorical if name != fixed]
    varied_domains = [domain for domain in domains if fixed not in domain]
    out = [_renamed(df, role_columns, domains)]
    for changed in (_more_categories(df, role_columns, varied_domains), _fewer_categories(df, role_columns, varied)):
        if len(changed.df) != len(df):  # a table without categorical columns has no categories to change
            out.append(changed)
    if color_column is not None and single_group_allowed(roles, shape, color_role):
        first = df[color_column].dropna().iloc[0] if df[color_column].notna().any() else None
        single = df[df[color_column] == first].reset_index(drop=True)
        out.append(
            Perturbation("single_group", f"only the {color_column!r} value {first!r}", single, dict(role_columns))
        )
    out.append(_fewer_rows(df, role_columns, color_column))
    kept = next((domain for domain in domains if color_column in domain), [color_column] if color_column else [])
    out.append(_more_rows(df, role_columns, categorical, kept))
    out.append(_scaled(df, role_columns))
    out.extend(_missing_values(df, role_columns))
    return out


def value_domains(df: pd.DataFrame, categorical: Sequence[str]) -> list[list[str]]:
    """The categorical columns grouped by the set of values they hold, each group in the table's column order.

    Two columns hold one set when they share at least `SHARED_VALUES` of the smaller one's distinct values (an
    edge list's endpoints, a source and a target group); the grouping is transitive. Boolean columns are left
    out: no perturbation relabels or extends them.
    """
    names = [name for name in categorical if not pd.api.types.is_bool_dtype(df[name])]
    values = {name: {str(value) for value in df[name].dropna().unique()} for name in names}
    parent = {name: name for name in names}

    def root(name: str) -> str:
        while parent[name] != name:
            name = parent[name]
        return name

    for index, first in enumerate(names):
        for second in names[index + 1 :]:
            smaller = min(len(values[first]), len(values[second]))
            if smaller and len(values[first] & values[second]) >= SHARED_VALUES * smaller:
                parent[root(second)] = root(first)
    groups: dict[str, list[str]] = {}
    for name in names:
        groups.setdefault(root(name), []).append(name)
    return list(groups.values())


def _domain_values(df: pd.DataFrame, domain: Sequence[str]) -> list[object]:
    """The distinct values of the domain's columns, in order of first appearance, column by column."""
    return list(dict.fromkeys(value for name in domain for value in df[name].dropna().tolist()))


def loader_dtypes(df: pd.DataFrame) -> pd.DataFrame:
    """The table in the dtypes the agent's loader reads `data.csv` into (`agents/anyplot/code/loader.py`).

    `PANDAS_DTYPES` maps text to `string`, integers to `Int64`, floats to `float64` and booleans to
    `boolean`; dates are parsed and stay datetimes. A categorical column is text. An object column
    takes the dtype its values would be read as: the loader profiles values, not the sample's dtype,
    so an object column of ints reads as `Int64` and one of `datetime.date` objects stays as it is.
    Any other dtype (timedelta, period, complex) stays as it is.
    """
    out = df.copy()
    for position in range(df.shape[1]):
        series = df.iloc[:, position]
        target = _loader_dtype(series)
        if target is not None:
            out.isetitem(position, series.astype(target).array)
    return out


def _loader_dtype(series: pd.Series) -> ExtensionDtype | np.dtype | None:
    text, integer, boolean, number = pd.StringDtype(), pd.Int64Dtype(), pd.BooleanDtype(), np.dtype(LOADER_NUMBER)
    if pd.api.types.is_bool_dtype(series):
        return boolean
    if pd.api.types.is_integer_dtype(series):
        return integer
    if pd.api.types.is_float_dtype(series):
        return number
    if pd.api.types.is_datetime64_any_dtype(series):
        return None
    if isinstance(series.dtype, pd.CategoricalDtype) or pd.api.types.is_string_dtype(series):
        return text
    if pd.api.types.is_object_dtype(series):
        inferred = pd.api.types.infer_dtype(series, skipna=True)
        if inferred == "boolean":
            return boolean
        if inferred == "integer":
            return integer
        if inferred in ("floating", "mixed-integer-float", "decimal"):
            return number
        if inferred in ("date", "datetime", "datetime64", "time", "timedelta", "period"):
            return None
        return text
    return None


def _missing_values(df: pd.DataFrame, columns: Mapping[str, str | list[str]]) -> list[Perturbation]:
    """`missing_number` (binding) and `missing_nullable` (advisory), each left out without a column of its kind."""
    if df.empty:
        return []
    cast = loader_dtypes(df)
    numbers = [position for position in range(cast.shape[1]) if str(cast.dtypes.iloc[position]) == LOADER_NUMBER]
    nullable = [position for position in range(cast.shape[1]) if str(cast.dtypes.iloc[position]) in LOADER_NULLABLE]
    out: list[Perturbation] = []
    if numbers:
        out.append(
            Perturbation(
                "missing_number",
                "loader dtypes, NaN in every float64 column",
                _with_missing(cast, numbers),
                dict(columns),
            )
        )
    if nullable:
        out.append(
            Perturbation(
                "missing_nullable",
                "loader dtypes, <NA> in every Int64, boolean and string column",
                _with_missing(cast, nullable),
                dict(columns),
                advisory=True,
            )
        )
    return out


def _with_missing(cast: pd.DataFrame, positions: Sequence[int]) -> pd.DataFrame:
    """The i-th column of `positions` gets its dtype's missing value (`NaN` for float64, `<NA>` for the nullable
    dtypes) in row `(len // 2 + i) % len`, so no row is entirely missing."""
    table = cast.copy()
    rows = len(table)
    for i, position in enumerate(positions):
        hole = np.arange(rows) == (rows // 2 + i) % rows
        table.isetitem(position, table.iloc[:, position].mask(hole).array)
    return table


def _is_categorical(series: pd.Series) -> bool:
    return bool(
        isinstance(series.dtype, pd.CategoricalDtype)
        or pd.api.types.is_object_dtype(series)
        or pd.api.types.is_string_dtype(series)
        or pd.api.types.is_bool_dtype(series)
    )


def _numeric(df: pd.DataFrame) -> list[str]:
    return [
        name
        for name in df.columns
        if pd.api.types.is_numeric_dtype(df[name]) and not pd.api.types.is_bool_dtype(df[name])
    ]


def _renamed_columns(df: pd.DataFrame) -> dict[str, str]:
    """Every column renamed; the first numeric one gets spaces, a unit and a dot."""
    numeric = _numeric(df)
    unit_column = numeric[0] if numeric else (df.columns[0] if len(df.columns) else None)
    mapping: dict[str, str] = {}
    for index, name in enumerate(df.columns, start=1):
        if name == unit_column:
            mapping[name] = f"Value no. {index} (k EUR)"
        else:
            mapping[name] = f"Column {index} renamed"
    return mapping


def _remap(columns: Mapping[str, str | list[str]], mapping: Mapping[str, str]) -> dict[str, str | list[str]]:
    out: dict[str, str | list[str]] = {}
    for role, name in columns.items():
        out[role] = mapping.get(name, name) if isinstance(name, str) else [mapping.get(item, item) for item in name]
    return out


def _renamed(df: pd.DataFrame, columns: Mapping[str, str | list[str]], domains: list[list[str]]) -> Perturbation:
    table = df.copy()
    retired: set[str] = set()
    labels: set[str] = set()
    for domain in domains:
        # one mapping per set of values: an edge's endpoints still name the same nodes
        values = _domain_values(table, domain)
        taken = {str(value) for value in values}
        relabel: dict[object, str] = {}
        for position, value in enumerate(values, start=1):
            label = f"{str(domain[0]).split(' ')[0].title()} {position}"
            while label in taken:
                label += "·"
            relabel[value] = label
        retired |= taken
        labels |= set(relabel.values())
        for name in domain:
            table[name] = table[name].map(lambda value, relabel=relabel: relabel.get(value, value))
    mapping = _renamed_columns(table)
    return Perturbation(
        "renamed",
        "columns renamed (one with spaces, a unit and a dot) and category values renamed",
        table.rename(columns=mapping),
        _remap(columns, mapping),
        frozenset(retired),
        {str(old): new for old, new in mapping.items()},
        frozenset(labels),
    )


def _more_categories(
    df: pd.DataFrame, columns: Mapping[str, str | list[str]], domains: list[list[str]]
) -> Perturbation:
    table = df.copy()
    for domain in domains:
        # one new value per set of values, counted over the set: the columns share their groups
        values = _domain_values(table, domain)
        if not values or len(values) >= MAX_GROUPS:
            continue
        # the first column's last value, so the first column (a link's source) gains the new value for sure
        first = _domain_values(table, domain[:1])
        last, label = (first or values)[-1], f"{NEW_LABEL} {domain[0]}"
        for name in domain:
            if isinstance(table[name].dtype, pd.CategoricalDtype):
                table[name] = table[name].astype(object)  # a new label is no category of the old dtype
        extra = table[table[list(domain)].isin([last]).any(axis=1)].copy()
        for name in domain:
            extra[name] = extra[name].mask(extra[name] == last, label)
        for numeric in _numeric(extra):
            extra[numeric] = extra[numeric] * 1.1
        table = pd.concat([table, extra], ignore_index=True)
    return Perturbation("more_categories", "one more value in every categorical column", table, dict(columns))


def _fewer_categories(df: pd.DataFrame, columns: Mapping[str, str | list[str]], categorical: list[str]) -> Perturbation:
    table = df.copy()
    for name in categorical:
        values = list(dict.fromkeys(table[name].dropna().tolist()))
        if len(values) >= 2:
            table = table[table[name] != values[-1]]
    return Perturbation(
        "fewer_categories", "one fewer value in every categorical column", table.reset_index(drop=True), dict(columns)
    )


def _fewer_rows(df: pd.DataFrame, columns: Mapping[str, str | list[str]], color_column: str | None) -> Perturbation:
    keep = max(2, math.ceil(len(df) / ROW_FACTOR))
    if color_column is not None and color_column in df.columns:
        per_group = max(2, math.ceil(keep / max(1, df[color_column].nunique())))
        table = df.groupby(color_column, sort=False, dropna=False).head(per_group)
    else:
        table = df.head(keep)
    return Perturbation(
        "fewer_rows",
        f"about a tenth of the rows ({len(table)} of {len(df)})",
        table.reset_index(drop=True),
        dict(columns),
    )


def _more_rows(
    df: pd.DataFrame, columns: Mapping[str, str | list[str]], categorical: list[str], kept: Sequence[str]
) -> Perturbation:
    # the colour-driving column keeps its values: numeric group codes (0 and 1) must stay two groups; so does
    # every column holding the same groups (a link's target group beside its source group)
    numeric = [name for name in _numeric(df) if name not in kept]
    datetimes = [name for name in df.columns if pd.api.types.is_datetime64_any_dtype(df[name]) and name not in kept]
    copies = [df.copy()]
    for k in range(1, ROW_FACTOR):
        part = df.copy()
        for name in numeric:
            values = part[name].astype(float)
            span = float(values.max() - values.min()) if values.notna().any() else 0.0
            step = float(np.nanmedian(np.diff(np.sort(values.dropna().unique())))) if values.nunique() > 1 else 1.0
            part[name] = values + k * (span + step)
        for name in datetimes:
            stamps = part[name]
            ordered = stamps.dropna().sort_values().unique()
            gap = pd.Series(ordered).diff().median() if len(ordered) > 1 else pd.Timedelta(days=1)
            part[name] = stamps + k * ((stamps.max() - stamps.min()) + gap)
        for name in categorical:
            if name in kept or pd.api.types.is_bool_dtype(part[name]):
                continue
            part[name] = part[name].map(lambda value, k=k: value if pd.isna(value) else f"{value} {k + 1}")
        copies.append(part)
    table = pd.concat(copies, ignore_index=True)
    return Perturbation("more_rows", f"{ROW_FACTOR} times the rows ({len(table)})", table, dict(columns))


def _scaled(df: pd.DataFrame, columns: Mapping[str, str | list[str]]) -> Perturbation:
    table = df.copy()
    numeric = _numeric(table)
    varying = [name for name in numeric if table[name].nunique(dropna=True) > 1]
    # a value repeated on every row is a parameter (a sample rate, a bin count) when other numbers vary
    scaled = varying if varying else numeric
    for name in scaled:
        table[name] = table[name].astype(float) * SCALE + SHIFT
    kept = [name for name in numeric if name not in scaled]
    description = f"numbers times {SCALE:,} plus {SHIFT:,}"
    if kept:
        description += f"; {', '.join(repr(str(name)) for name in kept)} kept (one value on every row)"
    return Perturbation("scaled", description, table, dict(columns))


def _matrix_perturbations(df: pd.DataFrame, columns: Mapping[str, str | Sequence[str]]) -> list[Perturbation]:
    roles = {role: name if isinstance(name, str) else list(name) for role, name in columns.items()}
    labels = [str(label) for label in df.index]
    relabel = {label: f"Item {position}" for position, label in enumerate(df.index, start=1)}
    relabel.update(
        {label: f"Item {position}" for position, label in enumerate(df.columns, start=1) if label not in relabel}
    )
    renamed = df.rename(index=relabel, columns=relabel)
    # the column labels are the matrix's columns: a constant that names one (`# role: extra`) follows it
    renames = {str(label): relabel[label] for label in df.columns}
    out = [
        Perturbation("renamed", "matrix labels renamed", renamed, _remap(roles, renames), frozenset(labels), renames)
    ]
    if len(df.index) < MAX_GROUPS and len(df.index) == len(df.columns):
        bigger = df.copy().astype(float)
        bigger.loc[NEW_LABEL] = bigger.iloc[-1] * 0.9
        bigger[NEW_LABEL] = bigger.loc[:, bigger.columns[-1]] * 0.9
        out.append(Perturbation("more_categories", "one more label on both axes", bigger, dict(roles)))
    if len(df.index) > 2 and len(df.index) == len(df.columns):
        out.append(
            Perturbation("fewer_categories", "one fewer label on both axes", df.iloc[:-1, :-1].copy(), dict(roles))
        )
    out.append(
        Perturbation("scaled", f"numbers times {SCALE:,} plus {SHIFT:,}", df.astype(float) * SCALE + SHIFT, dict(roles))
    )
    return out


def smoke_source(source: str, perturbation: Perturbation, data_path: str) -> str:
    """The source with its block replaced by a read of `data_path` (a pickle) and its column constants renamed.

    Every column constant, `# role: extra` included, follows `perturbation.renames`.
    """
    block = f"import pandas as pd\n\ndf = pd.read_pickle({data_path!r})"
    return rewrite_columns(replace_block(source, block), perturbation.renames)
