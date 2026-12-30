# All examples are synthetic. Run from this directory with Rscript test_stat_checks.R.
source("stat_checks.R")
expect <- function(status,...) {
  actual <- check_row(...)
  if (actual[["status"]]!=status) stop(paste(...)," expected ",status," got ",paste(actual,collapse=" "))
}
reject <- function(...) stopifnot(inherits(try(check_row(...),silent=TRUE),"try-error"))
for (i in list(c("f","4.50 1 25",".044"), c("t","2.000 30",".055"),
               c("chisq","3.84 1",".050"), c("z","3.50","<.001"),
               c("wald",".400 .100","<.001"),c("pearson",".40 100","<.001"),
               c("pearson_greater",".170 100","<.05"),c("pearson_less","-.170 100","<.05"),
               c("percent","30 70","42.9"),c("sum","12 23","35"),
               c("alpha","4 .5",".80"),c("delta",".925 .933","-.008"),
               c("product",".52 .20",".10"),c("attenuation",".40 .10","75"),
               c("odds",".6931","2.00"),c("waldci",".5 .1",".30 .70"),
               c("orci",".000 .100",".82 1.22"),c("disattenuate",".40 .80 .80",".50"),
               c("rmsea_ml","125 100 101",".05"),c("cfi_ml","120 100 500 100",".95"),
               c("matrix_observed",".3 .4 .5","-"),c("matrix_latent",".4 .6 .5","-")))
  expect("Verified",i[1],i[2],i[3])
expect("Worth clarifying","sum","20 30","51")
expect("Worth clarifying","matrix_cfa",".90 .90 -.90","-")
expect("Worth clarifying","pearson",".170 100","<.05")
expect("Explained","wald",".16 .07",".032")
expect("Explained","shared",".82","66.80")
expect("Verified","shared","-.40","16")
expect("Uncheckable","z","1.96","<.05")
expect("Uncheckable","unavailable","-","-")
expect("Explained","explained","-","-")
expect("Worth clarifying","waldci",".100 .20","-.28 .51")
threshold <- check_row("p_compare",".032","<=.001")
stopifnot(threshold[["status"]]=="Worth clarifying",
          grepl("both are below",threshold[["detail"]]),
          grepl("different sides",check_row("p_compare",".032","<.001",.01)[["detail"]]),
          grepl("different sides",check_row("p_compare",".080","<.05")[["detail"]]))
reject("pearson",".4 2","<.05")
reject("pearson","1.5 150","<.05")
reject("percent","25 0","10")
reject("wald",".50 .00","<.05")
reject("matrix_observed",".3 .1","-")
reject("latent_pearson",".81 650","<.01")
reject("sum","-3 3","0")
reject("unavailable","4 3","7")
reject("z","2.3","1.1")
cat("Statistical checks passed.\n")
