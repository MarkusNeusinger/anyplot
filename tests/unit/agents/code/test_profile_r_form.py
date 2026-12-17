"""Tests for agents/anyplot/code/profiles/r/form.py: R adaptable-code form checker and CLI."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

import pytest

from agents.anyplot.code.profiles.r.form import R_CHECKER_VERSION, check, check_source, format_report, main, run_report
from agents.anyplot.code.profiles.r.regions import find_regions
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
    'IMPRINT_PALETTE <- c(\n  "' + '", "'.join(IMPRINT[:4]) + '",\n  "' + '", "'.join(IMPRINT[4:]) + '"\n)\n'
)

HEAD = (
    textwrap.dedent("""\
        library(ggplot2)
        library(dplyr)
        library(ragg)

        THEME <- Sys.getenv("ANYPLOT_THEME", "light")
        PAGE_BG <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
        INK <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
        """)
    + PALETTE_VECTOR
    + textwrap.dedent("""\

        QUARTER <- "Quarter"  # role: category
        PRODUCT_LINE <- "Product line"  # role: group
        SALES <- "Sales (thousand USD)"  # role: value
        """)
)

BLOCK = textwrap.dedent("""
    # Data: replace this block with your own table
    df <- tibble::tibble(
      !!QUARTER := rep(c("Q1", "Q2", "Q3", "Q4"), times = 3),
      !!PRODUCT_LINE := rep(c("Electronics", "Clothing", "Home & Garden"), each = 4),
      !!SALES := c(245, 312, 287, 425, 178, 195, 285, 310, 125, 210, 195, 165)
    )

    # Plot: reads only df and the constants above
""")

PLOT = textwrap.dedent("""\
    df <- df |> mutate(across(all_of(c(QUARTER, PRODUCT_LINE)), \\(v) factor(v, levels = unique(v))))
    p <- ggplot(df, aes(x = .data[[QUARTER]], y = .data[[SALES]], fill = .data[[PRODUCT_LINE]])) +
      geom_col(position = position_dodge(width = 0.8), width = 0.75) +
      scale_fill_manual(values = IMPRINT_PALETTE) +
      labs(x = QUARTER, y = SALES, fill = PRODUCT_LINE, title = "bar-grouped · r · ggplot2 · anyplot.ai")
""")

TAIL = textwrap.dedent("""\
    ggsave(
      filename = sprintf("plot-%s.png", THEME),
      plot = p,
      device = ragg::agg_png,
      width = 8,
      height = 4.5,
      units = "in",
      dpi = 400
    )
