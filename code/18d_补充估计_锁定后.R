#!/usr/bin/env Rscript
# 18d_补充估计.R：稿件中用到但 18/18c 未输出的估计。从项目根目录运行。
# 比例差（Wald；期刊分层 Mantel–Haenszel）、RMST 差（每队列内 bootstrap，B=2000，种子 20261108）、
# 第0天事件、全样本调整模型、按综述共享成簇的稳健标准误。输出 补充估计.txt
options(warn = -1)
suppressMessages({library(survival); library(MASS); library(sandwich); library(lmtest); library(igraph)})
O <- "03_施引/全文判断/_锁定后/"
tr <- read.csv(paste0(O, "分析数据_试验级.csv"), fileEncoding = "UTF-8-BOM", stringsAsFactors = FALSE,
               colClasses = c(index_pmid = "character"))
rv <- read.csv(paste0(O, "分析数据_综述级.csv"), fileEncoding = "UTF-8-BOM", stringsAsFactors = FALSE,
               colClasses = c(index_pmid = "character", record_id = "character"))
cov <- read.csv(paste0(O, "协变量_试验级.csv"), fileEncoding = "UTF-8-BOM", stringsAsFactors = FALSE,
                colClasses = c(index_pmid = "character"))
d <- merge(tr, cov[, c("index_pmid", "oa", "industry_funding", "icd11_chapter")], by = "index_pmid", all.x = TRUE)
d$cohort <- factor(d$cohort, levels = c("2019", "2024"))
d$has <- as.integer(d$n_eligible > 0)
d$time <- ifelse(d$has == 1, d$first_day, 365)
d$oa <- factor(ifelse(is.na(d$oa) | d$oa == "", "unknown", as.character(d$oa)))
d$fund <- factor(ifelse(is.na(d$industry_funding) | d$industry_funding == "", "unknown", as.character(d$industry_funding)))
d$icd <- factor(d$icd11_chapter)

lines <- character()
emit <- function(...) { s <- sprintf(...); lines <<- c(lines, s); cat(s, "\n") }

emit("=== 比例差 ===")
p <- tapply(d$has, d$cohort, mean); n <- table(d$cohort)
rd <- p[["2024"]] - p[["2019"]]
se <- sqrt(sum(p * (1 - p) / n))
emit("未调整 RD = %.2f 个百分点 (%.2f to %.2f)", 100 * rd, 100 * (rd - 1.96 * se), 100 * (rd + 1.96 * se))
num <- 0; den <- 0; v <- 0
for (j in unique(d$journal)) {
  s <- d[d$journal == j, ]
  a <- s$has[s$cohort == "2024"]; b <- s$has[s$cohort == "2019"]
  w <- length(a) * length(b) / (length(a) + length(b))
  num <- num + w * (mean(a) - mean(b)); den <- den + w
  v <- v + w^2 * (mean(a) * (1 - mean(a)) / length(a) + mean(b) * (1 - mean(b)) / length(b))
  emit("  %s: %d/%d vs %d/%d, RD %.1f", j, sum(b), length(b), sum(a), length(a), 100 * (mean(a) - mean(b)))
}
mh <- num / den; mse <- sqrt(v) / den
emit("期刊分层 MH RD = %.2f (%.2f to %.2f)", 100 * mh, 100 * (mh - 1.96 * mse), 100 * (mh + 1.96 * mse))

emit("\n=== RMST（截断 365 天） ===")
rmst <- function(time, event) {
  f <- survfit(Surv(time, event) ~ 1)
  tt <- c(0, f$time[f$time <= 365], 365); ss <- c(1, f$surv[f$time <= 365])
  sum(diff(tt) * ss)
}
r <- sapply(c("2019", "2024"), function(co) with(d[d$cohort == co, ], rmst(time, has)))
set.seed(20261108)
B <- 2000
boot <- replicate(B, {
  x <- sapply(c("2019", "2024"), function(co) {
    s <- d[d$cohort == co, ]; i <- sample.int(nrow(s), replace = TRUE)
    rmst(s$time[i], s$has[i])
  })
  x[["2019"]] - x[["2024"]]
})
ci <- quantile(boot, c(0.025, 0.975))
emit("RMST 2019 = %.1f, 2024 = %.1f, 差(2019-2024) = %.2f 天 (%.2f to %.2f), B=%d", r[[1]], r[[2]], r[[1]] - r[[2]], ci[[1]], ci[[2]], B)

