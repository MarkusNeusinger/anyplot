#' anyplot.ai
#' bar-diverging-likert: Likert Scale Diverging Bar Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

set.seed(42)

# --- Theme tokens ---
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Diverging colors from Imprint palette: red (bad) -> muted (neutral) -> blue (good)
# Semantic exception: negative sentiment = red (#AE3030), positive = blue (#4467A3)
DIV_MID_MARKS  <- if (THEME == "light") "#6B6A63" else "#686762"
likert_palette <- colorRampPalette(c("#AE3030", DIV_MID_MARKS, "#4467A3"))(5)

# Columns: set these to your table's column names
QUESTION          <- "Question"           # role: question
STRONGLY_DISAGREE <- "Strongly Disagree"  # role: strongly_disagree
DISAGREE          <- "Disagree"           # role: disagree
NEUTRAL           <- "Neutral"            # role: neutral
AGREE             <- "Agree"              # role: agree
STRONGLY_AGREE    <- "Strongly Agree"     # role: strongly_agree

# Data: replace this block with your own table, for example df <- read.csv("survey.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!QUESTION          := c("Health insurance", "PTO allowance", "Dental & vision", "Flexible hours",
                           "Remote work options", "Parental leave", "Retirement plan",
                           "Prof. development", "Mental health support", "Annual bonus"),
  !!STRONGLY_DISAGREE := c( 4,  5,  6,  8, 10,  8, 12, 15, 18, 22),
  !!DISAGREE          := c( 8, 10, 11, 12, 15, 18, 20, 20, 22, 28),
  !!NEUTRAL           := c(12, 15, 18, 20, 18, 20, 18, 22, 20, 18),
  !!AGREE             := c(45, 42, 40, 38, 35, 32, 30, 28, 25, 22),
  !!STRONGLY_AGREE    := c(31, 28, 25, 22, 22, 22, 20, 15, 15, 10)
)

# Plot: reads only df and the constants above
LEVELS <- c(STRONGLY_DISAGREE, DISAGREE, NEUTRAL, AGREE, STRONGLY_AGREE)

# Sort by net agreement (agree + strongly agree - disagree - strongly disagree)
net_agreement <- (df[[AGREE]] + df[[STRONGLY_AGREE]]) - (df[[DISAGREE]] + df[[STRONGLY_DISAGREE]])
question_order <- df[[QUESTION]][order(net_agreement)]

# Neutral is split in half: negative half on left, positive half on right.
# Factor level order controls stacking: the outermost level comes first on each side.
LEFT_NEUTRAL  <- paste(NEUTRAL, "(left)")
RIGHT_NEUTRAL <- paste(NEUTRAL, "(right)")
df_long <- df %>%
  mutate(
    !!LEFT_NEUTRAL     := -.data[[NEUTRAL]] / 2,
    !!RIGHT_NEUTRAL    :=  .data[[NEUTRAL]] / 2,
    !!DISAGREE         := -.data[[DISAGREE]],
    !!STRONGLY_DISAGREE := -.data[[STRONGLY_DISAGREE]]
  ) %>%
  select(all_of(c(QUESTION, STRONGLY_DISAGREE, DISAGREE, LEFT_NEUTRAL, STRONGLY_AGREE, AGREE, RIGHT_NEUTRAL))) %>%
  pivot_longer(
    cols      = -all_of(QUESTION),
    names_to  = "response",
    values_to = "pct"
  ) %>%
  mutate(
    question   = factor(.data[[QUESTION]], levels = question_order),
    response   = factor(response, levels = c(STRONGLY_DISAGREE, DISAGREE, LEFT_NEUTRAL,
                                             STRONGLY_AGREE, AGREE, RIGHT_NEUTRAL)),
    abs_pct    = abs(pct),
    label_text = ifelse(abs_pct >= 8 & !response %in% c(LEFT_NEUTRAL, RIGHT_NEUTRAL),
                        paste0(round(abs_pct), "%"), "")
  )

# Neutral share shown once, as its full value, centered on the neutral segment at 0
df_neutral <- df %>%
  transmute(
    question   = factor(.data[[QUESTION]], levels = question_order),
    label_text = ifelse(.data[[NEUTRAL]] >= 8, paste0(round(.data[[NEUTRAL]]), "%"), "")
  )

# Diverging ramp: red (disagree) -> muted midpoint (neutral) -> blue (agree)
fill_colors <- setNames(
  likert_palette[c(3, 2, 1, 3, 4, 5)],
  c(LEFT_NEUTRAL, DISAGREE, STRONGLY_DISAGREE, RIGHT_NEUTRAL, AGREE, STRONGLY_AGREE)
)

# Title: 66 chars (within 67-char baseline → fontsize stays at 12)
plot_title <- "Employee Benefits · bar-diverging-likert · r · ggplot2 · anyplot.ai"

# --- Plot ---
p <- ggplot(df_long, aes(x = pct, y = question, fill = response)) +
  geom_vline(xintercept = 0, color = INK_SOFT, linewidth = 0.6) +
  geom_col(position = "stack", width = 0.72) +
  geom_text(
    aes(label = label_text),
    position = position_stack(vjust = 0.5),
    color    = "#FAF8F1",
    size     = 2.7,
    fontface = "bold"
  ) +
  geom_text(
    data        = df_neutral,
    aes(x = 0, y = question, label = label_text),
    inherit.aes = FALSE,
    color       = "#FAF8F1",
    size        = 2.7,
    fontface    = "bold"
  ) +
  scale_fill_manual(
    values = fill_colors,
    breaks = c(STRONGLY_DISAGREE, DISAGREE, LEFT_NEUTRAL, AGREE, STRONGLY_AGREE),
    labels = LEVELS,
    name   = NULL
  ) +
  scale_x_continuous(
    labels = function(x) paste0(abs(x), "%"),
    expand = expansion(mult = c(0.03, 0.03))
  ) +
  labs(
    title = plot_title,
    x     = "Percentage of Respondents",
    y     = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_line(color = INK_SOFT, linewidth = 0.15),
    panel.grid.major.y = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.border       = element_blank(),
    axis.title.x       = element_text(color = INK, size = 10, margin = margin(t = 6)),
    axis.title.y       = element_blank(),
    axis.text.x        = element_text(color = INK_SOFT, size = 8),
    axis.text.y        = element_text(color = INK, size = 9, hjust = 1),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.line.y        = element_blank(),
    axis.ticks         = element_blank(),
    plot.title         = element_text(
      color  = INK,
      size   = 12,
      hjust  = 0.5,
      margin = margin(b = 12)
    ),
    legend.background  = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_blank(),
    legend.position    = "bottom",
    legend.direction   = "horizontal",
    legend.key.size    = unit(10, "pt"),
    legend.margin      = margin(4, 4, 4, 4),
    plot.margin        = margin(15, 20, 5, 10)
  )

# --- Save ---
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
