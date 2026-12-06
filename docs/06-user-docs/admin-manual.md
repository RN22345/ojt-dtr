# LogBound admin manual (web app)

This manual tells the admin how to use the LogBound web app (project name OJT-DTR). The admin manages users, host companies, batches, and assignments, and examines the progress of all OJTs. OJTs and facilitators use the mobile app (`user-manual.md`).

## 1. Open the web app and log in

Only an admin account can use the web app. If an OJT or a facilitator logs in to the web app, the app shows a message and does not let the user in. If an admin logs in to the mobile app, the mobile app also shows a message and does not let the admin in.

1. Open Chrome, Edge, or Firefox.
2. Go to `https://rn22345.github.io/ojt-dtr/`.
3. Type your email address in **Email**.
4. Type your password in **Password**.
5. Click **Log in**. The **Dashboard** opens.

| Message | Action |
|---|---|
| The email or the password is not correct. Examine them and try again. | Correct them. |
| Too many login attempts. Wait 5 minutes, then try again. | Wait 5 minutes. |
| This account cannot use this app. OJT and facilitator accounts use the mobile app. Admin accounts use the web app. | Use the mobile app with this account. |
| This account is not active. Ask the admin. | Use a different admin account, or ask the developer. |

The page menu has these pages: **Dashboard**, **Users**, **Host companies**, **Batches**, **Assignments**, and **Audit log**. The **Log out** button is in the page header.

[Screenshot: Admin login page]

## 2. The online-only rule

The web app needs a network. It does not keep changes for later.

If the network is not available, the page shows this message: "You are offline. You cannot save now. Your entries stay on the page. Connect to the network to save."

1. Connect to the network.
2. Wait until the message goes away.
3. Click **Save** again. The values that you typed are still in the form.

Other messages that you can see:

| Message | Meaning | Action |
|---|---|---|
| The page could not get the data from the server. | The server did not send the data. | Click **Try again** or **Refresh**. |
| The server did not answer. Examine the network connection and try again. | The network or the server has a problem. | Examine the network. Try again. |
| Your session ended. Log out, then log in again. | The login is too old. | Click **Log out**. Log in again. |
| Only an active admin can do this. | Your account is not an active admin. | Use an active admin account. |

## 3. The dashboard

The **Dashboard** shows the data of all OJTs that have an active assignment.

| Item | Meaning |
|---|---|
| OJTs | The number of OJTs in the filter. |
| Late reports | The number of late reports. A late report is a full past week (Monday to Sunday) in the batch dates that has no report with the status Submitted or Approved. |
| OJTs behind schedule | The number of OJTs that are behind schedule. |
| OJTs for each batch | The OJT count for each batch. |
| OJTs for each host company | The OJT count for each host company. |
| The table | One row for each OJT: OJT, host company, batch, facilitator, hours (logged hours of the required hours), late reports, and the state (**Behind** or **On track**). |

An OJT is **Behind** schedule in two cases:

1. The OJT has one or more late reports.
2. The logged hours are less than 90% of the expected hours. The expected hours are the number of full past weeks of the batch, multiplied by 40 hours. The expected hours are not more than the required hours.

NOTE: The facilitator home page of the mobile app uses the same rule.

### 3.1 Filters

1. Choose a **Batch**, a **Host company**, or a **Facilitator** in the lists. **All** shows all values.
2. You can use more than one filter. The tiles and the table change.
3. Click **Reset filters** to remove the filters.
4. Click **Refresh** to get the newest data.

[Screenshot: Dashboard with filters]

## 4. Users

The **Users** page shows the user accounts of all roles. Each row shows the name, the role, the contact number, and the status (**Active** or **Not active**). The list does not show email addresses.

Use **Search by name** and the **Role** filter to find a user.

### 4.1 Create a user

1. Open the **Users** page.
2. Click **New user**.
3. Type the **E-mail**.
4. Type a temporary **Password**. Use 8 characters or more.
5. Type the **Full name**. The maximum is 200 characters.
6. Type the **Contact number** (optional). Use digits, spaces, and the characters + ( ) -. The maximum is 20 characters.
7. Choose the **Role**: **OJT**, **Facilitator**, or **Admin**.
8. Click **Save**. The page shows "The account is created."
9. Give the e-mail and the temporary password to the user in a safe way. Do not put the password in a document.