emit("\n=== 第0天与最长间隔 ===")
emit("首篇在第0天的试验: 2019 %d, 2024 %d", sum(d$has == 1 & d$time == 0 & d$cohort == "2019"),
     sum(d$has == 1 & d$time == 0 & d$cohort == "2024"))
emit("最长首篇间隔 %d 天", max(d$time[d$has == 1]))

emit("\n=== 累积发生率 90/180/365 ===")
for (co in c("2019", "2024")) {
  s <- d[d$cohort == co, ]
  emit("%s: %s", co, paste(sprintf("%.1f%%", 100 * sapply(c(90, 180, 365), function(t) mean(s$has == 1 & s$time <= t))), collapse = " / "))
}

emit("\n=== 负二项（期刊调整），常规与按共享综述成簇稳健 SE ===")
el <- unique(rv[, c("record_id", "index_pmid")])
g <- graph_from_data_frame(data.frame(a = paste0("R", el$record_id), b = paste0("T", el$index_pmid)), directed = FALSE)
comp <- components(g)$membership
d$cluster <- ifelse(paste0("T", d$index_pmid) %in% names(comp), comp[paste0("T", d$index_pmid)], -seq_len(nrow(d)))
emit("簇数 %d（含无综述试验各自成簇），最大簇 %d 个试验", length(unique(d$cluster)), max(table(d$cluster)))
nb <- glm.nb(n_eligible ~ cohort + journal, data = d)
b <- coef(nb)[["cohort2024"]]
s0 <- sqrt(vcov(nb)["cohort2024", "cohort2024"])
s1 <- sqrt(vcovCL(nb, cluster = d$cluster)["cohort2024", "cohort2024"])
emit("RR = %.3f；模型 SE 95%%CI %.3f-%.3f；成簇稳健 95%%CI %.3f-%.3f", exp(b), exp(b - 1.96 * s0), exp(b + 1.96 * s0),
     exp(b - 1.96 * s1), exp(b + 1.96 * s1))
lg <- glm(has ~ cohort + journal, data = d, family = binomial)
emit("logit OR（期刊）= %.3f；成簇稳健 95%%CI %.3f-%.3f", exp(coef(lg)[["cohort2024"]]),
     exp(coefci(lg, vcov. = vcovCL(lg, cluster = d$cluster))["cohort2024", 1]),
     exp(coefci(lg, vcov. = vcovCL(lg, cluster = d$cluster))["cohort2024", 2]))

emit("\n=== 全样本 n=%d，调整 journal+ICD+fund+oa（不含 n_randomized） ===", nrow(d))
g5 <- glm(has ~ cohort + journal + icd + fund + oa, data = d, family = binomial)
ci5 <- exp(confint.default(g5)["cohort2024", ])
emit(">=1 logit OR: %.3f (%.3f-%.3f)", exp(coef(g5)[["cohort2024"]]), ci5[[1]], ci5[[2]])
n5 <- glm.nb(n_eligible ~ cohort + journal + icd + fund + oa, data = d)
ci5 <- exp(confint.default(n5)["cohort2024", ])
emit("count RR: %.3f (%.3f-%.3f)", exp(coef(n5)[["cohort2024"]]), ci5[[1]], ci5[[2]])
c5 <- coxph(Surv(time, has) ~ cohort + journal + icd + fund + oa, data = d)
ci5 <- exp(confint(c5)["cohort2024", ])
emit("Cox HR: %.3f (%.3f-%.3f)", exp(coef(c5)[["cohort2024"]]), ci5[[1]], ci5[[2]])

writeLines(lines, paste0(O, "补充估计.txt"))
