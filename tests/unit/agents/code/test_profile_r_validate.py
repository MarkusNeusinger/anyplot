"""Tests for agents/anyplot/code/profiles/r/validate.py: the SECURITY and ADAPTATION profiles for R."""

import re
from collections import Counter

import pytest

from agents.anyplot.code.profiles.r.coupling import DATASET_PACKAGES
from agents.anyplot.code.profiles.r.normalise import normalise
from agents.anyplot.code.profiles.r.validate import (
    LIBRARY_ALLOWLIST,
    NAMESPACE_FUNCTIONS,
    WIDTH_ARGUMENTS,
    denied,
    validate_adaptation,
    validate_security,
)
from agents.anyplot.code.validate import Finding

from .conftest import R_CATALOGUE_FILES, R_CATALOGUE_NORMALISED, source


FONT = 'font <- systemfonts::match_fonts("Liberation Sans", weight = "bold")\n'
"""The one font a glyph reader may open, as sequence-logo-basic binds it."""
SAVE = (
    'ggsave(filename = sprintf("plot-%s.png", THEME), plot = p, device = ragg::agg_png, '
    'width = 8, height = 4.5, units = "in", dpi = 400)\n'
)


def program(body: str) -> str:
    """A minimal valid R plot around `body`: the theme statement first, the protected save last."""
    return f'library(ggplot2)\nTHEME <- Sys.getenv("ANYPLOT_THEME", "light")\n{body}\n{SAVE}'


def rules(findings: list[Finding]) -> set[str]:
    return {finding.rule for finding in findings}


def test_systemfonts_admits_the_font_lookup_the_glyph_outlines_and_the_width_of_a_text_alone() -> None:
    """A new systemfonts name is a security decision, never a stray: the package also downloads and registers fonts."""
    assert NAMESPACE_FUNCTIONS["systemfonts"] == {"match_fonts", "glyph_info", "glyph_outline", "string_width"}
    assert "systemfonts" not in LIBRARY_ALLOWLIST


def test_no_position_of_a_measured_text_reaches_the_font_file() -> None:
    """A call has one text and a pipe adds one more. With every admitted argument given by name, both still end before
    `path`, which follows these arguments in systemfonts 1.3."""
    before_path = ["strings", "family", "italic", "weight", "width", "size", "res", "include_bearing"]
    assert [name for name in before_path if name not in WIDTH_ARGUMENTS] == ["strings", "include_bearing"]


def test_the_normalised_catalogue_file_in_miniature_passes() -> None:
    assert validate_security(R_CATALOGUE_NORMALISED) == []


def test_a_minimal_program_passes() -> None:
    assert validate_security(program("p <- ggplot(df, aes(x, y)) + geom_point()")) == []


