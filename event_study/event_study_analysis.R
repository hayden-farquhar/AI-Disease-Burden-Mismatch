# Registered event-study analysis (Sun & Abraham 2021 via fixest::sunab).
# Usage: Rscript event_study_analysis.R [panel.csv] [out_dir]
# Software: R 4.6.1, fixest 0.14.2, HonestDiD 0.2.8, data.table 1.18.6.1.
suppressPackageStartupMessages({library(fixest); library(data.table); library(HonestDiD)})
args <- commandArgs(trailingOnly = TRUE)
panel_path <- if (length(args) >= 1) args[1] else "event_panel.csv"
out_dir <- if (length(args) >= 2) args[2] else "event_study_results"
dir.create(out_dir, showWarnings = FALSE)
P <- fread(panel_path)
P[, cohort := fifelse(group == "treated", as.numeric(treatment_year), 10000)]
P[, cause_id := as.integer(factor(cause))]

# event-time window -4..+5, binned at both ends; reference period -1
est <- function(dat, y) {
  # event times below -4 and above +5 are pooled into the end bins; reference period -1
  r <- dat[cohort < 10000, year - cohort]
  bins <- c(if (min(r) < -4) sprintf("'-4' = %d:-4", min(r)), if (max(r) > 5) sprintf("'5' = 5:%d", max(r)))
  br <- if (length(bins)) paste0(", bin.rel = list(", paste(bins, collapse = ", "), ")") else ""
  f <- as.formula(paste0(y, " ~ sunab(cohort, year, ref.p = -1", br, ") | cause + year"))
  feols(f, data = dat, cluster = ~cause)
}
att_0_3 <- function(m) {
  # aggregated ATT over relative periods 0..+3 (cohort-share weighted, Sun & Abraham)
  a <- aggregate(m, agg = c("ATT_0_3" = "year::[0-3]:cohort"))
  data.table(estimate = a[1, 1], se = a[1, 2], p = a[1, 4],
             lo = a[1, 1] - 1.96 * a[1, 2], hi = a[1, 1] + 1.96 * a[1, 2],
             lo90 = a[1, 1] - 1.645 * a[1, 2], hi90 = a[1, 1] + 1.645 * a[1, 2])
}
pretrend <- function(m) {
  # Wald test that the cohort-share-weighted average of event-time coefficients -4..-2 is zero
  a <- aggregate(m, agg = c("PRE" = "year::-[234]:cohort"))
  data.table(estimate = a[1, 1], se = a[1, 2], p = a[1, 4])
}
res <- list()

# ---- Minimum detectable effect from pre-release data (2015-2019 panel, random placebo years) ----
set.seed(20261121)
pre <- P[year <= 2019]
units <- unique(P[group == "treated", cause])
mde <- replicate(500, {
  d <- copy(pre)
  py <- setNames(sample(2017:2019, length(units), replace = TRUE), units)
  d[, cohort := fifelse(cause %in% units, as.numeric(py[cause]), 10000)]
  m <- tryCatch(feols(y_primary ~ sunab(cohort, year, ref.p = -1) | cause + year, d, cluster = ~cause),
                error = function(e) NULL)
  if (is.null(m)) NA_real_ else {
    a <- tryCatch(aggregate(m, agg = c("A" = "year::[0-2]:cohort")), error = function(e) NULL)
    if (is.null(a)) NA_real_ else abs(a[1, 1])
  }
})
res$mde <- data.table(mde_95pct_abs_placebo_att = quantile(mde, 0.95, na.rm = TRUE), n_valid = sum(!is.na(mde)))
fwrite(res$mde, file.path(out_dir, "mde.csv"))

# ---- H1 ----
m1 <- est(P, "y_primary")
res$H1 <- att_0_3(m1); fwrite(res$H1, file.path(out_dir, "H1_att.csv"))
res$pretrend <- pretrend(m1); fwrite(res$pretrend, file.path(out_dir, "pretrend.csv"))
ct <- as.data.table(coeftable(m1), keep.rownames = "term")
fwrite(ct, file.path(out_dir, "H1_event_coefficients.csv"))
for (dev in c("pdf", "png")) {
  if (dev == "pdf") pdf(file.path(out_dir, "event_study_H1.pdf"), 6, 4) else
    png(file.path(out_dir, "event_study_H1.png"), 6, 4, units = "in", res = 300)
  iplot(m1, main = "", xlab = "Years relative to first public dataset release",
        ylab = "Change in log share of AI publications (95% CI)")
  abline(h = 0, lty = 2)
  dev.off()
}

