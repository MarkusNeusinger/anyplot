"""Default bindings of spec data roles to dataset columns, and their validation.

No ADK import. `bindings.apply`, which writes validated bindings into session
state and answers `409 run_active` during a run, belongs to the ADK session layer;
it calls `check_bindings`. `carry_bindings` is what a dataset version change
(`prepare_data`, undo) does to the bindings: the ones still valid stay, the roles
left without one get the defaults. `carry_by_name` is what new data that replaces the
old does to them: each column goes to the new column of the same name or meaning.

Compatibility of a role kind with a column dtype (`ACCEPTS`), with the tier that
ranks candidate columns for the default:

| Role kind     | Tier 1 (preferred) | Tier 2 (accepted)  |
|---------------|--------------------|--------------------|
| `numeric`     | number, integer    |                    |
| `categorical` | text, boolean, datetime | integer       |
| `text`        | text, datetime     | boolean, integer   |
| `boolean`     | boolean            | integer (0/1 code) |
| `datetime`    | datetime (tier 0)  |                    |

A role with several kinds (`datetime/numeric`) accepts the union and takes the
best tier. A datetime column is tier 0 for every role that accepts datetime,
because no other kind can use it; that keeps `x (numeric/datetime)` on the date
column instead of the first number. A role without kinds accepts any column in
`check_bindings` but is never bound by default.

A role that labels (`categorical`, `text`) takes a datetime column too, since live
test round 7 of 2026-10-16: the paste reads `2025-01` as a date, and the months
of a heatmap or a grouped bar chart are its labels as they were when the column
was text. By default only a required role, only up to `MAX_CATEGORIES` dates (a column
of months, `ColumnProfile.monthly`, past them too, as it bound when it was text), and
after a real text category (`_dates_may_label`, `_category_rank`): an optional group
or color role, 20,000 timestamps and `ts` beside `host` stay out (review of #12204).

A role that needs values of 0 or more (`DataRole.non_negative`, set per spec by
`signs.py`) never takes a column with a negative value by default; it takes the next
candidate or stays unbound. Bound by hand, it is valid but warned about
(`BindingCheck.warnings`).

A lower and upper bound pair (`bounds.py`: `min_value` and `max_value`, `ci_lower` and
`ci_upper`, `low` and `high`) is never bound by default to two columns whose lower one starts
above the largest value of the upper one (`bounds.inverted`): every row's minimum would lie
above its maximum. Both roles stay open instead, so the conversion check for open roles runs
(`conversions.py`) and finds a column of ranges such as `10–25` to split. Bound so by hand,
the pair is the user's choice: valid, never blocked, kept through every change of the data
(`carry_bindings`), with one neutral warning line.

One column may serve several roles when a person binds it so, or the root does on their request
(owner decision of 2026-11-04: some plots need one variable twice, the y and the size of a bubble,
the value and the colour of a bar, a value and its label, a treemap's size and colour). It is valid
without a warning (`check_bindings`), and every change of the data keeps it (`carry_bindings`). The
bindings the code makes are a suggestion and take each column once: the defaults, what
`carry_bindings` adds, and the conversions (`conversions.py`). Inside one variadic family a column
stays once (`y1` and `y2` on one column draw the same series twice, which is never meant): the page
moves it from the member that held it, and `check_bindings` refuses it. A lower and upper bound pair
on one column is never inverted, so it carries no warning.

A spec whose plot draws one value per key (`DataRole.key`, `fidelity.KEY_ROLES`: a bar per category, a point per x)
gets one more warning when the bound key columns of complete bindings repeat in the rows, with the counts
(`fidelity.repeated_key`, owner decision of 2026-11-08): `x: column 'Length' holds 9 values in 27 rows; ...`. It is a fact of the rows, not of the
binding, so it changes no default and no carry (`BindingCheck.fit_warnings`).
"""

import itertools
import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from difflib import SequenceMatcher

from core.spec_roles import DataRole, RoleKind

from ..schemas import Binding, ColumnDtype, ColumnProfile, DatasetProfile
from .bounds import bound_pairs, inverted, inverted_line, ordered
from .computed import binds_by_name, match_score, window_line, window_rank
from .fidelity import Held, RepeatedKey, repeated_key
from .parse import value_like
from .shape import long_suggestion, takes_labels
from .signs import has_negative, sign_line
from .temporal import CAMEL as _CAMEL
from .temporal import WORDS as _WORDS
from .temporal import date_part, event_year, year_score


# A variadic family binds at most this many columns by default (charts with more series stop
# being readable); the user can bind more in the UI, and `check_bindings` does not cap them.
MAX_VARIADIC_DEFAULT = 12
WHOLE_FAMILIES: dict[str, frozenset[str]] = {
    "dendrogram-basic": frozenset({"feature_"}),
    "dendrogram-radial": frozenset({"feature_"}),
    "heatmap-correlation": frozenset({"variable_"}),
}
"""Per spec, the variadic families whose default bindings take every fitting column, not at most
`MAX_VARIADIC_DEFAULT` (`DataRole.whole`): every member enters one computation, a correlation or a clustering, so a
column left out would change every cell or every merge distance, not just drop one series from a readable chart."""
# Name similarity below this is noise and does not reorder candidates.
MIN_NAME_SIMILARITY = 0.6
CARRY_SIMILARITY = 0.8
"""The name similarity from which a column of new data is a column of the data it replaces (`carry_by_name`): the
same name, or one name inside the other (`Area km2` in `Land area km2`); word overlap alone is not enough."""

ACCEPTS: dict[RoleKind, dict[ColumnDtype, int]] = {
    "numeric": {"number": 1, "integer": 1},
    "categorical": {"text": 1, "boolean": 1, "datetime": 1, "integer": 2},
    "text": {"text": 1, "datetime": 1, "boolean": 2, "integer": 2},
    "boolean": {"boolean": 1, "integer": 2},
    "datetime": {"datetime": 0},
}

GROUPING_KINDS: frozenset[RoleKind] = frozenset(("categorical", "text", "boolean"))
"""Role kinds whose column splits or labels the marks; a single-valued column ranks last for them."""

MIN_CONSTANT_ROWS = 5
"""The rows from which a number column with one distinct value is a constant, no measure (`weak_measures`)."""
MAX_CATEGORIES = 60
"""The distinct values up to which a text column is a plausible category (bars, groups, series) by default."""
CODE_WORDS: frozenset[str] = frozenset(
    {"id", "code", "codes", "iso", "iso2", "iso3", "key", "abbr", "abbreviation", "kürzel", "kuerzel", "symbol"}
)
"""Column-name words that say a text column holds codes for something a name column may spell out (`country.id`)."""
NAME_WORDS: frozenset[str] = frozenset({"name", "names", "value", "label", "title", "bezeichnung", "nom", "nombre"})
"""Column-name words that say a text column spells something out (`country.value`, `product_name`)."""
AXIS_WORDS: frozenset[str] = frozenset(
    {
        *("x", "t", "time", "zeit", "temps", "tiempo", "tempo", "tijd", "czas", "elapsed", "step", "schritt"),
        *("frequency", "freq", "frequenz", "fréquence", "frecuencia", "frequenza", "frequência", "frequentie"),
        *("wavelength", "wellenlänge", "wellenlaenge", "lambda", "distance", "abstand", "position"),
    }
)
"""Column-name words that say a list column is the independent variable of a curve (`zeit_s`, `Frequency (Hz)`).

Only in a table expanded from JSON list fields (`DatasetProfile.list_columns`): an axis role (`is_axis`)
ranks such a list column first (live test round 4 of 2026-10-15: of `zeit_s` and `spannung_v`, the time is x
whatever the field order). An ordinary table keeps its column order (`speed_kmh, stopping_distance` keeps the
speed on x; review of #12197)."""
RECORD_KEY_WORDS: frozenset[str] = frozenset(
    {
        *("id", "record", "nr", "no", "num", "number", "nummer", "key", "idx", "index"),
        *("kanal", "channel", "probe", "sample", "specimen", "run", "lauf", "trial", "versuch"),
        *("curve", "kurve", "messung", "measurement", "series", "serie", "reihe"),
    }
)
"""Column-name words that say a per-record number column numbers the records (`record_id`, `id`, `Kanal`) rather
than measuring them: a required measure that must take a per-record value takes a parameter first (review of
#12197: a bubble's size is the `weight`, not the `id`)."""
RECORD_ID_WORDS: frozenset[str] = frozenset({"id", "ids", "uuid", "guid", "ean", "gtin", "isbn"})
"""Column-name words that say a text column identifies each row for a machine (`Organization Id`, `UUID`, `EAN`).

Narrower than `parse.ID_WORDS`, which also holds `code`, `nr`, `version` and `phone` for the thousands reading:
a country code or a version is a label a reader understands, an id like `FAB0d41d5b5d22c` is not (`record_ids`)."""

