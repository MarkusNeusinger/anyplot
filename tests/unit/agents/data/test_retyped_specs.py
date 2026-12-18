"""The chat's bindings on the specs retyped from matrices to flat tables (#22665): a row group that follows its row
label, families bound whole, the singular `cluster`, the partial dependence band bound only by name, and a pasted
clustered matrix with a group column.

The roles come from this checkout's spec files, marked as a session marks them: the session snapshots the other
agents tests build come from the pinned catalogue (`tests/catalogue_pin.py`), which still has the matrix roles.
"""

import random
from dataclasses import replace
from pathlib import Path

from pydantic import TypeAdapter

from agents.anyplot.data.bindings import (
    MAX_VARIADIC_DEFAULT,
    WHOLE_FAMILIES,
    _singular,
    check_bindings,
    default_bindings,
    filled_bindings,
    valid_bindings,
)
from agents.anyplot.data.fidelity import FOLLOWING_ROLES, key_aggregate, left_out_line
from agents.anyplot.data.parse import parse_dataset
from agents.anyplot.data.prepare import Operation, apply_operations
from agents.anyplot.data.shape import long_suggestion
from agents.anyplot.schemas import Binding
from agents.anyplot.session_state import CatalogueSnapshot
from core.spec_roles import DataRole, data_bullets, parse_roles


PLOTS = Path(__file__).parents[4] / "plots"


def roles_of(spec_id: str) -> list[DataRole]:
    bullets = data_bullets((PLOTS / spec_id / "specification.md").read_text(encoding="utf-8"))
    return CatalogueSnapshot(spec_id=spec_id, title=spec_id, data_roles=bullets, code="pass").roles()


def bound(spec_id: str, text: str) -> dict[str, str]:
    return {
        binding.role: binding.column for binding in default_bindings(roles_of(spec_id), parse_dataset(text).profile)
    }


def measurements(header: str, columns: int, rows: int = 30) -> str:
    """A label column `header` and `columns` distinct, varied number columns."""
    rng = random.Random(7)
    head = ",".join([header, *(f"m{index}" for index in range(columns))])
    body = "".join(
        ",".join([f"S{row}", *(f"{rng.gauss(0, 1):.3f}" for _ in range(columns))]) + "\n" for row in range(rows)
    )
    return f"{head}\n{body}"


class TestRowGroup:
    CELLS = "Gene,Sample,Expression,Pathway\n" + "".join(
        f"G{g},S{s},{g - s},{'P1' if g < 2 else 'P2'}\n" for g in range(3) for s in range(4)
    )

    def test_every_following_role_is_an_optional_role_of_its_spec_beside_its_target(self) -> None:
        for spec_id, following in FOLLOWING_ROLES.items():
            roles = {role.name: role for role in roles_of(spec_id)}
            for name, target in following.items():
                assert name in roles and not roles[name].required, (spec_id, name)
                assert target in roles, (spec_id, target)
                assert roles[name].follows == target

    def test_a_grouped_duplicate_cell_still_repeats_the_pair(self) -> None:
        """The group is one value per row label, so it does not multiply the cells the pair can name."""
        roles, profile = roles_of("heatmap-clustered"), parse_dataset(self.CELLS + "G0,S0,7,P1\n").profile
        bindings = default_bindings(roles, profile)
        assert {binding.role: binding.column for binding in bindings}["row_group"] == "Pathway"

        repeated = check_bindings(bindings, roles, profile).repeated_key

        assert repeated is not None
        assert (set(repeated.roles), repeated.combinations, repeated.rows) == ({"x", "y"}, 12, 13)
        # Combining the pair would drop the group column, so the server leaves the rows to the user's choice.
        assert key_aggregate(valid_bindings(bindings, roles, profile), repeated, "heatmap-clustered") is None

    def test_a_grid_without_duplicates_repeats_nothing(self) -> None:
        roles, profile = roles_of("heatmap-clustered"), parse_dataset(self.CELLS).profile

        assert check_bindings(default_bindings(roles, profile), roles, profile).repeated_key is None

    def test_a_group_coded_in_numbers_is_never_combined_as_a_value(self) -> None:
        """Summing a duplicated cell would turn group 1 into group 2 there: the server leaves the rows alone."""
        text = "Gene,Sample,Expression,row_group\n" + "".join(
            f"G{g},S{s},{g - s},{1 if g < 2 else 2}\n" for g in range(3) for s in range(4)
        )
        roles, profile = roles_of("heatmap-clustered"), parse_dataset(text + "G0,S0,7,1\n").profile
        bindings = [
            Binding(role="y", column="Gene"),
            Binding(role="x", column="Sample"),
            Binding(role="value", column="Expression"),
            Binding(role="row_group", column="row_group"),
        ]
        repeated = check_bindings(bindings, roles, profile).repeated_key
        assert repeated is not None

        held = valid_bindings(bindings, roles, profile)
        assert key_aggregate(held, repeated, "heatmap-clustered") is None
        assert key_aggregate(held, repeated, "heatmap-clustered", "sum") is None


