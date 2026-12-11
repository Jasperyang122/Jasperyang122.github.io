# English CV

The website PDF is generated from `cv.md` by `build_pdf.py`. Edit the Markdown
to update the CV. Keep the separate print version out of `public/`.

The layout uses A4 pages, 11.5-point Times New Roman body text, a two-column
contact block with a website link, and a right-aligned date column. Research
interests precede education and publications. Conference presentations start on
a new page, followed by research experience, selected honors, and skills.

Update the Markdown first, then use Python with ReportLab and the installed
Times New Roman fonts. For the current release:

```powershell
python documents/cv/build_pdf.py
python documents/cv/check_pdf.py --pages 2
```

For later versions, specify a date and output path with `--updated` and
`--output`, then pass the corresponding `--updated` and `--pdf` values to the
checker. Render every page and inspect wrapping, section headings, dates, and
links. The conference list distinguishes accepted presentations from completed
ones. Published citations retain indexing and JCR quartile labels recorded in
`journal_rankings.json`.

Update `content/cv.md` to point to the verified PDF. Publication
still requires the user's instruction to publish.

Earlier drafts are not the source of the website PDF and should not be staged
for publication.
