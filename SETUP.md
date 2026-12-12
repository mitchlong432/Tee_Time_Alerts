# Setup (about 15 minutes)

## 1. Install ntfy on your phone
1. Install **ntfy** from the App Store or Google Play (free).
2. Open it, tap **+**, and subscribe to a private topic. Make up a long, unguessable name, such as `austin-golf-7f3k9x2q`. Anyone who knows the name can read your alerts, so treat it like a password.

## 2. Put the project on GitHub
1. Create a new **public** repository (public repos get unlimited free Actions minutes). Nothing sensitive is stored in the code.
2. Upload every file from this folder, including the hidden `.github` folder. Easiest: unzip, then drag the contents into the repo page ("Add file" > "Upload files").

## 3. Add your topic as a secret
Repo **Settings > Secrets and variables > Actions > New repository secret**. Name: `NTFY_TOPIC`. Value: your topic name from step 1.

## 4. Allow the bot to save its notes
Repo **Settings > Actions > General > Workflow permissions** > choose **Read and write permissions** > Save.

## 5. Test it
Open the **Actions** tab, choose **Check tee times**, and click **Run workflow**. A green check means it worked. The log shows how many matching times it found. Alerts arrive only for new openings.

## Changing your preferences
Open `config-ui.html` in your browser, pick dates, times, course, and players, and copy the result. In GitHub, open `config.json`, click the pencil, paste, and commit. Or just ask me to do the edit.

## Good to know
- It checks every 10 minutes. GitHub may delay runs a few minutes, and GitHub pauses scheduled runs after 60 days without repo activity (the bot's saved notes usually count).
- A cancelled slot that reopens triggers a new alert.
- If the City of Austin changes its site, the run will fail and GitHub emails you. Send me the error and I'll fix it.
