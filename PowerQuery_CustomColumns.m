// Paste into Power BI > Transform Data > Advanced Editor.
// Adjust the file path in Source to where ITSM_Tickets_Log.xlsx lives on your machine.
let
    Source = Excel.Workbook(File.Contents("C:\Users\<you>\ITSM_Operational_Governance_Tracker\ITSM_Tickets_Log.xlsx"), null, true),
    TicketsTable_Table = Source{[Item = "TicketsTable", Kind = "Table"]}[Data],

    #"Changed Type" = Table.TransformColumnTypes(
        TicketsTable_Table,
        {
            {"Ticket_ID", type text}, {"Category", type text}, {"Priority", type text},
            {"Assigned_To", type text}, {"Status", type text},
            {"Created_Date", type datetime}, {"Resolved_Date", type datetime},
            {"SLA_Target_Hours", Int64.Type}
        }
    ),

    // Governance metric 1: Resolution Hours (null while the ticket is still unresolved)
    #"Added Resolution Hours" = Table.AddColumn(
        #"Changed Type", "Resolution Hours",
        each if [Resolved_Date] = null then null
             else Duration.TotalHours([Resolved_Date] - [Created_Date]),
        type number
    ),

    // Governance metric 2: SLA Status ("Pending" for unresolved tickets so they are not counted as breaches)
    #"Added SLA Status" = Table.AddColumn(
        #"Added Resolution Hours", "SLA Status",
        each if [Resolution Hours] = null then "Pending"
             else if [Resolution Hours] <= [SLA_Target_Hours] then "Met SLA"
             else "Breached SLA",
        type text
    )
in
    #"Added SLA Status"
