from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


def html_to_pdf(html_file: Path, output_pdf: Path, one_page: bool = True) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(html_file.resolve().as_uri())
        page.emulate_media(media="screen")

        if one_page:
            page.add_style_tag(
                content="""
                    html, body {
                        margin: 0 !important;
                        padding: 0 !important;
                    }

                    body > :not(.page) {
                        display: none !important;
                    }

                    .page {
                        margin: 0 !important;
                    }
                """
            )
            width = page.evaluate("document.querySelector('.page').getBoundingClientRect().width")
            height = page.evaluate("document.querySelector('.page').getBoundingClientRect().height")
            page.pdf(
                path=str(output_pdf),
                width=f"{width}px",
                height=f"{height}px",
                margin={"top": "0", "right": "0", "bottom": "0", "left": "0"},
                print_background=True,
            )
        else:
            page.pdf(path=str(output_pdf), format="A4", print_background=False)
        browser.close()


def main() -> int:
    if len(sys.argv) != 3:
        print("Uso: python creadorPDF.py archivo.html salida.pdf")
        return 1

    html_file = Path(sys.argv[1])
    output_pdf = Path(sys.argv[2])

    if not html_file.exists():
        print(f"No existe el archivo HTML: {html_file}")
        return 1

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    html_to_pdf(html_file, output_pdf, one_page=True)
    print(f"PDF creado: {output_pdf}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())