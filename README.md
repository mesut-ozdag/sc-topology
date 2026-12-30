# Does Topology Add Predictive Value?

**Mesut Ozdag and Zehra Gul Buyukarslan**  
[Project repository](https://github.com/mesut-ozdag/sc-topology) · [Manuscript](manuscript/main.pdf) · [Dataset sources](tables/dataset_sources.csv)

Replication materials for *Does Topology Add Predictive Value? A Systematic Review and Controlled Empirical Evaluation of Smart Contract Vulnerability Classification*.

## Check the reported counts

From the repository root, run the following command with Python 3. The check reads the archived review tables without network access, licensed abstracts or model training.

```sh
python3 scripts/check_review.py
```

The search returned 7,972 records. Preliminary filtering and deduplication left 4,401 records, of which 1,796 carried only S5 among the main query tags. The primary screen covered 2,605 records. It retained 677, excluded 1,892, and set aside 34 secondary records and two unreviewed deposits. The separate review search examined the whole pool. Its 157 records comprise 121 tagged S5 only, 28 from the secondary group and eight excluded from primary eligibility. One article in the December 2026 search (R3071) has a 2027 publication year. The annual plot through 2026 covers 676 records.

### Review decisions and independent checks

Mesut Ozdag and Zehra Gul Buyukarslan independently assessed all 2,605 screening decisions and checked the codes of all 677 primary studies and the 40 reference records. Both retained the final decisions and codes. Only final decisions are available. The files do not contain separate first-pass votes, so they cannot support an inter-rater agreement estimate.

| File | Interpretation |
|---|---|
| [Screening](data/processed/final_screen.csv) | The field `decided_by` describes the route to the decision. The value `rule` covers 2,315 cases and `reader` covers 290 title and abstract readings. Both routes received author checks. |
| [Study codes](data/processed/coded_studies.csv) | Each record has one primary stream and may carry multiple dictionary codes. A zero means no match in the available metadata. |
| [Reference labels](data/processed/manual_validation_labels.csv) | The 40 records were also used for dictionary refinement. They provide an internal check only. |
| [Dictionary comparison](tables/coding_validation.csv) | Across 15 binary codes, 102 of 112 predicted positive assignments matched 112 reference positives. Stream labels matched in 37 of 40 cases. |
| [Review coverage](tables/secondary_studies.csv) | Metadata coverage of 157 reviews, surveys and tutorials. |
| [Audit](tables/fulltext_audit_adjudicated.csv) | Six practices checked in context for 50 records flagged for learning methods out of 100 open texts. Other columns in the raw audit are pattern matches. |

## Rebuild the manuscript

The checked-in PDF, LaTeX sources, figure files and tables can be used offline. In a full TeX Live installation with Latin Modern, run `latexmk -pdf main.tex` from `manuscript/` to typeset the existing text. To regenerate the numerical sections and tables first, use Python with pandas and a Parquet engine (PyArrow) and run the following from the root.

```sh
bash scripts/build_paper.sh
python3 scripts/flatten_submission.py release/latex_submission
```

Edit `manuscript/main.tex` for author information and declarations, `manuscript/sections_src/` for prose and `manuscript/incremental.tex` for the incremental comparison. The build regenerates `manuscript/sections/` and `manuscript/tables/`. The submission builder combines them into one TeX file, filters the working bibliography to cited entries and collects all eight figures. Use an empty destination. The public release builder `scripts/60_release.sh` expects the release directory to be absent.

## Reproducibility limits

- The private workbook contains abstracts. Licensed exports, abstracts, keywords, third-party full texts, compiled contracts and trace files are excluded from this release. Do not commit local copies.
- Scripts 01–09 document retrieval and coding. The full pipeline requires fresh Scopus and Web of Science exports, and open-source retrieval. Searches can change with indexing. The ACM and IEEE supplements use DOI-prefix filters in OpenAlex. The historical file suffix `_crossref` in the retrieval scripts is a filename convention.
- The partial ID registry was reconstructed from the normalized titles of the 2,726 distinct records in the released primary and review logs. It cannot reconstruct the remaining S5-only records. Check changed titles and new IDs before applying historical reader decisions to a new search. Regenerating data can overwrite the archived snapshot. Work on a copy.
- Scripts 10–24 document the empirical analysis. The original dependency pins are in `requirements.txt`. Setup tools may retrieve newer revisions. Match the versions in the source table for replication. Fold-level scores and derived features accompany the repository. The ungrouped interaction scores are a comparison protocol.
- Scripts 30–31 assemble the working bibliography from private source metadata. Scripts 40–42 prepare figures. The example graph requires the original inputs. The checked-in graphics suffice for the PDF build.

## Rights

The authors' code is covered by the [MIT licence](LICENSE). Source datasets, bibliographic metadata, the Springer Nature template and third-party materials retain their respective terms. The software licence does not grant rights to the article or third-party material.
