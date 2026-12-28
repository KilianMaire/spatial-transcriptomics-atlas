# How often can published spatial transcriptomics data be downloaded? An atlas built by language model reading

**Kilian Maire**

KIMA Holding, Toulouse, France

ORCID: 0009-0002-7266-3252. Correspondence: kilianmaire@biotraxion.com

## Abstract

Reusing spatial transcriptomics data starts with knowing which studies exist and whether their files can be obtained. We built the Spatial Transcriptomics Data Atlas, in which each study carries the deposition status of its data. Language model agents read 7,609 papers retrieved from Europe PMC, checked the repositories they cite and merged versions of the same work into 7,346 studies. Among the journal articles read that generated spatial data, 64.5% had made them public, but papers citing a detectable data accession had all been read and most others had not. We therefore read a random sample of 300 unread articles: 22 of the 147 with their own spatial data had made them public. Weighting by this sample, we estimate that 49.4% of journal articles with their own spatial data make them downloadable (95% confidence interval for sampling, 47.3 to 51.7). The estimate was 53.5% for 2021 to 2023 and 48.7% for 2024 to 2026, and 64.0% for mouse-only and 40.7% for human-only studies. In a blinded re-extraction of 120 studies by separate language model agents, made before deposit statuses were re-judged at source, 14.3% of those statuses were judged wrong. The atlas is available under CC BY 4.0.

## Introduction

Spatial transcriptomics measures gene expression while keeping the position of the measurement in the tissue [1-3]. A researcher who wants to reuse published data needs to know which studies cover a tissue, species or platform, and whether their files can be downloaded. An archive alone does not answer this. GEO holds raw and processed files with their metadata [4], but its records are organised by submission, and a study that deposited nothing has no record at all.

Several resources collect spatial data for analysis. STOmicsDB combines curated datasets, analysis tools and an archive [5]. SOAR provides 3,461 uniformly processed samples [6]. CROST reprocesses datasets with original sequencing files, 182 at its first publication [7] and 544 projects in its update [8]. DeepSpaceDB offered 2,144 Visium samples at publication [9] and has since announced Xenium data [10], and HEST-1k pairs 1,229 spatial profiles with histology images [11]. The Museum of Spatial Transcriptomics catalogues the literature itself [12]. CELLxGENE Discover hosts standardised single-cell data and accepts spatial data [13]. SpatialData-DB, for which we found no publication, converts public datasets to a common format and listed 22,185 spatial omics datasets from 2,173 studies in December 2026 [14]. Apart from the Museum, these resources are built from available data, and they do not state for each published paper whether its data were deposited.

We asked how often the spatial data behind a published study can be obtained, and whether this depends on the year, the species, the platform or the tissue. Answering it requires reading each paper, including those that deposited nothing. We used language model agents for that reading and measured their error rates.

## Results

### An atlas organised by study

The pipeline has five steps: full-text search, preselection, reading, repository checks and incremental update (Figure 1a). From 40,317 records retrieved from Europe PMC, agents read 7,609 papers, which form 7,346 studies (Figure 1b). Of these, 598 mention spatial transcriptomics or a platform without using spatial data, 2,970 reanalyse public data only and 3,778 generated spatial data. The atlas also lists, apart from these studies, 362 datasets that have no publication.

![Figure 1](fig1_atlas.png)

**Figure 1. Construction and content of the atlas.** (**a**) Pipeline, with counts for the release of 28 December 2026. (**b**) Number of records at each step. (**c**) Studies using spatial data published from 2019 to 2026, by main platform.

Among the 6,748 studies using spatial data, 5,182 included human samples and 2,833 mouse samples. Visium appeared in 3,865 studies, followed by Xenium (908), GeoMx (775), MERFISH (713), Stereo-seq (569), CosMx (382), Visium HD (375) and Slide-seq (320). The yearly number of studies grew from 147 in 2021 to 2,903 in 2026 (Figure 1c).

### About half of journal articles make their spatial data public

