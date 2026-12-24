#' anyplot.ai
#' sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Created: 2026-12-24

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: every activation bar takes the brand green (position 1)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Constants
KIND_CALL  <- "call"
KIND_ASYNC <- "async"
KIND_REPLY <- "reply"
KEY_TEXT   <- c(call = "call (sender waits)", async = "asynchronous message", reply = "reply")

# Columns: set these to your table's column names
STEP     <- "Step"           # role: step
SENDER   <- "Sender"         # role: sender
RECEIVER <- "Receiver"       # role: receiver
MESSAGE  <- "Message"        # role: message
KIND     <- "Kind"           # role: kind
REPLY_TO <- "Reply to step"  # role: reply_to

# Data: replace this block with your own table, for example df <- read.csv("sequence.csv", check.names = FALSE)
df <- tibble::tibble(
  !!STEP     := 1:12,
  !!SENDER   := c("Operator panel", "Cell controller", "Cell controller", "Tool changer",
                  "Cell controller", "Machining unit", "Touch probe", "Machining unit",
                  "Cell controller", "Tool changer", "Cell controller", "Cell controller"),
  !!RECEIVER := c("Cell controller", "Cell controller", "Tool changer", "Cell controller",
                  "Machining unit", "Touch probe", "Machining unit", "Cell controller",
                  "Tool changer", "Cell controller", "Data historian", "Operator panel"),
  !!MESSAGE  := c("start job", "load NC program", "load tool T12", "tool clamped",
                  "run finishing pass", "measure bore", "bore in tolerance", "pass complete",
                  "return tool", "tool stored", "log cycle data", "part finished"),
  !!KIND     := c("call", "call", "call", "reply", "call", "call", "reply", "reply",
                  "call", "reply", "async", "reply"),
  !!REPLY_TO := c(NA, NA, NA, 3, NA, NA, 6, 5, NA, 9, NA, 1)
)

# Plot: reads only df and the constants above; the layout is computed in inches
msgs     <- df[order(df[[STEP]]), ]
msgs     <- msgs[!is.na(msgs[[SENDER]]) & !is.na(msgs[[RECEIVER]]), ]  # an arrow needs both ends
n_msg    <- nrow(msgs)
snd      <- as.character(msgs[[SENDER]])
rcv      <- as.character(msgs[[RECEIVER]])
kind     <- coalesce(as.character(msgs[[KIND]]), KIND_CALL)
kind     <- if_else(kind %in% c(KIND_ASYNC, KIND_REPLY), kind, KIND_CALL)
step     <- msgs[[STEP]]
reply_to <- msgs[[REPLY_TO]]
label    <- coalesce(as.character(msgs[[MESSAGE]]), "")
is_self  <- snd == rcv

participants <- unique(as.vector(rbind(snd, rcv)))
n_part       <- length(participants)

MARGIN  <- 0.12
PANEL_W <- 8 - 2 * MARGIN
PANEL_H <- 4.5 - 2 * MARGIN - 0.34
lane    <- PANEL_W / n_part
lane_x  <- setNames((seq_len(n_part) - 0.5) * lane, participants)
BAR_W   <- 0.085
NEST_DX <- BAR_W / 2
BOX_H   <- 0.3
KEY_H   <- 0.3
first_y <- -BOX_H - 0.28
step_dy <- (PANEL_H - BOX_H - 0.28 - 0.18 - KEY_H) / max(n_msg - 1, 1)
y       <- first_y - (seq_len(n_msg) - 1) * step_dy
life_end <- y[n_msg] - 0.16
SELF_DROP <- 0.42 * step_dy
LOOP_W    <- 0.2
EPS       <- 1e-9

