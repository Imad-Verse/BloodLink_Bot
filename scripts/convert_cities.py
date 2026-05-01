import json
import os

INPUT_FILE = "algeria_cities.json"
OUTPUT_FILE = "algeria_hierarchical.json"

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error reading JSON: {e}")
        return

    # Data structure to hold the hierarchy
    # wilaya_code -> { 
    #   'info': {name_ar, name_en, code}, 
    #   'dairas': { 
    #       daira_name_en: { 
    #           'info': {name_ar, name_en}, 
    #           'cities': [] 
    #       } 
    #   } 
    # }
    
    hierarchy = {}

    # Sort data by ID to ensure consistent order
    data.sort(key=lambda x: x['id'])

    for entry in data:
        w_code = entry['wilaya_code']
        w_name_ar = entry['wilaya_name']
        w_name_en = entry['wilaya_name_ascii']
        
        d_name_ar = entry['daira_name']
        d_name_en = entry['daira_name_ascii']
        
        c_id = entry['id']
        c_name_ar = entry['commune_name']
        c_name_en = entry['commune_name_ascii']

        # Initialize Wilaya if not exists
        if w_code not in hierarchy:
            hierarchy[w_code] = {
                "state_id": w_code,
                "state_name_ar": w_name_ar,
                "state_name_en": w_name_en,
                "dairas": {}
            }

        # Initialize Daira if not exists
        # Using daira_name_en as key for grouping
        if d_name_en not in hierarchy[w_code]["dairas"]:
            hierarchy[w_code]["dairas"][d_name_en] = {
                "district_name_ar": d_name_ar,
                "district_name_en": d_name_en,
                "cities": []
            }
        
        # Add City
        hierarchy[w_code]["dairas"][d_name_en]["cities"].append({
            "city_id": c_id,
            "city_name_ar": c_name_ar,
            "city_name_en": c_name_en
        })

    # Construct final output format
    final_output = {
        "Algeria": {
            "DZ": []
        }
    }

    # Helper to generate unique district IDs
    # e.g., WilayaCode + 3 digit counter? Or just global counter?
    # Let's use WilayaCode + Sequential Index for readability/consistency
    
    # Process sorted wilayas
    sorted_wilayas = sorted(hierarchy.items(), key=lambda item: item[0])
    
    for w_code, w_data in sorted_wilayas:
        wilaya_obj = {
            "state_id": w_data["state_id"],
            "state_name_ar": w_data["state_name_ar"],
            "state_name_en": w_data["state_name_en"],
            "districts": []
        }
        
        # Process sorted dairas
        sorted_dairas = sorted(w_data["dairas"].items(), key=lambda item: item[0])
        
        daira_index = 1
        for d_key, d_data in sorted_dairas:
            # Generate ID: WilayaCode + 00 + Index (e.g., 01001)
            # Or simpler: integer(w_code) * 100 + index
            try:
                d_id = int(w_code) * 1000 + daira_index
            except ValueError:
                d_id = daira_index # Fallback
                
            district_obj = {
                "district_id": d_id,
                "district_name_ar": d_data["district_name_ar"],
                "district_name_en": d_data["district_name_en"],
                "cities": d_data["cities"] # Cities are already sorted by insertion (based on ID sort earlier)
            }
            wilaya_obj["districts"].append(district_obj)
            daira_index += 1
            
        final_output["Algeria"]["DZ"].append(wilaya_obj)

    try:
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(final_output, f, ensure_ascii=False, indent=2)
        print(f"Successfully created {OUTPUT_FILE}")
    except Exception as e:
        print(f"Error writing output: {e}")

if __name__ == "__main__":
    main()