Across all 3,778 studies with their own data, 2,142 had them public: raw files for 1,724 and processed objects only for 418. Access was controlled for 193, on request for 317 and absent for 398, and the status could not be determined for 728. How papers were chosen for reading affects these counts. Among primary research journal articles naming a platform, all 4,564 with an automatically detected data accession had been read, against 304 of 3,258 without one. The read articles with their own data showed 64.5% public data (1,991 of 3,085, excluding studies taken from a catalogue of public data). We then read a random sample of 300 of the 2,954 unread articles with the same instructions. Of these, 147 had generated spatial data. Their deposit statuses were then re-judged at source as in the atlas, after which 22 had made them public. Most others offered them on request (33), did not deposit them (38) or left their status unclear (41).

Weighting the sample to stand for the unread articles gives an estimate of 49.4% public data for journal articles with their own spatial data (95% confidence interval for sampling, 47.3 to 51.7; Table 1). The estimates for 2021 to 2023 (53.5%) and 2024 to 2026 (48.7%) had overlapping intervals. Among the articles read, the yearly share ranged from 61.9% to 72.5% between 2021 and 2026, without a steady rise or fall (Figure 2a).

**Table 1.** Share of journal articles with their own spatial data that made them public. The weighted estimate combines the articles read with a random sample of those unread. Intervals are for sampling of the unread articles.

| Group | Articles read, % (n) | Random sample of unread, public / with own data | Weighted estimate, % (95% interval) |
|---|---|---|---|
| All | 64.5 (3,085) | 22 / 147 | 49.4 (47.3 to 51.7) |
| 2021 to 2023 | 70.2 (601) | 3 / 25 | 53.5 (47.9 to 59.5) |
| 2024 to 2026 | 63.6 (2,426) | 19 / 120 | 48.7 (46.3 to 51.5) |
| Human only | 56.3 (1,493) | 11 / 88 | 40.7 (37.8 to 44.0) |
| Mouse only | 78.9 (858) | 8 / 34 | 64.0 (58.8 to 69.3) |

![Figure 2](fig2_deposition.png)

**Figure 2. Deposition status of author-generated spatial data in the journal articles read (unweighted).** Status by publication year (**a**), main platform (**b**) and species (**c**). Numbers of articles are in parentheses. (**d**) Share with public data for the ten most frequent tissues, with 95% confidence intervals; the dotted line marks the share for all articles read.

### Human studies are less often public than mouse studies

Among articles read, 78.9% of mouse-only and 56.3% of human-only articles had public data (Figure 2c); the weighted estimates were 64.0% and 40.7%. Controlled access accounted for part of the gap, with 154 of 1,493 human articles against 2 of 858 mouse articles. Data on request and undeposited data were also more frequent for human studies. Data offered on request are often not obtained in practice [15,16], so we do not count them as available. The difference remained when articles were compared within the same platform, tissue, condition or year (Table 2).

**Table 2.** Difference in the share of articles with public data, mouse only minus human only, in percentage points (articles read; Mantel-Haenszel weighting).

| Compared within | Difference (95% interval) |
|---|---|
| No stratification | 22.6 (18.9 to 26.3) |
| Year | 22.8 (19.1 to 26.4) |
| Platform | 21.6 (17.8 to 25.5) |
| Tissue | 19.9 (16.0 to 23.8) |
| Platform and tissue | 19.4 (15.4 to 23.3) |
| Condition | 17.8 (13.7 to 21.9) |

Among articles read, the share with public data also varied by platform, from 53.5% for Stereo-seq to 71.3% for Xenium (Figure 2b), and by tissue, from 55.6% for breast to 83.7% for heart (Figure 2d). These contrasts are unweighted, and tissue, species and platform are correlated. GEO was the most frequent repository for public data, followed by Zenodo.

### Where public data are

Brain was the most studied tissue, then lung and liver (Figure 3a). Counting all studies with public author data, the combinations of tissue and platform are very uneven (Figure 3b): brain data on Visium are available from 234 studies, while several tissue and platform pairs have one study or none.

![Figure 3](fig3_where.png)

**Figure 3. Distribution of public author data.** (**a**) Studies using spatial data for the twelve most frequent tissues. (**b**) Number of studies with public author data by tissue and platform, on a non-linear colour scale. For 986 of the 2,142 studies, tissue and platform are those of the deposited data; for the others they are those reported in the article, which can include platforms of reused datasets. A study can count for several tissues and platforms.

### How reliable the records are

We assessed the records in five ways.

