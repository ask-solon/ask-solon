"""ISO3 codes and the entity names Our World in Data uses (EU27, G20, other large states)."""

from __future__ import annotations

ISO3_TO_OWID_NAME: dict[str, str] = {
    # EU27
    "AUT": "Austria", "BEL": "Belgium", "BGR": "Bulgaria", "HRV": "Croatia", "CYP": "Cyprus",
    "CZE": "Czechia", "DNK": "Denmark", "EST": "Estonia", "FIN": "Finland", "FRA": "France",
    "DEU": "Germany", "GRC": "Greece", "HUN": "Hungary", "IRL": "Ireland", "ITA": "Italy",
    "LVA": "Latvia", "LTU": "Lithuania", "LUX": "Luxembourg", "MLT": "Malta",
    "NLD": "Netherlands", "POL": "Poland", "PRT": "Portugal", "ROU": "Romania",
    "SVK": "Slovakia", "SVN": "Slovenia", "ESP": "Spain", "SWE": "Sweden",
    # other Europe
    "GBR": "United Kingdom", "NOR": "Norway", "CHE": "Switzerland", "ISL": "Iceland",
    "UKR": "Ukraine", "RUS": "Russia", "TUR": "Turkey", "SRB": "Serbia", "BLR": "Belarus",
    # Americas
    "USA": "United States", "CAN": "Canada", "MEX": "Mexico", "BRA": "Brazil",
    "ARG": "Argentina", "CHL": "Chile", "COL": "Colombia", "PER": "Peru", "VEN": "Venezuela",
    "CUB": "Cuba", "URY": "Uruguay", "ECU": "Ecuador", "BOL": "Bolivia",
    # Asia and Pacific
    "CHN": "China", "JPN": "Japan", "IND": "India", "KOR": "South Korea",
    "PRK": "North Korea", "IDN": "Indonesia", "PAK": "Pakistan", "BGD": "Bangladesh",
    "VNM": "Vietnam", "THA": "Thailand", "PHL": "Philippines", "MYS": "Malaysia",
    "SGP": "Singapore", "TWN": "Taiwan", "HKG": "Hong Kong", "AUS": "Australia",
    "NZL": "New Zealand", "KAZ": "Kazakhstan", "LKA": "Sri Lanka", "NPL": "Nepal",
    "MMR": "Myanmar", "AFG": "Afghanistan",
    # Middle East and Africa
    "SAU": "Saudi Arabia", "ARE": "United Arab Emirates", "IRN": "Iran", "IRQ": "Iraq",
    "ISR": "Israel", "EGY": "Egypt", "ZAF": "South Africa", "NGA": "Nigeria",
    "KEN": "Kenya", "ETH": "Ethiopia", "GHA": "Ghana", "MAR": "Morocco", "DZA": "Algeria",
    "TUN": "Tunisia", "TZA": "Tanzania", "UGA": "Uganda", "SEN": "Senegal",
    "COD": "Democratic Republic of Congo", "SDN": "Sudan", "SYR": "Syria", "JOR": "Jordan",
    "LBN": "Lebanon", "QAT": "Qatar", "KWT": "Kuwait",
}  # fmt: skip

_NAME_TO_ISO3 = {name.lower(): code for code, name in ISO3_TO_OWID_NAME.items()}


def owid_name(geography: str) -> str:
    """``DEU`` -> ``Germany``; a name (or anything unknown) is returned unchanged."""
    return ISO3_TO_OWID_NAME.get(geography.strip().upper(), geography.strip())


def iso3_for(entity: str) -> str | None:
    """``Germany`` -> ``DEU``; ``World`` and regions -> ``None``."""
    return _NAME_TO_ISO3.get(entity.strip().lower())
