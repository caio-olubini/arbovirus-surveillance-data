#!/usr/bin/env python3
"""Gera defense_proposal.pdf a partir de defense_proposal.md.

O que fica entre `<!-- fora-do-pdf -->` e `<!-- /fora-do-pdf -->` não entra no
PDF. Hoje é o único bloco assim: o parágrafo do convite da banca, que é para
colar num e-mail, não para o documento da proposta.

Precisa do Google Chrome instalado. A conversão de markdown usa o pacote
`markdown`, que não é dependência do projeto, então o comando é:

    uv run --with markdown scripts/gerar_proposta_defesa.py
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MD = RAIZ / "defense_proposal.md"
PDF = RAIZ / "defense_proposal.pdf"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

FORA_DO_PDF = re.compile(
    r"<!--\s*fora-do-pdf\s*-->.*?<!--\s*/fora-do-pdf\s*-->", re.DOTALL
)

CSS = """
@page { size: A4; margin: 20mm 18mm 18mm 18mm; }
html { font-size: 11pt; }
body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #111; line-height: 1.45; }
h1 { font-size: 19pt; line-height: 1.25; margin: 0 0 6pt; }
h1 + p { font-size: 11.5pt; color: #555; margin: 0 0 18pt; padding-bottom: 12pt; border-bottom: 1px solid #ddd; }
h2 { font-size: 13pt; margin: 20pt 0 8pt; padding-top: 8pt; border-top: 1px solid #eee; }
p { margin: 0 0 9pt; text-align: justify; }
table { border-collapse: collapse; width: 100%; font-size: 9.5pt; margin: 8pt 0 14pt; }
th, td { border: 1px solid #d8d8d8; padding: 5pt 6pt; vertical-align: top; text-align: left; }
th { background: #f4f4f5; font-weight: 600; }
th:last-child, td:last-child { white-space: nowrap; }
"""


def main() -> int:
    try:
        import markdown
    except ImportError:
        print("falta o pacote markdown: rode com `uv run --with markdown`", file=sys.stderr)
        return 1

    if not CHROME.exists():
        print(f"Chrome não encontrado em {CHROME}", file=sys.stderr)
        return 1

    fonte = MD.read_text(encoding="utf-8")
    fonte, cortados = FORA_DO_PDF.subn("", fonte)
    if cortados == 0:
        print(
            "aviso: nenhum bloco `fora-do-pdf` encontrado no markdown. "
            "Se o parágrafo do convite deveria ficar de fora, confira os marcadores.",
            file=sys.stderr,
        )

    corpo = markdown.markdown(fonte, extensions=["tables", "sane_lists"])
    html = (
        '<!doctype html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n'
        "<title>Proposta de defesa</title>\n"
        f"<style>{CSS}</style>\n</head>\n<body>\n{corpo}\n</body>\n</html>\n"
    )

    with tempfile.TemporaryDirectory() as tmp:
        pagina = Path(tmp) / "defense_proposal.html"
        pagina.write_text(html, encoding="utf-8")
        saida = subprocess.run(
            [
                str(CHROME),
                "--headless",
                "--disable-gpu",
                f"--user-data-dir={tmp}/perfil",
                "--no-pdf-header-footer",
                f"--print-to-pdf={PDF}",
                pagina.as_uri(),
            ],
            capture_output=True,
            text=True,
        )
        if saida.returncode != 0:
            print(saida.stderr.strip(), file=sys.stderr)
            return saida.returncode

    print(f"{PDF.name}: {PDF.stat().st_size} bytes, {cortados} bloco(s) fora do PDF")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