ROW_NUMBER_NAMES: frozenset[str] = frozenset(
    {"X", "Unnamed: 0", "...1", "index", "Index", "rownames", "row.names", "row_names"}
)
"""Column names a tool gives the row numbers it writes (R's `read.csv` names an empty header `X`, pandas `Unnamed: 0`,
readr `...1`); with `column_<n>`, the parser's name for an empty header (`row_number_columns`)."""
ROW_LABEL_ROLES: frozenset[str] = frozenset({"category", "label", "name"})
"""The roles that name each row (a bar, a slice), where row numbers can stand in for labels on a yes (`row_slot`)."""
_GENERATED_NAME = re.compile(r"column_[0-9]+")
_NOT_ALNUM = re.compile(r"[^0-9a-z]+")
_CODE_VALUE = re.compile(r"[A-Z][A-Z0-9]{1,3}")


@dataclass(frozen=True)
class Misfit:
    """A binding refused because its role takes no column of its column's type: the role as bound (`y2` for a member
    of a family), the column, the column's dtype and the role's kinds."""

    role: str
    column: str
    dtype: ColumnDtype
    kinds: tuple[RoleKind, ...]


@dataclass(frozen=True)
class BindingCheck:
    """The verdict on a set of bindings. `complete` needs no errors and every required role bound.

    `warnings` never refuse a binding: one line per role that needs values of 0 or more
    bound to a column with a negative value, or left open because every column that
    fits it has one (`signs.py`); and one per computed role bound to a column whose name
    carries another window than the spec's (`computed.window_line`: `SMA 200` for a
    20-period band); and one per role that takes labels bound to a measurement column of a
    table that is wide for the spec (`sibling_line`: a heatmap's `y` on the numbers of `Mo`);
    and one per lower and upper bound pair whose lower column starts above the largest value
    of the upper one (`bounds.inverted_line`); and, last, one for a key of the marks that the
    rows repeat (`repeated_key`, its `RepeatedKey.line`).
    """

    complete: bool
    errors: list[str]
    missing_roles: list[str]
    warnings: list[str] = field(default_factory=list)
    repeated_key: RepeatedKey | None = None
    """The key of a spec that draws one value per key, when the bound columns of complete bindings repeat it in the
    rows (`fidelity.repeated_key`); its line is the last of `warnings`."""
    misfits: list[Misfit] = field(default_factory=list)
    """The bindings refused for their column's type, in binding order, each also one line of `errors`: the typed record
    a guard reads instead of the line's words (`emptied.date_misfits`)."""

    @property
    def fit_warnings(self) -> list[str]:
        """`warnings` without the repeated key's line: what the bindings themselves do not fit. A key that repeats is a
        fact of the rows, which a binding carried to new data keeps (`carry_by_name`)."""
        repeated = self.repeated_key.line() if self.repeated_key is not None else None
        return [warning for warning in self.warnings if warning != repeated]


@dataclass(frozen=True)
class AxisSlot:
    """The required axis a new column can take while one required role stays open (`axis_slot`).

    `moved` is what happens to the column on that axis, when it holds one: it goes to the open measure.
    """

    role: DataRole
    moved: Binding | None = None


@dataclass(frozen=True)
class RowSlot:
    """Where row numbers would go (`row_slot`): the role, and whether that needs no question."""

    role: str
    certain: bool
    moved: Binding | None = None


def row_number_columns(profile: DatasetProfile) -> set[str]:
    """The columns that only number the rows: a row-number name (`ROW_NUMBER_NAMES`, `column_<n>`) over the whole
    numbers `1` to `n` or `0` to `n - 1`, each once, none missing.

    Owner decision of 2026-10-15 (live test round 5): such a column stays in the table, but no default binding
    takes it while another column fits the role, so R's `X` of `1` to `n` is never the x of a scatter plot. The
    parser drops only the exact shapes a tool writes (`parse.ROW_NAME_SHAPES`); this covers the rest. The profile
    has no row order, so the values are checked as a set: `unique` equals the row count and the range is `1..n`
    or `0..n-1`.
    """
    rows = profile.rows
    return {
        column.name
        for column in profile.columns
        if rows >= 2
        and (column.name in ROW_NUMBER_NAMES or _GENERATED_NAME.fullmatch(column.name))
        and column.dtype == "integer"
        and column.missing == 0
        and column.unique == rows
        and (column.min, column.max) in ((1, rows), (0, rows - 1))
    }


def label_siblings(roles: list[DataRole], profile: DatasetProfile) -> list[str]:
    """The number columns of a table that is wide for this spec (`shape.long_suggestion`): one measure side by side.

    A role that takes labels (`shape.takes_labels`) never takes one of them by default, and bound to one by
    hand it carries a warning (`sibling_line`): in live test round 7 of 2026-10-16 a heatmap of
    `Stunde;Mo;...;So` got `y` = `Mo` and `value` = `Di` by default, the user confirmed, and the run drew a
    meaningless mostly empty matrix after 170 s. The role stays open instead, so the bindings are incomplete
    and the page offers `.to_long()`. They are exactly the columns the offer melts: a column of years or
    of a part of a date is a key there (`temporal.time_keys`), so `Jahr` beside `CO2` and `Bevölkerung`
    stays the category of a bar chart, while a constant measurement column is still a sibling.
    """
    suggestion = long_suggestion(roles, profile)
    return list(suggestion.columns) if suggestion is not None else []


def sibling_line(role: str, column: str, siblings: list[str]) -> str:
    """The warning of a label role bound to one of the measurement columns of a wide table."""
    shown = ", ".join(f"'{name}'" for name in siblings[:4]) + (", ..." if len(siblings) > 4 else "")
    return (
        f"{role}: bound to '{column}', one of {len(siblings)} number columns ({shown}) that hold one measure side "
        f"by side; {role} wants labels, so each number would become a category of its own: turn the columns into "
        "rows first (.to_long())"
    )


def default_bindings(roles: list[DataRole], profile: DatasetProfile) -> list[Binding]:
    """Bind roles to columns: exact names first, then by kind tier and name similarity.

    1. A column whose normalised name equals a role's (or, for a variadic family
       `y`, matches `y<n>`) is bound to it when the dtypes are compatible. Once every exact name
       is placed, a column named as a plural role's singular follows (`cluster` for `clusters`,
       `_singular`).
    2. The remaining roles pick, in the order required single roles, required
       variadic families, optional single roles, optional variadic families (spec
       order within each group), the unused compatible column with the best
       (single-valued, weak measure, category rank, tier, name similarity, code rank,
       year rank, column position): for a categorical, text or boolean role a column with one distinct
       value ranks after every column with two or more (`_constant_group`), and a real
       category before a year column before a text column of record ids (`record_ids`) before a
       text column of numbers (`_category_rank`); a number role ranks year columns after the
       measures, a role that also takes dates before them (`_year_rank`, both since 2026-10-15). A
       measure role (`is_measure`) ranks a weak measure (`weak_measures`: a constant, years, a
       month, a founding year) after
       every other column, and an optional one never takes it; an axis (`is_axis`, `x`) avoids
       only constants and ranks years first, so a scatter of `Month, Temperature` keeps the
       month on x; a grouping role ranks a column of codes after its name column
       (`_code_rank`; all since live test round 3 and its review of 2026-10-15). In a table
       expanded from JSON list fields (`DatasetProfile.list_columns`) on a spec with an x axis,
       the number columns that hold one value per record (`record_values`: a curve's
       temperature, its `id`) are weak measures and an axis avoids them too, a measure that
       must take one takes a parameter before a record number (`RECORD_KEY_WORDS`), and after
       the years an axis ranks a list column named like an independent variable first
       (`AXIS_WORDS`: `zeit_s`, `Frequency (Hz)`; all since live test round 4 of 2026-10-15
       and the review of #12197; an ordinary table binds as before). A variadic
       family takes every unused tier-0 or tier-1 column that is no weak measure in column
       order, up to `MAX_VARIADIC_DEFAULT` (every one for a `whole` family, `WHOLE_FAMILIES`); a required family that would stay empty takes the
       first weak one. A role the plot can compute (`DataRole.computed`, `data/computed.py`) is
       bound only to a column whose name clearly holds it (`computed.match_score`, the most specific first, before any other
       role picks); otherwise it stays open and the plot computes it (owner decision of
       2026-10-15, "both allowed"). A name-only role (`DataRole.name_only`: `macd`, `rsi`, a
       control limit) is bound the same way, also to a constant column, and otherwise stays open
       and, when required, missing: no other number column holds a MACD line or a sample mean.
       A single role never falls back to a tier-2 column that a variadic family of
       the spec takes at tier 0 or 1: in wide data such as `month, Shoes, Hats`
       for `x`, `y1, y2, ...` and `category`, an integer series column stays a
       series instead of becoming the category; a column of years named so is no
       series, so the category may take it.

    A column that only numbers the rows (`row_number_columns`: R's `X` of `1` to `n`) takes
    no role by its name, no family member and no optional role while the other columns can
    fill the required roles (owner decision of 2026-10-15: `X, height, weight` binds x to
    `height`). When the required roles need it all the same (`X, weight` for x and y), the
    decision is made for the role set, not role by role: the bindings are those of an
    ordinary table, so the row number keeps its natural slot (x) instead of falling onto
    the last role (y), which would transpose the plot (Fable review of #12200), also when
    it stands after the measure (`weight, X`, `_row_number_on_axis`).

    Each column is bound at most once: the defaults are a suggestion, and a column on two roles is
    the user's choice only (`check_bindings` accepts it). Members of a family are numbered `<name>1`,
    `<name>2`, ... in column order. Roles without kinds stay unbound, and so do both roles of
    a lower and upper bound pair whose columns would be inverted (`without_inverted`).
    """
    return without_inverted(_with_row_numbers(roles, profile, set(label_siblings(roles, profile))), roles, profile)