# ---- H2 ----
h2dat <- P[, if (sum(comp_all) > 0) .SD, by = cause]
m2 <- est(h2dat, "y_h2")
res$H2 <- att_0_3(m2); fwrite(res$H2, file.path(out_dir, "H2_att.csv"))

# ---- Sensitivity ----
sens <- list()
# S1 last-treated cohort as control instead of never-treated (Sun & Abraham's alternative):
# never-treated causes dropped; the 2022 cohort becomes the control; years >= 2022 dropped
s1 <- copy(P[group == "treated" & year < 2022])
s1[cohort == 2022, cohort := 10000]
sens$S1_last_treated_control <- att_0_3(est(s1, "y_primary"))
# S2 leave-one-release-out
loo <- rbindlist(lapply(units, function(u) cbind(dropped = u, att_0_3(est(P[cause != u], "y_primary")))))
fwrite(loo, file.path(out_dir, "S2_leave_one_out.csv"))
sens$S2_min <- loo[which.min(estimate)][, -1]; sens$S2_max <- loo[which.max(estimate)][, -1]
# S3 placebo permutation of release years among treated causes (2017-2022)
set.seed(20261122)
obs <- res$H1$estimate
perm <- replicate(1000, {
  d <- copy(P)
  py <- setNames(sample(2017:2022, length(units), replace = TRUE), units)
  d[, cohort := fifelse(cause %in% units, as.numeric(py[cause]), 10000)]
  tryCatch(att_0_3(est(d, "y_primary"))$estimate, error = function(e) NA_real_)
})
sens$S3_permutation <- data.table(estimate = obs, p = mean(abs(perm) >= abs(obs), na.rm = TRUE),
                                   se = NA, lo = NA, hi = NA, lo90 = NA, hi90 = NA)
# S5 whole counts; offset 1
sens$S5_whole_counts <- att_0_3(est(P, "y_whole"))
sens$S5b_offset1 <- att_0_3(est(P, "y_offset1"))
# S7 drop treated causes whose first-dataset date is a TCGA marker-paper year
sens$S7_drop_tcga_dated <- att_0_3(est(P[!(group == "treated" & date_uncertain_tcga == TRUE)], "y_primary"))
# S8 strict dataset coding: borderline-only treated causes dropped
sens$S8_drop_borderline <- att_0_3(est(P[!(group == "treated" & borderline_only == TRUE)], "y_primary"))
S <- rbindlist(sens, idcol = "analysis", fill = TRUE)
fwrite(S, file.path(out_dir, "sensitivity.csv"))

# S4 HonestDiD relative-magnitude bounds on the average post-period effect.
# Aggregated event-time coefficients are cohort-share-weighted sums of the cohort x period
# coefficients; W is rebuilt from the data and checked against fixest's aggregated coefficients.
agg_W <- function(m, dat) {
  bd <- coef(m, agg = FALSE); nm <- names(bd)
  rel <- as.numeric(sub("^year::(-?[0-9]+):cohort::.*$", "\\1", nm))
  coh <- as.numeric(sub("^.*:cohort::", "", nm))
  r_all <- dat[cohort < 10000, year - cohort]
  binlo <- function(x) pmax(pmin(x, 5), -4)
  n_obs <- sapply(seq_along(nm), function(i) dat[cohort == coh[i] & binlo(year - cohort) == rel[i], .N])
  ra <- sort(unique(rel))
  W <- t(sapply(ra, function(r) { w <- (rel == r) * n_obs; w / sum(w) }))
  dimnames(W) <- list(paste0("year::", ra), nm)
  list(W = W, rel = ra, b = as.numeric(W %*% bd), V = W %*% vcov(m) %*% t(W))
}
aw <- agg_W(m1, P)
stopifnot(max(abs(aw$b - coef(m1)[rownames(aw$W)])) < 1e-8)
npre <- sum(aw$rel < -1); npost <- sum(aw$rel >= 0)
hd <- tryCatch(createSensitivityResults_relativeMagnitudes(betahat = aw$b, sigma = aw$V, numPrePeriods = npre,
                 numPostPeriods = npost, Mbarvec = c(0.5, 1, 2), l_vec = rep(1 / npost, npost)),
               error = function(e) { message("HonestDiD failed: ", conditionMessage(e)); NULL })
if (!is.null(hd)) fwrite(as.data.table(hd), file.path(out_dir, "S4_honestdid.csv"))

# S6 widened window 2016-2023 requires re-coding treatment from the catalogue; see build step note.
writeLines(capture.output(sessionInfo()), file.path(out_dir, "sessionInfo.txt"))
print(res); print(S)
