"""Pizza sales by size

Not only patients: here each row is a pizza that was sold. `one_row_per_subject=True` says that each row counts once.
"""

import pandas as pd

import tabsummary as ts

pizzas = pd.read_csv("data/pizzas.csv")
(
    ts.table(
        pizzas,
        one_row_per_subject=True,
        columns="size",
        total="All sizes",
        levels={"size": ["S", "M", "L", "XL", "XXL"]},
        labels={"type": "Type", "price": "Price (USD)"},
    )
    .add_count("type", sort="frequency")
    .add_summary("price", stats=["mean", "sum"])
    .theme("journal")
    .page(orientation="landscape")
    .title("Table 1", "Pizzas sold in January 2015")
    .save("sales.pdf", "sales.docx", "sales.rtf", "sales.xlsx")
)