def without_inverted(
    bindings: list[Binding], roles: list[DataRole], profile: DatasetProfile, fixed: Collection[str] = ()
) -> list[Binding]:
    """`bindings` without both roles of every lower and upper bound pair whose columns are inverted
    (`bounds.inverted`: the lower column starts above the largest value of the upper one).

    A role in `fixed` keeps its binding (one the user made, or a version change kept): only the defaults
    beside it give way, so the pair's other role stays open.
    """
    columns = {column.name: column for column in profile.columns}
    held = {binding.role: binding.column for binding in bindings}
    dropped: set[str] = set()
    for pair in bound_pairs(roles):
        lower, upper = columns.get(held.get(pair.lower, "")), columns.get(held.get(pair.upper, ""))
        if lower is not None and upper is not None and inverted(lower, upper):
            dropped |= {pair.lower, pair.upper} - set(fixed)
    return [binding for binding in bindings if binding.role not in dropped]


def _with_row_numbers(roles: list[DataRole], profile: DatasetProfile, siblings: set[str]) -> list[Binding]:
    """`default_bindings` with the side-by-side columns `siblings` kept out of every role that takes labels.

    `carry_bindings` fills the open roles on a reduced view of the table, on which the wide-table rule may no
    longer hold: it passes the siblings of the whole table (review of #12204: after an undo of `.to_long()` the
    heatmap's `y` took `Mo` again).
    """
    row_numbers = row_number_columns(profile)
    bindings = _default_bindings(roles, profile, row_numbers, siblings)
    if row_numbers and any(binding.column in row_numbers for binding in bindings):
        ordinary = _default_bindings(roles, profile, set(), siblings)
        # Never fewer roles than the first reading: in `day, X` a name match would take x from the dates and leave y open.
        return (
            _row_number_on_axis(ordinary, roles, profile, row_numbers) if len(ordinary) >= len(bindings) else bindings
        )
    return bindings


def _row_number_on_axis(
    bindings: list[Binding], roles: list[DataRole], profile: DatasetProfile, row_numbers: set[str]
) -> list[Binding]:
    """`bindings` with a row number that fell on a measure swapped with the column on the axis, which the spec's
    order put first (`weight, X` for x and y): a row number is where a value sits, never the value. Only when each
    role takes the other's column: `date, X` keeps its dates on x. A role bound by its name only (`binds_by_name`)
    keeps its column: the axis's column is not named for it."""
    dtypes = {column.name: column.dtype for column in profile.columns}
    for axis in bindings:
        axis_role = resolve_role(axis.role, roles)
        if axis_role is None or not is_axis(axis_role) or axis.column in row_numbers:
            continue
        for measure in bindings:
            role = resolve_role(measure.role, roles)
            if (
                role is not None
                and measure.column in row_numbers
                and not is_axis(role)
                and not binds_by_name(role)
                and is_measure(role)
                and accepts(role, dtypes[axis.column])
                and accepts(axis_role, dtypes[measure.column])
            ):
                swapped = {
                    axis.role: Binding(role=axis.role, column=measure.column),
                    measure.role: Binding(role=measure.role, column=axis.column),
                }
                return [swapped.get(binding.role, binding) for binding in bindings]
    return bindings