@pytest.mark.parametrize(
    ("body", "rule"),
    [
        # the named bypasses of the design pass (2026-10-29)
        ('x <- get("system")("id")', "banned-name"),
        ('x <- "system"("id")', "banned-call"),
        ('x <- base::system("id")', "banned-import"),
        ('x <- lapply(1, paste0("sys", "tem"))', "banned-call"),
        ('THEME <<- "dark"', "banned-statement"),
        ('sprintf <- function(...) "x.png"', "savefig-target"),
        ('p <- p + facet_wrap("~system()")', "banned-name"),
        ('d <- dplyr::mutate(d, dplyr::across(x, mean, .names = "{system()}"))', "banned-keyword"),
        ("d <- tibble::tibble(!!call2(sym) := 1)", "banned-call"),
        # more routes to a function from a string or a value
        ('x <- match.fun("system")', "banned-name"),
        ('x <- .env[["system"]]', "banned-name"),
        ('x <- `system`("id")', "banned-name"),
        ('x <- (paste0("sys", "tem"))("id")', "banned-call"),
        ('x <- do.call("merge", parts)', "banned-call"),
        ('x <- do.call(paste0("rb", "ind"), parts)', "banned-call"),
        ("f <- function(g) lapply(1, g)", "banned-call"),
        ('h <- paste0("sys", "tem")\nx <- sapply(1, h)', "banned-call"),
        ('x <- Reduce(paste0("su", "m"), 1:3)', "banned-call"),
        ('p <- p + stat_summary(fun = paste0("me", "an"))', "banned-call"),
        ('x <- eval(parse(text = "1"))', "banned-name"),
        ("x <- evalq(1)", "banned-name"),
        ("x <- grDevices:::png", "banned-import"),
        ('x <- utils::read.csv("x.csv")', "banned-import"),
        ('x <- tools::file_ext("x")', "banned-import"),
        ("x <- gridExtra::grid.arrange(p)", "banned-import"),
        ('x <- stats::as.formula("y ~ x")', "banned-name"),
        # facets and formulas that are strings
        ('GROUP <- "system()"\np <- p + facet_wrap(GROUP)', "banned-name"),
        ('p <- p + facet_grid(rows = "system()")', "banned-name"),
        ('p <- p + facet_wrap(paste0("~", "x"))', "banned-call"),
        ('m <- lm("y ~ system(1)", data = d)', "banned-name"),
        ('p <- p + geom_smooth(formula = paste0("y", "~x"))', "banned-call"),
        # tidy evaluation
        ("d <- dplyr::mutate(d, !!computed := 1)", "banned-call"),
        ('d <- dplyr::mutate(d, "{system()}" := 1)', "banned-call"),
        ('d <- tidyr::pivot_wider(d, names_glue = "{.value}_{system()}")', "banned-keyword"),
        ('d <- dplyr::across(x, mean, .names = paste0("{.col}"))', "banned-keyword"),
        # files, devices, processes
        ('cat("x", file = "out.txt")', "banned-keyword"),
        ('png("x.png")', "banned-name"),
        ('ragg::agg_png("x.png")', "savefig-target"),
        ('x <- system2("id")', "banned-name"),
        ('x <- readLines("/etc/passwd")', "banned-name"),
        ('write.csv(d, "x.csv")', "banned-name"),
        ('writeLines("x", "y")', "banned-name"),
        ('x <- file.exists("x")', "banned-name"),
        ('x <- Sys.getenv("HOME")', "banned-name"),
        ('x <- Sys.which("sh")', "banned-name"),
        ("x <- sys.function()", "banned-name"),
        ('source("x.R")', "banned-name"),
        ("options(warn = 2)", "banned-name"),
        ('x <- "https://example.com"', "url-literal"),
        ('x <- "//cdn.example.com/x.png"', "url-literal"),
        ('x <- "//localhost/x"', "url-literal"),
        ('x <- "//127.0.0.1:8080/x"', "url-literal"),
        ('x <- "' + "a" * 201 + '"', "string-length"),
        # packages
        ("library(readr)", "banned-import"),
        ('library("httr")', "banned-import"),
        ("library(ggplot2, character.only = TRUE)", "banned-import"),
        # systemfonts: the font lookup and glyph outlines only, never a download, a registration or the package attached
        ('x <- systemfonts::get_from_google_fonts("Roboto")', "banned-import"),
        ('x <- systemfonts::require_font("Roboto")', "banned-import"),
        ('systemfonts::register_font("x", "x.ttf")', "banned-import"),
        ('x <- systemfonts::font_info(path = "x.ttf")', "banned-import"),
        ('x <- systemfonts::add_fonts("x.ttf")', "banned-import"),
        ("f <- systemfonts::register_font", "banned-import"),
        ("x <- lapply(1, systemfonts::add_fonts)", "banned-import"),
        ("library(systemfonts)", "banned-import"),
        ("require(systemfonts)", "banned-import"),
        ('x <- systemfonts:::match_fonts("Sans")', "banned-import"),
        ('x <- do.call(systemfonts::match_fonts, list("Sans"))', "banned-call"),
        ("x <- environment(systemfonts::match_fonts)$add_fonts", "banned-name"),
        ("f <- systemfonts::match_fonts", "banned-call"),
        ('x <- lapply("x.ttf", systemfonts::glyph_outline, glyph = 1L)', "banned-call"),
        # the glyph readers open the file `path` names: only the font match_fonts() found
        ('i <- systemfonts::glyph_info("A", path = "x.ttf", index = 0)', "banned-call"),
        ('i <- systemfonts::glyph_info("A", path = "data.csv", index = 0)', "banned-call"),
        ("o <- systemfonts::glyph_outline(1L, size = 100)", "banned-call"),
        (FONT + "o <- systemfonts::glyph_outline(path = font$path, index = font$index)", "banned-call"),
        (FONT + "o <- systemfonts::glyph_outline(, path = font$path, index = font$index)", "banned-call"),
        (FONT + 'o <- systemfonts::glyph_outline(1L, "x.ttf", 0)', "banned-call"),
        (FONT + 'o <- systemfonts::glyph_outline(1L, pa = "x.ttf", index = font$index)', "banned-call"),
        (
            FONT + 'font$path <- "x.ttf"\no <- systemfonts::glyph_outline(1L, path = font$path, index = font$index)',
            "banned-call",
        ),
        (
            'font <- list(path = "x.ttf", index = 0)\no <- systemfonts::glyph_outline(1L, path = font$path, index = font$index)',
            "banned-call",
        ),
        # the width of a text, in no font file the call names
        ('w <- systemfonts::string_width("A", path = "x.ttf")', "banned-call"),
        ('w <- systemfonts::string_width("A", pa = "x.ttf")', "banned-call"),
        ('w <- systemfonts::string_width("A", index = 1)', "banned-call"),
        ('w <- systemfonts::string_width("A", "Sans")', "banned-call"),
        ('w <- systemfonts::string_width("A", strings = "B")', "banned-call"),
        ("f <- function(...) systemfonts::string_width(...)", "banned-call"),
        ('COLS <- c("a", "b")\nd <- dplyr::mutate(d, w = systemfonts::string_width(!!!COLS))', "banned-call"),
        ('COLS <- c("a", "b")\nd <- dplyr::mutate(d, w = systemfonts::string_width((!!!COLS)))', "banned-call"),
        ('w <- systemfonts:::string_width("A")', "banned-import"),
        ("f <- systemfonts::string_width", "banned-call"),
        ('w <- lapply("A", systemfonts::string_width, path = "x.ttf")', "banned-call"),
        ("require(curl)", "banned-import"),
        # the save and its names
        ('ggsave("other.png", p)', "savefig-target"),
        ("f <- ggsave", "savefig-target"),
        ('ggplot2::ggsave("x.png", p)', "savefig-target"),
        ('THEME <- "dark"', "savefig-target"),
        ("f <- function(THEME) THEME", "savefig-target"),
        ("for (THEME in 1:2) 1", "savefig-target"),
        ('Sys.getenv <- function(...) "x"', "savefig-target"),
        ("x <- 1 ->> y", "banned-statement"),
    ],
)
def test_refused(body: str, rule: str) -> None:
    findings = validate_security(program(body))

    assert rule in rules(findings), findings


