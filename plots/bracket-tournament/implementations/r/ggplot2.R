#' anyplot.ai
#' bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Created: 2026-12-25

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- alpha(INK_SOFT, 0.6)  # neutral rule for slots and connectors off the path
BRAND       <- "#009E73"  # Imprint palette position 1, the champion's path

# Constants
SLOT_W   <- 0.86  # slot width in column units
SLOT_H   <- 0.36 * 6 / 7  # slot height in first-round match spacings
BOX_H    <- 0.36 * 2.2  # champion box height, independent of the slot height
NOTE_GAP <- 0.044  # gap between a match and its note; the gap below the note is about four times this
ROUND_NAMES <-c("2" = "Final", "4" = "Semifinals", "8" = "Quarterfinals")

# Columns: set these to your table's column names
ROUND    <- "Round"           # role: round
MATCH    <- "Match"           # role: match
BAND_A   <- "Upper band"      # role: team_a
BAND_B   <- "Lower band"      # role: team_b
VOTES_A  <- "Votes upper"     # role: score_a
VOTES_B  <- "Votes lower"     # role: score_b
WINNER   <- "Winner"          # role: winner
TIEBREAK <- "Tiebreak"        # role: tiebreak
SEED_A   <- "Seed upper"      # role: seed_a
SEED_B   <- "Seed lower"      # role: seed_b

# Data: replace this block with your own table, for example df <- read.csv("bracket.csv", check.names = FALSE)
df <- tibble::tibble(
  !!ROUND    := c(rep(1, 8), rep(2, 4), 3, 3, 4),
  !!MATCH    := c(1:8, 1:4, 1:2, 1),
  !!BAND_A   := c("Neon Harbor", "Wildfern", "Velvet Static", "Copper Moths",
                  "The Low Tides", "Paper Comets", "Night Orchard", "Glass Antlers",
                  "Neon Harbor", "Quiet Engines", "The Low Tides", "Brass Lanterns",
                  "Neon Harbor", "The Low Tides", "Neon Harbor"),
  !!BAND_B   := c("Rust & Ribbon", "Saltwater Choir", "Quiet Engines", "Hollow Pines",
                  "Sugar Arcade", "Echo Parade", "Brass Lanterns", "Tin Satellites",
                  "Saltwater Choir", "Copper Moths", "Paper Comets", "Glass Antlers",
                  "Copper Moths", "Glass Antlers", "The Low Tides"),
  !!VOTES_A  := c(512, 388, 341, 455, 470, 366, 301, 489, 433, 358, 402, 344, 476, 448, 487),
  !!VOTES_B  := c(247, 388, 402, 310, 295, 349, 377, 262, 391, 417, 402, 451, 429, 436, 512),
  !!WINNER   := c("Neon Harbor", "Saltwater Choir", "Quiet Engines", "Copper Moths",
                  "The Low Tides", "Paper Comets", "Brass Lanterns", "Glass Antlers",
                  "Neon Harbor", "Copper Moths", "The Low Tides", "Glass Antlers",
                  "Neon Harbor", "The Low Tides", "The Low Tides"),
  !!TIEBREAK := c(NA, "jury 2–3", NA, NA, NA, NA, NA, NA,
                  NA, NA, "jury 4–1", NA, NA, NA, NA),
  !!SEED_A   := c(1, 8, 5, 4, 3, 6, 7, 2, 1, 12, 3, 10, 1, 3, 1),
  !!SEED_B   := c(16, 9, 12, 13, 14, 11, 10, 15, 9, 4, 6, 2, 4, 2, 3)
)

# Plot: reads only df and the constants above
has_seeds <- all(c(SEED_A, SEED_B) %in% names(df))
has_tiebreak <- TIEBREAK %in% names(df)
final_round <- max(df[[ROUND]], na.rm = TRUE)
champion <- df[[WINNER]][df[[ROUND]] == final_round][1]

matches <- tibble::tibble(
  round = df[[ROUND]],
  match = df[[MATCH]],
  winner = df[[WINNER]],
  tiebreak = if (has_tiebreak) df[[TIEBREAK]] else NA_character_
) |>
  mutate(
    x = round,
    y = -(match - 0.5) * 2^(round - 1),
    on_path = winner == champion
  )

score_text <- function(v) ifelse(is.na(v), "", format(v, big.mark = ","))
slots <- bind_rows(
  tibble::tibble(x = matches$x, y = matches$y + SLOT_H / 2, team = df[[BAND_A]],
                 score = score_text(df[[VOTES_A]]),
                 seed = if (has_seeds) df[[SEED_A]] else NA, winner = matches$winner),
  tibble::tibble(x = matches$x, y = matches$y - SLOT_H / 2, team = df[[BAND_B]],
                 score = score_text(df[[VOTES_B]]),
                 seed = if (has_seeds) df[[SEED_B]] else NA, winner = matches$winner)
) |>
  mutate(
    won = !is.na(team) & team == winner,
    champ_slot = !is.na(team) & team == champion,
    seed_label = ifelse(is.na(seed), "", as.character(seed)),
    name_x = x - SLOT_W / 2 + ifelse(has_seeds, 0.135, 0.04)
  )
# Name size shrinks with the longest name and score, so every slot keeps its full text
longest <- max(nchar(slots$team) + nchar(slots$score), na.rm = TRUE)
name_size <- min(2.35, 2.35 * 17 / longest)