def _default_bindings(
    roles: list[DataRole], profile: DatasetProfile, row_numbers: set[str], siblings: set[str]
) -> list[Binding]:
    """`default_bindings` with `row_numbers` kept out of every role that another column can fill."""
    columns = profile.columns
    used: set[str] = set()
    single: dict[str, str] = {}
    family: dict[str, list[ColumnProfile]] = {role.name: [] for role in roles if role.variadic}
    families = [role for role in roles if role.variadic and role.kinds]
    # A value per record of expanded JSON lists (a curve's temperature) is no point of the curve: on a spec with an
    # x axis it ranks like a weak measure, for x too (live test round 4 of 2026-10-15). Ordinary tables: none.
    per_group = record_values(profile) if any(is_axis(role) for role in roles if role.kinds) else set()
    keys = {name for name in per_group if _record_key(name)}
    weak = weak_measures(profile) | per_group
    ids = record_ids(profile)
    # A column of years named so is a time key, never a series of a number family: a single role may take it.
    # A weak measure the family leaves out stays reserved too: `Dauer (Minuten)` or a constant `target` is no
    # series label (review of 2026-10-15).
    reserved = {
        column.name
        for column in columns
        for owner in families
        if (tier := _tier(owner, column)) is not None
        and tier <= 1
        and year_score(column) < 2
        and column.name not in per_group  # the `id` of each curve may be the series
    }

    # A constant is no measure even when named like the role (`y2`, `size`); a year or a month named so is meant,
    # and so is a control limit, which is the same on every row.
    constants = {column.name for column in columns if profile.rows >= MIN_CONSTANT_ROWS and column.unique <= 1}

    def named_for(role: DataRole) -> list[ColumnProfile]:
        return [
            column
            for column in columns
            if not (is_measure(role) and column.name in constants and not role.name_only)
            and column.name not in row_numbers
        ]

    def takes_by_name(role: DataRole, column: ColumnProfile, name: str) -> bool:
        return (
            column.name not in used
            and _norm(column.name) == name
            and _tier(role, column) is not None
            and not (column.name in siblings and takes_labels(role))
            and _dates_may_label(role, column)
        )

    for role in roles:
        if not role.kinds:
            continue
        named = named_for(role)
        if role.variadic:
            for column in named:
                if column.name not in used and _member_of(role, column.name) and _tier(role, column) is not None:
                    if role.whole or len(family[role.name]) < MAX_VARIADIC_DEFAULT:
                        family[role.name].append(column)
                        used.add(column.name)
        else:
            for column in named:
                if takes_by_name(role, column, _norm(role.name)):
                    single[role.name] = column.name
                    used.add(column.name)
                    break
    # Then a column named as a plural role's singular (`cluster` for `clusters`), once every exact name is placed:
    # a plural role name still names one value per row.
    for role in roles:
        singular = _singular(role.name)
        if not role.kinds or role.variadic or role.name in single or singular is None:
            continue
        for column in named_for(role):
            if takes_by_name(role, column, singular):
                single[role.name] = column.name
                used.add(column.name)
                break

    # A role the plot can compute takes a column only on a clear name match (`SMA 20` for `sma`, `data/computed.py`);
    # otherwise it stays open and the plot computes it. So does a name-only role (`MACD` for `macd`), which then
    # stays open and missing. Their matches are `claims`: the other required roles pick first and rank a claimed
    # column last, so a match never takes the one column `close` or `tss` needs (review of 2026-10-15), and these
    # roles pick before the optional ones. A computed role never takes a weak measure; a name-only one does, since
    # the name says what it holds: a control limit is the same on every row.
    named_roles = [role for role in roles if binds_by_name(role) and role.kinds]

    def fits(role: DataRole, column: ColumnProfile) -> bool:
        return (role.name_only or column.name not in weak) and _tier(role, column) is not None

    claims = {
        column.name
        for role in named_roles
        for column in columns
        if fits(role, column) and match_score(role, column.name)
    }

    def bind_computed() -> None:
        # The most specific match first (`SMA Upper Band` is the upper band, not the average), then the column
        # that names the spec's window (`SMA 20` before `SMA 50`), then spec and column order.
        matches = sorted(
            (-score, window_rank(role, column.name), role_position, position, role.name, column.name)
            for role_position, role in enumerate(named_roles)
            if role.name not in single
            for position, column in enumerate(columns)
            if column.name not in used and fits(role, column) and (score := match_score(role, column.name))
        )
        for *_, role_name, column_name in matches:
            if role_name not in single and column_name not in used:
                single[role_name] = column_name
                used.add(column_name)

    order = sorted(
        (role for role in roles if role.kinds and not role.computed and not role.name_only),
        key=lambda role: (not role.required, role.variadic),  # stable: spec order inside each group
    )
    computed_bound = False
    for role in order:
        if not role.required and not computed_bound:
            bind_computed()
            computed_bound = True
        if role.variadic:
            members = family[role.name]
            fitting = sorted(
                (tier, position)
                for position, column in enumerate(columns)
                if column.name not in used
                and (tier := _tier(role, column)) is not None
                and tier <= 1
                and not _label_dates(role, column)  # a family of labels takes no dates by default
            )
            ranked_members = [
                (tier, position)
                for tier, position in fitting
                if columns[position].name not in weak
                and columns[position].name not in claims
                and columns[position].name not in row_numbers
            ]
            if not members and not ranked_members and role.required:
                # One weak member rather than none for a required family; a record's parameter before its number.
                ranked_members = sorted(fitting, key=lambda item: columns[item[1]].name in keys)[:1]
            room = len(ranked_members) if role.whole else max(0, MAX_VARIADIC_DEFAULT - len(members))
            for _, position in ranked_members[:room]:
                members.append(columns[position])
                used.add(columns[position].name)
        elif role.name not in single:
            # An axis (`x`) only skips constants and values per record: a month, a rank or a year is a fine
            # independent variable.
            if is_axis(role):
                avoid = (constants if is_measure(role) else set()) | per_group
            else:
                avoid = weak if is_measure(role) else set()
            ranked = sorted(
                (
                    column.name in row_numbers,  # row numbers only when nothing else fits
                    _constant_group(role, column),
                    column.name in avoid,
                    column.name in keys and is_measure(role),  # a record's parameter before its number
                    column.name in claims,  # a column a computed role's name matches comes last
                    _category_rank(role, column, column.name in ids),
                    tier,
                    -_rounded_similarity(role.name, column.name),
                    _code_rank(role, column, columns),
                    _year_rank(role, column),
                    _axis_word_rank(role, column, profile.list_columns),
                    position,
                    column.name,
                )
                for position, column in enumerate(columns)
                if column.name not in used
                and (tier := _tier(role, column)) is not None
                and (tier <= 1 or column.name not in reserved)
                and (role.required or (column.name not in avoid and column.name not in row_numbers))
                and not (column.name in siblings and takes_labels(role))
                and _dates_may_label(role, column)
            )
            if ranked:
                single[role.name] = ranked[0][-1]
                used.add(ranked[0][-1])
    if not computed_bound:
        bind_computed()

    position_of = {column.name: position for position, column in enumerate(columns)}
    bindings: list[Binding] = []
    for role in roles:
        if role.variadic:
            members = sorted(family[role.name], key=lambda column: position_of[column.name])
            bindings.extend(Binding(role=role.member(n), column=column.name) for n, column in enumerate(members, 1))
        elif role.name in single:
            bindings.append(Binding(role=role.name, column=single[role.name]))
    return bindings


def carry_bindings(
    bindings: list[Binding],
    roles: list[DataRole],
    profile: DatasetProfile,
    previous: DatasetProfile | None = None,
    converted: Mapping[str, str] | None = None,
    row_numbers: Collection[str] = (),
    splits: Sequence[Sequence[str]] = (),
) -> list[Binding]:
    """The bindings after the dataset changed under them (`prepare_data`, undo): the valid ones stay.

    A binding stays when its column is still in `profile` with a dtype its role accepts
    (`check_bindings` on it alone finds no error), so a column the user bound to several roles
    stays on each of them. When every binding stayed, nothing
    changes, so a role the user left unbound stays unbound, with these exceptions: a date
    column the change made (`make_date`, or `set_type` to a date; a datetime column that
    `previous`, the version before, did not have) fills an open required role that takes
    dates (owner decision of 2026-10-15: the code binds it, not the model); a number
    column a `set_type` with a new name made, or one it read as numbers in place
    (`converted`, `Prepared.converted`, its keys), fills an open required role that takes
    numbers, the conversion that role asked for (`conversions.py`, live test of
    2026-11-01), and never a role a binding holds; and a column `row_numbers` names takes
    the role `row_slot` finds. A date column or a row number the axis takes moves a number
    column off the axis to the open measure (`axis_slot`). When a binding
    went (its column dropped, renamed or re-typed), the roles without a binding are bound
    as `default_bindings` would bind them on the columns no kept binding uses: the
    defaults are computed on that reduced view, so a role whose first choice a kept
    binding holds takes its next candidate rather than staying open. A family keeps
    its members and gains the defaults' members under the next free numbers. The
    result is in the order the defaults list them.

    A converted column that a role took leaves its source (`converted`, its values) out of the
    optional roles: `Month` on `series` beside `Month (date)` on x would split the plot into
    one series per row (owner's second opinion of 2026-11-02). A required role keeps it.

    Two neighbouring number parts of one `split` (`splits`, `Prepared.splits`: `10–25`) fill an
    open lower and upper bound pair, the first the lower role and the second the upper one. A
    binding this function adds that would invert a pair (`bounds.inverted`) is left out, as in
    `default_bindings`; a binding that stays is never touched, so a pair the user bound so on
    purpose, high on the lower role, survives every change of the data.
    """
    sources = converted or {}
    kept = [binding for binding in bindings if not check_bindings([binding], roles, profile).errors]
    if len(kept) != len(bindings):
        return _without_sources(filled_bindings(kept, roles, profile), roles, sources)
    current = _row_number_placed(kept, roles, profile, row_numbers)
    fresh = _fresh_dates(current, profile, previous)
    freed = _axis_freed(current, roles, profile) if fresh else current
    dated = _new_dates(freed, roles, fresh)
    if dated:
        current = [*freed, *dated]
    current = [*current, *_new_numbers(current, roles, profile, sources, splits)]
    # Only what this function added gives way: a kept binding is the user's choice or an earlier one, never dropped.
    current = without_inverted(current, roles, profile, {binding.role for binding in kept})
    if current == kept:
        return list(bindings)
    return _without_sources(_in_spec_order(current, roles, profile), roles, sources)


def carry_by_name(bindings: Sequence[Binding], roles: list[DataRole], profile: DatasetProfile) -> list[Binding]:
    """The bindings of new data that replaces the data `bindings` were made for: what the columns meant stays.

    A replacing paste used to take the defaults, which bind in column order: the user's `x = Land area km2,
    y = Population` became `x = Population, y = Area km2` on a table that lists the population first, and the
    plot turned on its side. So each old binding's column is carried to the new column of the same meaning
    (`carried_by_name`). Every role left open gets the defaults on the columns left free (`filled_bindings`); with
    nothing carried, the result is `default_bindings`.
    """
    carried = carried_by_name(bindings, roles, profile)
    if not carried:
        return default_bindings(roles, profile)
    return filled_bindings(carried, roles, profile)