""")


def r_source(extra: str = "", *, head: str = HEAD, block: str = BLOCK, plot: str = PLOT, tail: str = TAIL) -> str:
    """Assemble the passing ggplot2 skeleton with optional extra plot statements."""
    return head + block + plot + textwrap.dedent(extra) + tail


def check_r(code: str, *, spec_id: str = "bar-grouped", roles=BAR_GROUPED_ROLES, shape: Shape = "table"):
    return check_source(code, spec_id, roles=roles, shape=shape)


def classes_of(record) -> set[str]:
    return {finding.cls for finding in record.findings}


def by_class(record, cls: str) -> list:
    return [finding for finding in record.findings if finding.cls == cls]


class TestSkeletons:
    def test_ggplot2_bar_grouped_skeleton_passes(self) -> None:
        record = check_r(r_source())
        assert record.status == "pass"
        assert record.findings == []
        assert record.constants == {"category": "QUARTER", "group": "PRODUCT_LINE", "value": "SALES"}
        assert record.color_role == "group"
        assert record.block is not None

    def test_records_carry_the_r_checker_version_not_python_s(self) -> None:
        excluded = check_source("library(ggplot2)\n", sorted(MAP_SPECS)[0], roles=[])
        records = [check_r(r_source()), check_r("x <- (\n"), excluded]
        assert [record.status for record in records] == ["pass", "fail", "excluded"]
        assert {record.to_dict()["version"] for record in records} == {R_CHECKER_VERSION}
        assert R_CHECKER_VERSION != CHECKER_VERSION

    def test_single_series_scatter_skeleton_with_first_palette_color_passes(self) -> None:
        code = (
            textwrap.dedent("""\
                library(ggplot2)
                library(ragg)

                THEME <- Sys.getenv("ANYPLOT_THEME", "light")
                PAGE_BG <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
                INK <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
                """)
            + PALETTE_VECTOR
            + textwrap.dedent("""\
                STUDY_HOURS <- "Study hours"  # role: x
                EXAM_SCORE <- "Exam score"  # role: y

                # Data: replace this block with your own table
                set.seed(42)
                hours <- rnorm(100, mean = 6, sd = 2)
                df <- tibble::tibble(
                  !!STUDY_HOURS := hours,
                  !!EXAM_SCORE := hours * 8 + rnorm(100, sd = 5) + 30
                )

                # Plot: reads only df and the constants above
                p <- ggplot(df, aes(x = .data[[STUDY_HOURS]], y = .data[[EXAM_SCORE]])) +
                  geom_point(color = IMPRINT_PALETTE[1], size = 2.5, alpha = 0.7) +
                  labs(title = "scatter-basic · r · ggplot2 · anyplot.ai", x = STUDY_HOURS, y = EXAM_SCORE)
                """)
            + TAIL
        )
        record = check_r(code, spec_id="scatter-basic", roles=SCATTER_ROLES)
        assert record.status == "pass"
        assert record.findings == []
        assert record.color_role is None

    def test_deeply_nested_expression_does_not_overflow_stack(self) -> None:
        nested = "val <- " + "(" * 1000 + "1" + ")" * 1000 + "\n"
        record = check_r(r_source(extra=nested))
        assert record.status == "pass"


class TestLayout:
    def test_syntax_error_fails_layout(self) -> None:
        record = check_r("x <- (\n")
        assert record.status == "fail"
        assert [f.cls for f in record.findings] == ["layout"]
        assert "does not parse" in record.findings[0].observed

    def test_missing_data_marker_fails_layout(self) -> None:
        record = check_r(r_source(block=BLOCK.replace("# Data: replace this block with your own table\n", "")))
        assert record.status == "fail"
        assert "layout" in classes_of(record)
        assert record.block is None

    def test_missing_plot_marker_fails_layout(self) -> None:
        record = check_r(r_source(block=BLOCK.replace("# Plot: reads only df and the constants above\n", "")))
        assert record.status == "fail"
        assert any("no column-0 # Plot marker" in f.observed for f in by_class(record, "layout"))

    def test_two_data_markers_fail_layout(self) -> None:
        code = r_source(block=BLOCK.replace("# Plot:", "# Data: second\nx <- 1\n# Plot:"))
        assert any("second # Data block" in f.observed for f in by_class(check_r(code), "layout"))

    @pytest.mark.parametrize("code", [r_source(extra="# Plot: annotations\n"), r_source(head=HEAD + "# Plot\n")])
    def test_extra_plot_section_comments_pass_as_in_python(self, code: str) -> None:
        # The convention limits the # Data block, not the comments around it; the block
        # still closes at the first # Plot after # Data, as in core/adaptability.py.
        record = check_r(code)
        assert by_class(record, "layout") == []
        assert record.block is not None

    def test_empty_data_block_fails_layout(self) -> None:
        block = "\n# Data\n# Plot\n"
        record = check_r(r_source(block=block))
        assert any("empty Data block" in f.observed for f in by_class(record, "layout"))

    def test_df_not_last_statement_in_block_fails_layout(self) -> None:
        """Mutation target for layout: last statement in the Data block must bind `df`."""
        block = BLOCK.replace("\n# Plot:", "\ntop_val <- max(df[[SALES]])\n\n# Plot:")
        record = check_r(r_source(block=block))
        assert record.status == "fail"
        assert any("not a statement that binds df" in f.observed for f in by_class(record, "layout"))

    def test_equals_assignment_for_df_is_accepted(self) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", "df = tibble::tibble(")
        assert by_class(check_r(r_source(block=block)), "layout") == []

    @pytest.mark.parametrize(
        "call",
        [
            "p0 <- ggplot(df, aes(x = .data[[QUARTER]]))",
            "g0 <- geom_col()",
            "t0 <- theme(axis.text = element_blank())",
            "s0 <- scale_fill_manual(values = IMPRINT_PALETTE)",
            'ggsave("out.png")',
        ],
    )
    def test_plotting_call_inside_data_block_fails_layout(self, call: str) -> None:
        block = BLOCK.replace("# Data: replace this block with your own table\n", f"# Data\n{call}\n")
        assert any("inside the Data block" in f.observed for f in by_class(check_r(r_source(block=block)), "layout"))

    @pytest.mark.parametrize(
        "call",
        [
            "p0 <- ggplot()",
            "g0 <- geom_point()",
            "t0 <- theme(plot.title = element_text(size = 12))",
            "s0 <- scale_color_manual(values = IMPRINT_PALETTE)",
            'ggsave("out.png")',
        ],
    )
    def test_plotting_call_above_data_block_fails_layout(self, call: str) -> None:
        code = r_source(head=HEAD + call + "\n")
        assert any("above the Data block" in f.observed for f in by_class(check_r(code), "layout"))

    @pytest.mark.parametrize(
        "setup",
        [
            "theme_set(theme_minimal(base_size = 8))\n",
            'theme_set(theme_minimal(base_size = 8) + theme(legend.position = "top"))\n',
            'theme_update(legend.position = "top")\n',
            'make_theme <- function() theme_minimal(base_size = 8) + theme(legend.position = "top")\n',
        ],
    )
    def test_theme_setup_and_function_definitions_above_data_block_are_allowed(self, setup: str) -> None:
        code = r_source(head=HEAD + setup)
        assert by_class(check_r(code), "layout") == []

    def test_theme_token_inside_data_block_fails_layout(self) -> None:
        block = BLOCK.replace("# Data: replace this block with your own table\n", "# Data\nbg <- INK\n")
        assert any("theme token `INK`" in f.observed for f in by_class(check_r(r_source(block=block)), "layout"))

    def test_palette_read_inside_data_block_fails_layout(self) -> None:
        block = BLOCK.replace("# Data: replace this block with your own table\n", "# Data\ncols <- IMPRINT_PALETTE\n")
        observed = [f.observed for f in by_class(check_r(r_source(block=block)), "layout")]
        assert "reads the theme token `IMPRINT_PALETTE` inside the Data block" in observed

    def test_right_assignment_binds_df(self) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", "tibble::tibble(").replace(
            "!!SALES := c(245, 312, 287, 425, 178, 195, 285, 310, 125, 210, 195, 165)\n)",
            "!!SALES := c(245, 312, 287, 425, 178, 195, 285, 310, 125, 210, 195, 165)\n) -> df",
        )
        assert "-> df" in block
        assert by_class(check_r(r_source(block=block)), "layout") == []

    def test_generated_spec_needs_no_df_at_end_of_block(self) -> None:
        code = HEAD + "\n# Data\nparam_n <- 100\n# Plot\n" + TAIL
        record = check_r(code, spec_id="gen-demo", roles=parse_roles(["`content` (string) - text"]), shape="generated")
        assert by_class(record, "layout") == []


class TestColumns:
    def test_missing_role_comment_fails_columns(self) -> None:
        """Mutation target for columns: removing `# role:` must trigger a `columns` finding."""
        head = HEAD.replace('QUARTER <- "Quarter"  # role: category', 'QUARTER <- "Quarter"')
        record = check_r(r_source(head=head))
        assert record.status == "fail"
        assert any("has no column constant for the required role `category`" in f.observed for f in record.findings)

    def test_malformed_role_comment_fails_columns(self) -> None:
        head = HEAD.replace("# role: category", "# role: category (quarter label)")
        assert any("writes the role comment" in f.observed for f in by_class(check_r(r_source(head=head)), "columns"))

    def test_unknown_role_fails_columns(self) -> None:
        head = HEAD.replace("# role: category", "# role: mystery")
        assert any("unknown role `mystery`" in f.observed for f in by_class(check_r(r_source(head=head)), "columns"))

    def test_extra_role_is_accepted(self) -> None:
        head = HEAD + 'NOTE_COL <- "Notes"  # role: extra\n'
        record = check_r(r_source(head=head))
        assert record.status == "pass"
        assert "extra" not in record.constants

    def test_duplicate_role_fails_columns(self) -> None:
        head = HEAD + 'QUARTER_TWO <- "Quarter two"  # role: category\n'
        assert any("already has" in f.observed for f in by_class(check_r(r_source(head=head)), "columns"))

    def test_non_string_constant_fails_columns(self) -> None:
        head = HEAD.replace('QUARTER <- "Quarter"', "QUARTER <- 42")
        assert any("not a column-name string" in f.observed for f in by_class(check_r(r_source(head=head)), "columns"))

    def test_variadic_role_takes_string_vector_only(self) -> None:
        roles = parse_roles(["`x` (numeric) - x", "`y1, y2, ...` (numeric) - series"])
        good_head = HEAD.split("QUARTER")[0] + 'X <- "X"  # role: x\nYS <- c("Y1", "Y2")  # role: y\n'
        good_block = "\n# Data\ndf <- tibble::tibble(!!X := 1:2, Y1 = 1:2, Y2 = 3:4)\n# Plot\n"
        good_plot = "p <- ggplot(df, aes(x = .data[[X]], y = .data[[YS[1]]])) + geom_point()\n"
        assert by_class(check_r(good_head + good_block + good_plot + TAIL, roles=roles), "columns") == []

        bad_head = HEAD.split("QUARTER")[0] + 'X <- "X"  # role: x\nYS <- "Y1"  # role: y\n'
        assert any(
            "not a vector of column-name strings" in f.observed
            for f in by_class(check_r(bad_head + good_block + good_plot + TAIL, roles=roles), "columns")
        )

    def test_constant_below_data_marker_fails_columns(self) -> None:
        head = HEAD.replace('QUARTER <- "Quarter"  # role: category\n', "")
        block = BLOCK.replace("# Plot:", 'QUARTER <- "Quarter"  # role: category\n# Plot:')
        assert any(
            "below the # Data marker" in f.observed
            for f in by_class(check_r(r_source(head=head, block=block)), "columns")
        )

    def test_computed_and_matrix_roles_require_no_constants(self) -> None:
        roles = parse_roles(
            [
                "`date` (datetime) - Date",
                "`close` (numeric) - Close price",
                "`sma_short` (numeric) - Computed 20-day moving average",
            ]
        )
        head = HEAD.split("QUARTER")[0] + 'DATE <- "Date"  # role: date\nCLOSE <- "Close"\n'
        head = head.replace('CLOSE <- "Close"', 'CLOSE <- "Close"  # role: close')
        block = "\n# Data\ndf <- tibble::tibble(!!DATE := 1:3, !!CLOSE := c(10, 11, 12))\n# Plot\n"
        plot = "p <- ggplot(df, aes(x = .data[[DATE]], y = .data[[CLOSE]])) + geom_line()\n"
        assert by_class(check_r(head + block + plot + TAIL, spec_id="indicator-sma", roles=roles), "columns") == []

        matrix_roles = parse_roles(["`correlation_matrix` (numeric matrix) - Matrix"])
        mat_code = HEAD.split("QUARTER")[0] + "\n# Data\ndf <- data.frame(a = 1:2, b = 3:4)\n# Plot\n" + TAIL
        assert (
            by_class(check_r(mat_code, spec_id="heatmap-correlation", roles=matrix_roles, shape="matrix"), "columns")
            == []
        )


class TestInterface:
    def test_reading_block_variable_below_plot_fails_interface(self) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", "raw_sales <- c(10, 20, 30)\ndf <- tibble::tibble(")
        record = check_r(r_source(block=block, extra="n_raw <- length(raw_sales)\n"))
        assert record.status == "fail"
        assert [f.observed for f in by_class(record, "interface")] == ["reads `raw_sales`, which the Data block binds"]

    def test_reading_block_helper_below_plot_fails_interface(self) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", "gen_helper <- function(x) x * 2\ndf <- tibble::tibble(")
        record = check_r(r_source(block=block, extra="y <- gen_helper(nrow(df))\n"))
        assert any("reads `gen_helper`" in f.observed for f in by_class(record, "interface"))

    def test_rebinding_every_path_or_shadowing_passes(self) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", "scale <- 2\nv <- 1\ndf <- tibble::tibble(")
        extra = textwrap.dedent("""\
            if (nrow(df) > 2) {
              scale <- 3
            } else {
              scale <- 4
            }
            out <- scale
            fmt <- function(v) v + 1
        """)
        assert by_class(check_r(r_source(block=block, extra=extra)), "interface") == []

    @pytest.mark.parametrize(
        "extra",
        [
            "if (nrow(df) > 2) {\n  scale <- 3\n}\nout <- scale\n",
            "for (k in seq_len(nrow(df))) {\n  scale <- 3\n}\nout <- scale\n",
            "scale[1] <- 3\n",
            "fn <- function(x) x * scale\n",
        ],
    )
    def test_partial_rebind_or_outer_capture_still_fails_interface(self, extra: str) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", "scale <- 2\ndf <- tibble::tibble(")
        assert by_class(check_r(r_source(block=block, extra=extra)), "interface")

    @pytest.mark.parametrize(
        ("block_line", "extra"),
        [
            (
                "n <- 12",
                "counts <- df |> count(.data[[PRODUCT_LINE]])\n"
                "p2 <- ggplot(counts, aes(x = .data[[PRODUCT_LINE]], y = n)) + geom_col()\n",
            ),
            (
                "level <- 2",
                "df2 <- df |> mutate(level = .data[[SALES]] / 100)\n"
                "p2 <- ggplot(df2, aes(x = .data[[QUARTER]], y = level)) + geom_col()\n",
            ),
            ("n <- 100", "k_tab <- df |> summarise(k = n())\n"),
            ("x <- 1:12\ny <- 2", 'p <- p + geom_smooth(formula = y ~ x, method = "lm")\n'),
            ("count <- 5", "p <- p + geom_histogram(aes(y = after_stat(count)))\n"),
        ],
    )
    def test_data_mask_columns_calls_formulas_and_stat_variables_are_not_block_reads(
        self, block_line: str, extra: str
    ) -> None:
        # In R these names resolve to a column of the layer's data, to a function, to an
        # aesthetic or to a computed stat variable, never to the Data block's binding.
        block = BLOCK.replace("df <- tibble::tibble(", f"{block_line}\ndf <- tibble::tibble(")
        assert by_class(check_r(r_source(block=block, extra=extra)), "interface") == []

    def test_sample_column_in_aes_is_a_column_literal_not_a_block_read(self) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", "share <- rep(0.5, 12)\ndf <- tibble::tibble(\n  share = share,")
        record = check_r(r_source(block=block, extra="p <- p + aes(alpha = share)\n"))
        assert by_class(record, "interface") == []
        assert any("`share`" in f.observed for f in by_class(record, "column-literal"))

    def test_calling_a_function_the_block_built_fails_interface(self) -> None:
        block = BLOCK.replace(
            "df <- tibble::tibble(", "ramp <- stats::splinefun(1:3, c(2, 4, 3))\ndf <- tibble::tibble("
        )
        observed = [f.observed for f in by_class(check_r(r_source(block=block, extra="w <- ramp(2.5)\n")), "interface")]
        assert observed == ["reads `ramp`, which the Data block binds"]

    def test_formula_parameter_other_than_x_and_y_fails_interface(self) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", "x <- 1:12\ndeg <- 2\ndf <- tibble::tibble(")
        extra = 'p <- p + geom_smooth(formula = y ~ poly(x, deg), method = "lm")\n'
        observed = [f.observed for f in by_class(check_r(r_source(block=block, extra=extra)), "interface")]
        assert observed == ["reads `deg`, which the Data block binds"]

    def test_block_scalar_inside_a_dplyr_verb_still_fails_interface(self) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", "cutoff <- 300\ndf <- tibble::tibble(")
        extra = "top <- df |> filter(.data[[SALES]] > cutoff)\n"
        observed = [f.observed for f in by_class(check_r(r_source(block=block, extra=extra)), "interface")]
        assert observed == ["reads `cutoff`, which the Data block binds"]

    def test_network_allows_nodes_and_generated_skips_interface(self) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", "nodes <- tibble::tibble(id = 1:2)\ndf <- tibble::tibble(")
        net_roles = parse_roles(["`source` (string) - src", "`target` (string) - dst"])
        net_head = HEAD.split("QUARTER")[0] + 'SRC <- "src"  # role: source\nDST <- "dst"  # role: target\n'
        net_code = net_head + block + "p <- ggplot(nodes, aes(x = id, y = id)) + geom_point()\n" + TAIL
        assert by_class(check_r(net_code, spec_id="net-demo", roles=net_roles, shape="network"), "interface") == []
        assert by_class(check_r(r_source(block=block, extra="n_nodes <- nrow(nodes)\n")), "interface")

        gen_code = HEAD.split("QUARTER")[0] + "\n# Data\nparam <- 10\n# Plot\nval <- param * 2\n" + TAIL
        assert (
            by_class(
                check_r(gen_code, spec_id="gen-demo", roles=parse_roles(["`k` (string)"]), shape="generated"),
                "interface",
            )
            == []
        )


class TestColumnLiteral:
    def test_quoted_column_string_fails(self) -> None:
        record = check_r(r_source(extra='p <- p + labs(x = "Quarter")\n'))
        assert record.status == "fail"
        assert [f.observed for f in by_class(record, "column-literal")] == ["types the column name 'Quarter'"]

    def test_bracket_string_lookup_fails(self) -> None:
        record = check_r(r_source(extra='q <- df[["Quarter"]]\n'))
        assert by_class(record, "column-literal")

    @pytest.mark.parametrize("expr", ["x_vals <- df$Quarter\n", "p <- p + aes(x = .data$Quarter)\n"])
    def test_dollar_column_extraction_fails(self, expr: str) -> None:
        record = check_r(r_source(extra=expr))
        assert record.status == "fail"
        assert any("reads `" in f.observed for f in by_class(record, "column-literal"))

    def test_bare_symbol_in_aes_fails(self) -> None:
        """Mutation target for column-literal: skipping bare symbols in `aes()` must let this pass."""
        plot = PLOT.replace(".data[[QUARTER]]", "Quarter")
        record = check_r(r_source(plot=plot))
        assert record.status == "fail"
        assert any("bare column name `Quarter` in `aes(...)`" in f.observed for f in by_class(record, "column-literal"))

    @pytest.mark.parametrize(
        ("extra", "expected_callee"),
        [("p <- p + facet_wrap(~Quarter)\n", "facet_wrap"), ("p <- p + facet_grid(vars(Quarter))\n", "vars")],
    )
    def test_bare_symbol_in_facet_and_vars_fails(self, extra: str, expected_callee: str) -> None:
        record = check_r(r_source(extra=extra))
        assert any(f"`{expected_callee}(...)`" in f.observed for f in by_class(record, "column-literal"))

    def test_dplyr_table_argument_is_not_flagged_while_named_data_still_checks_nse(self) -> None:
        data_block = BLOCK.replace(
            "# Plot: reads only df and the constants above\n",
            "df$tbl <- seq_len(nrow(df))\n\n# Plot: reads only df and the constants above\n",
        )
        ok_extra = "tbl <- df\nout_ok <- dplyr::filter(tbl, .data[[QUARTER]] == .data[[QUARTER]])\n"
        assert by_class(check_r(r_source(block=data_block, extra=ok_extra)), "column-literal") == []

        bad_extra = "out_bad <- dplyr::filter(.data = df, tbl == 1)\n"
        hits = by_class(check_r(r_source(block=data_block, extra=bad_extra)), "column-literal")
        assert any("`tbl`" in f.observed for f in hits)

    def test_intermediate_combined_frames_share_columns_without_leaking_helper_grids(self) -> None:
        block = textwrap.dedent("""
            # Data
            cells <- expand.grid(helper_col = c("A", "B"), helper_num = 1:2, stringsAsFactors = FALSE)
            acf_df <- data.frame(lag = seq_along(cells$helper_num), corr = c(0.4, 0.2), type = "ACF")
            pacf_df <- data.frame(lag = seq_along(cells$helper_num), corr = c(0.1, -0.2), type = "PACF")
            df <- rbind(acf_df, pacf_df)
            df[[QUARTER]] <- rep(c("Q1", "Q2"), times = 2)
            df[[PRODUCT_LINE]] <- rep("Electronics", 4)
            df[[SALES]] <- c(10, 20, 30, 40)

            # Plot
        """)
        no_helper_extra = "p2 <- ggplot(df, aes(x = lag, y = corr)) + geom_col()\n"
        hits = by_class(check_r(r_source(block=block, extra=no_helper_extra)), "column-literal")
        observed = [f.observed for f in hits]
        assert any("`lag`" in text for text in observed)
        assert any("`corr`" in text for text in observed)

        helper_in_aes = "p2 <- ggplot(df, aes(x = helper_col, y = .data[[SALES]])) + geom_col()\n"
        helper_hits = by_class(check_r(r_source(block=block, extra=helper_in_aes)), "column-literal")
        assert not any("`helper_col`" in f.observed for f in helper_hits)

    def test_quoted_vector_keys_flag_column_and_sample_literals_outside_property_keys(self) -> None:
        col_key = 'named_cols <- c("Quarter" = IMPRINT_PALETTE[1])\n'
        assert any("'Quarter'" in f.observed for f in by_class(check_r(r_source(extra=col_key)), "column-literal"))
        sample_key = 'named_vals <- c("Electronics" = PAGE_BG)\n'
        assert any(
            "'Electronics'" in f.observed for f in by_class(check_r(r_source(extra=sample_key)), "sample-literal")
        )
        prop_key = 'opts <- list("plot_bg" = PAGE_BG)\n'
        assert by_class(check_r(r_source(extra=prop_key)), "sample-literal") == []

    def test_snake_case_sample_value_as_a_list_key_is_a_property_name(self) -> None:
        block = BLOCK.replace('"Electronics", "Clothing", "Home & Garden"', '"electronics", "clothing", "garden"')
        as_key = 'opts <- list("electronics" = PAGE_BG)\n'
        assert by_class(check_r(r_source(block=block, extra=as_key)), "sample-literal") == []
        as_value = 'opts <- list(first = "electronics")\n'
        assert by_class(check_r(r_source(block=block, extra=as_value)), "sample-literal")

    @pytest.mark.parametrize("aesthetic", ["shape", "linetype", "colour", "fill"])
    def test_typed_legend_title_in_labs_fails(self, aesthetic: str) -> None:
        record = check_r(r_source(extra=f'p <- p + labs({aesthetic} = "Quarter")\n'))
        assert [f.observed for f in by_class(record, "column-literal")] == ["types the column name 'Quarter'"]

    @pytest.mark.parametrize(
        ("column", "extra"),
        [
            ("label", 'p <- p + annotate("label", x = 1, y = 300, label = "note")\n'),
            ("text", 'p <- p + annotate("text", x = 1, y = 300, label = "note")\n'),
            ("top", 'p <- p + theme(legend.position = "top")\n'),
        ],
    )
    def test_geom_names_and_theme_settings_are_not_column_literals(self, column: str, extra: str) -> None:
        block = BLOCK.replace("df <- tibble::tibble(", f'df <- tibble::tibble(\n  {column} = "x",')
        assert by_class(check_r(r_source(block=block, extra=extra)), "column-literal") == []

    @pytest.mark.parametrize(
        "extra",
        [
            "sub <- filter(df, Quarter == .data[[QUARTER]])\n",
            "sub <- df |> group_by(Quarter)\n",
            "sub <- df |> arrange(Quarter)\n",
            "sub <- df |> select(Quarter)\n",
            "sub <- tidyr::pivot_longer(df, cols = Quarter)\n",
        ],
    )
    def test_bare_symbol_in_dplyr_and_tidyr_verbs_fails(self, extra: str) -> None:
        record = check_r(r_source(extra=extra))
        assert record.status == "fail"
        assert by_class(record, "column-literal")

    def test_bare_column_from_tibble_without_constant_fails(self) -> None:
        block = "\n# Data\ndf <- tibble::tibble(Quarter = c('Q1', 'Q2'), Sales = c(10, 20))\n# Plot\n"
        plot = "df_sum <- df |> summarise(total = sum(Sales))\np <- ggplot(df_sum, aes(x = Quarter, y = total)) + geom_col()\n"
        record = check_r(HEAD.split("QUARTER")[0] + block + plot + TAIL)
        observed = [f.observed for f in by_class(record, "column-literal")]
        assert any("`Sales`" in item for item in observed)
        assert any("`Quarter`" in item for item in observed)
        assert not any("`total`" in item for item in observed)

    def test_derived_column_and_style_keywords_and_all_of_pass(self) -> None:
        extra = textwrap.dedent("""\
            df_totals <- df |>
              group_by(.data[[QUARTER]]) |>
              summarise(total = sum(.data[[SALES]]), .groups = "drop")
            p2 <- ggplot(df_totals, aes(x = .data[[QUARTER]], y = total)) +
              geom_col(orientation = "y")
        """)
        assert by_class(check_r(r_source(extra=extra)), "column-literal") == []


class TestDfComparison:
    @pytest.mark.parametrize(
        "extra",
        [
            'sub <- df[df[[QUARTER]] == "Q1", ]\n',
            'sub <- df[df[[QUARTER]] != "Q4", ]\n',
            'sub <- df |> filter(.data[[QUARTER]] == "Q2")\n',
        ],
    )
    def test_equality_comparison_with_literal_fails(self, extra: str) -> None:
        record = check_r(r_source(extra=extra))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    def test_in_operator_comparison_with_literal_fails(self) -> None:
        """Mutation target for df-comparison: ignoring `%in%` must let this pass."""
        extra = 'sub <- df[df[[QUARTER]] %in% c("Q1", "Q2"), ]\n'
        record = check_r(r_source(extra=extra))
        assert record.status == "fail"
        assert any('%in% c("Q1", "Q2")' in f.cause for f in by_class(record, "df-comparison"))

        extra_pipe = 'sub2 <- df |> filter(.data[[QUARTER]] %in% c("Q1", "Q2"))\n'
        assert by_class(check_r(r_source(extra=extra_pipe)), "df-comparison")

    @pytest.mark.parametrize(
        "extra", ['sub <- df["Q1" == df[[QUARTER]], ]\n', 'sub <- df[c("Q1", "Q2") %in% df[[QUARTER]], ]\n']
    )
    def test_literal_on_the_left_of_the_comparison_fails(self, extra: str) -> None:
        assert by_class(check_r(r_source(extra=extra)), "df-comparison")

    def test_single_assigned_literal_alias_is_caught(self) -> None:
        extra = textwrap.dedent("""\
            peak_q <- "Q3"
            sub <- df[df[[QUARTER]] == peak_q, ]
        """)
        assert any("peak_q" in f.observed for f in by_class(check_r(r_source(extra=extra)), "df-comparison"))

    @pytest.mark.parametrize(
        "extra",
        [
            'df_copy <- df\nsub <- df_copy[df_copy[[QUARTER]] == "Q1", ]\n',
            'q_vals <- df[[QUARTER]]\nhit <- q_vals[q_vals == "Q1"]\n',
            'sub <- dplyr::filter(df, Quarter == "Q1")\n',
        ],
    )
    def test_bare_df_alias_derived_scalar_and_nse_bare_column_comparisons(self, extra: str) -> None:
        record = check_r(r_source(extra=extra))
        assert record.status == "fail"
        assert by_class(record, "df-comparison")

    def test_computed_bounds_inequality_and_neutral_values_pass(self) -> None:
        extra = textwrap.dedent("""\
            top_sales <- max(df[[SALES]])
            peak <- df[df[[SALES]] == top_sales, ]
            above <- df[df[[SALES]] >= 200, ]
            zero_rows <- df[df[[SALES]] == 0, ]
        """)
        assert by_class(check_r(r_source(extra=extra)), "df-comparison") == []


class TestPalette:
    def test_short_seven_entry_palette_fails(self) -> None:
        """Mutation target for palette: accepting 7 of 8 entries must let this pass."""
        short_pal = 'IMPRINT_PALETTE <- c("' + '", "'.join(IMPRINT[:7]) + '")\n'
        head = HEAD.replace(PALETTE_VECTOR, short_pal)
        record = check_r(r_source(head=head))
        assert record.status == "fail"
        assert any("lists 7 of 8 positions" in f.observed for f in by_class(record, "palette"))

    def test_out_of_order_palette_fails(self) -> None:
        reordered = 'IMPRINT_PALETTE <- c("' + '", "'.join(reversed(IMPRINT)) + '")\n'
        head = HEAD.replace(PALETTE_VECTOR, reordered)
        assert any("out of canonical order" in f.observed for f in by_class(check_r(r_source(head=head)), "palette"))

    def test_missing_palette_for_required_color_role_fails(self) -> None:
        head = HEAD.replace(PALETTE_VECTOR, "")
        assert any("has no Imprint palette" in f.observed for f in by_class(check_r(r_source(head=head)), "palette"))

    def test_a_declared_but_unread_palette_fails(self) -> None:
        plot = PLOT.replace("values = IMPRINT_PALETTE", 'values = c("#123456", "#654321", "#abcdef")')
        findings = by_class(check_r(r_source(plot=plot)), "palette")
        assert [f.observed for f in findings] == [
            "declares `IMPRINT_PALETTE` but never reads it and reads no Imprint ramp, while the spec's `group` role "
            "may color the marks"
        ]

    @pytest.mark.parametrize("ramp", ["SEQ_MARKS", "DIV_MID_MARKS", "IMPRINT_SEQ"])
    def test_a_ramp_read_carries_the_colour_role(self, ramp: str) -> None:
        """Ordered groups on steps of one ramp, as the style guide's "Ordered Categories" asks."""
        head = HEAD.replace(PALETTE_VECTOR, f'{ramp} <- c("#009E73", "#024582", "#351E45")\n')
        plot = PLOT.replace(
            "scale_fill_manual(values = IMPRINT_PALETTE)",
            f"scale_fill_manual(values = grDevices::colorRampPalette({ramp})(nlevels(df[[PRODUCT_LINE]])))",
        )
        assert by_class(check_r(r_source(head=head, plot=plot)), "palette") == []

    def test_a_declared_but_unread_ramp_is_no_use(self) -> None:
        head = HEAD.replace(PALETTE_VECTOR, 'SEQ_MARKS <- c("#009E73", "#024582", "#351E45")\n')
        plot = PLOT.replace("values = IMPRINT_PALETTE", 'values = c("#123456", "#654321", "#abcdef")')
        assert by_class(check_r(r_source(head=head, plot=plot)), "palette")

    @pytest.mark.parametrize(
        ("aliases", "used"),
        [
            # `p` is the fixture's plot, so the aliases take other names
            ("pal <- IMPRINT_PALETTE\n", False),
            ("pal <- IMPRINT_PALETTE\nIMPRINT_PALETTE -> q\n", False),
            ("pal <- IMPRINT_PALETTE\nq <- pal\nfirst <- q[1]\n", True),
        ],
    )
    def test_an_alias_counts_only_when_it_is_read(self, aliases: str, used: bool) -> None:
        plot = PLOT.replace("values = IMPRINT_PALETTE", 'values = c("#123456", "#654321", "#abcdef")')
        findings = by_class(check_r(r_source(aliases, plot=plot)), "palette")
        assert (findings == []) is used

    def test_a_count_of_the_palette_is_no_colour_use(self) -> None:
        plot = PLOT.replace("values = IMPRINT_PALETTE", 'values = c("#123456", "#654321", "#abcdef")')
        code = r_source("n_colors <- length(IMPRINT_PALETTE)\n", plot=plot)
        assert any("never reads it" in f.observed for f in by_class(check_r(code), "palette"))

    @pytest.mark.parametrize(
        "extra",
        [
            "cols <- IMPRINT_PALETTE[1:3]\n",
            "cols <- IMPRINT_PALETTE[c(1, 2)]\n",
            "cols <- IMPRINT_PALETTE[seq_len(3)]\n",
            "cols <- utils::head(IMPRINT_PALETTE, 3)\n",
        ],
    )
    def test_literal_palette_slice_fails(self, extra: str) -> None:
        record = check_r(r_source(extra=extra))
        assert record.status == "fail"
        assert by_class(record, "palette")

    @pytest.mark.parametrize(
        "extra",
        [
            "p <- p + geom_hline(yintercept = 0, color = IMPRINT_PALETTE[5])\n",
            "c1 <- IMPRINT_PALETTE[1]\n",
            "rest <- IMPRINT_PALETTE[-1]\n",
        ],
    )
    def test_single_palette_position_passes_under_a_color_role(self, extra: str) -> None:
        # ggplot2.md names position 1 the single-series color and position 5 the semantic
        # red, and the Python checker has no index rule either.
        record = check_r(r_source(extra=extra))
        assert record.color_role == "group"
        assert by_class(record, "palette") == []

    def test_dynamic_palette_subset_passes(self) -> None:
        extra = (
            "n_grp <- nlevels(df[[PRODUCT_LINE]])\n"
            "cols_seq <- IMPRINT_PALETTE[seq_len(n_grp)]\n"
            "cols_range <- IMPRINT_PALETTE[1:n_grp]\n"
        )
        assert by_class(check_r(r_source(extra=extra)), "palette") == []

    def test_short_palette_without_color_role_passes(self) -> None:
        short_pal = 'IMPRINT_PALETTE <- c("' + '", "'.join(IMPRINT[:3]) + '")\n'
        code = (
            textwrap.dedent("""\
                library(ggplot2)
                library(ragg)

                THEME <- Sys.getenv("ANYPLOT_THEME", "light")
                PAGE_BG <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
                INK <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
                """)
            + short_pal
            + textwrap.dedent("""\
                STUDY_HOURS <- "Study hours"  # role: x
                EXAM_SCORE <- "Exam score"  # role: y

                # Data
                hours <- 1:5
                df <- tibble::tibble(!!STUDY_HOURS := hours, !!EXAM_SCORE := hours * 2)

                # Plot
                p <- ggplot(df, aes(x = .data[[STUDY_HOURS]], y = .data[[EXAM_SCORE]])) +
                  geom_point(color = IMPRINT_PALETTE[1])
                """)
            + TAIL
        )
        record = check_r(code, spec_id="scatter-basic", roles=SCATTER_ROLES)
        assert record.status == "pass"
        assert by_class(record, "palette") == []


