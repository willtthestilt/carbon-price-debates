# Carbon price debates in Canada's Parliament

Canada's consumer carbon price ran from April 2019 to March 2025. In provinces with no carbon price of their own, it charged households for the fossil fuels they used and returned most of the money to them as a rebate. This project measures what each party said about it in 9,734 House of Commons speeches, and how that changed.

![Left: the share of each main party's speeches on the carbon price that made each of six arguments. Right: the share of all of each party's speeches that mentioned the carbon price, by quarter, 2019 to 2024.](results/chart.png)

*Left: the line through each point is its 95% range. Right: each point is one quarter, and a gap is a quarter when the House did not sit.*

## What it found

- **The two main parties almost never made each other's arguments.** Of Conservative speeches on the carbon price, 70% said it costs people more and 30% said it hurts farms or business. Of Liberal speeches, 48% said the rebate gives the money back or leaves most people better off, and 44% said the policy lowers emissions or helps fight climate change. None of the 227 labelled Conservative speeches made either Liberal argument, and only one of the 145 labelled Liberal speeches made any of the Conservative ones.
- **They cited the same official for opposite results.** The Parliamentary Budget Officer published two estimates. In most income groups, the average household gains if only the charge and the rebate are counted, and loses once the wider economy is added. In a random sample of 100 Conservative and Liberal speeches that cite him, 78 gave at least one of these results, and 76 of those gave only the one that suited the speaker's party.
- **The subject took off after the Conservatives chose a new leader.** The carbon price came up in 5% of Conservative speeches from January to June 2022, and in 20% from September to December, after the leadership vote on 10 September. Among Liberals, it went from 2% to 7%.
- **The pause did not end the argument.** On 26 October 2023, Ottawa announced a three-year pause in the charge on home heating oil. In the next six months, the carbon price came up in 27% of Conservative speeches and 12% of Liberal ones, up from 14% and 4% in the six months before.
- **Before the pause, Conservatives from Atlantic Canada brought it up more than twice as often as the rest of their party.** The federal charge had covered all four Atlantic provinces since July. In the six months before the pause, the carbon price came up in 30% of their speeches, compared with 13% for the rest. In the six months after, it was 27% for both. The Liberals showed no such gap.

## What counts as each argument

These are the definitions behind the labels, so a share covers everything in its row.

| Argument | Definition |
|---|---|
| Costs people more | It raises prices or leaves people worse off. Calling it a tax on gas, groceries, or heating counts. |
| Hurts farms or business | Farmers, truckers, businesses, jobs, or the economy pay for it. Asking to exempt farmers counts. |
| Does not help the climate | It does nothing for the climate. "A tax plan, not an environmental plan" counts. |
| Unfair between regions | It treats some places better than others, rural areas included. Asking for the heating oil pause to cover everyone counts. |
| Gives the money back | The rebate returns the money, or leaves most people better off. |
| Helps the climate | It lowers emissions or pollution, or is part of the fight against climate change. |

## How it was done

1. **Speeches.** They run from 1 April 2019 to 17 December 2024, over 604 sitting days. Each one mentions the carbon tax or price, a price on pollution, the fuel charge, the rebate, or heating oil. A speech is one turn at speaking, so a question and its answer count as two. French speeches are read in the published English translation. Shares of all speeches leave out those under 20 words.
2. **Labels.** 435 speeches, drawn at random within groups, were given first-pass labels for six arguments, with the speaker and party hidden. Of the 200 used for the test in step 3, 50 were then checked by hand, and the check added a label to two of them. The shares by argument come from these labels, weighted to stand for all 9,734 speeches. The sentence behind each label is in `data/labels.csv`.
3. **Word lists.** A list of phrases for each argument (`word_lists.json`) was written from 235 of the labelled speeches, fixed, and then tested once on the other 200. Precision is the share of speeches a list flags that do make the argument, and recall is the share of speeches making the argument that it flags. Both are weighted in the same way as the shares in step 2, so they differ slightly from the raw counts in `results/word_list_scores.csv`. A list is used only if both reach 70%. Two passed: "costs people more" (84% precision and 87% recall) and "hurts farms or business" (88% and 87%). They track those arguments by quarter in all the speeches. The other four are reported from the labels only.
4. **Budget officer.** The 100 speeches are 50 from each main party, all since March 2022, when the officer first published both estimates. Half of the 100 were also checked by hand, and the check changed none. The sentence behind each result is in `data/budget_officer.csv`.

## What it cannot show

It measures what the parties said, not whether it changed anyone's mind. Most of the labels had only a first pass, so a second reading would change some of them. Speeches that use a slogan such as "axe the tax" without naming the policy are left out. The Atlantic comparison rests on eight Conservative MPs. The quarterly counts of arguments are sound only for the Conservatives, because the "costs people more" list also flags 10% of Liberal speeches, where the labels find none.

## Run it again

```
pip install -r requirements.txt
python run_all.py
```

The first line installs the three packages it needs. The second rebuilds everything in `results/` from the files in `data/`, in about two minutes. `extract.py` rebuilds the two speech files in `data/` from openparliament.ca's full database copy (1.5 GB).

## Sources

- **Speeches:** House of Commons Debates, from [openparliament.ca's database copy](https://openparliament.ca/data-download/) of 1 December 2026, reproduced under the [Speaker's permission](https://ourcommons.ca/en/important-notices). This is not an official record.
- **Budget officer:** [A Distributional Analysis of Federal Carbon Pricing under A Healthy Environment and A Healthy Economy](https://publications.gc.ca/site/eng/9.910984/publication.html), 24 March 2022.
- **Related work:** [Vanderland (2026)](https://hdl.handle.net/1880/126328) counts the words that each party used for the policy. [Pavic (2020)](https://doi.org/10.71781/25459) studies how party leaders in Canada and Australia framed carbon pricing.
