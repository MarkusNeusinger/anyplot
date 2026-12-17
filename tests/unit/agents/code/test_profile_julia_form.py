"""Tests for agents/anyplot/code/profiles/julia/form.py: Julia (Makie) adaptable-code form checker and CLI."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

import pytest

from agents.anyplot.code.profiles.julia.form import (
    JULIA_CHECKER_VERSION,
    _read_names,
    check,
    check_source,
    format_report,
    main,
    run_report,
)
from agents.anyplot.code.profiles.julia.regions import find_regions
from agents.anyplot.code.treesitter import Source
from core.adaptability import CHECKER_VERSION
from core.defects import DEFECT_RE
from core.palette import IMPRINT
from core.spec_roles import MAP_SPECS, Shape, parse_roles


BAR_GROUPED_ROLES = parse_roles(
    [
        "`category` (categorical) - Labels for each group of bars on the x-axis",
        "`group` (categorical) - The different series being compared",
        "`value` (numeric) - Heights of the bars representing the measured quantity",
    ]
)
SCATTER_ROLES = parse_roles(["`x` (numeric) - horizontal", "`y` (numeric) - vertical"])

PALETTE_VECTOR = (
    "const IMPRINT_PALETTE = [\n"
    + "    "
    + ", ".join(f'colorant"{c}"' for c in IMPRINT[:4])
    + ",\n    "
    + ", ".join(f'colorant"{c}"' for c in IMPRINT[4:])
    + ",\n]\n"
)

HEAD = (
    textwrap.dedent("""\
        using CairoMakie
        using Colors
        using DataFrames
        using Random

        # Theme tokens
        const THEME    = get(ENV, "ANYPLOT_THEME", "light")
        const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
        const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
        const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
        """)
    + PALETTE_VECTOR
    + textwrap.dedent("""\

        # Columns: set these to your table's column names
        const QUARTER = "Quarter"               # role: category
        const PRODUCT_LINE = "Product line"     # role: group
        const SALES = "Sales (thousand USD)"    # role: value
        """)
)

# Verbatim from prompts/library/makie.md ("Data block")
BLOCK = textwrap.dedent("""
    # Data: replace this block with your own table, for example df = CSV.read("sales.csv", DataFrame)
    df = DataFrame(
        QUARTER => repeat(["Q1", "Q2", "Q3", "Q4"], 3),
        PRODUCT_LINE => repeat(["Electronics", "Clothing", "Home & Garden"]; inner = 4),
        SALES => [245, 312, 287, 425, 178, 195, 285, 310, 125, 210, 195, 165],
    )

    # Plot: reads only df and the constants above
""")

PLOT = textwrap.dedent("""\
    fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
    quarters = unique(df[!, QUARTER])
    lines = unique(df[!, PRODUCT_LINE])
    x = [findfirst(==(q), quarters) for q in df[!, QUARTER]]
    group = [findfirst(==(l), lines) for l in df[!, PRODUCT_LINE]]
    ax = Axis(fig[1, 1]; xlabel = QUARTER, ylabel = SALES, xticks = (1:length(quarters), quarters), title = "bar-grouped · julia · makie · anyplot.ai")
    barplot!(ax, x, df[!, SALES]; dodge = group, color = IMPRINT_PALETTE[group])
    Legend(fig[1, 2], [PolyElement(color = IMPRINT_PALETTE[i]) for i in eachindex(lines)], lines, PRODUCT_LINE)
""")

TAIL = textwrap.dedent("""\
    save("plot-$(THEME).png", fig; px_per_unit = 2)