def carried_by_name(bindings: Sequence[Binding], roles: list[DataRole], profile: DatasetProfile) -> list[Binding]:
    """The old bindings whose column the new data has again (`column_matches`), each on its new column, in their
    order. The new column must fit the role without an error or a warning (`check_bindings`); a column that is there
    but no longer fits (a number column that became text) is left behind, though it is no column that went
    (`columns_gone`).
    """
    target = column_matches(bindings, profile)
    carried: list[Binding] = []
    # The warnings of the unbound table (an open role whose every column is negative) are no fault of a carry.
    # Each binding is judged with the ones carried before it, so the second role of a lower and upper bound pair
    # is left behind when the pair would come out inverted on the new data. A key the new rows repeat is a fact of
    # the rows, not of the column's meaning: the binding carries, and its warning stands (`fit_warnings`).
    allowed = set(check_bindings([], roles, profile).fit_warnings)
    for binding in bindings:
        new = target.get(binding.column)
        if new is None:
            continue
        moved = Binding(role=binding.role, column=new)
        check = check_bindings([*carried, moved], roles, profile)
        if not check.errors and set(check.fit_warnings) <= allowed:
            carried.append(moved)
    return carried


def column_matches(bindings: Sequence[Binding], profile: DatasetProfile) -> dict[str, str]:
    """Each old bound column's column in the new data, by name: the same name once normalised (`_norm`), else the
    one column whose `name_similarity` reaches `CARRY_SIMILARITY` (`Land area km2` and `Area km2`, one inside the
    other), never a tie. A new column takes the place of one old column only, the closest one: a column the user
    bound to several roles matches once for all of them, two old columns never land on one new column (the same
    series twice). An old column without a match is not in the new data."""
    old = list(dict.fromkeys(binding.column for binding in bindings))
    scored: list[tuple[float, int, str, str]] = []
    for position, name in enumerate(old):
        ranked = sorted(
            ((_carry_score(name, column.name), column.name) for column in profile.columns), key=lambda item: -item[0]
        )
        best = [item for item in ranked if item[0] >= CARRY_SIMILARITY]
        if best and (len(best) == 1 or best[0][0] > best[1][0]):
            scored.append((best[0][0], position, name, best[0][1]))
    target: dict[str, str] = {}
    taken: set[str] = set()
    for _, _, name, match in sorted(scored, key=lambda item: (-item[0], item[1])):
        if match not in taken:
            target[name] = match
            taken.add(match)
    return target


def columns_gone(bindings: Sequence[Binding], profile: DatasetProfile) -> bool:
    """Whether a column the old data was bound to is not in the new data (`column_matches`), whether or not the ones
    that are there still fit their roles: the paste answer's `columns_changed`, on which the page shows the
    remembered decisions on the new data's line, where the user can forget them (owner decision of 2026-11-08)."""
    matched = column_matches(bindings, profile)
    return any(binding.column not in matched for binding in bindings)


def _carry_score(old: str, new: str) -> float:
    """How surely column `new` is column `old` again: 1 for the same name once normalised, else `name_similarity`."""
    return 1.0 if _norm(old) == _norm(new) else name_similarity(old, new)


def _without_sources(bindings: list[Binding], roles: list[DataRole], sources: Mapping[str, str]) -> list[Binding]:
    """`bindings` without the optional roles on the source of a converted column that a role took.

    A column read in place is its own source: no second column stands beside it, so its other roles stay.
    """
    bound = {binding.column for binding in bindings}
    gone = {source for column, source in sources.items() if column in bound and source != column}

    def optional(binding: Binding) -> bool:
        role = resolve_role(binding.role, roles)
        return role is not None and not role.required

    return [binding for binding in bindings if not (binding.column in gone and optional(binding))]


def axis_slot(bindings: list[Binding], roles: list[DataRole], profile: DatasetProfile) -> AxisSlot | None:
    """The axis a new column could take when one required role stays open, else None.

    Two cases: the open role is the axis itself, or a measure is open while the axis holds a
    number column. The defaults fill the roles in spec order, so one number column sits on
    `x` and `y` stays open (owner's live test of 2026-11-02, `1,3,5,4,6,2` on a line plot): a
    new axis column then frees that column for `y`. A year or another weak measure on the
    axis stays there (`weak_measures`): it says where a value sits.
    """
    check = check_bindings(bindings, roles, profile)
    if check.errors or len(check.missing_roles) != 1:
        return None
    opened = next(role for role in roles if role.name == check.missing_roles[0])
    axes = [role for role in roles if role.required and is_axis(role) and not role.variadic and not role.computed]
    if opened in axes:
        return AxisSlot(opened)
    if "numeric" not in opened.kinds or opened.computed or opened.name_only:
        return None  # the axis's numbers are no MACD line: a name-only role takes no column it is not named for
    columns = {column.name: column for column in profile.columns}
    staying = weak_measures(profile) | row_number_columns(profile)
    for role in axes:
        held = next((binding.column for binding in bindings if binding.role == role.name), None)
        if held is None or held in staying or columns[held].dtype not in ("integer", "number"):
            continue
        return AxisSlot(role, Binding(role=opened.member(1) if opened.variadic else opened.name, column=held))
    return None


def row_slot(
    bindings: list[Binding], roles: list[DataRole], profile: DatasetProfile, new: str | None = None
) -> RowSlot | None:
    """Where row numbers would go when one required role stays open and nothing else can fill it, else None.

    A free column the open role accepts fills it, so row numbers are no slot (a pasted row number, or `new`, the
    column just made for this, excepted).

    On a required axis (`axis_slot`) they need no question: a list of values drawn by position
    is what every plotting tool draws (`plt.plot(y)`). A role that names each row
    (`ROW_LABEL_ROLES`) takes them only on a yes, decision of 2026-11-02: a number says nothing as
    a label (slices `1` to `6`), and of the 21 specs with such a role and one measure, 8 are
    distributions by group (box, violin, strip, swarm, raincloud), where it would make one
    group per row. Any other role never takes them: a measure, a date, a series.
    """
    check = check_bindings(bindings, roles, profile)
    if profile.rows < 2 or check.errors or len(check.missing_roles) != 1:
        return None
    role = next(role for role in roles if role.name == check.missing_roles[0])
    bound = {binding.column for binding in bindings} | row_number_columns(profile) | {new}
    if any(column.name not in bound and accepts(role, column.dtype) for column in profile.columns):
        return None
    slot = axis_slot(bindings, roles, profile)
    if slot is not None:
        return RowSlot(slot.role.name, True, slot.moved) if accepts(slot.role, "integer") else None
    if role.name not in ROW_LABEL_ROLES or not takes_labels(role) or not accepts(role, "integer"):
        return None
    return RowSlot(role.name, False)


def _row_number_placed(
    kept: list[Binding], roles: list[DataRole], profile: DatasetProfile, row_numbers: Collection[str]
) -> list[Binding]:
    """`kept` with the first of `row_numbers` on the role `row_slot` finds, the axis's column moved to the measure."""
    bound = {binding.column for binding in kept}
    column = next((name for name in row_numbers if name not in bound), None)
    slot = row_slot(kept, roles, profile, column) if column is not None else None
    if column is None or slot is None:
        return kept
    others = [binding for binding in kept if binding.role != slot.role]
    moved = [slot.moved] if slot.moved is not None else []
    return [*others, Binding(role=slot.role, column=column), *moved]


def _axis_freed(kept: list[Binding], roles: list[DataRole], profile: DatasetProfile) -> list[Binding]:
    """`kept` with an axis that takes dates freed for a new date column, its number column moved to the open measure."""
    slot = axis_slot(kept, roles, profile)
    if slot is None or slot.moved is None or "datetime" not in slot.role.kinds:
        return kept
    return [*(binding for binding in kept if binding.role != slot.role.name), slot.moved]


def filled_bindings(kept: list[Binding], roles: list[DataRole], profile: DatasetProfile) -> list[Binding]:
    """`kept` (valid bindings) plus the defaults for every other role on the columns `kept` leaves free.

    The second half of `carry_bindings`, and how `.to_long()` binds its new columns to the roles the
    suggestion made them for (`shape.LongSuggestion.bindings`) whatever their names: a German `Kategorie`
    or an English `Category` must not take a spec's `category` role by its name when the melted headers
    are meant for its `group` (live test round 8 of 2026-10-16). A binding that does not hold on `profile`
    (`check_bindings`) is left out, and its role is bound like any other.
    """
    kept = [binding for binding in kept if not check_bindings([binding], roles, profile).errors]
    used = {binding.column for binding in kept}
    taken = {binding.role for binding in kept}
    fixed = set(taken)
    open_roles = [role for role in roles if role.variadic or role.name not in taken]
    free = profile.model_copy(update={"columns": [column for column in profile.columns if column.name not in used]})
    # The wide-table rule is judged on the whole table and spec, never on the reduced view.
    for binding in _with_row_numbers(open_roles, free, set(label_siblings(roles, profile))):
        role = resolve_role(binding.role, roles)
        if role is not None and role.variadic:
            number = next(n for n in itertools.count(1) if role.member(n) not in taken)
            binding = Binding(role=role.member(number), column=binding.column)
        taken.add(binding.role)
        kept.append(binding)
    # A bound pair is judged with the kept bindings: a default upper bound below a kept lower one gives way.
    return _in_spec_order(without_inverted(kept, roles, profile, fixed), roles, profile)


