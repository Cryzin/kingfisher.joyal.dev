# Kingfisher website

Source for https://kingfisher.joyal.dev, the site for the Kingfisher Android app.
It is plain HTML and CSS with one small script (it reads the download list). There are no
third-party requests, no cookies and no analytics, and the pages carry a strict
Content-Security-Policy.

```
site.json          settings you edit (domain, optional repo URL and contact email)
downloads/         put versioned APKs here, e.g. Kingfisher-1.0.apk
build.py           renders src/ into dist/ (Python standard library only)
src/               pages, partials, css, js, images
.github/workflows  builds and deploys to GitHub Pages on every push to main
```

## Settings

Open `site.json` and fill in:

| Key | Required | What it does |
|---|---|---|
| `contact_email` | no | Adds a Contact link in the footer and a Contact section in the privacy policy. It is public. Leave empty to show neither. |
| `domain` | yes | Used for canonical links, the sitemap and social tags. |
| `app_repo` | no | URL of the app's GitHub repo. Adds a "Source and releases" link in the footer, and with no email set, the privacy policy points to it for questions. |

The deploy fails on purpose if a required value is empty (`python3 build.py --strict`).

## Publishing a new APK

1. Take the signed release APK from the app's GitHub build (Actions run artifact, or the release page).
2. Rename it with the version in the name: `Kingfisher-1.0.apk`, then `Kingfisher-1.1.apk` and so on.
   The name needs a version like `1.0` or `1.0.1`. A file without one is skipped with a warning.
3. Put it in the `downloads/` folder of this repo, commit and push to `main`.

That is all. On every deploy `build.py` reads the folder and writes `downloads/latest.json` with the highest
version, its release date (the date of the file's last commit, UTC), size and SHA-256. The page shows them in the
Download section, the **Get Kingfisher** button starts that download, and older APKs are listed as earlier versions.

Optional: add `downloads/notes-1.1.txt` with one release note per line. It shows under the download as "What is new".

Keep each APK under 100 MB, which is GitHub's per-file limit, and remember that every APK stays in git history.

## Publish on kingfisher.joyal.dev

1. Create a public repo (for example `kingfisher-site`) and push this folder to `main`.
2. Repo Settings, Pages, Build and deployment, Source: **GitHub Actions**.
3. At your DNS provider for joyal.dev add a record: type `CNAME`, name `kingfisher`,
   value `<your-github-username>.github.io`. Do not use a wildcard record.
4. Back in Settings, Pages, set the custom domain to `kingfisher.joyal.dev`.
   When the certificate is issued, turn on **Enforce HTTPS**.
5. Optional but recommended: verify joyal.dev under your GitHub account settings, Pages,
   so nobody else can claim the subdomain if the DNS record is ever left dangling.

The `CNAME` file in `src/` is kept for tools that read it. With Actions-based
deploys, GitHub uses the custom domain from the Settings page.

## Work on it locally

```
python3 build.py                  # warns about empty settings, still builds
cd dist && python3 -m http.server 8000
```

Open http://localhost:8000. The page CSP forbids inline styles and scripts, so use
classes in `src/css/site.css` and code in `src/js/site.js`.

## Keeping it in step with the app

- **Version:** nothing to edit. It comes from the APK file name in `downloads/`.
- **Licenses:** `src/licenses.txt` is a copy of the app repo's `THIRD_PARTY_LICENSES.txt`.
  Copy it again after running `python3 tools/gen_licenses.py` in the app repo.
- **Privacy policy:** `src/privacy.html` describes the app as of 1.0 (permissions, what is
  stored, what is sent). Update it whenever the app adds a permission, a library that
  talks to the network, or any analytics. It is written from the app's code, but it is not
  legal advice, and some stores require specific wording, so read it once before you submit.
- **Screens:** the phone pictures are drawn in HTML and CSS (`src/partials/phone_*.html`).
  Replace them with real screenshots once the app runs on a phone.

## Images

`src/img/` holds the app icon (PNG sizes and the SVG originals), the favicon and the
1200 by 630 social card. The name and the artwork are yours to use as you like.

The phone mockups use a concert photo from Pixabay (file name `thekaleidoscope-concert-3387324`),
cropped into `concert-portrait.jpg` and `concert-landscape.jpg`. The Pixabay Content License does not
require attribution. It does not allow selling the photo on its own, using recognisable people in a
misleading way, or using it for a trademark. Keep the Pixabay page URL for the photo with your records.
