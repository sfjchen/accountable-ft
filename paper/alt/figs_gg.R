# figs_gg.R
# Draws ggplot2 candidates for the poster's 4 data figures (simulator accuracy bars, the gain forest plot, joint
# success by training set, and the error breakdown) from the CSV files in data/, the same numbers figs.tex uses.
# Writes PNG and SVG files to out/ with the prefix gg_. Run from this folder: Rscript figs_gg.R
library(ggplot2)

INV <- "#2A78D6"; REAL <- "#EB6834"; INK <- "#222222"; GREY <- "#6B6B6B"
theme_set(theme_classic(base_size = 14, base_family = "Helvetica") +
  theme(axis.text.y = element_text(colour = INK), axis.title.x = element_text(colour = GREY),
        strip.background = element_blank(), strip.text = element_text(face = "bold", size = 14),
        legend.position = "none"))

# Saves a plot as out/gg_<name>.png and .svg.
save <- function(p, name, w, h) {
  ggsave(sprintf("out/gg_%s.png", name), p, width = w, height = h, dpi = 200)
  ggsave(sprintf("out/gg_%s.svg", name), p, width = w, height = h, device = grDevices::svg)
}

# Draws the 3 simulator accuracy bars of both panels with the always-unchanged baseline as a dashed line.
d <- read.csv("data/sim.csv")
d$row <- factor(d$row, levels = rev(unique(d$row)))
for (pn in unique(d$panel)) {
  s <- d[d$panel == pn, ]
  p <- ggplot(s, aes(acc, row, alpha = row)) +
    geom_col(fill = if (pn == "invented") INV else REAL, width = 0.65) +
    geom_text(aes(label = sprintf("%.2f", acc)), hjust = -0.15, fontface = "bold", alpha = 1) +
    geom_vline(xintercept = s$baseline[1], linetype = "dashed") +
    annotate("text", x = s$baseline[1], y = 3.62, size = 3.8,
             label = sprintf("always-unchanged baseline %.2f", s$baseline[1])) +
    scale_alpha_manual(values = c(0.28, 0.55, 1)) +
    scale_x_continuous(limits = c(0, 1), expand = c(0, 0)) +
    coord_cartesian(clip = "off") +
    labs(x = "simulator accuracy on the model's post-edit answer", y = NULL,
         subtitle = paste("gap", s$gap[1])) +
    theme(plot.subtitle = element_text(hjust = 1, face = "bold"))
  save(p, paste0("sim_", pn), 8, 2.8)
}

# Draws the simulatability gain of each test with its 95% CI as a forest plot.
d <- read.csv("data/gain.csv")
d$test <- factor(d$test, levels = rev(d$test))
p <- ggplot(d, aes(gain, test, colour = kind, shape = kind)) +
  geom_vline(xintercept = 0) +
  geom_errorbar(aes(xmin = lo, xmax = hi), width = 0.25, linewidth = 0.9, orientation = "y") +
  geom_point(size = 3.5) +
  geom_text(aes(label = sprintf("%+.1f", gain)), vjust = -1.1, size = 3.6, colour = INK) +
  scale_colour_manual(values = c(invented = INV, real = REAL)) +
  scale_shape_manual(values = c(invented = 16, real = 15)) +
  scale_x_continuous(limits = c(-14, 16), breaks = seq(-10, 15, 5)) +
  labs(x = "simulatability gain from explanation training (points, 95% CI)", y = NULL) +
  theme(panel.grid.major.x = element_line(colour = "#DDDDDD", linewidth = 0.3))
save(p, "gain", 8, 3.4)

# Draws joint success by training set on the 2 held-out real domains, with 1 dot per training run.
d <- read.csv("data/ladder.csv"); s <- read.csv("data/seeds.csv")
lv <- rev(unique(d$row)); dm <- unique(d$domain)
d$row <- factor(d$row, levels = lv); s$row <- factor(s$row, levels = lv)
d$domain <- factor(d$domain, levels = dm); s$domain <- factor(s$domain, levels = dm)
mx <- aggregate(joint ~ domain + row, rbind(d[, c("domain", "row", "joint")], s), max)
names(mx)[3] <- "edge"
d <- merge(d, mx)
p <- ggplot(d, aes(joint, row)) +
  geom_col(aes(fill = kind), width = 0.65) +
  geom_point(data = s, size = 1.6, colour = INK) +
  geom_text(aes(x = edge, label = sprintf("%.1f", joint)), hjust = -0.25, fontface = "bold") +
  facet_wrap(~domain) +
  scale_fill_manual(values = c(base = "#C9C9C9", mixed = INV, real = REAL, solver = GREY)) +
  scale_x_continuous(limits = c(0, 100), expand = c(0, 0)) +
  labs(x = "joint success (%)", y = NULL) + theme(panel.spacing = unit(1.5, "lines"))
save(p, "ladder", 9, 3)

# Draws the 2 error breakdowns as stacked full-width bars.
d <- read.csv("data/why.csv")
d$bar <- factor(d$bar, levels = unique(d$bar))
d$ord <- ave(d$share, d$bar, FUN = seq_along)
d$mid <- ave(d$share, d$bar, FUN = function(v) cumsum(v) - v / 2)
p <- ggplot(d, aes(share, 1, fill = factor(ord), group = -ord)) +
  geom_col(orientation = "y", colour = "white", linewidth = 1, width = 0.6) +
  geom_text(aes(x = mid, label = paste0(share, "%"), colour = ord == 1), fontface = "bold") +
  geom_text(aes(x = mid, y = 0.52, label = part), size = 3.7, colour = INK) +
  facet_wrap(~bar, ncol = 1) +
  scale_fill_manual(values = c("1" = REAL, "2" = "#F4A888", "3" = "#ECEAE4")) +
  scale_colour_manual(values = c("TRUE" = "white", "FALSE" = INK)) +
  scale_y_continuous(limits = c(0.4, 1.35)) +
  theme_void(base_size = 14, base_family = "Helvetica") +
  theme(legend.position = "none", strip.text = element_text(face = "bold", hjust = 0, size = 13))
save(p, "why", 9, 3.2)
