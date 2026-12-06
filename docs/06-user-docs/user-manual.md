# LogBound user manual: OJT and facilitator (mobile app)

This manual tells OJTs and facilitators how to use the LogBound mobile app (project name OJT-DTR) on an Android phone. The admin uses a different manual: `admin-manual.md`.

NOTE: Push notifications are not in this version. The app shows a list of notifications in the app and local reminders on the phone.

## 1. About the app

LogBound helps an OJT to record work time and to send weekly reports. It helps a facilitator to see the records of the assigned OJTs and to approve them.

The app operates with no network. The app keeps each change on the phone. The app sends the changes to the server when the network is available. This process is "sync".

| Role | What the role does in the app |
|---|---|
| OJT | Records time-in and time-out. Writes weekly reports. Sends correction requests. Exports the DTR as a PDF file. |
| Facilitator | Sees the DTR of the assigned OJTs. Approves or returns weekly reports. Approves or rejects correction requests. |

An admin account cannot use the mobile app. If you log in with an admin account, the app shows a message and does not let you in.

## 2. Install the APK on Android

You need an Android phone with Android 11 or later. You also need the APK file `logbound-debug.apk`. Use the newest release (v1.0.0-rc.2 or later) on the release page: https://github.com/RN22345/ojt-dtr/releases.

1. On the phone, open the release page in the browser. Under **Assets**, tap `logbound-debug.apk` to download it. You can also get the file from the developer through Google Drive or a USB cable.
2. Open the file on the phone. It is usually in the **Downloads** folder or in the **Files** app.
3. If the phone shows a message that the phone cannot install unknown apps, tap **Settings**.
4. Turn on **Allow from this source**.
5. Go back to the file.
6. Tap **Install**. Wait for the message "App installed".
7. Tap **Open**.

NOTE: If Google Play Protect shows a warning, tap **More details**, then **Install anyway**. The warning shows because the app does not come from the Play Store.

To install a newer version, do the same steps. The data on the phone stays.

## 3. Log in

You need an email address and a password from the admin. You cannot make your own account.

CAUTION: Connect the phone to the network for the first login. After the first login, the app opens with no network.

1. Open the app.
2. Type your email address in the **Email** field.
3. Type your password in the **Password** field.
4. Tap **Log in**. The home screen opens.

| Message | Cause | Action |
|---|---|---|
| Type your email address. | The email field is empty. | Type your email address. |
| Type a correct email address, for example name@school.edu.ph. | The email address has a wrong format. | Correct the email address. |
| Type your password. | The password field is empty. | Type your password. |
| The email or the password is not correct. Examine them and try again. | The email address or the password is wrong. | Correct them. Ask the admin to reset the password if you do not know it. |
| Too many login attempts. Wait 5 minutes, then try again. | You made too many wrong attempts. | Wait 5 minutes. |
| The server is not reachable. Make sure that you have a network connection, then try again. | The phone has no network or the server does not answer. | Connect to the network. Try again. |
| This account cannot use this app. OJT and facilitator accounts use the mobile app. Admin accounts use the web app. | You use an admin account. | Use the web app. |
| This account is not active. Ask the admin. | The admin made the account not active. | Ask the admin. |

[Screenshot: Log in screen]

## 4. The home screen and the tabs

The app shows only the tabs for your role. Each page has a header with the page title and the sync bar (section 5). The header has two buttons at the right: **Notifications** (bell) and **Profile** (person). The bell shows the number of unread notifications.

### 4.1 OJT tabs

The tabs are at the bottom of the screen.

| Tab | Content |
|---|---|
| Home | Greeting, days left, hours left, attendance overview, OJT progress ring (logged, approved, remaining hours), hours of this week, status of the report of this week and last week, and quick actions (Open DTR, Correction requests, Export DTR, Progress). |
| DTR | The time-in and time-out button, the DTR calendar, and the history. |
| Reports | The list of weekly reports with filters. |
| Progress | The hours ring, the hours for each week, the expected last day, and the list of all weeks. |

[Screenshot: OJT Home tab]

### 4.2 Facilitator tabs