def _fresh_dates(kept: list[Binding], profile: DatasetProfile, previous: DatasetProfile | None) -> list[ColumnProfile]:
    """The date columns that `previous` did not have and no binding holds."""
    if previous is None:
        return []
    before = {column.name for column in previous.columns if column.dtype == "datetime"}
    used = {binding.column for binding in kept}
    return [
        column
        for column in profile.columns
        if column.dtype == "datetime" and column.name not in before and column.name not in used
    ]


def _new_dates(kept: list[Binding], roles: list[DataRole], fresh: list[ColumnProfile]) -> list[Binding]:
    """Bindings of the open required roles that take dates to the new date columns `fresh`."""
    fresh = list(fresh)
    taken = {binding.role for binding in kept}
    added: list[Binding] = []
    for role in roles:
        if not fresh or not role.required or role.variadic or role.computed or role.name in taken:
            continue
        if "datetime" in role.kinds:
            column = max(fresh, key=lambda column: name_similarity(role.name, column.name))  # first on a tie
            fresh.remove(column)
            added.append(Binding(role=role.name, column=column.name))
    return added


def _new_numbers(
    kept: list[Binding],
    roles: list[DataRole],
    profile: DatasetProfile,
    converted: Mapping[str, str],
    splits: Sequence[Sequence[str]] = (),
) -> list[Binding]:
    """Bindings of the open required roles that take numbers to the number columns a conversion made (`converted`,
    each with its source).

    An open lower and upper bound pair takes two neighbouring parts of one `split` (`splits`), the first as the
    lower bound, whatever order the spec lists the two roles in (`high` before `low`), and only when the first
    neither starts nor ends above the second (`bounds.ordered`); otherwise the pair stays open. Two other columns
    of one source (two `extract`s of it) never fill a pair together. A required family without a member takes
    the column as its first member (`y1`). A name-only role (`DataRole.name_only`) takes only a column whose name
    holds it (`RSI (Zahl)` for `rsi`), the first in column order, and a pair of them never takes a split's parts.
    """
    used = {binding.column for binding in kept}
    fresh = [
        column
        for column in profile.columns
        if column.name in converted and column.dtype in ("number", "integer") and column.name not in used
    ]
    if not fresh:
        return []
    bound = {role.name for binding in kept if (role := resolve_role(binding.role, roles)) is not None}
    added: list[Binding] = []
    by_name = {role.name: role for role in roles}
    for pair in bound_pairs(roles):
        if not all(_open_measure(by_name[name], bound) for name in (pair.lower, pair.upper)):
            continue
        columns = {column.name: column for column in fresh}
        parts = next(
            (
                (columns[first], columns[second])
                for split in splits
                for first, second in itertools.pairwise(split)
                if first in columns and second in columns
            ),
            None,
        )
        if parts is None:
            continue
        # The parts of one cell belong together: the first must neither start nor end above the second
        # (`bounds.ordered`), or the cells were written high to low (`22-18`) and the pair stays open, never swapped.
        if ordered(*parts):
            added += [Binding(role=pair.lower, column=parts[0].name), Binding(role=pair.upper, column=parts[1].name)]
        bound |= {pair.lower, pair.upper}
        fresh = [column for column in fresh if column not in parts]
    for role in roles:
        if not fresh or not role.required or role.computed or role.name in bound or "numeric" not in role.kinds:
            continue
        column = next((column for column in fresh if not role.name_only or match_score(role, column.name)), None)
        if column is None:
            continue
        fresh.remove(column)
        added.append(Binding(role=role.member(1) if role.variadic else role.name, column=column.name))
    return added


def _open_measure(role: DataRole, bound: Collection[str]) -> bool:
    """A required role that takes numbers, that the plot cannot compute, that is not name-only (the parts
    `Limits min` and `Limits max` of a split are no control limits by their names) and that no binding holds."""
    return (
        role.required
        and not role.computed
        and not role.name_only
        and role.name not in bound
        and "numeric" in role.kinds
    )


def _in_spec_order(bindings: list[Binding], roles: list[DataRole], profile: DatasetProfile) -> list[Binding]:
    """In the order the defaults list them: the spec's roles, a family's members by column position."""
    role_order = {role.name: position for position, role in enumerate(roles)}
    column_order = {column.name: position for position, column in enumerate(profile.columns)}

    def place(binding: Binding) -> tuple[int, int]:
        role = resolve_role(binding.role, roles)
        return role_order.get(role.name if role else "", len(roles)), column_order.get(binding.column, 0)

    return sorted(bindings, key=place)


def check_bindings(bindings: list[Binding], roles: list[DataRole], profile: DatasetProfile) -> BindingCheck:
    """Validate bindings against the spec's roles and the dataset's columns.

    Errors: an unknown role (a variadic family is bound through its members
    `<name><n>`, never its bare name), a role bound twice, a column missing from the
    profile, a column bound to two members of one variadic family (the same series twice),
    a dtype the role's kinds do not accept (see `ACCEPTS`; also typed, as `misfits`). One column on several roles is
    valid and carries no warning (owner decision of 2026-11-04: the y and the size of a
    bubble). `missing_roles` lists the required roles without a binding, except a role
    the plot can compute (`DataRole.computed`: bound, the plot uses the column; open, it
    computes the value); a
    required variadic family needs at least one member. `warnings`: a valid binding of
    a non-negative role to a column with a negative value (`signs.sign_line`), an
    unbound non-negative role whose every fitting column that no other role holds has one,
    and a role that takes labels bound to a measurement column of a wide table
    (`label_siblings`, `sibling_line`), and a lower and upper bound pair whose lower column
    starts above the largest value of the upper one (`bounds.inverted_line`), and, last and only
    when the bindings are complete, a key of a spec that draws one value per key whose bound
    columns the rows repeat (`fidelity.repeated_key`, also as `repeated_key`).
    """
    columns = {column.name: column for column in profile.columns}
    siblings = label_siblings(roles, profile)
    errors: list[str] = []
    misfits: list[Misfit] = []
    warnings: list[str] = []
    seen_roles: set[str] = set()
    seen_columns: set[str] = set()
    members: set[tuple[str, str]] = set()  # (family, column) of every family member: a column once per family
    bound: set[str] = set()
    held: dict[str, ColumnProfile] = {}  # the column of each valid binding, by its role's binding name
    valid: list[Held] = []  # each valid binding with its role and column, in binding order
    for binding in bindings:
        role = resolve_role(binding.role, roles)
        if role is None:
            family = next((r for r in roles if r.variadic and r.name == binding.role), None)
            if family is not None:
                errors.append(f"role '{binding.role}' takes numbered members such as '{family.member(1)}'")
            else:
                errors.append(f"unknown role '{binding.role}'")
        if binding.role in seen_roles:
            errors.append(f"role '{binding.role}' is bound more than once")
        seen_roles.add(binding.role)
        column = columns.get(binding.column)
        if column is None:
            errors.append(f"column '{binding.column}' is not in the dataset")
        elif role is not None and role.variadic:
            if (role.name, column.name) in members:
                errors.append(f"column '{column.name}' is bound to more than one member of '{role.name}'")
            members.add((role.name, column.name))
        seen_columns.add(binding.column)
        if role is None or column is None:
            continue
        if not accepts(role, column.dtype):
            wanted = " or ".join(role.kinds)
            errors.append(f"role '{binding.role}' needs {wanted} data, but column '{column.name}' is {column.dtype}")
            misfits.append(Misfit(binding.role, column.name, column.dtype, role.kinds))
            continue
        bound.add(role.name)
        held[binding.role] = column
        valid.append((binding.role, role, column))
        if column.name in siblings and takes_labels(role):
            warnings.append(sibling_line(binding.role, column.name, siblings))
        if role.non_negative and has_negative(column):
            warnings.append(sign_line(binding.role, column))
        if role.computed and (line := window_line(role.name, column.name)):
            warnings.append(line)  # nothing changes silently: `SMA 200` is no 20-period band
    for pair in bound_pairs(roles):
        lower, upper = held.get(pair.lower), held.get(pair.upper)
        if lower is not None and upper is not None and inverted(lower, upper):
            warnings.append(inverted_line(pair, lower, upper))
    # An open non-negative role whose only fitting free columns are negative says why it stayed open;
    # a column another role holds is no candidate, as in `default_bindings`.
    for role in roles:
        if not role.non_negative or role.variadic or role.computed or role.name in seen_roles:
            continue
        fitting = [
            column
            for column in profile.columns
            if column.name not in seen_columns and role.kinds and accepts(role, column.dtype)
        ]
        if fitting and all(has_negative(column) for column in fitting):
            names = ", ".join(f"'{column.name}'" for column in fitting[:3])
            warnings.append(
                f"{role.name}: not bound, because every column that fits it ({names}) has negative values; "
                "this role needs values of 0 or more"
            )
    missing = [role.name for role in roles if role.required and not role.computed and role.name not in bound]
    # Only on complete bindings, since a mark is drawn only then; judged in spec order, so the spec's first key role
    # names the line.
    repeated = None
    if not errors and not missing:
        order = {role.name: position for position, role in enumerate(roles)}
        repeated = repeated_key(sorted(valid, key=lambda item: order.get(item[1].name, len(roles))), profile.rows)
    if repeated is not None:
        warnings.append(repeated.line())
    return BindingCheck(
        complete=not errors and not missing,
        errors=errors,
        missing_roles=missing,
        warnings=warnings,
        repeated_key=repeated,
        misfits=misfits,
    )


