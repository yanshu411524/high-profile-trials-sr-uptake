# Upload to GitHub

The repository contents are ready. Replace `<user>` and `<repo>` with the GitHub account and repository name.

```bash
cd "BMC Medical Research Methodology/GitHub_data_code"
git init
git add .
git commit -m "Data and code for the trial-uptake meta-epidemiological study"
git branch -M main
git remote add origin https://github.com/<user>/<repo>.git
git push -u origin main
```

If the repository already exists with a README, pull/rebase before pushing:

```bash
git pull --rebase origin main
git push -u origin main
```

The GitHub web upload can also drag the contents of this folder. Keep the folder structure: `data/`, `data/prelock/`, `forms/`, `code/`, `outputs/`.

Before pushing, confirm that `.openalex_key` and any `._*` files are not included. The `.gitignore` already excludes them.