| Tab | Content |
|---|---|
| Overview | Tiles: assigned OJTs, reports to review, corrections to review, OJTs behind schedule. A button to open the reviews. The list of assigned OJTs with a search field and a sort list (name or progress). |
| My OJTs | The list of assigned OJTs with the hours of this week and the flags to examine. |
| Reviews | The reports and the correction requests to review. |

[Screenshot: Facilitator Overview tab]

## 5. The sync bar, pull-to-refresh, and Sync issues

### 5.1 The sync bar

The sync bar is below the page title on each page. It shows the network status and the number of unsynced changes.

| Message | Meaning | Action |
|---|---|---|
| Online | The phone has a network and the server answers. | None. |
| No network | The phone has no network. | Continue to work. The app keeps your changes on the phone. |
| Server not reachable | The phone has a network, but the server does not answer. | Continue to work. The app tries again. |
| Syncing | The app sends and gets changes now. | Wait. |
| All changes synced | The server has all your changes. | None. |
| 2 unsynced changes | Changes wait on the phone. | Connect to the network. The app sends them. |
| 1 sync issue | The server did not accept a change. | Tap the message. The **Sync issues** screen opens (section 5.3). |

NOTE: "No network" and "Server not reachable" are different. "No network" means that the problem is on the phone. "Server not reachable" means that the phone has a network, but the server does not answer.

When the app is not synced for 3 days (72 hours) or more, the bar shows this warning: "Some changes are not synced for 3 days or more. Connect to the network to sync them."

CAUTION: Connect to the network when you see this warning. If you do not sync, the server does not get your records.

The app starts a sync by itself when the app opens, when the network comes back, and every 5 minutes while the app is open.

### 5.2 Pull-to-refresh

1. Put your finger on the page, near the top.
2. Pull the page down and release.
3. Wait until the spinner stops. The app sends your changes and gets new data.

Pull-to-refresh works on the DTR tab, the My OJTs tab, and the DTR page of one OJT.

### 5.3 The Sync issues screen

A sync issue is a change that the server did not accept. The app shows each issue as a card. The card has the type of the change (for example Punch, Weekly report, Photo, or Contact number), the time of the change, and the cause.

| Cause shown | Meaning |
|---|---|
| The server did not accept the data of this change. | The data is not valid. |
| The photo file did not upload. Make sure that the photo is on this device, then try again. | The photo is missing on the phone. |
| This change refers to a record that the server does not have. | The related record is missing. |
| Your account cannot make this change. | Your account does not have the right. |
| The server has a different record with the same ID. | An ID conflict. |
| A punch cannot be changed. Send a correction request. | A punch is final. |
| The server does not have this record. | The record is missing. |
| The record cannot be changed now. Its status changed. | For example, the facilitator approved the report. |
| The server does not accept this type of change. | The type is not supported. |
| A different user changed this record before your change arrived. | A version conflict. |
| A report for this week exists already. | A second report for the same week. |

Each card has two actions:

| Action | Result |
|---|---|
| **Try again** | The app sends the change again. |
| **Discard my change** | The app asks "Discard this change? You cannot undo this." Tap **Discard my change** to confirm, or **Cancel**. The change is lost. |

1. Tap the issue message in the sync bar.
2. Read the cause on each card.
3. Tap **Try again**.
4. If the issue stays, tap **Discard my change** and make the change again if necessary.

If there is no issue, the screen shows "No sync issues." and "The server accepted all your changes."

[Screenshot: Sync issues screen]

## 6. OJT tasks

### 6.1 Time-in and time-out

Use the **DTR** tab. The page shows "No open work session" or "Work session open since" and the time. The big button shows **Time in** or **Time out**.

1. Open the **DTR** tab.
2. Tap **Time in** when you start work. The app shows "Time-in saved. It will sync."
3. Tap **Time out** when you stop work. The app shows "Time-out saved. It will sync."

The app saves each punch on the phone first. You do not need a network.

| Rule | Message |
|---|---|
| You cannot time in when a work session is open. | You have an open work session. Record a time-out first. |
| You cannot time out when no work session is open. | You have no open work session. Record a time-in first. |
| Only an OJT account can record a punch. | Only an OJT account can record a time-in or a time-out. |

If a work session has no time-out 16 hours after the time-in, the history shows the mark **Missing time-out**. Send a correction request (section 6.5) to add the time-out.

#### Location rules

