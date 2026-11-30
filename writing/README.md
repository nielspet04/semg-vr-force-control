# Thesis writing

`main.tex` is a compiling structural starter, **not the official KU Leuven thesis template**. Choose the official programme template with supervisors before final formatting; move the chapter content into it. The chapter files contain writing prompts, not completed thesis findings.

```text
main.tex       Starter LaTeX entry point
chapters/      Introduction through conclusion
appendices/    Reproducibility, instrument/protocol details, permitted supporting material
figures/       Curated shareable figures and generation provenance
 tables/       Curated shareable tables and generation provenance
build/         Ignored generated LaTeX output
```

The bibliography is `../literature/references.bib`. Add only verified citations. This starter uses BibTeX/natbib. Once a TeX distribution with `latexmk` is installed:

```bash
cd writing
latexmk -pdf -outdir=build main.tex
```

The first scaffold has no references, so bibliography tools may report that there are no citations; a PDF structure can be checked with `pdflatex -interaction=nonstopmode -halt-on-error -output-directory=build main.tex` after creating `build/`. LaTeX tooling is optional for development and is not run by the Python CI.

Each result should trace to data/code/configs and an experiment record. Separate methods, results, interpretation, and limitations. Do not paste identifiable participant material into appendices. Keep supervisor feedback in reviewed notes or a private collaboration channel.