First, deposit statuses were re-judged at source. A script compared the status of each of the 3,800 studies then recorded with their own data with the file names listed by its repositories and, for some records without a link, with the accessions in its data availability section. Sonnet agents re-judged 571 flagged studies and changed the status of 341. A blind second judgement agreed with 29 of 30 changes, and two judgements of the same study agreed in 34 of 36 cases. No repository listing could be read for 1,970 studies. Among those not already re-judged, 813 had a data availability statement, which a Haiku agent read again, and 819 had no accessible text. A blind Sonnet check agreed with only 24 of 40 changes proposed by Haiku, so a change from this pass was applied only on a Sonnet verdict.

Second, a blinded re-extraction, made before this re-judging. Separate agents received only the title, identifiers and abstract of 120 studies, drawn at random within each deposition status, and extracted the same fields from the article and its repositories. Disagreements were then judged by another agent against the source. For 24 of the 120 studies the re-extraction had only the abstract. The two readings differed on at least one field in 73 studies, 134 fields in all. The adjudicator sided with the re-extraction 84 times and with the atlas 46 times, found both acceptable once and neither three times. Weighted to the composition of the atlas, the share of records judged wrong was 0.9% for whether spatial data were used, 11.2% for the main platform, 12.8% for tissue, 14.3% for deposition status, 14.5% for the set of platforms, 15.6% for species and 16.9% for condition (Table 3; Figure 4d). The re-judging later changed the status of 8 of the 120 studies, so the rates reported here are those of the atlas before it. On the distinction between public and not public, the errors found in the sample went in both directions: five studies recorded as not public had public data, and three recorded as public did not. Over all fields, 58 of the 120 records had at least one value judged wrong.

**Table 3.** Blinded re-extraction of 120 studies, on the atlas before deposit statuses were re-judged. Agreement with the atlas and share of atlas records judged wrong after adjudication, weighted by deposition status, with 95% confidence intervals.

| Field | Agreement (%) | Judged wrong (%) |
|---|---|---|
| Spatial data used | 97.7 (95.2 to 99.6) | 0.9 (0.0 to 2.4) |
| Set of platforms | 78.5 (68.0 to 88.2) | 14.5 (5.6 to 24.5) |
| Main platform | 81.7 (72.0 to 90.3) | 11.2 (3.6 to 20.4) |
| Species | 80.7 (70.5 to 90.1) | 15.6 (6.5 to 25.5) |
| Tissue | 85.8 (76.3 to 93.8) | 12.8 (4.8 to 22.1) |
| Condition | 81.7 (71.4 to 90.9) | 16.9 (7.8 to 27.2) |
| Deposit status | 77.5 (72.2 to 82.9) | 14.3 (9.9 to 18.8) |

Third, we measured how much records change with the instruction and with the text available. The 712 papers of the first reading round, which had been read for one platform only, were later read again with the full schema. On fields common to both readings, agreement was 86.0% for data origin and 82.9% for species, but 77.9% for condition, 76.4% for deposition status and 73.2% for tissue (Figure 4c). For 353 preprints read first from the abstract and then from the full text, deposition status agreed in only 60.1%.

Fourth, a script without a language model compared deposition labels, as they stood before re-judging, with GEO file names (Figure 4b). Of 150 sampled studies labelled raw, 132 had at least one file name specific to spatial data, 4 had only matrices or tables and 14 had names that did not reveal their content. Of 50 labelled processed only, the counts were 19, 14 and 17.

Fifth, coverage. Of the publications behind 31 CELLxGENE spatial collections, 30 had been retrieved and 28 read. For 53 publications linked from HEST-1k, the figures were 49 and 40 (Figure 4a). Both lists favour studies with reusable data.

![Figure 4](fig4_checks.png)

**Figure 4. Checks of the atlas.** (**a**) Publications from two external lists that were retrieved and read. (**b**) File names found in GEO for sampled studies labelled processed only or raw before re-judging. (**c**) Agreement between two readings of the full text of 712 papers. (**d**) Agreement between the atlas before re-judging and the blinded re-extraction of 120 studies, weighted to the composition of the atlas. Bars are 95% confidence intervals.

## Discussion

We estimate that about half of journal articles generating spatial transcriptomics data make them downloadable, with no clear change between 2021 and 2026. Reading mostly the papers that advertise an accession would have suggested nearly two in three: articles without a detectable accession rarely turned out to have deposited their data. Surveys of data availability that start from repositories or from automatically detected links are exposed to the same bias.