# Right-angled connectors: leave the match where its slots meet, end at the middle of the winner's slot
feeds <- matches |>
  filter(round < final_round) |>
  mutate(
    id = row_number(),
    x0 = x + SLOT_W / 2,
    x1 = x + 1 - SLOT_W / 2,
    xm = (x0 + x1) / 2,
    y1 = -(ceiling(match / 2) - 0.5) * 2^round + ifelse(match %% 2 == 1, SLOT_H / 2, -SLOT_H / 2)
  )
connectors <- bind_rows(
  transmute(feeds, id, on_path, step = 1, cx = x0, cy = y),
  transmute(feeds, id, on_path, step = 2, cx = xm, cy = y),
  transmute(feeds, id, on_path, step = 3, cx = xm, cy = y1),
  transmute(feeds, id, on_path, step = 4, cx = x1, cy = y1)
) |>
  arrange(id, step)

# Champion's box after the final, joined at the height where the final's slots meet
final_match <- matches |> filter(round == final_round) |> slice(1)
box <- tibble::tibble(
  xmin = final_match$x + 1 - SLOT_W / 2, xmax = final_match$x + 1 + SLOT_W / 2,
  ymin = final_match$y - BOX_H / 2, ymax = final_match$y + BOX_H / 2
)
box_link <- tibble::tibble(x = final_match$x + SLOT_W / 2, xend = box$xmin, y = final_match$y)

tie_notes <- matches |> filter(!is.na(tiebreak), nzchar(tiebreak))

rounds <- sort(unique(matches$round))
teams_in_round <- 2^(final_round - rounds + 1)
headers <- tibble::tibble(
  x = rounds,
  label = ifelse(as.character(teams_in_round) %in% names(ROUND_NAMES),
                 ROUND_NAMES[as.character(teams_in_round)],
                 paste("Round of", teams_in_round))
)
top_y <- max(slots$y) + SLOT_H / 2

title <- "Riverside Battle of the Bands · bracket-tournament · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(title))))

p <- ggplot() +
  geom_path(data = filter(connectors, !on_path), aes(cx, cy, group = id),
            color = INK_MUTED, linewidth = 0.45, linejoin = "mitre") +
  geom_rect(data = slots, aes(xmin = x - SLOT_W / 2, xmax = x + SLOT_W / 2,
                              ymin = y - SLOT_H / 2, ymax = y + SLOT_H / 2),
            fill = ELEVATED_BG, color = INK_MUTED, linewidth = 0.3) +
  geom_path(data = filter(connectors, on_path), aes(cx, cy, group = id),
            color = BRAND, linewidth = 1.1, linejoin = "mitre") +
  geom_segment(data = box_link, aes(x = x, xend = xend, y = y, yend = y),
               color = BRAND, linewidth = 1.1) +
  geom_rect(data = filter(slots, champ_slot),
            aes(xmin = x - SLOT_W / 2, xmax = x + SLOT_W / 2,
                ymin = y - SLOT_H / 2, ymax = y + SLOT_H / 2),
            fill = alpha(BRAND, 0.14), color = BRAND, linewidth = 0.9) +
  geom_text(data = slots, aes(x = x - SLOT_W / 2 + 0.04, y = y, label = seed_label),
            hjust = 0, size = 2.1, color = INK_SOFT) +
  geom_text(data = filter(slots, won), aes(x = name_x, y = y, label = team),
            hjust = 0, size = name_size, fontface = "bold", color = INK) +
  geom_text(data = filter(slots, !won), aes(x = name_x, y = y, label = team),
            hjust = 0, size = name_size, color = INK_SOFT) +
  geom_text(data = filter(slots, won), aes(x = x + SLOT_W / 2 - 0.04, y = y, label = score),
            hjust = 1, size = name_size, fontface = "bold", color = INK) +
  geom_text(data = filter(slots, !won), aes(x = x + SLOT_W / 2 - 0.04, y = y, label = score),
            hjust = 1, size = name_size, color = INK_SOFT) +
  geom_text(data = tie_notes, aes(x = x + SLOT_W / 2, y = y - SLOT_H - NOTE_GAP, label = tiebreak),
            hjust = 1, vjust = 1, size = 2.1, fontface = "italic", color = INK_SOFT) +
  geom_rect(data = box, aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax),
            fill = alpha(BRAND, 0.14), color = BRAND, linewidth = 1.1) +
  annotate("text", x = final_match$x + 1, y = final_match$y + 0.36 * 0.45,
           label = "CHAMPION", size = 2.3, fontface = "bold", color = INK_SOFT) +
  annotate("text", x = final_match$x + 1, y = final_match$y - 0.36 * 0.3,
           label = champion, size = 3.6, fontface = "bold", color = INK) +
  geom_text(data = headers, aes(x = x, y = top_y + 0.45, label = label),
            size = 3.5, fontface = "bold", color = INK) +
  coord_cartesian(xlim = c(min(rounds) - SLOT_W / 2 - 0.05, final_match$x + 1 + SLOT_W / 2 + 0.05),
                  ylim = c(min(slots$y) - SLOT_H / 2 - 0.25, top_y + 0.75), expand = FALSE) +
  labs(title = title,
       subtitle = paste0("Scores are audience votes; a level vote is decided by the jury",
                         if (has_seeds) " · small numbers are the seeds" else "")) +
  theme_void() +
  theme(
    plot.background = element_rect(fill = PAGE_BG, color = PAGE_BG),
    plot.title      = element_text(color = INK, size = title_size, face = "bold",
                                   margin = margin(b = 3)),
    plot.subtitle   = element_text(color = INK_SOFT, size = 9, margin = margin(b = 4)),
    plot.margin     = margin(12, 14, 8, 14)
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
