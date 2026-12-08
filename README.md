# Website editor

Make and edit a personal website without writing any HTML. The site is hosted for free by
[GitHub Pages](https://pages.github.com); this editor runs on your own computer, shows a live
preview while you type, and puts your changes online when you press **Publish**.

It makes a single clean page: your name, photo and introduction, then news, papers or projects
(each with a picture or a short looping video), experience and education.

## Get started

You need a free [GitHub account](https://github.com/signup), and on your computer:

- **Git**: [git-scm.com](https://git-scm.com/downloads) (on Windows, "Git for Windows")
- **Python 3.8 or newer**: [python.org](https://www.python.org/downloads/). On Windows, tick
  **"Add python.exe to PATH"** in the installer.

1. **Make the repository that will hold your website.** On GitHub, create a new **public**
   repository named `your-username.github.io` (use your real username) and leave it empty.
   [Create it here](https://github.com/new).

2. **Get the editor and start it.**

   **Windows** (Command Prompt or PowerShell):

       git clone https://github.com/RiadAhmed-prog/site-editor.git
       cd site-editor
       start-editor.bat

   In PowerShell, type `.\start-editor.bat`. Later you can simply double-click `start-editor.bat`
   in the folder, or run `install-desktop-icon.bat` once to get a "Website Editor" shortcut on
   your desktop. Do not use `start-editor.sh` on Windows: that one is for macOS and Linux.

   **macOS** (Terminal):

       git clone https://github.com/RiadAhmed-prog/site-editor.git
       cd site-editor
       ./start-editor.sh

   Later you can double-click `start-editor.command` in Finder.

   **Linux**:

       git clone https://github.com/RiadAhmed-prog/site-editor.git
       cd site-editor
       ./start-editor.sh

   `./install-desktop-icon.sh` adds a "Website Editor" icon to the app menu and desktop.

   On every system, the first start sets up the one thing the editor needs (Pillow, for
   pictures), then opens the editor in your web browser. Keep the window it started in open
   while you edit.

3. **Connect.** The page that opens asks for your GitHub username and your name. Press
   **Connect**. The editor downloads your repository and puts a starter site in it.

4. **Make it yours, then press Publish.** About a minute later your site is live at
   `https://your-username.github.io`.

**Already cloned an earlier version?** Run `git pull` inside the `site-editor` folder to get
the newest one.

### Signing in to GitHub

Publishing uses the GitHub sign-in already on your computer (an SSH key, or a saved login).
If Publish says GitHub did not accept the sign-in, create an access token and paste it into the
**Settings** tab:

- quickest: a [classic token](https://github.com/settings/tokens/new?scopes=public_repo&description=Website%20editor)
  with the `public_repo` box ticked;
- most careful: a [fine-grained token](https://github.com/settings/personal-access-tokens/new) limited to your
  website repository, with "Contents: Read and write".

The token is kept in a private file on your computer. It is never written into your website.

## Using the editor

The left side has a tab for each part of the site. The right side shows your site as visitors
will see it and updates a moment after you type. "Computer" and "Phone" switch the preview size.
A short guide opens the first time; **? Help** in the top bar brings it back.

- **Save:** there is no Save button. Every change is saved on your computer automatically.
- **Pictures, videos, your CV:** drag the file from a folder onto a dashed box (or click the box
  to choose it). Photos are cropped to a square, paper pictures to a wide 16:9 shape. Videos are
  converted when needed so they play everywhere and fit GitHub's size limit; the page shows a
  4-second silent loop and plays the whole video when clicked. Videos need
  [ffmpeg](https://ffmpeg.org) installed.
- **Add, reorder, delete:** use the dashed **+ Add …** button, and **Up**, **Down**, **Remove** on
  each item. Removed something by mistake? Press **Undo** in the black message at the bottom, or
  **Ctrl+Z** (⌘Z on a Mac). That also undoes design changes.
- **Rename or hide a part:** the box at the top of each tab is the heading on your page (for
  example, rename "Selected publications" to "Projects"; the tab follows). **Hide this part**
  leaves it off the website without deleting anything.
- **Bold, italic, links:** select words and press **Bold**, **Italic** or **Link**. To change or
  remove a link, click on it and press **Link**. In the introduction and text sections, **Enter**
  starts a new paragraph, and pasting several paragraphs keeps them apart.
- **Links under your name:** "Text shown" is what visitors see; "Goes to" is where the link
  leads. Typing an e-mail address as the text fills in the address too.
- **Add your own sections:** press **+ New section** in the row of tabs to add a part to your
  page, like Awards, Teaching, Talks or Skills. Each one gets its own tab. Choose whether it
  holds a list of lines (like Education) or paragraphs of text, and use **Move up** / **Move
  down** to place it on the page. **Remove this section** deletes it (with Undo).
- **Change the look: the Design tab.**
  - **Ready-made looks** (Classic, Modern, Elegant, Academic, Night) set several choices in one
    click; everything stays changeable afterwards.
  - **Layout:** *One page* (the classic style), *One page with a menu* (a menu bar at the top
    that jumps to each part), *Separate pages* (the menu shows one part at a time), or
    *Sidebar* (photo, name and menu in a column on the left). On phones the menu folds into a
    **Menu** button with a drop-down list.
  - **Colors:** the color of links and highlights (8 ready colors or any color), and a light,
    dark or automatic background (automatic follows each visitor's device).
  - **Fonts and sizes:** four font sets, smaller/normal/larger text, narrow/normal/wide page.
  - **Photo:** square, rounded or circle; on the left or right; show or hide paper pictures.
  - **Parts of the page:** rename any heading (e.g. "Selected publications" → "Projects"), hide a
    part without deleting it, give it a shorter name in the menu, and move it up or down.
  - **Footer and browser tab:** your own footer line, "Last updated" on or off, and the title in
    the browser tab.
  - **Back to the standard look** resets the design (with Undo); your text is untouched.
- **Settings** has your website address, the GitHub connection and the phone-number rule.

### Publishing

Nothing goes online until you press **Publish** (top right). It lists what changed, warns about
anything still left from the starter site (the grey photo, example links), sends it to GitHub, and waits until the website shows the new version. If something goes wrong it says so
in plain words, and your changes stay saved on your computer.

**Undo unpublished changes** puts the editor back to what is online now.

If a brand-new site never appears, open your repository on GitHub → Settings → Pages, and under
"Build and deployment" choose "Deploy from a branch" with the `main` branch.

### Using it on a second computer

Clone the editor there, start it, and connect with the same username. Because the repository
already has your site, the editor downloads it instead of installing the starter site.

## Safety rules built in

- **Only website files are published**: `index.html`, `style.css`, `script.js`, `_content/`,
  `assets/`, `videos/` and your CV. Anything else you keep in the website folder stays on your
  computer, as do hidden files and files ending in `.db`, `.env`, `.key` and similar.
- **Phone numbers are refused** unless you allow them in Settings, because public pages get
  scanned for them.
- **Commits use a private e-mail address** (`you@users.noreply.github.com`) unless you give one.
- The editor only listens on your own computer (`127.0.0.1`).

### Where things are kept

| What | Where |
| --- | --- |
| Your website (a normal git repository) | `Websites/<repository name>` in your home folder, or the folder you chose |
| Which site is connected | `~/.local/share/site-editor/config.json` |
| GitHub token, if you saved one | `~/.local/share/site-editor/github-token` (readable only by you) |
| The last 200 versions of your page text | `~/.local/share/site-editor/backups/` |
| Log, for when something goes wrong | `~/.local/share/site-editor/editor.log` |

`~` is your home folder: `C:\Users\you` on Windows, `/Users/you` on macOS, `/home/you` on Linux.
Nothing personal is stored in the editor's own folder, so you can share or update it freely.

## For developers

No build step and no framework: Python's standard library on the server, plain ES modules in
the browser. Pillow is the only dependency.

    editor.py              entry point
    site_editor/
      config.py            paths, per-user settings, the connected website folder
      build.py             site.json -> index.html (the page layout lives here)
      content.py           loading, checking and saving site.json
      media.py             photo, pictures, videos, CV
      gitops.py            what changed, publish, undo
      link.py              connecting a repository, installing the starter site
      server.py            the local web server and its /api/ routes
    static/                the editor page
      js/main.js           start here
      js/store.js          the shared `site` object and editor state
      js/dropzone.js       the drag-and-drop box
      js/tabs/             one module per tab; js/tabs/index.js lists them
    template/              the starter site copied into a new repository
    tests/                 python3 -m unittest discover -s tests -v   (on Windows: py -3 -m ...)

How a change travels: the page edits the `site` object → `POST /api/content` → `content.py`
checks it and writes `_content/site.json` → `build.py` rewrites `index.html` → the preview
reloads. Publish is `git add` of the website files, `commit`, `push`.

- **Change the look of a site:** most people use the Design tab. Its choices are stored under
  `"theme"` in `site.json`, and `site_editor/themes.py` turns them into a small `<style>` block
  (and, for layouts with a menu, a small script) inside `index.html`, on top of the site's own
  `style.css`. With every choice at its default nothing is added. For anything else, edit
  `style.css` in the website folder; `template/style.css` is only the starting point for new sites.
- **Change the page structure:** `site_editor/build.py` (one function per part; `build()` puts
  them together for each layout).
- **Sections people add** are stored in `site.json` under `"sections"` (each with `id`, `title`,
  `layout` = `rows` or `text`, `items`, `paragraphs`), `"order"` lists the parts top to bottom,
  `"hidden"` the parts not shown, and `"menu_labels"` shorter names for the menu.
  The editor side is `static/js/tabs/sections.js`; the page side is `render_custom()` in `build.py`.
- **Add a built-in tab to the editor:** write `static/js/tabs/yours.js` exporting
  `{ id, label, anchor, render }` and add it to `static/js/tabs/index.js`. If it stores new
  fields in `site.json`, render them in `build.py`.
- **Text syntax** stored in `site.json` (the editor hides it): `**bold**`, `*italic*`,
  `[words](address)`, and `x_{sub}` for subscripts.
- **Try things without touching a real site:**
  `SITE_EDITOR_HOME=/tmp/se-data SITE_EDITOR_SITES=/tmp/se-sites python3 editor.py --port 8800`
  starts a separate, empty editor. In the connect box you can type the path of a local bare
  repository (`git init --bare /tmp/fake.git`) instead of a GitHub name.
- `python3 editor.py --repo <folder>` opens a website folder for one run without connecting it.

The tests need no internet and never touch your real site: a temporary bare repository plays
the part of GitHub.