1. The first time, the phone asks for the location permission. Tap **Allow**.
2. The app records the location with each punch.
3. If the app cannot get the location, the app saves the punch with no location. The app shows: "The location was not available. The punch is saved without a location." The history shows the mark **No location**.

#### Photo rules

The photo rule depends on your host company. If the company needs a photo, the app opens the camera for each time-in and each time-out.

1. Take a selfie.
2. Confirm the photo. The app saves the punch.

| Situation | Result |
|---|---|
| You take the photo. | The punch is saved with the photo. |
| The camera permission is denied, or the camera fails. | The punch is saved with no photo. The app shows: "Saved with no photo. Give the camera permission in the Android settings for the next punch." The facilitator sees the flag **No photo**. |
| You close the camera. | The punch is not saved. The app shows: "Your company needs a photo for each time-in and time-out. No photo was taken, so the punch is not saved." Tap the button again and take the photo. |

NOTE: To give the camera permission, open the Android settings, then Apps, then the app, then Permissions, then Camera.

[Screenshot: DTR tab with the Time in button]

### 6.2 DTR history

The DTR tab shows two views of your records.

| View | Content |
|---|---|
| DTR calendar | A month calendar. Each day shows the hours that you logged. Use **Previous month** and **Next month** to move. |
| History | A list for each week ("Week of ..."), with the total hours. Each week shows the days. Each day shows the work sessions, with the time-in, the time-out, and the hours. |

Each work session can show these marks:

| Mark | Meaning |
|---|---|
| Pending sync | The change is on the phone only. |
| Synced | The server has the change. |
| Sync issue | The server did not accept the change. |
| Missing time-out | The session has no time-out 16 hours after the time-in. |
| No photo | The company needs a photo, but the punch has no photo. |
| No location | The punch has no location. |

An open work session shows "open" in place of the time-out.

### 6.3 Progress

Open the **Progress** tab, or the **Progress** quick action on the **Home** tab.

| Item | Meaning |
|---|---|
| Logged | Hours from all closed work sessions. |
| Approved | Hours from the work sessions of approved weeks. |
| Remaining | Required hours minus approved hours. |
| Percent complete | Approved hours as a percent of the required hours. |
| Expected last day | The date that the app calculates from your hours. It shows "Not available yet" when the app has not enough data. |

The chart "Hours per week" has one bar for each week. The colors show the report status: approved, submitted, returned, or draft or no report. Tap a bar to see the hours of each day of that week.

### 6.4 Weekly reports

A weekly report is for one week, Monday to Sunday. The report shows the hours that you logged in that week. The app calculates the hours from the DTR.

#### Report statuses

| Status | Meaning | Can you change the report? |
|---|---|---|
| Draft | You saved the report, but you did not submit it. | Yes |
| Submitted | You submitted the report. The facilitator did not decide yet. | No |
| Approved | The facilitator approved the report. | No |
| Returned | The facilitator returned the report with a remark. | Yes |

NOTE: You can change a report only when its status is Draft or Returned.

#### Write and submit a report

1. Open the **Reports** tab.
2. To start the report of this week, tap **New weekly report**. To open an older week, tap the week in the list.
3. Fill in **Tasks done**. This field is necessary to submit.
4. Fill in **Skills learned**. This field is necessary to submit.
5. Fill in **Problems** and **Plans for next week**. These fields are optional.
6. To attach a photo, tap **Add photo**. Choose a photo. You can attach a maximum of 5 photos. The page shows "n of 5 photos".
7. To remove a new photo, tap the red **Remove photo** icon on the photo.
8. Tap **Save draft** to keep the report and continue later. The app shows "Draft saved."
9. Tap **Submit** when the report is complete.
10. Read the message "After you submit, you cannot change the report until the facilitator returns it."
11. Tap **Submit** to confirm, or **Cancel**. The app shows "Report submitted."

NOTE: A field can have 2000 characters maximum. The page shows "Unsaved changes" when you did not save.

CAUTION: A photo that you saved cannot be removed. Examine each photo before you save the draft.

If you have no network, the app keeps the submit and sends it later. The report shows **Pending sync** until the server accepts it.

The **Reports** tab has filters: **All**, **To do** (draft, returned, or no report), **Submitted**, and **Approved**.