class TestWholeFamilies:
    def test_every_whole_family_is_a_family_of_its_spec(self) -> None:
        for spec_id, names in WHOLE_FAMILIES.items():
            roles = {role.name: role for role in roles_of(spec_id)}
            for name in names:
                assert roles[name].variadic and roles[name].whole, (spec_id, name)

    def test_fifteen_variables_all_enter_the_correlation(self) -> None:
        text = measurements("Day", 15)
        members = [role for role in bound("heatmap-correlation", text) if role.startswith("variable_")]

        assert len(members) == 15 > MAX_VARIADIC_DEFAULT

    def test_fifteen_features_all_enter_both_dendrograms(self) -> None:
        text = measurements("Sample", 15)
        for spec_id in ("dendrogram-basic", "dendrogram-radial"):
            members = [role for role in bound(spec_id, text) if role.startswith("feature_")]
            assert len(members) == 15, spec_id

    def test_a_family_of_series_keeps_its_cap(self) -> None:
        text = measurements("Day", 15)
        members = [role for role in bound("scatter-matrix", text) if role.startswith("variable_")]

        assert len(members) == MAX_VARIADIC_DEFAULT


class TestClusters:
    @staticmethod
    def table(header: str, value) -> str:
        return f"Sample,{header},a,b,c\n" + "".join(
            f"S{i},{value(i)},{i * 1.1:.1f},{i * 0.5:.1f},{10 - i:.1f}\n" for i in range(12)
        )

    def test_a_numeric_column_named_cluster_binds_the_clusters_role(self) -> None:
        bindings = bound("dendrogram-radial", self.table("cluster", lambda i: i % 3))

        assert bindings["clusters"] == "cluster"
        assert "cluster" not in [column for role, column in bindings.items() if role.startswith("feature_")]

    def test_a_numeric_column_named_clusters_binds_it_too(self) -> None:
        assert bound("dendrogram-radial", self.table("clusters", lambda i: i % 3))["clusters"] == "clusters"

    def test_a_text_group_column_binds_by_its_kind(self) -> None:
        assert bound("dendrogram-radial", self.table("Species", lambda i: f"C{i % 3}"))["clusters"] == "Species"

    def test_the_named_column_wins_over_a_competing_text_column(self) -> None:
        """A text column fits `clusters` at a better tier than an integer one, so only the name puts `cluster` there."""
        text = "Sample,Region,cluster,a,b\n" + "".join(
            f"S{i},R{i % 4},{i % 3},{i * 1.1:.1f},{i * 0.5:.1f}\n" for i in range(12)
        )
        bindings = bound("dendrogram-radial", text)

        assert bindings["clusters"] == "cluster"
        assert "Region" not in bindings.values()


class TestSingularNames:
    """A column named as a plural role's singular binds it, after every exact name: never the other way round, and
    never for a name whose `s` is no plural."""

    @staticmethod
    def bind(bullets: list[str], header: str) -> dict[str, str]:
        roles = parse_roles(bullets)
        text = (
            header
            + "\n"
            + "".join(
                ",".join(f"{row + col * 0.5}" for col in range(len(header.split(",")))) + "\n" for row in range(6)
            )
        )
        return {b.role: b.column for b in default_bindings(roles, parse_dataset(text).profile)}

    def test_the_singular_of_a_plain_plural_only(self) -> None:
        assert (_singular("clusters"), _singular("labels")) == ("cluster", "label")
        assert [_singular(name) for name in ("class", "axis", "radius", "xs", "ys", "x", "value")] == [None] * 7

    def test_a_plural_column_never_takes_a_singular_role_before_the_exact_one(self) -> None:
        bullets = ["`x` (numeric) - position", "`value` (numeric) - measure"]

        assert self.bind(bullets, "values,value,x") == {"x": "x", "value": "value"}
        assert self.bind(bullets, "xs,x,value") == {"x": "x", "value": "value"}

    def test_an_exact_name_outranks_a_singular_one(self) -> None:
        bullets = ["`cluster` (numeric) - one id", "`clusters` (numeric) - another id"]

        assert self.bind(bullets, "cluster,clusters") == {"cluster": "cluster", "clusters": "clusters"}


class TestCriticalSpeeds:
    def test_critical_speeds_on_their_own_rows_leave_no_row_out(self) -> None:
        """A computed role's empty cells are no rows left out, so the speeds may stand on a few rows of their own."""
        text = "Speed,Mode 1,Mode 2,Engine order,Critical speed\n" + "".join(
            f"{i * 100},{20 + i * 0.1:.1f},{50 - i * 0.1:.1f},{i + 1 if i < 3 else ''},{1000 + i * 500 if i < 6 else ''}\n"
            for i in range(40)
        )
        roles, profile = roles_of("campbell-basic"), parse_dataset(text).profile
        bindings = default_bindings(roles, profile)
        assert {b.role: b.column for b in bindings}["critical_speeds"] == "Critical speed"

        assert left_out_line(valid_bindings(bindings, roles, profile), "campbell-basic", roles, profile.rows) is None


