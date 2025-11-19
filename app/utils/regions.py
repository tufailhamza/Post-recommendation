"""Regional mapping for US states"""

# US Regions mapping
US_REGIONS = {
    "Northeast": [
        "Maine", "New Hampshire", "Vermont", "Massachusetts", "Rhode Island",
        "Connecticut", "New York", "New Jersey", "Pennsylvania"
    ],
    "Southeast": [
        "Delaware", "Maryland", "Virginia", "West Virginia", "Kentucky",
        "Tennessee", "North Carolina", "South Carolina", "Georgia", "Florida",
        "Alabama", "Mississippi", "Arkansas", "Louisiana"
    ],
    "Midwest": [
        "Ohio", "Indiana", "Illinois", "Michigan", "Wisconsin", "Minnesota",
        "Iowa", "Missouri", "North Dakota", "South Dakota", "Nebraska", "Kansas"
    ],
    "Southwest": [
        "Texas", "Oklahoma", "New Mexico", "Arizona"
    ],
    "West": [
        "Colorado", "Wyoming", "Montana", "Idaho", "Utah", "Nevada",
        "California", "Oregon", "Washington", "Alaska", "Hawaii"
    ]
}

# Reverse mapping: state -> region
STATE_TO_REGION = {}
for region, states in US_REGIONS.items():
    for state in states:
        STATE_TO_REGION[state] = region


def get_region_states(state: str) -> List[str]:
    """Get all states in the same region as the given state"""
    region = STATE_TO_REGION.get(state)
    if region:
        return US_REGIONS[region]
    return []


def is_in_same_region(state1: str, state2: str) -> bool:
    """Check if two states are in the same region"""
    region1 = STATE_TO_REGION.get(state1)
    region2 = STATE_TO_REGION.get(state2)
    return region1 is not None and region1 == region2

