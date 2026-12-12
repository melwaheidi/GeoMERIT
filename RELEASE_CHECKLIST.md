# Release and submission checklist (SoftwareX)

Steps marked **[you]** need your own accounts or decisions.

## Before release

1. **[you] Funding eligibility.** Ask the Deanship of Scientific Research to
   confirm in writing that a SoftwareX Original Software Publication satisfies
   clause (b) of the ORF contract ("Article Type: only Original Research").
2. **[you] Version number.** This release is prepared as `v2.0.0` (the
   scoring formula changed). Confirm it, then set the same value in
   `src/geomerit/__init__.py`, `pyproject.toml`, `CITATION.cff`
   (`version`, `date-released`), `.zenodo.json` and `CHANGELOG.md`, and in
   row C1 of the code metadata table of the manuscript.
3. **[you] Public copies of earlier manuscripts.** Make sure no manuscript
   file (for example an earlier .docx) is in the public repository or any
   Zenodo record. Delete it from the repository and, if possible, from its
   history before submission, because the similarity check must stay at or
   below 25% (contract clause e).

## Release

4. **[you]** Replace the contents of `https://github.com/melwaheidi/GeoMERIT`
   with this folder (keep the git history if you wish) and push.
5. Confirm on GitHub that `README.md` renders, the licence is detected as MIT
   (`LICENSE.txt`), and a "Cite this repository" button appears.
6. **[you]** Create an annotated tag and a GitHub release:
   `git tag -a v2.0.0 -m "GeoMERIT v2.0.0"` then `git push origin v2.0.0`.
7. **[you]** With the Zenodo GitHub integration enabled, publishing the
   release creates a new Zenodo version and DOI. Put that DOI or the tagged
   GitHub release URL in row C2 of the code metadata table.

## Submission

8. Run `python reproduce.py` on a clean copy; it runs the tests and must
   finish without errors.
9. **[you]** Run the similarity check required by the Deanship on the final
   manuscript.
10. **[you]** Submit to SoftwareX as an Original Software Publication with the
    manuscript, the supplementary file, the three figure files and the cover
    letter. SoftwareX copies the accepted code version to its own GitHub
    organization.
11. After publication, submit the ORF claim within three weeks of the article
    appearing in Web of Science (not as Early Access), quoting the agreement
    number in the email subject and file names.