| Message | Action |
|---|---|
| The e-mail address is not correct. | Correct the e-mail address. |
| The password is too weak. Use 8 characters or more. | Use a longer password. |
| An account with this e-mail address exists already. | Use a different e-mail address. |

### 4.2 Change a user

1. Click **Edit** in the row of the user.
2. Change the **Full name**, the **Contact number**, or the **Role**. You cannot change the e-mail address here.
3. Click **Save**. The page shows "The change is saved."

### 4.3 Make a user not active, or active

Use this task when a user leaves the program. Do not delete the user (section 10).

1. Click **Make not active** in the row of the user.
2. Read the question: "Make the account of (name) not active? The user cannot log in."
3. Click **Confirm**. The status changes to **Not active**.
4. To make the user active again, click **Make active**.

NOTE: You cannot make your own account not active.

### 4.4 Reset the password of a user

1. Click **Reset password** in the row of the user.
2. Type the **New password**. Use 8 characters or more.
3. Click **Save**.
4. Read the question: "Change the password of (name)? The old password stops working."
5. Click **Confirm**.
6. Give the new password to the user in a safe way.

### 4.5 Import users from a CSV file

Use this task to create many accounts at one time. You can import 500 rows at the most for each file.

#### The file format

The first line has the column names. Use these names:

| Column | Necessary? | Rule |
|---|---|---|
| `email` | Yes | A correct e-mail address. It must not exist in the system. It must not be on an earlier row. |
| `password` | Yes | A temporary password of 8 characters or more. |
| `full_name` | Yes | The full name. The maximum is 200 characters. |
| `role` | Yes | `ojt`, `facilitator`, or `admin`. |
| `contact_no` | No | Digits, spaces, and + ( ) -. The maximum is 20 characters. |

The app ignores other columns. The app ignores empty lines. Put a field in quotation marks if it has a comma.

Example file:

```csv
email,password,full_name,role,contact_no
juan.delacruz@school.edu.ph,Temp-Pass-01,Juan Dela Cruz,ojt,09171234567
maria.santos@school.edu.ph,Temp-Pass-02,Maria Santos,ojt,
ana.reyes@school.edu.ph,Temp-Pass-03,"Reyes, Ana",facilitator,+639181234567
```

CAUTION: The file has temporary passwords in plain text. Do not share the file. Delete the file after the import. Tell each user to change the password after the first login.

#### The import steps

1. Open the **Users** page.
2. Click **Import from CSV**.
3. Click **CSV file**. Choose your `.csv` file.
4. Read the preview. The page shows a summary, for example "2 rows are ready. 1 row has errors and will not be imported." The table shows the line, the e-mail, the full name, the role, and the result.
5. Read the errors in the **Result** column. A row with an error shows the column name and the cause, for example "role: This field is required."
6. If a row has an error, correct the file. Choose the file again. Rows with errors are not imported.
7. Click **Create n accounts**. The app creates the accounts one at a time.
8. Read the result of each row: **Created**, or "Not created: (reason)".
9. Read the final message: "Import done. n created, n not created."

| Message | Cause | Action |
|---|---|---|
| The file has no user rows. | The file is empty, or it has only the first line. | Add user rows. |
| The file does not have these columns: (names). | A necessary column is missing. | Add the column to the first line. |
| The file has too many rows. Import 500 rows or less at one time. | The file has more than 500 rows. | Split the file. |
| The app cannot read the file. Select a CSV file. | The file is not a CSV file. | Save the file as CSV. |
| email: The same e-mail address is on an earlier row. | An e-mail address is two times in the file. | Remove one row. |
| Not sent: the app is offline. | The network stopped. | Connect to the network. Import the file again. |
| Not created: (reason) | The server did not accept the row, for example because the e-mail address exists. | Correct the row. Import only that row in a new file. |

NOTE: Do not import a row that shows **Created** a second time. The import will show an error for it.

[Screenshot: Users page with the CSV import preview]

## 5. Host companies

A host company is the company where an OJT does the training. The page shows the name, the address, and the settings for the photo and the location.

### 5.1 Create a host company

1. Open the **Host companies** page.
2. Click **New host company**.
3. Type the **Name**. The maximum is 200 characters.
4. Type the **Address** (optional). The maximum is 500 characters.
5. Select **A photo is required for each time-in**, if the OJT must take a selfie for each punch.
6. Select **A location is required for each time-in**, if the company needs the location.
7. Click **Save**.

### 5.2 Change a host company