The gap between human and mouse studies is large and does not disappear within platform, tissue or condition. Controlled access is a legitimate reason for part of it, but human studies also offered data on request or did not deposit them more often.

The practical use of the atlas is to answer, before any download, which studies exist for a tissue, species and platform and what each one deposited. It is meant to be used alongside the databases above: it holds no expression matrices or images and offers no analysis, and its curation is automated where several of those resources rely on manual curation. Each record links to its sources, which a user can follow before relying on it.

## Methods

### Corpus

Europe PMC [17] was searched in full text for "spatial transcriptomics", "spatial transcriptomic", "spatially resolved transcriptomics" and "spatially resolved transcriptomic", and with one query per platform name (Xenium, Visium, MERFISH or MERSCOPE, CosMx, GeoMx, Stereo-seq, Slide-seq, seqFISH, STARmap, DBiT-seq, HDST). The first retrieval was on 13 November 2026 and later retrievals by indexing date ran to 18 December 2026. A small number of articles spotted on X and LinkedIn were added by DOI. Preprint versions and published counterparts were obtained from the bioRxiv and medRxiv API. GEO series citing a PubMed identifier were linked to the corresponding records; GEO was not used to find new articles. The corpus holds 40,317 records, including 13,745 flagged as reviews and 4,343 preprints.

### Selection

To set priorities, we collected accession numbers text-mined by Europe PMC, repository names in data availability sections and GEO links. This detection is noisy and was not used as an annotation. Reading went in rounds: papers with a detected open repository that matched a platform query (4,732, Xenium first); preprints naming a platform (989, of which 353 were later read again from full text); on 20 November, 37 newly indexed papers and 1,195 further papers with a detected open repository; updates on 10 and 18 December, limited to papers naming a platform or citing a repository; a recheck of 106 studies with data outside GEO; on 28 December, a second reading of the 712 first-round records with the full schema, and 86 records identified by cross-referencing the SpatialData-DB catalogue (release of 27 December 2026) with the atlas. The catalogue was used as a list of identifiers only; records were written from the primary sources. They added 85 studies, which are part of the atlas but left out of the proportions for articles read.

### Reading and annotation

Agents run through Claude Code (claude-sonnet-5-5 up to 18 December, claude-sonnet-5-6 on 28 December) received batches of papers with a written instruction and a fixed vocabulary. They read the methods and data availability sections from Europe PMC, PubMed Central or preprint JATS files, listed the files of cited GEO series and Zenodo records without opening them, and returned one record per paper: platforms used, main platform, species, tissue, condition, sample type, panel, origin of spatial data (own, public reuse, both or none), deposition status, data links, reused datasets and a self-reported confidence. Platform and tissue cover both the article's own data and the datasets it reused. Deposition status was raw (spatial files or instrument output, including spatial sequencing reads), processed only, controlled access, on request, not deposited or unclear. When no full text was accessible, the record was based on the abstract, including for preprints whose server blocked automated retrieval; we did not circumvent such blocks. 1,499 papers have no PubMed Central identifier.

Data links point to repositories in the United States (GEO, SRA, dbGaP), Europe (ArrayExpress and BioStudies, EGA, ENA, Zenodo, BioImage Archive), China (GSA, GSA-Human, OMIX, CNGB and STOmicsDB, ScienceDB, NODE), Japan (DDBJ, JGA) and others such as figshare, Mendeley Data, Dryad, Synapse, CELLxGENE and the Single Cell Portal. An agent marked a link as verified when it had seen the file list or the record of the deposit; 1,869 of the 2,142 studies with public data have at least one such link, and 19 have no captured spatial link.

### Re-judging of deposit statuses and reading of deposits

On 28 December, a script (no language model) listed the files of linked GEO series, Zenodo records and figshare items without downloading data, and flagged studies whose status these names or the data availability section seemed to contradict. Agents (claude-sonnet-5-6) judged flagged studies against the repository and the article, and recorded a confidence. Statuses given with low confidence were not applied, and a study was not marked public without a link to follow. For studies without a readable listing, an agent (claude-haiku-5-5) saw only the data availability text and the abstract; its proposals were applied only after a Sonnet verdict. The net result of both passes and of the reading of deposits is the status in the release described here.