@pytest.mark.parametrize(
    "body",
    [
        "x <- do.call(rbind, parts)",
        "x <- lapply(parts, function(part) part + 1)",
        "x <- sapply(parts, \\(part) part * 2)",
        "x <- sapply(parts, mean)",
        "x <- vapply(parts, nchar, integer(1))",
        'x <- outer(a, b, "-")',
        'x <- Reduce("+", parts)',
        "x <- Filter(Negate(is.null), parts)",
        "d <- dplyr::mutate(d, dplyr::across(c(a, b), list(min = min, max = max)))",
        "d <- dplyr::mutate(d, dplyr::across(c(a, b), ~ .x * 2))",
        'p <- p + geom_smooth(method = "lm", formula = y ~ x)',
        "p <- p + stat_summary(fun = mean)",
        "p <- p + facet_wrap(~ group)",
        "p <- p + facet_grid(rows = vars(a), cols = vars(b))",
        'p <- p + facet_wrap("group")',
        "p <- p + facet_wrap(labeller = label_wrap_gen(width = 11), ~ g)",
        "y <- lowess(x, f = 0.3)",
        'SPEND <- "Spend"\nd <- tibble::tibble(!!SPEND := 1:3)',
        'COLS <- c("a", "b")\nd <- dplyr::select(d, !!!COLS)',
        'd <- dplyr::mutate(d, dplyr::across(x, mean, .names = "{.col}_{.fn}"))',
        "x <- pdf(NULL)",
        "x <- grDevices::pdf(NULL)",
        "x <- scales::label_comma()(1234)",
        'x <- grDevices::colorRampPalette(c("#000000", "#FFFFFF"))(10)',
        "x <- utils::head(d, 3)",
        'x <- tools::toTitleCase("a title")',
        "g <- gridExtra::arrangeGrob(p, q)",
        'font <- systemfonts::match_fonts("Liberation Sans", weight = "bold")',
        FONT + 'i <- systemfonts::glyph_info("A", path = font$path, index = font$index, size = 100)$index',
        FONT + "o <- systemfonts::glyph_outline(1L, path = font$path, index = font$index, size = 100)",
        FONT + "f <- function(l) systemfonts::glyph_outline(l, path = font$path, index = font$index)",
        'w <- systemfonts::string_width(c(parts, " "), size = 8, res = 72)',
        'd <- dplyr::mutate(d, w = systemfonts::string_width(label, weight = dplyr::if_else(top, "bold", "normal")))',
        'w <- labels |> systemfonts::string_width(family = "Sans", italic = TRUE, size = 8)',
        'COL <- "a"\nd <- dplyr::mutate(d, w = systemfonts::string_width(!!COL, size = 8))',
        "x <- Sys.time()",
        'x <- format(Sys.Date(), "%Y")',
        "x <- !TRUE",
        'x <- c(writer = "a", evaluation = 1)',
        "x <- d$source",
        "f <- function(n) n + 1\nx <- sapply(1:3, f)",
        'label <- "Week 1 cliff: ~5 pp drop"',
    ],
)
def test_allowed(body: str) -> None:
    assert validate_security(program(body)) == []


@pytest.mark.parametrize(
    "body",
    [
        # a user's column named like a denied function is data (owner decision of 2026-10-29)
        'SOURCE <- "source"  # role: source\nd <- dplyr::filter(d, .data[[SOURCE]] == "A")',
        'cols <- c("file", "load", "options", "body")',
        'd <- tibble::tribble(~source, ~target, ~value, "A", "B", 3)',
        "d <- dplyr::mutate(d, origin = source, n = dplyr::n())",
        "d <- dplyr::group_by(d, source)",
        "d <- dplyr::arrange(d, match(source, order))",
        "p <- ggplot(d, aes(x = file, y = load, fill = body))",
        "p <- p + facet_wrap(vars(source))",
        'p <- p + facet_wrap("source")',
        "d <- tidyr::pivot_longer(d, -source)",
        "m <- lm(value ~ source, data = d)",
        'm <- lm("value ~ load", data = d)',
        "x <- d$source",
        'x <- list(source = 1, options = "a")',
        'by <- c("source" = "node")',
        "s <- subset(d, source == 'A')",
    ],
)
def test_denied_words_as_data_pass(body: str) -> None:
    assert validate_security(program(body)) == []