class TestExistingRulesMustStillWin:
    def test_map_spec_without_block_is_excluded(self) -> None:
        map_spec = sorted(MAP_SPECS)[0]
        record = check_source("library(ggplot2)\np <- ggplot()\n", map_spec, roles=[])
        assert record.shape == "excluded"
        assert record.status == "excluded"
        assert record.findings == []

    @pytest.mark.parametrize(
        ("data_marker", "plot_marker"), [("## Data", "## Plot"), ("# --- Data ---", "# --- Plot ---")]
    )
    def test_loose_markers_fail_form_layout_while_regions_finds_block(self, data_marker: str, plot_marker: str) -> None:
        block = BLOCK.replace("# Data: replace this block with your own table", data_marker).replace(
            "# Plot: reads only df and the constants above", plot_marker
        )
        code = r_source(block=block)
        record = check_r(code)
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
            ('p <- p + labs(subtitle = "Electronics")\n', "sample-literal"),
            ('p <- p + annotate("text", x = Inf, y = Inf, label = "r = 0.87")\n', "statistic-text"),
            ("p <- p + ylim(0, 500)\n", "data-coordinate"),
            ('p <- p + scale_x_discrete(limits = c("Alpha", "Beta"))\n', "data-coordinate"),
        ],
    )
    def test_advisory_findings_keep_passing_status(self, extra: str, expected_cls: str) -> None:
        record = check_r(r_source(extra=extra))
        assert record.status == "pass"
        hits = by_class(record, expected_cls)
        assert len(hits) == 1
        assert hits[0].advisory is True

    def test_data_coordinate_keeps_source_argument_order(self) -> None:
        extra = "p <- p + scale_y_continuous(breaks = c(100, 300, 600))\n"
        hits = by_class(check_r(r_source(extra=extra)), "data-coordinate")
        assert len(hits) == 1
        assert "100, 300, 600" in hits[0].observed