A returned report shows a red card "The facilitator returned this report" with the remark. Change the report, then submit it again.

The page **Status history** shows each status change, with the time, the person, and the remark.

[Screenshot: Weekly report editor]

### 6.5 Correction requests

Use a correction request when a punch is missing or wrong. The original punch stays in the record. An approved request makes a new punch.

1. Open the **Home** tab.
2. Tap **Correction requests** in the quick actions.
3. Tap the **+** button (**New request**).
4. In **Type of request**, choose **Add punch** (to add a missing punch) or **Change time** (to change the time of a punch).
5. In **Punch**, choose **Time-in** or **Time-out**.
6. Choose the **Date**. The date cannot be in the future.
7. If you chose **Change time**, type the **Original time**. The time must match a punch of that type on that date.
8. Type the **Requested time**.
9. Type the **Reason**. Use 10 characters or more. The maximum is 500 characters.
10. Tap **Send request**.
11. Tap **Send** to confirm. The app shows "Request sent."

| Message | Cause | Action |
|---|---|---|
| Type a reason. | The reason is empty. | Type a reason. |
| The date cannot be in the future. | The date is after today. | Choose an earlier date. |
| No punch of this type has this date and time. Examine the original time in the DTR. | The original time does not match a punch. | Correct the original time. |

The list of requests shows the status (Pending, Approved, or Rejected), the reason, and the remark of the facilitator.

### 6.6 Export the DTR as a PDF file

The export works with no network.

1. Open the **Home** tab.
2. Tap **Export DTR** in the quick actions.
3. Choose the date range. Tap **This week**, **Last week**, **This month**, or **All**. You can also set **From** and **To**.
4. Read the preview. It shows the day, the time-in, the time-out, the hours, and the total.
5. Tap **Export PDF**. The app shows "The PDF file is made. Choose an app to share it."
6. Choose an app to share the file or save it.

If the range has no hours, the page shows "No hours in this range." The start date must be the same as or before the end date.

### 6.7 Export an approved report as a PDF file

1. Open the **Reports** tab.
2. Tap a week with the status Approved.
3. Tap **Export PDF**.
4. Choose an app to share the file.

The **Export PDF** button shows only for an approved report.

### 6.8 Notifications and reminders

The bell button in the header opens the **Notifications** page. It shows a list. A dot marks an unread item. The server adds a notification when, for example, the facilitator approves or returns your report, or decides on a correction request.

1. Tap the bell button.
2. Use **All** or **Unread** to filter the list.
3. Tap an item. The app opens the related page and marks the item as read.
4. Tap **Mark all as read** to mark all items.

The app also shows local reminders. The phone shows them even when the app is closed.

| Reminder | When |
|---|---|
| Time out: "Your work session is open. Record your time-out." | At 17:00 on the day of the time-in, if the work session is still open. |
| Weekly report: "Submit your weekly report for this week." | On Friday at 16:00, if you did not submit the report of the week. |

NOTE: Allow notifications for the app in the Android settings. If you do not allow them, the phone does not show the reminders.

### 6.9 Profile, contact number, and password

Tap the person button in the header to open the **Profile** page.

The page shows your name, your role, and the assignment: email, host company, facilitator, batch, required hours, and start date.

#### Change the contact number

1. Open the **Profile** page.
2. Change the number in the **Contact number** field. Example: 09171234567 or +639171234567.
3. Tap **Save contact number**. The app shows "The contact number is saved. It will sync."

The app saves the number on the phone first. It sends the number when the network is available. You can do this with no network.

| Message | Cause | Action |
|---|---|---|
| Use only digits, spaces, and + ( ) -. Use 7 or more digits and 20 characters or less. | The number has a wrong format. | Correct the number. |
| Your profile is not on this device yet. Connect to the network, wait for the sync, then try again. | The app has not downloaded your profile. | Connect to the network. Wait for the sync. Try again. |

The button is not active until you change the number to a correct value.

NOTE: You cannot change the profile photo in this version.

#### Change the password

You need a network for this task.

1. Open the **Profile** page.
2. Tap **Change password** to open the form.
3. Type the **Current password**.
4. Type the **New password**. Use 8 characters or more. It must be different from the current password.
5. Type the new password again in **Confirm new password**.
6. To see the characters, select **Show passwords**.
7. Tap **Change password**. The app shows "The password is changed."

