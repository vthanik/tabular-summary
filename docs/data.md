# Example data

The examples read small files from a folder named `data`. Anybody can use them, and there are two ways.

## Without a download

Put the address of the website before the name of the file:

```{.python .skip}
import pandas as pd

data = "https://vthanik.github.io/tabsummary/examples/data/"
adsl = pd.read_csv(data + "adsl.csv")
adae = pd.read_csv(data + "adae.csv")
```

The rest of an example stays as it is. This needs access to the internet. If your organization blocks the
website, or Python reports an error with `CERTIFICATE_VERIFY_FAILED`, use the download below.

## With a download

1. Download [data.zip](examples/data.zip).
2. Unpack it in your working folder. It contains `data/lung.csv` and the other files.
3. Copy any example and run it.

{{files}}

`adsl.xpt` has the same content as `adsl.csv`, as a SAS transport file with labels.

## Sources

- **`adsl`, `adae`, `adcm`, `admh`, `adlb`, `adlbhy`, `adlbgr`, `advs`, `adpp`, `adpc`,
  `adscreen`**: the public CDISC pilot study, with 254 randomized patients with Alzheimer's disease who
  received placebo, a low dose or a high dose. The files are an extract of the R packages
  `pharmaverseadam` 1.3.0 and `pharmaversesdtm`, under the [Apache License
  2.0](https://www.apache.org/licenses/LICENSE-2.0). They have fewer variables and visits than the
  original. In this version, 12 patients were randomized to the high dose
  but received the low dose. `admh` is the medical history. `adlbhy` has four liver tests with
  their grades, for all values after the first day of treatment. `adlbgr` has the worst
  post-baseline grade of ten tests, with the grade at baseline. `adscreen` also includes the 52
  patients who were screened but not randomized.
- **`dm`, `ae`, `suppae`, `vs`, `ds`**: the same study in the SDTM format, from `pharmaversesdtm`, under
  the same license. They have fewer variables and rows than the original. The values are unchanged.
- The high dose in **`adpc`** and **`adpp`** is partly simulated. The public files have the same drug
  concentrations for both doses, so the concentrations of the high dose (81 mg instead of 54 mg) were
  multiplied by 1.5. The sampling times are unchanged.
- **`adcoa`**: the visits of the same study with a cognitive score.
- **`adds`, `adexcl`, `adice`, `adie`, `adliver`, `adsu`, `adur`**: simulated, for the patients of the same
  study: periods of the study, reasons for exclusion, intercurrent events, criteria not met, liver events,
  tobacco and alcohol, and urine tests.
- **`addv`, `adeg`, `adegint`**: simulated, for the patients of the same study. `addv` has protocol deviations,
  because the public files have none. `adeg` has a QTcF value for each visit, because in the public
  files nearly every value is longer than 500 ms. `adegint` has the assessment of the ECG by a doctor at
  each visit.
- **`adqs`** and the variable `EFFFL` of `adsl`: the cognitive score (ADAS-Cog) and the efficacy
  population of the same study, from the [files that CDISC and PHUSE
  published](https://github.com/phuse-org/phuse-scripts/tree/master/data/adam/cdiscpilot01).
- **`lung`**: 228 patients with advanced lung cancer. Loprinzi and others, Journal of
  Clinical Oncology 1994, 12(3): 601-607. In R: `survival::lung`.
- **`chicks`**: the weights of 50 chicks on four diets. Crowder and Hand, Analysis of
  Repeated Measures, 1990. In R: `ChickWeight`.
- **`births`**: 189 births in Springfield, Massachusetts, 1986. Hosmer and Lemeshow, Applied
  Logistic Regression, 1989. In R: `MASS::birthwt`.
- **`liver`**: 312 patients of a randomized trial in primary biliary cholangitis, a liver disease.
  Therneau and Grambsch, Modeling Survival Data, 2000. In R: the first 312 rows of `survival::pbc`.
- **`teeth`**: tooth growth in 60 guinea pigs that received vitamin C. Crampton, Journal of Nutrition
  1947, 33(5): 491-504. In R: `ToothGrowth`.
- **`penguins`**: 344 penguins of three species. Gorman and others, PLoS ONE 2014, 9(3): e90081. In
  R 4.5: `penguins`, in the public domain (CC0).
- **`anorexia`**: the weights of 72 young women before and after therapy. Hand and others, A
  Handbook of Small Data Sets, 1993. In R: `MASS::anorexia`.
- **`vaccine`**: 13 trials of a vaccine against tuberculosis, one row per trial. Colditz and
  others, JAMA 1994, 271(9): 698-702. In R: `metadat::dat.bcg`.
- **`intensive_care`**: 1,000 stays in an intensive care unit, an extract of the data of the [PhysioNet
  challenge 2012](https://physionet.org/content/challenge-2012/). The file comes from the Python package
  [tableone](https://github.com/tompollard/tableone) (MIT licence). Pollard and others, JAMIA Open 2018, 1(1): 26-31.
- **`trial`**: simulated, 200 patients of two treatments. The file comes from the R package
  [gtsummary](https://github.com/ddsjoberg/gtsummary) (MIT licence). Sjoberg and others, The R Journal 2021, 13(1):
  570-580.
- **`pizzas`** and **`cars`**: the pizzas of a made-up restaurant in January 2015 (simulated), and 47 cars of the years 2014
  to 2017. They are extracts of `pizzaplace` and `gtcars` in the Python package [great_tables](https://github.com/posit-dev/great-tables) (MIT
  licence).
- **`cancer_...`, `crossover`, `dose_adsl`, `inj_...`, `pk_...`, `twodoses`, `vax_...`, `players`, `injuries`**:
  simulated. They contain no real patients, volunteers or players.

The script `tools/make_data.R` in the repository creates all files except `intensive_care`, `trial`, `pizzas` and `cars`, which are
copies.

## Where the layouts come from

The order and the numbers of the tables for a study report follow [ICH
E3](https://database.ich.org/sites/default/files/E3_Guideline.pdf). Several safety tables follow the layouts of the FDA's
[Standard Safety Tables and Figures: Integrated Guide](https://www.fda.gov/media/187065/download) (version 2.0, April
2025). [Tables of the FDA safety guide](guide/fda-tables.md) names our example for each of its tables. The
[cardinal](https://pharmaverse.github.io/cardinal/) catalog shows many of them made in R.

Other examples follow nine papers of a working group of [PHUSE](https://phuse.global/working-groups/deliverables).
[Displays of the PHUSE papers](guide/phuse-displays.md) names our example for each display:

- [WP-003](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-003.pdf): adverse events, 2017
- [WP-032](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-032.pdf): demographics, disposition and medications, 2018
- [WP-038](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-038.pdf): thorough QT studies, 2016
- [WP-039](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-039.pdf): outliers and shifts of vital signs, ECG and laboratory values, 2015
- [WP-040](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-040.pdf): pharmacokinetics, 2014
- [WP-041](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-041.pdf): means of vital signs, ECG and laboratory values, 2013
- [WP-044](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-044.pdf): safety topics of interest, 2021
- [WP-068](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-068.pdf): laboratory values, new advice, 2022
- [WP-091](https://phuse.s3.eu-central-1.amazonaws.com/Deliverables/Safety%20Analytics/WP-091.pdf): liver safety, 2025

Neither the FDA nor PHUSE has checked our examples.

The tables for an article follow [CONSORT
2025](https://www.equator-network.org/reporting-guidelines/consort/) and [STROBE](https://www.strobe-statement.org/). If an
example rebuilds a published table, its page names the article. [How the numbers are checked](guide/proof.md) names the
programs and books that the results are compared with.

