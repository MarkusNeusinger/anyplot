#' anyplot.ai
#' line-loss-training: Training Loss Curve
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette — canonical order (position 1 always brand green)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
EPOCH      <- "Epoch"       # role: epoch
TRAIN_LOSS <- "Training"    # role: train_loss
VAL_LOSS   <- "Validation"  # role: val_loss
LOSS_TITLE <- "Cross-Entropy Loss"  # role: extra

# Data: replace this block with your own table, for example df <- read.csv("history.csv", check.names = FALSE)
# Simulated training history for an image classifier trained for 80 epochs.
# Training loss decays smoothly; validation loss decays then climbs again
# past epoch ~34, the classic overfitting signature.
set.seed(42)
n_epochs <- 80
epoch <- 1:n_epochs

train_loss <- 2.4 * exp(-epoch * 0.065) + 0.05 + rnorm(n_epochs, 0, 0.02)
train_loss <- pmax(train_loss, 0.02)

overfit_penalty <- 0.0009 * pmax(0, epoch - 34)^1.6
val_loss <- 2.5 * exp(-epoch * 0.058) + 0.09 + overfit_penalty + rnorm(n_epochs, 0, 0.035)
val_loss <- pmax(val_loss, 0.05)

df <- tibble::tibble(
  !!EPOCH      := epoch,
  !!TRAIN_LOSS := train_loss,
  !!VAL_LOSS   := val_loss
)

# Plot: reads only df and the constants above
history <- df |>
  pivot_longer(cols = all_of(c(TRAIN_LOSS, VAL_LOSS)), names_to = "split", values_to = "loss") |>
  mutate(split = factor(split, levels = c(TRAIN_LOSS, VAL_LOSS)))

best_row <- df[which.min(df[[VAL_LOSS]]), ]
best_epoch <- best_row[[EPOCH]]
best_val_loss <- best_row[[VAL_LOSS]]
top_loss <- max(df[[TRAIN_LOSS]], df[[VAL_LOSS]], na.rm = TRUE)

# Generalization-gap ribbon: shade the area between the curves once
# validation loss has diverged past the optimal-stopping epoch.
gap_region <- df |> filter(.data[[EPOCH]] >= best_epoch)

p <- ggplot(history, aes(x = .data[[EPOCH]], y = loss, color = split, linewidth = split)) +
  geom_ribbon(
    data = gap_region,
    aes(x = .data[[EPOCH]], ymin = .data[[TRAIN_LOSS]], ymax = .data[[VAL_LOSS]]),
    inherit.aes = FALSE,
    fill = IMPRINT_PALETTE[2], alpha = 0.10
  ) +
  geom_vline(xintercept = best_epoch, linetype = "dashed", linewidth = 0.6, color = INK_SOFT) +
  geom_line() +
  annotate("point",
    x = best_epoch, y = best_val_loss,
    color = IMPRINT_PALETTE[2], size = 3.2, shape = 21, fill = PAGE_BG, stroke = 1.2
  ) +
  annotate("text",
    x = best_epoch, y = top_loss * 0.98,
    label = sprintf("Optimal stopping · epoch %d", best_epoch),
    color = INK_SOFT, size = 3.2, hjust = -0.05, vjust = 1
  ) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_linewidth_manual(values = c(0.95, 1.3)) +
  scale_x_continuous(expand = expansion(mult = c(0.01, 0.03))) +
  labs(
    title = "line-loss-training · r · ggplot2 · anyplot.ai",
    x = EPOCH,
    y = LOSS_TITLE,
    color = NULL,
    linewidth = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    panel.grid.major.x = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.line         = element_line(color = INK_SOFT),
    plot.title        = element_text(color = INK, size = 12),
    legend.position    = "top",
    legend.justification = "left",
    legend.margin      = margin(t = 0, b = -4, l = 0, r = 0),
    legend.background  = element_blank(),
    legend.key         = element_blank(),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10)
  )

# --- Save --------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
