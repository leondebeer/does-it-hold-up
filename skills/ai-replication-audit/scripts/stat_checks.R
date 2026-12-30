# Publication-only checks. Inputs are reviewed transcriptions, never inferred from PDF text.
# Use plain decimal strings to retain the reported precision. Counts and integer df are exact.
numbers <- function(s) {
  x <- strsplit(trimws(s), " +")[[1]]
  if (!length(x) || !all(grepl("^[+-]?([0-9]+[.]?|[0-9]*[.][0-9]+)$", x)))
    stop("Expected space-separated decimals: ", s)
  v <- as.numeric(x)
  stopifnot(all(is.finite(v)))
  digits <- ifelse(grepl(".", x, fixed=TRUE), nchar(sub("^.*[.]", "", x)), 0)
  width <- 0.5 * 10^(-digits)
  list(v=v, lo=v-width, hi=v+width)
}

show_num <- function(x) {
  ifelse(x == 0, "0", formatC(x, digits=5, format="g", drop0trailing=TRUE, flag="") |> trimws())
}

result <- function(status, detail) c(status=status, detail=detail)

# A mismatch in precision is distinct from a change at the stated decision threshold.
p_check <- function(p, bounds, target, alpha=.05, comparison=FALSE) {
  op <- regmatches(target, regexpr("^(<=|>=|<|>|=)", target))
  if (!length(op)) op <- "="
  y <- numbers(sub("^(<=|>=|<|>|=) *", "", target))
  stopifnot(length(y$v)==1, y$v>=0, y$v<=1, is.finite(alpha), alpha>0, alpha<1)
  accepts <- function(x) switch(op, "<"=x<y$v, "<="=x<=y$v, ">"=x>y$v, ">="=x>=y$v,
                                "="=x>=y$lo-1e-14 & x<=y$hi+1e-14)
  interval <- range(c(bounds,p))
  possible <- any(accepts(interval)) || (op=="=" && interval[1]<=y$hi && interval[2]>=y$lo)
  side <- function(x) if (x < alpha) -1 else 1
  reference <- if (op=="=") {
    if (y$hi<=alpha) -1 else if (y$lo>=alpha) 1 else 0
  } else if ((op=="<" && y$v<=alpha) || (op=="<=" && y$v<alpha)) -1 else
    if (op %in% c(">",">=") && y$v>=alpha) 1 else 0
  computed <- if (side(interval[1])==side(interval[2])) side(interval[1]) else 0
  label <- paste0("At ",show_num(alpha),", ")
  impact <- if (!computed) "rounding could change the decision." else
    if (reference==0) "the reported precision does not settle the comparison." else
    if (reference!=computed) "the two results fall on different sides of the cutoff." else
    if (computed<0) "both are below the cutoff." else "both are at or above the cutoff."
  value <- function(v) if (v < 1e-12) "< 1e-12" else show_num(v)
  detail <- paste0(if (!comparison) paste0("p ",if (p>=1e-12) "= " else "",value(p),". "),label,impact)
  if (op!="=" && possible && !all(accepts(interval)))
    return(result("Uncheckable",paste(detail,"The rounded inputs straddle the reported bound.")))
  if (accepts(p)) return(result("Verified",detail))
  if (possible) return(result("Explained",paste(detail,"Rounding can reconcile the printed values.")))
  result("Worth clarifying",paste(detail,"The values differ beyond rounding."))
}

