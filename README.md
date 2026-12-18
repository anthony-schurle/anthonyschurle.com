# Anthony Schurle · Academic website

The homepage is a static HTML page with local fonts, a portrait, and a pair of inline graph diagrams. The checkbox highlights a two-edge switch. It needs no JavaScript, database, API keys, or build tools. The PDF at `assets/CV.pdf` keeps the existing public address.

## Preview and edit

Open `index.html` in a browser. For an HTTP preview, run the following in the project root and open [the local site](http://127.0.0.1:8000).

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Edit the copy and graphs in `index.html`, and the typography and responsive layout in `styles/style.css`. The font licenses are in `assets/fonts/`. The italic face is used only for the CV. For a new public asset, add its path to the allowlist in `deploy/sync.py` and update the installed copy before switching to a release that references it.

## Update the CV

Edit `cv/Anthony-Schurle-CV.tex`. The file uses XeLaTeX and the included fonts. Check the intended degree wording, the date of the GPA, and the course terms whenever the academic record changes. From the project root, run the following with TeX Live and latexmk installed.

```sh
(cd cv && latexmk -xelatex -halt-on-error -interaction=nonstopmode Anthony-Schurle-CV.tex)
cp cv/Anthony-Schurle-CV.pdf assets/CV.pdf
```

Open the PDF and check that it fits on one page. Commit the source and the published PDF together. The VPS serves the compiled PDF directly.

## Review changes

Run these checks with Python 3.9+ and Git. The tests use a temporary repository and do not contact the live site.

```sh
python3 -B deploy/sync.py --check .
python3 -B -m unittest discover -s tests -v
```

Check the header, portrait, course rows, and graph labels at phone and desktop widths. Tab through the links and press Space on **Highlight changed edges**. The two horizontal edges should become dashed, the two new vertical edges should become thicker, and a text explanation should appear. Open the CV, email, and both GitHub links.

## Deployment

The [Ubuntu and Nginx guide](deploy/README.md) covers initial setup, verification and rollback. Once enabled, the VPS checks the public `main` branch every two minutes. Other branches, including `academic-homepage`, are for review. Merge only files intended for the public site.

The deployment account copies a fixed list of static files. The web root excludes the Git cache, deployment scripts, tests and editable CV source. The original full-size portrait remains in Git history. The homepage loads the smaller JPEG.