@pytest.mark.parametrize(
    ("body", "message"),
    [
        # a denied name as a callee or a function-valued argument, also inside a data mask
        ("d <- dplyr::mutate(d, x = source(1))", "'source' is not allowed"),
        ("d <- dplyr::mutate(d, x = sapply(y, source))", "'source' is not allowed"),
        ("p <- ggplot(d, aes(x = system('id')))", "'system' is not allowed"),
        ('d <- dplyr::summarise(d, x = lapply(y, "system"))', "names the denied function 'system'"),
        # a denied name as a value outside a data mask
        ("x <- source", "'source' is not allowed"),
        ("x <- list(load)", "'load' is not allowed"),
        ("x <- c(get)", "'get' is not allowed"),
        ("f <- function() return(file)", "'file' is not allowed"),
        ("x <- identity(parse)", "'parse' is not allowed"),
        ("source <- 1", "'source' is not allowed"),
        # strings that become functions
        ('x <- outer(1, 2, "system")', "names the denied function 'system'"),
        ('x <- Map("source", 1)', "names the denied function 'source'"),
        ('p <- p + stat_summary(fun = "load")', "names the denied function 'load'"),
        ('x <- purrr_like <- lapply(1, list("get"))', "names the denied function 'get'"),
        ('p <- p + facet_wrap("~system()")', "in a code string: 'system' is not allowed"),
    ],
)
def test_denied_words_as_functions_are_refused(body: str, message: str) -> None:
    findings = validate_security(program(body))

    assert any(message in finding.message for finding in findings), findings


@pytest.mark.parametrize(
    ("body", "allowed"),
    [
        ("m <- lm(y ~ x, data = d)", True),
        ('m <- lm("y ~ x", data = d)', True),
        ("fml <- y ~ x\nm <- glm(fml, data = d)", True),
        ('fml <- "y ~ x"\nm <- nls(fml, data = d)', True),
        ("p <- p + geom_smooth(method = 'lm', formula = y ~ poly(x, 2))", True),
        ("a <- aggregate(d$v, by = list(d$g), FUN = sum)", True),
        ("a <- aggregate(v ~ g, data = d, FUN = mean)", True),
        ("p <- prcomp(X, scale. = TRUE)", True),
        ("t <- t.test(d$a, d$b)", True),
        ('m <- lm(paste0("y ~ ", x), data = d)', False),
        ('m <- lm(sprintf("%s ~ x", y), data = d)', False),
        ('fml <- paste("y", "~ x")\nm <- glm(fml, data = d)', False),
        ("m <- lm(f, data = d)", False),
        ("fml <- y ~ x\nfml <- y ~ z\nm <- lm(fml, data = d)", False),
        ('a <- aggregate(paste("v ~", g), data = d, FUN = sum)', False),
        ('fml <- format("v ~ g")\nt <- t.test(fml, data = d)', False),
        ('p <- p + geom_smooth(formula = paste0("y", "~x"))', False),
        ("p <- p + geom_smooth(formula = make_formula())", False),
    ],
)
def test_formula_positions(body: str, allowed: bool) -> None:
    findings = validate_security(program(body))

    assert (findings == []) is allowed, findings
    assert allowed or {finding.rule for finding in findings} == {"banned-call"}


THEME_LINE = 'THEME <- Sys.getenv("ANYPLOT_THEME", "light")'
TOKEN_LINE = 'INK <- if (THEME == "light") "#1A1A17" else "#F0EFE8"'


@pytest.mark.parametrize(
    ("code", "rule", "message"),
    [
        # review of 2026-10-29: a binding on the protected line passed the line comparison
        (f'{THEME_LINE}; THEME <- "dark"\n{SAVE}', "savefig-target", "THEME is bound only by"),
        (f'{THEME_LINE}\n{TOKEN_LINE}; INK <- "#FF00FF"\n{SAVE}', "banned-statement", "INK is bound only by its own"),
        (f"{THEME_LINE}\ndf <- load_user_data(); df <- iris\n{SAVE}", "banned-statement", "the placeholder shares"),
        (f"{THEME_LINE}\n{SAVE.rstrip()}; x <- 1\n", "savefig-target", "the final ggsave shares"),
        (f"{THEME_LINE}; x <- 1\n{SAVE}", "savefig-target", "the THEME statement shares"),
        (f'{THEME_LINE}\nIMPRINT_PALETTE <- c("#009E73", "#C475FD"); y <- 2\n{SAVE}', "banned-statement", "palette"),
    ],
)
def test_protected_statements_are_bound_once_and_alone_on_their_lines(code: str, rule: str, message: str) -> None:
    findings = validate_security(code)

    assert any(finding.rule == rule and message in finding.message for finding in findings), findings


