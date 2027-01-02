# Makes the small tables in docs/examples/data. Run: Rscript tools/make_data.R
#
# Three sources, named in docs/examples/data/SOURCES.txt:
# 1. pharmaverseadam (Apache 2.0) and the files of PHUSE (MIT): the CDISC pilot study.
# 2. Data sets that come with R: lung cancer, chicks, births. Penguins need R 4.5 or newer.
#    The vaccine trials need the package metadat.
# 3. Made-up patients and players, from the code below, with a fixed seed.
suppressPackageStartupMessages({
  library(pharmaverseadam)
  library(pharmaversesdtm)
})
into <- "docs/examples/data"
save <- function(data, name) {
  data <- as.data.frame(data)
  number <- vapply(data, is.double, NA)
  data[number] <- lapply(data[number], function(x) as.numeric(signif(x, 8)))
  file <- file.path(into, paste0(name, ".csv"))
  write.csv(data, file, row.names = FALSE, na = "")
  cat(sprintf("%-14s %5d rows\n", name, nrow(data)))
}
arm <- function(x) sub("Xanomeline ", "", x)
# "NASAL CONGESTION" is "Nasal congestion". Not for codes such as "MILD".
words <- function(x) ifelse(is.na(x), NA, paste0(substr(x, 1, 1), tolower(substring(x, 2))))

# ---- 1. the public CDISC pilot study

people <- subset(adsl, SAFFL == "Y")
start <- function(test) {
  rows <- subset(advs, PARAMCD == test & !is.na(ABLFL) & ABLFL == "Y" & is.na(DTYPE))
  round(rows$AVAL[match(people$USUBJID, rows$USUBJID)], 1)
}
reason <- subset(ds, DSCAT == "DISPOSITION EVENT")
races <- c(
  WHITE = "White", "BLACK OR AFRICAN AMERICAN" = "Black or African American",
  "AMERICAN INDIAN OR ALASKA NATIVE" = "American Indian or Alaska Native"
)
people <- transform(
  people,
  TRT01AN = match(arm(TRT01A), c("Placebo", "Low Dose", "High Dose")),
  RACE = unname(races[RACE]),
  ETHNIC = ifelse(grepl("^NOT", ETHNIC), "Not Hispanic or Latino", "Hispanic or Latino"),
  HEIGHTBL = start("HEIGHT"), WEIGHTBL = start("WEIGHT"),
  DCSREAS = words(reason$DSDECOD[match(USUBJID, reason$USUBJID)])
)
people$BMIBL <- round(people$WEIGHTBL / (people$HEIGHTBL / 100)^2, 1)
people$DCSREAS[people$EOSSTT == "COMPLETED"] <- NA
# The efficacy population and its main score are in the first version of the study.
pilot <- function(name) {
  as.data.frame(haven::read_xpt(paste0(
    "https://github.com/phuse-org/phuse-scripts/raw/master/data/adam/cdiscpilot01/",
    name, ".xpt"
  )))
}
first <- pilot("adsl")
people$EFFFL <- first$EFFFL[match(people$USUBJID, first$USUBJID)]
people$COUNTRY <- "United States"
people$RANDFL <- ifelse(is.na(people$RANDDT), "N", "Y")
people$DTHCAUS <- words(people$DTHCAUS)
save(people[c(
  "USUBJID", "TRT01P", "TRT01A", "TRT01AN", "AGE", "AGEGR1", "SEX", "RACE", "ETHNIC",
  "HEIGHTBL", "WEIGHTBL", "BMIBL", "SAFFL", "EFFFL", "TRTDURD", "EOSSTT", "DCSREAS", "DTHFL",
  "COUNTRY", "SITEID", "RANDFL", "DTHCAUS", "LDDTHELD"
)], "adsl")

# Everybody who was screened, also those who were never randomized.
screened <- pharmaverseadam::adsl
screened$RANDDT <- as.character(screened$RANDDT)
screened$DCSREAS <- people$DCSREAS[match(screened$USUBJID, people$USUBJID)]
save(screened[c("USUBJID", "SITEID", "RANDDT", "EOSSTT", "DCSREAS")], "adscreen")

of_people <- function(data) subset(data, USUBJID %in% people$USUBJID)
adae$AEBODSYS <- words(adae$AEBODSYS)
adae$AEDECOD <- words(adae$AEDECOD)
adae$AEDECOD <- sub("gram st ", "gram ST ", sub("gram t ", "gram T ", adae$AEDECOD))
adae$AEDECOD <- sub("parkinson-white", "Parkinson-White", adae$AEDECOD)
save(of_people(adae)[c(
  "USUBJID", "AEBODSYS", "AEDECOD", "AESEV", "AESER", "AEREL", "AEOUT", "ASTDY",
  "AENDY", "TRTEMFL"
)], "adae")
medicine <- subset(of_people(adcm), CMDECOD != "UNCODED")
medicine$CMCLAS <- sub(", excl.", "", words(medicine$CMCLAS), fixed = TRUE)
medicine$CMDECOD <- words(medicine$CMDECOD)
save(unique(medicine[c("USUBJID", "CMCLAS", "CMDECOD")]), "adcm")
# The disease of the study itself has no code, so it is not in this table.
history <- subset(of_people(admh), !is.na(MHDECOD))
history$MHBODSYS <- sub("(incl ", "(including ", words(history$MHBODSYS), fixed = TRUE)
history$MHDECOD <- words(history$MHDECOD)
save(unique(history[c("USUBJID", "MHBODSYS", "MHDECOD")]), "admh")

