# JobTracker

A personal command center for a job search, built as a single HTML file with React.

**[Live demo](https://kendall-g-9.github.io/Kendall-Grimes-Projects/job-tracker/)** · or download [`index.html`](index.html) and open it in a browser

![JobTracker dashboard](images/dashboard.png)

*Screenshot shows sample data. A fresh copy starts empty.*

## Features

- **Dashboard** — totals by stage, a pipeline breakdown, recent applications and upcoming follow-ups
- **Jobs** — list and board views across Wishlist → Applied → Interviewing → Offer, with priority, salary, dates, tags and which résumé/cover letter was sent
- **Contacts** — recruiters, hiring managers and referrals, with last-contacted and next-follow-up dates
- **Documents** — versioned résumés and cover letters, with duplication for tailoring to a role
- **Search** — one-click searches across LinkedIn, Indeed, Glassdoor, Levels.fyi and others, with saved searches
- **Notes** and **CSV / JSON export**
- Follow-up alerts for anything due in the next two days

## How it's built

- React 18 and Tailwind CSS from a CDN, with JSX compiled in the browser by Babel. No build step, no install.
- All data is saved to the browser's `localStorage` through a small `useLocalStorage` hook. Nothing is sent to a server.