def test_a_trailing_comment_and_a_placeholder_in_a_function_body_are_fine() -> None:
    code = f"{THEME_LINE}  # the theme\nf <- function() {{\n  df <- load_user_data()\n  df\n}}\n{SAVE}"

    assert validate_security(code) == []


@pytest.mark.parametrize(
    ("body", "message"),
    [
        # the two routes of the security review of 2026-10-29
        ('x <- with(d, (function(f) f("id"))(system))', "called where it is written"),
        ('d <- dplyr::mutate(d, g = list(system), out = g[[1]]("id"))', "taken out of a value"),
        # the shapes behind them
        ('x <- (\\(f) f("id"))(1)', "called where it is written"),
        ('y <- x$f("id")', "taken out of a value"),
        ('y <- x[1]("id")', "taken out of a value"),
        ('h <- function(g) g("x")', "'g' is a parameter"),
        ("h <- \\(g) g(1)", "'g' is a parameter"),
        ('d <- dplyr::mutate(d, x = identity(system)("id"))', "called at once"),
        ('d <- dplyr::summarise(d, x = dplyr::first(fns)("id"))', "called at once"),
        ('d <- dplyr::mutate(d, r = lapply(list(system), do.call, list("id")))', "do.call is only ever called"),
        ('d <- dplyr::mutate(d, r = .mapply(system, list("id"), NULL))', "'system' is not allowed"),
        ('x <- with(d, system("id"))', "'system' is not allowed"),
        ("x <- with(d, list(source))", "'source' is not allowed"),
    ],
)
def test_calls_that_would_run_a_held_function_are_refused(body: str, message: str) -> None:
    findings = validate_security(program(body))

    assert any(finding.rule in ("banned-call", "banned-name") and message in finding.message for finding in findings)


@pytest.mark.parametrize(
    "body",
    [
        'x <- colorRampPalette(c("#000000", "#FFFFFF"))(5)',
        "y <- scales::label_percent()(0.5)",
        "z <- scales::hue_pal()(3)",
        "w <- ecdf(v)(2)",
        "p <- p + labs(y = expression(-log[10](italic(p))))",
        "p <- p + scale_y_continuous(transform = scales::transform_log())",
        "p <- p + scale_x_continuous(transform = log10_trans())",
        "p <- p + scale_y_continuous(transform = scales::trans_new('sq', function(x) x^2, function(x) sqrt(x)))",
        'a <- do.call("rbind", parts)',
        'b <- do.call("cbind", parts)',
        "c2 <- do.call(paste0, parts)",
        "c3 <- do.call(paste, parts)",
        "f <- function(x) round(x, 2)\ny <- f(1.234)",
    ],
)
def test_builders_and_named_calls_stay_allowed(body: str) -> None:
    assert validate_security(program(body)) == []


@pytest.mark.parametrize(
    "body", ['x <- textConnection("a")', "x <- rawConnection(raw(0))", 'x <- do.call("system", l)']
)
def test_connections_and_other_do_call_targets_are_refused(body: str) -> None:
    assert validate_security(program(body)) != []


@pytest.mark.parametrize("name", ["::", "get", "system", "url", "ordinary name", "x", "%+%"])
@pytest.mark.parametrize(
    "form",
    [
        "{} <- function(a, b) 1",
        "{} = function(a, b) 1",
        "{} <<- function(a, b) 1",
        "function(a, b) 1 -> {}",
        "function(a, b) 1 ->> {}",
        "({}) <- 1",
        "names({}) <- 'a'",
        "f <- function() {{ {} <- 1; 2 }}",
        "d <- with(df, {{ {} <- 1; 2 }})",
        "d <- mutate(df, a = {{ {} <- 1; 2 }})",
    ],
)
def test_a_text_that_an_assignment_binds_is_judged_as_the_name(form: str, name: str) -> None:
    as_text, as_name = (validate_security(program(form.format(f"{mark}{name}{mark}"))) for mark in ('"', "`"))

    assert as_text == as_name
    assert as_name or name not in ("::", "get", "system", "url") or "mutate" in form


@pytest.mark.parametrize(
    "body",
    [
        "p <- p + facet_wrap(~x, nrow = {{ {} <- 1; 2 }})",
        "d <- mutate(df, a = {{ {} <- 1; 2 }})",
        "d <- mutate(df, a = list({}))",
    ],
)
def test_the_package_operators_are_no_columns_in_a_data_mask(body: str) -> None:
    for name in ("`::`", "`:::`"):
        assert rules(validate_security(program(body.format(name)))) == {"banned-name"}, name
    assert validate_security(program(body.format("source"))) == []


@pytest.mark.parametrize(
    "body",
    [
        'x <- c("url" = 1, "::" = 2)',
        'x["url"] <- 1',
        'names(x) <- "system"',
        'lab <- "::"',
        '"my name" <- 3',
        'd <- mutate(df, "url" := 1)',
        '"%||%" <- function(a, b) a',
    ],
)
def test_a_text_that_is_data_or_an_ordinary_name_stays_allowed(body: str) -> None:
    assert validate_security(program(body)) == []