visits <- c("Baseline", "Week 8", "Week 16", "Week 24")
lab <- subset(
  of_people(adlb),
  PARAMCD %in% c("ALT", "BILI", "CREAT", "CA", "POTAS") & AVISIT %in% visits & is.na(DTYPE)
)
lab$AVISITN <- match(lab$AVISIT, visits)
lab$PARAMCD[lab$PARAMCD == "POTAS"] <- "K"
save(lab[c(
  "USUBJID", "PARAMCD", "PARAM", "AVISIT", "AVISITN", "AVAL", "BASE", "CHG", "BNRIND", "ANRIND",
  "ANRHI", "ADY"
)], "adlb")
# Four liver tests, every value after the first day of treatment, with its grade.
hepatic <- subset(
  of_people(adlb),
  PARAMCD %in% c("ALT", "AST", "ALKPH", "BILI") & ADY > 1 & is.na(DTYPE) & !is.na(AVAL)
)
save(hepatic[c("USUBJID", "PARAMCD", "PARAM", "ADY", "AVAL", "ANRHI", "R2ANRHI", "ATOXGR")], "adlbhy")

# The worst grade of each test after the first day, beside the grade at the start. A grade
# below 0 is one for a low value, so the sign is left out.
tests <- c("WBC", "LYMPH", "PLAT", "ALT", "AST", "ALKPH", "BILI", "GGT", "SODIUM", "CA")
graded <- subset(
  of_people(adlb),
  PARAMCD %in% tests & ADY > 1 & is.na(DTYPE) & !is.na(ATOXGR) & !is.na(BTOXGR)
)
graded$ATOXGR <- abs(as.integer(graded$ATOXGR))
graded$BTOXGR <- abs(as.integer(graded$BTOXGR))
graded <- graded[order(match(graded$PARAMCD, tests), graded$USUBJID, -graded$ATOXGR), ]
graded <- graded[!duplicated(graded[c("USUBJID", "PARAMCD")]), ]
save(graded[c("USUBJID", "PARAMCD", "PARAM", "BTOXGR", "ATOXGR")], "adlbgr")

vital <- subset(
  of_people(advs),
  PARAMCD %in% c("SYSBP", "DIABP", "PULSE") & AVISIT %in% visits & DTYPE == "AVERAGE"
)
vital$AVISITN <- match(vital$AVISIT, visits)
vital$BASE <- with(
  subset(vital, AVISIT == "Baseline"),
  AVAL[match(paste(vital$USUBJID, vital$PARAMCD), paste(USUBJID, PARAMCD))]
)
vital$CHG <- ifelse(vital$AVISIT == "Baseline", NA, vital$AVAL - vital$BASE)
save(vital[c("USUBJID", "PARAMCD", "PARAM", "AVISIT", "AVISITN", "AVAL", "BASE", "CHG")], "advs")

score <- subset(
  of_people(pilot("adqsadas")), PARAMCD == "ACTOT" & ANL01FL == "Y" & EFFFL == "Y"
)
score$PARAM <- "ADAS-Cog (11)"
score$AVISITN <- match(score$AVISIT, visits)
score$SITEGR1 <- paste("Site", score$SITEGR1)
save(score[c(
  "USUBJID", "PARAMCD", "PARAM", "AVISIT", "AVISITN", "AVAL", "BASE", "CHG", "SITEGR1"
)], "adqs")

# One row for each subject and visit. LOCF: no questionnaire, the value of the last visit stands there.
score$DONE <- ifelse(is.na(score$DTYPE) | score$DTYPE == "", "Y", "N")
save(score[c("USUBJID", "AVISIT", "AVISITN", "DONE")], "adcoa")

# The files give both doses the same drug levels: they were made for 54 mg, but the high dose
# is 81 mg. So the levels of the high dose are 1.5 times those of the file. Times stay.
more <- function(data) ifelse(arm(data$TRT01A) == "High Dose", 81 / 54, 1)
drug <- subset(adpp, PARAMCD %in% c("AUCLST", "CMAX", "TMAX", "LAMZHL") & PPSPEC == "PLASMA")
names <- c(
  AUCLST = "AUC to the last value (h*ug/mL)", CMAX = "Cmax (ug/mL)",
  TMAX = "Tmax (h)", LAMZHL = "Half-life (h)"
)
drug$PARAM <- names[drug$PARAMCD]
drug$AVAL <- drug$AVAL * ifelse(drug$PARAMCD %in% c("AUCLST", "CMAX"), more(drug), 1)
save(drug[c("USUBJID", "PARAMCD", "PARAM", "AVAL")], "adpp")

level <- subset(
  of_people(adpc),
  PARAMCD == "XAN" & PCSPEC == "PLASMA" & AVISIT == "Day 1" & NFRLT <= 16 & is.na(DTYPE)
)
level$HOUR <- round(level$NFRLT, 2)
level$AVAL <- level$AVAL * more(level)
level$AVALC <- ifelse(startsWith(level$PCSTRESC, "<"), "<BLQ", "")
save(level[c("USUBJID", "HOUR", "AVAL", "AVALC")], "adpc")

# The same study as SDTM. The values stay as they are in the file.
known <- function(data, columns) as.data.frame(data)[columns]
save(known(dm, c("USUBJID", "RFXSTDTC", "AGE", "SEX", "RACE", "ARMCD", "ARM", "ACTARMCD", "ACTARM")), "dm")
save(known(ae, c("USUBJID", "AESEQ", "AEBODSYS", "AEDECOD", "AESEV", "AESER", "AESTDY")), "ae")
save(known(suppae, c("USUBJID", "RDOMAIN", "IDVAR", "IDVARVAL", "QNAM", "QVAL")), "suppae")
save(known(ds, c("USUBJID", "DSSEQ", "DSCAT", "DSDECOD")), "ds")
standing <- subset(vs, VSTESTCD %in% c("SYSBP", "DIABP") & VSTPTNUM == 817 & !is.na(VSSTRESN))
save(known(standing, c(
  "USUBJID", "VSTESTCD", "VSTEST", "VSSTRESN", "VSSTRESU", "VSBLFL", "VISITNUM", "VISIT"
)), "vs")

# ---- 2. data sets of R