For 1,022 records, agents also read the deposit to record the platform, tissue and species of the deposited data. Where an agent established with high confidence that no linked deposit was the authors' own, the study was reclassified as reuse of public data.

### Random sample of unread articles

The frame was the 2,954 journal articles that named a platform, were not reviews, editorials, meeting abstracts, errata, comments or news, had no automatically detected data accession and had not been read. A simple random sample of 300 was drawn with a fixed seed and read with the atlas instruction (claude-sonnet-5-6); 260 had full text in PubMed Central. These records are not part of the atlas. Their deposit statuses were re-judged with the rules of the atlas: the script flagged 11 of the 147 records with their own spatial data, a claude-sonnet-5-6 agent judged them against the repository and the article, and 2 statuses changed. For the second pass, 131 other records had no readable listing and 76 of these had data availability text. A claude-sonnet-5-6 agent read that text directly, without the Haiku step, and checked at source the changes it suggested; 5 more statuses changed. As for the atlas, verdicts given with low confidence were not applied. The separate reading of deposited platforms, tissues and species was not done for the sample. In the weighted estimate, each article of the atlas with its own data, including the 63 journal articles found through the SpatialData-DB catalogue, counts once and each sampled article counts for 2,954/300 articles; intervals come from 5,000 bootstrap resamples of the random sample.

### Merging and identifiers

Records were merged when they shared a normalised title or a preprint to publication link, or when a preprint and an article that both report their own data cite the same spatial accession. Groupings already published under a study identifier were kept. The published version provides the annotations of a merged study. Each study has a permanent identifier (STA-nnnnn).

### Keeping the atlas up to date

Scripts and agents share the work of an update (Figure 5). Scripts search Europe PMC for papers indexed since the previous run, refresh preprint versions, download full text, merge records while keeping study identifiers, compare deposit statuses with repository file listings, and build the released files. Agents fill one record for each new paper and decide, at the article or the repository, the statuses that a listing contradicts. From January 2027 a scheduled task prepares this update once a month and stops before publication, which requires a person's approval. The steps and commands are documented in the code repository (docs/UPDATE_PIPELINE.md).

![Figure 5](fig5_update.png)

**Figure 5. Update of the atlas.** Steps of one update, coloured by who performs them.

### Analysis

Group comparisons use primary research journal articles with author-generated data; studies were assigned to the main platform named by the reader, and species comparisons use articles with human only or mouse only samples. These groups use the platform, tissue and species reported in the article, which exist whether or not data were deposited; Figure 3b uses those of the deposited data where they were read. Proportions for articles read carry Wilson 95% confidence intervals. Mouse minus human differences were pooled over strata with Mantel-Haenszel weights and a normal approximation. No multivariable model was fitted.

### Checks

The annotations have not been validated by a human reader. *Blinded re-extraction.* 120 studies were drawn with a fixed seed within deposition status strata (30 raw, 15 processed, 20 unclear, 10 each of not deposited, on request, controlled and not using spatial data, 15 public reuse). Six new agents (claude-sonnet-5-6) received bibliographic information only and a codebook defining the fields, with no access to the atlas. A further agent, of the same model family, judged each disagreement against the source, without knowing which value came from the atlas. Rates were weighted by the share of each stratum in the atlas, with 95% intervals from 10,000 stratified bootstrap samples. *Repeated readings* compare exact field values. *GEO check:* 150 studies labelled raw and 50 labelled processed only, citing a GEO series, were sampled, and supplementary file names of up to six series were matched against spatial and matrix patterns. *Coverage:* publications behind CELLxGENE spatial collections and HEST-1k samples (retrieved 28 December 2026) were matched by DOI, PubMed or PubMed Central identifier. The 85 studies added from SpatialData-DB are included in the coverage figures.

## Data and code availability

The atlas is distributed under CC BY 4.0 at https://spatial.kilianmaire.com and through Zenodo (https://doi.org/10.5281/zenodo.24391974) [18]. Code (MIT licence), agent instructions and agent outputs are at https://github.com/KilianMaire/spatial-transcriptomics-atlas. The atlas holds annotations and links only; the underlying data remain subject to the terms of their repositories.

## Use of language models

Language models produced the annotations, the re-judged statuses and the re-extraction, as described in Methods. They were also used to write analysis code and to draft this manuscript. The author is responsible for the content.