BINDINGS = (
    "{} <- function(a, b) 1",
    "{} = function(a, b) 1",
    "function(a, b) 1 -> {}",
    "{} <- min",
    "({}) <- 1",
    "names({}) <- 'a'",
    "f <- function() {{ {} <- 1; 2 }}",
    "d <- with(df, {{ {} <- 1; 2 }})",
    "d <- mutate(df, a = {{ {} <- 1; 2 }})",
    "p <- p + facet_wrap(~x, nrow = {{ {} <- 1; 2 }})",
)
"""The assignments that bind a name, which each may write as a name or as a text."""
NAME_BINDINGS = ("f <- function({}) 1", "f <- \\({} = min) 1", "for ({} in list(1)) 2")
"""The other forms that bind a name, which R takes only as a name."""


@pytest.mark.parametrize("form", [*BINDINGS, *NAME_BINDINGS])
def test_an_operator_of_rs_own_syntax_keeps_its_meaning(form: str) -> None:
    own = ("$", "@", "[", "[[", "$<-", "@<-", "[<-", "[[<-", "(", "{", "<-", "=", "+", "-", "==", "&&", "!", ":", "~")
    for name in (*own, "if", "for", "function", "$.data.frame", "[<-.myclass", "+.myclass"):
        built = "".join(f"\\x{ord(letter):02x}" for letter in name)
        marks = ["`{}`", '"{}"', "'{}'"] if form in BINDINGS else ["`{}`"]
        for written in [mark.format(text) for mark in marks for text in (name, built)]:
            assert "banned-name" in rules(validate_security(program(form.format(written)))), written


@pytest.mark.parametrize("form", [*BINDINGS, *NAME_BINDINGS])
def test_a_files_own_operator_and_an_ordinary_name_are_free(form: str) -> None:
    for name in ("%op%", "%+%", "%||%", "second<-", "for.plot", "if_else_own", "return", "my name", "print.myclass"):
        assert validate_security(program(form.format(f"`{name}`"))) == [], name


@pytest.mark.parametrize(
    "body",
    [
        'x <- sapply(list(list(a = 1)), `[[`, "a")',
        'x <- sapply(list(list(a = 1)), "[[", "a")',
        "x <- Reduce(`+`, 1:3)",
        'x <- c("+" = "red", "-" = "blue", "$" = "green")',
        "d <- mutate(df, `+` = 1)",
        'd <- mutate(df, "$" := 1)',
        'names(x) <- c("+", "$")',
        "x$a <- 1\nx[1] <- 2\nx[['a']] <- 3",
    ],
)
def test_an_operator_of_rs_own_syntax_is_read_as_a_value_and_as_data(body: str) -> None:
    assert validate_security(program(body)) == []


def test_no_method_is_registered_by_a_text() -> None:
    for name in ("registerS3method", ".S3method"):
        body = f'{name}("print", "myclass", function(x, ...) x)'
        assert rules(validate_security(program(body))) == {"banned-name"}, name


def test_dataset_packages_are_adaptation_findings_not_security() -> None:
    """gapminder and palmerpenguins are in the toolchain image: their sample data is for the adapter to replace
    (owner decision of 2026-10-29), so SECURITY passes them and ADAPTATION names them (`dataset-package`)."""
    code = program("library(palmerpenguins)\nd <- penguins\ng <- gapminder::gapminder")

    assert validate_security(code) == []
    findings = validate_adaptation(code, original_palette=[])
    assert {finding.rule for finding in findings} >= {"dataset-package", "literal-data"}
    assert [finding.line for finding in findings if finding.rule == "dataset-package"] == [3, 5]


def test_the_protected_save_is_pinned() -> None:
    bad = SAVE.replace("dpi = 400)", "dpi = 400, limitsize = FALSE)")
    findings = validate_security(f'THEME <- Sys.getenv("ANYPLOT_THEME", "light")\n{bad}')

    assert [finding.rule for finding in findings] == ["savefig-target"]
    assert "limitsize" in findings[0].message


@pytest.mark.parametrize(
    ("save", "message"),
    [
        (SAVE.replace("ragg::agg_png", "grDevices::png"), "device = ragg::agg_png"),
        (SAVE.replace('sprintf("plot-%s.png", THEME)', '"plot.png"'), "filename ="),
        (SAVE.replace("filename = ", ""), "by name"),
        ("", "no final top-level ggsave"),
    ],
)
def test_the_protected_save_findings(save: str, message: str) -> None:
    findings = validate_security(f'THEME <- Sys.getenv("ANYPLOT_THEME", "light")\n{save}')

    assert any(finding.rule == "savefig-target" and message in finding.message for finding in findings), findings


def test_without_the_theme_statement() -> None:
    findings = validate_security(SAVE)

    assert any("no THEME" in finding.message for finding in findings)


def test_a_theme_token_is_bound_only_by_its_line() -> None:
    code = program('INK <- if (THEME == "light") "#000000" else "#FFFFFF"\nINK <- "#FF00FF"')

    assert rules(validate_security(code)) == {"banned-statement"}


