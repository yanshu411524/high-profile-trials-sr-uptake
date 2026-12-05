#!/usr/bin/env Rscript
# 18c_调整模型.R：方案8.4 协变量调整模型（试验级）
options(warn=-1)
suppressMessages({library(survival);library(MASS)})
O<-"03_施引/全文判断/_锁定后/"
tr<-read.csv(paste0(O,"分析数据_试验级.csv"),fileEncoding="UTF-8-BOM",stringsAsFactors=FALSE)
cov<-read.csv(paste0(O,"协变量_试验级.csv"),fileEncoding="UTF-8-BOM",stringsAsFactors=FALSE)
d<-merge(tr,cov[,c("index_pmid","oa","n_randomized","industry_funding","icd11_chapter")],by="index_pmid",all.x=TRUE)
d$cohort<-factor(d$cohort,levels=c("2019","2024"))
d$has<-as.integer(d$n_eligible>0)
d$event_time<-ifelse(d$has==1,d$first_day,365)
d$log_n<-log10(suppressWarnings(as.numeric(d$n_randomized))+1)
d$oa<-factor(ifelse(d$oa=="","unknown",as.character(d$oa)))
d$icd<-factor(d$icd11_chapter)
d$fund<-factor(ifelse(d$industry_funding=="","unknown",as.character(d$industry_funding)))
cat("=== 缺失情况 ===\n")
cat("n_randomized缺失:",sum(is.na(d$n_randomized)|d$n_randomized==""),"/",nrow(d),"\n")
cat("industry_funding缺失:",sum(d$fund=="unknown"),"\n")
cat("oa分布:",paste(names(table(d$oa)),table(d$oa),collapse=" "),"\n")
cat("icd分布 top:",paste(names(sort(table(d$icd),decreasing=TRUE))[1:8],collapse=", "),"\n\n")

# 完整病例（n_randomized非缺失）
cc<-d[!is.na(d$log_n)&d$log_n>0 & d$icd!="",]
cat("完整病例 n =",nrow(cc),"\n\n")

cat("=== 1) >=1篇 逻辑回归（校正） ===\n")
g1<-glm(has~cohort+journal+icd+log_n+fund+oa,data=cc,family=binomial)
print(round(exp(cbind(coef(g1),confint(g1))),3)["cohort2024",])

cat("\n=== 2) 篇数 负二项（校正） ===\n")
nb<-tryCatch(glm.nb(n_eligible~cohort+journal+icd+log_n+fund+oa,data=cc),error=function(e)e)
if(!inherits(nb,"error")){print(round(exp(cbind(coef(nb),confint(nb))),3)["cohort2024",])}else cat("NB失败:",conditionMessage(nb),"\n")

cat("\n=== 3) 时间到首篇 Cox（校正，注意非PH） ===\n")
cx<-coxph(Surv(event_time,has)~cohort+journal+icd+log_n+fund+oa,data=cc)
print(round(exp(cbind(coef(cx),confint(cx))),3)["cohort2024",])
cat("Schoenfeld:",tryCatch(summary(cox.zph(cx))$table["GLOBAL","p"],error=function(e)"NA"),"\n")

cat("\n=== 4) 只校正期刊+ICD（缺失更少的模型） ===\n")
d2<-d[!is.na(d$icd)&d$icd!="",]
g2<-glm(has~cohort+journal+icd,data=d2,family=binomial)
print(round(exp(cbind(coef(g2),confint(g2))),3)["cohort2024",])
nb2<-tryCatch(glm.nb(n_eligible~cohort+journal+icd,data=d2),error=function(e)e)
if(!inherits(nb2,"error"))print(round(exp(cbind(coef(nb2),confint(nb2))),3)["cohort2024",])
cx2<-coxph(Surv(event_time,has)~cohort+journal+icd,data=d2)
print(round(exp(cbind(coef(cx2),confint(cx2))),3)["cohort2024",])