# Activation bars: the starter's from step 1 to its last step, one per call or
# async message on its receiver, and a nested one per self call
starter    <- snd[1]
bar_who    <- starter
bar_top    <- y[1]
bar_bot    <- y[max(which(snd == starter | rcv == starter))]
bar_of_msg <- rep(NA_integer_, n_msg)
for (i in seq_len(n_msg)) {
  if (kind[i] == KIND_REPLY) next
  if (is_self[i]) {
    top <- y[i] - SELF_DROP
    bot <- y[i] - 0.82 * step_dy
  } else if (kind[i] == KIND_ASYNC) {
    top <- y[i]
    bot <- y[i] - 0.6 * step_dy
  } else {
    answer <- which(kind == KIND_REPLY & reply_to == step[i] & snd == rcv[i])[1]
    top <- y[i]
    bot <- if (is.na(answer)) y[n_msg] else y[answer]
  }
  bar_who    <- c(bar_who, rcv[i])
  bar_top    <- c(bar_top, top)
  bar_bot    <- c(bar_bot, bot)
  bar_of_msg[i] <- length(bar_who)
}
bar_level <- vapply(seq_along(bar_who), \(k) {
  earlier <- seq_len(k - 1)
  sum(bar_who[earlier] == bar_who[k] & bar_top[earlier] >= bar_top[k] - EPS &
        bar_bot[earlier] <= bar_top[k] + EPS)
}, numeric(1))
bars <- tibble::tibble(
  cx    = lane_x[bar_who] + bar_level * NEST_DX,
  top   = bar_top,
  bot   = bar_bot,
  level = bar_level
) |> arrange(level)

# Centre of the innermost bar of a participant at a height, or its lifeline
inner_x <- \(who, at) {
  live <- which(bar_who == who & bar_top >= at - EPS & bar_bot <= at + EPS)
  if (length(live) == 0) return(c(lane_x[[who]], 0))
  k <- live[which.max(bar_level[live])]
  c(lane_x[[who]] + bar_level[k] * NEST_DX, BAR_W / 2)
}

# Arrows and loops
arrows <- list()
loops  <- list()
texts  <- list()
for (i in seq_len(n_msg)) {
  from <- inner_x(snd[i], y[i])
  if (is_self[i]) {
    x0   <- from[1] + from[2]
    k    <- bar_of_msg[i]
    x1   <- lane_x[[rcv[i]]] + bar_level[k] * NEST_DX + BAR_W / 2
    xr   <- max(x0, x1) + LOOP_W
    loops[[i]] <- tibble::tibble(x = c(x0, xr, xr, x1), y = c(y[i], y[i], y[i] - SELF_DROP, y[i] - SELF_DROP),
                                 id = i)
    texts[[i]] <- tibble::tibble(x = xr + 0.05, y = y[i], label = label[i], hjust = 0, vjust = 0.5,
                                 room = lane - (xr + 0.05 - lane_x[[snd[i]]]) - BAR_W)
  } else {
    to  <- inner_x(rcv[i], y[i])
    dir <- sign(lane_x[[rcv[i]]] - lane_x[[snd[i]]])
    x0  <- from[1] + dir * from[2]
    x1  <- to[1] - dir * to[2]
    arrows[[i]] <- tibble::tibble(x = x0, xend = x1, y = y[i], kind = kind[i], dir = dir)
    texts[[i]]  <- tibble::tibble(x = (x0 + x1) / 2, y = y[i] + 0.035, label = label[i], hjust = 0.5, vjust = 0,
                                  room = abs(x1 - x0) - 0.06)
  }
}
arrows <- bind_rows(arrows)
loops  <- bind_rows(loops)
texts  <- bind_rows(texts)

# Message text: 8 pt, shrunk so the widest text still fits its arrow
text_w  <- systemfonts::string_width(texts$label, size = 10, res = 72) / 72 / 10
text_pt <- max(5, min(8, (texts$room / pmax(text_w, EPS))[texts$label != ""]))
name_w  <- systemfonts::string_width(participants, size = 10, res = 72, weight = "bold") / 72 / 10
name_pt <- max(5, min(9, (lane * 0.74) / max(name_w)))
box_w   <- pmin(lane * 0.9, name_w * name_pt + 0.2)

boxes <- tibble::tibble(x = lane_x, w = box_w, name = participants)
arrow_head <- \(type) arrow(length = unit(0.075, "in"), angle = 24, type = type)

