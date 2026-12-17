# CV Tailor

Generates an ATS-friendly, one-page PDF résumé tailored to a specific job posting.

You keep a single JSON file with your full professional history. For each job posting, the tool asks Gemini to select and rewrite the most relevant experience, projects and skills (without inventing anything), renders the result into an HTML template, and prints it to PDF with Playwright.

```
job posting ──► Gemini (tailorCV) ──► JSON ──► Jinja2 (renderHTML) ──► HTML ──► Playwright (creadorPDF) ──► PDF
```

## Project structure

```
.
├── orquestador.py              # CLI entry point: runs the whole pipeline
├── src/                        # Pipeline modules
│   ├── tailorCV.py             # Calls Gemini and normalizes its JSON output
│   ├── renderHTML.py           # Fills the Jinja2 template with the tailored data
│   └── creadorPDF.py           # Prints the HTML to a one-page PDF (Playwright)
├── templates/
│   ├── cv_template_base.html   # Jinja2 résumé template (CSS inlined)
│   └── resume-base.css         # Reference stylesheet the template's CSS comes from
├── data/
│   ├── job_data.example.json   # Placeholder for your base CV data
│   ├── job_data.json           # Your real data (git-ignored)
│   └── cv_template_structure.json  # JSON shape Gemini must return
├── scripts/
│   ├── ordenar.py              # Sorts generated CVs into MM-YYYY folders
│   └── probar_gemini.py        # Checks the API key and lists available models
└── docs/
    └── html_pdf_structure_summary.json  # Notes on the HTML template structure
```

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS

pip install -r requirements.txt
playwright install chromium
```

Create your base CV data from the example and fill it in:

```bash
cp data/job_data.example.json data/job_data.json
```

Set your Gemini API key (get one at [Google AI Studio](https://aistudio.google.com/apikey)):

```powershell
$env:GEMINI_API_KEY = "your_key"      # PowerShell
```
```bash
export GEMINI_API_KEY="your_key"      # Bash / Zsh
```

Optionally, set `GEMINI_MODEL` to force a specific model. Otherwise the tool tries a list of models in order and falls back to the next one if a model is unavailable or rate-limited.

## Usage

```bash
# Job posting saved in a text file
python orquestador.py oferta.txt cv_empresa_puesto

# Or paste the posting text directly
python orquestador.py "We are looking for a QA Engineer with Playwright..." cv_empresa_qa
```

The second argument is the output file name (the `.pdf` extension is optional). It defaults to `CV_Facundo_Tailored.pdf`. The PDF is written to the current directory.

### Sorting generated CVs

`scripts/ordenar.py` moves every `.html` and `.pdf` in a folder into `MM-YYYY/` subfolders based on each file's modification date:

```bash
python scripts/ordenar.py                 # sort the current directory
python scripts/ordenar.py . --dry-run     # preview without moving anything
```

These month folders hold personal data and are git-ignored.

### Rendering an existing HTML to PDF

```bash
python src/creadorPDF.py my_cv.html my_cv.pdf
```

## Privacy

Your real CV data (`data/job_data.json`), the generated PDFs/HTMLs and the month folders are listed in `.gitignore` and never get committed. Note that the contents of `job_data.json` are sent to the Gemini API on every run.
