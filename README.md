# ITSM Operational Governance Tracker

An end-to-end IT Service Management (ITSM) tracking solution built on the Microsoft Power Platform. It captures incident tickets, alerts the team when a high-priority ticket is raised, and reports SLA compliance on a governance dashboard.

| Layer | Tool | Purpose |
|---|---|---|
| Data source | Excel Online (`TicketsTable`) on OneDrive | Single source of truth for tickets |
| Data entry | Power Apps | Browse, view, create and edit tickets |
| Automation | Power Automate | Email alert for High / Critical tickets |
| Reporting | Power BI | SLA, status, and resolution-time governance dashboard |

## Architecture

```
Power Apps  --writes-->  ITSM_Tickets_Log.xlsx (TicketsTable, OneDrive)  --reads-->  Power BI
                                   |
                                   +--trigger--> Power Automate --> Outlook email (High / Critical)
```

## Repository structure

```
ITSM_Operational_Governance_Tracker/
├── ITSM_Tickets_Log.xlsx          # data source (table: TicketsTable)
├── ITSM_Governance_Dashboard.pbix # Power BI report (build in Step 4, then add here)
├── README.md
├── powerbi/
│   ├── PowerQuery_CustomColumns.m # Resolution Hours + SLA Status
│   └── DAX_Measures.dax           # KPI measures
├── power_platform/
│   └── PowerApp_and_Flow_Setup.md # build checklist + screenshot shot list
├── scripts/
│   └── validate_kpis_and_preview.py # independent check of dashboard numbers
└── screenshots/
    ├── preview_python_rendered.png  # generated preview (NOT a Power BI screenshot)
    └── (add your real screenshots here, see "Screenshots" below)
```

## Dashboard preview

![Dashboard preview](screenshots/preview_python_rendered.png)

> This image is a preview rendered with Python (`scripts/validate_kpis_and_preview.py`) from the same Excel data, showing the intended layout and the expected KPI values. Replace it with a real Power BI screenshot once you have built the report in Step 4.

Run `python scripts/validate_kpis_and_preview.py` to recompute Resolution Hours, SLA Status and every KPI from the Excel file and confirm they match the numbers in section 4e.

## Data model: `TicketsTable`

| Column | Type | Notes |
|---|---|---|
| Ticket_ID | Text | e.g. INC-101 |
| Category | Text | e.g. Data Pipeline Failure |
| Priority | Text | Low / Medium / High / Critical |
| Assigned_To | Text | Owner |
| Status | Text | Open / In Progress / Closed |
| Created_Date | Date/Time | |
| Resolved_Date | Date/Time | Blank until closed |
| SLA_Target_Hours | Whole number | Allowed hours to resolve |

---

## Step 1: Data source

1. Upload `ITSM_Tickets_Log.xlsx` to **OneDrive for Business** (or your college OneDrive).
2. The range is already formatted as a table named **TicketsTable**, so Power Apps and Power Automate can connect directly.

## Step 2: Power App