# Key: three short samples below the lifelines
key_kinds <- c(KIND_CALL, KIND_ASYNC, KIND_REPLY)
key_y     <- life_end - 0.22
key_w     <- systemfonts::string_width(KEY_TEXT[key_kinds], size = 8, res = 72) / 72
key_slot  <- 0.42 + 0.08 + key_w + 0.3
key_x0    <- PANEL_W - sum(key_slot) + 0.3 - 0.1
key_start <- key_x0 + c(0, cumsum(key_slot)[-length(key_slot)])
key <- tibble::tibble(x = key_start, xend = key_start + 0.42, y = key_y, kind = key_kinds, dir = 1,
                      label = KEY_TEXT[key_kinds])
# Each line is drawn in its kind's style, its arrowhead as a solid stub at the tip
strokes <- bind_rows(arrows, select(key, -label))

title <- "CNC Cell Machining Job · sequence-diagram-uml · r · ggplot2 · anyplot.ai"
title_pt <- max(8, round(12 * min(1, 67 / nchar(title))))

line_type <- c(call = "solid", async = "solid", reply = "22")
p <- ggplot() +
  # Lifelines with name boxes
  geom_segment(data = boxes, aes(x = x, xend = x, y = -BOX_H, yend = life_end),
               colour = INK_SOFT, linewidth = 0.35, linetype = "42") +
  geom_rect(data = boxes, aes(xmin = x - w / 2, xmax = x + w / 2, ymin = -BOX_H, ymax = 0),
            fill = ELEVATED_BG, colour = BRAND, linewidth = 0.6) +
  geom_text(data = boxes, aes(x = x, y = -BOX_H / 2, label = name),
            colour = INK, size = name_pt, size.unit = "pt", fontface = "bold") +
  # Message text on a page-coloured patch that interrupts the lifelines behind it
  geom_label(data = texts, aes(x = x, y = y, label = label, hjust = hjust, vjust = vjust),
             colour = INK, fill = PAGE_BG, size = text_pt, size.unit = "pt", linewidth = 0,
             label.padding = unit(0.6, "pt"), label.r = unit(0, "pt")) +
  # Activation bars, nested ones on top with a page-coloured edge
  geom_rect(data = bars, aes(xmin = cx - BAR_W / 2, xmax = cx + BAR_W / 2, ymin = bot, ymax = top),
            fill = BRAND, colour = PAGE_BG, linewidth = 0.35) +
  # Messages: line style and arrowhead tell the kind
  geom_segment(data = strokes, aes(x = x, xend = xend - dir * 0.03, y = y, yend = y, linetype = kind),
               colour = INK, linewidth = 0.5, show.legend = FALSE) +
  geom_segment(data = strokes, aes(x = xend - dir * 0.04, xend = xend, y = y, yend = y),
               colour = INK, arrow.fill = INK, linewidth = 0.5, linejoin = "mitre",
               arrow = arrow_head(if_else(strokes$kind == KIND_CALL, "closed", "open"))) +
  geom_path(data = loops, aes(x = x, y = y, group = id),
            colour = INK, arrow.fill = INK, linewidth = 0.5, arrow = arrow_head("closed"), linejoin = "mitre") +
  # Key labels
  geom_text(data = key, aes(x = xend + 0.08, y = y, label = label),
            colour = INK_SOFT, size = 8, size.unit = "pt", hjust = 0) +
  scale_linetype_manual(values = line_type) +
  coord_cartesian(xlim = c(0, PANEL_W), ylim = c(key_y - KEY_H / 2, 0), expand = FALSE, clip = "off") +
  labs(title = title) +
  theme_void() +
  theme(
    plot.background = element_rect(fill = PAGE_BG, colour = PAGE_BG),
    plot.title      = element_text(colour = INK, size = title_pt, hjust = 0.5, margin = margin(b = 8)),
    plot.margin     = margin(MARGIN, MARGIN, MARGIN, MARGIN, unit = "in")
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
