export const LOCATION_TYPES = [
  "Hostel",
  "Academic Block",
  "Mess",
  "Student Activity Center",
  "Sports Complex",
  "Other / Not Sure",
];

export const DEFAULT_DEPARTMENT_TEMPLATES = {
  Hostel: [
    {
      name: "Electrical",
      sla_days: 2,
      complaint_types: [
        "Power Failure",
        "Fan Not Working",
        "Light Not Working",
        "Switch Problem",
        "Socket Problem",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Plumbing",
      sla_days: 3,
      complaint_types: [
        "Water Leakage",
        "Tap Not Working / Tap Leakage",
        "No Water Supply",
        "Low Water Pressure",
        "Toilet Flush Not Working",
        "Toilet Blockage",
        "Wash Basin / Sink Blockage",
        "Drainage Blockage",
        "Shower Not Working",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Network",
      sla_days: 3,
      complaint_types: [
        "Wi-Fi Not Working",
        "Wi-Fi Connected but No Internet",
        "Slow Internet",
        "Frequent Wi-Fi Disconnection",
        "Weak Wi-Fi Signal",
        "Unable to Connect to Wi-Fi",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Housekeeping",
      sla_days: 1,
      complaint_types: [
        "Room Cleaning Required",
        "Washroom / Bathroom Cleaning",
        "Dustbin / Waste Removal",
        "Corridor / Common Area Cleaning",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Furniture & Fixtures",
      sla_days: 5,
      complaint_types: [
        "Cot / Bed Frame Issue",
        "Study Table / Chair Damaged",
        "Cupboard / Wardrobe Lock/Door Issue",
        "Door / Window Latch Problem",
        "Mirror / Shelf Issue",
        "Missing Furniture / Item",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Other / Not Sure",
      sla_days: 2,
      complaint_types: ["General Issue"],
      enabled: true,
    },
  ],
  "Academic Block": [
    {
      name: "Electrical & AV / Classroom Equipment",
      sla_days: 2,
      complaint_types: [
        "Power Failure / No Power Supply",
        "Projector Not Working / No Display",
        "HDMI / VGA Cable / Connectivity Issue",
        "Audio / Speaker / Mic Issue",
        "Fan Not Working",
        "Light Not Working",
        "Smart Board / Digital Board Issue",
        "AC / Air Conditioning Issue",
        "Switch / Socket Problem",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Plumbing",
      sla_days: 3,
      complaint_types: [
        "Water Leakage",
        "Tap Not Working / Tap Leakage",
        "No Water Supply",
        "Toilet Flush Not Working",
        "Toilet / Urinal Blockage",
        "Wash Basin / Sink Blockage",
        "Drainage Blockage",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Network / IT",
      sla_days: 3,
      complaint_types: [
        "Wi-Fi Not Working",
        "Ethernet / LAN Port Not Working",
        "Wi-Fi Connected but No Internet",
        "Slow Internet Connection",
        "Weak Wi-Fi Signal",
        "Unable to Connect to Campus Network",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Housekeeping",
      sla_days: 1,
      complaint_types: [
        "Classroom / Lab Cleaning Required",
        "Washroom Cleaning Required",
        "Dustbin / Waste Removal",
        "Corridor / Staircase Cleaning",
        "Board Cleaning / Dusting Required",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Furniture & Fixtures",
      sla_days: 5,
      complaint_types: [
        "Desk / Bench Damaged",
        "Chair / Podium Issue",
        "Door / Lock / Window Latch Issue",
        "Whiteboard / Blackboard Damaged",
        "Missing Furniture / Item",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Library Facilities & Systems",
      sla_days: 3,
      complaint_types: [
        "Wi-Fi / E-Library Desktop / OPAC System Issue",
        "RFID / Book Scanner / Printer Issue",
        "Reading Desk Power Socket / Lamp Issue",
        "AC / Ventilation Issue (Reading Area)",
        "Study Table / Chair / Bookshelf Damaged",
        "Noise Disturbance / Quiet Zone Violation",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Other / Not Sure",
      sla_days: 2,
      complaint_types: ["General Issue"],
      enabled: true,
    },
  ],
  Mess: [
    {
      name: "Hygiene & Housekeeping",
      sla_days: 1,
      complaint_types: [
        "Dining Table / Area Cleaning Required",
        "Handwash / Sink Area Unclean",
        "Dustbin Overflowing / Waste Removal",
        "Pest / Insect Issue",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Food Quality & Catering",
      sla_days: 1,
      complaint_types: [
        "Food Quality / Taste Issue",
        "Undercooked / Raw Food",
        "Foreign Object in Food",
        "Food / Utensil Shortage",
        "Counter / Service Delay",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Maintenance & Equipment",
      sla_days: 3,
      complaint_types: [
        "Water Cooler / Dispenser Issue",
        "Food Warmer / Bain-Marie Not Working",
        "Exhaust Fan / Ventilation Issue",
        "Lighting / Electrical Issue",
        "Fly Catcher Machine Not Working",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Furniture & Seating",
      sla_days: 5,
      complaint_types: [
        "Dining Table Damaged / Wobbly",
        "Chair / Bench Damaged",
        "Missing Furniture / Item",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Plumbing",
      sla_days: 3,
      complaint_types: [
        "Handwash Tap Leakage / Not Working",
        "Drinking Water Supply Issue",
        "Sink / Drainage Blockage",
        "Washroom Plumbing Issue",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Other / Not Sure",
      sla_days: 2,
      complaint_types: ["General Mess Issue"],
      enabled: true,
    },
  ],
  "Student Activity Center": [
    {
      name: "Sound, Lighting & Stage AV",
      sla_days: 2,
      complaint_types: [
        "Speaker / Sound System Issue",
        "Microphone / Audio Mixer Problem",
        "Stage Lights / Spotlights Not Working",
        "Projector / Display Screen Issue",
        "HDMI / Cable / Adapter Missing or Damaged",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Equipment & Sports Goods",
      sla_days: 3,
      complaint_types: [
        "Indoor Games Equipment Damaged (TT, Carrom, Chess, etc.)",
        "Gym Equipment Faulty / Broken",
        "Music Instrument / Studio Gear Damaged",
        "Missing Activity Equipment / Item",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Housekeeping & Facilities",
      sla_days: 1,
      complaint_types: [
        "Main Hall / Auditorium Cleaning Required",
        "Gymnasium / Activity Area Unclean",
        "Washroom Cleaning Required",
        "Dustbin Overflowing / Waste Removal",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Electrical & Air Conditioning",
      sla_days: 2,
      complaint_types: [
        "AC / Ventilation Not Working",
        "Power Failure / Trip",
        "Fan / Light Issue",
        "Socket / Power Point Problem",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Plumbing",
      sla_days: 3,
      complaint_types: [
        "Water Cooler / Dispenser Leakage or Not Working",
        "Washroom Tap / Flush Leakage",
        "Sink / Drainage Blockage",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Other / Not Sure",
      sla_days: 2,
      complaint_types: ["General SAC Issue"],
      enabled: true,
    },
  ],
  "Sports Complex": [
    {
      name: "Grounds, Courts & Fields",
      sla_days: 3,
      complaint_types: [
        "Court / Turf Surface Damaged",
        "Net / Post / Goalpost Damaged or Missing",
        "Field Marking / Fencing Issue",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Sports Equipment & Gear",
      sla_days: 3,
      complaint_types: [
        "Equipment Damaged / Broken",
        "Missing Sports Equipment / Item",
        "Locker / Storage Locker Lock Issue",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Lighting, Electrical & Floodlights",
      sla_days: 2,
      complaint_types: [
        "Ground / Court Floodlight Not Working",
        "Indoor Court Lighting / Fan Issue",
        "Power Outlet / Socket Problem",
        "Scoreboard / Display Issue",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Housekeeping & Locker Rooms",
      sla_days: 1,
      complaint_types: [
        "Locker Room / Changing Room Unclean",
        "Court / Gymnasium Cleaning Required",
        "Washroom Cleaning Required",
        "Dustbin Overflowing / Waste Removal",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Plumbing & Showers",
      sla_days: 3,
      complaint_types: [
        "Shower Leakage / Not Working",
        "Tap / Washbasin Leakage",
        "Water Cooler / Drinking Water Dispenser Issue",
        "Toilet / Drainage Blockage",
        "Other / Not Sure",
      ],
      enabled: true,
    },
    {
      name: "Other / Not Sure",
      sla_days: 2,
      complaint_types: ["General Sports Complex Issue"],
      enabled: true,
    },
  ],
  "Other / Not Sure": [
    {
      name: "General Maintenance",
      sla_days: 2,
      complaint_types: [
        "Electrical Issue",
        "Plumbing Issue",
        "Housekeeping Required",
        "Furniture / Fixture Issue",
        "Network Issue",
        "General Complaint / Other",
      ],
      enabled: true,
    },
  ],
};

export const getInitialDepts = (typeKey) => {
  const templates =
    DEFAULT_DEPARTMENT_TEMPLATES[typeKey] ||
    DEFAULT_DEPARTMENT_TEMPLATES["Other / Not Sure"];
  return templates.map((d) => ({
    name: d.name,
    sla_days: d.sla_days,
    complaint_types: [...d.complaint_types],
    enabled: true,
    expanded: false,
    newIssueInput: "",
  }));
};

export const getLocationType = (loc) => {
  if (loc.location_type) return loc.location_type;
  const name = loc.name.toLowerCase();
  if (name.includes("hostel")) return "Hostel";
  if (name.includes("academic")) return "Academic Block";
  if (name.includes("mess")) return "Mess";
  if (name.includes("activity") || name.includes("sac"))
    return "Student Activity Center";
  if (name.includes("sports")) return "Sports Complex";
  return "Other / Not Sure";
};
