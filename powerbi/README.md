# Olist · Power BI report

**4 pages · 27 DAX measures · 2 embedded Power Query tables · 51 visual containers**

[Explore the web version on GitHub Pages](https://feyzieskar.github.io/olist-delivery/) · [Download the project ZIP](https://github.com/feyzieskar/olist-delivery/archive/refs/heads/main.zip) · [Research and methods](../README.md) · [Model definitions](Olist.SemanticModel/definition/tables)

## Open the report

1. Extract the ZIP to a short local path on Windows. Keep the report, semantic model and project shortcut together.
2. Open **powerbi/Olist.pbip** with a recent Power BI Desktop release supporting [PBIP and enhanced PBIR](https://learn.microsoft.com/power-bi/developer/embedded/projects-enhanced-report-format). Enable the relevant project and report format preview options if required by your build.
3. Select **Home → Refresh** to populate the local model. The M queries read compressed aggregate snapshots embedded in the project. No Kaggle credentials, external connections or path edits are needed.
4. Use the bottom page tabs. Filters are local to each page. Clear slicers with the eraser icon. For a single-file copy, use **Save As** and select PBIX in Desktop.

**Validation status.** Microsoft JSON schemas validated the 61 project and report definition files. Microsoft's Tabular Object Model parsed and reserialized the TMDL model. Offline tests check the aggregate inputs, chart references, page boundaries and overlap. Power BI Desktop execution, DAX evaluation and native rendering still require a Windows check. The images below reconstruct the design from the report layout and data. They are illustrative previews and may differ from Desktop.

## 01 · Delivery overview

Start with the month of purchase. March 2018 had 1,328 late orders out of 7,003. Use the year and destination selectors to see whether the peak is concentrated in one market. Item value is merchandise before freight, in Brazilian reais.

![Delivery overview design preview](page-1.png)

## 02 · Destination performance

São Paulo and Rio de Janeiro have comparable delay counts despite very different order volumes. Select the destination in the slicer to isolate its monthly trend. Delay share divides each state's count by delays across the selected states, so a single selected state takes 100% when it has delays.

![Destination performance design preview](page-2.png)

## 03 · Review timing

The first series uses all rated orders. The second restricts both numerator and denominator to answers at or after the recorded delivery timestamp. Inspect the response counts before interpreting the difference. The two groups overlap and selection can affect the result.

![Review timing design preview](page-3.png)

## 04 · Daily review strategy

Compare the model with the shortest-window rule at the same daily workload. The cards and monthly comparison default to 10% when no capacity is selected. Charts grouped by capacity evaluate each budget separately. Select one capacity to focus the entire page on a scenario. June and July are the only holdout months.

![Daily review strategy design preview](page-4.png)

## Model design

| Table | Grain | Purpose |
|---|---|---|
| [Delivery](Olist.SemanticModel/definition/tables/Delivery.tmdl) | 1,728 purchase month × state × delay band combinations | Volume, merchandise, review timing and delivery quality |
| [Queue](Olist.SemanticModel/definition/tables/Queue.tmdl) | 6 test month × daily budget combinations | Matched workloads, precision, recall and lift |

The tables are independent. Queue results have no state-level breakdown. Connecting them by month would risk implying geographic precision the backtest does not support. DAX measures divide summed counts within filter context. The same test orders recur across capacity scenarios, so workload measures select one scenario before summing. Lift compares precision with the actual delay rate for the period.

## Desktop acceptance checks

| Selection | Expected result |
|---|---|
| Overview, all | 89,852 deliveries · 6.8% late · 13.0% low ratings |
| Destination, RJ in 2018 | 5,619 deliveries · 829 late |
| Review timing, all | 89,230 rated · 4,467 before receipt · 84,763 at or after receipt |
| Both test months, 10% | 1,255 checked · 65 model hits · 43 rule hits · 1,190 false alerts |
| Both test months, 5% | 643 checked · 45 model hits · 29 rule hits |

## Refresh the published snapshot

Desktop refresh reloads the embedded data. To regenerate those inputs, close Desktop and run these commands from the repository root in the [Python environment](../README.md#data-and-reproducibility).

```bash
python analyze.py
python powerbi/snapshot.py
python -m unittest -v
```

The snapshot script targets the original published TMDL layout. Desktop can reformat TMDL on save. Regenerate against a clean checkout if the script detects a mismatch. The previews are static.

Source and modifications · [Olist on Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) · Filtered, grouped and transformed data, report and previews shared under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