| Message | Action |
|---|---|
| The current password is not correct. | Type the correct current password. |
| The new password is too weak. Use a stronger password. | Use a longer password with different characters. |
| The two new passwords are not the same. | Type the same password in both fields. |
| The server is not reachable. Try again when you have a network. | Connect to the network. |

### 6.10 Log out

The **Log out** button is at the bottom of the **Profile** page.

1. Open the **Profile** page.
2. Wait for "All changes synced" in the sync bar, if you have a network.
3. Tap **Log out**.
4. If the app shows a **CAUTION**, read it. It says: "You have n unsynced changes. If you log out now, these changes are lost."
5. To keep the changes, tap **Cancel**. Connect to the network and wait for "All changes synced". Then log out again.
6. To lose the changes, tap **Log out and lose the changes**.

CAUTION: Do not tap **Log out and lose the changes** if you want to keep your records. The app removes the unsynced changes from the phone.

## 7. Facilitator tasks

### 7.1 My OJTs

1. Open the **My OJTs** tab.
2. Read the list. Each OJT shows the name, the host company, and the hours of this week.
3. Pull the page down to sync.

If the list is empty, the app shows "No OJT is assigned to you. Pull down to sync."

Each OJT can show flags:

| Flag | Meaning |
|---|---|
| n doubtful times | The device clock of the OJT can be wrong for these punches. |
| n missing time-outs | A work session has no time-out 16 hours after the time-in. |
| n punches with no photo | The company needs a photo, but the punch has no photo. The camera permission was denied or the camera failed. |

The **Overview** tab gives a second view: a progress ring, the last time-in, and the report status of this week and last week for each OJT. A red **Behind** mark shows when the OJT is behind schedule. Tap an OJT to see the contact number, the company, the batch, the hours, the chart of hours for each week, and the correction requests. Tap **Open DTR** to see the DTR.

[Screenshot: My OJTs list with flags]

### 7.2 The DTR of one OJT

1. Open the **My OJTs** tab.
2. Tap the name of an OJT.
3. Read the history. The view is read-only.

The history shows these flags on a work session:

| Flag | Meaning | Action |
|---|---|---|
| Doubtful time | The device clock can be wrong for the punch. | Examine the punch before you approve the week. Ask the OJT. |
| Missing time-out | No time-out 16 hours after the time-in. | Ask the OJT to send a correction request. |
| No photo | The company needs a photo, but the punch has no photo. | Ask the OJT to give the camera permission. |
| No location | The punch has no location. | Ask the OJT if necessary. |

If the OJT is not assigned to you, the app shows: "This OJT is not assigned to you, or the data is not on this device yet. Pull down to sync."

### 7.3 The review queue

1. Open the **Reviews** tab.
2. Tap **Reports** or **Corrections**. The tab name shows the number of pending items.
3. Tap **Pending** to see the items to decide. Tap **Decided** to see the old items.
4. Tap an item to open it.

If the queue is empty, the app shows "Nothing to review".

### 7.4 Approve or return a weekly report

1. Open the report from the **Reviews** tab.
2. Read the hours of the week, the hours of each day, the four sections, and the status history.
3. If the report has photos, they show below the report text. The phone must be online to show the photos of an OJT. If the phone is offline, the page shows "This report has n photos. Connect to the internet to see them." Tap a photo to see it larger.
4. To approve the report, tap **Approve**. A remark is optional.
5. To return the report, type a remark in **Remark**. A remark is necessary to return the report. Then tap **Return**.
6. Read the question. For **Approve**: "The DTR of this week is also approved." For **Return**: "The OJT can change the report and submit it again."
7. Tap **Confirm**. The app shows "The report is approved." or "The report is returned."

NOTE: A decision is saved on the phone first. If you have no network, the app sends it later.

If the report is not in the Submitted status, the page shows "This report is not submitted. You cannot change it."

### 7.5 Approve or reject a correction request

1. Open the request from the **Reviews** tab, **Corrections** list.
2. Read the kind, the punch, the date, the original time, the requested time, and the reason.
3. To approve the request, tap **Approve**. A remark is optional.
4. To reject the request, type a remark in **Remark**. A remark is necessary to reject the request. Then tap **Reject**.
5. Tap **Confirm**. The app shows "The request is approved." or "The request is rejected."