lung <- survival::lung
save(data.frame(
  patient = seq_len(nrow(lung)), sex = c("Men", "Women")[lung$sex], age = lung$age,
  ecog = lung$ph.ecog, weight_loss = lung$wt.loss, meal_calories = lung$meal.cal,
  days = lung$time, died = lung$status - 1
), "lung")
chicks <- as.data.frame(ChickWeight)
save(data.frame(
  chick = as.integer(as.character(chicks$Chick)), diet = paste("Diet", chicks$Diet),
  day = chicks$Time, weight = chicks$weight
), "chicks")
births <- MASS::birthwt
save(data.frame(
  mother = seq_len(nrow(births)), low_weight = c("no", "yes")[births$low + 1],
  age = births$age, mother_weight = births$lwt, smokes = c("no", "yes")[births$smoke + 1],
  race = c("White", "Black", "Other")[births$race], birth_weight = births$bwt
), "births")

liver <- survival::pbc[1:312, ]
save(data.frame(
  patient = liver$id, treatment = c("Drug", "Placebo")[liver$trt],
  age = round(liver$age), sex = c(m = "Men", f = "Women")[as.character(liver$sex)],
  stage = liver$stage, bilirubin = liver$bili, albumin = liver$albumin,
  cholesterol = liver$chol, copper = liver$copper, triglycerides = liver$trig,
  platelets = liver$platelet, days = liver$time,
  outcome = c("alive", "transplant", "died")[liver$status + 1]
), "liver")
save(data.frame(
  animal = seq_len(nrow(ToothGrowth)),
  given_as = c(OJ = "Orange juice", VC = "Vitamin C")[as.character(ToothGrowth$supp)],
  dose = ToothGrowth$dose, length = ToothGrowth$len
), "teeth")
birds <- datasets::penguins
save(data.frame(
  species = birds$species, island = birds$island,
  sex = c(female = "Female", male = "Male")[as.character(birds$sex)],
  bill_length = birds$bill_len, bill_depth = birds$bill_dep,
  flipper_length = birds$flipper_len, body_mass = birds$body_mass
), "penguins")
girls <- MASS::anorexia
save(data.frame(
  patient = seq_len(nrow(girls)),
  therapy = c(CBT = "Cognitive", Cont = "Usual care", FT = "Family")[as.character(girls$Treat)],
  before = girls$Prewt, after = girls$Postwt
), "anorexia")
trials <- metadat::dat.bcg[order(metadat::dat.bcg$year), ]
save(data.frame(
  study = sub(" et al", " and others", sub(" & ", " and ", trials$author)), year = trials$year,
  sick_vaccine = trials$tpos, n_vaccine = trials$tpos + trials$tneg,
  sick_control = trials$cpos, n_control = trials$cpos + trials$cneg
), "vaccine")

# ---- 3. made up: a cancer trial

set.seed(20261229)
n <- 160
drug_arm <- rep(c("Chemotherapy", "New drug"), n / 2)
new <- drug_arm == "New drug"
id <- sprintf("C-%03d", seq_len(n))
stage <- sample(c("III", "IV"), n, TRUE, c(.4, .6))
cancer <- data.frame(
  USUBJID = id, TRT01P = drug_arm, TRT01A = drug_arm, AGE = pmin(84, pmax(34, round(rnorm(n, 63, 9)))),
  SEX = sample(c("F", "M"), n, TRUE), ECOG = sample(0:2, n, TRUE, c(.45, .42, .13)),
  STAGE = stage, ITTFL = "Y", SAFFL = "Y"
)
draw <- runif(n)
response <- ifelse(
  new,
  as.character(cut(draw, c(0, .10, .44, .74, .95, 1), c("CR", "PR", "SD", "PD", "NE"))),
  as.character(cut(draw, c(0, .03, .22, .56, .94, 1), c("CR", "PR", "SD", "PD", "NE")))
)
cancer$BOR <- response
low <- c(CR = -100, PR = -88, SD = -29, PD = -12, NE = NA)[response]
high <- c(CR = -100, PR = -31, SD = 18, PD = 72, NE = NA)[response]
cancer$BESTCHG <- round(low + (high - low) * runif(n), 1)
risk <- exp(-0.55 * new + 0.45 * (stage == "IV") + 0.3 * cancer$ECOG)
slow <- c(CR = .35, PR = .55, SD = .9, PD = 1.9, NE = 1.3)[response]
grow <- rexp(n, .085 * risk * slow) + 1.2
dead <- grow + rexp(n, .055 * risk) + .5
seen <- runif(n, 9, 32)
months <- function(x) round(x, 1)
last <- pmin(dead, seen)
cancer$TRTDURM <- months(pmin(grow * runif(n, .8, 1), last))
cancer$EOTSTT <- ifelse(cancer$TRTDURM >= months(last) - .1 & dead > seen, "ONGOING", "STOPPED")
cancer$DTHMONTH <- ifelse(dead <= seen, months(dead), NA)
save(cancer, "cancer_adsl")
event <- function(name, text, when) {
  data.frame(
    USUBJID = id, PARAMCD = name, PARAM = text,
    AVAL = pmax(.1, months(pmin(when, seen))), CNSR = as.integer(when > seen)
  )
}
save(rbind(
  event("OS", "Overall survival (months)", dead),
  event("PFS", "Survival without progression (months)", pmin(grow, dead))
), "cancer_adtte")

scans <- do.call(rbind, lapply(which(!is.na(cancer$BESTCHG)), function(i) {
  at <- seq(2, min(12, max(2, floor(last[i] / 2) * 2)), 2)
  best <- cancer$BESTCHG[i]
  turn <- which.min(abs(at - runif(1, 2, 8)))
  way <- if (best < 0) c(best * seq_len(turn) / turn, best + cumsum(runif(length(at) - turn, 2, 14))) else best + (seq_along(at) - 1) * runif(1, 4, 11)
  data.frame(
    USUBJID = id[i], MONTH = c(0, at), PCHG = round(c(0, way), 1), AVALC = response[i],
    TRT01P = drug_arm[i]
  )
}))
save(scans, "cancer_adtr")
answer <- which(response %in% c("CR", "PR"))
first <- months(pmin(2 + 2 * rbinom(length(answer), 2, .4), pmax(cancer$TRTDURM[answer] * .6, .5)))
save(data.frame(
  USUBJID = id[answer], AVALC = response[answer], STARTM = first,
  ENDM = pmax(first + .5, months(pmin(grow[answer], last[answer])))
), "cancer_adrs")

