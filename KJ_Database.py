Active_Database_Fresh = {
    "Active_kraus_jeans_fresh": {
        "CHARMS COLLECTION PVT LTD BHUPINDER ROAD PATIALA": 25,
        "WARDROBE REMIX AMRITSAR": 26,
        "WARDROBE BATALA": 26,
        "CHARMS COLLECTION PATIALA": 25,
        "ANAND EXCLUSIVE LUXE FEROZPUR CITY": 25,
        "RAM GARMENTS UNIT 2 JALANDHAR": 28
    }
}


Active_Database_EOSS = {
    "Active_kraus_jeans_eoss": {
        "CHARMS COLLECTION PVT LTD BHUPINDER ROAD PATIALA": 25,
        "WARDROBE REMIX AMRITSAR": 26,
        "WARDROBE BATALA": 26,
        "CHARMS COLLECTION PATIALA": 25,
        "ANAND EXCLUSIVE LUXE FEROZPUR CITY": 25,
        "RAM GARMENTS UNIT 2 JALANDHAR": 28
    }
}


kraus_fresh = Active_Database_Fresh.get("Active_kraus_jeans_fresh", {})
kraus_eoss  = Active_Database_EOSS.get("Active_kraus_jeans_eoss", {})

# Merge Fresh & EOSS into single dictionary
Kraus_jeans = {"Active_kraus_jeans": {}}
all_stores = set(kraus_fresh) | set(kraus_eoss)  # union of all store names

for store in all_stores:
    Kraus_jeans["Active_kraus_jeans"][store] = {
        "Fresh": kraus_fresh.get(store, 0),  # default 0 if missing
        "EOSS": kraus_eoss.get(store, 0)     # default 0 if missing
    }