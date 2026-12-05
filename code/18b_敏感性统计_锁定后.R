#!/usr/bin/env Rscript
options(warn=-1); suppressMessages({library(survival);library(MASS)})
O<-"03_施引/全文判断/_锁定后/"
for (v in c("S0","S1","S2","S5")) {
  f<-paste0(O,"分析数据_试验级_",v,".csv")
  if(!file.exists(f)) next
  tr<-read.csv(f,fileEncoding="UTF-8-BOM",stringsAsFactors=FALSE)
  tr$has<-as.integer(tr$n_eligible>0); tr$event_time<-ifelse(tr$has==1,tr$first_day,365)
  tr$cohort<-factor(tr$cohort,levels=c("2019","2024")); tr$journal<-factor(tr$journal)
  a<-tr[tr$cohort=="2019",];b<-tr[tr$cohort=="2024",]
  nb<-tryCatch(glm.nb(n_eligible~cohort+journal,data=tr),error=function(e)e)
  rr<-if(!inherits(nb,"error")) sprintf("%.2f",exp(coef(nb)["cohort2024"])) else "NA"
  cx<-tryCatch(coxph(Surv(event_time,has)~cohort+strata(journal),data=tr),error=function(e)e)
  hr<-if(!inherits(cx,"error")) sprintf("%.2f (%.2f-%.2f)",exp(coef(cx)[1]),exp(confint(cx)[1,1]),exp(confint(cx)[1,2])) else "NA"
  cat(sprintf("%s | >=1: %.1f%% vs %.1f%% | 均值 %.2f vs %.2f | RR %s | HR %s\n",v,
    100*mean(a$has),100*mean(b$has),mean(a$n_eligible),mean(b$n_eligible),rr,hr))
}