1. Click **Edit** in the row of the company.
2. Change the fields and the two settings.
3. Click **Save**.

In the table, the columns **Photo** and **Location** show **Required** or **Not required**.

NOTE: When the photo is required and the OJT closes the camera, the mobile app does not save the punch. When the camera permission is denied or the camera fails, the mobile app saves the punch with no photo. The facilitator sees the flag **No photo**.

## 6. Batches

A batch is a group of OJTs in the same term, with the same required hours.

1. Open the **Batches** page.
2. Click **New batch**.
3. Type the **Name**. The maximum is 100 characters.
4. Choose the **Start date**.
5. Choose the **End date**. It must be the same as the start date or after it.
6. Type the **Required hours**. Use a whole number from 1 to 2000.
7. Click **Save**.

To change a batch, click **Edit** in its row, change the fields, and click **Save**.

## 7. Assignments

An assignment links an OJT to a host company, a facilitator, and a batch. An OJT can have one active assignment only.

### 7.1 Assign an OJT

1. Open the **Assignments** page.
2. In **Assign an OJT**, choose the **OJT**, the **Facilitator**, the **Host company**, and the **Batch**.
3. Click **Assign**.

The OJT and the facilitator must be different users. If the OJT has an active assignment already, the page shows "This record exists already. An OJT can have one active assignment only." Move the OJT (section 7.2).

### 7.2 Move an OJT

1. Choose the OJT who has an active assignment. The form title changes to **Move an OJT**.
2. Choose the new facilitator, host company, and batch.
3. Click **Move**.
4. Read the question: "The old assignment becomes not active. The OJT gets the new company and the facilitator."
5. Click **Confirm**.

### 7.3 Make an assignment not active

1. Click **Make not active** in the row of the assignment.
2. Read the question: "The assignment becomes not active. The OJT cannot see the company and the facilitator."
3. Click **Confirm**.

Select **Show assignments that are not active** to see the old assignments.

## 8. Audit log

The **Audit log** page shows who changed what and when. The system records each approval, return, rejection, correction, user change, and assignment change. You cannot change an audit entry.

| Column | Meaning |
|---|---|
| Time | The time of the change. |
| Actor | The user who did the change. "System" means that the system did it. |
| Action | **Added**, **Changed**, or **Deleted**. |
| Table | The type of record: Users, Host companies, Batches, Assignments, Weekly reports, Correction requests, or Punches. |
| Changed fields | The fields that changed. |

1. Open the **Audit log** page.
2. Choose a **Table**, an **Actor**, a **From date**, and a **To date**. Each filter is optional.
3. Click **Apply filters**.
4. Use **Previous** and **Next** to move between pages. Each page has 50 records. The page shows "Page n of n (n records)".
5. Click **Reset filters** to remove the filters.

NOTE: The system also sends a copy of each new audit entry to a MongoDB Atlas database (collection `activity_log`) for activity analysis (FR-AUD-03). You do not need to do anything for this. If the copy fails, the audit log and the app do not change.

## 9. CSV export of the summaries

You can export two summaries for one batch. The export needs a network.

1. Open the **Dashboard**.
2. Choose a **Batch** in the filter. The export buttons are not active until you choose a batch.
3. Click **Export DTR summary (CSV)** or **Export report summary (CSV)**.
4. The browser saves the file. The names are `ojt-dtr-dtr-summary-<batch>.csv` and `ojt-dtr-report-summary-<batch>.csv`.

| File | Columns |
|---|---|
| DTR summary | OJT, Company, Facilitator, Batch, Required hours, Logged hours, Late reports, Behind schedule |
| Report summary | OJT, Company, Facilitator, Week start, Status, Last change (Asia/Manila) |

The files open in Excel and in Google Sheets. If the export fails, the page shows "The export failed." Try again.

## 10. Data protection rules

1. Do not write passwords in documents, e-mails, chat, or files that you keep. Give a temporary password to the user one time, in a safe way. The CSV import file is an exception for a short time (section 4.5). Delete the file after the import.
2. Tell each new user to change the temporary password after the first login.
3. Do not delete a user. Make the user **not active** (section 4.3). A user that is not active cannot log in. The records of the user stay.
4. The system does not delete records. There are two reasons:
   - The audit log must show the full history of each approval and change.
   - A punch cannot be changed or deleted after it is saved (append-only). To correct a punch, the OJT sends a correction request. An approved correction adds a new punch. The original punch stays.
