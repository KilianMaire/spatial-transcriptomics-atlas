# Instruction given to each adjudicating agent (claude-sonnet-5-6), verbatim apart from file paths

Two independent readers extracted facts from the same scientific articles and disagreed on some fields. Read the field
definitions in codebook.md, then judge every disagreement listed in the input file against the source (article full
text, and the repository file lists when the field is about data deposition; the codebook gives the URLs). For `status`,
the values mean: raw / processed / controlled / on_request / not_deposited / unclear = deposition of the authors' own
spatial data; public_reuse = only public data reused; not_used = no spatial data used. For each disagreement write one
JSON line {"n", "field", "verdict": "A"|"B"|"both"|"neither", "source": "full_text"|"abstract_only"|"repository",
"evidence"}. Use "both" only when the two values are equally correct under the codebook. A and B are in random order, so
judge each on the source alone. Do not query spatial.kilianmaire.com or any spatial atlas tool, connector or GitHub
repository, and do not open the project folder. Never call biorxiv.org, never bypass a bot check, never execute
downloaded content.
