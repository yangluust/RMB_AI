# Quote date alignment audit

- Apply econ-research-workflow. Read the root AGENTS.md, docs/specification.md and the root docs/fd_quote_alignment_handoff.md.
- This isolated module audits the nine received-pillar/calendar mismatches affecting eighteen daily FD dates. Its outputs are analysis views, not raw quotes or a replacement FD series.
- Run `code/audit_quote_alignment.py --config config/quote_alignment.json`, then `code/verify_quote_alignment.py`, using the bundled Python runtime recorded in output/run_metadata.json.
- Input workbooks, existing daily FD, model code, configuration and scientific outputs remain immutable. The before-state hashes are output/audit/protection_before.json.
- Output grain and units are documented in docs/specification.md and in the generated actual-data codebook. Do not hand-edit generated audit counts or reports.
- Received night_change is an interval ratio ending on the next workbook date. If China has an intervening fixing, this ratio cannot be relabelled as its single-night factor. The raw spot close table has a different quotation contract from the received Tokyo 17:30 close and cannot be substituted without verification.
- No carry-forward, interpolation, zero fill, source-index relabelling or substitution of official fixing rates for market quotes is implemented. These choices would require a new economic specification.
- Missing quotes are listed at their required date, local clock and units in output/missing_quote_requests.csv. Values remain missing. Future quotes need provenance, timestamp and vintage, plus compatible basket weights/rescaling; accepting a quote does not by itself authorize replacing the current FD or rerunning downstream regressions.
- Current numerical FD recovery is blocked by missing source quotes. SOURCE_MANIFEST.csv describes the isolated audit; the parent preset's inventory remains a preserved current-result inventory.