""")


def jl_source(extra: str = "", *, head: str = HEAD, block: str = BLOCK, plot: str = PLOT, tail: str = TAIL) -> str:
    """Assemble the passing Makie skeleton with optional extra plot statements."""
    return head + block + plot + textwrap.dedent(extra) + tail


def check_jl(code: str, *, spec_id: str = "bar-grouped", roles=BAR_GROUPED_ROLES, shape: Shape = "table"):
    return check_source(code, spec_id, roles=roles, shape=shape)


def classes_of(record) -> set[str]:
    return {finding.cls for finding in record.findings}


def by_class(record, cls: str) -> list:
    return [finding for finding in record.findings if finding.cls == cls]


class TestSkeletons:
    def test_makie_data_block_skeleton_verbatim_passes(self) -> None:
        verbatim_plot = textwrap.dedent("""\
            quarters = unique(df[!, QUARTER])
            lines = unique(df[!, PRODUCT_LINE])
            x = [findfirst(==(q), quarters) for q in df[!, QUARTER]]
            group = [findfirst(==(l), lines) for l in df[!, PRODUCT_LINE]]
            ax = Axis(fig[1, 1]; xlabel = QUARTER, ylabel = SALES, xticks = (1:length(quarters), quarters))
            barplot!(ax, x, df[!, SALES]; dodge = group, color = IMPRINT_PALETTE[group])
            Legend(fig[1, 2], [PolyElement(color = IMPRINT_PALETTE[i]) for i in eachindex(lines)], lines, PRODUCT_LINE)
        """)
        record = check_jl(jl_source(plot=verbatim_plot))
        assert record.status == "pass"
        assert record.findings == []
        assert record.constants == {"category": "QUARTER", "group": "PRODUCT_LINE", "value": "SALES"}
        assert record.color_role == "group"
        assert record.block is not None

    def test_makie_script_skeleton_single_series_passes(self) -> None:
        code = (
            textwrap.dedent("""\
                using CairoMakie
                using Colors
                using DataFrames
                using Random

                # Theme tokens
                const THEME    = get(ENV, "ANYPLOT_THEME", "light")
                const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
                const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
                const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
                """)
            + PALETTE_VECTOR
            + textwrap.dedent("""\
                # Columns: set these to your table's column names
                const STUDY_HOURS = "Study hours per day"  # role: x
                const EXAM_SCORE = "Exam score (%)"        # role: y

                # Data: replace this block with your own table, for example df = CSV.read("scores.csv", DataFrame)
                Random.seed!(42)
                hours = 6 .+ 2 .* randn(100)
                df = DataFrame(STUDY_HOURS => hours, EXAM_SCORE => hours .* 8 .+ 5 .* randn(100) .+ 30)

                # Plot: reads only df and the constants above
                fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
                ax = Axis(
                    fig[1, 1];
                    title = "scatter-basic · julia · makie · anyplot.ai",
                    xlabel = STUDY_HOURS,
                    ylabel = EXAM_SCORE,
                    backgroundcolor = PAGE_BG,
                )
                scatter!(ax, df[!, STUDY_HOURS], df[!, EXAM_SCORE]; color = IMPRINT_PALETTE[1], markersize = 12, strokewidth = 0)
                """)
            + TAIL
        )
        record = check_jl(code, spec_id="scatter-basic", roles=SCATTER_ROLES)
        assert record.status == "pass"
        assert record.findings == []
        assert record.color_role is None

    def test_records_carry_the_julia_checker_version_not_python_s(self) -> None:
        excluded = check_source("using CairoMakie\n", sorted(MAP_SPECS)[0], roles=[])
        records = [check_jl(jl_source()), check_jl("x = (\n"), excluded]
        assert [record.status for record in records] == ["pass", "fail", "excluded"]
        assert {record.to_dict()["version"] for record in records} == {JULIA_CHECKER_VERSION}
        assert JULIA_CHECKER_VERSION != CHECKER_VERSION

    def test_deeply_nested_expression_does_not_overflow_stack(self) -> None:
        nested = "val = " + "(" * 800 + "1" + ")" * 800 + "\n"
        record = check_jl(jl_source(extra=nested))
        assert record.status == "pass"


class TestMustPassIdioms:
    def test_mutating_data_calls_seed_push_and_sort_inside_block_pass(self) -> None:
        """Mutation target for layout: treating every `!` call as a plotting call must turn this red."""
        block = textwrap.dedent("""
            # Data: replace this block with your own table
            Random.seed!(42)
            raw_q = ["Q4", "Q2", "Q1"]
            push!(raw_q, "Q3")
            sort!(raw_q)
            df = DataFrame(
                QUARTER => repeat(raw_q, 3),
                PRODUCT_LINE => repeat(["Electronics", "Clothing", "Home & Garden"]; inner = 4),
                SALES => [245, 312, 287, 425, 178, 195, 285, 310, 125, 210, 195, 165],
            )

            # Plot: reads only df and the constants above
        """)
        record = check_jl(jl_source(block=block))
        assert record.status == "pass"
        assert by_class(record, "layout") == []

    @pytest.mark.parametrize(
        "stmt", ["Random.seed!(42)", 'buf = ["Q1"]; push!(buf, "Q2")', 'buf = ["Q2", "Q1"]; sort!(buf)']
    )
    def test_individual_mutating_data_calls_inside_block_pass(self, stmt: str) -> None:
        block = f"\n# Data\n{stmt}\n" + BLOCK.split("\n", 2)[2]
        record = check_jl(jl_source(block=block))
        assert record.status == "pass"
        assert by_class(record, "layout") == []

    def test_helper_function_above_data_block_passes_layout(self) -> None:
        helper = "draw_ref!(ax, y) = hlines!(ax, [y]; linestyle = :dash)\n"
        record = check_jl(jl_source(head=HEAD + helper))
        assert record.status == "pass"
        assert by_class(record, "layout") == []

    def test_set_theme_above_data_block_passes(self) -> None:
        setup = "set_theme!(Theme(fontsize = 14, Axis = (spinewidth = 0.8,)))\nupdate_theme!(fontsize = 15)\n"
        record = check_jl(jl_source(head=HEAD + setup))
        assert record.status == "pass"
        assert by_class(record, "layout") == []

    def test_second_plot_comment_further_down_passes(self) -> None:
        record = check_jl(jl_source(extra="# Plot: callouts and reference lines\n"))
        assert record.status == "pass"
        assert by_class(record, "layout") == []

    def test_column_width_allows_keyword_named_tuple_and_plot_object_property(self) -> None:
        roles = parse_roles(["`x` (categorical) - category", "`width` (numeric) - bar width column"])
        head = (
            HEAD.split("# Columns:")[0]
            + '# Columns\nconst CAT = "x"        # role: x\nconst BAR_W = "width"  # role: width\n'
        )
        block = textwrap.dedent("""
            # Data
            df = DataFrame(CAT => ["A", "B"], BAR_W => [10.0, 20.0])

            # Plot
        """)
        plot = textwrap.dedent("""\
            fig = Figure(size = (1600, 900), backgroundcolor = PAGE_BG)
            cats = unique(df[!, CAT])
            pos = [findfirst(==(c), cats) for c in df[!, CAT]]
            ax = Axis(fig[1, 1]; xlabel = CAT, ylabel = BAR_W, direction = :x, title = "demo · julia · makie · anyplot.ai")
            cfg = (width = 1,)
            bars = barplot!(ax, pos, df[!, BAR_W]; width = 0.6 * cfg.width, color = IMPRINT_PALETTE[1])
            w_attr = bars.width
            text!(ax, pos[1], df[1, BAR_W]; text = "$(round(df[1, BAR_W]; digits = 1))", align = (:center, :bottom))
        """)
        record = check_jl(head + block + plot + TAIL, spec_id="bar-width-demo", roles=roles)
        assert record.status == "pass"
        assert record.findings == []

    def test_loop_comprehension_and_do_variables_matching_block_local_scope_pass(self) -> None:
        """Mutation target for interface: counting names bound in a `for` body of the block as top-level must turn red."""
        block = textwrap.dedent("""
            # Data
            acc_q = String[]
            for item in 1:4
                step = item
                push!(acc_q, "Q$step")
            end
            comp_vals = [u * 10 for u in 1:12]
            mapped = map(1:12) do d
                inner = d + 1
                inner
            end
            df = DataFrame(
                QUARTER => repeat(acc_q, 3),
                PRODUCT_LINE => repeat(["Electronics", "Clothing", "Home & Garden"]; inner = 4),
                SALES => comp_vals .+ mapped,
            )

            # Plot
        """)
        extra = textwrap.dedent("""\
            stride = step(1:nrow(df))
            total = 0.0
            for item in df[!, SALES]
                global total += item * stride
            end
            scaled = [u / 2 for u in df[!, SALES]]
            doubled = map(scaled) do d
                d * 2
            end
        """)
        record = check_jl(jl_source(block=block, extra=extra))
        assert record.status == "pass"
        assert by_class(record, "interface") == []

    def test_palette_single_positions_and_dynamic_nrow_slice_pass(self) -> None:
        extra = textwrap.dedent("""\
            n = nrow(df)
            c_brand = IMPRINT_PALETTE[1]
            c_alert = IMPRINT_PALETTE[5]
            c_dyn = IMPRINT_PALETTE[1:min(n, 8)]
            c_range = IMPRINT_PALETTE[1:n]
            c_kw_len = IMPRINT_PALETTE[range(1; length = n)]
            c_kw_stop = IMPRINT_PALETTE[range(1; stop = n)]
        """)
        record = check_jl(jl_source(extra=extra))
        assert record.status == "pass"
        assert by_class(record, "palette") == []

    def test_interpolated_string_passes(self) -> None:
        extra = textwrap.dedent("""\
            peak = maximum(df[!, SALES])
            note = "Peak: $(round(peak; digits = 1))"
        """)
        record = check_jl(jl_source(extra=extra))
        assert record.status == "pass"
        assert record.findings == []

    def test_findfirst_with_loop_variable_passes(self) -> None:
        extra = textwrap.dedent("""\
            idx_list = Int[]
            for q in df[!, QUARTER]
                push!(idx_list, something(findfirst(==(q), quarters), 1))
            end
        """)
        record = check_jl(jl_source(extra=extra))
        assert record.status == "pass"
        assert by_class(record, "df-comparison") == []


class TestLayoutFailures:
    def test_syntax_error_fails_layout(self) -> None:
        record = check_jl("x = (\n")
        assert record.status == "fail"
        assert [f.cls for f in record.findings] == ["layout"]
        assert "does not parse" in record.findings[0].observed

    def test_missing_or_duplicate_markers_and_empty_block_fail_layout(self) -> None:
        no_data = check_jl(
            jl_source(
                block=BLOCK.replace(
                    '# Data: replace this block with your own table, for example df = CSV.read("sales.csv", DataFrame)\n',
                    "",
                )
            )
        )
        assert any("no column-0 # Data marker" in f.observed for f in by_class(no_data, "layout"))

        no_plot = check_jl(jl_source(block=BLOCK.replace("# Plot: reads only df and the constants above\n", "")))
        assert any("no column-0 # Plot marker" in f.observed for f in by_class(no_plot, "layout"))

        two_data = check_jl(jl_source(block=BLOCK.replace("# Plot:", "# Data: second\nx = 1\n# Plot:")))
        assert any("second # Data block" in f.observed for f in by_class(two_data, "layout"))

        empty = check_jl(jl_source(block="\n# Data\n# Plot\n"))
        assert any("empty Data block" in f.observed for f in by_class(empty, "layout"))

    def test_figure_above_data_block_fails_layout(self) -> None:
        code = jl_source(head=HEAD + "fig = Figure(size = (1600, 900))\n")
        record = check_jl(code)
        assert record.status == "fail"
        assert any("calls `Figure` above the Data block" in f.observed for f in by_class(record, "layout"))

    def test_lines_bang_inside_data_block_fails_layout(self) -> None:
        block = BLOCK.replace("# Plot:", "lines!(ax, [1, 2], [3, 4])\n# Plot:")
        record = check_jl(jl_source(block=block))
        assert record.status == "fail"
        assert any("calls `lines!` inside the Data block" in f.observed for f in by_class(record, "layout"))

    def test_set_theme_inside_data_block_fails_layout(self) -> None:
        block = "\n# Data\nset_theme!(fontsize = 14)\n" + BLOCK.split("\n", 2)[2]
        record = check_jl(jl_source(block=block))
        assert record.status == "fail"
        assert any("calls `set_theme!` inside the Data block" in f.observed for f in by_class(record, "layout"))

    def test_df_not_last_statement_in_block_fails_layout(self) -> None:
        """Mutation target for layout: accepting a block whose last statement is not `df` must turn this red."""
        block = BLOCK.replace("\n# Plot:", "\ntop_sales = maximum(df[!, SALES])\n\n# Plot:")
        record = check_jl(jl_source(block=block))
        assert record.status == "fail"
        assert any("not a statement that binds df" in f.observed for f in by_class(record, "layout"))

    def test_page_bg_read_inside_data_block_fails_layout(self) -> None:
        block = "\n# Data\nbg_copy = PAGE_BG\n" + BLOCK.split("\n", 2)[2]
        record = check_jl(jl_source(block=block))
        assert record.status == "fail"
        assert any(
            "reads the theme token `PAGE_BG` inside the Data block" in f.observed for f in by_class(record, "layout")
        )

    @pytest.mark.parametrize(
        ("head_extra", "token_name"), [('const BRAND = colorant"#009E73"\n', "BRAND"), ("", "IMPRINT_PALETTE")]
    )
    def test_head_color_constant_or_palette_read_inside_block_fails_layout(
        self, head_extra: str, token_name: str
    ) -> None:
        block = f"\n# Data\nc = {token_name}\n" + BLOCK.split("\n", 2)[2]
        record = check_jl(jl_source(head=HEAD + head_extra, block=block))
        assert any(
            f"reads the theme token `{token_name}` inside the Data block" in f.observed
            for f in by_class(record, "layout")
        )

    def test_generated_shape_skips_df_last_and_interface(self) -> None:
        gen_roles = parse_roles(["`content` (string) - encoded text"])
        code = (
            HEAD.split("# Columns:")[0]
            + "\n# Data\nparam_n = 50\n# Plot\ndoubled = param_n * 2\nfig = Figure()\n"
            + TAIL
        )
        record = check_jl(code, spec_id="qrcode-basic", roles=gen_roles, shape="generated")
        assert record.status == "pass"
        assert record.findings == []


class TestColumnsFailures:
    def test_missing_role_comment_fails_columns(self) -> None:
        """Mutation target for columns: stopping requiring `# role:` must turn this red."""
        head = HEAD.replace('const QUARTER = "Quarter"               # role: category', 'const QUARTER = "Quarter"')
        record = check_jl(jl_source(head=head))
        assert record.status == "fail"
        assert any(
            "has no column constant for the required role `category`" in f.observed for f in by_class(record, "columns")
        )

    def test_plain_non_const_column_constant_passes(self) -> None:
        head = HEAD.replace('const QUARTER = "Quarter"', 'QUARTER = "Quarter"')
        record = check_jl(jl_source(head=head))
        assert record.status == "pass"

    def test_malformed_and_unknown_and_duplicate_roles_fail_columns(self) -> None:
        malformed = HEAD.replace("# role: category", "# role: category (quarter)")
        assert any(
            "writes the role comment" in f.observed for f in by_class(check_jl(jl_source(head=malformed)), "columns")
        )

        unknown = HEAD.replace("# role: category", "# role: mystery")
        assert any(
            "unknown role `mystery`" in f.observed for f in by_class(check_jl(jl_source(head=unknown)), "columns")
        )

        dup = HEAD + 'const QUARTER_2 = "Q2"  # role: category\n'
        assert any("already has" in f.observed for f in by_class(check_jl(jl_source(head=dup)), "columns"))

    def test_extra_role_and_variadic_string_vector_and_matrix_shape(self) -> None:
        with_extra = check_jl(jl_source(head=HEAD + 'const NOTE = "Note"  # role: extra\n'))
        assert with_extra.status == "pass"
        assert "extra" not in with_extra.constants

        var_roles = parse_roles(["`x` (numeric) - x", "`y1, y2, ...` (numeric) - series"])
        var_head = HEAD.split("# Columns:")[0] + 'const X = "X"  # role: x\nconst YS = ["Y1", "Y2"]  # role: y\n'
        var_block = '\n# Data\ndf = DataFrame(X => [1, 2], "Y1" => [3, 4], "Y2" => [5, 6])\n# Plot\n'
        var_plot = "fig = Figure()\nax = Axis(fig[1, 1])\nlines!(ax, df[!, X], df[!, YS[1]])\n"
        assert by_class(check_jl(var_head + var_block + var_plot + TAIL, roles=var_roles), "columns") == []

        bad_var_head = var_head.replace('["Y1", "Y2"]', '"Y1"')
        assert any(
            "not a vector of column-name strings" in f.observed
            for f in by_class(check_jl(bad_var_head + var_block + var_plot + TAIL, roles=var_roles), "columns")
        )

        mat_roles = parse_roles(["`correlation_matrix` (numeric matrix) - matrix"])
        mat_code = (
            HEAD.split("# Columns:")[0]
            + "\n# Data\ndf = DataFrame(a = [1.0, 0.2], b = [0.2, 1.0])\n# Plot\nfig = Figure()\n"
            + TAIL
        )
        mat_rec = check_jl(mat_code, spec_id="heatmap-correlation", roles=mat_roles, shape="matrix")
        assert mat_rec.status == "pass"

    def test_non_string_constant_fails_and_computed_roles_need_no_constant(self) -> None:
        bad_head = HEAD.replace('const QUARTER = "Quarter"', "const QUARTER = 42")
        assert any(
            "not a column-name string" in f.observed for f in by_class(check_jl(jl_source(head=bad_head)), "columns")
        )

        sma_roles = parse_roles(
            [
                "`date` (datetime) - Date",
                "`close` (numeric) - Close price",
                "`sma_short` (numeric) - Computed 20-day moving average",
            ]
        )
        sma_head = (
            HEAD.split("# Columns:")[0] + 'const DATE = "Date"  # role: date\nconst CLOSE = "Close"  # role: close\n'
        )
        sma_block = "\n# Data\ndf = DataFrame(DATE => [1, 2, 3], CLOSE => [10.0, 11.0, 12.0])\n# Plot\n"
        sma_plot = "fig = Figure()\nax = Axis(fig[1, 1])\nlines!(ax, df[!, DATE], df[!, CLOSE])\n"
        assert (
            by_class(
                check_jl(sma_head + sma_block + sma_plot + TAIL, spec_id="indicator-sma", roles=sma_roles), "columns"
            )
            == []
        )

    def test_constant_below_data_marker_reported_even_without_plot_marker(self) -> None:
        head = HEAD.replace('const QUARTER = "Quarter"               # role: category\n', "")
        no_plot_block = '\n# Data\nconst QUARTER = "Quarter"  # role: category\ndf = DataFrame()\n'
        record = check_jl(head + no_plot_block + TAIL)
        assert any("below the # Data marker" in f.observed for f in by_class(record, "columns"))


class TestInterfaceFailures:
    def test_helper_function_defined_in_block_and_called_below_plot_fails_interface(self) -> None:
        block = "\n# Data\nscale_sales(v) = v .* 1.1\n" + BLOCK.split("\n", 2)[2]
        record = check_jl(jl_source(block=block, extra="adjusted = scale_sales(df[!, SALES])\n"))
        assert record.status == "fail"
        assert [f.observed for f in by_class(record, "interface")] == [
            "reads `scale_sales`, which the Data block binds"
        ]

    def test_long_function_defined_in_block_and_called_below_plot_fails_interface(self) -> None:
        block = "\n# Data\nfunction fmt_label(s)\n    return uppercase(s)\nend\n" + BLOCK.split("\n", 2)[2]
        record = check_jl(jl_source(block=block, extra='lbl = fmt_label("ok")\n'))
        assert [f.observed for f in by_class(record, "interface")] == ["reads `fmt_label`, which the Data block binds"]

    def test_global_inside_block_for_loop_leaks_and_fails_interface(self) -> None:
        block = "\n# Data\nfor i in 1:3\n    global leaked_val = i * 10\nend\n" + BLOCK.split("\n", 2)[2]
        record = check_jl(jl_source(block=block, extra="y_top = leaked_val + 5\n"))
        assert [f.observed for f in by_class(record, "interface")] == ["reads `leaked_val`, which the Data block binds"]

    def test_rebinding_on_every_if_else_branch_passes_while_partial_rebind_fails(self) -> None:
        block = "\n# Data\nfactor = 2.0\n" + BLOCK.split("\n", 2)[2]
        ok_extra = textwrap.dedent("""\
            if nrow(df) > 8
                factor = 1.5
            elseif nrow(df) > 4
                factor = 1.25
            else
                factor = 1.0
            end
            used = factor * 2
        """)
        assert by_class(check_jl(jl_source(block=block, extra=ok_extra)), "interface") == []

        no_else_extra = textwrap.dedent("""\
            if nrow(df) > 8
                factor = 1.5
            elseif nrow(df) > 4
                factor = 1.25
            end
            used = factor * 2
        """)
        assert by_class(check_jl(jl_source(block=block, extra=no_else_extra)), "interface")

        partial_else_extra = textwrap.dedent("""\
            if nrow(df) > 4
                factor = 1.5
            else
                other = 1.0
            end
            used = factor * 2
        """)
        assert by_class(check_jl(jl_source(block=block, extra=partial_else_extra)), "interface")

        elseif_else_read_extra = textwrap.dedent("""\
            if nrow(df) > 8
                used = 1.0
            elseif nrow(df) > 4
                used = 2.0
            else
                used = factor
            end
        """)
        assert by_class(check_jl(jl_source(block=block, extra=elseif_else_read_extra)), "interface")

    def test_global_accumulation_after_module_rebinding_passes_interface(self) -> None:
        block = "\n# Data\ntotal = 100.0\n" + BLOCK.split("\n", 2)[2]
        ok_extra = textwrap.dedent("""\
            total = 0.0
            for item in df[!, SALES]
                global total += item
            end
            function read_total()
                global total
                return total
            end
            shown_total = read_total()
        """)
        assert by_class(check_jl(jl_source(block=block, extra=ok_extra)), "interface") == []

        unrebound_global_extra = textwrap.dedent("""\
            let total = 0.0
                function leak_total()
                    global total
                    return total
                end
            end
        """)
        assert by_class(check_jl(jl_source(block=block, extra=unrebound_global_extra)), "interface")

    def test_function_parameter_defaults_where_params_and_anonymous_defaults(self) -> None:
        block = "\n# Data\nvals = [1.0, 2.0]\nT = Float64\nS = Float32\n" + BLOCK.split("\n", 2)[2]
        ok_extra = textwrap.dedent("""\
            function compute_top(vals; top = maximum(vals), padded = top * 1.1)
                return padded
            end
            short_top(vals, top = maximum(vals)) = top
            function alloc_like(xs::Vector{T}, fill_val::S = zero(T)) where {T, Number >: S}
                return fill(fill_val, length(xs))
            end
        """)
        assert by_class(check_jl(jl_source(block=block, extra=ok_extra)), "interface") == []

        anon_leak = "mapper = function(x = vals)\n    return x\nend\n"
        assert by_class(check_jl(jl_source(block=block, extra=anon_leak)), "interface")

    @pytest.mark.parametrize(
        "extra",
        [
            "for k in 1:nrow(df)\n    factor = 1.0\nend\nused = factor\n",
            "factor[1] = 3.0\n",
            "fn(x) = x * factor\n",
            "fn = x -> x * factor\n",
        ],
    )
    def test_loop_rebind_mutation_and_outer_capture_still_fail_interface(self, extra: str) -> None:
        block = "\n# Data\nfactor = [2.0]\n" + BLOCK.split("\n", 2)[2]
        assert by_class(check_jl(jl_source(block=block, extra=extra)), "interface")

    def test_parameter_shadowing_and_network_nodes_interface_rules(self) -> None:
        block = "\n# Data\nfactor = 2.0\n" + BLOCK.split("\n", 2)[2]
        shadow_extra = textwrap.dedent("""\
            fn(factor) = factor + 1
            f2 = factor -> factor * 2
            comp_shadow = [factor * 2 for factor in df[!, SALES]]
            do_shadow = map(df[!, SALES]) do factor
                factor * 2
            end
        """)
        assert by_class(check_jl(jl_source(block=block, extra=shadow_extra)), "interface") == []

        net_block = "\n# Data\nnodes = DataFrame(id = [1, 2])\n" + BLOCK.split("\n", 2)[2]
        net_roles = parse_roles(["`source` (string) - src", "`target` (string) - dst"])
        net_head = (
            HEAD.split("# Columns:")[0] + 'const SRC = "src"  # role: source\nconst DST = "dst"  # role: target\n'
        )
        net_plot = "fig = Figure()\nn_cnt = nrow(nodes)\n"
        assert (
            by_class(
                check_jl(net_head + net_block + net_plot + TAIL, spec_id="net-demo", roles=net_roles, shape="network"),
                "interface",
            )
            == []
        )
        assert by_class(check_jl(jl_source(block=net_block, extra="n_cnt = nrow(nodes)\n")), "interface")


class TestColumnLiteralFailures:
    def test_df_dot_property_below_plot_fails_column_literal(self) -> None:
        record = check_jl(jl_source(extra="qs = df.Quarter\n"))
        assert record.status == "fail"
        assert any("reads `df.Quarter`" in f.observed for f in by_class(record, "column-literal"))

    def test_df_bang_symbol_below_plot_fails_column_literal(self) -> None:
        """Mutation target for column-literal: skipping Symbols in column positions must turn this red."""
        record = check_jl(jl_source(extra="qs = df[!, :Quarter]\n"))
        assert record.status == "fail"
        assert any(":Quarter" in f.observed for f in by_class(record, "column-literal"))

    def test_xlabel_typed_column_string_fails_column_literal(self) -> None:
        plot = PLOT.replace("xlabel = QUARTER", 'xlabel = "Quarter"')
        record = check_jl(jl_source(plot=plot))
        assert record.status == "fail"
        assert [f.observed for f in by_class(record, "column-literal")] == ["types the column name 'Quarter'"]

    @pytest.mark.parametrize(
        "extra",
        [
            'Legend(fig[1, 3], [PolyElement(color = IMPRINT_PALETTE[1])], ["A"], "Quarter")\n',
            'qs = df[!, "Quarter"]\n',
            'qs = df."Quarter"\n',
            "for row in eachrow(df)\n    v = row.Quarter\nend\n",
            "gdf = groupby(df, :Quarter)\n",
            "gdf = groupby(df, QUARTER)\nsummed = combine(gdf, :Sales => sum => :Total)\n",
            "sub = select(df, :Quarter)\n",
            "sub = transform(df, :Quarter => identity => :Out)\n",
            "sub = subset(df, :Quarter => ByRow(!isempty))\n",
            "sub = sort(df, :Quarter)\n",
            "sub = unstack(df, :Quarter, PRODUCT_LINE, SALES)\n",
            "sub = stack(df, [:Quarter])\n",
            'sub = filter(:Quarter => !=(""), df)\n',
        ],
    )
    def test_other_column_positions_and_dataframes_selectors_fail_column_literal(self, extra: str) -> None:
        block = BLOCK.replace("SALES =>", '"Sales" => [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],\n    SALES =>')
        record = check_jl(jl_source(block=block, extra=extra))
        assert record.status == "fail"
        assert by_class(record, "column-literal")

    def test_dataframe_keyword_and_bracket_assigned_columns_are_collected(self) -> None:
        block = textwrap.dedent("""
            # Data
            df = DataFrame(Quarter = repeat(["Q1", "Q2", "Q3", "Q4"], 3))
            df[!, PRODUCT_LINE] = repeat(["Electronics", "Clothing", "Home & Garden"]; inner = 4)
            df[!, "Sales (thousand USD)"] = [245, 312, 287, 425, 178, 195, 285, 310, 125, 210, 195, 165]

            # Plot
        """)
        record = check_jl(jl_source(block=block, extra="s = df[!, :Quarter]\n"))
        assert by_class(record, "column-literal")

    def test_combined_frames_propagate_columns_without_leaking_unrelated_helper_frames(self) -> None:
        block = textwrap.dedent("""
            # Data
            helper_grid = DataFrame(unused_helper = ["A", "B"])
            part_a = DataFrame(lag = [1, 2], corr = [0.4, 0.2])
            part_b = DataFrame(lag = [1, 2], corr = [0.1, -0.2])
            df = vcat(part_a, part_b)
            df[!, QUARTER] = ["Q1", "Q2", "Q3", "Q4"]
            df[!, PRODUCT_LINE] = fill("Electronics", 4)
            df[!, SALES] = [10, 20, 30, 40]

            # Plot
        """)
        assert by_class(check_jl(jl_source(block=block, extra="lags = df.lag\n")), "column-literal")
        assert by_class(check_jl(jl_source(block=block, extra='note = "unused_helper"\n')), "column-literal") == []

    def test_symbol_call_and_quoted_field_emit_single_column_literal_finding_and_row_is_scoped(self) -> None:
        for snippet in (
            'qs = df[!, Symbol("Quarter")]\n',
            'sub = select(df, Symbol("Quarter"))\n',
            'qs = df."Quarter"\n',
        ):
            record = check_jl(jl_source(extra=snippet))
            assert len(by_class(record, "column-literal")) == 1

        scoped_row_extra = textwrap.dedent("""\
            seen_sales = Float64[]
            for row in eachrow(df)
                push!(seen_sales, row[SALES])
            end
            row = (Quarter = 1,)
            unrelated_field = row.Quarter
        """)
        assert by_class(check_jl(jl_source(extra=scoped_row_extra)), "column-literal") == []


class TestDfComparisonFailures:
    def test_broadcast_dot_eq_comparison_fails_df_comparison(self) -> None:
        """Mutation target for df-comparison: ignoring `.==` must turn this red."""
        record = check_jl(jl_source(extra='mask = df[!, QUARTER] .== "Q3"\n'))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    def test_findfirst_partial_eq_literal_fails_df_comparison(self) -> None:
        record = check_jl(jl_source(extra='idx = findfirst(==("Q3"), df[!, QUARTER])\n'))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    def test_filter_pair_partial_in_tuple_fails_df_comparison(self) -> None:
        record = check_jl(jl_source(extra='sub = filter(QUARTER => in(("Q1", "Q2")), df)\n'))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    def test_eachrow_unicode_in_tuple_fails_df_comparison(self) -> None:
        extra = textwrap.dedent("""\
            picked = Bool[]
            for row in eachrow(df)
                push!(picked, row[QUARTER] ∈ ("Q1", "Q2"))
            end
        """)
        record = check_jl(jl_source(extra=extra))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    @pytest.mark.parametrize(
        "extra",
        [
            'peak = "Q3"\nmask = df[!, QUARTER] .== peak\n',
            'mask = df[!, QUARTER] .!= "Q4"\n',
            'mask = df[!, QUARTER] .∈ Ref(("Q1", "Q2"))\n',
            'mask = isequal.(df[!, QUARTER], "Q3")\n',
            'idx = findall(!=("Q3"), df[!, QUARTER])\n',
        ],
    )
    def test_literal_alias_and_other_comparison_operators_fail(self, extra: str) -> None:
        record = check_jl(jl_source(extra=extra))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    @pytest.mark.parametrize(
        "extra",
        [
            'mask = "Q1" .== df[!, QUARTER]\n',
            'df_copy = df\nsub = df_copy[df_copy[!, QUARTER] .== "Q1", :]\n',
            'q_vals = df[!, QUARTER]\nhit = q_vals[q_vals .== "Q1"]\n',
        ],
    )
    def test_literal_on_left_and_derived_identifiers_fail_df_comparison(self, extra: str) -> None:
        record = check_jl(jl_source(extra=extra))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    @pytest.mark.parametrize(
        "extra",
        [
            'sub = filter(QUARTER => val -> val == "Q3", df)\n',
            'sub = subset(df, QUARTER => val -> val .== "Q3")\n',
            'sub = subset(df, QUARTER => ByRow(val -> val == "Q3"))\n',
            'sub = df |> subset(QUARTER => ByRow(val -> val == "Q3"))\n',
            'idx = findfirst(function(val) return val == "Q3" end, df[!, QUARTER])\n',
        ],
    )
    def test_pair_lambdas_byrow_and_anonymous_functions_fail_df_comparison(self, extra: str) -> None:
        record = check_jl(jl_source(extra=extra))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    def test_computed_bounds_reassigned_vars_and_unrelated_loops_pass_df_comparison(self) -> None:
        extra = textwrap.dedent("""\
            top_sales = maximum(df[!, SALES])
            peak_rows = df[df[!, SALES] .== top_sales, :]
            high_rows = df[df[!, SALES] .>= 200, :]
            zero_rows = df[df[!, SALES] .== 0, :]
            choice = "Q1"
            choice = string("Q", min(4, 2))
            dynamic_rows = df[df[!, QUARTER] .== choice, :]
            for i in 1:3
                lw = i == 2 ? 2.5 : 1.5
            end
        """)
        assert by_class(check_jl(jl_source(extra=extra)), "df-comparison") == []


class TestPaletteFailures:
    @pytest.mark.parametrize(
        "extra",
        [
            "cols = IMPRINT_PALETTE[1:3]\n",
            "cols = IMPRINT_PALETTE[range(1; length = 3)]\n",
            "cols = IMPRINT_PALETTE[range(; start = 1, stop = 3)]\n",
        ],
    )
    def test_literal_range_slice_fails_palette(self, extra: str) -> None:
        record = check_jl(jl_source(extra=extra))
        assert record.status == "fail"
        assert any("slices the palette" in f.observed for f in by_class(record, "palette"))

    def test_literal_vector_index_slice_fails_palette(self) -> None:
        record = check_jl(jl_source(extra="cols = IMPRINT_PALETTE[[1, 3]]\n"))
        assert record.status == "fail"
        assert any("slices the palette" in f.observed for f in by_class(record, "palette"))

    def test_first_palette_with_literal_count_fails_palette(self) -> None:
        record = check_jl(jl_source(extra="cols = first(IMPRINT_PALETTE, 3)\n"))
        assert record.status == "fail"
        assert any("slices the palette" in f.observed for f in by_class(record, "palette"))

    def test_destructuring_palette_fails_palette(self) -> None:
        record = check_jl(jl_source(extra="a, b, c = IMPRINT_PALETTE\n"))
        assert record.status == "fail"
        assert any("destructures `IMPRINT_PALETTE`" in f.observed for f in by_class(record, "palette"))

    def test_seven_entry_palette_in_spec_with_color_role_fails_palette(self) -> None:
        """Mutation target for palette: accepting 7 of 8 entries must turn this red."""
        short_pal = "const IMPRINT_PALETTE = [" + ", ".join(f'colorant"{c}"' for c in IMPRINT[:7]) + "]\n"
        head = HEAD.replace(PALETTE_VECTOR, short_pal)
        record = check_jl(jl_source(head=head))
        assert record.status == "fail"
        assert any("lists 7 of 8 positions" in f.observed for f in by_class(record, "palette"))

    def test_a_declared_but_unread_palette_fails(self) -> None:
        plot = PLOT.replace("IMPRINT_PALETTE[group]", 'colorant"#123456"').replace(
            "IMPRINT_PALETTE[i]", 'colorant"#123456"'
        )
        findings = by_class(check_jl(jl_source(plot=plot)), "palette")
        assert [f.observed for f in findings] == [
            "declares `IMPRINT_PALETTE` but never reads it and reads no Imprint ramp, while the spec's `group` role "
            "may color the marks"
        ]

    @pytest.mark.parametrize("ramp", ["ANYPLOT_SEQ_MARKS", "IMPRINT_SEQ_MARKS", "SEQ_MARKS"])
    def test_a_ramp_read_carries_the_colour_role(self, ramp: str) -> None:
        """ridgeline-basic (makie): ordered months on steps of one ramp, as the style guide asks; no IMPRINT list."""
        ramp_def = (
            f'const {ramp} = cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0])\n'
        )
        step = f"get({ramp}, (group .- 1) ./ max(length(lines) - 1, 1))"
        plot = PLOT.replace("IMPRINT_PALETTE[group]", step).replace(
            "IMPRINT_PALETTE[i]", f"get({ramp}, (i - 1) / max(length(lines) - 1, 1))"
        )
        record = check_jl(jl_source(head=HEAD.replace(PALETTE_VECTOR, ramp_def), plot=plot))
        assert by_class(record, "palette") == []

    def test_a_declared_but_unread_ramp_is_no_use(self) -> None:
        ramp_def = 'const SEQ_MARKS = cgrad([colorant"#009E73", colorant"#351E45"])\n'
        plot = PLOT.replace("IMPRINT_PALETTE[group]", 'colorant"#123456"').replace(
            "IMPRINT_PALETTE[i]", 'colorant"#123456"'
        )
        record = check_jl(jl_source(head=HEAD.replace(PALETTE_VECTOR, ramp_def), plot=plot))
        assert by_class(record, "palette")

    def test_a_count_of_the_palette_is_no_colour_use(self) -> None:
        plot = PLOT.replace("IMPRINT_PALETTE[group]", 'colorant"#123456"').replace(
            "IMPRINT_PALETTE[i]", 'colorant"#123456"'
        )
        record = check_jl(jl_source("n_colors = length(IMPRINT_PALETTE)\n", plot=plot))
        assert any("never reads it" in f.observed for f in by_class(record, "palette"))

    @pytest.mark.parametrize(
        ("code", "reads"),
        [
            ("p = IMPRINT_PALETTE\n", set()),
            ("const P = IMPRINT_PALETTE\nq = P\n", set()),
            ("a, b = IMPRINT_PALETTE\n", set()),
            ("p = IMPRINT_PALETTE\nx = p[1]\n", {"IMPRINT_PALETTE", "p"}),
            ("a, b = IMPRINT_PALETTE\nx = b\ny = x[1]\n", {"IMPRINT_PALETTE", "b", "x"}),
        ],
    )
    def test_an_alias_counts_only_when_it_is_read(self, code: str, reads: set[str]) -> None:
        assert _read_names(Source(code, "julia")) == reads

    def test_an_unused_alias_fails_the_rule(self) -> None:
        plot = PLOT.replace("IMPRINT_PALETTE[group]", 'colorant"#123456"').replace(
            "IMPRINT_PALETTE[i]", 'colorant"#123456"'
        )
        record = check_jl(jl_source("p = IMPRINT_PALETTE\n", plot=plot))
        assert any("never reads it" in f.observed for f in by_class(record, "palette"))

    def test_a_typed_declaration_target_is_no_read(self) -> None:
        source = Source('const IMPRINT_PALETTE::Vector{String} = ["#009E73"]\nconst SEQ_MARKS = 1\n', "julia")
        assert _read_names(source) == set()
        assert _read_names(Source("lines!(x; color = SEQ_MARKS)\n", "julia")) >= {"SEQ_MARKS"}

    def test_plain_hex_strings_and_missing_required_color_palette_and_no_color_role(self) -> None:
        plain_hex = "const IMPRINT_PALETTE = [" + ", ".join(f'"{c}"' for c in IMPRINT) + "]\n"
        assert check_jl(jl_source(head=HEAD.replace(PALETTE_VECTOR, plain_hex))).status == "pass"

        missing_pal = check_jl(jl_source(head=HEAD.replace(PALETTE_VECTOR, "")))
        assert any("has no Imprint palette" in f.observed for f in by_class(missing_pal, "palette"))

        reordered = "const IMPRINT_PALETTE = [" + ", ".join(f'colorant"{c}"' for c in reversed(IMPRINT)) + "]\n"
        assert any(
            "out of canonical order" in f.observed
            for f in by_class(check_jl(jl_source(head=HEAD.replace(PALETTE_VECTOR, reordered))), "palette")
        )

    def test_short_palette_without_color_role_passes(self) -> None:
        short_pal = "const IMPRINT_PALETTE = [" + ", ".join(f'colorant"{c}"' for c in IMPRINT[:3]) + "]\n"
        head = (
            HEAD.split(PALETTE_VECTOR)[0]
            + short_pal
            + 'const STUDY_HOURS = "Hours"  # role: x\nconst EXAM_SCORE = "Score"  # role: y\n'
        )
        block = "\n# Data\ndf = DataFrame(STUDY_HOURS => [1, 2], EXAM_SCORE => [10, 20])\n# Plot\n"
        plot = "fig = Figure()\nax = Axis(fig[1, 1])\nscatter!(ax, df[!, STUDY_HOURS], df[!, EXAM_SCORE]; color = IMPRINT_PALETTE[1])\n"
        record = check_jl(head + block + plot + TAIL, spec_id="scatter-basic", roles=SCATTER_ROLES)
        assert record.status == "pass"
        assert by_class(record, "palette") == []


class TestExistingRulesMustStillWin:
    def test_map_spec_is_excluded_even_without_block(self) -> None:
        map_spec = sorted(MAP_SPECS)[0]
        record = check_source("using CairoMakie\nfig = Figure()\n", map_spec, roles=[])
        assert record.shape == "excluded"
        assert record.status == "excluded"
        assert record.findings == []

    def test_loose_markers_fail_form_layout_while_regions_finds_block(self) -> None:
        loose_block = BLOCK.replace(
            '# Data: replace this block with your own table, for example df = CSV.read("sales.csv", DataFrame)',
            "# --- Data ---",
        ).replace("# Plot: reads only df and the constants above", "# --- Plot ---")
        code = jl_source(block=loose_block)
        record = check_jl(code)
        assert record.status == "fail"
        assert "layout" in classes_of(record)
        assert record.block is None

        regions = find_regions(code)
        assert regions.data_marker is not None
        assert regions.plot_marker is not None
        assert regions.plot_marker.line > regions.data_marker.line

    @pytest.mark.parametrize(
        ("extra", "expected_cls"),
        [
            ('ax.subtitle = "Electronics"\n', "sample-literal"),
            ('ax.subtitle = "r = 0.87"\n', "statistic-text"),
            ("ylims!(ax, 0, 500)\n", "data-coordinate"),
        ],
    )
    def test_advisory_findings_keep_passing_status(self, extra: str, expected_cls: str) -> None:
        record = check_jl(jl_source(extra=extra))
        assert record.status == "pass"
        hits = by_class(record, expected_cls)
        assert len(hits) == 1
        assert hits[0].advisory is True

    def test_coordinate_order_relative_space_hidden_axes_and_dict_property_keys(self) -> None:
        hits = by_class(check_jl(jl_source(extra="ylims!(ax, 100, 500)\n")), "data-coordinate")
        assert len(hits) == 1 and "100, 500" in hits[0].observed

        assert (
            by_class(
                check_jl(jl_source(extra='text!(ax, 0.5, 0.9; text = "Note", space = :relative)\n')), "data-coordinate"
            )
            == []
        )

        hidden_extra = "hidedecorations!(ax)\nhidespines!(ax)\nylims!(ax, 100, 500)\n"
        assert by_class(check_jl(jl_source(extra=hidden_extra)), "data-coordinate") == []

        lower_block = BLOCK.replace('"Electronics", "Clothing", "Home & Garden"', '"electronics", "clothing", "garden"')
        assert (
            by_class(
                check_jl(jl_source(block=lower_block, extra='opts = Dict("electronics" => PAGE_BG)\n')),
                "sample-literal",
            )
            == []
        )
        assert by_class(
            check_jl(jl_source(block=lower_block, extra='opts = Dict("first" => "electronics")\n')), "sample-literal"
        )


class TestCliAndFileApi:
    def test_check_and_cli_exit_codes_0_1_and_2(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        spec = tmp_path / "bar-grouped" / "specification.md"
        spec.parent.mkdir()
        spec.write_text(
            "## Data\n- `category` (categorical) - cat\n- `group` (categorical) - grp\n- `value` (numeric) - val\n",
            encoding="utf-8",
        )
        impl = tmp_path / "bar-grouped" / "implementations" / "julia" / "makie.jl"
        impl.parent.mkdir(parents=True)
        impl.write_text(jl_source(), encoding="utf-8")

        assert check(impl, spec).status == "pass"

        out_json = tmp_path / "out.json"
        assert main(["check", str(impl), "--spec", str(spec), "--out", str(out_json)]) == 0
        payload = json.loads(out_json.read_text(encoding="utf-8"))
        assert payload["status"] == "pass"
        assert payload["version"] == JULIA_CHECKER_VERSION

        impl.write_text(jl_source(extra="qs = df.Quarter\n"), encoding="utf-8")
        capsys.readouterr()
        assert main(["check", str(impl), "--spec", str(spec)]) == 1
        out_lines = capsys.readouterr().out.strip().splitlines()
        assert json.loads(out_lines[0])["status"] == "fail"
        assert DEFECT_RE.match(out_lines[1])

        map_impl = tmp_path / "choropleth-basic" / "implementations" / "julia" / "makie.jl"
        map_spec = tmp_path / "choropleth-basic" / "specification.md"
        map_impl.parent.mkdir(parents=True)
        map_spec.write_text("## Data\n- `region` (categorical) - region\n", encoding="utf-8")
        map_impl.write_text("using CairoMakie\n", encoding="utf-8")
        assert main(["check", str(map_impl)]) == 0

        assert main(["check", str(tmp_path / "missing.jl")]) == 2

    def test_report_json_markdown_and_missing_dir(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        plots = tmp_path / "plots"
        spec_dir = plots / "bar-grouped"
        (spec_dir / "implementations" / "julia").mkdir(parents=True)
        (spec_dir / "specification.md").write_text(
            "## Data\n- `category` (categorical) - cat\n- `group` (categorical) - grp\n- `value` (numeric) - val\n",
            encoding="utf-8",
        )
        (spec_dir / "implementations" / "julia" / "makie.jl").write_text(jl_source(), encoding="utf-8")

        results = run_report(plots)
        assert len(results) == 1
        md = format_report(results)
        assert "| makie | 1 | 1 | 0 | 0 |" in md

        capsys.readouterr()
        assert main(["report", str(plots), "--json"]) == 0
        record = json.loads(capsys.readouterr().out.strip())
        assert set(record) == {
            "file",
            "version",
            "status",
            "shape",
            "color_role",
            "block",
            "constants",
            "findings",
            "lines",
        }
        assert record["status"] == "pass"

        assert main(["report", str(tmp_path / "no-such-plots")]) == 2


class TestBlockEndsAndDefinitions:
    @pytest.mark.parametrize(
        "last",
        [
            "sort!(df, QUARTER)",
            "transform!(df, SALES => ByRow(x -> x * 2) => SALES)",
            "select!(df, QUARTER, PRODUCT_LINE, SALES)",
            "df[!, SALES] .= df[!, SALES] .* 1.0",
            "df[!, SALES] .*= 1.0",
        ],
    )
    def test_block_ending_in_an_in_place_change_of_df_binds_df(self, last: str) -> None:
        """Python's `_binds_df` accepts an in-place call on df; the Julia forms are `!` calls and broadcast stores."""
        block = BLOCK.replace("\n# Plot:", f"\n{last}\n\n# Plot:")
        record = check_jl(jl_source(block=block))
        assert record.status == "pass", record.findings

    @pytest.mark.parametrize("last", ["sort!(other, QUARTER)", "sort(df, QUARTER)", "push!(rows, 1)"])
    def test_a_call_on_another_value_or_a_copy_of_df_does_not_bind_df(self, last: str) -> None:
        block = BLOCK.replace("\n# Plot:", f"\n{last}\n\n# Plot:")
        record = check_jl(jl_source(block=block))
        assert any("not a statement that binds df" in f.observed for f in by_class(record, "layout"))

    @pytest.mark.parametrize(
        "definition",
        [
            "density(v) = v ./ sum(v)\n",
            "function volume(r)\n    return 4 / 3 * pi * r^3\nend\n",
            "function volume(r)::Float64\n    return 4 / 3 * pi * r^3\nend\n",
            "density(v) = v ./ sum(v)\nweights = density([1.0, 2.0])\n",
        ],
    )
    def test_a_definition_in_the_block_named_like_a_makie_call_calls_nothing(self, definition: str) -> None:
        block = BLOCK.replace("df = DataFrame(", definition + "df = DataFrame(", 1)
        record = check_jl(jl_source(block=block))
        assert not by_class(record, "layout"), record.findings

    def test_a_head_function_named_like_a_makie_call_shadows_it_in_the_block(self) -> None:
        head = HEAD + "density(v) = v ./ sum(v)\n"
        block = BLOCK.replace("df = DataFrame(", "weights = density([1.0, 2.0])\ndf = DataFrame(", 1)
        record = check_jl(jl_source(head=head, block=block))
        assert not by_class(record, "layout"), record.findings

    @pytest.mark.parametrize(
        "call",
        ["shape = GeometryBasics.mesh(Sphere(Point3f(0), 1.0f0))\n", "LinearAlgebra.rotate!(xs, ys, 0.6, 0.8)\n"],
    )
    def test_a_qualified_call_outside_makie_with_a_makie_base_name_passes_layout(self, call: str) -> None:
        block = BLOCK.replace("df = DataFrame(", call + "df = DataFrame(", 1)
        record = check_jl(jl_source(block=block))
        assert not by_class(record, "layout"), record.findings

    @pytest.mark.parametrize("call", ["Makie.lines!(ax, [1, 2], [3, 4])\n", 'CairoMakie.save("x.png", fig)\n'])
    def test_a_qualified_makie_call_inside_the_block_still_fails_layout(self, call: str) -> None:
        block = BLOCK.replace("df = DataFrame(", call + "df = DataFrame(", 1)
        record = check_jl(jl_source(block=block))
        assert any("inside the Data block" in f.observed for f in by_class(record, "layout"))

    @pytest.mark.parametrize(
        ("alias", "call"),
        [
            ("import Makie as M\n", "M.lines!(ax, [1, 2], [3, 4])\n"),
            ("import CairoMakie as CM, Colors\n", 'CM.save("x.png", fig)\n'),
            ("const MK = Makie\n", "MK.scatter!(ax, [1, 2], [3, 4])\n"),
        ],
    )
    def test_a_makie_call_through_a_module_alias_still_fails_layout(self, alias: str, call: str) -> None:
        block = BLOCK.replace("df = DataFrame(", call + "df = DataFrame(", 1)
        record = check_jl(jl_source(head=alias + HEAD, block=block))
        assert any("inside the Data block" in f.observed for f in by_class(record, "layout"))

    def test_a_colour_vector_defined_inside_the_block_is_data_not_a_theme_token(self) -> None:
        """Python reads theme tokens from the head only; a swatch column is data."""
        block = BLOCK.replace(
            "df = DataFrame(\n",
            'swatches = ["#AA0000", "#0000AA", "#00AA00"]\ndf = DataFrame(\n    "Swatch" => repeat(swatches, 4),\n',
            1,
        )
        record = check_jl(jl_source(block=block))
        assert not by_class(record, "layout"), record.findings


