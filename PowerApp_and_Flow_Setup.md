# Power App and Power Automate setup (build checklist)

These two components can only be built inside your own Microsoft account. Follow this list and tick each item as you go.

## Power App: VOIS Operational & ITSM Tracker

- [ ] Upload `ITSM_Tickets_Log.xlsx` to OneDrive for Business
- [ ] make.powerapps.com > Create > Start from data > Excel Online > file + `TicketsTable`
- [ ] Rename the Browse screen header label to `VOIS Operational & ITSM Tracker`
- [ ] Preview (F5) > add ticket INC-109 (Priority High, Status Open, SLA_Target_Hours 4)
- [ ] Screenshot: Browse screen with header + INC-109 visible -> `screenshots/1_power_app_browse.png`
- [ ] Screenshot: New ticket form filled in -> `screenshots/2_power_app_new_ticket.png`

## Power Automate flow: High Priority ITSM Alert

| Setting | Value |
|---|---|
| Type | Automated cloud flow |
| Trigger | Excel Online (Business): When a row is added, modified or deleted |
| File / Table | `ITSM_Tickets_Log.xlsx` / `TicketsTable` |
| Condition (Or) | `Priority` is equal to `High`  OR  `Priority` is equal to `Critical` |
| If yes | Office 365 Outlook: Send an email (V2) |
| Email subject | `ITSM Alert: [Priority] ticket [Ticket_ID]` |
| Email body | Ticket_ID, Category, Assigned_To (plus Priority and SLA_Target_Hours) |
| If no | (leave empty) |

- [ ] Save and add a High ticket from the Power App to trigger the flow
- [ ] Screenshot: flow canvas -> `screenshots/3_power_automate_flow.png`
- [ ] Screenshot: successful run in "28-day run history" -> `screenshots/4_flow_run_succeeded.png`
- [ ] Screenshot: the alert email in your inbox -> `screenshots/5_alert_email.png`

Note: this trigger fires on edits too, so editing a High ticket re-sends the email.