class TestCliAndFileApi:
    def test_check_and_cli_exit_codes(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        spec = tmp_path / "bar-grouped" / "specification.md"
        spec.parent.mkdir()
        spec.write_text(
            "## Data\n- `category` (categorical) - cat\n- `group` (categorical) - grp\n- `value` (numeric) - val\n",
            encoding="utf-8",
        )
        impl = tmp_path / "bar-grouped" / "implementations" / "r" / "ggplot2.R"
        impl.parent.mkdir(parents=True)
        impl.write_text(r_source(), encoding="utf-8")

        assert check(impl, spec).status == "pass"

        out_json = tmp_path / "out.json"
        assert main(["check", str(impl), "--spec", str(spec), "--out", str(out_json)]) == 0
        payload = json.loads(out_json.read_text(encoding="utf-8"))
        assert payload["status"] == "pass"

        impl.write_text(r_source(extra='p <- p + labs(x = "Quarter")\n'), encoding="utf-8")
        capsys.readouterr()
        assert main(["check", str(impl), "--spec", str(spec)]) == 1
        out_lines = capsys.readouterr().out.strip().splitlines()
        assert json.loads(out_lines[0])["status"] == "fail"
        assert DEFECT_RE.match(out_lines[1])

        map_impl = tmp_path / "choropleth-basic" / "implementations" / "r" / "ggplot2.R"
        map_spec = tmp_path / "choropleth-basic" / "specification.md"
        map_impl.parent.mkdir(parents=True)
        map_spec.write_text("## Data\n- `region` (categorical) - region\n", encoding="utf-8")
        map_impl.write_text("library(ggplot2)\n", encoding="utf-8")
        assert main(["check", str(map_impl)]) == 0

        assert main(["check", str(tmp_path / "missing.R")]) == 2

    def test_report_json_and_markdown(self, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        plots = tmp_path / "plots"
        spec_dir = plots / "bar-grouped"
        (spec_dir / "implementations" / "r").mkdir(parents=True)
        (spec_dir / "specification.md").write_text(
            "## Data\n- `category` (categorical) - cat\n- `group` (categorical) - grp\n- `value` (numeric) - val\n",
            encoding="utf-8",
        )
        (spec_dir / "implementations" / "r" / "ggplot2.R").write_text(r_source(), encoding="utf-8")

        results = run_report(plots)
        assert len(results) == 1
        md = format_report(results)
        assert "| ggplot2 | 1 | 1 | 0 | 0 |" in md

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