5. Do not share your admin password. Log out when you leave the computer.
6. Show only the data that a person needs. Do not send the CSV exports to people who do not need them.

## 11. Routine operations

The system uses the Free plan of Supabase. The Free plan pauses a project after a period of low activity. The system has these routine operations:

| Operation | What it does | When |
|---|---|---|
| Keep-alive | Two automatic calls write a heartbeat to the database. They keep the project active. | Each day |
| Weekly backup | An automatic job saves a copy of the data. The Free plan has no automatic backup. | Each Sunday |
| Analytics refresh | An automatic job loads the new data into the analytics warehouse (section 13). | Each night at 02:00 |

You do not start these operations. The developer examines them. If the web app does not open, or the pages show "The page could not get the data from the server" for a long time, the project can be paused. Tell the developer. The technical steps are in `docs/07-operations/free-tier-operations-runbook.md`.

## 12. Troubleshooting

| Symptom | Cause | Action |
|---|---|---|
| The web app does not open. | The web address is not correct, or the server is not started. | Ask the developer for the address. Ask the developer to start the web app. |
| The login says that the account cannot use this app. | The account is an OJT or facilitator account. | Use the mobile app with this account, or use an admin account. |
| "You are offline." | The computer has no network. | Connect to the network. Click **Save** again. |
| "Your session ended. Log out, then log in again." | The login is too old. | Click **Log out**. Log in again. |
| "The page could not get the data from the server." | The server does not answer, or the project is paused. | Click **Try again**. If it stays, tell the developer. |
| "An account with this e-mail address exists already." | The e-mail address is in use. | Use a different e-mail address. Find the old account with **Search by name**. |
| "You cannot make your own account not active." | You try to make your own account not active. | Ask a different admin to do it. |
| "This record exists already. An OJT can have one active assignment only." | The OJT has an active assignment. | Use **Move** (section 7.2). |
| "The end date must be the same as the start date or after it." | The batch dates are wrong. | Correct the dates. |
| "Enter a whole number from 1 to 2000." | The required hours are not correct. | Type a whole number from 1 to 2000. |
| The CSV import shows errors on a row. | The row has wrong values. | Read the error. Correct the file. Choose the file again. |
| The export buttons are not active. | No batch is chosen, or the network is not available. | Choose a batch. Connect to the network. |
| An OJT does not see a facilitator or a company. | The OJT has no active assignment. | Examine the **Assignments** page. Assign the OJT. |
| A facilitator sees no OJT. | No OJT is assigned to the facilitator, or the phone did not sync. | Examine the **Assignments** page. Ask the facilitator to pull the page down in the app. |
| The dashboard shows an OJT as **Behind**. | The OJT has late reports or has logged less than 90% of the expected hours. | Tell the facilitator and the OJT. |
| A user forgets the password. | - | Use **Reset password** (section 4.4). |

## 13. Analytics

The **Analytics** page shows charts of the attendance and the weekly reports. The data comes from the analytics warehouse, not directly from the records. The warehouse gets new data each night at 02:00 and when you refresh it. The page needs a network.

1. Open **Analytics**.
2. Read the time of the last refresh next to **Refresh data**.
3. To get the newest data, click **Refresh data**. Wait for the message "The warehouse has the new data."
4. To see one batch, choose a **Batch** in the filter. Choose **All** to see all batches.
5. To read the numbers of a chart, open **Table view** below the chart.

| Item | Meaning | Use it to decide |
|---|---|---|
| Tiles | OJTs with attendance, hours logged, percent of days with a late time-in, percent of expected weekly reports that are approved | The general state of the selection |
| Weekly hours for each OJT, by batch | Average logged hours for each OJT of the batch, for each week. The dashed line is 40 hours. | Which batch needs a schedule follow-up |
| OJTs behind schedule, by host company | The 10 host companies with the highest percent of OJTs behind schedule. The rule is the rule of the dashboard (section 3). | Which host company to call or visit first |
| Review time of weekly reports, by facilitator | Average hours from the first submit of a report to the decision. The dashed line is 48 hours. The table also shows the missing and late reports. | Which facilitator needs a reminder |
| Late time-in, by weekday | Percent of OJT-days with the first time-in after 08:15, Monday to Friday | On which days to remind the OJTs of the time rules |

NOTE: The hours on the **Analytics** page and on the **Dashboard** are the same after a refresh. Before a refresh, the **Analytics** page can show older numbers.