# Each row supplies one matched analysis. Context-only rows document the reviewer's evidence.
check_row <- function(method, values, reported, alpha=.05) {
  manual <- c(explained="Explained", clarify="Worth clarifying",
              unavailable="Uncheckable", inconsistent="Inconsistent")
  if (method %in% names(manual)) {
    stopifnot(values=="-",reported=="-")
    return(result(unname(manual[method]),""))
  }
  a <- numbers(values)
  x <- a$v
  integers <- function(z) all(z==floor(z) & z>=0)
  if (method=="sum") {
    y <- numbers(reported)$v
    stopifnot(integers(x),length(x)>=2,length(y)==1,integers(y))
    return(result(if (sum(x)==y) "Verified" else "Worth clarifying",
                  paste0("Sum = ",sum(x),".",if(sum(x)!=y) " Check which records each total covers.")))
  }
  if (method %in% c("matrix_observed","matrix_latent","matrix_cfa","matrix_esem")) {
    n <- (1+sqrt(1+8*length(x)))/2
    stopifnot(reported=="-", n>=3, integers(n), all(abs(x)<=1))
    # Entries supplied by row below diagonal. Unit diagonal, never reliability coefficients.
    m <- diag(n)
    m[upper.tri(m)] <- x
    m[lower.tri(m)] <- t(m)[lower.tri(m)]
    low <- min(eigen(m,symmetric=TRUE,only.values=TRUE)$values)
    # Spectral norm of rounding error is bounded by its maximum absolute row sum.
    bound <- (n-1)*max(a$hi-x)
    status <- if (low>=-1e-12) "Verified" else if (low>= -bound-1e-12) "Uncheckable" else "Worth clarifying"
    msg <- switch(status, Verified="The printed correlations are jointly feasible.",
                  Uncheckable="Rounding could matter. Request unrounded entries.",
                  "Check pairwise samples, missingness, order and model before interpreting this result.")
    return(result(status,paste0(n," variables. Smallest eigenvalue ",show_num(low),". ",msg)))
  }
  arity <- c(t=2,f=3,chisq=2,z=1,wald=2,pearson=2,pearson_greater=2,pearson_less=2,
             p_compare=1,percent=2,shared=1,product=2,delta=2,attenuation=2,alpha=2,
             waldci=2,orci=2,odds=1,rmsea_ml=3,cfi_ml=4,disattenuate=3)
  if (!(method %in% names(arity)) || length(x)!=arity[[method]]) stop("Check method or input count: ",method)
  fixed <- switch(method, t=2, f=2:3, chisq=2, pearson=,pearson_greater=,pearson_less=2,
                  percent=1:2, alpha=1, rmsea_ml=2:3, cfi_ml=c(2,4), integer())
  stopifnot(integers(x[fixed]))
  if (method!="percent") stopifnot(all(x[fixed]>0))
  a$lo[fixed] <- a$hi[fixed] <- x[fixed]
  if (method %in% c("f","chisq","rmsea_ml","cfi_ml")) {
    stopifnot(x[1]>=0)
    a$lo[1] <- max(0,a$lo[1])
  }
  if (method %in% c("wald","waldci","orci")) stopifnot(a$lo[2]>0)
  if (method=="percent") stopifnot(x[2]>0,x[1]<=x[2])
  if (method=="shared") {
    stopifnot(abs(x)<=1)
    a$lo <- max(-1,a$lo); a$hi <- min(1,a$hi)
  }
  if (method=="p_compare") {
    stopifnot(x>=0,x<=1)
    return(p_check(x,pmax(0,pmin(1,c(a$lo,a$hi))),reported,alpha,comparison=TRUE))
  }
  if (startsWith(method,"pearson")) {
    stopifnot(x[2]>2,abs(x[1])<=1)
    a$lo[1] <- max(-1,a$lo[1]); a$hi[1] <- min(1,a$hi[1])
  }
  if (method=="attenuation") stopifnot(a$lo[1]*a$hi[1]>0)
  if (method=="alpha") {
    stopifnot(x[1]>1,x[2]<=1,a$lo[2] > -1/(x[1]-1))
    a$hi[2] <- min(1,a$hi[2])
  }
  if (method=="disattenuate") stopifnot(abs(x[1])<=1,all(a$lo[2:3]>0), all(x[2:3]<=1))
  if (method=="rmsea_ml") stopifnot(x[3]>1)
  if (method=="cfi_ml") stopifnot(a$lo[3]>x[4])
  evaluate <- function(v) {
    u <- v[1]; w <- v[2]
    if (startsWith(method,"pearson")) {
      stat <- u*sqrt((w-2)/(1-u^2))
      return(switch(method,pearson=2*pt(-abs(stat),w-2),
                    pearson_greater=pt(stat,w-2,lower.tail=FALSE),pearson_less=pt(stat,w-2)))
    }
    switch(method,
      t=2*pt(-abs(u),w), f=pf(u,w,v[3],lower.tail=FALSE),
      chisq=pchisq(u,w,lower.tail=FALSE), z=2*pnorm(-abs(u)), wald=2*pnorm(-abs(u/w)),
      percent=100*u/w, shared=100*u^2, product=u*w, delta=u-w, attenuation=100*(1-w/u),
      alpha=u*w/(1+(u-1)*w), disattenuate=u/sqrt(w*v[3]), odds=exp(u),
      waldci=u+c(-1,1)*qnorm(.975)*w, orci=exp(u+c(-1,1)*qnorm(.975)*w),
      rmsea_ml=sqrt(max(0,u-w)/(w*(v[3]-1))),
      cfi_ml=1-max(0,u-w)/max(u-w,v[3]-v[4]))
  }
  # Evaluate rounding extrema. Two-sided p also has a maximum at zero.
  limits <- Map(function(l,h) unique(c(l,h,if(l<0 && h>0) 0)),a$lo,a$hi)
  endpoints <- expand.grid(limits,KEEP.OUT.ATTRS=FALSE)
  spans <- apply(endpoints,1,evaluate)
  estimate <- evaluate(x)
  stopifnot(all(is.finite(c(estimate,spans))))
  if (method %in% c("t","f","chisq","z","wald") || startsWith(method,"pearson"))
    return(p_check(estimate,spans,reported,alpha))
  y <- numbers(reported)
  stopifnot(length(estimate)==length(y$v))
  exact <- all(estimate>=y$lo-1e-12 & estimate<=y$hi+1e-12)
  if (length(estimate)==2) {
    stopifnot(y$v[1]<=y$v[2])
    if (method=="orci") {
      stopifnot(y$lo[1]>0)
      y$lo <- log(y$lo); y$hi <- log(y$hi)
    }
    # One shared centre and one shared positive half-width must fit BOTH endpoints.
    l <- y$lo[1]; L <- y$hi[1]; h <- y$lo[2]; H <- y$hi[2]
    min_width <- max(qnorm(.975)*a$lo[2],a$lo[1]-L,h-a$hi[1],(h-L)/2)
    max_width <- min(qnorm(.975)*a$hi[2],a$hi[1]-l,H-a$lo[1],(H-l)/2)
    possible <- min_width<=max_width+1e-12
  } else {
    possible <- min(spans)<=y$hi+1e-12 && max(spans)>=y$lo-1e-12
  }
  status <- if(exact) "Verified" else if(possible) "Explained" else "Worth clarifying"
  extra <- switch(status,Verified="", Explained=" Printed precision can explain the difference.",
                  " Check the scale, model, sample and calculation.")
  result(status,paste0("Recalculated ",paste(show_num(estimate),collapse=" to "),
                       if(method %in% c("percent","shared","attenuation")) "%" else "",".",extra))
}

