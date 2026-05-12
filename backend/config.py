import os

PROJECT_NAME = "Project Resource Tracker"
CONTRACT_LABEL = "Sample Contract · FY24-FY27"
PROJECT_ID = "SAMPLE"
CURRENT_MONTH = os.environ.get("CURRENT_MONTH", "2026-04")
DEFAULT_FILE_PATHS = [
    "data/Sample Resource Tracker.xlsm",
    "data/Sample Resource Tracker.xlsx",
]
RU_SHEETS = ["RU001", "RU002", "RU003", "RU004", "RU005"]

LEVEL_CANONICAL = {
    1: "1-Managing Director",
    2: "2-Associate Director",
    3: "3-Senior Manager",
    4: "4-Manager",
    5: "5-Consultant",
    6: "6-Analyst",
    7: "7-Associate",
    8: "8-Specialist",
    9: "9-Senior Analyst",
    10: "10-Senior Consultant",
    11: "11-Senior Specialist",
    12: "12-Associate",
}

LEVEL_ALIASES = {
    "MD": "1-Managing Director",
    "Associate Director": "2-Associate Director",
    "AD": "2-Associate Director",
    "SM": "3-Senior Manager",
    "Senior Manager": "3-Senior Manager",
    "MGR": "4-Manager",
    "Manager": "4-Manager",
    "CONS": "5-Consultant",
    "Consultant": "5-Consultant",
    "AN": "6-Analyst",
    "Analyst": "6-Analyst",
    "ASSOC": "7-Associate",
    "Associate": "12-Associate",
}

ORG_PEERS = [
    {
        "id": "EXEC001",
        "name": "Sarah Mitchell",
        "title": "Program Executive",
        "role": "Program Executive",
        "level": "1-Managing Director",
        "children": [
            {
                "id": "PM001",
                "name": "Alice Chen",
                "title": "RU Lead",
                "role": "Project Manager",
                "level": "3-Senior Manager",
                "ru_id": "RU001",
                "children": [
                    {"id": "TL001", "name": "Marcus Reilly", "title": "Tech Lead", "role": "Technical Lead", "level": "4-Manager", "ru_id": "RU001", "children": []},
                    {"id": "DL001", "name": "Priya Nair", "title": "Delivery Lead", "role": "Delivery Lead", "level": "4-Manager", "ru_id": "RU001", "children": []},
                ],
            },
            {
                "id": "PM002",
                "name": "Bob Thornton",
                "title": "RU Lead",
                "role": "Project Manager",
                "level": "3-Senior Manager",
                "ru_id": "RU002",
                "children": [
                    {"id": "TL002", "name": "Diana Park", "title": "Security Architect", "role": "Architect", "level": "4-Manager", "ru_id": "RU002", "children": []},
                ],
            },
            {
                "id": "PM003",
                "name": "Carol Singh",
                "title": "RU Lead",
                "role": "Project Manager",
                "level": "3-Senior Manager",
                "ru_id": "RU003",
                "children": [
                    {"id": "TL003", "name": "Omar Hassan", "title": "Cloud Architect", "role": "Architect", "level": "4-Manager", "ru_id": "RU003", "children": []},
                    {"id": "DL003", "name": "Sophie Laurent", "title": "Migration Lead", "role": "Delivery Lead", "level": "4-Manager", "ru_id": "RU003", "children": []},
                ],
            },
            {
                "id": "PM004",
                "name": "Derek Walsh",
                "title": "RU Lead",
                "role": "Project Manager",
                "level": "3-Senior Manager",
                "ru_id": "RU004",
                "children": [
                    {"id": "TL004", "name": "Aisha Khan", "title": "Data Engineer Lead", "role": "Technical Lead", "level": "4-Manager", "ru_id": "RU004", "children": []},
                ],
            },
            {
                "id": "PM005",
                "name": "Eva Kowalski",
                "title": "RU Lead",
                "role": "Project Manager",
                "level": "3-Senior Manager",
                "ru_id": "RU005",
                "children": [
                    {"id": "TL005", "name": "Liam O'Brien", "title": "DevOps Lead", "role": "Technical Lead", "level": "4-Manager", "ru_id": "RU005", "children": []},
                ],
            },
        ],
    },
]
SECONDED_TEAM = [
    {"id": "SEC001", "name": "Rachel Goldstein", "title": "PMO Analyst", "role": "PMO", "level": "5-Consultant", "children": []},
    {"id": "SEC002", "name": "Ken Watanabe", "title": "Risk & Controls Advisor", "role": "Risk Advisor", "level": "3-Senior Manager", "children": []},
    {"id": "SEC003", "name": "Maya Singh", "title": "Finance Business Partner", "role": "Finance", "level": "4-Manager", "children": []},
]
WORKING_DAYS_DEFAULT = 21
HOURS_PER_DAY_DEFAULT = 8
OVER_ALLOCATION_PCT = 105
FY_START_MONTH = 9  # September
