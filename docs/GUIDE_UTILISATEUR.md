# User Guide — SRMS-MATE

This guide describes the features available for each role in SRMS-MATE — Biomedical Equipment Management.

---

## Contents

- [Sign In](#sign-in)
- [Production Operator](#production-operator)
- [Production Technician](#production-technician)
- [Maintenance Technician](#maintenance-technician)
- [Warehouse Storekeeper](#warehouse-storekeeper)
- [SRMS-MATE Manager](#srms-mate-manager)

---

## Sign In

### First sign-in

On your first sign-in, your account does not yet have a password.

1. Enter your username and click **Sign In**.
2. The application prompts you to set a password.
3. Enter and confirm your new password, then submit.
4. You are signed in and redirected to your dashboard.

### Subsequent sign-ins

1. Enter your username and password.
2. Click **Sign In**.

### Change your password

From the menu in the top-right corner, open your profile and click **Change Password**.

---

## Production Operator

The **Production Operator** role lets you report equipment anomalies and track the progress of the requests you create.

### Dashboard

When you open the dashboard, it displays:
- your ongoing intervention requests,
- the list of available equipment,
- statistics about your requests.

### Create an intervention request

1. In the menu, click **Intervention Requests**.
2. Click **New intervention request**.
3. Fill in the fields:
   - **Name**: a short title describing the anomaly.
   - **Equipment**: select the equipment concerned.
   - **Assumed Status**: indicate the observed state of the equipment (degraded, stopped, out of service).
   - **Comments**: describe the anomaly in detail.
   - **Documents** (optional): attach a photo or file.
4. Click **Save**.

The request is created with the **Pending** status.

### Track your intervention requests

1. Go to **Intervention Requests**.
2. The list shows all your requests with their current status.

The possible statuses are:

| Status | Meaning |
|--------|---------|
| Pending | The request has been submitted and is awaiting review by the manager |
| Accepted | The manager has taken charge of the request |
| Rejected | The manager rejected the request (reason visible in the details) |
| Converted | A work order has been created from this request |

### Edit a request

A request can only be edited while it is still **Pending** and if you are its author.

1. Open the request.
2. Click **Edit**.
3. Make your changes and save.

### View equipment

1. Go to **Equipment**.
2. Click on a piece of equipment to view its information: location, model, current status and associated documents.

---

## Production Technician

The **Production Technician** role lets you view and process work orders assigned to you, and report interventions.

### Dashboard

The dashboard displays:
- the work orders assigned to you,
- the equipment list,
- statistics about your interventions.

### View your work orders

1. Go to **Work Orders**.
2. The list shows all work orders, with filters by status or equipment.
3. Click a work order to view its details: equipment concerned, diagnosis, required consumables and documents.

### Start a work order

When an intervention physically begins:

1. Open the work order.
2. Click **Start**.
3. The status changes to **In Progress** and the start date is recorded automatically.

### Complete a work order in progress

During the intervention:

1. Open the work order in progress.
2. Click **Edit**.
3. Fill in or update:
   - **Diagnosis**: technical description of the problem observed.
   - **Consumables used**: select the parts or supplies consumed and indicate the quantities.
   - **Documents**: attach photos or reports.
4. Save.

### Close a work order

When the intervention is finished:

1. Open the work order.
2. Verify that the diagnosis and consumables have been filled in.
3. Click **Finish**.
4. The status changes to **Completed** and the end date is recorded. The manager is notified for approval.

> If the manager rejects the closure, a rejection comment is visible in the work order details. Correct the requested information and submit it again.

### View equipment

1. Go to **Equipment**.
2. View equipment information: status, maintenance counters, maintenance plans, status history and KPIs.
3. You can edit equipment information and attach documents.

### View maintenance counters

1. From the equipment details, open the **Counters** tab.
2. Counters display the current value and the next maintenance due date.
3. You can update a counter value after an intervention.

### Report an intervention request

A technician can also create an intervention request if they notice an anomaly during their rounds, following the same procedure as an operator.

---

## Maintenance Technician

The **Maintenance Technician** role has the same actions as [Production Technician](#production-technician) (viewing and processing assigned work orders, reporting interventions, viewing equipment and counters), with two additional capabilities:

### Access the maintenance calendar

1. Go to **Calendar**.
2. The calendar displays scheduled interventions (work orders with a due date) and upcoming preventive maintenance due dates.

### Create and edit preventive maintenance plans

1. Go to **Equipment** and open a piece of equipment.
2. Open the **Maintenance Plans** tab.
3. Create a plan by entering its name, type, required certifications, required consumables and associated documents.
4. Add trigger counters (numeric or calendar-based) with their threshold and periodicity.

---

## Warehouse Storekeeper

The **Warehouse Storekeeper** role lets you manage consumable inventory and warehouses, and approve consumable requests on work orders.

### Dashboard

The dashboard displays a summary of stock levels by warehouse.

### Manage consumables

#### Create a consumable

1. Go to **Inventory > Consumables**.
2. Click **New consumable**.
3. Enter the description, the low-stock alert threshold, and optionally an image.
4. Save.

#### Edit or delete a consumable

1. Open the consumable.
2. Click **Edit** or **Delete**.

### Manage warehouses

#### Create a warehouse

1. Go to **Inventory > Warehouses**.
2. Click **New warehouse**.
3. Enter its name, indicate whether it is mobile, and optionally its address.
4. Save.

### Record a purchase

When a delivery of consumables is received:

1. Go to **Inventory > Consumables** and open the consumable.
2. Click **Record a purchase**.
3. Enter:
   - the date,
   - the quantity purchased,
   - the unit price,
   - the supplier and the manufacturer.
4. In the next step, distribute the purchased quantity among the warehouses.
5. Confirm the purchase. Warehouse stock levels are updated automatically.

### Transfer stock between warehouses

1. From the consumable details, click **Transfer stock**.
2. Select the source warehouse, the destination warehouse and the quantity.
3. Confirm.

### Approve a consumable request on a work order

When a technician has requested consumables on a work order, the storekeeper must confirm the physical handover of the parts:

1. Go to **Work Orders**.
2. Open the work order and go to the **Consumables** tab.
3. For each consumable to hand over, click **Validate**.
4. The stock in the corresponding warehouse is decremented automatically.

### Monitor stock alerts

Consumables whose stock is below the defined threshold appear as alerts in the consumables list. Record a purchase to restock.

---

## SRMS-MATE Manager

The **SRMS-MATE Manager** role has full rights in the application: processing requests, managing interventions, equipment, users and reference data.

### Dashboard

The dashboard displays an overall view:
- all ongoing intervention requests,
- all work orders and their statuses,
- equipment and stock alerts,
- complete maintenance statistics.

### Process an intervention request

1. Go to **Intervention Requests**.
2. Open a **Pending** request.
3. Review the description and attached documents.
4. Choose an action:
   - **Accept**: the request is taken charge of.
   - **Reject**: enter a reason for rejection.
   - **Convert to work order**: creates a work order directly from the request (enter the initial diagnosis and update the equipment status if needed).

### Create and manage work orders

#### Create a work order manually

1. Go to **Work Orders**.
2. Click **New work order**.
3. Enter the name, type (corrective or preventive), due date, estimated duration, initial diagnosis and associated intervention request.
4. Save.

#### Assign technicians

1. Open the work order.
2. In the **Assigned Technicians** section, select one or more technicians.
3. Save. The selected technicians see the work order appear in their list.

#### Approve or reject a work order closure

When a technician submits a work order for closure (**Completed** status):

1. Open the work order.
2. Check the diagnosis, consumables and documents.
3. Choose:
   - **Accept closure**: the work order moves to **Closed**.
   - **Reject closure**: enter a comment indicating what must be completed. The work order returns to **In Progress**.

### Manage equipment

#### Create a piece of equipment

1. Go to **Equipment**.
2. Click **New equipment**.
3. Enter: description, serial number, reference, location, model, manufacturer, supplier, commissioning date and purchase price.
4. Save.

#### Archive a piece of equipment

Archiving equipment automatically closes all its ongoing intervention requests and work orders.

1. Open the equipment.
2. Click **Archive**.

#### View performance indicators (KPIs)

From the equipment details, the **KPI** tab displays:
- the number of failures,
- MTBF (mean time between failures),
- MTTR (mean time to repair).

#### View status history

From the equipment details, the **Status History** tab displays a Gantt chart representing operational, degraded, stopped and out-of-service periods.

### Manage preventive maintenance plans

1. Go to **Equipment** and open a piece of equipment.
2. Open the **Maintenance Plans** tab.
3. Create a plan by entering its name, type, required certifications, required consumables and associated documents.
4. Add trigger counters (numeric or calendar-based) with their threshold and periodicity.

### View the maintenance calendar

1. Go to **Calendar**.
2. The calendar displays all scheduled interventions (work orders with a due date) and upcoming preventive maintenance due dates.
3. You can filter by period or by technician.

### Manage users

#### Create a user

1. Go to **Users**.
2. Click **New user**.
3. Enter the last name, first name, email, username and role.
4. Save. The user will set their password on their first sign-in.

#### Edit a user's permissions

Permissions can be customized user by user, independently of the role:

1. Open the user's profile.
2. Go to the **Permissions** tab.
3. Check or uncheck the desired permissions.
4. Save. These custom permissions override those of the role.

To revert to the role's permissions, click **Reset Permissions**.

#### Deactivate a user

1. Open the user's profile.
2. Click **Deactivate account**. The user can no longer sign in, but their data is preserved.

### Manage reference data

From the **Data Management** menu, you can manage:
- **Locations** (site / building / room hierarchy),
- **Manufacturers** and **Suppliers**,
- **Equipment Models**,
- **Document Types**,
- **Roles** and their permissions.

#### Create a role

1. Go to **Data Management > Roles**.
2. Click **New role**.
3. Name the role and select the associated permissions.
4. You can **duplicate** an existing role as a starting template.

### Export data

From the **Exports** menu, you can export to Excel:
- equipment, statuses, counters and thresholds,
- intervention requests and work orders,
- consumables, stock, warehouses and purchase history,
- users, suppliers, manufacturers and locations.