After an approval, the system adds a new punch with the requested time. The original punch stays. The OJT sees your remark.

### 7.6 Profile

The facilitator **Profile** page shows the number of assigned OJTs. The facilitator can change the contact number, change the password, and log out in the same way as the OJT (sections 6.9 and 6.10).

## 8. Troubleshooting

| Symptom | Cause | Action |
|---|---|---|
| The app does not install. | The phone has an Android version before 11, or "Allow from this source" is off. | Examine the Android version. Turn on **Allow from this source** (section 2). |
| The app shows the login screen again. | Your session ended, for example after a long time with no network. | Log in again. Records that the app did not send stay on the phone. |
| "This account cannot use this app." | You use an admin account. | Use the web app. |
| Records stay **Pending sync** for a long time. | No network, or the server does not answer. | Connect to the network. Pull the page down. |
| The sync bar shows "Server not reachable". | The server does not answer. | Wait and pull the page down. If the problem stays, tell the developer. |
| The sync bar shows the warning about 3 days. | The app did not sync for 72 hours or more. | Connect to the network. Pull the page down. |
| The sync bar shows "1 sync issue". | The server did not accept a change. | Open **Sync issues**. Tap **Try again**, or **Discard my change** (section 5.3). |
| The Time in button does not start work. | A work session is open. | Tap **Time out** first. If the session is old, send a correction request. |
| The punch has no location. | The location permission is off, or the phone cannot find the location. | Give the location permission in the Android settings. Go to an open place. |
| "Your company needs a photo ... the punch is not saved." | You closed the camera. | Tap the button again and take the photo. |
| "Saved with no photo." | The camera permission is denied, or the camera failed. | Give the camera permission in the Android settings for the next punch. |
| I cannot change a weekly report. | The status is Submitted or Approved. | Wait for the facilitator to return the report. |
| I cannot add a sixth photo. | The maximum is 5 photos. | Save the draft without an extra photo. |
| The submit does not work: "Fill in the necessary fields." | **Tasks done** or **Skills learned** is empty. | Fill in both fields. |
| No reminder shows. | The notification permission is off. | Allow notifications in the Android settings. |
| The contact number does not save: "Your profile is not on this device yet." | The app did not download the profile. | Connect to the network. Wait for the sync. |
| The facilitator list is empty. | No OJT is assigned to you, or the data did not sync. | Pull the page down. Ask the admin to examine the assignments. |
| Something else. | Not known. | Take a screenshot. Send it to the developer with the time and the steps that you did. |

## 9. Glossary

| Term | Meaning |
|---|---|
| OJT | A trainee in on-the-job training. Also the user role of a trainee. |
| Facilitator | The person who monitors and approves the records of a group of OJTs. |
| Admin | The user who manages the system. The admin uses the web app. |
| DTR | Daily time record. |
| Time-in | The punch that starts a work session. |
| Time-out | The punch that stops a work session. |
| Punch | One time-in or one time-out record. |
| Work session | One time-in and its time-out. |
| Logged hours | Hours from all closed work sessions. |
| Approved hours | Hours from the work sessions of approved weeks. |
| Remaining hours | Required hours minus approved hours. |
| Weekly report | The report of one OJT for one week (Monday to Sunday). |
| Correction request | A request from an OJT to add or change a punch. |
| Batch | A group of OJTs in the same term, with the same required hours. |
| Host company | The company where the OJT does the training. |
| Sync | The process that sends the changes on the phone to the server and gets the server changes. |
| Unsynced change | A change on the phone that the server did not get yet. |
| Sync issue | A change that the server did not accept. |
| No network | The phone has no network. |
| Server not reachable | The phone has a network, but the server does not answer. |
| Pull-to-refresh | Pull a page down to start a sync. |
| Missing time-out | The mark on a work session that has no time-out 16 hours after its time-in. |
| Doubtful time | The mark on a punch when the device clock can be wrong. The facilitator sees it. |
| No photo | The flag on a punch that needs a photo, but has none. The facilitator sees it. |
| Behind schedule | An OJT has late reports, or has logged less than 90% of the expected hours. |