class TestPartialDependenceBand:
    def test_ice_columns_stay_unbound(self) -> None:
        text = "feature_values,partial_dependence,ice_1,ice_2\n" + "".join(
            f"{i},{i * 0.5},{i * 0.4},{i * 0.6}\n" for i in range(10)
        )

        assert bound("pdp-basic", text) == {
            "feature_values": "feature_values",
            "partial_dependence": "partial_dependence",
        }

    def test_a_named_band_binds(self) -> None:
        for lower, upper in (("95% CI lower", "95% CI upper"), ("Lower bound", "Upper bound")):
            text = f"Spend,Units,{lower},{upper}\n" + "".join(f"{i},{i * 0.5},{i * 0.4},{i * 0.6}\n" for i in range(10))
            bindings = bound("pdp-basic", text)
            assert (bindings["ci_lower"], bindings["ci_upper"]) == (lower, upper)


class TestPastedClusteredMatrix:
    @staticmethod
    def wide(first: str, second: str) -> str:
        rows = [(f"G{i}", "P1" if i < 4 else "P2") for i in range(8)]
        cells = {"Gene": 0, "Pathway": 1}
        return f"{first},{second},Ctrl,TreatA,TreatB\n" + "".join(
            f"{row[cells[first]]},{row[cells[second]]},{i * 0.3:.1f},{-i * 0.2:.1f},{i * 0.5 - 1:.1f}\n"
            for i, row in enumerate(rows)
        )

    def test_the_group_column_is_kept_and_bound_in_either_order(self) -> None:
        roles = roles_of("heatmap-clustered")
        for first, second in (("Gene", "Pathway"), ("Pathway", "Gene")):
            text = self.wide(first, second)
            suggestion = long_suggestion(roles, parse_dataset(text).profile)
            assert suggestion is not None
            # The row labels first, then their group, whatever the column order.
            assert suggestion.keys == ["Gene", "Pathway"] and suggestion.columns == ["Ctrl", "TreatA", "TreatB"]

            operations = TypeAdapter(list[Operation]).validate_python([suggestion.operation()])
            prepared = apply_operations(parse_dataset(text), operations)
            parsed = parse_dataset(prepared.csv, text_columns=prepared.text_columns)
            bindings = {b.role: b.column for b in filled_bindings(suggestion.bindings(), roles, parsed.profile)}

            assert bindings == {
                "y": "Gene",
                "x": suggestion.names_to,
                "value": suggestion.values_to,
                "row_group": "Pathway",
            }

    def test_the_followed_role_holds_the_row_labels_in_either_spec_order(self) -> None:
        """With `x` listed first, the group still follows `y`: the row labels go to `y`, the melted headers to `x`."""
        bullets = [
            "`x` (string) - the column label",
            "`y` (string) - the row label",
            "`value` (numeric) - the cell value",
            "`row_group` (categorical, optional) - the group of the row label",
        ]
        roles = [replace(role, follows="y") if role.name == "row_group" else role for role in parse_roles(bullets)]

        suggestion = long_suggestion(roles, parse_dataset(self.wide("Gene", "Pathway")).profile)

        assert suggestion is not None
        assert suggestion.names_role == "x"
        assert suggestion.kept == (("y", "Gene"), ("row_group", "Pathway"))

    def test_a_group_coded_in_numbers_is_kept_not_melted(self) -> None:
        """`row_group` holds integers, so the row labels are found on their own, and the group still stays a key."""
        text = "Gene,row_group,Ctrl,TreatA,TreatB\n" + "".join(
            f"G{i},{1 if i < 4 else 2},{i * 0.3:.1f},{-i * 0.2:.1f},{i * 0.5 - 1:.1f}\n" for i in range(8)
        )
        roles = roles_of("heatmap-clustered")
        suggestion = long_suggestion(roles, parse_dataset(text).profile)
        assert suggestion is not None
        assert (suggestion.keys, suggestion.columns) == (["Gene", "row_group"], ["Ctrl", "TreatA", "TreatB"])

        operations = TypeAdapter(list[Operation]).validate_python([suggestion.operation()])
        prepared = apply_operations(parse_dataset(text), operations)
        parsed = parse_dataset(prepared.csv, text_columns=prepared.text_columns)
        bindings = {b.role: b.column for b in filled_bindings(suggestion.bindings(), roles, parsed.profile)}

        assert (bindings["y"], bindings["row_group"]) == ("Gene", "row_group")

    def test_a_heatmap_without_a_group_role_gets_no_offer_for_two_text_columns(self) -> None:
        assert long_suggestion(roles_of("heatmap-basic"), parse_dataset(self.wide("Gene", "Pathway")).profile) is None

    def test_the_offer_without_a_group_column_binds_nothing_extra(self) -> None:
        text = "Gene,Ctrl,TreatA,TreatB\n" + "".join(f"G{i},{i * 0.3:.1f},{-i * 0.2:.1f},{i:.1f}\n" for i in range(6))
        suggestion = long_suggestion(roles_of("heatmap-clustered"), parse_dataset(text).profile)

        assert suggestion is not None
        assert suggestion.bindings() == [
            Binding(role="x", column=suggestion.names_to),
            Binding(role="value", column=suggestion.values_to),
        ]