def test_findings_name_lines_and_never_echo_strings() -> None:
    code = program('x <- 1\ny <- lapply(1, paste0("secret", "value"))')
    findings = validate_security(code)

    assert [finding.line for finding in findings] == [4]
    assert "secret" not in findings[0].message


@pytest.mark.parametrize(("code", "rule"), [("x <- (\n", "syntax"), ('x <- "\\q"\n', "syntax"), ("x" * 50_000, "size")])
def test_unreadable_code_is_a_finding(code: str, rule: str) -> None:
    assert [finding.rule for finding in validate_security(code)] == [rule]


def test_a_carriage_return_ends_a_line_only_before_a_line_feed() -> None:
    """tree-sitter ends a comment at a carriage return and R does not, so the walk would read another program."""
    assert validate_security(program("x <- 1 # a note\r\ny <- 2\r\n")) == []
    [finding] = validate_security(program("x <- 1 # a note\ry <- 2"))
    assert (finding.rule, finding.line) == ("syntax", 3)
    assert "carriage return" in finding.message
    [finding] = validate_security(program('x <- "a ~ b # a note\\rc"'))
    assert finding.rule == "syntax" and "carriage return" in finding.message


@pytest.mark.parametrize(
    ("name", "is_denied"),
    [
        ("system", True),
        ("eval", True),
        ("eval_tidy", True),
        ("evaluation", False),
        ("write.csv", True),
        ("writeLines", True),
        ("writer", False),
        ("read.table", True),
        ("readings", False),
        ("Sys.time", False),
        ("Sys.setenv", True),
        ("socketConnection", True),
        ("file.path", True),
        ("filename", False),
        ("dir", False),
    ],
)
def test_denied_names_and_families(name: str, is_denied: bool) -> None:
    assert denied(name) is is_denied


def test_the_library_allowlist_is_the_owners() -> None:
    assert LIBRARY_ALLOWLIST == {
        "ggplot2",
        "ragg",
        "dplyr",
        "tidyr",
        "tibble",
        "scales",
        "patchwork",
        "viridis",
        "grid",
        "gridExtra",
        "stats",
        "grDevices",
        "graphics",
        "MASS",
        "cluster",
        "survival",
        "class",
        "splines",
    }


# --- ADAPTATION ---------------------------------------------------------------------------

ADAPTED = (
    source("""
    library(ggplot2)
    THEME <- Sys.getenv("ANYPLOT_THEME", "light")
    IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3")
    SPEND <- "Spend"  # role: x
    df <- load_user_data()
    p <- ggplot(df, aes(x = .data[[SPEND]])) + geom_histogram(fill = IMPRINT_PALETTE[1])
""")
    + SAVE
)
PALETTE = ["#009E73", "#C475FD", "#4467A3"]


def test_an_adapted_working_form_passes_both_profiles() -> None:
    assert validate_security(ADAPTED) == []
    assert validate_adaptation(ADAPTED, original_palette=PALETTE) == []


@pytest.mark.parametrize(
    ("change", "rule"),
    [
        (("df <- load_user_data()\n", ""), "placeholder-count"),
        (("df <- load_user_data()\n", "df <- load_user_data()\ndf <- load_user_data()\n"), "placeholder-count"),
        (("p <- ggplot", "f <- load_user_data\np <- ggplot"), "placeholder-use"),
        (("p <- ggplot", "noise <- rnorm(10)\np <- ggplot"), "rng"),
        (("p <- ggplot", "draws <- MASS::mvrnorm(10, 0, 1)\np <- ggplot"), "rng"),
        (("p <- ggplot", "v <- c(" + ", ".join(str(n) for n in range(21)) + ")\np <- ggplot"), "literal-data"),
        (("p <- ggplot", "v <- c(1, c(" + ", ".join(str(n) for n in range(20)) + "))\np <- ggplot"), "literal-data"),
        (("p <- ggplot", "data(iris)\np <- ggplot"), "literal-data"),
        (("p <- ggplot", "d2 <- mtcars\np <- ggplot"), "literal-data"),
        (('c("#009E73", "#C475FD", "#4467A3")', 'c("#C475FD", "#009E73", "#4467A3")'), "palette-prefix"),
        (('"#4467A3")', '"#4467A3", "#FF00FF")'), "palette-prefix"),
        (("p <- ggplot", 'IMPRINT_PALETTE[4] <- "#FF00FF"\np <- ggplot'), "palette-prefix"),
        (("p <- ggplot", 'IMPRINT_PALETTE <- c("#009E73")\np <- ggplot'), "palette-prefix"),
    ],
)
def test_adaptation_findings(change: tuple[str, str], rule: str) -> None:
    code = ADAPTED.replace(*change)

    assert rule in rules(validate_adaptation(code, original_palette=PALETTE))