1. Go to [make.powerapps.com](https://make.powerapps.com) and sign in (a free Developer Plan works).
2. **Create → Start from data → Excel Online** (or SharePoint).
3. Pick `ITSM_Tickets_Log.xlsx` on OneDrive and the table `TicketsTable`.
4. Power Apps generates a 3-screen app: Browse, Detail, Edit/New.
5. Rename the header label on the Browse screen to **VOIS Operational & ITSM Tracker**.
6. Run the preview (F5) and add ticket **INC-109** (e.g. Category: `Access & Permissions`, Priority: `High`, Assigned_To: `Onkar T.`, Status: `Open`, SLA_Target_Hours: `4`).

## Step 3: Power Automate flow

1. Go to [make.powerautomate.com](https://make.powerautomate.com) → **Create → Automated cloud flow**.
2. Name: `High Priority ITSM Alert`. Trigger: **When a row is added, modified or deleted** (Excel Online Business). Choose the file, table `TicketsTable`.
3. Add a **Condition** with *Or*:
   - `Priority` is equal to `High`
   - `Priority` is equal to `Critical`
4. **If yes** → **Send an email (V2)** (Office 365 Outlook):
   - To: your email
   - Subject: `ITSM Alert: [Priority] ticket [Ticket_ID]`
   - Body:
     ```
     Ticket ID: [Ticket_ID]
     Category: [Category]
     Priority: [Priority]
     Assigned To: [Assigned_To]
     SLA Target: [SLA_Target_Hours] hours
     ```
5. Save, then add INC-109 (High) in the Power App and confirm the email arrives (check the flow's run history too).

> Note: the "row added, modified or deleted" trigger fires on edits as well, so a ticket will email again whenever it is updated. That's fine for a demo; for production you would filter on a new-row condition.

## Step 4: Power BI dashboard

### 4a. Connect
Power BI Desktop → **Get Data → Excel workbook** → select `ITSM_Tickets_Log.xlsx` → tick `TicketsTable` → **Transform Data**.
Make sure `Created_Date` and `Resolved_Date` are typed **Date/Time** and `SLA_Target_Hours` is a **Whole Number**.

### 4b. Power Query custom columns
**Add Column → Custom Column**, or paste into the **Advanced Editor** after the `Source`/type steps:

```m
// Resolution Hours  (null for tickets that are not resolved yet)
#"Added Resolution Hours" = Table.AddColumn(
    #"Changed Type", "Resolution Hours",
    each if [Resolved_Date] = null then null
         else Duration.TotalHours([Resolved_Date] - [Created_Date]),
    type number
),

// SLA Status
#"Added SLA Status" = Table.AddColumn(
    #"Added Resolution Hours", "SLA Status",
    each if [Resolution Hours] = null then "Pending"
         else if [Resolution Hours] <= [SLA_Target_Hours] then "Met SLA"
         else "Breached SLA",
    type text
)
```

Why the extra `null` check: in the basic version `if [Resolution Hours] <= [SLA_Target_Hours] ...`, unresolved tickets have no Resolution Hours, and they would be mislabelled "Breached SLA". Labelling them **Pending** keeps compliance honest.

Click **Close & Apply**.

### 4c. DAX measures (Modeling → New Measure)

```dax
Total Tickets = COUNTROWS ( TicketsTable )

Open Tickets =
CALCULATE ( COUNTROWS ( TicketsTable ), TicketsTable[Status] = "Open" )

Closed Tickets =
CALCULATE ( COUNTROWS ( TicketsTable ), TicketsTable[Status] = "Closed" )

SLA Met Tickets =
CALCULATE ( COUNTROWS ( TicketsTable ), TicketsTable[SLA Status] = "Met SLA" )

% SLA Compliance = DIVIDE ( [SLA Met Tickets], [Closed Tickets], 0 )

Avg Resolution Hours = AVERAGE ( TicketsTable[Resolution Hours] )
```

Format `% SLA Compliance` as a percentage.

### 4d. Visuals

| Visual | Fields |
|---|---|
| Card ×3 | `Total Tickets`, `Open Tickets`, `% SLA Compliance` |
| Donut chart | Legend: `Status`; Values: `Total Tickets` |
| Clustered bar chart | Axis: `Category`; Values: `Avg Resolution Hours` |
| Table | `Ticket_ID`, `Category`, `Priority`, `Assigned_To`, `Status`, `SLA Status` |
| Slicers (×2) | `Priority`, `Assigned_To` (these filter the table) |

Save as `ITSM_Governance_Dashboard.pbix` in the project folder.

### 4e. Numbers your dashboard should show with the sample data

Use these to check your work before taking screenshots.

| Metric | Expected |
|---|---|
| Total Tickets | 8 |
| Open Tickets | 1 (INC-104) |
| In Progress | 1 (INC-106) |
| Closed Tickets | 6 |
| % SLA Compliance | 50% (3 met out of 6 closed) |

| Ticket | Resolution Hours | Target | SLA Status |
|---|---|---|---|
| INC-101 | 3.50 | 4 | Met SLA |
| INC-102 | 27.75 | 24 | Breached SLA |
| INC-103 | 2.50 | 2 | Breached SLA |
| INC-104 | n/a | 48 | Pending |
| INC-105 | 5.42 | 4 | Breached SLA |
| INC-106 | n/a | 24 | Pending |
| INC-107 | 2.25 | 4 | Met SLA |
| INC-108 | 29.50 | 48 | Met SLA |

If you add INC-109 as an open ticket, Total becomes 9 and Open becomes 2.

---

## Screenshots to capture

Take these from your own Power Platform and Power BI work and save them in `/screenshots` with these names (the full checklist is in `power_platform/PowerApp_and_Flow_Setup.md`):

| File | What it shows |
|---|---|
| `1_power_app_browse.png` | Browse screen with the "VOIS Operational & ITSM Tracker" header and INC-109 |
| `2_power_app_new_ticket.png` | New ticket form filled in |
| `3_power_automate_flow.png` | Flow canvas: trigger, condition, email |
| `4_flow_run_succeeded.png` | Successful run in run history |
| `5_alert_email.png` | The alert email in your inbox |
| `6_power_bi_dashboard.png` | Finished Power BI dashboard |

Then add them to this README, for example:

```markdown
![Power BI Dashboard](screenshots/6_power_bi_dashboard.png)
```

## Key learnings / skills demonstrated

- Low-code app development with Power Apps over an Excel Online table
- Event-driven automation and conditional alerting with Power Automate
- Data modelling and cleaning in Power Query (M)
- KPI design with DAX measures (SLA compliance, resolution time)
- ITSM concepts: incident priority, SLA targets, breach tracking, operational governance