def valid_bindings(bindings: list[Binding], roles: list[DataRole], profile: DatasetProfile) -> list[Held]:
    """Each binding `check_bindings` accepts on its own (a known role, a column of the profile its role takes), with
    its role and its column's profile, in binding order: what `fidelity.left_out_line` counts."""
    columns = {column.name: column for column in profile.columns}
    valid: list[Held] = []
    for binding in bindings:
        role = resolve_role(binding.role, roles)
        column = columns.get(binding.column)
        if role is not None and column is not None and accepts(role, column.dtype):
            valid.append((binding.role, role, column))
    return valid


def resolve_role(name: str, roles: list[DataRole]) -> DataRole | None:
    """The role a binding name refers to: an exact single role, else the variadic family with the longest prefix."""
    for role in roles:
        if not role.variadic and role.name == name:
            return role
    families = [role for role in roles if role.variadic and _member_of(role, name)]
    return max(families, key=lambda role: len(role.name), default=None)


def accepts(role: DataRole, dtype: ColumnDtype) -> bool:
    """Whether a column of `dtype` may be bound to `role` (a role without kinds accepts any column)."""
    return not role.kinds or any(dtype in ACCEPTS[kind] for kind in role.kinds)


def name_similarity(role_name: str, column_name: str) -> float:
    """0 to 1: exact after normalising case and punctuation, containment, token overlap, or edit ratio."""
    a, b = _norm(role_name), _norm(column_name)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    contained = 0.8 if (len(a) >= 3 and a in b) or (len(b) >= 3 and b in a) else 0.0
    tokens_a, tokens_b = _tokens(role_name), _tokens(column_name)
    overlap = len(tokens_a & tokens_b) / len(tokens_a | tokens_b) if tokens_a and tokens_b else 0.0
    ratio = SequenceMatcher(None, a, b).ratio() * 0.9
    return max(contained, overlap, ratio)


def _member_of(role: DataRole, name: str) -> bool:
    """`name` is `<role.name><n>` with n a positive integer without leading zeros."""
    if not role.variadic or not name.startswith(role.name):
        return False
    index = name[len(role.name) :]
    return index.isascii() and index.isdigit() and not index.startswith("0")


def _tier(role: DataRole, column: ColumnProfile) -> int | None:
    """The column's rank as a default for `role`, or None: an incompatible dtype, or a negative value for a non-negative role."""
    if role.non_negative and has_negative(column):
        return None
    tiers = [ACCEPTS[kind][column.dtype] for kind in role.kinds if column.dtype in ACCEPTS[kind]]
    return min(tiers) if tiers else None


def _constant_group(role: DataRole, column: ColumnProfile) -> bool:
    """Whether `column` holds at most one distinct value and `role` groups or labels by its values.

    A categorical, text or boolean role (a series, a category, a label) split by a column
    with one value draws one group, so such a column ranks after every column with two or
    more values: `Kanton` holding only "Schweiz" never becomes the series while
    `Staatsangehörigkeit` has two values. Number and date roles keep their order.
    """
    return column.unique <= 1 and any(kind in GROUPING_KINDS for kind in role.kinds)


def numeric_text(column: ColumnProfile) -> bool:
    """A text column whose frequent values all read as numbers or dates (`7.184.003` the parse could not type)."""
    return column.dtype == "text" and bool(column.top) and all(value_like(value) for value in column.top)


def _category_rank(role: DataRole, column: ColumnProfile, record_id: bool = False) -> int:
    """The rank of `column` as a category, group or label for a role of grouping kinds only; 0 for every other role.

    A live test of 2026-10-15 bound `Bevölkerung`, a text column of 24 numbers the parse had
    not typed, as the category of a bar chart and the year as its value. For a role that
    groups or labels (and accepts no number or date), the candidates rank:

    0. a real text or boolean column of 2 to `MAX_CATEGORIES` distinct values;
    1. an integer column of years named so, or a date column (at most `MAX_CATEGORIES` dates by default),
       then 2. one whose values look like years;
    3. a text column with more distinct values;
    4. a text column of record ids (`record_id`, see `record_ids`): it names each row for a machine, so every
       other text column labels better, but it still labels better than a number;
    5. an ordinal integer column, every value of a short range (`Quartal` 1 to 4, `_ordinal`);
    6. another integer column of at most `MAX_CATEGORIES` distinct values;
    7. a text column of numbers (`numeric_text`), then 8. any other integer column (a measure).

    A year of an event of each row (`temporal.event_year`: `Founded`, `Year founded`) is no time key here, so it
    ranks as an ordinary integer column: a bar per founding year would add up unrelated rows.
    """
    if not role.kinds or any(kind not in GROUPING_KINDS for kind in role.kinds):
        return 0
    if column.dtype in ("text", "boolean") and not numeric_text(column):
        if record_id:
            return 4
        return 0 if column.unique <= MAX_CATEGORIES else 3
    if column.dtype == "datetime":
        # Dates label too since `2025-01` reads as a date (live test round 7 of 2026-10-16), but after a real
        # category: `ts, host, latency` keeps `host` as the bars (review of #12204). More than `MAX_CATEGORIES`
        # dates are never a default (`_label_dates`).
        return 1
    if column.dtype == "integer":
        score = 0 if event_year(column) else year_score(column)
        if score:
            return 3 - score
        if _ordinal(column):
            return 5
        return 6 if column.unique <= MAX_CATEGORIES else 8
    return 7


def record_ids(profile: DatasetProfile) -> set[str]:
    """The text columns that identify each row for a machine: every filled cell distinct, under an id name.

    The name holds an id word (`RECORD_ID_WORDS`, split at spaces, punctuation and camel case: `Organization Id`,
    `user_id`, `orgId`), and no two rows share a value. As a category such a column makes one bar per row labelled
    `FAB0d41d5b5d22c`, so a role that groups or labels ranks it after every other text column (`_category_rank`);
    a column of country codes or versions keeps its rank, since a reader understands those.
    """
    return {
        column.name
        for column in profile.columns
        if column.dtype == "text"
        and column.unique >= 2
        and column.unique == profile.rows - column.missing
        and _words(column.name) & RECORD_ID_WORDS
    }


def _label_dates(role: DataRole, column: ColumnProfile) -> bool:
    """A datetime column for a role that takes it only as labels (`categorical`, `text`, not `datetime`)."""
    return column.dtype == "datetime" and "datetime" not in role.kinds


