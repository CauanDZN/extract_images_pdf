from pathlib import Path
import fitz  # PyMuPDF

DPI = 300  # resolução do raster (FULL e blocos)

def processar_pdf(pdf_path: Path) -> int:
    """
    Para cada página:
      1) Salva um raster da página inteira (pega o 'fundo/background');
      2) Extrai TODAS as imagens embutidas (inclui duplicadas);
      3) Recorta blocos de imagem e desenho (vetores) — onde ícones costumam estar.
    Tudo vai para uma única pasta: <nome_do_pdf>_export.
    """
    out_dir = pdf_path.with_name(f"{pdf_path.stem}_export")
    out_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    zoom = DPI / 72.0
    mat = fitz.Matrix(zoom, zoom)
    salvos = 0

    for num_pagina in range(len(doc)):
        pagina = doc[num_pagina]

        # 1) Raster da página inteira (pega o "background" na prática)
        try:
            full_pix = pagina.get_pixmap(matrix=mat, alpha=False)
            full_name = out_dir / f"page{num_pagina+1:03d}_FULL.png"
            full_pix.save(str(full_name))
            salvos += 1
        except Exception:
            pass

        # 2) Imagens embutidas (XObjects) - inclui duplicadas, sem frescura
        try:
            imagens = pagina.get_images(full=True)
            for j, info in enumerate(imagens, start=1):
                xref = info[0]
                try:
                    dados = doc.extract_image(xref)
                    if not dados:
                        continue
                    ext = dados.get("ext", "png")
                    conteudo = dados.get("image", b"")
                    nome = out_dir / f"page{num_pagina+1:03d}_EMB_{j:03d}_{xref}.{ext}"
                    with open(nome, "wb") as f:
                        f.write(conteudo)
                    salvos += 1
                except Exception:
                    continue
        except Exception:
            pass

        # 3) Blocos de imagem e desenho (vetores) — ícones normalmente estão aqui
        try:
            raw = pagina.get_text("rawdict")
            idx = 0
            for b in raw.get("blocks", []):
                t = b.get("type")
                # 1 = imagem raster presente na página; 2 = desenho (vetorial)
                if t not in (1, 2):
                    continue
                bbox = b.get("bbox")
                if not bbox:
                    continue
                rect = fitz.Rect(bbox)
                if rect.width <= 0 or rect.height <= 0:
                    continue
                try:
                    pix = pagina.get_pixmap(matrix=mat, clip=rect, alpha=False)
                    subtipo = "IMG" if t == 1 else "DRAW"
                    idx += 1
                    nome = out_dir / f"page{num_pagina+1:03d}_BLK_{subtipo}_{idx:03d}_{pix.width}x{pix.height}.png"
                    pix.save(str(nome))
                    salvos += 1
                except Exception:
                    continue
        except Exception:
            pass

    doc.close()
    return salvos


def main():
    pdfs = sorted(Path.cwd().glob("*.pdf"))
    if not pdfs:
        print("Nenhum PDF encontrado na pasta atual. Coloque o(s) PDF(s) aqui e rode de novo.")
        return

    total = 0
    for pdf in pdfs:
        print(f"Processando: {pdf.name}")
        total += processar_pdf(pdf)

    print(f"Arquivos gerados (somando todos os PDFs): {total}")


if __name__ == "__main__":
    main()
