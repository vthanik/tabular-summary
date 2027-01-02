"""The examples with the data ``trial`` print the numbers of R 4 (gtsummary 2.7.0).

The numbers below were made in R with the same methods: ``quantile(type = 2)``,
``wilcox.test(exact = FALSE)``, ``t.test``, ``chisq.test(correct = FALSE)``, ``glm``
with ``confint``, ``coxph``, and ``survfit(conf.type = "log-log")``. The interval of the
difference in tumor response is that of Newcombe, calculated by hand in R: gtsummary
takes another method.
"""

import re

import pytest
from test_printed import PRINTED

FROM_R = {
    "trial-characteristics": """
        Age (years), median (Q1, Q3) 46.0 (37.0, 60.0) 48.0 (39.0, 56.0) 47.0 (38.0, 57.0) 0.72
        Marker level (ng/mL), median (Q1, Q3) 0.839 (0.234, 1.598) 0.522 (0.182, 1.206) 0.639 (0.215, 1.406) 0.085
        T stage, n (%) 0.87
        T4 23 (23.5) 27 (26.5) 50 (25.0)
        Grade, n (%) 0.87
        II 32 (32.7) 36 (35.3) 68 (34.0)
        Tumor response, n (%) 28 (29.5) 33 (33.7) 61 (31.6) 0.53""",  # noqa: E501
    "trial-difference": """
        Age (years), mean (SD) 47.0 (14.71) 47.4 (14.01) -0.4 (-4.6, 3.7) 0.83
        Marker level (ng/mL), mean (SD) 1.017 (0.8852) 0.821 (0.8275) 0.197 (-0.049, 0.442) 0.12
        Tumor response, n (%) 28 (29.5) 33 (33.7) -4.2 (-17.0, 8.8) 0.53""",  # noqa: E501
    "trial-cross": "T1 28 25 53\nT2 25 29 54\nT3 22 21 43\nT4 23 27 50",
    "trial-response": """
        Drug B 98 33 1.21 (0.66, 2.24) 0.53 94 31 1.13 (0.60, 2.13) 0.70
        II 63 19 0.95 (0.45, 2.00) 0.88 58 17 0.85 (0.39, 1.85) 0.68
        III 63 21 1.10 (0.52, 2.29) 0.81 60 20 1.01 (0.47, 2.15) 0.98
        Age (years) 183 58 1.02 (1.00, 1.04) 0.095 183 58 1.02 (1.00, 1.04) 0.095""",
    "trial-death": """
        Drug B 98 57 1.30 (0.88, 1.92) 0.18
        II 62 31 1.21 (0.73, 1.99) 0.46
        III 61 41 1.79 (1.12, 2.86) 0.014
        Age (years) 189 103 1.01 (0.99, 1.02) 0.35""",
    "trial-survival": """
        Median (95% CI) 23.5 (20.8, NE) 21.2 (18.0, NE)
        Q1, Q3 17.4, NE 14.5, NE
        At 12 months 90.8 (83.1, 95.1) 86.3 (77.9, 91.6)
        At 24 months 46.9 (36.8, 56.4) 41.2 (31.6, 50.5)
        Hazard ratio (95% CI) 1.25 (0.86, 1.81)
        p-value 0.24""",
}  # fmt: skip


@pytest.mark.parametrize("name", FROM_R)
def test_the_numbers_are_those_of_r(name: str) -> None:
    text = (PRINTED / f"{name}.txt").read_text("utf-8")
    printed = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    for line in FROM_R[name].strip().splitlines():
        assert line.strip() in printed