# ---- 3. made up: injuries in three sports

players <- data.frame(
  player = seq_len(240), sport = rep(c("Football", "Handball", "Basketball"), each = 80),
  sex = sample(c("Women", "Men"), 240, TRUE), age = round(rnorm(240, 23, 3.6)),
  hours = round(rnorm(240, 210, 45))
)
save(players, "players")
count <- rpois(240, players$hours / 1000 * rep(c(4.6, 5.4, 3.3), each = 80))
places <- list(
  Football = c(Knee = .27, Ankle = .30, Thigh = .29, Shoulder = .04, Hand = .03, Head = .07),
  Handball = c(Knee = .26, Ankle = .22, Thigh = .09, Shoulder = .23, Hand = .15, Head = .05),
  Basketball = c(Knee = .23, Ankle = .42, Thigh = .07, Shoulder = .07, Hand = .16, Head = .05)
)
who <- rep(players$player, count)
injuries <- data.frame(
  player = who,
  body_part = vapply(who, function(i) {
    p <- places[[players$sport[i]]]
    sample(names(p), 1, prob = p)
  }, ""),
  days_lost = pmax(1, round(rlnorm(length(who), 2, .95)))
)
injuries$severity <- as.character(cut(injuries$days_lost, c(0, 7, 28, Inf), c("Mild", "Moderate", "Severe")))
save(injuries, "injuries")

# ---- 3. made up: for people of the pilot study, what its files do not have

set.seed(20261230)
kinds <- data.frame(
  DVCAT = c("Eligibility", "Eligibility", "Study conduct", "Study conduct", "Study conduct"),
  DVTERM = c(
    "Inclusion criterion not met", "Exclusion criterion met", "Visit outside the window",
    "Medication that is not allowed", "Wrong dose taken"
  ),
  chance = c(.04, .03, .12, .06, .03)
)
deviations <- do.call(rbind, lapply(seq_len(nrow(kinds)), function(i) {
  who <- people$USUBJID[runif(nrow(people)) < kinds$chance[i]]
  # A visit can be late more than once.
  if (kinds$DVTERM[i] == "Visit outside the window") who <- rep(who, 1 + rbinom(length(who), 1, .3))
  data.frame(USUBJID = who, kinds[rep(i, length(who)), c("DVCAT", "DVTERM")])
}))
save(deviations[order(deviations$USUBJID), ], "addv")

# In the study, the QTcF of nearly everybody is longer than 500 ms, which no table can show.
heart <- subset(vital, PARAMCD == "PULSE")[c("USUBJID", "AVISIT", "AVISITN")]
heart <- heart[order(heart$USUBJID, heart$AVISITN), ]
dose <- people$TRT01AN[match(heart$USUBJID, people$USUBJID)]
usual <- setNames(rnorm(nrow(people), 418, 16), people$USUBJID)
later <- heart$AVISITN > 1
heart$PARAMCD <- "QTCF"
heart$PARAM <- "QTcF (ms)"
heart$AVAL <- round(
  usual[heart$USUBJID] + rnorm(nrow(heart), 0, 11) + later * c(0, 3, 6)[dose] +
    later * rbinom(nrow(heart), 1, .03) * runif(nrow(heart), 25, 60)
)
start <- subset(heart, AVISITN == 1)
heart$BASE <- start$AVAL[match(heart$USUBJID, start$USUBJID)]
heart$CHG <- ifelse(later, heart$AVAL - heart$BASE, NA)
save(heart[c("USUBJID", "PARAMCD", "PARAM", "AVISIT", "AVISITN", "AVAL", "BASE", "CHG")], "adeg")

# What the doctor says about the ECG of each visit. Own seed: the tables above stay as they are.
set.seed(20261229)
finding <- c("Normal", "Abnormal, not clinically significant", "Abnormal, clinically significant")
visits <- heart[c("USUBJID", "AVISIT", "AVISITN")]
usual <- setNames(rnorm(nrow(people)), people$USUBJID)
visits$grade <- findInterval(
  usual[visits$USUBJID] + rnorm(nrow(visits), 0, .7) +
    (visits$AVISITN > 1) * c(0, .1, .2)[people$TRT01AN[match(visits$USUBJID, people$USUBJID)]],
  c(.7, 2.4)
)
first <- subset(visits, AVISITN == 1)
worst <- aggregate(grade ~ USUBJID, subset(visits, AVISITN > 1), max)
worst <- data.frame(USUBJID = worst$USUBJID, AVISIT = "Worst on treatment", AVISITN = 99, grade = worst$grade)
visits <- rbind(visits, worst)
visits <- visits[order(visits$USUBJID, visits$AVISITN), ]
step <- sign(visits$grade - first$grade[match(visits$USUBJID, first$USUBJID)])
visits$AVALC <- finding[visits$grade + 1]
visits$CHGCAT <- ifelse(visits$AVISITN > 1, c("Better", "No change", "Worse")[step + 2], NA)
save(visits[c("USUBJID", "AVISIT", "AVISITN", "AVALC", "CHGCAT")], "adegint")

# A crossover trial of two formulations of a drug. Own seed, as above.
set.seed(20261230)
who <- data.frame(SUBJECT = sprintf("S%02d", 1:24), SEQUENCE = rep(c("RT", "TR"), 12))
usual <- rnorm(24, 0, .30)
crossover <- do.call(rbind, lapply(1:2, function(period) {
  drug <- ifelse(substr(who$SEQUENCE, period, period) == "T", "Test", "Reference")
  size <- usual + rnorm(24, 0, .12) + .04 * (drug == "Test") + .03 * (period == 2)
  data.frame(
    who, PERIOD = period, TREATMENT = drug,
    AUC = round(exp(log(850) + size), 1), CMAX = round(exp(log(96) + size + rnorm(24, 0, .10)), 1)
  )
}))
save(crossover[order(crossover$SUBJECT, crossover$PERIOD), ], "crossover")