# The last column is an optional comparison threshold. It never changes the claim score.
run_checks <- function(input,output) {
  fields <- c("paper","page","source","method","values","reported","note")
  if (!l10n_info()[["UTF-8"]]) stop("Run with a UTF-8 locale to preserve source text.")
  rows <- read.table(input,header=TRUE,sep="|",quote="",comment.char="",check.names=FALSE,
                     na.strings=NULL,colClasses="character",fileEncoding="UTF-8",strip.white=TRUE)
  if (!identical(names(rows),fields) && !identical(names(rows),c(fields,"alpha")))
    stop("Invalid header. See the Journal instructions.")
  if (!"alpha" %in% names(rows)) rows$alpha <- ".05"
  stopifnot(nrow(rows)>0,!anyDuplicated(rows),all(grepl("^P[0-9]+$",rows$paper)),
            all(as.numeric(rows$alpha)>0 & as.numeric(rows$alpha)<1),
            !any(grepl("[\t\r\n]",unlist(rows))),all(nzchar(unlist(rows))))
  checks <- lapply(seq_len(nrow(rows)),function(i) {
    z <- rows[i,]
    tryCatch(check_row(z$method,z$values,z$reported,as.numeric(z$alpha)),
             error=function(err) stop("Row ",i+1," (",z$paper,"): ",err$message))
  })
  out <- cbind(rows,do.call(rbind,checks))
  if(file.exists(output)) stop("Choose a fresh output file")
  write.table(out,file=output,quote=FALSE,row.names=FALSE,sep="\t",fileEncoding="UTF-8")
  print(table(out$status))
}

if (sys.nframe()==0) {
  args <- commandArgs(trailingOnly=TRUE)
  if(length(args)!=2) stop("Usage: Rscript stat_checks.R input.psv statistics.tsv")
  run_checks(args[1],args[2])
}
