"""Regenerate every Coyote-1700 document artifact from the repo data.

    pip install -e ".[docs]"
    python -m coyote.frame.docs_src.build

Writes coyote/frame/figures/*.svg, coyote/frame/ASSEMBLY.md and coyote/frame/docs/*.pdf.
PNG intermediates go to coyote/frame/build/ (git-ignored).
"""

from __future__ import annotations

from coyote.frame.docs_src import assembly, figures, proposal_pdf


def main() -> int:
    figures.build_all()
    assembly.write_markdown()
    for path in (assembly.build_pdf(), proposal_pdf.build_pdf()):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
