# Apple collections and Google Sheets in a binder

Open a binder in Workflow. Under **Documents**, expand **Apple sync settings** and select **Set up Apple sync**. This creates a manual connection for this binder and the signed-in profile. Existing Apple feeds keep their settings, including any scheduled intake of all contacts.

1. Select the apps to use. Choose **Choose groups, lists and folders** to ask macOS for their available collections. macOS may prompt for Automation access.
2. Select Contacts groups, Reminders lists or Notes folders. For Contacts, the VIP filter uses a second named group as an intersection. For Reminders, choose **Flagged reminders only** to restrict the list. Notes use folders or individual records. No star is inferred from a pin, priority or title.
3. Optionally select individual records and preview the choices. Start with pull only. Push and pull can update linked items in the native app and requires an explicit destination. Keep scheduling off for manual use.
4. Save and select **Sync now**. After a sync from another surface, use **Refresh links** or reopen the binder.

## What is stored

Tasks appear in the binder's task list. Unflagging or deselecting a reminder stops further intake for that item. Previously imported tasks are retained. Use separate reminder lists per binder to avoid importing the same task into multiple boards.

Contacts and Notes use profile-specific membership links in the existing Connections database. Contacts show their name, email addresses and phone numbers. Linked notes open the same Markdown document in the Vault's Connections folder. The file follows the host Vault's existing access rules. A binder is an organisational boundary, not file encryption. The Notes adapter reads plain text. Edit rich notes and attachments in Apple Notes.

A successful pull refreshes membership. Removing a selection clears the affected links when saved. The underlying records stay in Connections. To stop intake, disconnect that binder's connection. A dedicated connection cannot sync a missing or trashed binder.

## Google Sheets

With uCoreGoo enabled, place a Google shortcut in the binder's docs folder or link an existing one in its Documents.md index using a local file URI under Documents. The panel resolves up to 100 visible .gsheet or .sheets shortcuts of at most 16 KiB each. It skips symbolic links and Originals. The index must be no larger than 512,000 bytes.

Choose the spreadsheet name to open Google Sheets in the browser. Access depends on the signed-in Google account. No workbook is uploaded, copied or converted by this action. Local XLSX and CSV files remain local.