## Competing interests

The author is the manager of KIMA Holding, which publishes the atlas, and the founder of Biotraxion.

## Funding

This work received no specific funding; it was carried out by KIMA Holding.

## References

1. Ståhl PL, Salmén F, Vickovic S, et al. Visualization and analysis of gene expression in tissue sections by spatial transcriptomics. *Science* 2016;353:78-82. https://doi.org/10.1126/science.aaf2403
2. Rao A, Barkley D, França GS, Yanai I. Exploring tissue architecture using spatial transcriptomics. *Nature* 2021;596:211-220. https://doi.org/10.1038/s41586-021-03634-9
3. Bressan D, Battistoni G, Hannon GJ. The dawn of spatial omics. *Science* 2023;381:eabq4964. https://doi.org/10.1126/science.abq4964
4. Clough E, Barrett T, Wilhite SE, et al. NCBI GEO: archive for gene expression and epigenomics data sets: 23-year update. *Nucleic Acids Res* 2024;52:D138-D144. https://doi.org/10.1093/nar/gkad965
5. Xu Z, Wang W, Yang T, et al. STOmicsDB: a comprehensive database for spatial transcriptomics data sharing, analysis and visualization. *Nucleic Acids Res* 2024;52:D1053-D1061. https://doi.org/10.1093/nar/gkad933
6. Li Y, Ding Y, Dennis S, et al. SOAR elucidates biological insights and empowers drug discovery through spatial transcriptomics. *Sci Adv* 2025;11:eadt7450. https://doi.org/10.1126/sciadv.adt7450
7. Wang G, Wu S, Xiong Z, et al. CROST: a comprehensive repository of spatial transcriptomics. *Nucleic Acids Res* 2024;52:D882-D890. https://doi.org/10.1093/nar/gkad782
8. Wang G, Zhao W, Qian Q, et al. CROST 2.0: an expanded repository of spatial transcriptomics. *Nucleic Acids Res* 2026. https://doi.org/10.1093/nar/gkag1190
9. Honcharuk V, Zainab A, Horimoto Y, et al. DeepSpaceDB: a spatial transcriptomics atlas for interactive in-depth analysis of tissues and tissue microenvironments. *Nucleic Acids Res* 2026;54:D1017-D1030. https://doi.org/10.1093/nar/gkaf1117
10. Honcharuk V, Takemoto K, Masalunga MC, et al. DeepSpaceDB 2.0: an interactive spatial transcriptomics database for large-scale Xenium data exploration. bioRxiv preprint, 2026. https://doi.org/10.64898/2026.01.15.699623
11. Jaume G, Doucet P, Song AH, et al. HEST-1k: a dataset for spatial transcriptomics and histology image analysis. arXiv:2406.16192, version 2. https://arxiv.org/abs/2406.16192
12. Moses L, Pachter L. Museum of spatial transcriptomics. *Nat Methods* 2022;19:534-546. https://doi.org/10.1038/s41592-022-01409-2
13. CZI Cell Science Program, Abdulla S, Aevermann B, et al. CZ CELLxGENE Discover: a single-cell data platform for scalable exploration, analysis and modeling of aggregated data. *Nucleic Acids Res* 2025;53:D886-D900. https://doi.org/10.1093/nar/gkae1142
14. SpatialData-DB, catalog releases of 22 and 27 December 2026. https://www.spatialdata-db.com (accessed 28 December 2026).
15. Tedersoo L, Küngas R, Oras E, et al. Data sharing practices and data availability upon request differ across scientific disciplines. *Sci Data* 2021;8:192. https://doi.org/10.1038/s41597-021-00981-0
16. Gabelica M, Bojčić R, Puljak L. Many researchers were not compliant with their published data sharing statement: a mixed-methods study. *J Clin Epidemiol* 2022;150:33-41. https://doi.org/10.1016/j.jclinepi.2022.05.019
17. Rosonovski S, Levchenko M, Bhatnagar R, et al. Europe PMC in 2023. *Nucleic Acids Res* 2024;52:D1668-D1676. https://doi.org/10.1093/nar/gkad1085
18. Maire K. Spatial Transcriptomics Data Atlas [data set]. Zenodo, 2026. https://doi.org/10.5281/zenodo.24391974
