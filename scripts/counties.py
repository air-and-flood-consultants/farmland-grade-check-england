"""The 47 counties people know (the City of London is with Greater London), built from the 153 councils that run county services.

Several of those councils are single towns with a handful of surveys, so they are joined into the ceremonial county they sit in
(Lieutenancies Act 1997). One council, Stockton-on-Tees, is split between two; here all of it is in County Durham.
"""

_GROUPS = {
    "Bedfordshire": "Bedford|Central Bedfordshire|Luton",
    "Berkshire": "Bracknell Forest|Reading|Slough|West Berkshire|Windsor and Maidenhead|Wokingham",
    "Bristol": "Bristol, City of",
    "Buckinghamshire": "Buckinghamshire|Milton Keynes",
    "Cambridgeshire": "Cambridgeshire|Peterborough",
    "Cheshire": "Cheshire East|Cheshire West and Chester|Halton|Warrington",
    "Cornwall": "Cornwall|Isles of Scilly",
    "County Durham": "County Durham|Darlington|Hartlepool|Stockton-on-Tees",
    "Cumbria": "Cumberland|Westmorland and Furness",
    "Derbyshire": "Derbyshire|Derby",
    "Devon": "Devon|Plymouth|Torbay",
    "Dorset": "Dorset|Bournemouth, Christchurch and Poole",
    "East Riding of Yorkshire": "East Riding of Yorkshire|Kingston upon Hull, City of",
    "East Sussex": "East Sussex|Brighton and Hove",
    "Essex": "Essex|Southend-on-Sea|Thurrock",
    "Gloucestershire": "Gloucestershire|South Gloucestershire",
    "Greater London": "Barking and Dagenham|Barnet|Bexley|Brent|Bromley|Camden|City of London|Croydon|Ealing|Enfield|Greenwich|Hackney|Hammersmith and Fulham|Haringey|Harrow|Havering|Hillingdon|Hounslow|"
    "Islington|Kensington and Chelsea|Kingston upon Thames|Lambeth|Lewisham|Merton|Newham|Redbridge|Richmond upon Thames|Southwark|Sutton|Tower Hamlets|Waltham Forest|Wandsworth|Westminster",
    "Greater Manchester": "Bolton|Bury|Manchester|Oldham|Rochdale|Salford|Stockport|Tameside|Trafford|Wigan",
    "Hampshire": "Hampshire|Portsmouth|Southampton",
    "Herefordshire": "Herefordshire, County of",
    "Hertfordshire": "Hertfordshire",
    "Isle of Wight": "Isle of Wight",
    "Kent": "Kent|Medway",
    "Lancashire": "Lancashire|Blackburn with Darwen|Blackpool",
    "Leicestershire": "Leicestershire|Leicester",
    "Lincolnshire": "Lincolnshire|North Lincolnshire|North East Lincolnshire",
    "Merseyside": "Knowsley|Liverpool|Sefton|St. Helens|Wirral",
    "Norfolk": "Norfolk",
    "North Yorkshire": "North Yorkshire|York|Middlesbrough|Redcar and Cleveland",
    "Northamptonshire": "North Northamptonshire|West Northamptonshire",
    "Northumberland": "Northumberland",
    "Nottinghamshire": "Nottinghamshire|Nottingham",
    "Oxfordshire": "Oxfordshire",
    "Rutland": "Rutland",
    "Shropshire": "Shropshire|Telford and Wrekin",
    "Somerset": "Somerset|Bath and North East Somerset|North Somerset",
    "South Yorkshire": "Barnsley|Doncaster|Rotherham|Sheffield",
    "Staffordshire": "Staffordshire|Stoke-on-Trent",
    "Suffolk": "Suffolk",
    "Surrey": "Surrey",
    "Tyne and Wear": "Gateshead|Newcastle upon Tyne|North Tyneside|South Tyneside|Sunderland",
    "Warwickshire": "Warwickshire",
    "West Midlands": "Birmingham|Coventry|Dudley|Sandwell|Solihull|Walsall|Wolverhampton",
    "West Sussex": "West Sussex",
    "West Yorkshire": "Bradford|Calderdale|Kirklees|Leeds|Wakefield",
    "Wiltshire": "Wiltshire|Swindon",
    "Worcestershire": "Worcestershire",
}

COUNTY = {council: county for county, councils in _GROUPS.items() for council in councils.split("|")}

_REGIONS = {
    "North East": "County Durham|Northumberland|Tyne and Wear",
    "North West": "Cheshire|Cumbria|Greater Manchester|Lancashire|Merseyside",
    "Yorkshire": "East Riding of Yorkshire|North Yorkshire|South Yorkshire|West Yorkshire",
    "East Midlands": "Derbyshire|Leicestershire|Lincolnshire|Northamptonshire|Nottinghamshire|Rutland",
    "West Midlands": "Herefordshire|Shropshire|Staffordshire|Warwickshire|West Midlands|Worcestershire",
    "East of England": "Bedfordshire|Cambridgeshire|Essex|Hertfordshire|Norfolk|Suffolk",
    "London and South East": "Berkshire|Buckinghamshire|East Sussex|Greater London|Hampshire|Isle of Wight|Kent|Oxfordshire|Surrey|West Sussex",
    "South West": "Bristol|Cornwall|Devon|Dorset|Gloucestershire|Somerset|Wiltshire",
}

REGION = {county: region for region, counties in _REGIONS.items() for county in counties.split("|")}
"""Whole counties, so all of Lincolnshire is in the East Midlands. Close to the official regions, not the same."""
assert set(REGION) == set(_GROUPS)
