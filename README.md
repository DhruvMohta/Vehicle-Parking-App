# Vehicle-Parking-App

This project is a multi-user web application designed to manage 4-wheeler parking across various parking lots and spots. The application will feature distinct roles for administrators and regular users, each with specific functionalities.

**Key Features:**

* **Multi-User System:**
    * **Admin (Superuser):** Manages parking lots (creation, editing, deletion), sets parking prices, views real-time parking spot availability, and monitors parked vehicle details. The admin account is pre-existing upon database creation.
    * **User:** Registers, logs in, reserves available parking spots, marks spots as occupied/released, and views personal parking history and costs.
* **Parking Lot Management:** Administrators can define parking lots with attributes such as name, address, price, and maximum number of spots. Parking spots within a lot are generated programmatically based on the specified maximum capacity.
* **Parking Spot Allocation:** Users are automatically assigned the first available parking spot within their chosen lot.
* **Real-time Status Updates:** The application tracks the status of each parking spot (occupied/available) and records parking durations for cost calculation.
* **Reporting & Summaries:** Both admin and user dashboards will provide summary charts related to parking lot/spot status and individual parking history.

**Technical Stack:**

* **Backend:** Flask (Python)
* **Frontend:** Jinja2 (templating), HTML, CSS, Bootstrap
* **Database:** SQLite (programmatically created and managed)

**Core Functionalities:**

* **User Authentication:** Secure login/registration for users and a dedicated login for the admin.
* **Admin Dashboard:**
    * Create, edit, and delete parking lots (deletion only if all spots are empty).
    * View detailed status of all parking spots and parked vehicle information.
    * Manage registered users.
    * Access summary charts for parking lots and spots.
* **User Dashboard:**
    * Browse and select available parking lots.
    * Book a parking spot with automatic allocation.
    * Update parking spot status (occupied/released).
    * View personal parking history and associated costs.


## Setup Instructions
1. Clone the repository
2. Create virtual environment: `python -m venv venv`
3. Install dependencies: `pip install -r requirements.txt`
4. Run the application: `python app.py`

## Default Admin Credentials
- Email: admin@parkaro.com
- Password: admin