@pytest.mark.parametrize(
    "line",
    [
        "set.seed(1)",
        "jitter_x <- jitter(df[[SPEND]])",
        "pick <- sample(seq_len(nrow(df)), 10)",
        "u <- runif(nrow(df))",
        'IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233")',
        "v <- c(1, 2, 3)",
        "trees <- 3\nn <- trees + 1",
    ],
)
def test_adaptation_allows(line: str) -> None:
    code = ADAPTED.replace("p <- ggplot", f"{line}\np <- ggplot")
    if line.startswith("IMPRINT_PALETTE"):
        code = ADAPTED.replace('IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3")', line)

    assert validate_adaptation(code, original_palette=PALETTE) == []


KNOWN_FINDINGS: dict[str, frozenset[str]] = {
    "flowmap-origin-destination": frozenset({"banned-import"}),
    "heatmap-geographic": frozenset({"banned-name"}),
    "map-connection-lines": frozenset({"banned-name", "url-literal"}),
    "map-projections": frozenset({"banned-import"}),
    "maze-circular": frozenset({"banned-statement"}),
    "qrcode-basic": frozenset({"banned-import", "url-literal"}),
    "violin-swarm": frozenset({"banned-call"}),
}
"""The ggplot2 files the SECURITY profile flags, each for a real reason (6 files on 2026-10-29, after the owner's
narrowing of the denied-name rule): four map specs install or load geodata packages (`maps`, `requireNamespace`,
`install.packages`, a download URL), qrcode-basic loads the qrcode package and encodes a URL, and maze-circular
assigns with `<<-`. violin-swarm (#14253, 2026-11-24) calls the function it is handed (`swarm_offsets` calls its
parameter `half_width_at`), the higher-order call the profile refuses whatever the function does. A regeneration may take a file off the list (flowmap-origin-destination's of 2026-11-09, #12862,
dropped `maps`); a file on it for another rule, or one not on it, is a false refusal until shown otherwise. The 7
flow files that name a column `source` and the 2 dataset-package files pass SECURITY."""
COMMENT = re.compile(r"(?:^|(?<=\s))#.*$", re.MULTILINE)
"""A comment, and anything a `#` after a blank starts: dropping too much only weakens the plain reading below."""
THEME_STATEMENT_LINE = re.compile(r'^THEME\s*<-\s*Sys\.getenv\("ANYPLOT_THEME", "light"\)\s*$', re.MULTILINE)
"""The theme statement, whose `Sys.getenv` the profile admits there and nowhere else."""
STRING = re.compile(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'')
"""A one-line string literal: blanked before the readings of code, so a title such as "Data source (2024)" or a
label holding `<<-` is not read as a call or an assignment."""
LIBRARY_CALL = re.compile(r"^\s*(?:library|require)\(\s*[\"']?([A-Za-z][A-Za-z0-9.]*)[\"']?\s*\)", re.MULTILINE)
SUPER_ASSIGNMENT = re.compile(r"<<-|->>")
URL_TEXT = re.compile(
    r"(?i)(?:https?|ftp|wss?)://|\b(?:file|data|blob|javascript):\S|(?:^|[\s\"'(=,])/{2,}[a-z0-9_\[%]"
)
"""The profile's URL predicate (`_URL_IN_TEXT`, the Python profile's rule) restated, applied to each string literal:
the test checks that every literal reaches it, the refused snippets above check the predicate itself."""
CALL_NAME = re.compile(r"(?<![\w.:$@])([A-Za-z][A-Za-z0-9._]*)\s*\(")


def test_catalogue_corpus() -> None:
    """SECURITY over every normalised ggplot2 file: no file is flagged that `KNOWN_FINDINGS` does not name, or for a
    rule it does not name; and a plain reading of the text decides the rest, so the profile still finds what is
    there: each `library()` or `require()` of a package outside the allowlist is a `banned-import` finding, each
    `<<-` or `->>` a `banned-statement`, each URL string a `url-literal`, each call of a denied name a
    `banned-name`. Regenerations rewrite flagged files, so the test holds these rules, not the list of a day; the
    refused snippets above keep each rule's reach when no catalogue file needs it any more."""
    available = LIBRARY_ALLOWLIST | DATASET_PACKAGES
    for path in R_CATALOGUE_FILES:
        name = path.parts[-4]
        normalised = normalise(path.read_text(encoding="utf-8"))
        findings = Counter(finding.rule for finding in validate_security(normalised))
        assert set(findings) <= KNOWN_FINDINGS.get(name, frozenset()), (name, findings)
        text = COMMENT.sub("", THEME_STATEMENT_LINE.sub("", normalised))
        bare = COMMENT.sub("", STRING.sub('""', THEME_STATEMENT_LINE.sub("", normalised)))
        imports = [package for package in LIBRARY_CALL.findall(text) if package not in available]
        assert findings["banned-import"] >= len(imports), name
        urls = [literal for literal in STRING.findall(text) if URL_TEXT.search(literal[1:-1])]
        assert findings["url-literal"] >= len(urls), name
        assert findings["banned-statement"] >= len(SUPER_ASSIGNMENT.findall(bare)), name
        assert findings["banned-name"] >= len([call for call in CALL_NAME.findall(bare) if denied(call)]), name
