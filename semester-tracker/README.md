# Semester Assignment Tracker

A single-file planner for a semester of graduate statistics coursework, written in plain HTML, CSS and JavaScript with no libraries.

**[Live demo](https://kendall-g-9.github.io/Kendall-Grimes-Projects/semester-tracker/)** · or download [`index.html`](index.html) and open it in a browser

![Semester tracker](images/tracker.png)

## Features

- Every homework, quiz, exam and discussion across five courses, grouped by month and color-coded by class
- A "due soon" ticker and warnings at 7 days, 3 days, tomorrow and today
- Filters by class, assignment type and completion, plus search
- Per-class progress bars as assignments are checked off
- Add and edit assignments, or bulk-import them one per line (`CLASS | Title | Type | YYYY-MM-DD`)
- Saved in the browser's `localStorage`

## Roadmap

The import panel has placeholders for reading assignments straight from a calendar screenshot or a syllabus PDF with an LLM. Those buttons currently load sample data; the parsing itself is not built yet.
