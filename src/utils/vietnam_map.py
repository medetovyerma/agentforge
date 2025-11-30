"""
Utility function for drawing Vietnam map with priority regions.
Handles multiple data sources with fallback options.
"""
import geopandas as gpd
import matplotlib.pyplot as plt
from unidecode import unidecode
import os


def draw_vietnam_map(priority_regions: list = None, title: str = "Priority Regions in Vietnam"):
    """
    Draw Vietnam map highlighting priority regions.
    
    Args:
        priority_regions: List of region names to highlight (e.g., ["DakLak", "KhanhHoa"]).
                         If None, uses default list.
        title: Map title (default: "Priority Regions in Vietnam")
    
    Tries multiple data sources:
    1. Local files in data/ directory
    2. GADM official data source
    3. Alternative GitHub sources
    """
    # 1. Load Vietnam administrative boundaries data
    # Try multiple alternative data sources
    urls = [
        # GADM data (official source)
        "https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_VNM_1.json",
        # Original source (may not work)
        "https://raw.githubusercontent.com/alasdairrae/vn_mapping/master/data/VNM_adm1.geojson",
    ]
    
    # Also try local files if they exist
    local_paths = [
        "data/VNM_adm1.geojson",
        "data/gadm41_VNM_1.json",
        "data/vietnam_provinces.geojson"
    ]
    
    gdf = None
    source_used = None
    
    # First try local files
    for local_path in local_paths:
        try:
            if os.path.exists(local_path):
                print(f"Loading map data from local file: {local_path}...")
                gdf = gpd.read_file(local_path)
                source_used = local_path
                break
        except Exception as e:
            print(f"Failed to load {local_path}: {e}")
            continue
    
    # If local files not found, try URLs
    if gdf is None:
        for url in urls:
            try:
                print(f"Loading map data from URL: {url[:60]}...")
                gdf = gpd.read_file(url)
                source_used = url
                break
            except Exception as e:
                print(f"Failed to load from {url[:60]}: {e}")
                continue
    
    if gdf is None:
        error_msg = "Failed to load map data from any source."
        print(f"❌ Error: {error_msg}")
        print("\nRecommendations:")
        print("1. Download gadm41_VNM_1.json file from https://gadm.org/download_country.html")
        print("2. Save it to data/ folder as VNM_adm1.geojson")
        print("3. Or use another GeoJSON data source for Vietnam")
        return {
            "status": "error",
            "error": error_msg,
            "regions_found": 0,
            "regions_requested": len(priority_regions) if priority_regions else 0,
            "regions_highlighted": []
        }
    
    print(f"✓ Data successfully loaded from: {source_used[:80] if len(str(source_used)) > 80 else source_used}")
    
    # Filter data for Vietnam only, if using a global dataset
    if 'ISO_A2' in gdf.columns:
        gdf = gdf[gdf['ISO_A2'] == 'VN']
    elif 'GID_0' in gdf.columns:
        gdf = gdf[gdf['GID_0'] == 'VNM']
    elif 'NAME_0' in gdf.columns:
        gdf = gdf[gdf['NAME_0'].str.contains('Vietnam', case=False, na=False)]

    # 2. List of priority regions
    # Use provided regions or default list
    if priority_regions is None or len(priority_regions) == 0:
        # Default priority regions (without spaces for matching)
        priority_regions_names = [
            "DakLak",
            "KhanhHoa",
            "GiaLai",
            "LamDong"
        ]
    else:
        # Normalize provided regions: remove spaces and diacritics
        priority_regions_names = [
            unidecode(str(region)).replace(" ", "") for region in priority_regions if region
        ]

    # 3. Normalize names
    # In the data, names may have diacritics (e.g., "Lâm Đồng"), while in the list they are without.
    # Create a column with names without diacritics and spaces for searching.
    
    # Check for name columns depending on data source
    name_cols = []
    if 'VARNAME_1' in gdf.columns:
        name_cols.append('VARNAME_1')
    if 'NAME_1' in gdf.columns:
        name_cols.append('NAME_1')
    if 'NAME' in gdf.columns:
        name_cols.append('NAME')
    
    if not name_cols:
        error_msg = "No region name columns found in the data."
        print(f"⚠️ Warning: {error_msg}")
        print(f"Available columns: {list(gdf.columns)}")
        return {
            "status": "error",
            "error": error_msg,
            "regions_found": 0,
            "regions_requested": len(priority_regions_names),
            "regions_highlighted": []
        }
    
    # Use the first available name column
    primary_name_col = name_cols[0]
    secondary_name_col = name_cols[1] if len(name_cols) > 1 else name_cols[0]
    
    # Normalize: remove diacritics and spaces for matching
    gdf['name_normalized'] = gdf[primary_name_col].apply(
        lambda x: unidecode(str(x)).replace(" ", "") if x else ""
    )
    
    # Also check the second column if it exists
    if secondary_name_col != primary_name_col:
        gdf['name_normalized_secondary'] = gdf[secondary_name_col].apply(
            lambda x: unidecode(str(x)).replace(" ", "") if x else ""
        )
    else:
        gdf['name_normalized_secondary'] = gdf['name_normalized']

    # Function to check if region is in priority list
    def is_priority(row):
        # Check both name variants (official and alternative)
        # Compare normalized names (without spaces and diacritics)
        normalized_primary = row['name_normalized']
        normalized_secondary = row['name_normalized_secondary']
        
        for priority_name in priority_regions_names:
            if normalized_primary == priority_name or normalized_secondary == priority_name:
                return True
        return False

    gdf['is_priority'] = gdf.apply(is_priority, axis=1)

    # 4. Visualization setup
    fig, ax = plt.subplots(1, 1, figsize=(10, 15))
    
    # Draw base map (entire country)
    gdf.plot(ax=ax, color='#e0e0e0', edgecolor='white', linewidth=0.8)

    # Draw highlighted regions
    priority_gdf = gdf[gdf['is_priority'] == True]
    
    if priority_gdf.empty:
        print("Warning: Could not find the specified regions in the data. Please check spelling.")
        print(f"Available regions (first 10): {list(gdf[primary_name_col].head(10))}")
    else:
        priority_gdf.plot(ax=ax, color='#ff4d4d', edgecolor='black', linewidth=1)
        
        # Add labels to highlighted regions
        label_col = primary_name_col
        for x, y, label in zip(priority_gdf.geometry.centroid.x, 
                               priority_gdf.geometry.centroid.y, 
                               priority_gdf[label_col]):
            ax.annotate(label, xy=(x, y), xytext=(3, 3), textcoords="offset points", 
                       fontsize=9, color='darkred', weight='bold')

    # Remove axes
    ax.set_axis_off()
    
    # Title
    plt.title(title, fontsize=16)
    
    # Display
    plt.show()
    
    # Return information about the map
    return {
        "status": "success",
        "regions_found": len(priority_gdf) if not priority_gdf.empty else 0,
        "regions_requested": len(priority_regions_names),
        "regions_highlighted": list(priority_gdf[primary_name_col]) if not priority_gdf.empty else [],
        "data_source": source_used[:80] if len(str(source_used)) > 80 else source_used
    }


if __name__ == "__main__":
    draw_vietnam_map()