def _dates_may_label(role: DataRole, column: ColumnProfile) -> bool:
    """Whether the defaults may give a role that takes dates only as labels this date column: a required role and
    at most `MAX_CATEGORIES` dates (review of #12204: 20,000 timestamps became a stacked bar's components), or a
    column of months of any length, which bound as text before the parser read `Nov 2026` as dates (owner's second
    opinion of 2026-11-02: 70 months left a bar chart's category open). Any other column, and any role that takes
    `datetime`, passes."""
    if not _label_dates(role, column):
        return True
    return role.required and (column.unique <= MAX_CATEGORIES or column.monthly is True)


def _ordinal(column: ColumnProfile) -> bool:
    """An integer column that numbers steps (`Quartal` 1 to 4, `Monat` 1 to 12): every value of a short range."""
    if not isinstance(column.min, float | int) or not isinstance(column.max, float | int):
        return False
    span = int(column.max - column.min) + 1
    return 2 <= column.unique == span <= MAX_CATEGORIES


def _year_rank(role: DataRole, column: ColumnProfile) -> int:
    """For a number role, years last: the value of a bar or a y is a measure, not the year (live test of 2026-10-15).

    A role that also takes dates (`x (datetime/numeric)`) is a time axis, and so is an axis
    role (`is_axis`, review of 2026-10-15): years rank first among the number columns
    there. Every other role keeps its order (0).
    """
    if "numeric" not in role.kinds:
        return 0
    score = year_score(column)
    return -score if "datetime" in role.kinds or is_axis(role) else score


def _axis_word_rank(role: DataRole, column: ColumnProfile, list_columns: list[str] | None) -> int:
    """For an axis role, 0 for a list column named like an independent variable (`AXIS_WORDS`), else 1.

    Only in a table expanded from JSON list fields (`list_columns`); every other table and
    every other role keep their order (0). Years come before it (`_year_rank`).
    """
    if not list_columns or not is_axis(role) or column.name not in list_columns:
        return 0
    return 0 if _words(column.name) & AXIS_WORDS else 1


def record_values(profile: DatasetProfile) -> set[str]:
    """The number columns of an expanded table that hold one value per record, not a point of its curve.

    A table expanded from JSON records with list fields (`DatasetProfile.list_columns`)
    repeats each record's other fields on every row of its points: the temperature of a
    curve, its `id`. They may split or label the series, but as the x of a line or one of
    its measures they draw one value per curve (live test round 4 of 2026-10-15). A column
    named like an axis (`AXIS_WORDS`) is never one, and an ordinary table has none (review
    of #12197: `step, target, reading` or `country, year, quota, exports` bind as before).
    """
    listed = set(profile.list_columns or ())
    if not listed:
        return set()
    return {
        column.name
        for column in profile.columns
        if column.name not in listed and column.dtype in ("integer", "number") and not _words(column.name) & AXIS_WORDS
    }


def _record_key(name: str) -> bool:
    """A column named like the number of a record (`record_id`, `id`, `Kanal`; `RECORD_KEY_WORDS`)."""
    return bool(_words(name) & RECORD_KEY_WORDS)


def _words(name: str) -> set[str]:
    return set(_WORDS.findall(_CAMEL.sub(" ", name).casefold()))


def is_measure(role: DataRole) -> bool:
    """A role whose values are measured amounts (`y`, `value`, `size`): it takes numbers and no dates."""
    return "numeric" in role.kinds and "datetime" not in role.kinds


def is_axis(role: DataRole) -> bool:
    """The independent axis of a number plot (`x`, `x_values`): a month, a rank or a year is a fine x.

    It skips only constants by default, never a weak measure such as `Month` (scatter of
    `Month, Temperature`: x is the month, review of 2026-10-15).
    """
    return role.name == "x" or role.name.startswith("x_")


def weak_measures(profile: DatasetProfile) -> set[str]:
    """The columns that are no measure, although they hold numbers: a constant, years, a part of a date, or the
    year of an event of each row.

    A measure role (`is_measure`) ranks them after every other fitting column, an optional
    one never takes them, and a number family takes them only when it would otherwise stay
    empty: a column with one distinct value draws a flat line (live test of 2026-10-15:
    `decimal`, all 0, bound as `y2` of a World Bank table), and a year or a month is where
    a value sits, not the value. So is a founding or construction year (`temporal.event_year`:
    `Founded` beside `Number of employees`), which names no year word and holds no run of years. A
    column is constant only in a table of at least `MIN_CONSTANT_ROWS` rows: two equal values in a
    two-row table say little.
    """
    columns = profile.columns
    has_year = any(year_score(column) for column in columns)
    constant = profile.rows >= MIN_CONSTANT_ROWS
    return {
        column.name
        for column in columns
        if column.dtype in ("integer", "number")
        and (
            (constant and column.unique <= 1)
            or year_score(column)
            or event_year(column)
            or date_part(column, has_year=has_year)
        )
    }


def code_like(column: ColumnProfile) -> bool:
    """A text column of codes: named so (`country.id`, `iso3code`), or its frequent values are short capitals (`AT`, `CHE`)."""
    if column.dtype != "text":
        return False
    words = set(_WORDS.findall(_CAMEL.sub(" ", column.name).casefold()))
    if words & CODE_WORDS or any(word.endswith("code") for word in words):
        return True
    return bool(column.top) and all(_CODE_VALUE.fullmatch(value) for value in column.top if isinstance(value, str))


def _code_rank(role: DataRole, column: ColumnProfile, columns: list[ColumnProfile]) -> int:
    """1 for a column of codes beside its name column; else 0.

    Only for a role of grouping kinds (a series, a category, a label): the legend and the
    axis read `Austria` better than `AT` (live test of 2026-10-15, a World Bank table with
    `country.id` and `country.value`). The name column must be related by its name, the
    same stem once the code and name words are taken off (`country.id` and `country.value`,
    `product_code` and `product_name`, `countryiso3code` and `country`), and partition the
    rows the same way, as far as the profile tells: the same number of distinct values and
    of missing cells. Equal counts alone are no relation (`Status` and `Line`, review of
    2026-10-15). The rank comes after name similarity, so a role named like the code column
    keeps it unless the name column is as similar.
    """
    if not role.kinds or any(kind not in GROUPING_KINDS for kind in role.kinds) or not code_like(column):
        return 0
    stem = _stem(column.name, CODE_WORDS)
    twin = any(
        other.name != column.name
        and other.dtype == "text"
        and not numeric_text(other)
        and not code_like(other)
        and other.unique == column.unique
        and other.missing == column.missing
        and _related(stem, _stem(other.name, NAME_WORDS))
        for other in columns
    )
    return 1 if twin else 0


def _stem(name: str, drop: frozenset[str]) -> str:
    """A column name without its code or name words, normalised: `country.id` is `country`, `iso3code` `iso3`."""
    words = _WORDS.findall(_CAMEL.sub(" ", name).casefold())
    kept = [word.removesuffix("code") for word in words if word not in drop]
    return _norm("".join(kept))


def _related(code_stem: str, name_stem: str) -> bool:
    """Two stems of at least three characters, one inside the other (`countryiso3` holds `country`)."""
    if len(code_stem) < 3 or len(name_stem) < 3:
        return False
    return code_stem in name_stem or name_stem in code_stem


def _rounded_similarity(role_name: str, column_name: str) -> float:
    similarity = name_similarity(role_name, column_name)
    return round(similarity, 2) if similarity >= MIN_NAME_SIMILARITY else 0.0


def _norm(name: str) -> str:
    return _NOT_ALNUM.sub("", name.casefold())


def _singular(role_name: str) -> str | None:
    """The normalised singular of a role named in a plain plural (`clusters` gives `cluster`, `labels` gives
    `label`), or None: never for a short name or one ending in `ss`, `us` or `is` (`class`, `radius`, `axis`), and
    never the other way, so a plural column (`values`, `xs`) never takes a singular role by its name."""
    name = _norm(role_name)
    if len(name) <= 3 or not name.endswith("s") or name.endswith(("ss", "us", "is")):
        return None
    return name[:-1]


def mark_whole(roles: list[DataRole], spec_id: str) -> list[DataRole]:
    """The roles with `whole` set for the families `WHOLE_FAMILIES` lists for `spec_id`."""
    listed = WHOLE_FAMILIES.get(spec_id, frozenset())
    return [replace(role, whole=role.name in listed) for role in roles]


def _tokens(name: str) -> set[str]:
    return {token for token in _NOT_ALNUM.split(_CAMEL.sub(" ", name).casefold()) if token}
