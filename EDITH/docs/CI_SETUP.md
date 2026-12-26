# First Windows CI run from an Android phone

Repository root must contain `.github/`, `desktop/`, `docs/` (the CONTENTS of the EDITH folder).

1. In the phone browser, create a new **private** repository on github.com.
2. Add file > Upload files: upload `EDITH_stage2_5_final.zip` itself. Commit.
3. Code > Codespaces > Create codespace. In its terminal run:

       unzip -q EDITH_stage2_5_final.zip && cp -a EDITH/. . && rm -rf EDITH EDITH_stage2_5_final.zip && git add -A && git commit -m "EDITH stage 2.5" && git push

4. Actions tab: the push starts "tests". To rerun: tests > Run workflow.
5. Open the run. The summary shows the report. Under Artifacts, download `ci-report`
   (report, test log, install log). If a button is missing, turn on "Desktop site".
6. Stop the codespace when done, to save its free allowance.

Green means: 17 run, 17 passed, 0 failed, 0 skipped.
The GUI tests run offscreen on Windows Server. They do not check appearance,
mouse or keyboard use, Windows 11, Wi-Fi, firewall or a real phone.