class TestOpenPaletteRangesAndExemptions:
    @pytest.mark.parametrize(
        "extra",
        ["cols = IMPRINT_PALETTE[2:end]\n", "cols = IMPRINT_PALETTE[1:end]\n", "cols = IMPRINT_PALETTE[begin:end]\n"],
    )
    def test_a_palette_range_that_stops_at_end_passes(self, extra: str) -> None:
        """Python passes `IMPRINT[1:]` and R `IMPRINT_PALETTE[-1]`: a range open at the end is not sized to the data."""
        record = check_jl(jl_source(extra=extra))
        assert not by_class(record, "palette"), record.findings

    def test_a_palette_range_from_begin_to_a_literal_still_fails(self) -> None:
        record = check_jl(jl_source(extra="cols = IMPRINT_PALETTE[begin:3]\n"))
        assert any("slices the palette" in f.observed for f in by_class(record, "palette"))

    def test_a_struct_field_named_like_a_block_variable_is_no_read(self) -> None:
        block = BLOCK.replace("df = DataFrame(", "width = 0.8\ndf = DataFrame(", 1)
        record = check_jl(jl_source(extra="struct Seg\n    width::Float64\n    n\nend\n", block=block))
        assert not by_class(record, "interface"), record.findings

    def test_a_struct_field_type_from_the_block_is_still_a_read(self) -> None:
        block = BLOCK.replace("df = DataFrame(", "const Num = Float64\ndf = DataFrame(", 1)
        record = check_jl(jl_source(extra="struct Seg\n    width::Num\nend\n", block=block))
        assert any("`Num`" in f.observed for f in by_class(record, "interface"))

    @pytest.mark.parametrize(
        ("alias", "call"),
        [
            ("", 'save("chart.svg", fig)\n'),
            ("", 'CairoMakie.save("chart.svg", fig)\n'),
            ("import CairoMakie as CM\n", 'CM.save("chart.svg", fig)\n'),
            ("const MK = Makie\n", 'MK.save("chart.svg", fig)\n'),
        ],
    )
    def test_a_string_inside_the_save_call_is_never_a_column_literal(self, alias: str, call: str) -> None:
        head = alias + HEAD + 'const FILE = "chart.svg"  # role: extra\n'
        record = check_jl(jl_source(extra=call, head=head))
        assert not by_class(record, "column-literal"), record.findings

    def test_a_save_of_another_module_gets_no_output_exemption(self) -> None:
        head = HEAD + 'const FILE = "chart.svg"  # role: extra\n'
        record = check_jl(jl_source(extra='JSON3.save("chart.svg", fig)\n', head=head))
        assert by_class(record, "column-literal")

    def test_a_style_keyword_value_equal_to_a_column_name_is_no_column_literal(self) -> None:
        head = HEAD + 'const WEIGHT = "bold"  # role: extra\n'
        styled = check_jl(jl_source(extra='text!(ax, 1, 1; text = "n", font = "bold")\n', head=head))
        assert not by_class(styled, "column-literal"), styled.findings
        typed = check_jl(jl_source(extra='text!(ax, 1, 1; text = "bold")\n', head=head))
        assert by_class(typed, "column-literal")
