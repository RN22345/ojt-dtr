# How to run OJT-DTR: guide for non-technical users

This guide tells you how to open and use the OJT-DTR system on an Android phone and in a web browser. You do not need technical knowledge.

NOTE: This guide is for the current test version (v1.0.0-rc.2, 2026-12-06). Push notifications are not in this version (section 5). For the full steps of each role, read `user-manual.md` (OJT and facilitator, mobile app) and `admin-manual.md` (admin, web app).

## 1. What you need

| Item | Details |
|---|---|
| Account | An email address and a password. The developer gives them to you. You cannot make your own account. |
| For the mobile app | An Android phone with Android 11 or later, and the app file `logbound-debug.apk` (about 20 MB) from the release page https://github.com/RN22345/ojt-dtr/releases. |
| For the web app | The developer's PC, with the web app started (section 4). |
| Internet | Necessary for the first login only. After that, the mobile app operates without internet. |

The accounts have three roles:

| Role | Where to use it |
|---|---|
| OJT (student) | Mobile app only |
| Facilitator | Mobile app only |
| Admin | Web app only |

If you log in with the wrong app for your role, the app shows a message and does not let you in.

## 2. Install the mobile app (Android)

1. On the phone, open the release page and download `logbound-debug.apk` from the newest release (under **Assets**). You can also get the file from the developer through Google Drive or a USB cable.
2. On the phone, open the file (usually in the **Downloads** folder or the **Files** app).
3. If the phone shows "For your security, your phone is not allowed to install unknown apps", tap **Settings**, turn on **Allow from this source**, then go back.
4. Tap **Install**. Wait until you see "App installed".
5. Tap **Open**. The app name is **OJT-DTR**.

If Google Play Protect shows a warning, tap **More details**, then **Install anyway**. The warning shows because the test app does not come from the Play Store.

To install a newer version, do the same steps. Your data stays on the phone.

## 3. Use the mobile app

### 3.1 Log in

1. Make sure that the phone has internet.
2. Type your email address and your password.
3. Tap **Log in**.

After the first login, the app opens also with no internet.

### 3.2 OJT: record your time

1. Tap the **DTR** tab at the bottom.
2. Tap **Time in** when you start work.
3. Tap **Time out** when you stop work.

- If the phone asks for the location permission, tap **Allow**. The app records where you were. If you do not allow it, the app still records the time.
- If your company requires a photo, the camera opens. Take a selfie and confirm it. If you close the camera, the time is not recorded. If you do not allow the camera, or the camera does not work, the app records the time with no photo and shows a message. The facilitator sees the label **No photo**.
- The list below the button shows your work sessions and hours.

### 3.3 Work with no internet

You can record your time with no internet. The app keeps the records on the phone and sends them when the internet comes back.

The bar at the top shows the sync status:

| Message | Meaning |
|---|---|
| All changes synced | The server has all your records. |
| 2 unsynced changes | Records wait on the phone. They go to the server when the internet comes back. In the list, these records show **Pending sync**. |
| No network | The phone has no internet. Continue to work normally. |
| Server not reachable | The server does not answer. The app tries again automatically. |
| 1 sync issue | The server did not accept a change. Tap the message to open **Sync issues** and see the cause. Then tap **Try again** or **Discard my change**. |

To send and get records immediately, pull the page down (pull-to-refresh).

### 3.4 Facilitator: see your OJTs

1. Log in with a facilitator account.
2. The **My OJTs** list shows your students.
3. Tap a name to see the time records of that student.
4. A record with the label **Doubtful time** was made when the phone clock was not correct. Check it with the student.

### 3.5 Log out

1. Open the **Profile** tab. The **Log out** button is at the bottom of the page. (The admin web app has its own **Log out** button in the page header.)
2. If records are not sent yet, the app shows a CAUTION with the number of records. If you tap **Log out and lose the changes**, these records are lost. If possible, tap **Cancel**, connect to the internet, wait for "All changes synced", then log out.

## 4. Use the web app (admin)

The web app is on the internet (GitHub Pages). It needs a network.

1. Open Chrome, Edge, or Firefox on any computer.
2. Go to `https://rn22345.github.io/ojt-dtr/`.
3. Log in with an admin account.

NOTE: If the page is blank after a new version, reload the page with Ctrl+F5.

## 5. What is not available yet

| Function | Status |
|---|---|
| Push notifications on the phone (when a facilitator decides) | Not in this version (D-77). The app shows the list of notifications and local reminders. |
| Change of the profile photo | Not in this version |
| Web app on the internet, Play Store or final release app | Stage S5 |

Reports, correction requests, export of the DTR as a PDF file, the profile page (with the contact number change), progress, and the admin pages (users, companies, batches, assignments, dashboard, CSV export, CSV import of users, audit log) are available. See `user-manual.md` and `admin-manual.md`.

## 6. Problems and solutions

| Problem | Solution |
|---|---|
| "The email or the password is not correct" | Check the email address and the password. Ask the developer to reset the password. |
| "Too many login attempts" | Wait 5 minutes, then try again. |
| "This account cannot use this app" | Your role uses the other app (section 1). |
| "This account is not active" | Ask the admin or the developer. |
| The app does not install | Make sure that the phone has Android 11 or later and that "Allow from this source" is on (section 2, step 3). |
| Records stay "pending" for a long time | Check the internet. Then pull the page down. |
| The app shows the login screen again | Your session ended (for example, after a long time with no internet). Log in again. Records that were not sent are kept. |
| Something else | Take a screenshot and send it to the developer with the time and what you did. |