# Two doses of a drug, 24 hours apart, as a capsule or a tablet. Own seed, as above.
set.seed(20270101)
twodoses <- do.call(rbind, lapply(1:24, function(i) {
  form <- c("Capsule", "Tablet")[i %% 2 + 1]
  hour <- c(0, .5, 1, 2, 4, 8, 12, 24, 24.5, 25, 26, 28, 32, 36, 48)
  enter <- if (form == "Tablet") 1.4 else .5
  after <- function(h) ifelse(h > 0, exp(-.13 * h) - exp(-enter * h), 0)
  level <- exp(rnorm(1, log(70), .2)) * (after(hour) + after(hour - 24))
  data.frame(
    SUBJECT = sprintf("S%02d", i), FORM = form, HOUR = hour,
    CLOCK = format(as.POSIXct("2024-03-04 08:00", tz = "UTC") + 3600 * hour, "%Y-%m-%d %H:%M"),
    LEVEL = signif(level * exp(rnorm(15, 0, .08)), 3)
  )
}))
save(twodoses, "twodoses")

# ---- 3. made up: the cancer trial, adverse events and doses. Own seeds from here on.

set.seed(20261231)
terms <- read.table(text = "
AEBODSYS|AEDECOD|share|new|serious|cat
Blood and lymphatic system disorders|Anaemia|.24|1|.10|
Blood and lymphatic system disorders|Neutropenia|.26|.7|.18|
Blood and lymphatic system disorders|Thrombocytopenia|.14|.8|.08|
Gastrointestinal disorders|Colitis|.03|2.6|.45|Immune-mediated
Gastrointestinal disorders|Diarrhoea|.20|1.4|.08|
Gastrointestinal disorders|Nausea|.30|.7|.02|
Gastrointestinal disorders|Vomiting|.18|.7|.05|
General disorders and administration site conditions|Fatigue|.31|1|.02|
General disorders and administration site conditions|Pyrexia|.12|1.4|.12|
Infections and infestations|Pneumonia|.09|1.2|.60|
Infections and infestations|Urinary tract infection|.08|1|.12|
Investigations|Alanine aminotransferase increased|.10|1.8|.12|Immune-mediated
Respiratory, thoracic and mediastinal disorders|Dyspnoea|.13|1|.20|
Respiratory, thoracic and mediastinal disorders|Pneumonitis|.03|3|.55|Immune-mediated
Skin and subcutaneous tissue disorders|Pruritus|.09|2|0|
Skin and subcutaneous tissue disorders|Rash|.12|2.2|.03|Immune-mediated
", sep = "|", header = TRUE, strip.white = TRUE)
actions <- c("Dose not changed", "Dose reduced", "Drug interrupted", "Drug withdrawn")
sick <- do.call(rbind, lapply(seq_len(nrow(cancer)), function(i) {
  p <- terms$share * ifelse(new[i], terms$new, 1)
  times <- ifelse(runif(nrow(terms)) < p, 1 + rbinom(nrow(terms), 2, .25), 0)
  k <- rep(seq_len(nrow(terms)), times)
  if (!length(k)) return(NULL)
  serious <- runif(length(k)) < terms$serious[k]
  grade <- ifelse(serious, sample(3:4, length(k), TRUE, c(.75, .25)), sample(1:3, length(k), TRUE, c(.58, .34, .08)))
  day <- pmin(1 + floor(rexp(length(k), 1 / 60)), floor(cancer$TRTDURM[i] * 30.4) + 1)
  acts <- vapply(grade, function(g) sample(actions, 1, prob = list(
    c(.97, .01, .02, 0), c(.82, .06, .10, .02), c(.38, .20, .27, .15), c(.12, .20, .28, .40)
  )[[g]]), "")
  days <- 1 + rgeom(length(k), 1 / (8 + 6 * grade))
  data.frame(
    USUBJID = id[i], terms[k, c("AEBODSYS", "AEDECOD")], AETOXGR = grade,
    AESER = ifelse(serious, "Y", "N"), AEREL = ifelse(runif(length(k)) < .55, "Y", "N"),
    AEACN = acts, AEOUT = sample(
      c("Recovered", "Recovering", "Recovered with sequelae", "Not recovered"), length(k), TRUE,
      c(.76, .08, .03, .13)
    ),
    ASTDY = day, AENDY = day + days, MEDATT = ifelse(serious | runif(length(k)) < .15, "Y", "N"),
    AESI = ifelse(terms$cat[k] == "", NA, terms$cat[k])
  )
}))
# A few serious events of patients who died are the cause of death. The day is the day of death.
fatal <- which(sick$AESER == "Y" & sick$AETOXGR == 4 & sick$USUBJID %in% id[!is.na(cancer$DTHMONTH)])
fatal <- fatal[!duplicated(sick$USUBJID[fatal])]
fatal <- fatal[runif(length(fatal)) < .5]
sick$AETOXGR[fatal] <- 5
sick$AEOUT[fatal] <- "Fatal"
sick$AEACN[fatal] <- "Not applicable"
sick$AENDY[fatal] <- floor(cancer$DTHMONTH[match(sick$USUBJID[fatal], id)] * 30.4)
sick$ASTDY[fatal] <- pmax(1, sick$AENDY[fatal] - 6)
sick$AENDY[sick$AEOUT %in% c("Not recovered", "Recovering")] <- NA
save(sick[order(sick$USUBJID, sick$ASTDY), ], "cancer_adae")

set.seed(20270101)
changes <- c("None", "Delayed", "Missed", "Interrupted", "Reduced")
why <- c("Adverse event", "Not compliant", "Scheduling conflict", "Other")
infusions <- do.call(rbind, lapply(seq_len(nrow(cancer)), function(i) {
  cycles <- min(12, floor(cancer$TRTDURM[i] * 30.4 / 21) + 1)
  what <- sample(changes, cycles, TRUE, c(.78, .09, .03, .04, .06))
  what[1] <- "None"
  part <- pmax(50, 100 - 25 * cumsum(what == "Reduced")) / 100
  data.frame(
    USUBJID = id[i], CYCLE = seq_len(cycles), PLANNED = 200,
    DOSE = ifelse(what == "Missed", 0, 200 * part * ifelse(what == "Interrupted", .5, 1)),
    CHANGE = what, DELAY = ifelse(what == "Delayed", sample(1:28, cycles, TRUE), NA),
    REASON = ifelse(what == "None", NA, sample(why, cycles, TRUE, c(.55, .12, .20, .13)))
  )
}))
save(infusions, "cancer_adex")

# ---- 3. made up: a vaccine trial with a diary

set.seed(20270102)
n <- 120
shots <- data.frame(
  USUBJID = sprintf("V-%03d", seq_len(n)), TRT01A = rep(c("Vaccine", "Placebo"), n / 2),
  AGE = sample(18:84, n, TRUE), SEX = sample(c("F", "M"), n, TRUE)
)
save(shots, "vax_adsl")
real <- shots$TRT01A == "Vaccine"
yes <- function(p) ifelse(runif(length(p)) < p, "Y", "N")
given <- do.call(rbind, lapply(1:2, function(k) {
  who <- if (k == 1) seq_len(n) else sort(sample(n, 109))
  here <- real[who]
  data.frame(
    USUBJID = shots$USUBJID[who], DOSE = paste("Dose", k), DOSEID = paste0(shots$USUBJID[who], "-", k),
    DIARY = yes(ifelse(here, .95, .93)), SITEFL = yes(ifelse(here, .16, .05)),
    SYSTFL = yes(ifelse(here, .14, .10)), FEVERMED = yes(ifelse(here, .30, .10)),
    PREVENT = yes(rep(.08, length(who))), ANTIBIO = yes(rep(.03, length(who)))
  )
}))
save(given, "vax_doses")
chance <- c(Pain = .72, Redness = .30, Swelling = .24, Fatigue = .46, Headache = .40, Fever = .20)
staff <- c("Device problem", "Forgot the entry", "Reaction became worse later", "Other")
pages <- subset(given, DIARY == "Y")
diary <- do.call(rbind, lapply(seq_len(nrow(pages)), function(i) {
  here <- shots$TRT01A[match(pages$USUBJID[i], shots$USUBJID)] == "Vaccine"
  do.call(rbind, lapply(names(chance), function(event) {
    has <- runif(1) < chance[[event]] * ifelse(here, 1, .32)
    top <- if (has) sample(1:3, 1, prob = c(.62, .30, .08)) else 0
    first <- sample(1:3, 1)
    last <- first + sample(0:5, 1)
    day <- 1:7
    grade <- ifelse(day >= first & day <= last, pmax(pmin(top, 1), top - abs(day - first - 1)), 0)
    heat <- if (event == "Fever") round(c(36.7, 38.2, 39.1, 40.1)[grade + 1] + runif(7, 0, .6), 1) else NA
    by <- ifelse(runif(7) < .05, "Staff", "Subject")
    entry <- data.frame(
      USUBJID = pages$USUBJID[i], DOSE = pages$DOSE[i], REACTION = event, DAY = day, GRADE = grade,
      TEMP = heat, ENTRYBY = by, REASON = ifelse(by == "Staff", sample(staff, 7, TRUE, c(.2, .5, .1, .2)), NA)
    )
    entry[runif(7) > .02, ]  # some days have no entry
  }))
}))
save(diary, "vax_diary")

# ---- 3. made up: an injection every four weeks, and the reactions at the injection site

set.seed(20270103)
n <- 150
who <- sprintf("J-%03d", seq_len(n))
drug <- rep(c("Drug", "Placebo"), n / 2)
months <- pmin(6, 1 + rgeom(n, .10))
injected <- data.frame(USUBJID = rep(who, months), TRT01A = rep(drug, months), MONTH = sequence(months))
injected$INJID <- paste0(injected$USUBJID, "-", injected$MONTH)
save(injected, "inj_doses")
hits <- rpois(nrow(injected), ifelse(injected$TRT01A == "Drug", .55, .12) * ifelse(injected$MONTH == 1, 1.6, 1))
local <- injected[rep(seq_len(nrow(injected)), hits), ]
m <- nrow(local)
local$EVENTID <- sprintf("E%04d", seq_len(m))
local$AEDECOD <- paste("Injection site", sample(c("pain", "erythema", "induration", "nodule"), m, TRUE, c(.45, .25, .18, .12)))
local$AETOXGR <- sample(1:3, m, TRUE, c(.66, .28, .06))
local$AESER <- yes(rep(.01, m))
local$AEREL <- yes(rep(.85, m))
local$STOPPED <- yes(ifelse(local$AETOXGR == 3, .25, .01))
local$AEOUT <- sample(c("Recovered", "Recovering", "Not recovered"), m, TRUE, c(.90, .04, .06))
local$ONSET <- 1 + rgeom(m, .35)
local$DURATION <- ifelse(local$AEOUT == "Recovered", 1 + round(rgamma(m, 1.3, scale = 5 * local$AETOXGR)), NA)
shown <- local$AEDECOD %in% paste("Injection site", c("erythema", "induration"))
local$AREA <- ifelse(shown, round(rlnorm(m, log(4) + .5 * local$AETOXGR, .6), 1), NA)
local$AREADAYS <- round(local$AREA * local$DURATION * .55, 1)
lump <- local$AEDECOD == "Injection site nodule"
local$DIAMETER <- ifelse(lump, round(rlnorm(m, log(1.4), .35), 1), NA)
local$VISIBLE <- ifelse(lump, yes(rep(.45, m)), NA)
limits <- c("No interference", "Minimal interference", "Greater than minimal", "Unable to perform")
local$ACTIVITY <- limits[pmin(4, pmax(1, local$AETOXGR + sample(-1:1, m, TRUE, c(.5, .45, .05))))]
save(local[c(
  "USUBJID", "INJID", "MONTH", "EVENTID", "AEDECOD", "AETOXGR", "AESER", "AEREL", "STOPPED", "AEOUT",
  "ONSET", "DURATION", "AREA", "AREADAYS", "DIAMETER", "VISIBLE", "ACTIVITY"
)], "inj_events")

# ---- 3. made up: for people of the pilot study, the end of each period and what else is not in its files

set.seed(20270104)
treated <- people[c("USUBJID", "TRT01A", "EFFFL")]
periods <- c("Titration", "Maintenance", "Follow-up")
kinds <- list(
  "Adverse event" = c("Skin reaction", "Other adverse event"),
  "Lost to follow-up" = c("Moved away", "Could not be reached"),
  "Withdrawal by subject" = c("Burden of the procedures", "Moved away", "Other treatment"),
  "Lack of efficacy" = NULL, "Protocol deviation" = NULL, "Physician decision" = NULL
)
ends <- do.call(rbind, lapply(seq_len(nrow(treated)), function(i) {
  rows <- NULL
  high <- treated$TRT01A[i] != "Placebo"
  for (k in seq_along(periods)) {
    status <- sample(c("Completed", "Withdrawn", "Ongoing"), 1, prob = c(
      if (high) .74 else .85, if (high) .24 else .13, if (k == 3) .06 else .005
    ))
    reason <- sub <- outcome <- related <- NA
    if (status == "Withdrawn") {
      reason <- sample(names(kinds), 1, prob = c(if (high) .5 else .2, .1, .22, .08, .05, .05))
      if (!is.null(kinds[[reason]])) sub <- sample(kinds[[reason]], 1)
      if (reason == "Adverse event") outcome <- sample(c("Non-fatal", "Fatal"), 1, prob = c(.95, .05))
      related <- if (reason == "Adverse event") yes(.7) else if (reason == "Lost to follow-up") "N" else yes(.15)
    }
    rows <- rbind(rows, data.frame(
      USUBJID = treated$USUBJID[i], PERIOD = periods[k], PERIODN = k, STATUS = status, REASON = reason,
      SUBREAS = sub, OUTCOME = outcome, RELATED = related
    ))
    if (status != "Completed") break
  }
  rows
}))
save(ends, "adds")

left <- subset(treated, EFFFL == "N")
group <- ifelse(runif(nrow(left)) < .6, "Withdrawal", "Other")
save(data.frame(
  USUBJID = left$USUBJID, KIND = group,
  REASON = ifelse(
    group == "Withdrawal", sample(c("Adverse event", "Lost to follow-up", "Withdrawal by subject"), nrow(left), TRUE),
    sample(c("Missed assessment", "Assessment outside the window", "Medication that is not allowed"), nrow(left), TRUE)
  )
), "adexcl")

rules <- data.frame(
  IECAT = rep(c("Inclusion criterion not met", "Exclusion criterion met"), c(3, 4)),
  IETEST = c(
    "Probable Alzheimer's disease", "Mini-Mental State score of 10 to 23", "Caregiver available",
    "Serious heart disease", "Skin disease at the application site", "Medication that is not allowed",
    "Stroke in the last 3 months"
  )
)
failed <- setdiff(screened$USUBJID, people$USUBJID)
broken <- do.call(rbind, lapply(c(failed, sample(people$USUBJID, 9)), function(one) {
  k <- if (one %in% failed) sample(1:3, 1, prob = c(.65, .27, .08)) else 1
  data.frame(USUBJID = one, rules[sample(7, k, prob = c(.1, .3, .08, .16, .1, .2, .06)), ])
}))
save(broken[order(broken$USUBJID, broken$IECAT), ], "adie")

# What happened that changes the meaning of the later values, day 1 to 168.
set.seed(20270105)
state <- c(stop = "Treatment stopped", rescue = "Rescue medication", death = "Death")
story <- do.call(rbind, lapply(seq_len(nrow(treated)), function(i) {
  fast <- c(Placebo = 1, "Low Dose" = 1.5, "High Dose" = 1.7)[[treated$TRT01A[i]]]
  at <- ceiling(c(stop = rexp(1, fast / 420), rescue = rexp(1, 1 / (420 * fast)), death = rexp(1, 1 / 4500)))
  at <- sort(at[at < at["death"] | names(at) == "death"])
  at <- at[at <= 168 & at > 1]
  start <- c(1, at)
  data.frame(
    USUBJID = treated$USUBJID[i], STATE = c("No intercurrent event", state[names(at)]),
    SEQN = seq_along(start) - 1, ASTDY = start, AENDY = c(at - 1, 168)[seq_along(start)]
  )
}))
save(story, "adice")

set.seed(20270106)
n <- nrow(people)
kind <- function(values, chance) sample(values, n, TRUE, chance)
use <- c("Never", "Former", "Current")
habit <- data.frame(USUBJID = people$USUBJID, TOBACCO = kind(use, c(.48, .37, .15)), ALCOHOL = kind(use, c(.35, .20, .45)), CAFFEINE = kind(use, c(.08, .10, .82)))
habit$CIGDAY <- ifelse(habit$TOBACCO == "Current", 1 + rpois(n, 11), NA)
habit$SMKYEARS <- ifelse(habit$TOBACCO == "Never", NA, 5 + rpois(n, 22))
habit$ALCUNITS <- ifelse(habit$ALCOHOL == "Current", 1 + rpois(n, 4), NA)
habit$CUPS <- ifelse(habit$CAFFEINE == "Current", 1 + rpois(n, 1.4), NA)
habit$CAFFEINE[sample(n, 6)] <- NA
habit$CUPS[is.na(habit$CAFFEINE)] <- NA
save(habit, "adsu")
scales <- list("Occult blood" = c("Negative", "Small", "Moderate"), Protein = c("Negative", "Trace", "1+", "2+"))
urine <- do.call(rbind, lapply(names(scales), function(test) {
  steps <- scales[[test]]
  p <- c(.84, rep(.16 / (length(steps) - 1), length(steps) - 1))
  start <- sample(seq_along(steps), n, TRUE, p)
  worst <- pmax(start - rbinom(n, 1, .3), sample(seq_along(steps), n, TRUE, p), 1)
  data.frame(USUBJID = people$USUBJID, PARAM = test, BASEN = start - 1, BASEC = steps[start], AVALN = worst - 1, AVALC = steps[worst])
}))
save(urine[runif(nrow(urine)) < .96, ], "adur")

set.seed(20270107)
raised <- people[people$TRT01A != "Placebo", ]
raised <- raised[runif(nrow(raised)) < .30, ]
n <- nrow(raised)
some <- function(x, p) ifelse(runif(n) < p, x, NA)
kind <- function(values, chance) sample(values, n, TRUE, chance)
hepatic <- data.frame(
  USUBJID = raised$USUBJID, KIND = kind(c("Stopping", "Monitoring"), c(.5, .5)),
  STARTED = kind(c("On treatment", "After treatment"), c(.82, .18)),
  RESOLVED = kind(c("Yes", "No", "No follow-up"), c(.80, .10, .10)),
  PEAK = round(3 + rlnorm(n, .7, .9), 1)
)
hepatic$PEAK <- ifelse(hepatic$KIND == "Monitoring", round(3 + 1.9 * runif(n), 1), hepatic$PEAK)
hepatic$RESTART <- ifelse(hepatic$KIND == "Stopping", kind(c("Yes", "No"), c(.7, .3)), NA)
pause <- 3 + rpois(n, 14)
room <- raised$TRTDURD - pause - 14 # the event was after day 14, and the treatment ends with the study
hepatic$RESTART[hepatic$RESTART %in% "Yes" & (hepatic$STARTED != "On treatment" | !room %in% 15:999)] <- "No"
again <- hepatic$RESTART %in% "Yes"
only <- function(x) ifelse(again, x, NA)
hepatic$RESTDOSE <- only(kind(c("Same dose", "Reduced dose"), c(.5, .5)))
hepatic$PEAKBILI <- only(round(some(rlnorm(n, -.2, .45), .9), 1))
hepatic$PAUSE <- only(pause)
hepatic$RESULT <- only(kind(c("Restarted without a new rise", "New rise, stopped again"), c(.7, .3)))
hepatic$TIMERISE <- ifelse(hepatic$RESULT %in% "New rise, stopped again", pmin(5 + rpois(n, 20), room - 3), NA)
hepatic$RETREAT <- only(ifelse(is.na(hepatic$TIMERISE), round(room * runif(n, .5, 1)), hepatic$TIMERISE + sample(0:3, n, TRUE)))
hepatic$BIOPSY <- some(round(rnorm(n, 15, 4)), .35)
hepatic$DIAGNOS <- ifelse(is.na(hepatic$BIOPSY), NA, kind(c("Normal", "Abnormal"), c(.3, .7)))
hepatic$SCAN <- some(kind(c("Ultrasound", "MRI", "Other"), c(.65, .25, .10)), .7)
hepatic$SCANRES <- ifelse(is.na(hepatic$SCAN), NA, kind(c("Normal", "Abnormal"), c(.65, .35)))
save(hepatic, "adliver")

# ---- 3. made up: two studies of drug levels in healthy volunteers

set.seed(20270108)
n <- 48
one <- data.frame(
  SUBJECT = sprintf("P%02d", seq_len(n)), COHORT = rep(c("European", "Japanese", "Chinese"), each = n / 3),
  DOSE = rep(c(25, 50, 100, 200), n / 4)
)
size <- rnorm(n, 0, .24) + c(European = 0, Japanese = .10, Chinese = .06)[one$COHORT]
one$AUCT <- round(8.5 * one$DOSE^1.03 * exp(size), 1)
one$AUCINF <- round(one$AUCT * (1.05 + .05 * runif(n)), 1)
one$CMAX <- round(1.1 * one$DOSE^.94 * exp(size + rnorm(n, 0, .12)), 1)
save(one, "pk_dose")
n <- 32
eater <- data.frame(SUBJECT = sprintf("F%02d", seq_len(n)), MEAL = rep(c("High-fat", "Standard"), n / 2))
usual <- rnorm(n, 0, .28)
food <- do.call(rbind, lapply(c("Fasted", "Fed"), function(state) {
  gain <- if (state == "Fed") ifelse(eater$MEAL == "High-fat", .28, .12) else 0
  data.frame(
    eater, STATE = state, AUC = round(exp(log(620) + usual + gain + rnorm(n, 0, .11)), 1),
    CMAX = round(exp(log(70) + usual - gain / 3 + rnorm(n, 0, .14)), 1)
  )
}))
save(food[order(food$SUBJECT, food$STATE), ], "pk_food")

# ---- 3. made up: a dose-finding trial in cancer, with few patients in some groups

set.seed(20270111)
size <- data.frame(
  DOSE = rep(c("50 mg", "100 mg", "200 mg", "400 mg", "600 mg"), 3),
  LINE = rep(c("First line", "Second line", "Third line or later"), each = 5),
  n = c(0, 1, 5, 11, 0, 2, 3, 14, 20, 4, 3, 7, 21, 27, 9)
)
chance <- list(
  "First line" = c(.10, .45, .35, .05, .05), "Second line" = c(.05, .33, .45, .12, .05),
  "Third line or later" = c(0, .20, .52, .22, .06)
)
finding <- size[rep(seq_len(nrow(size)), size$n), c("DOSE", "LINE")]
finding$BOR <- vapply(finding$LINE, function(line) {
  sample(c("CR", "PR", "SD", "PD", "NE"), 1, prob = chance[[line]])
}, "")
finding <- finding[sample(nrow(finding)), ]
save(data.frame(USUBJID = sprintf("D-%03d", seq_len(nrow(finding))), finding), "dose_adsl")
