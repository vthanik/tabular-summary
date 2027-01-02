"""Cars by country

Price, power and drive of 47 cars. [`.to_gt()`](../reference/table/to_gt.md) gives the same table to the package
great_tables, if you want colors and pictures in it.
"""

import pandas as pd

import tabsummary as ts

cars = pd.read_csv("data/cars.csv")
(
    ts.table(
        cars,
        one_row_per_subject=True,
        columns="country",
        total=True,
        levels={"drive": {"All wheels": "awd", "Rear wheels": "rwd"}},
        labels={"price": "Price (USD)", "power": "Power (hp)", "drive": "Drive"},
    )
    .add_summary("price", stats=["median", "min, max"])
    .add_summary("power", stats="mean (sd)")
    .add_count("drive")
    .theme("journal")
    .page(orientation="landscape")
    .title("Table 1", "Cars by country")
    .save("cars.pdf", "cars.docx", "cars.rtf", "cars.xlsx")
)
