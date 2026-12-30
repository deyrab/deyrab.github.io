# bastien-s-lemaire.com

Personal website of Bastien S. Lemaire. GitHub Pages hosts it for free and republishes it after every change.

## Edit the site

**With forms:** go to [app.pagescms.org](https://app.pagescms.org), sign in with GitHub and open this repository.

| I want to… | Go to |
|---|---|
| Add or correct a paper | Publications (new ORCID works arrive by themselves) |
| Post news, short or long | News → New entry |
| Expand a post that came from Bluesky | News → open it, edit, save |
| Add a student | Team → Team members → New entry |
| Move someone to Past members | Team → Team members → set to **past**, add the years |
| Advertise or close a position | Team → Open positions |
| Change my introduction or photo | Page texts → Home page |
| Change my email or profile links | Contact and links |

Save, and the live site updates by itself, usually within a couple of minutes. Upload pictures as JPG or PNG; they are resized automatically. To keep something off the site for now, switch on **Hidden**.

### What updates by itself

Once a day, and after each edit, the site checks two places:

- **ORCID:** new works with a DOI are added to Publications. A preprint is hidden once the matching paper arrives.
- **Bluesky:** your own posts containing **#labnews** are added to News, with their first picture. Other posts are ignored.

Only new items are added. Anything you edit, hide or delete stays that way. The settings are at the top of `scripts/sync.py`.

GitHub pauses this daily check after 60 days without any change to the repository. To restart it, open **Actions → Publish website → Enable workflow**.

**With text files:** the forms edit the same files you can edit here on GitHub (open a file, then click the pencil).

- `content/news`, `content/publications`, `content/research`, `content/people`, `content/positions`: one file per item
- `content/_index.md`: home page
- `data/site.yml`, `data/collaborators.yml`: contact details, links, collaborators
- `assets/images`: pictures

To undo a change, open **Commits** on GitHub, find the change and revert it.

## First-time setup

1. Create a public GitHub repository named `deyrab.github.io` and add these files, including `.pages.yml` and the `.github` folder.
2. In **Settings → Pages**, set **Source** to **GitHub Actions**.
3. In the **Actions** tab, run **Publish website**. The site appears at `https://deyrab.github.io/`.
4. Sign in to [app.pagescms.org](https://app.pagescms.org) with GitHub and give it access to this repository only.

## Connect bastien-s-lemaire.com

The domain is registered with BookMyName (Scaleway) and has to be renewed there. Its DNS is currently run by Hostinger (`ns1.dns-parking.com`), so it must be moved before the Hostinger plan ends.

1. In **GitHub → Settings → Pages → Custom domain**, enter `bastien-s-lemaire.com` and save.
2. At BookMyName, use BookMyName's own name servers and create these records:
   - four `A` records for the domain itself: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - a `CNAME` for `www` to `deyrab.github.io`
   - mail records only if an address @bastien-s-lemaire.com is in use
3. Wait for the change to spread (up to 24 hours), then tick **Enforce HTTPS** on GitHub.
4. Run **Publish website** once more from the **Actions** tab.
5. Only then let the Hostinger plan end. **Keep renewing the domain itself at BookMyName.**

## Preview on your own computer (optional)

`pip install hugo==0.172.1`, then `hugo server` in this folder.
