from models.department import Department

from models.location import Location


from utils.logger import get_logger


logger = get_logger(__name__)


def seed_locations_and_departments(data):
    changed = False
    if "locations" not in data or data["locations"] is None:
        data["locations"] = []

    existing_loc_ids = {l["location_id"]: l for l in data["locations"]}

    existing_loc_names = {
        l["name"].strip().lower(): l for l in data["locations"] if l.get("name")
    }

    template_locations = [
        Location(
            "Other / Not Sure",
            location_id="LOC_OTHER",
            location_type="Other / Not Sure",
            in_charge_id="USR_ADMIN",
            app_manager_id="USR_ADMIN",
        ).to_dict(),
    ]

    for tloc in template_locations:
        if (
            tloc["location_id"] not in existing_loc_ids
            and tloc["name"].strip().lower() not in existing_loc_names
        ):
            data["locations"].append(tloc)

            existing_loc_ids[tloc["location_id"]] = tloc

            existing_loc_names[tloc["name"].strip().lower()] = tloc

            changed = True

    # Starting locations and assignments (2 locations per type)

    initial_locations_spec = [
        # Group 1: Assigned to App Manager 1 and Warden 1
        {
            "id": "LOC_HOSTEL_1",
            "name": "Hostel 1",
            "type": "Hostel",
            "mgr": "USR_MANAGER",
            "warden": "USR_WARDEN",
        },
        {
            "id": "LOC_ACADEMIC_1",
            "name": "Academic Block 1",
            "type": "Academic Block",
            "mgr": "USR_MANAGER",
            "warden": "USR_WARDEN",
        },
        {
            "id": "LOC_MESS_1",
            "name": "Mess 1",
            "type": "Mess",
            "mgr": "USR_MANAGER",
            "warden": "USR_WARDEN",
        },
        {
            "id": "LOC_SAC_1",
            "name": "Student Activity Center 1",
            "type": "Student Activity Center",
            "mgr": "USR_MANAGER",
            "warden": "USR_WARDEN",
        },
        {
            "id": "LOC_SPORTS_1",
            "name": "Sports Complex 1",
            "type": "Sports Complex",
            "mgr": "USR_MANAGER",
            "warden": "USR_WARDEN",
        },
        # Group 2: Assigned to App Manager 2 and Warden 2
        {
            "id": "LOC_HOSTEL_2",
            "name": "Hostel 2",
            "type": "Hostel",
            "mgr": "USR_MANAGER_2",
            "warden": "USR_WARDEN_2",
        },
        {
            "id": "LOC_ACADEMIC_2",
            "name": "Academic Block 2",
            "type": "Academic Block",
            "mgr": "USR_MANAGER_2",
            "warden": "USR_WARDEN_2",
        },
        {
            "id": "LOC_MESS_2",
            "name": "Mess 2",
            "type": "Mess",
            "mgr": "USR_MANAGER_2",
            "warden": "USR_WARDEN_2",
        },
        {
            "id": "LOC_SAC_2",
            "name": "Student Activity Center 2",
            "type": "Student Activity Center",
            "mgr": "USR_MANAGER_2",
            "warden": "USR_WARDEN_2",
        },
        {
            "id": "LOC_SPORTS_2",
            "name": "Sports Complex 2",
            "type": "Sports Complex",
            "mgr": "USR_MANAGER_2",
            "warden": "USR_WARDEN_2",
        },
    ]

    for lspec in initial_locations_spec:
        loc_match = existing_loc_ids.get(lspec["id"]) or existing_loc_names.get(
            lspec["name"].strip().lower()
        )

        if not loc_match:
            new_loc = Location(
                lspec["name"],
                location_id=lspec["id"],
                in_charge_id=lspec["warden"],
                app_manager_id=lspec["mgr"],
                location_type=lspec["type"],
            ).to_dict()

            data["locations"].append(new_loc)

            existing_loc_ids[lspec["id"]] = new_loc

            existing_loc_names[lspec["name"].strip().lower()] = new_loc

            changed = True

        else:
            if not loc_match.get("app_manager_id"):
                loc_match["app_manager_id"] = lspec["mgr"]

                changed = True

            if not loc_match.get("in_charge_id"):
                loc_match["in_charge_id"] = lspec["warden"]

                changed = True

            if not loc_match.get("location_type"):
                loc_match["location_type"] = lspec["type"]

                changed = True

    if "departments" not in data or data["departments"] is None:
        data["departments"] = []

    template_departments = [
        Department(
            "Electrical",
            2,
            department_id="DEPT_HOSTEL_ELECTRICAL",
            complaint_types=[
                "Power Failure",
                "Fan Not Working",
                "Light Not Working",
                "Switch Problem",
                "Socket Problem",
                "Projector Not Working / No Display",
                "Audio / Speaker / Mic Issue",
                "AC / Air Conditioning Issue",
                "Other / Not Sure",
            ],
            coordinator_id="USR_COORD_1",
            coordinator_2_id="USR_COORD_2",
        ).to_dict(),
        Department(
            "Plumbing",
            3,
            department_id="DEPT_HOSTEL_PLUMBING",
            complaint_types=[
                "Water Leakage",
                "Tap Not Working / Tap Leakage",
                "No Water Supply",
                "Low Water Pressure",
                "Toilet Flush Not Working",
                "Toilet Blockage",
                "Wash Basin / Sink Blockage",
                "Drainage Blockage",
                "Shower Not Working",
                "Water Cooler / Dispenser Issue",
                "Other / Not Sure",
            ],
            coordinator_id="USR_COORD_1",
            coordinator_2_id="USR_COORD_2",
        ).to_dict(),
        Department(
            "Housekeeping",
            1,
            department_id="DEPT_HOSTEL_HOUSEKEEPING",
            complaint_types=[
                "Room Cleaning Required",
                "Washroom / Bathroom Cleaning",
                "Dustbin / Waste Removal",
                "Corridor / Common Area Cleaning",
                "Classroom / Lab Cleaning Required",
                "Other / Not Sure",
            ],
            coordinator_id="USR_COORD_1",
            coordinator_2_id="USR_COORD_2",
        ).to_dict(),
        Department(
            "Furniture & Fixtures",
            5,
            department_id="DEPT_HOSTEL_FURNITURE",
            complaint_types=[
                "Cot / Bed Frame Issue",
                "Study Table / Chair Damaged",
                "Cupboard / Wardrobe Lock/Door Issue",
                "Door / Window Latch Problem",
                "Desk / Bench Damaged",
                "Carpenter Repair Work",
                "Missing Furniture / Item",
                "Other / Not Sure",
            ],
            coordinator_id="USR_COORD_1",
            coordinator_2_id="USR_COORD_2",
        ).to_dict(),
        Department(
            "Network & IT",
            3,
            department_id="DEPT_HOSTEL_NETWORK",
            complaint_types=[
                "Wi-Fi Not Working",
                "Wi-Fi Connected but No Internet",
                "Slow Internet",
                "Frequent Wi-Fi Disconnection",
                "Weak Wi-Fi Signal",
                "Ethernet / LAN Port Not Working",
                "Other / Not Sure",
            ],
            coordinator_id="USR_COORD_1",
            coordinator_2_id="USR_COORD_2",
        ).to_dict(),
        Department(
            "Food Quality & Catering",
            1,
            department_id="DEPT_MESS_FOOD",
            complaint_types=[
                "Food Quality / Taste Issue",
                "Undercooked / Raw Food",
                "Foreign Object in Food",
                "Food / Utensil Shortage",
                "Counter / Service Delay",
                "Other / Not Sure",
            ],
            coordinator_id="USR_COORD_1",
            coordinator_2_id="USR_COORD_2",
        ).to_dict(),
        Department(
            "Maintenance & Equipment",
            3,
            department_id="DEPT_MESS_MAINTENANCE",
            complaint_types=[
                "Water Cooler / Dispenser Issue",
                "Food Warmer / Bain-Marie Not Working",
                "Exhaust Fan / Ventilation Issue",
                "Lighting / Electrical Issue",
                "Fly Catcher Machine Not Working",
                "Other / Not Sure",
            ],
            coordinator_id="USR_COORD_1",
            coordinator_2_id="USR_COORD_2",
        ).to_dict(),
        Department(
            "Fire & Safety",
            1,
            department_id="DEPT_CAMPUS_FIRE",
            complaint_types=[
                "Fire Outbreak",
                "Smoke Detected",
                "Gas Leakage Hazard",
                "Fire Extinguisher Inspection",
                "Emergency Exit Blocked",
                "Other / Not Sure",
            ],
            coordinator_id="USR_COORD_1",
            coordinator_2_id="USR_COORD_2",
        ).to_dict(),
        Department(
            "Health & Medical",
            1,
            department_id="DEPT_CAMPUS_MEDICAL",
            complaint_types=[
                "Medical Emergency",
                "First Aid Assistance",
                "Ambulance Request",
                "Clinic Consultation",
                "Health & Hygiene Concern",
                "Other / Not Sure",
            ],
            coordinator_id="USR_COORD_1",
            coordinator_2_id="USR_COORD_2",
        ).to_dict(),
        Department(
            "Other / Not Sure",
            2,
            department_id="DEPT_OTHER_GENERAL",
            complaint_types=[
                "Issue Not Listed / General Complaint",
                "Urgent Safety or Security Issue",
                "Infrastructure / Outdoor Maintenance",
                "General Campus Cleanliness",
            ],
            coordinator_id="USR_COORD_1",
            coordinator_2_id="USR_COORD_2",
        ).to_dict(),
    ]

    existing_dept_ids = {d["department_id"]: d for d in data["departments"]}

    for tdept in template_departments:
        if tdept["department_id"] not in existing_dept_ids:
            data["departments"].append(tdept)

            existing_dept_ids[tdept["department_id"]] = tdept

            changed = True
    return changed
