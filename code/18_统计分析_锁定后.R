#!/usr/bin/env Rscript
# 18_统计分析.R：方案 8.1-8.5 主分析（未调整模型；调整模型待协变量补齐）
options(warn = -1)
suppressMessages({library(survival); library(MASS); library(lme4)})
O <- "03_施引/全文判断/_锁定后/"
OUT <- paste0(O, "统计结果.txt")
tr <- read.csv(paste0(O, "分析数据_试验级.csv"), fileEncoding = "UTF-8-BOM", stringsAsFactors = FALSE)
rv <- read.csv(paste0(O, "分析数据_综述级.csv"), fileEncoding = "UTF-8-BOM", stringsAsFactors = FALSE)
emit <- function(...) cat(..., "\n", file = OUT, append = TRUE)
emitx <- function(x) emit(paste(capture.output(print(x)), collapse = "\n"))
cat("==== 主分析（未调整）====\n", file = OUT)

tr$has <- as.integer(tr$n_eligible > 0)
tr$event_time <- ifelse(tr$has == 1, tr$first_day, 365)
for (co in c("2019", "2024")) {
  s <- tr[tr$cohort == co, ]
  emit(sprintf("%s: n=%d, >=1篇=%.1f%%, 篇数均值=%.2f 中位=%d, 首篇天数中位=%.0f",
      co, nrow(s), 100*mean(s$has), mean(s$n_eligible), median(s$n_eligible),
      median(s$first_day[s$has == 1], na.rm = TRUE)))
}
emitx(table(tr$cohort, pmin(tr$n_eligible, 6)))

tr$cohort <- factor(tr$cohort, levels = c("2019", "2024"))
tr$journal <- factor(tr$journal)
fit <- survfit(Surv(event_time, has) ~ cohort, data = tr)
emitx(summary(fit, times = c(90, 180, 365)))
cx <- tryCatch(coxph(Surv(event_time, has) ~ cohort + strata(journal), data = tr), error = function(e) e)
if (!inherits(cx, "error")) {
  emitx(summary(cx)); emitx(cox.zph(cx))
  emit(sprintf("HR(2024 vs 2019) = %.2f (%.2f-%.2f)", exp(coef(cx)[1]), exp(confint(cx)[1,1]), exp(confint(cx)[1,2])))
} else emit("Cox failed:", conditionMessage(cx))
for (co in levels(tr$cohort)) {
  s <- tr[tr$cohort == co, ]
  f <- survfit(Surv(event_time, has) ~ 1, data = s)
  tt <- f$time; ss <- f$surv
  tt2 <- c(0, tt[tt <= 365]); ss2 <- c(1, ss[tt <= 365])
  emit(sprintf("RMST %s = %.1f 天", co, sum(diff(tt2) * ss2[-length(ss2)])))
}

nb <- tryCatch(glm.nb(n_eligible ~ cohort + journal, data = tr), error = function(e) e)
if (!inherits(nb, "error")) {
  emitx(summary(nb)$coefficients)
  emit(sprintf("Rate ratio(2024 vs 2019) = %.2f", exp(coef(nb)["cohort2024"])))
} else emit("NegBin failed:", conditionMessage(nb))
for (co in levels(tr$cohort)) {
  s <- tr[tr$cohort == co, ]
  ct <- prop.test(sum(s$has), nrow(s))$conf.int
  emit(sprintf("%s >=1: %d/%d = %.1f%% (95CI %.1f-%.1f)", co, sum(s$has), nrow(s), 100*mean(s$has), 100*ct[1], 100*ct[2]))
}

if ("registry" %in% names(rv) && nrow(rv) > 0) {
  rv$hasreg <- as.integer(rv$registry != "")
  rv$cohort <- factor(ifelse(rv$index_pmid %in% tr$index_pmid[tr$cohort == "2024"], "2024", "2019"))
  rv$trial <- factor(rv$index_pmid)
  # glmer 奇异拟合（随机效应方差≈0）时退回普通 logistic；GEE 待 geepack 安装后补
  g <- tryCatch(glm(hasreg ~ cohort, data = rv, family = binomial), error = function(e) e)
  if (!inherits(g, "error")) {
    emitx(summary(g)$coefficients)
    emit(sprintf("注册比例 logit差(2024-2019)=%.3f", coef(g)[2]))
  }
  emitx(table(rv$cohort, rv$hasreg))
}
emitx(table(rv$cohort, rv$journal))
emit("done")
